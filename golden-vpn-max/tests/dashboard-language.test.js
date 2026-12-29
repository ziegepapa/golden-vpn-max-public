/* Exercise the actual finite translator in a small DOM fixture; not a Safari layout test. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('max/static/session.js','utf8').split('/* Same-origin RPC only.')[0];
for(const [saved,expect] of [[null,'en'],['en','en'],['de','de'],['vi','vi'],['invalid','en']]){
 const body={nodeType:1,childNodes:[],getAttribute:()=>null,closest:()=>null};
 const title={nodeType:3,data:'Tổng quan hệ thống VPN.',parentElement:body};
 const protectedParent={closest:()=>true};
 const verbatim={nodeType:3,data:'Đạt',parentElement:protectedParent};
 body.childNodes.push(title,verbatim);
 let observer;
 const c={window:{},document:{documentElement:{},body,readyState:'complete'},localStorage:{getItem:()=>saved},
  MutationObserver:class {constructor(fn){observer=fn}observe(){} }};
 vm.createContext(c);vm.runInContext(source,c);
 assert.equal(c.window.goldenLanguage(),expect);
 assert.equal(c.document.documentElement.lang,expect);
 assert.equal(title.data,({en:'VPN system overview.',de:'Übersicht des VPN-Systems.',vi:'Tổng quan hệ thống VPN.'})[expect]);
 assert.equal(verbatim.data,'Đạt');
 const translations={en:['Backup safe','Technical details','Action not confirmed.'],de:['Backup sicher','Technische Details','Aktion nicht bestätigt.'],vi:['Backup an toàn','Chi tiết kỹ thuật','Chưa xác nhận tác vụ.']};
 assert.deepEqual(['Backup an toàn','Chi tiết kỹ thuật','Chưa xác nhận tác vụ.'].map(x=>c.window.goldenTranslate(x)),translations[expect]);
 if(expect==='en')for(const raw of JSON.parse(fs.readFileSync('tests/dashboard-api-phrases.json','utf8'))){
  assert(!/[ăâđêôơưĂÂĐÊÔƠƯ\u1ea0-\u1ef9]/.test(c.window.goldenTranslate(raw)),raw);
 }
 if(observer){let node={nodeType:3,data:'Tổng quan hệ thống VPN.',parentElement:body};observer([{type:'childList',addedNodes:[node]}]);assert.equal(node.data,title.data);}
}
console.log('PASS: actual Dashboard translator EN default, VI/DE, mutation/reload preference and verbatim text');
