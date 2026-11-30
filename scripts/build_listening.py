"""Build reproducible frequency tables from the pinned CET-6 Markdown corpus.

No third-party Python dependencies. Use --download to restore original sources.
The source transcripts are for personal study; do not publish their full text.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'data/listening'
RAW = DIR / 'raw'
COMMIT = '18765366049d446df897d373f303677ba40c96fd'
SOURCE = f'https://raw.githubusercontent.com/3056810551/cet-listening/{COMMIT}/'
SECTIONS = ['CONVERSATION 1', 'CONVERSATION 2', 'PASSAGE 1', 'PASSAGE 2', 'RECORDING 1', 'RECORDING 2', 'RECORDING 3']
STOP = set('a an the and or but of to in on at for from by with as is am are was were be been being do does did done have has had having i me my mine myself you your yours yourself yourselves he him his himself she her hers herself we us our ours ourselves they them their theirs themselves it its itself this that these those there here who whom whose which what where when why how can could will would shall should may might must very just so also too yes no okay ok oh uh um ah yeah s t m d ll re ve aint isnt arent wasnt werent didnt doesnt dont po st mr mrs ms dr sir madam'.split())
# Useful connectives and high-value real words are intentionally NOT general stopwords.
PROPER = set('china chinese america american england english britain british france french germany german italy italian japan japanese australia australian europe european asia asian africa african canada canadian london paris new york washington boston california harvard oxford cambridge monday tuesday wednesday thursday friday saturday sunday january february march april june july august september october november december facebook google amazon twitter youtube instagram john james david mary smith peter tom michael jones paul george sarah bob jack ted sue alice jennifer san los angeles yorkshire'.split()) - {'march','may','august','new','san','los','english'}
STOP.update({'th','nd','rd','cannot'})
KEEP = set('news business economics physics mathematics politics means clothes goods series species glass class mass pass gas analysis crisis basis thesis status virus campus focus access process success progress address stress press express discuss across less unless thus whereas regardless despite although however therefore nevertheless meanwhile instead rather otherwise nonetheless together aside besides because since while until before after beyond among along through throughout about around without within between against during across toward towards whether not never neither nor either both several few many much more most little well better best different interesting outstanding surrounding following willing demanding convincing lasting promising underlying surprising boring exciting housing clothing earnings savings surroundings belongings headquarters proceedings findings goods thanks'.split())
IRREGULAR_GROUPS = '''be:am,is,are,was,were,been,being;have:has,had,having;do:does,did,done,doing;go:went,gone,going;get:got,gotten,getting;see:saw,seen,seeing;take:took,taken,taking;give:gave,given,giving;make:made,making;come:came,coming;run:ran,running;write:wrote,written,writing;read:reading;eat:ate,eaten;drink:drank,drunk; sleep:slept;speak:spoke,spoken;grow:grew,grown;bring:brought;buy:bought;think:thought;find:found;know:knew,known;feel:felt;leave:left;keep:kept;meet:met;lose:lost;pay:paid;sell:sold;tell:told;send:sent;sit:sat,sitting;stand:stood;wear:wore,worn;win:won,winning;begin:began,begun,beginning;choose:chose,chosen;fall:fell,fallen;hold:held;break:broke,broken;catch:caught;teach:taught;draw:drew,drawn;drive:drove,driven;fly:flew,flown;forget:forgot,forgotten;hear:heard;hide:hid,hidden;lie:lay,lain,lying;lay:laid;lead:led;ride:rode,ridden;rise:rose,risen;shake:shook,shaken;shoot:shot;sing:sang,sung;swim:swam,swum,swimming;throw:threw,thrown;understand:understood;wake:woke,woken;bear:bore,borne,born;bite:bit,bitten;blow:blew,blown;build:built;cut:cutting;hit:hitting;let:letting;put:putting;set:setting;shut:shutting;fit:fitting;deal:dealt;fight:fought;feed:fed;freeze:froze,frozen;hang:hung;lend:lent;mean:meant;seek:sought;shine:shone;steal:stole,stolen;stick:stuck;strike:struck;tear:tore,torn;sweep:swept;weep:wept;arise:arose,arisen;bind:bound;dig:dug;forgive:forgave,forgiven;withdraw:withdrew,withdrawn;child:children;person:people;man:men;woman:women;foot:feet;tooth:teeth;mouse:mice;goose:geese;ox:oxen;criterion:criteria;phenomenon:phenomena;analysis:analyses;crisis:crises;basis:bases;thesis:theses;index:indices;medium:media;datum:data;bacterium:bacteria;focus:foci;cactus:cacti;good:better,best;bad:worse,worst;far:farther,further,farthest,furthest'''
IRREGULAR = {form: base.strip() for group in IRREGULAR_GROUPS.split(';') for base, forms in [group.strip().split(':')] for form in forms.split(',')}
# Preserve independent, very common senses; no context POS tagger is claimed.
for ambiguous in ['left','found','saw','rose','lay','bound','born','thought','shot','felt','bit','read','writing','reading','better','best','further','media','data','people']:
    IRREGULAR.pop(ambiguous, None)
IRREGULAR.update({'said':'say','spent':'spend','became':'become','shown':'show','showed':'show','felt':'feel','goes':'go','others':'other','people':'person','researchers':'researcher','higher':'high','older':'old','greater':'great','longer':'long','earlier':'early','smaller':'small','larger':'large','stronger':'strong','biggest':'big','easier':'easy','younger':'young','closer':'close','highest':'high','oldest':'old','largest':'large','smallest':'small','lowest':'low','fastest':'fast','faster':'fast','lower':'low','bigger':'big','better':'good','best':'good','worse':'bad','worst':'bad','towards':'toward','center':'centre','favor':'favour'})
KEEP.update({'according','finding','thanks','latest'})
KEEP.difference_update({'better','best','findings'})
KEEP.discard('towards')
IRREGULAR.update({'emails':'email','centers':'centre','centred':'centre','centered':'centre','favors':'favour','favored':'favour','favoring':'favour','findings':'finding'})
TOKEN = re.compile(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*")
QUESTION = re.compile(r'^Q\s*(\d+)\.\s*(.+)$', re.I)
INSTRUCTION = re.compile(r'^(?:directions\b|section\s+[abc]\b|questions\s+\d+\s*(?:to|[-–])\s*\d+\s+(?:are based|refer)|now listen to (?:the following|a conversation)|this is the end of the listening)', re.I)
PHRASES = {
    'according to':'根据；按照','in fact':'事实上','as well as':'以及；也','in order to':'为了','such as':'例如','for example':'例如','for instance':'例如','at least':'至少','at most':'至多','rather than':'而不是','instead of':'代替；而不是','because of':'因为','due to':'由于','even though':'即使；尽管','even if':'即使','in addition':'此外','in addition to':'除……之外还','on the other hand':'另一方面','as a result':'因此；结果','as a result of':'由于','in terms of':'就……而言','in particular':'尤其','in general':'一般而言','in contrast':'相比之下','on average':'平均而言','at the same time':'同时','as long as':'只要','as far as':'就……而言','so far':'迄今为止','in the past':'过去','in the future':'将来','in recent years':'近年来','in the long run':'从长远来看','in the first place':'首先；一开始','in other words':'换言之','of course':'当然','a lot of':'大量','a great deal of':'大量','a number of':'许多','the number of':'……的数量','up to':'多达；取决于','more than':'超过；不只是','less than':'少于','at all':'根本','no longer':'不再','not only':'不仅','whether or not':'无论是否','as soon as':'一……就','once again':'再次','by the way':'顺便说','take place':'发生','take part in':'参加','take care of':'照料','take advantage of':'利用','take into account':'考虑到','make sure':'确保','make sense':'有意义；讲得通','make a difference':'产生影响','make use of':'利用','give up':'放弃','end up':'最终成为；结果','turn out':'结果是；证明是','turn down':'拒绝；调低','come up with':'想出','come from':'来自','carry out':'执行','find out':'查明','figure out':'弄清楚','point out':'指出','point of view':'观点','set up':'建立','look for':'寻找','look at':'看；考虑','look after':'照顾','look forward to':'期待','look into':'调查','go through':'经历；检查','go on':'继续','get rid of':'摆脱','get used to':'习惯于','deal with':'处理；涉及','depend on':'取决于','rely on':'依赖','focus on':'关注','lead to':'导致','result in':'导致','result from':'源于','contribute to':'促成；贡献','account for':'解释；占比','apply to':'适用于；申请','refer to':'提及；指的是','respond to':'回应','relate to':'与……有关','be able to':'能够','be likely to':'可能','be supposed to':'应该','be aware of':'意识到','be responsible for':'对……负责','be used to':'习惯于；被用于','be based on':'基于','be associated with':'与……相关','be involved in':'参与','be interested in':'对……感兴趣','be willing to':'愿意','be concerned about':'担心；关注','involve in':'参与','have access to':'有机会使用','pay attention to':'注意','keep in mind':'记住','in charge of':'负责','in favor of':'支持','out of':'出于；缺少','on behalf of':'代表','a variety of':'各种各样的','a range of':'一系列','a sense of':'一种……感','a lack of':'缺乏','on the basis of':'基于','with regard to':'关于','compared with':'与……相比','when it comes to':'谈到……','on the contrary':'相反','by means of':'借助','in response to':'作为对……的回应','the same as':'与……相同','as opposed to':'而不是；与……相对','in spite of':'尽管','for the sake of':'为了','in common':'共同','at risk':'处于风险中','in need':'需要帮助','in practice':'实际上；在实践中','in turn':'反过来；依次','in advance':'提前','by far':'远远；显然','at first':'起初','on purpose':'故意','in person':'亲自','in public':'公开地','at present':'目前','in place':'到位；在原处','in detail':'详细地','in short':'简而言之','of interest':'有趣的；值得关注的','in the case of':'就……而言','as a whole':'作为一个整体','in a way':'在某种程度上','to some extent':'在某种程度上','from time to time':'不时','over time':'随着时间推移','in time':'及时；最终','on time':'准时','at times':'有时','over and over':'反复','little by little':'逐渐地','day to day':'日常的'
}

def git_blob(data: bytes) -> str:
    return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()

def read_raw(entry, download=False):
    path = RAW / (entry['id']+'.md')
    if not path.exists() and download:
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SOURCE+entry['path'], timeout=60) as response:
            data = response.read()
        if git_blob(data) != entry['sha']:
            raise ValueError(f'{entry["id"]}: downloaded blob hash differs')
        path.write_bytes(data)
    raw = path.read_bytes()
    # Text-transfer tools may normalize LF or append a terminal newline.
    candidates = [raw, raw.replace(b'\r\n', b'\n')]
    candidates += [v[:-1] for v in candidates if v.endswith(b'\n')]
    found = next((v for v in candidates if git_blob(v) == entry['sha']), None)
    if found is None:
        raise ValueError(f'{path}: blob hash mismatch')
    return found.decode('utf-8-sig')

def parse(text):
    seen, questions, records, ignored = [], [], [], []
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line: continue
        if line.startswith('## '):
            title = line[3:].upper().strip()
            if title not in SECTIONS: raise ValueError(f'Unexpected heading {title}')
            seen.append(title)
            section = 'A' if title.startswith('CONVERSATION') else 'B' if title.startswith('PASSAGE') else 'C'
            continue
        if section is None or INSTRUCTION.match(line):
            ignored.append(line)
            continue
        match = QUESTION.match(line)
        if match:
            questions.append(int(match[1]))
            records.append((section, True, match[2]))
        else:
            line = re.sub(r'^(?:[MW]:\s*|\d+\.\s*)', '', line)
            records.append((section, False, line))
    if seen != SECTIONS or questions != list(range(1,26)):
        raise ValueError(f'Invalid set: headings={seen}, question numbers={questions}')
    for section, expected in [('A',8),('B',7),('C',10)]:
        if sum(s==section and q for s,q,_ in records) != expected:
            raise ValueError(f'{section}: wrong question count')
    return records, len(ignored)

def load_lexicon():
    result = {}
    with (DIR/'lexicon.tsv').open(encoding='utf-8') as f:
        for word, ipa, meaning, source in csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            result[word] = {'ipa': ipa, 'meaning': meaning, 'source': source}
    if (DIR/'overrides.json').exists():
        for word, values in json.loads((DIR/'overrides.json').read_text(encoding='utf-8')).items():
            result.setdefault(word,{'ipa':'','meaning':'','source':'manual'}).update(values)
    return result

def lemma(word, lex):
    if word in KEEP: return word
    if word in IRREGULAR: return IRREGULAR[word]
    if word in STOP: return word
    def known(w, pos=None):
        return len(w)>1 and w in lex and (not pos or re.search(r'(?<![a-z])'+pos+r'\.', lex[w]['meaning']))
    candidates = []
    if word.endswith('ies'): candidates.append((word[:-3]+'y', 'n|v|vt|vi'))
    if word.endswith('ves'): candidates.extend([(word[:-3]+'f','n'),(word[:-3]+'fe','n')])
    if word.endswith('ied'): candidates.append((word[:-3]+'y','v|vt|vi'))
    if word.endswith('ing') or word.endswith('ed'):
        suffix = 'ing' if word.endswith('ing') else 'ed'
        stem = word[:-len(suffix)]
        if stem.endswith('y') and suffix=='ing': candidates.append((stem[:-1]+'ie','v|vt|vi'))
        if len(stem)>2 and stem[-1]==stem[-2]: candidates.append((stem[:-1],'v|vt|vi'))
        candidates.extend([(stem,'v|vt|vi'),(stem+'e','v|vt|vi')])
    if word.endswith('es') and re.search(r'(?:s|x|z|ch|sh|o)es$',word): candidates.append((word[:-2],'n|v|vt|vi'))
    if word.endswith('s') and not word.endswith(('ss','us','is','ous','ics')): candidates.append((word[:-1],'n|v|vt|vi'))
    for w,p in candidates:
        if known(w, '(?:'+p+')'): return IRREGULAR.get(w,w)
    return word

def normalized_tokens(text):
    for m in TOKEN.finditer(text):
        raw = m[0].replace('’', "'")
        word = raw.lower()
        if word=='cannot':
            yield 'can',raw; yield 'not','not'; continue
        # Don't turn contractions into spurious words like "don" or "t".
        if word.endswith("n't"):
            base = {"can't":"can","won't":"will","shan't":"shall","ain't":"be"}.get(word,word[:-3])
            yield base, raw; yield 'not', 'not'; continue
        if "'" in word:
            word = re.sub(r"'(?:s|re|ve|d|ll|m)$",'',word)
        if word: yield word, raw

def rank_rows(rows, total_sets):
    max_f = max((r['frequency'] for r in rows), default=1)
    for r in rows:
        r['score'] = round(.6*math.log1p(r['frequency'])/math.log1p(max_f)+.4*r['coverage']/total_sets, 8)
    rows.sort(key=lambda r:(-r['score'],-r['coverage'],-r['frequency'],r['word']))
    for i,r in enumerate(rows,1): r['rank']=i
    return rows

def collect(corpus, lex):
    caps = collections.defaultdict(collections.Counter)
    for _, records in corpus:
        for _, _, text in records:
            for word, raw in normalized_tokens(text):
                caps[word]['lower' if raw.islower() else 'capital'] += 1
    def excluded(word):
        if len(word)<2 or word in STOP or word in PROPER: return True
        c=caps[word]
        return c['capital']>0 and c['lower']==0 and word not in lex
    def bucket():
        return {'A':0,'B':0,'C':0,'question':0,'sets':set(),'forms':collections.Counter()}
    counts, phrases = collections.defaultdict(bucket), collections.defaultdict(bucket)
    def add(b, section, question, id_, n, form):
        b[section]+=n; b['question']+=n if question else 0; b['sets'].add(id_); b['forms'][form]+=n
    # Phrase matching uses token boundaries and lemmatized verbs, not cross-line joins.
    phrase_match = collections.defaultdict(list)
    for phrase in PHRASES:
        words=tuple(phrase.split()); phrase_match[words[0]].append((phrase,words))
    for id_, records in corpus:
        for section, question, text in records:
            for word,_ in normalized_tokens(text):
                base=lemma(word,lex)
                if excluded(word) or excluded(base): continue
                add(counts[base], section, question, id_, 1, word)
            for sentence in re.split(r'(?<=[.!?;])\s+',text):
                words=[lemma(word,lex) for word,_ in normalized_tokens(sentence)]
                for i,base in enumerate(words):
                    for phrase,seq in phrase_match.get(base,[]):
                        if tuple(words[i:i+len(seq)])==seq: add(phrases[phrase],section,question,id_,1,phrase)
    def record(word,b):
        return {'word':word,'frequency':b['A']+b['B']+b['C'],'coverage':len(b['sets']),'A':b['A'],'B':b['B'],'C':b['C'],'question':b['question'],'sets':sorted(b['sets']),'forms':dict(b['forms'].most_common())}
    rows=rank_rows([record(w,b) for w,b in counts.items()],len(corpus))
    phrase_rows=rank_rows([record(w,b) for w,b in phrases.items() if len(b['sets'])>=2 and b['A']+b['B']+b['C']>=3],len(corpus))
    return rows, phrase_rows

def dump(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def build(download=False):
    manifest=json.loads((DIR/'source_manifest.json').read_text(encoding='utf-8'))
    if len(manifest)!=37 or len({x['id'] for x in manifest})!=37: raise ValueError('Expected 37 unique sets')
    lex=load_lexicon(); corpus=[]; audit=[]; hashes={}; section_hashes={}; repeated=[]; sections_seen=[]; near=[]
    for entry in manifest:
        content=read_raw(entry,download); records,ignored=parse(content)
        id_=entry['id']; corpus.append((id_,records))
        normalized=' '.join(' '.join(TOKEN.findall(t.lower())) for _,_,t in records)
        digest=hashlib.sha256(normalized.encode()).hexdigest()
        if digest in hashes: raise ValueError(f'Duplicate sets {id_} and {hashes[digest]}')
        hashes[digest]=id_
        for part in re.split(r'^## ',content,flags=re.M)[1:]:
            title,*lines=part.splitlines(); label=f'{id_} {title.strip()}'
            body=' '.join(TOKEN.findall(' '.join(line.strip() for line in lines if not QUESTION.match(line.strip())).lower()))
            h=hashlib.sha256(body.encode()).hexdigest()
            if h in section_hashes: repeated.append([section_hashes[h],label])
            section_hashes[h]=label
            tokens=body.split(); shingle=set(zip(*(tokens[i:] for i in range(5))))
            for old_label,old_shingle in sections_seen:
                if not shingle or not old_shingle: continue
                ratio=len(shingle&old_shingle)/len(shingle|old_shingle)
                if ratio>=.85: near.append({'first':old_label,'second':label,'jaccard':round(ratio,4)})
            sections_seen.append((label,shingle))
        audit.append({'id':id_,'sections':7,'questions':sum(q for _,q,_ in records),'body_lines':sum(not q for _,q,_ in records),'ignored_lines':ignored,'tokens':sum(1 for _,_,t in records for _ in normalized_tokens(t)),'sha256_normalized':digest})
    rows, phrases=collect(corpus,lex)
    dump(DIR/'audit.json',{'source_commit':COMMIT,'set_count':len(corpus),'question_count':sum(x['questions'] for x in audit),'exact_duplicate_sets':0,'duplicate_sections':repeated,'near_duplicate_sections':near,'near_duplicate_method':'5-token shingle Jaccard >= 0.85, body only','sets':audit})
    with (DIR/'word_frequency.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['rank','word','frequency','coverage','A','B','C','question','score','sets','forms']);writer.writeheader()
        for r in rows: writer.writerow({**r,'sets':' '.join(r['sets']),'forms':json.dumps(r['forms'],ensure_ascii=False)})
    dump(DIR/'phrase_frequency.json',phrases)
    # Reviewable optional corrections (author-written, not claimed as dictionary quotes).
    overrides_path=DIR/'overrides.json'
    overrides=json.loads(overrides_path.read_text(encoding='utf-8')) if overrides_path.exists() else {}
    def card(r,phrase=False):
        word=r['word']; d=lex.get(word,{}); override=overrides.get(word,{})
        if phrase:
            ipa=' '.join(lex.get(w,{}).get('ipa','') for w in word.split()).strip() if all(lex.get(w,{}).get('ipa') for w in word.split()) else ''
            meaning='phr. '+PHRASES[word]
        else:
            ipa=d.get('ipa',''); meaning=d.get('meaning','')
        meaning=override.get('meaning',meaning); ipa=override.get('ipa',ipa)
        # Keep compact POS-separated Chinese senses; never fill the Kingsoft field.
        meanings=re.split(r'\s+(?=(?:n|v|vt|vi|adj|adv|prep|conj|int|pron|num|phr|art)\.)',meaning) if meaning else ['释义待补充，请查询词典']
        return {'word':word,'ipa':ipa,'meaning':meanings,'roots':[],'confusion':'','forms':'','sources':['听力 · '+s for s in r['sets']],'dictionaryLabel':'剑桥英汉词典查询','referenceChecked':False,'listening':{k:v for k,v in r.items() if k not in ('word','sets','forms')},'listeningForms':r['forms'],'kind':'phrase' if phrase else 'word','glossNote':'学习释义：词表整理或人工补充，未逐项核对权威词典。','ipaNote':'参考音标，未逐项核验。'}
    cards=[card(r) for r in rows[:1000]]+[card(r,True) for r in phrases]
    (ROOT/'listening-vocabulary.js').write_text('/* Generated by scripts/build_listening.py; do not edit directly. */\nwindow.LISTENING_VOCAB='+json.dumps(cards,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    print(f'{len(corpus)} sets, {sum(x["questions"] for x in audit)} questions, {len(rows)} words, {len(phrases)} phrases. Top 1000: missing gloss {sum("待补充" in x["meaning"][0] for x in cards[:1000])}, missing IPA {sum(not x["ipa"] for x in cards[:1000])}.')
    print('Exact duplicate sections:',repeated,'Near duplicates:',near)
    print('Top 30:',[(r['word'],r['frequency'],r['coverage']) for r in rows[:30]])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--download',action='store_true');build(parser.parse_args().download)
