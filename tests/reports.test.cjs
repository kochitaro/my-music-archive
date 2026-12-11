const test=require('node:test');const assert=require('node:assert/strict');
const M=require('../reports-model.js');
test('strict complete dates, real calendar, early years and leap years',()=>{
 for(const value of ['',null,undefined,'2026','2026-12','2026-12-01T00:00:00Z','2026-02-30','2025-02-29','0000-01-01',' 2026-12-01','2026-1-01'])assert.equal(M.parse(value),null,String(value));
 for(const value of ['0001-01-01','0099-02-28','2000-02-29','2024-02-29','2026-12-31'])assert.equal(M.key(M.parse(value)),value);
});
test('Monday-Sunday, year transition, month ends, DST-independent days',()=>{
 const week=M.period('weekly','2027-01-01','2027-01-01');assert.equal(week.start,'2026-12-28');assert.equal(week.last,'2027-01-03');assert.equal(week.end,'2027-01-04');assert.equal(week.ongoing,true);assert.equal(week.canNext,false);
 assert.equal(M.period('weekly','2026-03-08','2026-12-11').start,'2026-03-02');
 assert.equal(M.period('monthly','2024-02-29','2026-12-11').end,'2024-03-01');
 assert.equal(M.period('monthly','2026-12-31','2027-01-01').end,'2027-01-01');
 assert.equal(M.addDays('2026-12-31',1),'2027-01-01');assert.equal(M.addDays('2024-02-28',1),'2024-02-29');
 assert.equal(M.period('weekly','0001-01-01','2026-12-11').start,'0001-01-01');
});
test('past/current periods, future rejection, direct month and navigation',()=>{
 const today='2026-12-11',current=M.period('monthly',today,today),past=M.move(current,-1,today);
 assert.equal(past.start,'2026-11-01');assert.equal(past.canNext,true);assert.equal(M.move(past,1,today).start,current.start);assert.deepEqual(M.move(current,1,today),current);
 assert.equal(M.period('monthly','2026-12-31',today).start,'2026-12-01');
 assert.throws(()=>M.period('monthly','2027-01-01',today));assert.throws(()=>M.period('weekly','2026-12-14',today));assert.throws(()=>M.period('daily',today,today));
 assert.equal(M.move(M.period('monthly','0001-01-01',today),-1,today).start,'0001-01-01');
});
test('all records, stable existing ranking, unrated last, zero rated and duplicate records',()=>{
 const rows=[{entryId:'unrated1',date:'2026-12-10',rating:'',artist:' A '},{entryId:'first',date:'2026-12-10',rating:'8.6',artist:'a'},{entryId:'second',date:'2026-12-10',rating:'8.59',artist:'B'},{entryId:'zero',date:'2026-12-10',rating:'0'},{entryId:'unrated2',date:'2026-12-10',rating:null},{entryId:'partial',date:'2026-12',rating:'10'}];
 const original=JSON.stringify(rows),result=M.summarize(rows,M.period('weekly','2026-12-11','2026-12-11'));
 assert.equal(result.total,5);assert.equal(result.artists,2);assert.deepEqual(result.top.map(r=>[r.record.entryId,r.score,r.rank]),[['first',4.3,1],['second',4.3,1],['zero',0,3]]);
 assert.deepEqual(result.rows.map(r=>r.record.entryId),['first','second','zero','unrated1','unrated2']);assert.deepEqual(result.rows.slice(3).map(r=>[r.score,r.rank]),[[null,null],[null,null]]);assert.equal(JSON.stringify(rows),original);
});
test('Weekly and Monthly PNGs have at most five rated records, viewing is unlimited',()=>{
 const records=Array.from({length:120},(_,i)=>({entryId:String(i),id:'same',date:'2026-12-10',artist:'Artist',rating:i===119?'':'10'}));
 for(const mode of ['weekly','monthly']){const m=M.summarize(records,M.period(mode,'2026-12-11','2026-12-11'));assert.equal(m.total,120);assert.equal(m.artists,1);assert.equal(m.rows.length,120);assert.deepEqual(m.top.map(r=>r.record.entryId),['0','1','2','3','4']);assert.deepEqual(m.top.map(r=>r.rank),[1,1,1,1,1]);assert.equal(m.rows.at(-1).score,null)}
});
test('zero to five, unrated only, insufficient scored entries and missing complete dates',()=>{
 const range=M.period('monthly','2026-12-11','2026-12-11');
 for(let n=0;n<7;n++){const rows=Array.from({length:n},(_,i)=>({entryId:String(i),date:'2026-12-11',rating:String(i)}));const m=M.summarize(rows,range);assert.equal(m.rows.length,n);assert.equal(m.top.length,Math.min(5,n))}
 const result=M.summarize([{date:'2026-12-31',rating:''},{date:'2026-12-11',rating:null},{date:'2026-12'}],range);assert.equal(result.total,2);assert.equal(result.rows.length,2);assert.deepEqual(result.top,[]);
});
test('score preference survives removal of legacy Top Labels setting without archive migration',()=>{
 for(const v of [null,{},[],{version:2,score:false},{version:1,score:'false'}])assert.deepEqual(M.settings(v),{version:1,score:true});
 for(const v of [{version:1,score:false,topLabels:false},{version:1,score:false,topLabels:'old'},{version:1,score:false}])assert.deepEqual(M.settings(v),{version:1,score:false});assert.equal(M.SETTINGS_KEY,'mla-report-display-v1');
});
