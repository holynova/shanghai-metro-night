import test from 'node:test';
import assert from 'node:assert/strict';
import {cities} from '../dist/cities.mjs';
import {offsetRoute, routeMidpoint} from '../dist/layout.mjs';

const bj = cities.beijing;
const bjRoute = (line, from, to, date, minute) => bj.edgeInfo({line, from, to}, date, minute);

test('Beijing network has 27 lines, 1001 verified directed edges, and valid geometry', () => {
 assert.equal(bj.lines.length, 27);
 assert.equal(bj.edges.length, 1001);
 assert.equal(bj.stations.length, 411);
 for (const e of bj.edges) {
  const info = bj.edgeInfo(e, '2026-12-22', 720);
  assert.equal(info.state, 'open', JSON.stringify(e));
  assert.ok(info.first < info.last);
  const pts = bj.paths[`${e.line}|${e.from}|${e.to}`];
  assert.ok(pts && pts.length >= 2, `Missing path for ${e.line}|${e.from}|${e.to}`);
  assert.deepEqual(pts[0], bj.positions[e.from]);
  assert.deepEqual(pts.at(-1), bj.positions[e.to]);
  for (const p of offsetRoute(pts)) assert.ok(p.every(Number.isFinite));
  assert.ok(Object.values(routeMidpoint(pts)).every(Number.isFinite));
 }
});

test('Beijing Line 1 bypasses suspended Bajiaoyouleyuan while keeping station marker', () => {
 assert.ok(bj.suspended['八角游乐园']);
 assert.ok(!bj.edges.some(e => e.from === '八角游乐园' || e.to === '八角游乐园'));
 const seg = bj.paths['1|古城|八宝山'];
 assert.ok(seg.some(p => p[0] === bj.positions['八角游乐园'][0] && p[1] === bj.positions['八角游乐园'][1]));
 assert.equal(bjRoute('1', '古城', '八宝山', '2026-12-22', 1412).state, 'open');
 assert.equal(bjRoute('1', '古城', '八宝山', '2026-12-22', 1413).state, 'closed');
});

test('Beijing Capital Airport Express forms a one-way balloon loop at T3 and T2', () => {
 const edges = bj.edges.filter(e => e.line === 'capital-airport');
 assert.equal(edges.length, 7);
 assert.ok(edges.some(e => e.from === '三元桥' && e.to === '3号航站楼'));
 assert.ok(edges.some(e => e.from === '3号航站楼' && e.to === '2号航站楼'));
 assert.ok(edges.some(e => e.from === '2号航站楼' && e.to === '三元桥'));
 assert.ok(!edges.some(e => e.from === '2号航站楼' && e.to === '3号航站楼'));
 assert.equal(bjRoute('capital-airport', '2号航站楼', '三元桥', '2026-12-22', 1389).state, 'open');
 assert.equal(bjRoute('capital-airport', '2号航站楼', '三元桥', '2026-12-22', 1390).state, 'closed');
});

test('Beijing Line 10 short-working trains stop at Chengshousi and Bagou without over-extending', () => {
 assert.equal(bjRoute('10', '分钟寺', '成寿寺', '2026-12-22', 1426).state, 'open');
 assert.equal(bjRoute('10', '分钟寺', '成寿寺', '2026-12-22', 1427).state, 'closed');
 assert.equal(bjRoute('10', '成寿寺', '宋家庄', '2026-12-22', 1404).state, 'open');
 assert.equal(bjRoute('10', '成寿寺', '宋家庄', '2026-12-22', 1405).state, 'closed');
 assert.equal(bjRoute('10', '长春桥', '车道沟', '2026-12-23', 23).state, 'open');
 assert.equal(bjRoute('10', '长春桥', '车道沟', '2026-12-23', 24).state, 'closed');
});

test('Beijing Line 11 is linear and parallel shared corridors stay visually distinct', () => {
 assert.equal(bj.edges.filter(e => e.line === '11').length, 6);
 const a = routeMidpoint(bj.paths['13|清河站|西二旗']);
 const b = routeMidpoint(bj.paths['changping|清河站|西二旗']);
 assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 8, 'Line 13 and Changping tracks must stay distinct');
});
