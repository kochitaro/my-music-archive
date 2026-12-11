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
test('record counts, normalized artists, null vs zero, ties, duplicate works and boundaries',()=>{
 const records=[
  {entryId:'first',id:'same',title:'A',artist:' A ',date:'2026-12-28',rating:'8.6',genre:'Jazz, jazz，Rock',label:'L, l'},
  {entryId:'second',id:'same',title:'A',artist:'a',date:'2027-01-03',rating:'8.59',genre:'Jazz',label:'L'},
  {entryId:'zero',artist:'B',date:'2026-12-31',rating:'0.0',genre:'Folk',label:''},
  {entryId:'unrated',artist:'',date:'2027-01-01',rating:'',genre:'Soul',label:'M'},
  {entryId:'null',artist:'B',date:'2027-01-01',rating:null,genre:'Pop',label:'M'},
  {entryId:'before',date:'2026-12-27',rating:'10'}, {entryId:'end',date:'2027-01-04',rating:'10'},
  {entryId:'partial',date:'2026-12',rating:'10'}, {entryId:'invalid',date:'2026-02-30',rating:'10'},
 ];
 const snapshot=JSON.stringify(records);records.forEach(Object.freeze);Object.freeze(records);
 const model=M.summarize(records,M.period('weekly','2027-01-01','2027-01-01'));
 assert.equal(model.total,5);assert.equal(model.artists,2);assert.deepEqual(model.top.map(x=>[x.record.entryId,x.score,x.rank]),[['first',4.3,1],['second',4.3,1],['zero',0,3]]);
 assert.equal(model.genreTotal,6);assert.deepEqual(model.genres.find(x=>x.name==='Jazz'),{name:'Jazz',count:2});assert.deepEqual(model.labels,[{name:'L',count:2},{name:'M',count:2}]);assert.equal(JSON.stringify(records),snapshot);
});
test('maximum 3/5 rows, competition ranks and Others use votes, not albums',()=>{
 const records=Array.from({length:8},(_,i)=>({entryId:String(i),date:'2026-12-10',artist:'Artist',rating:'10',genre:'Shared, G'+i,label:'L'+i}));
 const weekly=M.summarize(records,M.period('weekly','2026-12-11','2026-12-11')),monthly=M.summarize(records,M.period('monthly','2026-12-11','2026-12-11'));
 assert.equal(weekly.top.length,3);assert.equal(monthly.top.length,5);assert.deepEqual(monthly.top.map(x=>x.rank),[1,1,1,1,1]);assert.equal(monthly.genreTotal,16);assert.equal(monthly.genres.length,6);assert.equal(monthly.genres.at(-1).count,4);assert.equal(monthly.labels.length,5);
});
test('empty, unrated-only and absent categories, including in-period future dates',()=>{
 const range=M.period('monthly','2026-12-11','2026-12-11');assert.equal(M.summarize([],range).total,0);
 const result=M.summarize([{date:'2026-12-31',rating:''},{date:'2026-12-11'}],range);assert.equal(result.total,2);assert.deepEqual(result.top,[]);assert.equal(result.genreTotal,0);assert.deepEqual(result.labels,[]);
});
test('shared settings are strict booleans with safe defaults',()=>{
 for(const v of [null,{},[],{version:2,score:false,topLabels:false},{version:1,score:'false',topLabels:true}])assert.deepEqual(M.settings(v),{version:1,score:true,topLabels:true});
 assert.deepEqual(M.settings({version:1,score:false,topLabels:false}),{version:1,score:false,topLabels:false});assert.equal(M.SETTINGS_KEY,'mla-report-display-v1');
});
