// Synthetic timing evidence. No real API, unchanged 1250ms/20s/30s limits.
const fs=require('node:fs'),{Sim}=require('./helpers/mb-search-harness.cjs');
const baseline=fs.readFileSync(require.resolve('./fixtures/mb-search-production.js'),'utf8');
async function measure(label,options,mode,source){
 const s=new Sim(options),d=s.doc('A',source),q=options.q||'Twin',start=s.t;
 const data=await s.drive(d.api.start(q,{},mode)),cold={modelMs:s.t-start,calls:s.calls.length,items:data.items.length};
 const warm=s.t,calls=s.calls.length;await s.drive(d.api.start(q,{},mode));s.checkSafety();
 return {label,mode,cold,warm:{modelMs:s.t-warm,calls:s.calls.length-calls}};
}
(async()=>{
 const results=[];
 for(const [version,source]of [['before',baseline],['after',undefined]])for(const [label,o,mode]of [
  ['title',{count:24},'title'],['small artist',{count:24},'artist'],['large artist',{count:1600},'artist'],
  ['alias enrichment',{count:350,q:'ツイン',omitAliases:true},'artist']]){
  results.push({version,...await measure(label,o,mode,source)});
 }
 const workingSet=[];
 for(const [version,source]of [['before',baseline],['after',undefined]]){
  const s=new Sim({count:1}),d=s.doc('A',source);await s.drive(d.api.request('https://example.test/hot'));
  for(let i=0;i<181;i++){await s.drive(d.api.request('https://example.test/cold/'+i));if(i===89)await s.drive(d.api.request('https://example.test/hot'));}
  const before=s.calls.length,at=s.t;await s.drive(d.api.request('https://example.test/hot'));s.checkSafety();
  workingSet.push({version,lastHotRequestExtraCalls:s.calls.length-before,lastHotRequestModelMs:s.t-at,totalCalls:s.calls.length});
 }
 console.log(JSON.stringify({method:'Node VM virtual time, response250ms, no DOM/CAA/real API',results,workingSet},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
