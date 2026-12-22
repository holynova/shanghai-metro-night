import test from 'node:test';
import assert from 'node:assert/strict';
import {changeRange,effectiveDate,applyRangeMode} from '../dist/timeline.mjs';
test('leaving night view preserves the following calendar day',()=>{
 assert.deepEqual(changeRange('2026-11-20',1470,false),{date:'2026-11-21',minute:30});
});
test('early morning night view uses previous base date and round trips',()=>{
 const next=changeRange('2026-11-21',30,true);
 assert.deepEqual(next,{date:'2026-11-20',minute:1470});
 assert.equal(effectiveDate(next.date,next.minute),'2026-11-21');
 assert.deepEqual(changeRange(next.date,next.minute,false),{date:'2026-11-21',minute:30});
});
test('night view moves daytime to 21:00 on the same date',()=>{
 assert.deepEqual(changeRange('2026-11-20',720,true),{date:'2026-11-20',minute:1260});
});
test('morning and evening presets bound timeline to dynamic transition windows',()=>{
 const phases={morning:{start:290,end:411},evening:{start:1330,end:1509}};
 assert.deepEqual(applyRangeMode('2026-11-20',720,'morning',phases),{date:'2026-11-20',minute:290,min:290,max:411});
 assert.deepEqual(applyRangeMode('2026-11-21',30,'evening',phases),{date:'2026-11-20',minute:1330,min:1330,max:1509});
});
test('early morning Sunday evening preset resolves phases for shifted Saturday date',()=>{
 const byDate={
  '2026-11-21':{morning:{start:290,end:411},evening:{start:1330,end:1509}},
  '2026-11-22':{morning:{start:290,end:411},evening:{start:1330,end:1456}},
 };
 assert.deepEqual(applyRangeMode('2026-11-22',30,'evening',d=>byDate[d]),{date:'2026-11-21',minute:1330,min:1330,max:1509});
});
