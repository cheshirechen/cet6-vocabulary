// Browser integration through a temporary local HTML fixture, with no network server.
const fs=require('node:fs');const os=require('node:os');const path=require('node:path');
const {spawnSync}=require('node:child_process');const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..');
const browser=process.argv[2]||process.env.CHROME_BIN||'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'cet6-browser-'));
const file=path.join(root,'.cet6-browser-smoke-'+process.pid+'.html');
function verify(){
 const reports=[];function check(condition,msg){if(!condition)throw new Error(msg)}
 const $=id=>document.getElementById(id),select=(id,v)=>{$(id).value=v;$(id).dispatchEvent(new Event('change'))},click=id=>$(id).click();
 const query=v=>{$('q').value=v;$('q').dispatchEvent(new Event('input'))};
 const count=()=>document.querySelectorAll('#cards article').length;
 const first=sel=>document.querySelector(sel);
 try{
  check(count()===window.VOCAB.length,'initial reading count');
  const official=first('#cards article');
  check(official.querySelector('.core-meaning')&&official.querySelector('.core-meaning').previousElementSibling.classList.contains('related'),'core meaning follows related word');
  check(official.querySelector('.core-meaning').nextElementSibling.classList.contains('detail'),'core meaning precedes dictionary');
  query('公共机构或权力主体');check(count()===1&&first('#cards h2').textContent==='official','core meaning search');query('');
  click('hide');check(getComputedStyle(first('.core-meaning')).visibility==='hidden','core meaning hidden');
  first('#cards article').click();check(getComputedStyle(first('.core-meaning')).visibility==='visible','core meaning revealed');click('hide');
  query('mall');const mall=[...document.querySelectorAll('#cards article')].find(a=>a.querySelector('h2').textContent==='mall');
  check(mall&&!mall.querySelector('.core-meaning'),'no forced core meaning');query('');
  for(const lib of ['reading','listening','total']){
   select('library',lib);if(lib!=='reading')select('scope','300');
   const n=count();check(n>0,lib+' entries');
   query(first('#cards h2').textContent);check(count()>0,'search');query('');
   const src=$('source').options[1].value;select('source',src);check(count()>0,'source');select('source','');
   click('conf');check(count()<=n,'confusion filter');click('conf');check(count()===n,'confusion reset');
   for(const order of ['added-desc','az','za','added']){select('order',order);check(count()===n,order)}
   click('hide');check($('cards').classList.contains('hidden'),'hide meaning');first('#cards article').click();check(first('#cards article').classList.contains('reveal'),'individual reveal');click('hide');
   click('wordlist');check(document.querySelectorAll('.word-only').length===n,'word list');check(!first('#cards .core-meaning'),'list only shows words');click('wordlist');
   click('listen');let word=first('.word-toggle');check(word.getAttribute('aria-pressed')==='false','listen initially hidden');word.click();check(word.getAttribute('aria-pressed')==='true','listen reveal');word.click();check(word.getAttribute('aria-pressed')==='false','listen rehide');
   let utterance;const synth=window.speechSynthesis;synth.cancel=()=>{};synth.speak=u=>{utterance=u};first('#cards .sound').click();check(utterance&&utterance.lang==='en-GB'&&utterance.text,'speech callback');click('listen');
   click('test');check(document.querySelectorAll('.test-table tbody tr').length===n,'test rows');
   for(const v of ['none','zh','en','both']){select('testdisplay',v);check(first('.test-word').getAttribute('aria-pressed')===String(v==='en'||v==='both'),'test English '+v);check(first('.test-meaning').getAttribute('aria-pressed')===String(v==='zh'||v==='both'),'test Chinese '+v)}
   select('testdisplay','none');first('.test-word').click();check(first('.test-word').getAttribute('aria-pressed')==='true'&&first('.test-meaning').getAttribute('aria-pressed')==='false','independent test mask');
   const coreRow=[...document.querySelectorAll('.test-table tbody tr')].find(r=>{const key=r.querySelector('.test-word');key.click();const word=key.textContent;key.click();return CoreMeanings.lookup(word)});
   check(coreRow,'at least one core meaning in test list');coreRow.querySelector('.view-card').click();check($('carddialog').open&&first('#dialogcontent article'),'full card');check(first('#dialogcontent .core-meaning'),'core meaning in full card');click('closedialog');check(!$('carddialog').open,'close dialog');click('test');
   reports.push(lib+': all original modes passed ('+n+' entries)');
  }
  select('library','listening');click('wordlist');for(const size of ['300','500','1000']){select('scope',size);check(document.querySelectorAll('.word-only').length===Number(size),'scope '+size)}
  select('scope','phrases');check(document.querySelectorAll('.word-only').length===LISTENING_VOCAB.filter(x=>x.kind==='phrase').length,'phrases');select('library','total');check(document.querySelectorAll('.word-only').length===new Set([...VOCAB,...LISTENING_VOCAB].map(x=>VocabLibraries.canonical(x.word))).size,'total count');
  reports.push('Top 300/500/1000, phrases and deduplication passed');
  click('wordlist');select('library','listening');select('scope','1000');query('credit');
  const credit=[...document.querySelectorAll('#cards article')].find(a=>a.querySelector('h2').textContent==='credit');
  check(credit&&credit.querySelector('.core-meaning').textContent.includes('信任'),'credit core in listening');
  select('library','total');query('radical');const radical=[...document.querySelectorAll('#cards article')].find(a=>a.querySelector('h2').textContent==='radical');
  check(radical&&radical.querySelector('.core-meaning')&&radical.querySelector('.conf').textContent.includes('racial'),'radical and previous confusion preserved');
  reports.push('Core meanings: placement, search, scope, hiding, optional omission and full card passed');
  document.documentElement.innerHTML='<body><pre id="result"></pre></body>';first('#result').textContent='PASS\n'+reports.join('\n');
 }catch(err){document.documentElement.innerHTML='<body><pre id="result"></pre></body>';first('#result').textContent='FAIL '+err.stack+'\n'+reports.join('\n')}
}
try{
 const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
 fs.writeFileSync(file,html.replace('</body>',`<script>(${verify.toString()})();</script></body>`));
 const r=spawnSync(browser,['--headless=new','--disable-gpu','--no-first-run',`--user-data-dir=${profile}`,'--dump-dom',pathToFileURL(file).href],{encoding:'utf8',windowsHide:true,timeout:90000,maxBuffer:8*1024*1024});
 if(r.error)throw r.error;
 const match=r.stdout?.match(/<pre id="result">([\s\S]*?)<\/pre>/);if(!match){console.error('No integration result:',r.stderr?.slice(-1500));process.exitCode=1}else{console.log(match[1]);if(!match[1].startsWith('PASS'))process.exitCode=1}
}finally{if(fs.existsSync(file))fs.unlinkSync(file)}
