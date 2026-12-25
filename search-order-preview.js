/* A/B/C comparison Preview only. Captured data are memory-only, not a product cache change. */
(()=>{'use strict';
const api=window.MMASearch,D=window.MLASearchDiagnostic,TYPES=new Set(['Album','EP','Single']);
const queries=new Map(),artists=new Map();let sessionSerial=0,method='C',currentSession=null,app=null,busy=false,buttons=[],detail,measurement;
function check(ctx){if(ctx?.isCurrent&&!ctx.isCurrent())throw new Error('Search superseded')}
function halt(){return api.previewState().halt}
function tag(ctx,s,reuse){
 const r=ctx?.diagnostic;if(!r)return;
 r.comparisonMethod=method;r.sessionId=s?.number??null;if(reuse)r.memoryReuse=true;
 if(s?.store){
  const v=s.store;r.datasets={browse:{pages:v.browse.pages,rawRows:v.browse.offset,reportedTotal:v.browse.total,complete:v.browse.complete,consistent:v.browse.consistent,uniqueEligible:v.browse.items.length},
   search:{pages:v.search.pages,rawRows:v.search.offset,reportedTotal:v.search.total,complete:v.search.complete,consistent:v.search.consistent,uniqueEligible:v.search.items.length}};
  r.AComplete=v.browse.complete&&v.browse.consistent;r.snapshotAgeMs=v.firstResponse===null?null:performance.now()-v.firstResponse;
 }
 D.touch();
}
class Pages{
 constructor(kind,store){this.kind=kind;this.store=store;this.items=[];this.seen=new Set();this.offset=0;this.total=null;this.pages=0;this.complete=false;this.consistent=true;this.pending=null;this.duplicates=0;this.excluded=0;this.creditConflicts=0;}
 address(){
  const params=this.kind==='B'?{query:`arid:${this.store.artist.id} AND (primarytype:album OR primarytype:ep OR primarytype:single)`,limit:100,offset:this.offset,fmt:'json'}:
   {artist:this.store.artist.id,inc:'artist-credits',limit:100,offset:this.offset,fmt:'json'};
  return 'https://musicbrainz.org/ws/2/release-group/?'+new URLSearchParams(params);
 }
 async step(ctx){
  check(ctx);if(this.complete)return;if(this.pending)return this.pending;
  const job=(async()=>{
   const data=await api.request(this.address(),ctx);check(ctx);
   const raw=data?.['release-groups'];if(!Array.isArray(raw))throw Object.assign(new Error('Invalid page'),{searchCode:'preview-data'});
   const n=Number(data['release-group-count']??data.count),total=Number.isFinite(n)&&n>=0?n:null;
   if(this.total!==null&&total!==null&&this.total!==total)this.consistent=false;
   if(total!==null)this.total=total;
   if(!raw.length&&this.total!==null&&this.offset<this.total){this.consistent=false;throw Object.assign(new Error('Incomplete page'),{searchCode:'preview-data'})}
   this.offset+=raw.length;this.pages++;
   if(this.store.firstResponse===null)this.store.firstResponse=performance.now();
   for(const r of raw){
    if(!r?.id)continue;
    if(this.seen.has(r.id)){this.duplicates++;continue}this.seen.add(r.id);
    if(!TYPES.has(r['primary-type'])){this.excluded++;continue}
    const ids=(r['artist-credit']||[]).flatMap(v=>v?.artist?.id?[v.artist.id]:[]);
    if(ids.length&&!ids.includes(this.store.artist.id))this.creditConflicts++;
    this.items.push(r);
   }
   this.complete=this.total!==null?this.offset>=this.total:raw.length<100;
   tag(ctx,currentSession,false);
  })();this.pending=job;
  try{await job}finally{if(this.pending===job)this.pending=null}
 }
 async need(k,ctx){while(this.items.length<k&&!this.complete){check(ctx);await this.step(ctx)}}
 async all(ctx){while(!this.complete){check(ctx);await this.step(ctx)}}
}
function remember(q){
 if(queries.has(q)){const s=queries.get(q);queries.delete(q);queries.set(q,s);return s}
 const s={number:++sessionSerial,q,identified:null,selected:null,store:null};queries.set(q,s);
 while(queries.size>5)queries.delete(queries.keys().next().value);return s;
}
function storeFor(artist){
 if(artists.has(artist.id)){const v=artists.get(artist.id);artists.delete(artist.id);artists.set(artist.id,v);return v}
 const v={artist,firstResponse:null,browse:null,search:null};v.browse=new Pages('C',v);v.search=new Pages('B',v);artists.set(artist.id,v);
 while(artists.size>5)artists.delete(artists.keys().next().value);return v;
}
function choices(q,list){
 const n=api.searchNorm(q),exact=list.filter(a=>[a.name,a['sort-name'],...(a.aliases||[]).flatMap(v=>[v.name,v['sort-name']])].some(v=>v&&api.searchNorm(v)===n));return exact.length?exact:list;
}
function state(s,kind=method){
 if(!s?.store)return null;
 const v=s.store,p=kind==='B'?v.search:v.browse;
 if(kind==='A'&&(!p.complete||!p.consistent))return null;
 if(!p.pages)return null;
 const items=kind==='A'?[...p.items].sort(api.sort):[...p.items];
 return {mode:'artist',artist:v.artist,items,offset:p.offset,exhausted:p.complete,orderKind:kind,comparisonSession:s,AComplete:v.browse.complete&&v.browse.consistent};
}
async function search(q,ctx,mode,chosen){
 if(mode!=='artist'){if(ctx.diagnostic)ctx.diagnostic.comparisonMethod='title';return api.start(q,ctx,mode)}
 const s=remember(q.trim());currentSession=s;tag(ctx,s,false);
 if(chosen){s.selected=chosen;s.store=storeFor(chosen)}
 if(!s.selected){
  if(!s.identified)s.identified=choices(q,await api.artistSearch(q,ctx));else tag(ctx,s,true);
  check(ctx);
  if(s.identified.length!==1)return {mode:s.identified.length?'candidates':'artist',candidates:s.identified,items:[],offset:0,exhausted:true};
  s.selected=s.identified[0];s.store=storeFor(s.selected);
 }
 check(ctx);const p=method==='B'?s.store.search:s.store.browse;
 const cached=state(s);
 if(cached&&(method==='A'||cached.items.length>=30||cached.exhausted)){tag(ctx,s,true);return cached}
 if(method==='A')await p.all(ctx);else await p.need(30,ctx);
 check(ctx);tag(ctx,s,false);
 const result=state(s);if(!result)throw Object.assign(new Error('A order not certified'),{searchCode:'preview-data'});
 return result;
}
async function more(next,k,ctx){
 const s=next.comparisonSession;currentSession=s;tag(ctx,s,true);
 const kind=next.orderKind,p=kind==='B'?s.store.search:s.store.browse;
 if(p.items.length<k&&!p.complete){tag(ctx,s,false);await p.need(k,ctx)}
 check(ctx);tag(ctx,s,false);return state(s,kind);
}
function cachedView(kind,ctx){
 if(ctx?.diagnostic){ctx.diagnostic.operation='switch';ctx.diagnostic.comparisonMethod=kind;ctx.diagnostic.memoryReuse=true}
 tag(ctx,currentSession,true);return state(currentSession,kind);
}
function ja(){return app?.isJapanese?app.isJapanese():document.documentElement.lang==='ja'}
function refresh(){
 const isArtist=app?.isArtist?app.isArtist():true;
 const submit=document.getElementById?.('search-btn');if(submit)submit.disabled=busy||!!halt();
 for(const b of buttons){const yes=b.dataset.orderMethod===method;b.setAttribute('aria-pressed',String(yes));b.classList.toggle('active',yes);b.style.borderColor=yes?'var(--accent)':'';b.disabled=busy||!app||!isArtist}
 if(!detail)return;
 const v=currentSession?.store,stop=halt();
 let text;
 if(!isArtist)text=ja()?'A/B/Cはアーティスト検索の比較です。':'A/B/C applies to artist searches.';
 else if(stop)text=(ja()?'取得停止：':'Requests stopped: ')+(stop.httpStatus?'HTTP '+stop.httpStatus:stop.code)+(ja()?'。切替では再送しません。':' — switching never resends.');
 else if(method==='A')text=v?.browse.complete&&v.browse.consistent?(ja()?'A：全ページ取得済み・現行順位確定':'A: all pages acquired; Production order'):v?.browse.consistent===false?(ja()?'A：取得中に件数変動／順位未確定。':'A: count changed while fetching; order not certified.'):(ja()?'A：全件未取得／順位未確定。検索で未取得分を取得。':'A: incomplete; Search fetches missing pages.');
 else {const p=method==='B'?v?.search:v?.browse;text=p?.pages?(ja()?`${method}：取得済み${p.offset}件／${p.complete?'全件':'一部'}。同じデータを再利用。`:`${method}: ${p.offset} raw rows (${p.complete?'complete':'partial'}), reused in memory.`):(ja()?`${method}：未取得。検索を押すと取得します。`:`${method}: not acquired; press Search to fetch.`)}
 detail.textContent=text;
 const report=D.snapshot(),r=report?.runs.at(-1),n=r?.summary?.apiAttempts||0;
 measurement.textContent=r?(ja()?`直近操作 ${r.comparisonMethod||method}：${r.firstResultsPaintOpportunityMs!==undefined?(r.firstResultsPaintOpportunityMs/1000).toFixed(3)+'秒':r.outcome==='running'?'測定中':'一覧未表示'} ／ API ${n}回${r.memoryReuse?' ／ 再利用あり':''}`:`Last ${r.comparisonMethod||method}: ${r.firstResultsPaintOpportunityMs!==undefined?(r.firstResultsPaintOpportunityMs/1000).toFixed(3)+'s':r.outcome==='running'?'measuring':'no list'} / ${n} API calls${r.memoryReuse?' / reused data':''}`):(ja()?'一覧表示時間と今回のAPI回数を計測します。':'Measures list display time and new API calls.');
}
function select(kind){if(!['A','B','C'].includes(kind)||!app||busy||!app.isArtist()||method===kind)return;method=kind;app.select(kind);refresh()}
function attachPanel(panel){
 const row=document.createElement('div');row.className='row';row.setAttribute('role','group');row.setAttribute('aria-label','Comparison method A B C');row.style.marginTop='8px';
 for(const k of ['A','B','C']){const b=document.createElement('button');b.type='button';b.className='btn ghost';b.dataset.orderMethod=k;b.id='order-method-'+k;b.textContent=k;b.onclick=()=>select(k);buttons.push(b);row.append(b)}
 const labels=document.createElement('div');labels.className='small muted';labels.textContent='A 種別・発売日 / B Search関連度 / C Browse取得順';labels.style.marginTop='5px';
 detail=document.createElement('p');detail.className='small';detail.id='order-completeness';detail.style.margin='8px 0 4px';
 measurement=document.createElement('p');measurement.className='small muted';measurement.id='order-measurement';measurement.style.margin='4px 0';
 const hint=document.createElement('p');hint.className='small muted';hint.style.margin='4px 0';hint.textContent='切替だけでは通信しません。取得データは同じ画面内で再利用（最大5検索）。';
 panel.append(row,labels,detail,measurement,hint);refresh();
}
window.MLAOrderPreview={search,more,cachedView,attachPanel,refresh,select,bind:value=>{app=value;refresh()},method:()=>method,isBusy:()=>busy,
 setBusy:v=>{busy=v;refresh()},halted:()=>!!halt(),tag,
 info:()=>({method,queries:queries.size,artists:artists.size,sessionId:currentSession?.number??null,AComplete:!!(currentSession?.store?.browse.complete&&currentSession.store.browse.consistent)})};
})();
