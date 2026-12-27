const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/max/static/session.js','utf8');
(async()=>{
 const listeners={},formListeners={},records=[];
 const button={disabled:true};
 const fields={username:{value:'admin'},password:{value:'synthetic-fixture-not-a-real-password'}};
 const error={textContent:''};
 let reloads=0;
 const form={elements:{namedItem:n=>fields[n]},querySelector:()=>button,addEventListener:(e,fn)=>{formListeners[e]=fn;}};
 const base='http://10.66.66.1:8888';
 const ctx={URL,Headers,location:{href:base+'/',origin:base,reload:()=>reloads++},document:{
    querySelector:s=>s==='#loginForm'?form:s==='#loginError'?error:null,
    addEventListener:(e,fn)=>{listeners[e]=fn;}
 },fetch:async(url,opts)=>{records.push([url.pathname,opts]);return {ok:true};}};
 ctx.window=ctx;vm.createContext(ctx);vm.runInContext(code,ctx);
 assert(button.disabled);listeners.DOMContentLoaded();assert(!button.disabled);
 let prevented=false;
 await formListeners.submit({preventDefault:()=>{prevented=true;}});
 assert(prevented);assert.strictEqual(records.length,1);assert.strictEqual(records[0][0],'/api/login');
 assert.strictEqual(records[0][1].method,'POST');assert.strictEqual(JSON.parse(records[0][1].body).username,'admin');
 assert.strictEqual(fields.password.value,'');assert.strictEqual(reloads,1);assert.strictEqual(error.textContent,'');
 console.log('PASS login form mock: disabled until handler, POST only, clears field, reloads');
 const review=require('./tests/r4_filter.js');
 for(const role of ['admin','viewer'])await review(role);
})().catch(e=>{console.error(e);process.exit(1);});
