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
 for(const v of [null,{},[],{version:2,score:false},{version:1,score:'false'}])assert.deepEqual(M.settings(v),{version:1,score:true,releaseOnly:false});
 for(const v of [{version:1,score:false,topLabels:false},{version:1,score:false,topLabels:'old'},{version:1,score:false}])assert.deepEqual(M.settings(v),{version:1,score:false,releaseOnly:false});assert.equal(M.SETTINGS_KEY,'mla-report-display-v1');
});
test('optional release filter uses stored partial release date and preserves ranking/count definitions',()=>{
 const range=M.period('monthly','2026-12-11','2026-12-11');
 const rows=[
  {entryId:'old',date:'2026-12-01',release:'2025-12-31',rating:'10',artist:'Old'},
  {entryId:'year',date:'2026-12-01',release:'2026',rating:'8.6',artist:' A '},
  {entryId:'month',date:'2026-12-02',release:'2026-02',rating:'8.59',artist:'a'},
  {entryId:'day',date:'2026-12-03',release:'2026-02-28',rating:'0',artist:'B'},
  {entryId:'unrated',date:'2026-12-04',release:'2026',rating:'',artist:'B'},
  {entryId:'unknown',date:'2026-12-04',release:'',rating:'9',artist:'Unknown'},
  {entryId:'next',date:'2026-12-05',release:'2027',rating:'9',artist:'Next'},
  {entryId:'invalid',date:'2026-12-06',release:'2026-02-30',rating:'9',artist:'Invalid'},
  {entryId:'partial-listened',date:'2026-12',release:'2026',rating:'10',artist:'Excluded'}
 ];
 const original=JSON.stringify(rows),off=M.summarize(rows,range),on=M.summarize(rows,range,{releaseOnly:true});
 assert.equal(off.total,8);assert.equal(off.artists,6);assert.equal(off.topTitle,'Top Albums');
 assert.equal(on.total,4);assert.equal(on.artists,2);assert.equal(on.topTitle,'Top Albums (2026 Releases Only)');assert.equal(on.releaseYear,2026);
 assert.deepEqual(on.rows.map(r=>r.record.entryId),['year','month','day','unrated']);assert.deepEqual(on.rows.map(r=>[r.score,r.rank]),[[4.3,1],[4.3,1],[0,3],[null,null]]);
 assert.equal(on.top.length,3);assert.equal(JSON.stringify(rows),original);
 for(let n=0;n<8;n++){const records=Array.from({length:n},(_,i)=>({entryId:String(i),release:'2026',date:'2026-12-01',rating:'8'}));const m=M.summarize(records,range,{releaseOnly:true});assert.equal(m.total,n);assert.equal(m.rows.length,n);assert.equal(m.top.length,Math.min(n,5))}
});
test('release year comes from Monday/month start, including both year boundaries',()=>{
 for(const [mode,anchor,year] of [['weekly','2026-01-04',2025],['weekly','2027-01-03',2026],['weekly','2027-01-10',2027],['monthly','2025-11-30',2025],['monthly','2026-11-01',2026]]){
  const range=M.period(mode,anchor,'2030-01-01');assert.equal(M.targetYear(range),year);
  const m=M.summarize([{date:range.start,release:String(year)},{date:range.last,release:String(year+1)}],range,{releaseOnly:true});assert.equal(m.total,1);assert.equal(m.releaseYear,year);
 }
});
test('release preference is optional v1 field; old score choice and key are preserved',()=>{
 assert.deepEqual(M.settings({version:1,score:false}),{version:1,score:false,releaseOnly:false});
 assert.deepEqual(M.settings({version:1,score:true,releaseOnly:true}),{version:1,score:true,releaseOnly:true});
 assert.deepEqual(M.settings({version:1,score:false,releaseOnly:'true'}),{version:1,score:false,releaseOnly:false});
});
test('local calendar period and release year do not depend on timezone parsing',()=>{
 const {execFileSync}=require('node:child_process');
 const code=`const M=require('./reports-model.js');const now=new Date(2027,0,10,12);const rows=['2026-01-04','2027-01-03','2027-01-10'].map(d=>{const r=M.period('weekly',d,M.today(now));return [r.start,r.last,M.targetYear(r)]});rows.push(...['2027-01-10','2024-02-29'].map(d=>{const r=M.period('yearly',d,M.today(now));return [r.start,r.last,M.targetYear(r)]}));console.log(JSON.stringify(rows));`;
 const expected=[['2025-12-29','2026-01-04',2025],['2026-12-28','2027-01-03',2026],['2027-01-04','2027-01-10',2027],['2027-01-01','2027-12-31',2027],['2024-01-01','2024-12-31',2024]];
 for(const TZ of ['UTC','Asia/Tokyo','America/Los_Angeles','Pacific/Kiritimati','Pacific/Honolulu'])assert.deepEqual(JSON.parse(execFileSync(process.execPath,['-e',code],{cwd:require('node:path').resolve(__dirname,'..'),env:{...process.env,TZ}})),expected,TZ);
});
test('yearly periods cover complete calendar years, leap day, navigation and future exclusion',()=>{
 const current=M.period('yearly','2026-12-11','2026-12-11');assert.deepEqual(current,{mode:'yearly',start:'2026-01-01',end:'2027-01-01',last:'2026-12-31',ongoing:true,canNext:false});
 const prev=M.move(current,-1,'2026-12-11');assert.equal(prev.start,'2025-01-01');assert.equal(prev.ongoing,false);assert.equal(M.move(prev,1,'2026-12-11').start,current.start);assert.deepEqual(M.move(current,1,'2026-12-11'),current);
 assert.throws(()=>M.period('yearly','2027-01-01','2026-12-11'));assert.equal(M.period('yearly','2024-02-29','2026-12-11').last,'2024-12-31');
 const first=M.period('yearly','0001-07-01','2026-12-11');assert.equal(first.start,'0001-01-01');assert.equal(M.move(first,-1,'2026-12-11').start,first.start);
 for(const mode of ['weekly','monthly','yearly'])assert.equal(M.targetYear(M.period(mode,'2026-12-11','2026-12-11')),2026);
});
test('yearly ranking is global and top10, complete dates only, filter before all statistics',()=>{
 const rows=Array.from({length:1200},(_,i)=>({entryId:String(i),id:'duplicate-work',date:i===1199?'2026-12-31':i%2?'2026-06-30':'2026-01-01',release:i%2?'2025':'2026',artist:'Artist '+i%40,rating:i===1199?'10':i%17===0?'':String(i%11)}));
 rows.push({date:'2025-12-31',rating:'10'},{date:'2027-01-01',rating:'10'},{date:'2026',rating:'10'},{date:'2026-12',rating:'10'});
 const original=JSON.stringify(rows),range=M.period('yearly','2026-12-11','2026-12-11'),all=M.summarize(rows,range),filtered=M.summarize(rows,range,{releaseOnly:true});
 assert.equal(all.total,1200);assert.equal(all.artists,40);assert.equal(all.rows.length,1200);assert.equal(all.top.length,10);assert.equal(all.rows.at(-1).score,null);assert.equal(filtered.total,600);assert.equal(filtered.artists,20);assert.equal(filtered.top.length,10);assert(filtered.rows.every(r=>r.record.release==='2026'));assert.equal(JSON.stringify(rows),original);
 const late=M.summarize([...Array.from({length:35},(_,i)=>({entryId:'low'+i,date:'2026-01-01',rating:'2'})),{entryId:'late-best',date:'2026-12-31',rating:'10'},{entryId:'zero',date:'2026-12-31',rating:'0'},{entryId:'unrated',date:'2026-12-31',rating:''}],range);assert.equal(late.top[0].record.entryId,'late-best');assert.equal(late.rows.at(-2).score,0);assert.equal(late.rows.at(-1).score,null);
 for(let n=0;n<=11;n++){const m=M.summarize(Array.from({length:n},(_,i)=>({date:'2026-01-01',rating:'8',entryId:String(i)})),range);assert.equal(m.total,n);assert.equal(m.top.length,Math.min(n,10))}
});
