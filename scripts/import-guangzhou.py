"""Build Guangzhou Metro schematic and official timetable bundle from sources/guangzhou/.
Station orders, line colors, and first/last train timetables come from official Guangzhou Metro
API snapshots (apis.gzmtr.com/app-map); schematic layout curves come from Amap subway JSON.
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'sources/guangzhou'
SCALE = 1.35
PAD_X = 180.0
PAD_Y = 140.0
TAPER_MID_RATIO = 0.4
TAPER_TANGENT_RATIO = 0.12
ENDPOINT_SNAP_TOL = 0.5

# Map official lineId -> (app_id, display_label, amap_ls)
LINE_SPECS = [
    (1,  '1',         '1号线',            '440100023049'),
    (2,  '2',         '2号线',            '440100023308'),
    (4,  '3',         '3号线',            '440100023033'),
    (3,  '3n',        '3号线北延段',       '440100023031'),
    (5,  '4',         '4号线',            '440100023035'),
    (6,  '5',         '5号线',            '440100023037'),
    (10, '6',         '6号线',            '440100023053'),
    (11, '7',         '7号线',            '900000043742'),
    (7,  '8',         '8号线',            '440100023047'),
    (12, '9',         '9号线',            '900000043839'),
    (32, '10',        '10号线',           '900000094220'),
    (30, '11',        '11号线（环线）',    '900000074491'),
    (31, '12w',       '12号线西段',       '900000099784'),
    (33, '12e',       '12号线东段',       '900000226817'),
    (13, '13',        '13号线',           '900000071578'),
    (17, '14',        '14号线',           '900000074701'),
    (14, '14zc',      '14号线知识城线',   '900000074703'),
    (18, '18',        '18号线',           '900000075991'),
    (16, '21',        '21号线',           '900000046003'),
    (19, '22',        '22号线',           '900000078763'),
    (9,  'apm',       'APM线',            '440100023025'),
    (8,  'guangfo',   '广佛线',           '440100023043'),
    (21, 'foshan-2',  '佛山2号线',        '900000108890'),
]

# Official display-name normalization (keeps raw snapshots untouched in sources/guangzhou/)
OFFICIAL_TO_DISPLAY = {
    '虫雷 岗': '礌岗',
}

# Map Amap station name -> canonical display name used in our bundle
AMAP_TO_DISPLAY = {
    '庆盛': '庆盛（南沙北站）',
    '机场北(T2)': '机场北（T2）',
    '机场南(1号航站楼)': '机场南（1号航站楼）',
    '林岳东(2号线)': '林岳东',
    '清布': '清㘵',
    '礌岗': '礌岗',
}

# Suspended station (Baiyun Airport T1 renovation since 2026-05-07; train passes through without stopping)
SUSPENDED = {
    '机场南（1号航站楼）': {
        'line': '3n',
        'note': '2026年5月7日起配合白云机场T1改造暂停对外服务，列车通过不停车上下客；前往T2请至机场北（T2），前往T3可在高增站换乘接驳。',
    }
}

# Amap lg direction codes -> (dx, dy, anchor)
LG_OFFSETS = {
    '0': (0,  -12, 'middle'),   # N
    '1': (10, -10, 'start'),    # NE
    '2': (12,   4, 'start'),    # E
    '3': (10,  15, 'start'),    # SE
    '4': (0,   18, 'middle'),   # S
    '5': (-10, 15, 'end'),      # SW
    '6': (-12,  4, 'end'),      # W
    '7': (-10, -10, 'end'),     # NW
}

LOOP_LINE_IDS = {'11'}


def norm_official(name):
    name = (name or '').strip()
    return OFFICIAL_TO_DISPLAY.get(name, name)


def norm_amap(name):
    name = (name or '').strip()
    return AMAP_TO_DISPLAY.get(name, name)


def parse_pt(raw):
    x, y = map(float, str(raw).strip().split())
    return (x, y)


def parse_minute(raw):
    if not raw:
        return None
    m = re.search(r'(\d{1,2}):(\d{2})', str(raw))
    if not m:
        return None
    h, mn = int(m.group(1)), int(m.group(2))
    return h * 60 + mn + (1440 if h < 4 else 0)


def dedupe_points(pts, tol=0.25):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    return out


def nearest_idx(cpts, target):
    return min(range(len(cpts)), key=lambda i: math.hypot(cpts[i][0] - target[0], cpts[i][1] - target[1]))


def slice_polyline(cpts, ia, ib, is_loop=False):
    n = len(cpts)
    if not is_loop:
        if ia <= ib:
            return list(cpts[ia:ib + 1])
        return list(reversed(cpts[ib:ia + 1]))
    # Closed ring: pick the shorter wrap direction
    ring = cpts[:-1] if math.hypot(cpts[0][0] - cpts[-1][0], cpts[0][1] - cpts[-1][1]) < 0.5 else cpts
    m = len(ring)
    ia %= m
    ib %= m
    fwd = (ib - ia) % m
    bwd = (ia - ib) % m
    if fwd <= bwd:
        return [ring[(ia + k) % m] for k in range(fwd + 1)]
    return [ring[(ia - k) % m] for k in range(bwd + 1)]


def taper_shared_endpoints(pts, ca, cb):
    if len(pts) < 2:
        return [ca, cb]
    if math.hypot(pts[0][0] - ca[0], pts[0][1] - ca[1]) > ENDPOINT_SNAP_TOL:
        pts = [ca, [
            round(ca[0] + (pts[0][0] - ca[0]) * TAPER_MID_RATIO + (pts[1][0] - pts[0][0]) * TAPER_TANGENT_RATIO, 2),
            round(ca[1] + (pts[0][1] - ca[1]) * TAPER_MID_RATIO + (pts[1][1] - pts[0][1]) * TAPER_TANGENT_RATIO, 2),
        ]] + pts
    if math.hypot(pts[-1][0] - cb[0], pts[-1][1] - cb[1]) > ENDPOINT_SNAP_TOL:
        pts = pts + [[
            round(cb[0] + (pts[-1][0] - cb[0]) * TAPER_MID_RATIO + (pts[-2][0] - pts[-1][0]) * TAPER_TANGENT_RATIO, 2),
            round(cb[1] + (pts[-1][1] - cb[1]) * TAPER_MID_RATIO + (pts[-2][1] - pts[-1][1]) * TAPER_TANGENT_RATIO, 2),
        ], cb]
    return pts


def main():
    ls_rows = json.loads((SRC / 'linestation.json').read_text(encoding='utf-8'))['businessObject']
    ls_by_id = {l['lineId']: l for l in ls_rows}
    drw_rows = json.loads((SRC / 'amap-drw.json').read_text(encoding='utf-8'))['l']
    drw_by_ls = {l['ls']: l for l in drw_rows}
    tt_payload = json.loads((SRC / 'timetables.json').read_text(encoding='utf-8'))
    tt_by_official = tt_payload['stations']

    # Collect bounds across all selected Amap lines
    raw_xs, raw_ys = [], []
    for _, _, _, amap_ls in LINE_SPECS:
        dl = drw_by_ls[amap_ls]
        for p in dl['c']:
            x, y = parse_pt(p)
            raw_xs.append(x); raw_ys.append(y)
        for s in dl['st']:
            x, y = parse_pt(s['p'])
            raw_xs.append(x); raw_ys.append(y)

    min_x, max_x = min(raw_xs), max(raw_xs)
    min_y, max_y = min(raw_ys), max(raw_ys)
    width = round((max_x - min_x) * SCALE + PAD_X * 2, 2)
    height = round((max_y - min_y) * SCALE + PAD_Y * 2, 2)

    def tx(x, y):
        return [round((x - min_x) * SCALE + PAD_X, 2), round((y - min_y) * SCALE + PAD_Y, 2)]

    # Canonical station coordinates & label positions from Amap schematic
    positions = {}
    labels = {}
    station_pos_cands = {}
    station_lg_cands = {}
    for _, _, _, amap_ls in LINE_SPECS:
        dl = drw_by_ls[amap_ls]
        for s in dl['st']:
            dname = norm_amap(s['n'])
            pt = parse_pt(s['p'])
            station_pos_cands.setdefault(dname, []).append(pt)
            if s.get('lg') in LG_OFFSETS:
                station_lg_cands.setdefault(dname, []).append(s['lg'])

    for dname, pts in station_pos_cands.items():
        # Prefer first candidate (stable across lines)
        chosen = pts[0]
        px, py = tx(chosen[0], chosen[1])
        positions[dname] = [px, py]
        lg = station_lg_cands.get(dname, ['2'])[0]
        dx, dy, anchor = LG_OFFSETS[lg]
        labels[dname] = {'x': round(px + dx, 2), 'y': round(py + dy, 2), 'anchor': anchor}

    lines_out = []
    paths_out = {}
    timetables = {}

    for line_id, lid, label, amap_ls in LINE_SPECS:
        ol = ls_by_id[line_id]
        dl = drw_by_ls[amap_ls]
        color = '#' + ol['lineColor'][:6].lower()
        official_line_name = ol['lineName']
        is_loop = lid in LOOP_LINE_IDS

        sts_sorted = sorted(ol['stations'], key=lambda x: x['orderNum'])
        names = [norm_official(s['stationName']) for s in sts_sorted]
        official_name_by_display = {norm_official(s['stationName']): s['stationName'] for s in sts_sorted}

        # Map Amap station positions and polyline vertices for this line
        cpts = [parse_pt(p) for p in dl['c']]
        amap_st_pos = {norm_amap(s['n']): parse_pt(s['p']) for s in dl['st']}
        amap_idx = {}
        for dname in names:
            if dname not in amap_st_pos:
                raise ValueError(f'Station {dname} missing from Amap geometry for {lid} ({amap_ls})')
            amap_idx[dname] = nearest_idx(cpts, amap_st_pos[dname])

        # Verify line order consistency vs Amap station list for linear lines
        if not is_loop:
            line_edges = []
            for i in range(len(names) - 1):
                line_edges.append([names[i], names[i + 1]])
                line_edges.append([names[i + 1], names[i]])
        else:
            line_edges = []
            n = len(names)
            for i in range(n):
                a, b = names[i], names[(i + 1) % n]
                line_edges.append([a, b])
                line_edges.append([b, a])

        # Build geometry for every directed edge
        for a, b in line_edges:
            key = f'{lid}|{a}|{b}'
            rev = f'{lid}|{b}|{a}'
            if rev in paths_out:
                paths_out[key] = list(reversed(paths_out[rev]))
            else:
                raw_pts = slice_polyline(cpts, amap_idx[a], amap_idx[b], is_loop=is_loop)
                pts = taper_shared_endpoints([tx(p[0], p[1]) for p in raw_pts], positions[a], positions[b])
                paths_out[key] = dedupe_points(pts)

        # Build official timetables keyed by [lid][stationName][dir] where dir in ('up', 'dn')
        # up = index advancing (i -> i+1), dn = index decreasing (i -> i-1)
        rows_out = {}
        n = len(names)
        for i, dname in enumerate(names):
            oname = official_name_by_display[dname]
            raw_rows = [r for r in tt_by_official.get(oname, []) if r.get('lineCn') == official_line_name]
            if is_loop:
                up_entries = []
                dn_entries = []
                for r in raw_rows:
                    ft = parse_minute(r.get('startTime'))
                    lt = parse_minute(r.get('endTime'))
                    if ft is None or lt is None:
                        continue
                    to_raw = (r.get('toStationName') or '').strip()
                    if '外环' in to_raw:
                        dest = '赤沙' if '终点赤沙' in to_raw else '龙潭' if '终点龙潭' in to_raw else '环线全程'
                        is_short = '终点' in to_raw
                        up_entries.append({'dest': dest, 'first': ft, 'last': lt, 'short': is_short})
                    elif '内环' in to_raw:
                        dest = '赤沙' if '终点赤沙' in to_raw else '龙潭' if '终点龙潭' in to_raw else '环线全程'
                        is_short = '终点' in to_raw
                        dn_entries.append({'dest': dest, 'first': ft, 'last': lt, 'short': is_short})
                def pack_loop(entries):
                    if not entries:
                        return None
                    full = [e for e in entries if not e['short']]
                    half = [[e['dest'], e['last']] for e in entries if e['short']]
                    base_dest = full[0]['dest'] if full else entries[0]['dest']
                    base_last = max(e['last'] for e in full) if full else max(e['last'] for e in entries)
                    return {'dest': base_dest, 'first': min(e['first'] for e in entries), 'last': base_last, 'half': half}
                rows_out[dname] = {'up': pack_loop(up_entries), 'dn': pack_loop(dn_entries)}
            else:
                up_dest = names[-1]
                dn_dest = names[0]
                up_entries = []
                dn_entries = []
                for r in raw_rows:
                    ft = parse_minute(r.get('startTime'))
                    lt = parse_minute(r.get('endTime'))
                    if ft is None or lt is None:
                        continue
                    to_d = norm_official(r.get('toStationName'))
                    if to_d == up_dest:
                        up_entries.append({'dest': to_d, 'first': ft, 'last': lt, 'short': False})
                    elif to_d == dn_dest:
                        dn_entries.append({'dest': to_d, 'first': ft, 'last': lt, 'short': False})
                    elif to_d in names:
                        ti = names.index(to_d)
                        if ti > i:
                            up_entries.append({'dest': to_d, 'first': ft, 'last': lt, 'short': True})
                        elif ti < i:
                            dn_entries.append({'dest': to_d, 'first': ft, 'last': lt, 'short': True})
                def pack_linear(entries):
                    if not entries:
                        return None
                    full = [e for e in entries if not e['short']]
                    half = [[e['dest'], e['last']] for e in entries if e['short']]
                    if not full:
                        return {'dest': entries[0]['dest'], 'first': min(e['first'] for e in entries), 'last': max(e['last'] for e in entries), 'half': []}
                    return {'dest': full[0]['dest'], 'first': min(e['first'] for e in entries), 'last': max(e['last'] for e in full), 'half': half}
                rows_out[dname] = {'up': pack_linear(up_entries), 'dn': pack_linear(dn_entries)}

        timetables[lid] = rows_out
        line_entry = {'id': lid, 'label': label, 'color': color, 'names': names}
        if is_loop:
            line_entry['loop'] = True
        lines_out.append(line_entry)

    # Sanity-check suspended station is present in positions & labels
    for sname in SUSPENDED:
        if sname not in positions:
            raise ValueError(f'Suspended station {sname} missing from positions')

    # Verify every directed edge has valid timetable & geometry
    total_edges = 0
    for l in lines_out:
        lid = l['id']
        names = l['names']
        pairs = (
            [(names[i], names[(i + 1) % len(names)], 'up') for i in range(len(names))] +
            [(names[(i + 1) % len(names)], names[i], 'dn') for i in range(len(names))]
            if l.get('loop')
            else [(names[i], names[i + 1], 'up') for i in range(len(names) - 1)] +
                 [(names[i + 1], names[i], 'dn') for i in range(len(names) - 1)]
        )
        for a, b, dk in pairs:
            total_edges += 1
            ent = timetables[lid][a][dk]
            if not ent or ent['first'] is None or ent['last'] is None:
                raise ValueError(f'Missing timetable for {lid} {a}->{b} ({dk})')
            key = f'{lid}|{a}|{b}'
            if key not in paths_out or len(paths_out[key]) < 2:
                raise ValueError(f'Missing geometry for {key}')

    # Ensure core city bounds focus on central Guangzhou (Yuexiu / Tianhe / Haizhu / Liwan)
    cx_min = positions['陈家祠'][0] - 180
    cx_max = positions['万胜围'][0] + 140
    cy_min = positions['广州东站'][1] - 140
    cy_max = positions['沥滘'][1] + 140

    # Key landmark anchors in schematic coordinates
    landmarks = {
        'cantonTower': positions['广州塔'],
        'baiyunAirport': [positions['机场北（T2）'][0] + 95, positions['机场北（T2）'][1] - 32],
        'gzSouth': [positions['广州南站'][0] - 10, positions['广州南站'][1] + 44],
    }

    output = {
        'id': 'guangzhou',
        'name': '广州',
        'title': '广州地铁',
        'source': 'https://www.gzmtr.com/',
        'mapSource': 'https://map.amap.com/subway/index.html?&4401',
        'version': '20261225',
        'retrieved': tt_payload.get('retrieved', '2026-12-25'),
        'mapSize': {'width': width, 'height': height},
        'cityBounds': {'left': round(cx_min, 2), 'top': round(cy_min, 2), 'right': round(cx_max, 2), 'bottom': round(cy_max, 2)},
        'landmarks': landmarks,
        'lines': lines_out,
        'suspended': SUSPENDED,
        'stationNotes': {
            '体育西路': '3号线主线（海傍—天河客运站）与北延段（体育西路—机场北T2）在此换乘',
        },
        'positions': positions,
        'labels': labels,
        'paths': paths_out,
        'timetables': timetables,
    }

    out_path = ROOT / 'dist/guangzhou-data.mjs'
    out_path.write_text(
        '// Extracted from official Guangzhou Metro API snapshots and Amap schematic; see sources/guangzhou and scripts/import-guangzhou.py.\n'
        + 'export default ' + json.dumps(output, ensure_ascii=False, separators=(',', ':')) + ';\n',
        encoding='utf-8'
    )
    print(f'Imported Guangzhou: {len(lines_out)} lines, {len(positions)} stations (+{len(SUSPENDED)} suspended), {len(paths_out)} paths ({total_edges} verified edges), size {output["mapSize"]}')


if __name__ == '__main__':
    main()
