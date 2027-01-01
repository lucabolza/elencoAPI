"""Crea l'archivio cercabile dai pacchetti di AgentPopulation (CC BY 4.0), senza bisogno di un server.

Uso: python3 archivio.py CARTELLA_PACCHETTI CARTELLA_USCITA
  d/N.bin   512 schede per file, compresse: indirizzo, titolo, servizio, paese, categoria, formato
  i/N.bin   indice delle parole, diviso in 4096 file: intestazione JSON, a capo, elenchi di schede (differenze in varint)
  info.json conteggi e campione controllato
Le schede sono in ordine di qualità: prima i portali ufficiali, poi le mappe pubblicate da chiunque.
"""
import csv, gzip, glob, hashlib, json, math, os, random, re, sys, unicodedata, urllib.request
from array import array
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from netguard import urlopen

QUI = Path(__file__).parent
PARTI, BLOCCO = 4096, 512
VIA = ("fandom.com", "wiki.gg", "miraheze.org")  # enciclopedie dei fan: non sono dati pubblici
COMUNI = {"the", "of", "and", "for", "to", "in", "by", "http", "https", "www", "api", "json", "data", "di", "del", "della", "dei", "delle", "de", "la", "le", "el", "des", "du", "und", "der", "die"}


def radice(w):  # uguale a quella di motore.js
    if len(w) < 5:
        return w
    w = re.sub(r"(issimo|issima|issimi|issime)$", "", w)
    w = re.sub(r"ies$", "y", w)
    w = re.sub(r"(che|chi|ghe|ghi)$", lambda m: m[0][0], w)
    w = re.sub(r"(es|s)$", "", w)
    return re.sub(r"(i[aeoi]|[aeio])$", "", w)


def parole(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not "\u0300" <= c <= "\u036f").lower()
    for w in re.findall(r"[^\W_]+", t):
        if len(w) > 1 and w not in COMUNI and len(w) < 30 and not (w.isdigit() and len(w) != 4) and not (len(w) > 9 and re.search(r"\d", w)):
            yield radice(w)


def fnv(s):
    h = 2166136261
    for b in s.encode():
        h = (h ^ b) * 16777619 & 0xFFFFFFFF
    return h


def varint(ids):
    o, p = bytearray(), -1
    for i in ids:
        d = i - p - 1; p = i
        while d > 127:
            o.append(d & 127 | 128); d >>= 7
        o.append(d)
    return bytes(o)


def leggi(cartella):
    csv.field_size_limit(10 ** 7)
    visti, per_host, righe = set(), Counter(), []
    extra = QUI / "extra.tsv.gz"
    if extra.exists():  # voci raccolte e provate da noi: prima i dati, in fondo i server per assistenti IA
        for l in gzip.open(extra, "rt", encoding="utf-8"):
            u, t, s, c, k, f = l.rstrip("\n").split("\t")
            visti.add(hashlib.blake2b(u.encode(), digest_size=8).digest()); h = re.sub(r"^https?://([^/:?]+).*", r"\1", u); per_host[h] += 1
            righe.append(((3 + len(righe) / 1e5 if f == "mcp" else .3) + math.log2(per_host[h]) / 3, "\t".join([u, t, s, c, k, f])))
    for f in sorted(glob.glob(cartella + "/*.csv.gz")):
        for r in csv.DictReader(gzip.open(f, "rt", encoding="utf-8")):
            u = r["url"]; k = hashlib.blake2b(u.encode(), digest_size=8).digest()
            if k in visti or not u.startswith(("http://", "https://")) or r["host"].endswith(VIA):
                continue
            visti.add(k); h = r["host"]; per_host[h] += 1
            t = re.sub(r"\s+", " ", r["title"]).strip()[:150] or h
            p = (4 if re.match(r"services.*\.arcgis\.com$", h) else 1 if "arcgis" in u else 0) + (0 if r["format"] in ("json", "geojson") else .5 if r["format"] in ("csv", "xml") else 1.5)
            p += 2 if " " not in t or t.startswith("-") else 0
            righe.append((p + math.log2(per_host[h]) / 3, "\t".join([u, t, re.sub(r"\s+", " ", r["service"])[:60], r["country"], r["category"], r["format"]])))
    righe.sort()
    return [r[1] for r in righe]


def prova(url):
    try:
        q = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)"})
        with urlopen(q, timeout=20) as r:
            return bool(r.read(200).strip())
    except Exception:
        return False


if __name__ == "__main__":
    fuori = Path(sys.argv[2]); (fuori / "d").mkdir(parents=True, exist_ok=True); (fuori / "i").mkdir(exist_ok=True)
    righe = leggi(sys.argv[1]); n = len(righe); print("schede", n, flush=True)
    paesi, categorie, formati, indice = Counter(), Counter(), Counter(), defaultdict(lambda: array("I"))
    for i, l in enumerate(righe):
        u, t, s, c, k, f = l.split("\t")
        paesi[c] += 1; categorie[k] += 1; formati[f] += 1
        dominio = re.sub(r"^https?://([^/:?]+).*", r"\1", u).split(".")
        for w in {*parole(t), *parole(s), *parole(" ".join(dominio[:-1])), "cc:" + c, "k:" + k}:
            indice[w].append(i)
    for a in range(0, n, BLOCCO):
        (fuori / "d" / f"{a // BLOCCO}.bin").write_bytes(gzip.compress("\n".join(righe[a:a + BLOCCO]).encode(), 9, mtime=0))
    print("parole", len(indice), flush=True)
    parti = [[] for _ in range(PARTI)]
    for w, ids in indice.items():
        if len(ids) > 1 or len(w) > 3:
            parti[fnv(w) % PARTI].append(w)
    for p, ws in enumerate(parti):
        testa, corpo = {}, bytearray()
        for w in sorted(ws):
            b = varint(indice[w]); testa[w] = [len(corpo), len(b)]; corpo += b
        (fuori / "i" / f"{p}.bin").write_bytes(gzip.compress(json.dumps(testa, ensure_ascii=False, separators=(",", ":")).encode() + b"\n" + bytes(corpo), 6, mtime=0))
    info = {"versione": 2, "n": n, "blocco": BLOCCO, "parti": PARTI, "paesi": dict(paesi.most_common()), "categorie": dict(categorie.most_common()), "formati": dict(formati.most_common())}
    if len(sys.argv) > 3:
        campione = random.sample([l for l in righe if not l.endswith("\tmcp")], min(int(sys.argv[3]), sum(not l.endswith("\tmcp") for l in righe)))
        with ThreadPoolExecutor(64) as g:
            vive = sum(g.map(prova, [l.split("\t")[0] for l in campione]))
        info.update(campione=len(campione), vive=vive, data=datetime.now(timezone.utc).isoformat(timespec="seconds")); print("campione", vive, "su", len(campione))
    (fuori / "info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")

