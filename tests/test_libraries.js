const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const base=path.join(__dirname,'..');
const context={window:{}};
for(const file of ['vocabulary.js','listening-vocabulary.js']) vm.runInNewContext(fs.readFileSync(path.join(base,file),'utf8'),context);
const reading=context.window.VOCAB, listening=context.window.LISTENING_VOCAB;
const {select,canonical}=require('../libraries.js');
const snapshot=JSON.stringify(reading);
const html=fs.readFileSync(path.join(base,'index.html'),'utf8');
const embedded=html.match(/<script>\s*([\s\S]+?)<\/script>/)[1];
const embeddedContext={window:{}};vm.runInNewContext(embedded,embeddedContext);
assert.equal(JSON.stringify(embeddedContext.window.VOCAB),snapshot);
assert.equal(select(reading,listening,'reading','300'),reading);
for(const n of [300,500,1000]) assert.equal(select(reading,listening,'listening',String(n)).length,n);
assert.equal(select(reading,listening,'listening','phrases').length,listening.filter(x=>x.kind==='phrase').length);
const total=select(reading,listening,'total','all');
assert.equal(total.length,new Set(total.map(x=>canonical(x.word))).size);
for(const r of reading){
  const t=total.find(x=>canonical(x.word)===canonical(r.word));
  for(const k of Object.keys(r)) if(k!=='sources') assert.equal(JSON.stringify(t[k]),JSON.stringify(r[k]),r.word+' '+k);
  assert.ok(r.sources.every(s=>t.sources.includes(s)));
}
assert.equal(JSON.stringify(reading),snapshot);
console.log(`Pure library tests passed: ${reading.length} reading, ${listening.length} listening, ${total.length} total.`);
