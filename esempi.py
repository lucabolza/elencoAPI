"""Salva in esempi.json una versione abbreviata della risposta di ogni esempio, se manca ancora."""
import csv, json, os, re, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as Scaduto
from pathlib import Path
from netguard import urlopen
from urllib.parse import urlparse

QUI = Path(__file__).parent
AGENTE = "Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)"
_host, _blocco = {}, threading.Lock()


def corto(v, livello=0):
    if isinstance(v, str):
        return v if len(v) <= 60 else v[:57] + "…"
    if isinstance(v, list):
        return [corto(v[0], livello + 1)] + (["…"] if len(v) > 1 else []) if v else v
    if isinstance(v, dict):
        voci = list(v.items()); m = 9 if livello < 2 else 4
        o = {k: corto(x, livello + 1) for k, x in voci[:m]}
        if len(voci) > m:
            o["…"] = "…"
        return o
    return v


def approved_samples(path):
    if not path.exists():
        return set()
    with path.open(encoding="utf-8",newline="") as stream:
        return {r["url"] for r in csv.DictReader(stream,delimiter="\t")
                if r.get("approved")=="yes" and r.get("source","").startswith("https://") and r.get("reviewed") and r.get("license")}

def sanitize_samples(current, allowed, reviewed):
    # Keep format metadata (for code generation) but never publish an unreviewed body.
    return {u:(v if u in reviewed else {"f":v["f"]} if v.get("f") in ("json","testo","file") else {})
            for u,v in current.items() if u in allowed and isinstance(v,dict)}

def prendi(url):
    with _blocco:
        turno = _host.setdefault(urlparse(url).netloc, threading.Semaphore(2))
    with turno:
        fine = time.time() + 25; b = b""
        q = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
        with urlopen(q, timeout=15) as r:
            tipo = r.headers.get("Content-Type", "").lower()
            while len(b) < 4_000_000 and time.time() < fine:
                x = r.read1(65536)
                if not x:
                    break
                b += x
    if tipo.startswith(("image", "audio", "video")):
        return url, {"f": "file"}
    t = b.decode("utf-8", "replace").strip()
    try:
        return url, {"t": json.dumps(corto(json.loads(t)), ensure_ascii=False, indent=2)[:1400], "f": "json"}
    except ValueError:
        if re.match(r"<!doctype html|<html", t, re.I) or not t:
            return url, None
        return url, {"t": t[:300] + ("…" if len(t) > 300 else ""), "f": "testo"}


if __name__ == "__main__":
    righe = json.loads((QUI / "api.json").read_text(encoding="utf-8"))
    file = QUI / "esempi.json"
    dati = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    tutti = {r[7] for r in righe if r[7]}
    reviewed = approved_samples(QUI / "discovery" / "sample_reviews.tsv")
    dati = sanitize_samples(dati,tutti,reviewed)
    if "--sanitize" in __import__("sys").argv:
        file.write_text(json.dumps(dati,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        raise SystemExit(0)
    fut = [e for ex in [ThreadPoolExecutor(64)] for e in [ex.submit(prendi, u) for u in sorted((tutti & reviewed) - {u for u,v in dati.items() if v.get("t") or v.get("f")=="file"})]]
    errori = 0
    try:
        for f in as_completed(fut, timeout=400):
            try:
                u, v = f.result()
                if v:
                    dati[u] = v
            except Exception:
                errori += 1
    except Scaduto:
        print("tempo scaduto")
    file.write_text("{\n" + ",\n".join(f"{json.dumps(u, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}" for u, v in sorted(dati.items())) + "\n}\n", encoding="utf-8")
    print(len(dati), "risposte su", len(tutti), "- non riuscite:", errori, flush=True)
    os._exit(0)

