// Deterministic VM harness for local search.js; an optional source selects the
// fixed Production oracle for before/after comparisons.
// No native fetch, browser storage, user data, server, or network.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const SOURCE=fs.readFileSync(__dirname+'/../../search.js','utf8');
const KEY='mla:musicbrainz:traffic:v1';
class Sim{
 constructor(opt={}){this.opt=opt;this.t=1000000;this.id=0;this.tasks=new Map();this.state=new Map();this.lock=false;this.calls=[];this.events=[];this.bytes=0;this.active=0;this.maxActive=0;}
 later(f,ms,repeat=0){const id=++this.id;this.tasks.set(id,{at:this.t+ms,f,repeat});return id;}
 async drive(job){let result,error,done=false;job.then(v=>{result=v;done=true},e=>{error=e;done=true});
  for(let n=0;!done&&n<50000;n++){for(let i=0;i<50;i++)await Promise.resolve();if(done)break;
   const next=[...this.tasks].sort((a,b)=>a[1].at-b[1].at||a[0]-b[0])[0];if(!next)continue;const [id,x]=next;
   this.t=x.at;if(x.repeat)x.at+=x.repeat;else this.tasks.delete(id);x.f();}
  assert(done,'simulation exhausted');if(error)throw error;return result;
 }
 doc(label='A',source=SOURCE){
  const s=this,ev={},we={};let skew=0;const base={window:{addEventListener:(k,f)=>we[k]=f},document:{hidden:false,addEventListener:(k,f)=>ev[k]=f},isSecureContext:true,
   navigator:{locks:{request:async(k,o,f)=>{if(s.lock)return f(null);s.lock=true;try{return await f({})}finally{s.lock=false}}}},
   localStorage:{getItem:k=>s.state.get(k)??null,setItem:(k,v)=>{assert.equal(k,KEY);s.state.set(k,v)}},
   Date:class extends Date{static now(){return s.t+skew}},performance:{now:()=>s.t},URLSearchParams,AbortController,
   setTimeout:(f,ms)=>s.later(f,ms),clearTimeout:id=>s.tasks.delete(id),
   setInterval:(f,ms)=>s.later(f,ms,ms),clearInterval:id=>s.tasks.delete(id),
   fetch:(url,o)=>s.fetch(label,url,o)};
  vm.runInNewContext(source,base);return {api:base.window.MMASearch,base,jump:ms=>skew+=ms,hide:()=>{base.document.hidden=true;ev.visibilitychange()},show:()=>base.document.hidden=false};
 }
 fetch(doc,url,o){
  assert.equal(o.headers['User-Agent'],'MyListeningArchive/1.0 (https://mylisteningarchive.com/; mylisteningarchive@gmail.com)');
  const call={doc,url,at:this.t-1000000};this.calls.push(call);const index=this.calls.length;
  this.active++;this.maxActive=Math.max(this.maxActive,this.active);
  return new Promise((resolve,reject)=>{let settled=false;
   const finish=(err,data)=>{if(settled)return;settled=true;this.active--;if(err)reject(err);else resolve(data)};
   o.signal.addEventListener('abort',()=>finish(Error('mock abort')),{once:true});
   const status=(this.opt.statuses||[])[index-1]??200;
   if(this.opt.hang)return;
   this.later(()=>{if(settled)return;if(this.opt.offline){finish(new TypeError('simulated offline'));return;}
    const payload=this.payload(new URL(url)),bytes=Buffer.byteLength(JSON.stringify(status===200?payload:{error:'fixture'}));this.bytes+=bytes;
    finish(null,{ok:status===200,status,headers:{get:k=>k==='Retry-After'?(this.opt.retryAfter??null):null},json:async()=>payload});
   },this.opt.latency??250);
  });
 }
 payload(u){
  const o=this.opt;
  if(u.pathname.includes('/artist/')){
   if(!u.searchParams.has('query'))return {id:'fixture-artist',name:o.name||'Twin',aliases:[{name:o.alias||'ツイン'}]};
   const a={id:'fixture-artist',name:o.name||'Twin','sort-name':'Twin',...(o.omitAliases?{}:{aliases:[{name:o.alias||'ツイン'}]}),score:100};
   if(o.ambiguous)return {artists:[a,{...a,id:'other-artist'}]};
   if(o.prefixDistractor)return {artists:[a,{...a,id:'prefix-artist',name:'Twin Band','sort-name':'Twin Band',aliases:[]}]};
   return {artists:[a]};
  }
  const n=o.count??350;
  let rows=Array.from({length:n},(_,i)=>({id:'rg-'+i,title:'Work '+String(i).padStart(5,'0'),'primary-type':['Album','EP','Single','Other'][i%4],
   'first-release-date':String(1900+(i*37)%126)+'-01-01','artist-credit':[{name:o.name||'Twin'}]}));
  if(o.duplicate&&rows.length>101)rows[101]={...rows[0]};
  if(u.searchParams.has('type'))rows=rows.filter(x=>['Album','EP','Single'].includes(x['primary-type']));
  const offset=Number(u.searchParams.get('offset')||0),limit=Number(u.searchParams.get('limit')||100);
  if(u.searchParams.has('query'))rows=rows.filter(x=>['Album','EP','Single'].includes(x['primary-type']));
  return {count:rows.length,'release-group-count':rows.length,'release-groups':rows.slice(offset,offset+limit)};
 }
 checkSafety(){for(let i=1;i<this.calls.length;i++)assert(this.calls[i].at-this.calls[i-1].at>=1250,'spacing');assert(this.maxActive<=1,'serial');}
}

module.exports={Sim};
