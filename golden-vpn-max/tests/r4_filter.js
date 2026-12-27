/* Run from the extracted golden-vpn-max directory. No edits to runtime files. */
const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict');
const script=fs.readFileSync(__dirname+'/../max/static/golden-final.js','utf8');
const template=fs.readFileSync(__dirname+'/../max/templates/device_manager_final.html','utf8');
assert(template.includes('data-start-view="devices"') && template.includes('/static/golden-final.js'));
async function review(role){
 const handlers={},nodes={};
 function node(id){
  return nodes[id]??={id,innerHTML:'',textContent:'',classList:{add(){},remove(){},toggle(){},contains(){return false}},dataset:{},setAttribute(){},removeAttribute(){},addEventListener(){},focus(){}};
 }
 node('dashboardApp').dataset.startView='devices';
 let state;
 const ctx={document:{readyState:'loading',getElementById:node,querySelector(){return null},querySelectorAll(){return []},body:node('body'),addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn)},Date,Intl,Math,URL,Map,Promise,localStorage:{getItem(){return null},setItem(){}},location:{hash:''},console,setInterval:()=>1,clearInterval(){},setTimeout:()=>1,clearTimeout(){},goldenCanAdmin:()=>role==='admin',fetch:async(url)=>{assert.equal(url,'/api/state');return {ok:true,json:async()=>state}}};
 ctx.window=ctx;
 vm.runInNewContext(script,ctx);
 const now=Math.floor(Date.now()/1000);
 const peers=['LIVE','RECENT','STALE','NEVER','NEVER','NEVER'].map((status,i)=>({name:'lab_'+i,public_key:'lab_'+i,ip:'192.0.2.'+(i+1),status,risk:i===1?35:0,risk_level:i===1?"HIGH":"LOW",managed:i!==1,last_seen:['0m','6m','1540m','Never','Never','Never'][i],rx:1024,tx:2048,activity_state:i===0?'ACTIVE':i<3?'IDLE':'NEVER',activity_known:true,activity_age:i<3?[0,360,92400][i]:null,last_activity_at:i<3?now-[0,360,92400][i]:null}));
 const clients=peers.filter(p=>p.managed).map(p=>({name:p.name,public_key:p.public_key,mode:'split',kind:'client'}));
 state={ok:true,observed_at:now,devices:clients,peers,profile_activity:{window:60,sample_time:now,configured:5,recent:1,unknown:0,unmanaged:1,profiles:clients.map(p=>({state:peers.find(q=>q.public_key===p.public_key).activity_state}))},summary:{peers:6,online:1,highrisk:1,high_at:35,watch_at:25},health:{ok:true,fresh:true},intelligence:{status:'PASS',sample_time:now,title:'Bình thường',details:['Backup nội bộ','WireGuard'].map(title=>({title,evidence:'fixture',status:'PASS'}))}};
 handlers.DOMContentLoaded.forEach(fn=>fn());
 await ctx.goldenFinalLoad();
 const html=()=>node('mainView').innerHTML;
 const click=async dataset=>{let b={dataset,closest(){return this},hasAttribute(){return false}};for(const f of handlers.click)await f({target:b,preventDefault(){}})};
 const rows=()=> (node('vpnProfiles').innerHTML.match(/data-vpn-row=/g)||[]).length;
 assert.equal(rows(),6);await click({dmcView:'online'});assert.equal(rows(),1);
 assert(node('vpnProfiles').innerHTML.includes('lab_0')&&!/lab_[1-5]/.test(node('vpnProfiles').innerHTML));
 await click({dmcView:'all'});assert.equal(rows(),6);
 console.log('PASS',role,'/devices shared JS renderer, 6 profiles -> ACTIVE only -> all');
 await click({view:'overview'});
 const metrics=()=>Object.fromEntries([...html().matchAll(/data-metric="([^"]+)">([^<]+)/g)].map(m=>[m[1],m[2]]));
 const expected={'peer-download':'12 KiB','peer-upload':'6 KiB','peer-total':'18 KiB','live-devices':'1/5'};
 assert.deepEqual(metrics(),expected);
 state.summary.highrisk=0;state.peers[1].rx=-1;state.peers[2].last_seen='???';await ctx.goldenFinalLoad();
 assert.deepEqual(metrics(),{...expected,'peer-upload':'—','peer-total':'—'});
 state.observed_at=now-65;await ctx.goldenFinalLoad();
 assert.equal(Object.keys(metrics()).length,4);assert(Object.values(metrics()).every(v=>v==='—'));assert(!html().includes('Máy chủ ổn'));
 console.log('PASS',role,'4 nonduplicated values, invalid RX, inconsistent high risk and stale snapshot');
}
module.exports=review;
