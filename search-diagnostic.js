/* MB-SEARCH-01 diagnostic Preview only. Memory only; no network or storage API. */
(()=>{'use strict';
const BASE='b7c9dca5995d98e2fdc171114e63ab47c3cbd4d2',BUILD='mb-search-order-preview-01';
const runs=[],life=[],LIMIT=20,REQUEST_LIMIT=240;let active=null,serial=0,evicted=0;
const tick=()=>performance.now(),round=n=>Number.isFinite(n)?Math.round(n*1000)/1000:null;
const elapsed=t=>Math.max(0,tick()-t);
const err=e=>({name:['AbortError','TypeError','SyntaxError','Error','TimeoutError'].includes(e?.name)?e.name:'other',
 code:['clock','storage','unsupported','background','cancelled','waiting','cooldown','preview-http','preview-network','preview-json','preview-data'].includes(e?.searchCode)?e.searchCode:null});
function begin(mode,more,chosen){
 const r={id:++serial,mode:mode==='title'?'title':'artist',operation:more?'more':chosen?'artist-choice':'search',
  started:tick(),wallStart:Date.now(),visibilityAtStart:document.visibilityState,outcome:'running',requests:[],phases:[],renders:[],lifecycle:[],droppedRequests:0};
 runs.push(r);if(runs.length>LIMIT){runs.shift();evicted++}active=r;update();return r;
}
function request(r,address){
 if(!r)return null;
 if(r.requests.length>=REQUEST_LIMIT){r.droppedRequests++;return null}
 const u=new URL(address),artist=u.pathname.includes('/artist/'),query=u.searchParams.has('query');
 // Never retain URL, query, MBID, names, titles, archive data, or raw error messages.
 const x={id:r.requests.length+1,runId:r.id,kind:artist?(query?'artist-search':'artist-alias-lookup'):(query?(u.searchParams.get('query').startsWith('arid:')?'artist-search-page':'title-page'):u.searchParams.has('artist')?'artist-works-page':'release-credit-lookup'),
  offset:u.searchParams.has('offset')?Number(u.searchParams.get('offset')):null,started:tick(),source:'network',attempts:[]};
 r.requests.push(x);return x;
}
function attempt(x,n){
 if(!x)return null;
 const a={number:n+1,started:tick(),waits:{lock:0,interval:0,cooldown:0,publicationLock:0},polls:0,gateChecks:0,maxIntervalRemainingMs:0,maxCooldownRemainingMs:0,networkStarted:null,
  httpStatus:null,timeoutFired:false,error:null,jsonBodyDecodeMs:null,resourceTiming:null};x.attempts.push(a);return a;
}
function gate(a,at,s){
 if(!a)return;
 const i=Math.max(s.lastStartAt?s.lastStartAt+1250-at:0,0),c=s.cooldownUntil===null?null:Math.max(s.cooldownUntil-at,0);
 a.gateChecks++;a.maxIntervalRemainingMs=Math.max(a.maxIntervalRemainingMs,i);a.maxCooldownRemainingMs=c===null?null:Math.max(a.maxCooldownRemainingMs||0,c);
 a.reason=c===null||c>0&&c>=i?'cooldown':'interval';
}
function networkStart(a){if(a)a.networkStarted=tick();update()}
function networkEnd(a,response,error,address){
 if(!a||a.networkStarted===null)return;
 a.fetchToHeadersOrFailureMs??=elapsed(a.networkStarted);a.httpStatus=response?.status??null;a.responseType=response?.type??null;
 a.retryAfterVisible=response?.headers.get('Retry-After')?.slice(0,128)??null;
 a.serverDateVisible=response?.headers.get('Date')?.slice(0,128)??null;
 a.error=error?err(error):null;
 // Cross-origin detailed phases may be zero without Timing-Allow-Origin. Zero is not evidence of zero cost.
 const es=performance.getEntriesByName?.(address,'resource')||[],e=[...es].reverse().find(v=>v.startTime>=a.networkStarted-1);
 if(e){
  const detailed=e.requestStart>0&&e.responseStart>0;
  a.resourceTiming={durationMs:e.duration,detailExposed:detailed,protocol:e.nextHopProtocol||null,
   dnsMs:detailed?e.domainLookupEnd-e.domainLookupStart:null,connectMs:detailed?e.connectEnd-e.connectStart:null,
   requestToFirstByteMs:detailed?e.responseStart-e.requestStart:null,downloadMs:detailed?e.responseEnd-e.responseStart:null,
   transferBytes:e.transferSize>0?e.transferSize:null};
 }
}
function phase(r,name,start){if(r&&r.phases.length<300)r.phases.push({name,ms:elapsed(start)})}
function render(r,start,count){if(r&&r.renders.length<60)r.renders.push({domMs:elapsed(start),count,atMs:tick()-r.started})}
function images(r,root){
 if(!r)return;const imgs=[...root.querySelectorAll('img')];
 const batch={total:imgs.length,loaded:0,failed:0,pending:imgs.length,settledAfterSearchStartMs:null};r.images=batch;
 const done=ok=>{ok?batch.loaded++:batch.failed++;batch.pending--;if(!batch.pending)batch.settledAfterSearchStartMs=elapsed(r.started)};
 if(!imgs.length)batch.settledAfterSearchStartMs=elapsed(r.started);
 for(const img of imgs){if(img.complete)done(img.naturalWidth>0);else{let settled=false;const once=ok=>{if(settled)return;settled=true;done(ok)};img.addEventListener('load',()=>once(true),{once:true});img.addEventListener('error',()=>once(false),{once:true})}}
}
function outcome(r,name,e,count){if(r){r.outcome=name;r.error=e?err(e):null;r.visibleCount=count??null;r.workFinishedMs=elapsed(r.started)}}
function finish(r,isCurrent){
 if(!r)return;r.operationFinishedMs=elapsed(r.started);r.wallElapsedAtFinishMs=Date.now()-r.wallStart;
 if(r.outcome==='running')r.outcome=isCurrent()?'no-result':'superseded';
 // Observe a paint opportunity without postponing or changing the existing rendering path.
 requestAnimationFrame(()=>requestAnimationFrame(()=>{
  if(!isCurrent()){r.paintObservation='superseded';return}
  r.paintOpportunityMs=elapsed(r.started);r.paintObservation=document.hidden?'hidden':'two-animation-frames';
  if(r.outcome==='results'&&r.visibleCount>0)r.firstResultsPaintOpportunityMs=r.paintOpportunityMs;
  update();
 }));update();
}
function lifecycle(type){
 const event={type,at:tick(),wall:Date.now(),visibility:document.visibilityState};
 life.push(event);if(life.length>40)life.shift();
 for(const r of runs)if(r.lifecycle.length<40)r.lifecycle.push({type,atMs:event.at-r.started,wallElapsedMs:event.wall-r.wallStart,visibility:event.visibility});
}
function snapshot(){
 const doc=document.documentElement;
 return {schema:'MLA-MB-SEARCH-01-diagnostic-v1',productionBase:BASE,diagnosticBuild:BUILD,
  privacy:'Memory only; copied by operator. No search strings, URLs, MBIDs, records, or response bodies retained.',
  environment:{userAgent:navigator.userAgent,standalone:navigator.standalone===true||matchMedia('(display-mode: standalone)').matches,
   language:doc.lang,visibility:document.visibilityState,secureContext:isSecureContext,webLocks:!!navigator.locks?.request,clipboardAPI:!!navigator.clipboard?.writeText},
  identification:{requestedUserAgent:'MyListeningArchive/1.0 (https://mylisteningarchive.com/; mylisteningarchive@gmail.com)',wireUserAgent:'unmeasured: browser may override or remove User-Agent'},
  unmeasured:['CORS OPTIONS count/duration and request headers on the wire','CORS rejection versus generic network failure (fetch TypeError is ambiguous)',
   'pure JSON.parse time: response.json includes body download, decoding and parsing','actual displayed pixels/interaction latency: two rAF is only a paint opportunity',
   'DNS/TLS/server processing without exposed ResourceTiming/Timing-Allow-Origin','Missing Retry-After/Date: absent versus CORS-hidden is unknown',
   'CAA/image HTTP status, retry count and network-only latency; image batch uses load/error observation','other origins/documents including Production do not share this Preview origin traffic state'],
  interpretation:{units:'milliseconds unless specified',nonAdditive:'artist-identification and operation totals include API/wait/JSON; do not sum them with those components',
   waitMeaning:'actual elapsed polling sleeps, classified by dominant gate at scheduling; interval and cooldown overlap, never add remaining maxima',
   queueMeaning:'request arrival to queue callback; cache/pending sharing separate',networkMeaning:'fetch invocation to headers/failure, may include preflight/browser scheduling; JSON/body time follows',
   imageMeaning:'load/error for images currently created; lazy unloaded images remain pending; not a CAA request counter',
   noFreshnessClaim:'ResourceTiming may be unavailable until body completion; null means unmeasured',clockMeaning:'relative monotonic and wall elapsed recorded on lifecycle/finish; diagnostics never resets clock/traffic state'},
  previewPolicy:{automaticRetries:0,backgroundPrefetch:false,stop:window.MMASearch?.previewState().halt??null,memorySnapshots:'same-document comparison, up to5 queries/artists; no persistent storage'},
  evictedRuns:evicted,retainedLimit:LIMIT,requestLimitPerRun:REQUEST_LIMIT,
  runs:runs.map(r=>{
   const attempts=r.requests.flatMap(x=>x.attempts),sum=(arr,f)=>arr.reduce((s,v)=>s+(f(v)||0),0);
   return {...r,started:undefined,wallStart:undefined,wallElapsedMs:Date.now()-r.wallStart,monotonicElapsedMs:elapsed(r.started),
    summary:{logicalRequests:r.requests.length,cacheHits:r.requests.filter(x=>x.source==='cache').length,pendingShares:r.requests.filter(x=>x.source==='pending').length,
     apiAttempts:attempts.filter(a=>a.networkStarted!==null).length,retries:attempts.filter(a=>a.number>1&&a.networkStarted!==null).length,
     fetchedPages:r.requests.filter(x=>x.source==='network'&&x.kind.endsWith('-page')&&x.rows!==undefined).length,
     fetchToHeadersOrFailureMs:sum(attempts,a=>a.fetchToHeadersOrFailureMs),jsonBodyDecodeMs:sum(attempts,a=>a.jsonBodyDecodeMs),queueMs:sum(r.requests,x=>x.queueMs),
     lockWaitMs:sum(attempts,a=>a.waits.lock+a.waits.publicationLock),intervalWaitMs:sum(attempts,a=>a.waits.interval),cooldownWaitMs:sum(attempts,a=>a.waits.cooldown)},
    requests:r.requests.map(x=>({...x,started:undefined,attempts:x.attempts.map(a=>({...a,started:undefined,networkStarted:undefined,
     networkStartAfterSearchMs:a.networkStarted===null?null:a.networkStarted-r.started}))}))};
   })};
}
let panel,copyButton,note,fallback;
function update(){if(copyButton)copyButton.disabled=!runs.length;window.MLAOrderPreview?.refresh()}
function install(){
 const host=document.getElementById('search-panel');if(!host)return;
 panel=document.createElement('aside');panel.id='search-diagnostics';panel.className='panel';panel.setAttribute('aria-label','検索通信診断');
 const row=document.createElement('div');row.className='row between';panel.append(row);
 const summary=document.createElement('span');summary.textContent='A/B/C検証用Preview';summary.className='small muted';row.append(summary);
 copyButton=document.createElement('button');copyButton.type='button';copyButton.className='btn ghost';copyButton.id='copy-search-diagnostics';copyButton.textContent='診断をコピー / Copy';copyButton.disabled=true;row.append(copyButton);
 const p=document.createElement('p');p.className='small muted';p.textContent='直近20操作をメモリー内に保持。診断は再読込で消えます。';p.style.marginBottom='0';panel.append(p);
 note=document.createElement('span');note.className='small';note.setAttribute('role','status');panel.append(note);
 fallback=document.createElement('textarea');fallback.id='search-diagnostics-fallback';fallback.readOnly=true;fallback.hidden=true;fallback.setAttribute('aria-label','診断結果（コピー用）');fallback.style.cssText='width:100%;height:140px;font-size:16px';panel.append(fallback);
 copyButton.onclick=()=>{
  const report=JSON.stringify(snapshot(),(_,v)=>typeof v==='number'?round(v):v,2);
  const legacy=()=>{fallback.value=report;fallback.hidden=false;fallback.focus();fallback.select();fallback.setSelectionRange(0,report.length);
   let ok=false;try{ok=document.execCommand('copy')}catch{}note.textContent=ok?' コピーしました。':' コピーできませんでした。下のテキストを長押ししてコピーしてください。';if(ok){fallback.hidden=true;fallback.value=''}};
  // Call in the user activation stack for iOS Safari. No await before writeText.
  if(navigator.clipboard?.writeText)navigator.clipboard.writeText(report).then(()=>{note.textContent=' コピーしました。';fallback.hidden=true;fallback.value=''},legacy);else legacy();
 };host.before(panel);window.MLAOrderPreview?.attachPanel(panel);
}
const api={touch:update,tick,begin,request,attempt,gate,phase,render,images,outcome,finish,snapshot,
 active:()=>active,
 source:(x,name,linked)=>{if(x){x.source=name;if(linked)x.sharedWith={runId:linked.runId,requestId:linked.id}}},
 dequeued:x=>{if(x)x.queueMs=elapsed(x.started)},
 requestDone:(x,e)=>{if(x){x.totalMs=elapsed(x.started);x.error=e?err(e):null}},
 reason:(a,s)=>{if(a)a.reason=s},
 slept:(a,start,reason)=>{if(a){a.waits[reason||a.reason||'lock']+=elapsed(start);a.polls++}},
 networkStart,networkEnd,
 timeout:a=>{if(a)a.timeoutFired=true},
 json:(a,start,e)=>{if(a){a.jsonBodyDecodeMs=elapsed(start);if(e)a.jsonError=err(e)}},
 data:(x,d)=>{if(x){x.rows=Array.isArray(d?.['release-groups'])?d['release-groups'].length:Array.isArray(d?.artists)?d.artists.length:null;x.reportedTotal=Number(d?.['release-group-count']??d?.count)||null}},
 attemptDone:(a,e)=>{if(a){a.totalMs=elapsed(a.started);if(e)a.finalError=err(e)}}};
 // A diagnostic failure must not change search control flow.
 window.MLASearchDiagnostic=Object.fromEntries(Object.entries(api).map(([k,f])=>[k,(...args)=>{try{return f(...args)}catch{return null}}]));
 document.addEventListener('visibilitychange',()=>lifecycle('visibilitychange'));
 window.addEventListener('pagehide',()=>lifecycle('pagehide'));window.addEventListener('pageshow',()=>lifecycle('pageshow'));
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',install,{once:true});else install();
})();
