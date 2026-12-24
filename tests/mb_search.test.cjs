const {test}=require('node:test'),assert=require('node:assert/strict');
const {Sim}=require('./helpers/mb-search-harness.cjs');
const KEY='mla:musicbrainz:traffic:v1';
test('cancel queued subscription immediately, never sends stale request',async()=>{
 const s=new Sim({latency:8000}),d=s.doc(),c=new AbortController();
 const first=d.api.request('https://example.test/first');
 const second=d.api.request('https://example.test/queued',{signal:c.signal});
 s.later(()=>c.abort(),100);
 const e=await s.drive(second.catch(e=>e));assert.equal(e.searchCode,'cancelled');assert.equal(s.t,1000100);
 await s.drive(first);await s.drive(Promise.resolve());assert.equal(s.calls.length,1);
});
test('cancel inflight drains headers and keeps late Retry-After before new search',async()=>{
 const s=new Sim({latency:3000,statuses:[503],retryAfter:'8'}),d=s.doc(),c=new AbortController();
 const first=d.api.request('https://example.test/old',{signal:c.signal});s.later(()=>c.abort(),100);
 assert.equal((await s.drive(first.catch(e=>e))).searchCode,'cancelled');assert.equal(s.active,1);
 await s.drive(d.api.request('https://example.test/new'));
 assert.deepEqual(s.calls.map(c=>c.at),[0,11000]);s.checkSafety();
});
test('one cancelled consumer cannot abort another deduplicated consumer',async()=>{
 const s=new Sim({latency:3000}),d=s.doc(),c=new AbortController();
 const a=d.api.request('https://example.test/same',{signal:c.signal}),b=d.api.request('https://example.test/same');
 s.later(()=>c.abort(),100);const r=await s.drive(Promise.all([a.catch(e=>e.searchCode),b]));
 assert.equal(r[0],'cancelled');assert.equal(s.calls.length,1);s.checkSafety();
});
test('cancel retry wait stops retries but not shared deadline',async()=>{
 const s=new Sim({statuses:[503],retryAfter:'4'}),d=s.doc(),c=new AbortController();
 const old=d.api.request('https://example.test/old',{signal:c.signal});s.later(()=>c.abort(),500);
 assert.equal((await s.drive(old.catch(e=>e))).searchCode,'cancelled');
 await s.drive(d.api.request('https://example.test/new'));assert.equal(s.calls.length,2);assert(s.calls[1].at>=4250);
});
test('known unchanged traffic safely recovers forward skew under the shared lock',async()=>{
 const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));d.jump(60000);
 await s.drive(d.api.request('https://example.test/b'));assert.equal(s.calls.length,2);
 assert(s.calls[1].at>=1251);assert.notEqual(JSON.parse(s.state.get(KEY)).cooldownUntil,null);s.checkSafety();
});
test('a document sleeping before first search can recover an empty known state',async()=>{
 const s=new Sim(),d=s.doc();d.hide();d.jump(3600000);d.show();
 await s.drive(d.api.request('https://example.test/a'));assert.equal(s.calls.length,1);
});
test('changed state, null, large backward skew preserve safe suppression',async()=>{
 {const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));
  const st=JSON.parse(s.state.get(KEY));st.cooldownUntil+=10000;s.state.set(KEY,JSON.stringify(st));d.jump(60000);
  const e=await s.drive(d.api.request('https://example.test/b').catch(e=>e));assert.equal(e.searchCode,'clock');assert.equal(s.calls.length,1);}
 {const s=new Sim();s.state.set(KEY,JSON.stringify({version:1,lastStartAt:0,cooldownUntil:null}));const d=s.doc();
  const e=await s.drive(d.api.request('https://example.test/a').catch(e=>e));assert.equal(e.searchCode,'blocked');assert.equal(s.calls.length,0);assert.equal(JSON.parse(s.state.get(KEY)).cooldownUntil,null);}
 {const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));d.jump(-60000);
  const e=await s.drive(d.api.request('https://example.test/b').catch(e=>e));assert.equal(e.searchCode,'clock');assert.equal(s.calls.length,1);}
});
test('HTTP-date known before skew remains a full monotonic obligation on recovery',async()=>{
 const s=new Sim({statuses:[503],retryAfter:new Date(1020000).toUTCString()}),d=s.doc(),c=new AbortController();
 const old=d.api.request('https://example.test/old',{signal:c.signal});s.later(()=>c.abort(),500);
 await s.drive(old.catch(()=>{}));await s.drive(Promise.resolve());d.jump(60000);
 await s.drive(d.api.request('https://example.test/new'));assert(s.calls[1].at>=20000);s.checkSafety();
});
test('another clock jump during recovery fails closed with a persistent stop',async()=>{
 const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));d.jump(60000);
 s.later(()=>d.jump(60000),100);
 const e=await s.drive(d.api.request('https://example.test/b').catch(e=>e));
 assert.equal(e.searchCode,'clock');assert.equal(JSON.parse(s.state.get(KEY)).cooldownUntil,null);assert.equal(s.calls.length,1);
});
test('two documents still serialize requests including recovery',async()=>{
 const s=new Sim(),a=s.doc(),b=s.doc('B');
 await s.drive(Promise.all([a.api.request('https://example.test/a'),b.api.request('https://example.test/b')]));
 s.checkSafety();assert.equal(s.calls.length,2);
});
test('cache and derived artist memo never renew an old dependency TTL',async()=>{
 const s=new Sim(),d=s.doc();await s.drive(d.api.artistSearch('Twin'));
 s.t+=299800;await s.drive(d.api.artistSearch('Twin'));assert.equal(s.calls.length,1);
 s.t+=500;await s.drive(d.api.artistSearch('Twin'));assert.equal(s.calls.length,2);
});
test('oversized raw responses are returned but not retained as cache',async()=>{
 const s=new Sim(),d=s.doc();s.payload=()=>({large:'x'.repeat(3*1024*1024)});
 await s.drive(d.api.request('https://example.test/large'));await s.drive(d.api.request('https://example.test/large'));
 assert.equal(s.calls.length,2);s.checkSafety();
});
test('a jump between watcher ticks is caught before parsing an HTTP-date',async()=>{
 const s=new Sim({statuses:[503],retryAfter:new Date(1020000).toUTCString()}),d=s.doc();
 const payload=s.payload.bind(s);s.payload=u=>{d.jump(60000);return payload(u)};
 const e=await s.drive(d.api.request('https://example.test/a').catch(e=>e));
 assert.equal(e.searchCode,'clock');assert.equal(s.calls.length,1);assert.equal(JSON.parse(s.state.get(KEY)).cooldownUntil,null);
});
test('cancelling a recovery leaves its conservative deadline for the next search',async()=>{
 const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));d.jump(60000);
 const c=new AbortController(),old=d.api.request('https://example.test/old',{signal:c.signal});s.later(()=>c.abort(),100);
 await s.drive(old.catch(()=>{}));await s.drive(d.api.request('https://example.test/new'));
 assert.equal(s.calls.length,2);assert(s.calls[1].at>=1251);s.checkSafety();
});
test('LRU retains a fresh hot response through 181 distinct cold responses',async()=>{
 const s=new Sim({count:1}),d=s.doc();await s.drive(d.api.request('https://example.test/hot'));
 for(let i=0;i<181;i++){
  await s.drive(d.api.request('https://example.test/cold/'+i));
  if(i===89)await s.drive(d.api.request('https://example.test/hot'));
 }
 const calls=s.calls.length;await s.drive(d.api.request('https://example.test/hot'));
 assert.equal(s.calls.length,calls);s.checkSafety();
});
test('state changed outside the lock during recovery is never silently accepted',async()=>{
 const s=new Sim(),d=s.doc();await s.drive(d.api.request('https://example.test/a'));d.jump(60000);
 s.later(()=>s.state.set(KEY,JSON.stringify({version:1,lastStartAt:0,cooldownUntil:0})),100);
 const e=await s.drive(d.api.request('https://example.test/b').catch(e=>e));
 assert.equal(e.searchCode,'storage');assert.equal(s.calls.length,1);
});
test('cancelled hanging fetch drains until 20s timeout and preserves its backoff',async()=>{
 const s=new Sim({hang:true}),d=s.doc(),c=new AbortController();
 const old=d.api.request('https://example.test/old',{signal:c.signal});s.later(()=>c.abort(),100);
 await s.drive(old.catch(()=>{}));s.opt.hang=false;
 await s.drive(d.api.request('https://example.test/new'));
 assert.equal(s.calls.length,2);assert(s.calls[1].at>=22000);s.checkSafety();
});
