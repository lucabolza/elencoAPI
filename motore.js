/* Motore di ricerca di Ronzapi: capisce frasi, sinonimi italiani e inglesi, errori di battitura e richieste come «senza chiave». */
function creaMotore(righe, categorie, testoSinonimi) {
  const norma = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const parole = s => norma(s).replace(/['’]/g, ' ').match(/[a-z0-9]+/g) || [];
  const VUOTE = new Set(('il lo la i gli le l un uno una di del dello della dei degli delle d a ad al allo alla ai agli alle da dal dalla dai in nel nella nei con su sul sulla per tra fra e ed o che chi cui come dove quando quanto quale quali cosa mi ti si ci vi ne non piu molto anche se sono sei siamo essere ho hai ha abbiamo hanno avere voglio vorrei serve servono servirebbe cerco cerca cercare cercami trova trovare trovami trovi dammi mostra mostrami vedere sapere conoscere ottenere avere fare fa fammi usare creare qualche qualcosa oggi domani adesso generare genera fare controllare controlla verificare verifica tutti tutte tutto ogni mio mia miei mie tuo sito app dati dato informazioni info api apis servizio servizi gratis gratuita gratuite gratuito gratuiti free libera libere ' +
    'the an of to for with on at by from and or is are be i me my want need needs looking find show get give which what how where when that this some any all about data information service').split(' '));
  const FRASI = [['partita iva', 'partitaiva'], ['partite iva', 'partitaiva'], ['codice fiscale', 'codicefiscale'], ['codici fiscali', 'codicefiscale'], ['serie a', 'seriea'], ['serie tv', 'serietv'], ['formula 1', 'formula1'], ['formula uno', 'formula1'], ['regno unito', 'regnounito'], ['stati uniti', 'statiuniti'], ['paesi bassi', 'paesibassi'], ['fuso orario', 'fusoorario'], ['che ore sono', 'fusoorario'], ['codice a barre', 'codiceabarre'], ['codici a barre', 'codiceabarre'], ['intelligenza artificiale', 'intelligenzaartificiale'], ['artificial intelligence', 'intelligenzaartificiale'], ['testi delle canzoni', 'testicanzoni'], ['testi di canzoni', 'testicanzoni'], ['testi canzoni', 'testicanzoni'], ['dark web', 'darkweb'], ['deep web', 'darkweb'], ['open data', 'opendata'], ['smart working', 'smartworking'], ['pubblica amministrazione', 'pubblicaamministrazione'], ['articoli scientifici', 'articoliscientifici'], ['qualita dell aria', 'aria'], ['qualita aria', 'aria'], ['air quality', 'aria'], ['che tempo fa', 'meteo'], ['short url', 'shorturl'], ['qr code', 'qrcode'], ['video giochi', 'videogiochi']];
  const INTENTI = [
    ['nokey', /\b(senza (la |una |api |alcuna )?(chiave|key|registrazione|registrarsi|registrarmi|iscrizione|account|login)|no[ -]?(key|auth|sign ?up|login)|without (a |an |any )?(key|account|sign ?up|registration)|keyless)\b/g],
    ['su', /\b(funzionant[ei]|funzionano|che funziona|attiv[aei]|working|live now)\b/g],
    ['ok', /\b(con (un |l |gli )?esempi[o]?|with (an )?examples?|pront[aei] da (usare|copiare))\b/g],
    ['cors', /\b((da|dal|nel) browser|frontend|front end|cors|from (the )?browser)\b/g],
    ['veloci', /\b(veloc[ei]|velocissim[aei]|rapid[aei]|fast(est)?)\b/g]];
  const radice = w => w.length < 5 ? w : w.replace(/(issimo|issima|issimi|issime)$/, '').replace(/(ies)$/, 'y').replace(/(che|chi|ghe|ghi)$/, m => m[0]).replace(/(es|s)$/, '').replace(/(i[aeoi]|[aeio])$/, '');
  const LUOGHI = new Set('roma milano napoli torino palermo genova bologna firenze bari catania venezia verona messina padova trieste brescia parma modena cagliari perugia trento bolzano londra parigi berlino madrid barcellona vienna lisbona tokyo'.split(' '));
  const SIN = {}; let paesi = false;
  for (const r of testoSinonimi.split('\n')) {
    if (r.startsWith('# paesi')) paesi = true;
    if (!r.includes('>') || r[0] == '#') continue;
    const [a, b] = r.split('>'), t = b.trim().split(/\s+/);
    for (const k of paesi ? [...a.trim().split(','), ...t] : a.split(',')) { const s = SIN[k.trim()] ||= new Set(); t.forEach(x => s.add(x)); if (paesi) LUOGHI.add(k.trim()) }
  }
  const SINR = {}; for (const k in SIN) SINR[radice(k)] ||= SIN[k];
  // indice: parola -> Map(riga -> peso del campo)
  const IDX = new Map(), N = righe.length, nomi = [];
  const metti = (w, i, p) => { let m = IDX.get(w); if (!m) IDX.set(w, m = new Map()); if ((m.get(i) || 0) < p) m.set(i, p) };
  righe.forEach((r, i) => {
    nomi[i] = norma(r[1]);
    const c = categorie[r[0]] || [];
    parole(r[1]).forEach(w => metti(w, i, 10)); metti(parole(r[1]).join(''), i, 10);
    String(r[1]).split(/(?<=[a-z])(?=[A-Z])|[^A-Za-z0-9]+/).forEach(w => w && metti(norma(w), i, 8));
    parole(r[3]).forEach(w => metti(w, i, 5)); parole(r[8]).forEach(w => metti(w, i, 5));
    parole((c.it || '') + ' ' + (c.en || '')).forEach(w => VUOTE.has(w) || metti(w, i, 3));
    parole((c.dit || '') + ' ' + (c.den || '')).forEach(w => VUOTE.has(w) || metti(w, i, 1));
  });
  const VOC = [...IDX.keys()], PER = new Map();
  for (const w of VOC) { const k = w.slice(0, 2); PER.has(k) ? PER.get(k).push(w) : PER.set(k, [w]) }
  const NOTE = new Set([...VOC.filter(w => w.length > 3 && !/\d/.test(w)), ...Object.keys(SIN)]);
  const distanza = (a, b, max) => {
    if (Math.abs(a.length - b.length) > max) return 9;
    let p2 = [], p = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const c = [i]; let m = i;
      for (let j = 1; j <= b.length; j++) {
        c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] != b[j - 1]));
        if (i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1);
        m = Math.min(m, c[j]);
      }
      if (m > max) return 9; p2 = p; p = c;
    }
    return p[b.length];
  };
  const simili = (w, esatto) => { // parole dell'indice collegate a w, con quanto contano
    const o = new Map(), rw = radice(w), dai = (x, p) => { if ((o.get(x) || 0) < p) o.set(x, p) };
    for (const x of PER.get(w.slice(0, 2)) || []) {
      if (x == w) dai(x, 1);
      else if (w.length > 3 && radice(x) == rw && (x.length == w.length || w.length > 5 || /s$/.test(x + ' ' + w) || /s$/.test(w))) dai(x, .9);
      else if (!esatto && w.length > 2 && x.startsWith(w)) dai(x, w.length > 3 ? .7 : .45);
      else if (!esatto && rw.length > 4 && x.startsWith(rw)) dai(x, .5);
    }
    return o;
  };
  const collegate = w => {
    const o = simili(w, LUOGHI.has(w)), s = SIN[w] || (w.length > 3 && SINR[radice(w)]);
    if (s) for (const t of s) for (const [x, p] of simili(t, true)) { const v = p * .85; if ((o.get(x) || 0) < v) o.set(x, v) }
    return o;
  };
  const correggi = w => {
    if (w.length < 4 || /\d/.test(w)) return null;
    const max = w.length > 7 ? 2 : 1; let best = null, bd = 9, bf = 0;
    for (const x of NOTE) {
      if (Math.abs(x.length - w.length) > max) continue;
      const d = distanza(w, x, max); if (d > max) continue;
      const f = (SIN[x] ? 60 : 0) + (IDX.get(x)?.size || 0) + (x[0] == w[0] ? 25 : 0);
      if (d < bd || d == bd && f > bf) best = x, bd = d, bf = f;
    }
    return best;
  };
  const PAESI = { italia: 'IT', francia: 'FR', germania: 'DE', spagna: 'ES', inghilterra: 'GB', america: 'US', svizzera: 'CH', austria: 'AT', portogallo: 'PT', olanda: 'NL', belgio: 'BE', svezia: 'SE', norvegia: 'NO', danimarca: 'DK', finlandia: 'FI', polonia: 'PL', grecia: 'GR', turchia: 'TR', ucraina: 'UA', russia: 'RU', giappone: 'JP', cina: 'CN', corea: 'KR', india: 'IN', brasile: 'BR', argentina: 'AR', messico: 'MX', canada: 'CA', australia: 'AU', europa: 'EU' };
  const CODICE = {}; for (const r of testoSinonimi.split('# paesi')[1].split('\n')) { const [a, b] = r.split('>'), k = a.split(',')[0].trim(); if (PAESI[k]) for (const x of [...a.trim().split(','), ...b.trim().split(/\s+/)]) CODICE[x] ||= PAESI[k] }
  const prepara = domanda => { let q = ' ' + parole(domanda).join(' ') + ' '; for (const [, re] of INTENTI) q = q.replace(re, ' '); for (const [a, b] of FRASI) q = q.replace(new RegExp(' ' + a + ' ', 'g'), ' ' + b + ' '); return [...new Set(q.split(' ').filter(x => x.length > 1 && !VUOTE.has(x)))] };
  return {
    // per l'archivio: parole da cercare, con le equivalenti, e paesi nominati
    termini(domanda) {
      const paesi = [], gruppi = [];
      for (const w of prepara(domanda).slice(0, 8)) {
        if (CODICE[w] && w != 'us') { paesi.push(CODICE[w]); continue }
        let x = w, s = SIN[w] || (w.length > 3 && SINR[radice(w)]); if (!s && !IDX.has(w)) { const y = correggi(w); if (y && SIN[y]) s = SIN[y] }
        gruppi.push([...new Set([x, ...(s || [])].map(radice))]);
      }
      return { paesi: [...new Set(paesi)], gruppi };
    },
    norma, cerca(domanda) {
      let q = ' ' + parole(domanda).join(' ') + ' '; const intenti = [], correzioni = [], mostra = new Set();
      for (const [k, re] of INTENTI) { re.lastIndex = 0; if (re.test(q)) { q = q.replace(re, ' '); intenti.push(k) } }
      const grezza = q.trim().replace(/\s+/g, ' ');
      for (const [a, b] of FRASI) q = q.replace(new RegExp(' ' + a + ' ', 'g'), ' ' + b + ' ');
      let w = [...new Set(q.split(' ').filter(Boolean))]; const utili = w.filter(x => !VUOTE.has(x)); if (utili.length) w = utili; else if (w.every(x => VUOTE.has(x)) && !w.some(x => nomi.includes(x))) w = [];
      const punti = new Map(), trovate = new Map(), nelLuogo = new Set(); let luogoDetto = '';
      w = w.slice(0, 10).map(x => {
        let c = collegate(x);
        if (!c.size) { const y = correggi(x); if (y) { correzioni.push([x, y]); c = collegate(y); x = y } }
        return [x, c, LUOGHI.has(x)];
      });
      const utiliW = w.filter(x => x[1].size), soggetti = utiliW.filter(x => !x[2]).length;
      for (const [x0, c, luogo] of utiliW) { if (luogo && soggetti && SIN[x0]) luogoDetto = x0;
        const qui = new Map(); let forti = 0; for (const x of c.keys()) for (const q of IDX.get(x).values()) if (q > 1) forti++; const deboli = forti < 3;
        for (const [x, p] of c) { if (x.length > 2) mostra.add(x); for (const [i, peso] of IDX.get(x)) { if (peso == 1 && !deboli) continue; const v = p * Math.sqrt(peso); if ((qui.get(i) || 0) < v) qui.set(i, v) } }
        const idf = Math.log(1 + N / qui.size);
        for (const [i, v] of qui) { punti.set(i, (punti.get(i) || 0) + v * idf); if (luogo && soggetti) nelLuogo.add(i); if (!luogo || !soggetti) trovate.set(i, (trovate.get(i) || 0) + 1) }
      }
      // i luoghi danno punti ma non escludono; gli altri termini servono tutti, salvo pochi risultati
      const tot = soggetti || utiliW.length; let piene = 0; for (const n of trovate.values()) if (n == tot) piene++;
      const minimo = piene >= 6 || tot < 2 ? tot : tot - 1, esiti = [];
      for (const [i, n] of trovate) {
        if (n < minimo) continue;
        let v = punti.get(i) * (n == tot ? 1 : .35);
        if (grezza && nomi[i] == grezza) v += 200; else if (grezza.length > 2 && nomi[i].startsWith(grezza)) v += 12; else if (grezza.length > 3 && nomi[i].includes(grezza)) v += 6;
        esiti.push([i, v, n == tot]);
      }
      const nPiene = esiti.filter(x => x[2]).length;
      return { vuota: !w.length, esiti: new Map(esiti), intenti, correzioni, piene: nPiene, luogo: luogoDetto, nelLuogo, parziali: new Set(esiti.filter(x => !x[2]).map(x => x[0])), ignorate: w.filter(x => !x[1].size).map(x => x[0]), mostra: [...mostra] };
    }
  };
}
if (typeof module != 'undefined') module.exports = creaMotore;
