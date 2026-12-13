/* Pure, read-only report periods and statistics. Versioned independently of UI. */
(function(root){
'use strict';
const insights=typeof module==='object'&&module.exports?require('./insights.js'):root.MLAInsights;
const VERSION=5,SETTINGS_KEY='mla-report-display-v1';
const pad=n=>String(n).padStart(2,'0');
function date(year,month,day){const d=new Date(0);d.setUTCHours(0,0,0,0);d.setUTCFullYear(year,month-1,day);return d}
function key(d){return String(d.getUTCFullYear()).padStart(4,'0')+'-'+pad(d.getUTCMonth()+1)+'-'+pad(d.getUTCDate())}
function parse(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return null;
 const [y,m,d]=value.split('-').map(Number);if(y<1||m<1||m>12||d<1||d>31)return null;
 const result=date(y,m,d);return key(result)===value?result:null;
}
function today(now=new Date()){return String(now.getFullYear()).padStart(4,'0')+'-'+pad(now.getMonth()+1)+'-'+pad(now.getDate())}
function addDays(value,days){const d=parse(value);if(!d)throw Error('Invalid report date');d.setUTCDate(d.getUTCDate()+days);return key(d)}
function period(mode,anchor,now=today()){
 if(!['weekly','monthly','yearly'].includes(mode)||!parse(anchor)||!parse(now))throw Error('Invalid report period');
 const d=parse(anchor);
 if(mode==='weekly')d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);else if(mode==='yearly')d.setUTCMonth(0,1);else d.setUTCDate(1);
 const start=key(d);if(start>now)throw Error('Future report period');
 const endDate=new Date(d);if(mode==='weekly')endDate.setUTCDate(endDate.getUTCDate()+7);else if(mode==='yearly')endDate.setUTCFullYear(endDate.getUTCFullYear()+1);else endDate.setUTCMonth(endDate.getUTCMonth()+1);
 const end=key(endDate),last=new Date(endDate);last.setUTCDate(last.getUTCDate()-1);
 return {mode,start,end,last:key(last),ongoing:start<=now&&now<end,canNext:end<=now};
}
function move(range,delta,now=today()){
 if(delta!==-1&&delta!==1)throw Error('Invalid report direction');
 if(delta===1&&!range.canNext)return range;
 const d=parse(range.start);if(range.mode==='weekly')d.setUTCDate(d.getUTCDate()+delta*7);else if(range.mode==='yearly')d.setUTCFullYear(d.getUTCFullYear()+delta);else d.setUTCMonth(d.getUTCMonth()+delta);
 if(d.getUTCFullYear()<1)return range;return period(range.mode,key(d),now);
}
function targetYear(range){return Number(range.start.slice(0,4))}
function summarize(records,range,{releaseOnly=false}={}){
 const releaseYear=targetYear(range);
 const selected=records.filter(r=>parse(r.date)&&r.date>=range.start&&r.date<range.end&&(!releaseOnly||insights.dateParts(r.release)?.year===releaseYear));
 // Scored order and ties are exactly the existing Insights ranking.
 const ranked=insights.scoreRanking(selected,'date').rows;
 // Archive score sorting already puts unrated records last, retaining input order.
 const unrated=selected.filter(record=>insights.recordScore(record)===null).map(record=>({record,score:null,rank:null}));
 return {range,releaseOnly,releaseYear,topTitle:'Top Albums'+(releaseOnly?' ('+releaseYear+' Releases Only)':''),total:selected.length,artists:insights.counts(selected,r=>[r.artist]).length,rows:[...ranked,...unrated],top:ranked.slice(0,range.mode==='yearly'?10:5)};
}
function settings(value){return value&&value.version===1&&typeof value.score==='boolean'?{version:1,score:value.score,releaseOnly:value.releaseOnly===true}:{version:1,score:true,releaseOnly:false}}

const api={VERSION,SETTINGS_KEY,parse,key,today,addDays,period,move,targetYear,summarize,settings};
if(typeof module==='object'&&module.exports)module.exports=api;else root.MLAReportsModel=api;
})(globalThis);
