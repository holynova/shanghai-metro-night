"""Build Beijing Subway schematic and official timetable bundle from sources/beijing/.
All stations, line orders, curves, and first/last times come from official snapshots.
"""
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'sources/beijing'
SCALE = 1.8
TAPER_MID_RATIO = 0.4
TAPER_TANGENT_RATIO = 0.12
ENDPOINT_SNAP_TOL = 0.5

LINE_META = {
    '1号线八通线': ('1', '1号线八通线'),
    '2号线': ('2', '2号线'),
    '3号线': ('3', '3号线'),
    '4号线大兴线': ('4', '4号线大兴线'),
    '5号线': ('5', '5号线'),
    '6号线': ('6', '6号线'),
    '7号线': ('7', '7号线'),
    '8号线': ('8', '8号线'),
    '9号线': ('9', '9号线'),
    '10号线': ('10', '10号线'),
    '11号线': ('11', '11号线'),
    '12号线': ('12', '12号线'),
    '13号线': ('13', '13号线'),
    '14号线': ('14', '14号线'),
    '15号线': ('15', '15号线'),
    '16号线': ('16', '16号线'),
    '17号线': ('17', '17号线'),
    '18号线': ('18', '18号线'),
    '19号线': ('19', '19号线'),
    '大兴机场线': ('daxing-airport', '大兴机场线'),
    '西郊线': ('xijiao', '西郊线'),
    'S1线': ('s1', 'S1线'),
    '燕房线': ('yanfang', '燕房线'),
    '昌平线': ('changping', '昌平线'),
    '房山线': ('fangshan', '房山线'),
    '亦庄线': ('yizhuang', '亦庄线'),
    '首都机场线': ('capital-airport', '首都机场线'),
}

LOOP_LINES = {'2号线', '10号线'}


def parse_minute(raw):
    if not raw:
        return None
    m = re.search(r'(\d{1,2}):(\d{2})', str(raw))
    if not m:
        return None
    h, mn = int(m.group(1)), int(m.group(2))
    return h * 60 + mn + (1440 if h < 4 else 0)


def sample_quad(p0, ctrl, p1, steps=8):
    pts = []
    for i in range(1, steps):
        t = i / steps
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * ctrl[0] + t * t * p1[0]
        y = mt * mt * p0[1] + 2 * mt * t * ctrl[1] + t * t * p1[1]
        pts.append([x, y])
    return pts


def dedupe_points(pts, tol=0.25):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    return out


def extract_segment(seq, i0, i1, wrap=False):
    n = len(seq)
    pts = []
    idx = i0
    while True:
        nxt = (idx + 1) % n if wrap else idx + 1
        p0 = seq[idx]
        p1 = seq[nxt]
        pts.append([p0['x'], p0['y']])
        if p0['arc']:
            pts.extend(sample_quad([p0['x'], p0['y']], p0['arc'], [p1['x'], p1['y']]))
        if nxt == i1:
            pts.append([p1['x'], p1['y']])
            break
        idx = nxt
    return pts


def taper_shared_endpoints(pts, ca, cb):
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
    ti_payload = json.loads((SRC / 'timeinfos.json').read_text(encoding='utf-8'))
    ti_rows = ti_payload['data']
    xml_root = ET.parse(SRC / 'beijing.xml').getroot()
    xml_lines = {el.attrib['lb']: el for el in xml_root.findall('l')}

    raw_coords = []
    station_candidates = {}
    label_candidates = {}
    line_seq = {}

    for row in ti_rows:
        lname = row['lineName']
        if lname not in LINE_META:
            raise ValueError(f'Unknown Beijing line in timeinfos: {lname}')
        xl = xml_lines.get(lname)
        if xl is None:
            raise ValueError(f'Missing XML geometry for {lname}')
        seq = []
        for p in xl.findall('p'):
            a = p.attrib
            x, y = float(a['x']), float(a['y'])
            raw_coords.append((x, y))
            lb = (a.get('lb') or '').strip()
            active = a.get('iu', 'true') == 'true'
            arc = None
            if a.get('arc'):
                ax, ay = map(float, a['arc'].split(':'))
                arc = [ax, ay]
                raw_coords.append((ax, ay))
            rx = float(a.get('rx') or 0)
            ry = float(a.get('ry') or 0)
            seq.append({'lb': lb, 'x': x, 'y': y, 'iu': active, 'arc': arc, 'rx': rx, 'ry': ry})
            if lb and lb != '陶然桥':
                station_candidates.setdefault(lb, []).append({'line': lname, 'x': x, 'y': y, 'active': active})
                if rx != 0 or ry != 0:
                    label_candidates.setdefault(lb, []).append({'line': lname, 'x': x, 'y': y, 'rx': rx, 'ry': ry})
        line_seq[lname] = seq

    min_x = min(c[0] for c in raw_coords)
    max_x = max(c[0] for c in raw_coords)
    min_y = min(c[1] for c in raw_coords)
    max_y = max(c[1] for c in raw_coords)
    pad_x, pad_y = 160.0, 130.0
    width = round((max_x - min_x) * SCALE + pad_x * 2, 2)
    height = round((max_y - min_y) * SCALE + pad_y * 2, 2)

    def tx(x, y):
        return [round((x - min_x) * SCALE + pad_x, 2), round((y - min_y) * SCALE + pad_y, 2)]

    positions = {}
    labels = {}
    for name, cands in station_candidates.items():
        chosen = next((c for c in cands if c['active']), cands[0])
        positions[name] = tx(chosen['x'], chosen['y'])
        lc = label_candidates[name][0]
        # SVG.js .move() positions text top-left at ry+5; adding ~11px converts to native SVG text baseline.
        base_x = (lc['x'] - min_x) * SCALE + pad_x + lc['rx'] * SCALE
        base_y = (lc['y'] - min_y) * SCALE + pad_y + (lc['ry'] + 16.0) * SCALE
        labels[name] = {'x': round(base_x, 2), 'y': round(base_y, 2), 'anchor': 'start'}

    lines_out = []
    paths_out = {}
    timetables = {}
    suspended = {'八角游乐园': {'line': '1', 'note': '施工封闭，列车通过不停车上下客'}}
    station_notes = {
        '木樨地': '1号线八通线与16号线均正常停靠，站内换乘暂缓开通',
        '大钟寺': '12号线与13号线均正常停靠，站内换乘暂缓开通',
    }

    for row in ti_rows:
        lname = row['lineName']
        lid, label = LINE_META[lname]
        seq = line_seq[lname]
        fl = row['flTimes']
        color = '#' + row['lineRgbColor']

        active_fl = [r for r in fl if not (suspended.get(r['stationName'].strip(), {}).get('line') == lid)]
        names = [r['stationName'].strip() for r in active_fl]

        if lname not in LOOP_LINES and lname != '首都机场线':
            ref = active_fl[1] if len(active_fl) > 1 else active_fl[0]
            if ref['upDestName'] != names[-1] or ref['downDestName'] != names[0]:
                raise ValueError(f'Direction order mismatch on {lname}: up->{ref["upDestName"]} dn->{ref["downDestName"]} vs {names[0]}<->{names[-1]}')

        xml_idx_by_name = {p['lb']: i for i, p in enumerate(seq) if p['lb']}
        for name in names:
            if name not in xml_idx_by_name:
                raise ValueError(f'Station {name} missing from XML for {lname}')

        is_loop = lname in LOOP_LINES
        line_edges = []
        if lname == '首都机场线':
            line_edges = [
                ['北新桥', '东直门'], ['东直门', '北新桥'],
                ['东直门', '三元桥'], ['三元桥', '东直门'],
                ['三元桥', '3号航站楼'],
                ['3号航站楼', '2号航站楼'],
                ['2号航站楼', '三元桥'],
            ]
        elif is_loop:
            n = len(names)
            for i in range(n):
                a, b = names[i], names[(i + 1) % n]
                line_edges.append([a, b])
                line_edges.append([b, a])
        else:
            for i in range(len(names) - 1):
                line_edges.append([names[i], names[i + 1]])
                line_edges.append([names[i + 1], names[i]])

        def build_edge_geom(a, b):
            ia, ib = xml_idx_by_name[a], xml_idx_by_name[b]
            n = len(seq)
            if lname == '首都机场线':
                # Canonical XML order is 北新桥->东直门->三元桥->3号航站楼->2号航站楼->(loop bend)->三元桥.
                if [a, b] == ['2号航站楼', '三元桥']:
                    raw = extract_segment(seq, ia, xml_idx_by_name['三元桥'], wrap=True)
                elif ia < ib:
                    raw = extract_segment(seq, ia, ib, wrap=False)
                else:
                    raw = list(reversed(extract_segment(seq, ib, ia, wrap=False)))
            elif is_loop:
                fwd_steps = (ib - ia) % n
                bwd_steps = (ia - ib) % n
                if fwd_steps <= bwd_steps:
                    raw = extract_segment(seq, ia, ib, wrap=True)
                else:
                    raw = list(reversed(extract_segment(seq, ib, ia, wrap=True)))
            else:
                if ia < ib:
                    raw = extract_segment(seq, ia, ib, wrap=False)
                else:
                    raw = list(reversed(extract_segment(seq, ib, ia, wrap=False)))

            pts = taper_shared_endpoints([tx(p[0], p[1]) for p in raw], positions[a], positions[b])
            return dedupe_points(pts)

        for a, b in line_edges:
            key = f'{lid}|{a}|{b}'
            rev = f'{lid}|{b}|{a}'
            if rev in paths_out:
                paths_out[key] = list(reversed(paths_out[rev]))
            else:
                paths_out[key] = build_edge_geom(a, b)

        rows_out = {}
        for r in active_fl:
            sname = r['stationName'].strip()
            up_h_dest = [x.strip() for x in (r.get('upHalfDestName') or '').split(',') if x.strip()]
            up_h_time = [parse_minute(x) for x in (r.get('upHalfLastTime') or '').split(',')] if r.get('upHalfLastTime') else []
            dn_h_dest = [x.strip() for x in (r.get('downHalfDestName') or '').split(',') if x.strip()]
            dn_h_time = [parse_minute(x) for x in (r.get('downHalfLastTime') or '').split(',')] if r.get('downHalfLastTime') else []
            rows_out[sname] = {
                'up': {
                    'dest': r.get('upDestName') or '',
                    'first': parse_minute(r.get('upFirstTime')),
                    'last': parse_minute(r.get('upLastTime')),
                    'half': [[d, t] for d, t in zip(up_h_dest, up_h_time) if t is not None],
                },
                'dn': {
                    'dest': r.get('downDestName') or '',
                    'first': parse_minute(r.get('downFirstTime')),
                    'last': parse_minute(r.get('downLastTime')),
                    'half': [[d, t] for d, t in zip(dn_h_dest, dn_h_time) if t is not None],
                },
            }

        timetables[lid] = rows_out
        line_entry = {'id': lid, 'label': label, 'color': color, 'names': names}
        if is_loop:
            line_entry['loop'] = True
        if lname == '首都机场线':
            line_entry['edges'] = line_edges
        lines_out.append(line_entry)

    tam = tx(979, 648)
    cap_air = tx(1545, 250)
    dx_air = tx(1014, 1170)
    cx_min = positions['复兴门'][0] - 140
    cx_max = positions['国贸'][0] + 180
    cy_min = positions['鼓楼大街'][1] - 120
    cy_max = positions['陶然亭'][1] + 140

    output = {
        'id': 'beijing',
        'name': '北京',
        'title': '北京地铁',
        'source': 'https://www.bjsubway.com/station/smcsj/',
        'mapSource': 'https://map.bjsubway.com/',
        'version': '20260630',
        'retrieved': '2026-12-22',
        'mapSize': {'width': width, 'height': height},
        'cityBounds': {'left': round(cx_min, 2), 'top': round(cy_min, 2), 'right': round(cx_max, 2), 'bottom': round(cy_max, 2)},
        'landmarks': {
            'tam': tam,
            'capAirport': cap_air,
            'dxAirport': dx_air,
        },
        'lines': lines_out,
        'suspended': suspended,
        'stationNotes': station_notes,
        'positions': positions,
        'labels': labels,
        'paths': paths_out,
        'timetables': timetables,
    }

    out_path = ROOT / 'dist/beijing-data.mjs'
    out_path.write_text(
        '// Extracted from official Beijing Subway tables and schematic XML; see sources/beijing and scripts/import-beijing.py.\n'
        + 'export default ' + json.dumps(output, ensure_ascii=False, separators=(',', ':')) + ';\n',
        encoding='utf-8'
    )
    total_edges = sum(len(l.get('edges', [])) or (len(l['names']) * 2 if l.get('loop') else (len(l['names']) - 1) * 2) for l in lines_out)
    print(f'Imported Beijing: {len(lines_out)} lines, {len(positions)} stations (+1 suspended), {len(paths_out)} paths ({total_edges} expected edges), size {output["mapSize"]}')


if __name__ == '__main__':
    main()
