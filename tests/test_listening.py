import csv, json, sys, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_listening as b

class ListeningTests(unittest.TestCase):
    def test_raw_and_audit(self):
        manifest=json.loads((b.DIR/'source_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest),37)
        for x in manifest:
            records,_=b.parse(b.read_raw(x))
            self.assertEqual(sum(q for _,q,_ in records),25)
        audit=json.loads((b.DIR/'audit.json').read_text(encoding='utf-8'))
        self.assertEqual(audit['question_count'],925)
        self.assertEqual(audit['exact_duplicate_sets'],0)
        self.assertEqual(audit['duplicate_sections'],[])
    def test_lemma(self):
        lex=b.load_lexicon()
        for word,base in [('studies','study'),('worked','work'),('running','run'),('children','child'),('people','person'),('went','go'),('taken','take'),('said','say'),('researchers','researcher'),('news','news'),('according','according'),('better','good')]:
            self.assertEqual(b.lemma(word,lex),base,word)
    def test_counts_rank_and_cards(self):
        with (b.DIR/'word_frequency.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows),1000)
        self.assertEqual(len(rows),len({r['word'] for r in rows}))
        self.assertFalse(set(['the','a','an','but','and'])&{r['word'] for r in rows})
        last=2
        for i,r in enumerate(rows,1):
            self.assertEqual(int(r['rank']),i)
            self.assertEqual(int(r['frequency']),sum(int(r[s]) for s in 'ABC'))
            self.assertEqual(int(r['coverage']),len(r['sets'].split()))
            self.assertLessEqual(int(r['question']),int(r['frequency']))
            self.assertLessEqual(float(r['score']),last);last=float(r['score'])
        raw=(ROOT/'listening-vocabulary.js').read_text(encoding='utf-8')
        cards=json.loads(raw.split('window.LISTENING_VOCAB=',1)[1].strip().removesuffix(';'))
        self.assertEqual(len([c for c in cards if c['kind']=='word']),1000)
        for c in cards:
            self.assertTrue(c['ipa'],c['word']);self.assertTrue(c['meaning'] and '待补充' not in c['meaning'][0],c['word']);self.assertFalse(c['referenceChecked'])
        self.assertEqual([c['word'] for c in cards[:1000]],[r['word'] for r in rows[:1000]])

if __name__=='__main__': unittest.main()
