/* Medan LandCheck analytical engine, generalized for GeoMedan. No demo data. */
(function(root){
'use strict';
const classes=['Pendidikan','Kesehatan','Transportasi','Ruang Terbuka'];
const colors=['#007F73','#4A6491','#AC642B','#6C813E'];
function classification(pairs,labels=classes){
 const matrix=labels.map(()=>labels.map(()=>0));
 for(const pair of pairs){const i=labels.indexOf(pair.ref),j=labels.indexOf(pair.cls);if(i<0||j<0)throw Error('Unknown class');matrix[i][j]++;}
 const rows=matrix.map(r=>r.reduce((a,b)=>a+b,0)),cols=labels.map((_,j)=>matrix.reduce((s,r)=>s+r[j],0));
 const n=rows.reduce((a,b)=>a+b,0),oa=n?matrix.reduce((s,r,i)=>s+r[i],0)/n:null;
 const pe=n?rows.reduce((s,r,i)=>s+r*cols[i],0)/(n*n):null;
 return {matrix,n,oa,pe,kappa:n&&pe<1?(oa-pe)/(1-pe):null,pa:rows.map((r,i)=>r?matrix[i][i]/r:null),ua:cols.map((r,i)=>r?matrix[i][i]/r:null)};
}
function residualMetrics(rows){
 if(!rows.length)return {n:0,rmse_x:null,rmse_y:null,rmse_2d:null,ce90_estimate:null,mean_dx:null,mean_dy:null};
 if(rows.some(r=>!Number.isFinite(r.dx)||!Number.isFinite(r.dy)))throw Error('Non-finite residual');
 const mean=values=>values.reduce((a,b)=>a+b,0)/values.length;
 const x=Math.sqrt(mean(rows.map(r=>r.dx*r.dx))),y=Math.sqrt(mean(rows.map(r=>r.dy*r.dy)));
 return {n:rows.length,rmse_x:x,rmse_y:y,rmse_2d:Math.hypot(x,y),ce90_estimate:1.5175*Math.hypot(x,y),mean_dx:mean(rows.map(r=>r.dx)),mean_dy:mean(rows.map(r=>r.dy))};
}
function escapeHTML(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function safeURL(value){try{const url=new URL(value);return ['https:','http:'].includes(url.protocol)?url.href:'#';}catch{return '#';}}
function filterFeatures(features,{search='',categories=classes,geometry='all',sample='all'}={}){
 const needle=search.trim().toLocaleLowerCase('id');
 return features.filter(f=>{const p=f.properties;return categories.includes(p.category)&&(geometry==='all'||(geometry==='area'?['Polygon','MultiPolygon'].includes(f.geometry.type):f.geometry.type===geometry))&&(sample==='all'||p[sample==='position'?'sample_position':'sample_classification'])&&(!needle||[p.name,p.id,p.category,...Object.entries(p.tags||{}).filter(([k])=>k.startsWith('addr:')).map(([,v])=>v)].join(' ').toLocaleLowerCase('id').includes(needle));});
}
const api={classes,colors,classification,residualMetrics,escapeHTML,safeURL,filterFeatures};
if(typeof module!=='undefined')module.exports=api;else root.LC=api;
})(globalThis);
