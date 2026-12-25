import test from 'node:test';
import assert from 'node:assert/strict';
import {cities} from '../dist/cities.mjs';
import {offsetRoute, routeMidpoint} from '../dist/layout.mjs';

const gz = cities.guangzhou;
const gzRoute = (line, from, to, date, minute) => gz.edgeInfo({line, from, to}, date, minute);

test('Guangzhou network has 23 lines, 790 verified directed edges, and valid geometry', () => {
 assert.equal(gz.lines.length, 23);
 assert.equal(gz.edges.length, 790);
 assert.equal(gz.stations.length, 333);
 for (const e of gz.edges) {
  const info = gz.edgeInfo(e, '2026-12-25', 720);
  assert.equal(info.state, 'open', JSON.stringify(e));
  assert.ok(info.first < info.last);
  const pts = gz.paths[`${e.line}|${e.from}|${e.to}`];
  assert.ok(pts && pts.length >= 2, `Missing path for ${e.line}|${e.from}|${e.to}`);
  assert.deepEqual(pts[0], gz.positions[e.from]);
  assert.deepEqual(pts.at(-1), gz.positions[e.to]);
  for (const p of offsetRoute(pts)) assert.ok(p.every(Number.isFinite));
  assert.ok(Object.values(routeMidpoint(pts)).every(Number.isFinite));
 }
});

test('Guangzhou Line 3 north bypasses suspended Airport South while keeping station marker', () => {
 assert.ok(gz.suspended['机场南（1号航站楼）']);
 assert.ok(!gz.edges.some(e => e.from === '机场南（1号航站楼）' || e.to === '机场南（1号航站楼）'));
 const seg = gz.paths['3n|高增|机场北（T2）'];
 const jcn = gz.positions['机场南（1号航站楼）'];
 assert.ok(seg.some(p => Math.hypot(p[0] - jcn[0], p[1] - jcn[1]) < 2));
 assert.ok(gz.stationLines('机场南（1号航站楼）').some(l => l.id === '3n'));
});

test('Guangzhou Line 11 is a closed loop with independent inner/outer short-working cutoffs', () => {
 const l11 = gz.lines.find(l => l.id === '11');
 assert.equal(l11.loop, true);
 assert.equal(gz.edges.filter(e => e.line === '11').length, 60);
 const outer = gzRoute('11', '广州东站', '沙河', '2026-12-25', 1396);
 assert.equal(outer.state, 'open');
 assert.equal(outer.directionLabel, '外环（逆时针）');
 assert.equal(outer.destination, '龙潭');
 assert.equal(gzRoute('11', '广州东站', '沙河', '2026-12-25', 1397).state, 'closed');
 const inner = gzRoute('11', '广州东站', '龙口西', '2026-12-25', 1432);
 assert.equal(inner.state, 'open');
 assert.equal(inner.directionLabel, '内环（顺时针）');
 assert.equal(inner.destination, '赤沙');
 assert.equal(gzRoute('11', '广州东站', '龙口西', '2026-12-25', 1433).state, 'closed');
});

test('Guangzhou Line 5 and Line 7 short-working trains obey terminal boundaries', () => {
 const l5Short = gzRoute('5', '大沙东', '文冲', '2026-12-26', 19);
 assert.equal(l5Short.state, 'open');
 assert.equal(l5Short.carry, true);
 assert.equal(l5Short.destination, '文冲');
 assert.equal(gzRoute('5', '大沙东', '文冲', '2026-12-26', 20).state, 'closed');
 assert.equal(gzRoute('5', '文冲', '双沙', '2026-12-25', 1433).state, 'open');
 assert.equal(gzRoute('5', '文冲', '双沙', '2026-12-25', 1434).state, 'closed');
 const l7Short = gzRoute('7', '大沙东', '姬堂', '2026-12-25', 1435);
 assert.equal(l7Short.state, 'open');
 assert.ok(l7Short.destination === '姬堂' || l7Short.destination === '燕山');
});

test('Guangzhou Line 12 west/east segments and APM/Guangfo/Foshan2 stay connected with valid schedules', () => {
 assert.equal(gz.edges.filter(e => e.line === '12w').length, 16);
 assert.equal(gz.edges.filter(e => e.line === '12e').length, 16);
 assert.equal(gz.edges.filter(e => e.line === 'apm').length, 16);
 assert.equal(gz.edges.filter(e => e.line === 'guangfo').length, 48);
 assert.equal(gz.edges.filter(e => e.line === 'foshan-2').length, 32);
 // APM opens later at 07:00
 assert.equal(gzRoute('apm', '广州塔', '海心沙', '2026-12-25', 419).state, 'closed');
 assert.equal(gzRoute('apm', '广州塔', '海心沙', '2026-12-25', 420).state, 'open');
});
