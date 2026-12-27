const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/max/static/session.js','utf8');
(async()=>{
 for(const role of ['viewer','admin']){
  const listeners={},calls=[];
  const base='http://10.66.66.1:8888';
  const ctx={URL,Headers,location:{href:base+'/',origin:base},document:{
    querySelector:s=>({content:s.includes('golden-role')?role:'synthetic-csrf'}),
    addEventListener:(e,fn,capture)=>{if(capture)listeners[e]=fn;}
  },fetch:async(url,opts)=>{calls.push([url.pathname,opts]);return {ok:true};}};
  ctx.window=ctx;vm.createContext(ctx);vm.runInContext(code,ctx);
  assert.strictEqual(ctx.goldenCanAdmin(),role==='admin');
  for(const e of ['click','submit']){
   let blocked=0;listeners[e]({target:{closest:()=>true},preventDefault:()=>blocked++,stopImmediatePropagation:()=>blocked++});
   assert.strictEqual(blocked,role==='viewer'?2:0,e);
  }
  await ctx.fetch('/api/state');
  if(role==='viewer'){
   await assert.rejects(ctx.fetch('/api/client/create',{method:'POST'}));
   await assert.rejects(ctx.fetch('/api/vpnmax/dashboard/run',{method:'POST'}));
   await assert.rejects(ctx.fetch('/client/fixture.conf'));
   await assert.rejects(ctx.fetch('/client/fixture.png'));
   assert.strictEqual(calls.length,1);
  }else await ctx.fetch('/api/client/create',{method:'POST'});
  await assert.rejects(ctx.fetch('http://evil.test/api/state'));
  await ctx.fetch('/api/logout',{method:'POST'});
  assert.strictEqual(calls.at(-1)[1].headers.get('X-Golden-CSRF'),'synthetic-csrf');
  console.log('PASS session role/capture/fetch/CSRF mock:',role);
 }
})().catch(e=>{console.error(e.stack);process.exit(1);});
