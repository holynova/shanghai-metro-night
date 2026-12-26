import test from 'node:test';
import assert from 'node:assert/strict';
import {computeTransitionPhases,lineChanges,SHOW_START,SHOW_END} from '../dist/show-plan.mjs';
import {edgeInfo,dateShift} from '../dist/schedule.mjs';

// Cross-check the preset boundaries against a minute-by-minute scan, including
// changes of direction that leave the total number of active edges unchanged.
function scanTimetable(date,edges,read=edgeInfo){
 const ids=[...new Set(edges.map(e=>e.line))],events=[],previous=new Uint8Array(edges.length);
 let previousCounts=null;const closingNotified=new Set();
 for(let minute=SHOW_START;minute<=SHOW_END;minute++){
  const actual=dateShift(date,Math.floor(minute/1440)),counts=Object.fromEntries(ids.map(id=>[id,0]));let changed=minute===SHOW_START;
  for(let i=0;i<edges.length;i++){
   const state=read(edges[i],actual,minute%1440).state==='open'?1:0;
   if(state!==previous[i])changed=true;previous[i]=state;counts[edges[i].line]+=state;
  }
  if(changed){
   const cues=lineChanges(previousCounts,counts,minute,closingNotified);
   events.push({minute,counts,cues});previousCounts=counts;
  }
 }
 const totals=events.map(e=>({minute:e.minute,open:Object.values(e.counts).reduce((a,b)=>a+b,0)}));
 const maxOpen=Math.max(0,...totals.map(t=>t.open));
 const firstOpen=totals.find(t=>t.open>0)?.minute??SHOW_START;
 const allOpen=totals.find(t=>t.open===maxOpen)?.minute??firstOpen;
 const firstClose=totals.find(t=>t.minute>allOpen&&t.open<maxOpen)?.minute??SHOW_END;
 const allClosed=totals.find(t=>t.minute>firstClose&&t.open===0)?.minute??SHOW_END;
 const phases={
  maxOpen,
  morning:{start:Math.max(SHOW_START,firstOpen-5),end:Math.min(SHOW_END,allOpen+5),firstOpen,allOpen},
  evening:{start:Math.max(SHOW_START,firstClose-5),end:Math.min(SHOW_END,allClosed+5),firstClose,allClosed},
  plateau:{start:allOpen,end:firstClose},
 };
 return {events,phases};
}

test('timeline detects simultaneous opening/closing transitions and crosses midnight',()=>{
 const edges=[{line:'1',id:1},{line:'1',id:2},{line:'2',id:3}];
 const plan=scanTimetable('2026-11-20',edges,(e,date,minute)=>{const t=minute+(date==='2026-11-21'?1440:0);return {state:(e.id===1?t>=300&&t<900:e.id===2?t>=900&&t<1500:t>=310&&t<1400)?'open':'closed'};});
 assert(plan.events.some(e=>e.minute===900));
 assert.deepEqual(plan.events.find(e=>e.minute===1500).cues,[{line:'1',kind:'closed',text:'收车'}]);
 assert.equal(plan.events.find(e=>e.minute===300).cues[0].kind,'open');
 assert.deepEqual(plan.events.find(e=>e.minute===900).cues,[]);
});

test('official Friday log shows all 14 lines opening and closing, including next-day service',async()=>{
 const {edges}=await import('../dist/network.mjs');
 const plan=scanTimetable('2026-11-20',edges);
 assert(Object.values(plan.events[0].counts).every(n=>n===0));
 const cues=plan.events.flatMap(e=>e.cues.map(c=>({...c,minute:e.minute})));
 assert.equal(cues.filter(c=>c.kind==='open').length,14);
 assert.equal(cues.filter(c=>c.kind==='closed').length,14);
 assert(cues.some(c=>c.kind==='closed'&&c.minute>1440));
 assert(Object.values(plan.events.at(-1).counts).every(n=>n===0));
 assert.equal(plan.phases.maxOpen,836);
 assert.ok(plan.phases.morning.start<plan.phases.morning.end);
 assert.ok(plan.phases.evening.start<plan.phases.evening.end);
 assert.ok(plan.phases.plateau.start<plan.phases.plateau.end);
 assert.ok(!plan.events.some(e=>e.minute>plan.phases.plateau.start&&e.minute<plan.phases.plateau.end));
 assert.deepEqual(computeTransitionPhases('2026-11-20',edges),plan.phases);
});

test('Beijing timeline detects morning and evening transition phases across 1001 edges',async()=>{
 const {cities}=await import('../dist/cities.mjs');
 const bj=cities.beijing;
 const plan=scanTimetable('2026-12-22',bj.edges,bj.edgeInfo);
 assert.equal(plan.phases.maxOpen,1001);
 assert.equal(plan.phases.morning.firstOpen,271);
 assert.equal(plan.phases.morning.allOpen,421);
 assert.equal(plan.phases.evening.firstClose,1338);
 assert.equal(plan.phases.evening.allClosed,1479);
 assert.deepEqual(computeTransitionPhases('2026-12-22',bj.edges,bj.edgeInfo),plan.phases);
 assert.ok(!plan.events.some(e=>e.minute>plan.phases.plateau.start&&e.minute<plan.phases.plateau.end));
});

test('Guangzhou timeline detects morning and evening transition phases across 790 edges',async()=>{
 const {cities}=await import('../dist/cities.mjs');
 const gz=cities.guangzhou;
 const plan=scanTimetable('2026-12-25',gz.edges,gz.edgeInfo);
 assert.equal(plan.phases.maxOpen,790);
 assert.equal(plan.phases.morning.firstOpen,360);
 assert.equal(plan.phases.morning.allOpen,429);
 assert.equal(plan.phases.evening.firstClose,1350);
 assert.equal(plan.phases.evening.allClosed,1463);
 assert.deepEqual(computeTransitionPhases('2026-12-25',gz.edges,gz.edgeInfo),plan.phases);
 assert.ok(!plan.events.some(e=>e.minute>plan.phases.plateau.start&&e.minute<plan.phases.plateau.end));
});

test('playback log keeps simultaneous lines separate and reports partial closure once',()=>{
 const notified=new Set();
 const changes=(prev,next,m)=>lineChanges(prev,next,m,notified).map(c=>[c.line,c.kind]);
 assert.deepEqual(changes(null,{A:0,B:0},359),[]);
 assert.deepEqual(changes({A:0,B:0},{A:3,B:1},360),[['A','open'],['B','open']]);
 assert.deepEqual(changes({A:3,B:1},{A:2,B:0},1360),[['A','closing'],['B','closed']]);
 assert.deepEqual(changes({A:2},{A:1},1380),[]);
 assert.deepEqual(changes({A:1},{A:0},1448),[['A','closed']]);
});
