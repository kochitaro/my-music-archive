const {test}=require('node:test'),assert=require('node:assert/strict');
const {Sim}=require('./helpers/mb-search-harness.cjs');
const baseline=require('node:fs').readFileSync(require.resolve('./fixtures/mb-search-production.js'),'utf8');
function rows(n){
 const values=Array.from({length:n},(_,i)=>({id:'r'+i,title:['同名','Same','Alpha'][i%3],
  'primary-type':['Album','EP','Single','Other'][i%4],
  ...(i%6?{'first-release-date':['2026','2026-01','2026-01-01','2099-01-01','1980'][i%5]}:{}),
  'secondary-types':i%7===0?['Live']:[],'artist-credit':[{name:'Twin'}]}));
 if(n>101)values[101]={...values[0]};return values;
}
class Catalog extends Sim{
 payload(u){
  if(u.pathname.includes('/artist/'))return super.payload(u);
  let r=this.opt.rows;const type=u.searchParams.get('type');
  if(type)r=r.filter(x=>type.split('|').includes(x['primary-type'].toLowerCase()));
  const at=Number(u.searchParams.get('offset')||0);return {count:r.length,'release-group-count':r.length,'release-groups':r.slice(at,at+100)};
 }
}
for(const n of [24,350,1600])for(const q of ['Twin','Ｔｗｉｎ','ツイン'])test('Production-identical full/prefix objects, '+n+' '+q,async()=>{
 const opt={rows:rows(n)},old=new Catalog(opt),next=new Catalog(opt);
 const a=await old.drive(old.doc('old',baseline).api.start(q,{},'artist'));
 const b=await next.drive(next.doc().api.start(q,{},'artist'));
 for(let k=30;k<a.items.length+30;k+=30)assert.equal(JSON.stringify(a.items.slice(0,k)),JSON.stringify(b.items.slice(0,k)));
 assert.equal(JSON.stringify(a.items),JSON.stringify(b.items));assert.equal(old.calls.length,next.calls.length);next.checkSafety();
});
test('Album-first admission gate: changing duplicate classification cannot match Production, so retain full browse',async()=>{
 const changing=[{id:'changed',title:'Changed','primary-type':'Other'},
 ...Array.from({length:100},(_,i)=>({id:'a'+i,title:'A'+i,'primary-type':'Album'})),
 {id:'changed',title:'Changed','primary-type':'Album','first-release-date':'2099'}];
 const s=new Catalog({rows:changing}),api=s.doc().api,original=await s.drive(api.browseArtist('a'));
 const data=await s.drive(api.request('https://musicbrainz.org/ws/2/release-group/?artist=a&type=album&limit=100&offset=0'));
 const idCandidate=data['release-groups']; // Extra album page contains the changed MBID.
 const rest=await s.drive(api.request('https://musicbrainz.org/ws/2/release-group/?artist=a&type=album&limit=100&offset=100'));
 const candidate=api.unique([...idCandidate,...rest['release-groups']]).sort(api.sort);
 assert(!original.some(r=>r.id==='changed'));assert(candidate.some(r=>r.id==='changed'));
 assert.notEqual(JSON.stringify(original.slice(0,30)),JSON.stringify(candidate.slice(0,30)));
});
