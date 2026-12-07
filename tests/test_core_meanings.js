const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {lookup,entries}=require('../core-meanings.js');
const base=path.join(__dirname,'..');
const ctx={window:{}};
for(const file of ['vocabulary.js','listening-vocabulary.js'])vm.runInNewContext(fs.readFileSync(path.join(base,file),'utf8'),ctx);
const words=new Set([...ctx.window.VOCAB,...ctx.window.LISTENING_VOCAB].map(x=>x.word));
for(const [word,core] of Object.entries(entries)){
  assert.ok(words.has(word),word+' does not belong to any current library');
  assert.ok(core.meaning.length>=8,word+' has an empty or trivial core');
  assert.ok(!core.scope||typeof core.scope==='string');
}
assert.ok(lookup('OFFICIAL').meaning.includes('权威'));
assert.ok(lookup('credit').meaning.includes('信任'));
assert.ok(lookup('charge').scope.includes('另记'));
assert.ok(lookup('bank').scope.includes('河岸'));
assert.ok(lookup('radical'));
assert.equal(lookup('mall'),null);
assert.equal(lookup('bachelor'),null);
assert.equal(lookup('constructor'),null);
console.log('Reviewed core meanings: '+Object.keys(entries).length+' of '+words.size+' distinct entries.');
