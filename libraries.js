/* Library selection is a pure, non-mutating operation. */
(function (root) {
  const key = word => String(word).trim().toLowerCase().replace(/’/g,"'").replace(/\s+/g,' ');
  const canonical = word => ({center:'centre',favor:'favour',towards:'toward'}[key(word)] || key(word));
  const listeningSubset = (list, scope) => list.filter(x => {
    if (scope === 'all') return true;
    if (scope === 'phrases') return x.kind === 'phrase';
    return x.kind === 'word' && x.listening.rank <= Number(scope);
  });
  function combine(reading, listening) {
    const result = reading.slice(), index = new Map(reading.map((x,i)=>[canonical(x.word),i]));
    for (const x of listening) {
      const k = canonical(x.word);
      if (index.has(k)) {
        const i = index.get(k), original = result[i];
        result[i] = {...original, sources:[...new Set([...original.sources,...x.sources])], listening:x.listening, listeningForms:x.listeningForms, listeningWord:x.word, listeningKind:x.kind};
      } else { index.set(k,result.length); result.push(x); }
    }
    return result;
  }
  function select(reading, listening, library, scope) {
    if (library === 'reading') return reading;
    const subset = listeningSubset(listening,scope);
    return library === 'listening' ? subset : combine(reading,subset);
  }
  const api = {canonical, listeningSubset, combine, select};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.VocabLibraries = api;
})(typeof window !== 'undefined' ? window : globalThis);
