"""Cerca, nella documentazione pubblica di ogni API, un indirizzo GET di esempio che restituisca dati veri."""
import html, json, os, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qsl, urlencode, unquote

QUI = Path(__file__).parent
R = json.loads((QUI.parent / "api.json").read_text(encoding="utf-8"))
CUR = {}
for l in (QUI / "candidati.txt").read_text(encoding="utf-8").splitlines():
    if "|" in l:
        n, u = l.split("|", 1); CUR.setdefault(n, []).append(u)
print("nomi non trovati:", sorted(set(CUR) - {r[1] for r in R}))
UA = "Mozilla/5.0 (compatible; elencoAPI/1.0; +https://github.com/lucabolza/elencoAPI)"
OSPITI = ("github.com github.io githubusercontent.com getpostman.com postman.com readme.io rapidapi.com vercel.app netlify.app "
          "herokuapp.com onrender.com workers.dev pages.dev gitbook.io apify.com npmjs.com google.com").split()
SLD = {"co", "com", "gov", "gob", "ac", "org", "edu", "net", "govt", "gc", "gouv", "go", "or", "ne"}
NO = re.compile(r"delete|remove|logout|unsubscribe|signup|sign-up|register|login|oauth|token/|checkout|payment|purchase|create-|/create|/new-|submit|upload|webhook|"
                r"openapi|swagger|manifest|package\.json|sitemap|/feed|rss|wp-json|oembed|\.well-known|composer\.json|tsconfig|schema\.org|"
                r"\.(js|mjs|css|map|png|jpe?g|svg|gif|ico|woff2?|ttf|pdf|zip|gz|mp4|mp3|webp|yaml|yml|md|html?|txt)(\?|$)|localhost|127\.0\.0\.1|example\.(com|org)/|analytics|gtag|cdn-cgi", re.I)
SEGNAPOSTO = re.compile(r"[{}<>\[\]$…*]|%7B|%3C|YOUR|XXXX|MY_|_HERE|API_?KEY\b(?!=)|=(key|apikey|api_key|token|xxx+|\.\.\.|abc123?)(&|$)", re.I)
CHIAVI = re.compile(r"^(api[-_]?key|key|token|access[-_]?(token|key)|api[-_]?token|app[-_]?(id|key)|appid|client[-_]?(id|secret)|auth|apitoken|subscription-key)$", re.I)


def reg(h):
    h = h.lower().split(":")[0]
    p = h.split(".")
    if len(p) > 2 and p[-2] in SLD and len(p[-1]) == 2:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


lucchetti, guardia = {}, threading.Lock()


def leggi(r, limite, fine):
    b = b""
    while len(b) < limite and time.time() < fine:
        x = r.read1(65536)
        if not x: break
        b += x
    return b


def scarica(u, limite=1_500_000, t=12, accept="*/*"):
    h = urlparse(u).netloc
    with guardia:
        s = lucchetti.setdefault(h, threading.Semaphore(3))
    q = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": accept})
    with s:
        t0 = time.time()
        try:
            with urllib.request.urlopen(q, timeout=t) as r:
                return r.status, r.headers.get("Content-Type", ""), leggi(r, limite, t0 + t), round((time.time() - t0) * 1000), r.url
        except urllib.error.HTTPError as e:
            try:
                b = e.read(20000)
            except Exception:
                b = b""
            return e.code, e.headers.get("Content-Type", "") if e.headers else "", b, 0, u
        except Exception:
            return 0, "", b"", 0, u


def dati(ct, b, curato):
    """ok se la risposta contiene dati, non un errore o una pagina."""
    ct = ct.lower(); t = b.decode("utf-8", "replace").strip()
    if not t or "text/html" in ct and not t[:1] in "{[":
        return False
    if t[:1] in "{[":
        try:
            j = json.loads(t)
        except Exception:
            return len(b) > 1_000_000 and "json" in ct
        if isinstance(j, list):
            return len(j) > 0
        k = {str(x).lower(): v for x, v in j.items()}
        if not k or any(k.get(e) not in (None, False, 0, "", [], {}, "0", "none") for e in ("error", "errors", "error_message", "errormessage", "fault")):
            return False
        if str(k.get("status", "")).lower() in ("error", "fail", "failed", "400", "401", "403", "404", "500") or k.get("success") is False or k.get("ok") is False or str(k.get("cod", "200")) not in ("200",):
            return False
        if {"openapi", "swagger", "@context", "start_url", "$schema"} & set(k) and not curato or {"info", "item"} <= set(k):
            return False
        return not (len(k) <= 2 and set(k) <= {"message", "detail", "msg", "status", "code", "statuscode", "info"})
    if curato:
        return "html" not in ct
    return "xml" in ct and t[:5] == "<?xml" and not re.search(r"<(rss|feed|urlset|svg|html|Error)", t[:600])


def chiede_chiave(st, ct, b):
    t = b.decode("utf-8", "replace")[:3000].lower()
    if "html" in ct.lower() or not t.strip():
        return False
    return st in (400, 401, 403, 422) and bool(re.search(r"api.?key|apikey|token|unauthori[sz]ed|authenticat|credential|authoriz|subscription key|access key|forbidden", t)) and (st in (401, 403) or "key" in t or "token" in t)


def pulisci(u):
    u = html.unescape(u).strip().rstrip(".,;:)'\"`\\|!")
    u = u.replace("\\/", "/").replace("\\u0026", "&").split("#")[0]
    return u


def senza_chiave(u):
    p = urlparse(u)
    return p._replace(query=urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not CHIAVI.match(k)], safe=",:/")).geturl()


def punti(u):
    p = urlparse(u); s = 0
    if p.netloc.startswith(("api.", "api-")) or ".api." in p.netloc or "-api" in p.netloc: s += 4
    if re.search(r"/api(/|$|\?)|/v\d", p.path): s += 3
    if re.search(r"\.json($|\?)|format=json", u): s += 3
    if p.query: s += 2
    if p.path in ("", "/") and not p.query: s -= 3
    if re.search(r"health|status|version|ping|/docs|/documentation|pricing|blog|/terms|privacy|guide|reference", u, re.I): s -= 4
    return s


def da_specifica(j, base):
    out = []
    try:
        sv = ""
        if "servers" in j and j["servers"]:
            sv = urljoin(base, j["servers"][0].get("url", ""))
        elif "host" in j:
            sv = "https://" + j["host"] + j.get("basePath", "")
        else:
            sv = "{0.scheme}://{0.netloc}".format(urlparse(base))
        if "{" in sv: return out
        for path, ops in j.get("paths", {}).items():
            g = ops.get("get") if isinstance(ops, dict) else None
            if not g or NO.search(path): continue
            q, ok = [], True
            for p in (ops.get("parameters") or []) + (g.get("parameters") or []):
                if "$ref" in p:
                    x = j
                    for s in p["$ref"].lstrip("#/").split("/"): x = x.get(s, {})
                    p = x
                sc = p.get("schema") or {}
                v = p.get("example", sc.get("example", sc.get("default", p.get("default"))))
                if v is None and p.get("examples"):
                    e = p["examples"]; e = list(e.values())[0] if isinstance(e, dict) else e[0]; v = e.get("value") if isinstance(e, dict) else e
                if v is None and (sc.get("enum") or p.get("enum")): v = (sc.get("enum") or p.get("enum"))[0]
                if p.get("in") == "path":
                    if v is None: ok = False; break
                    path = path.replace("{%s}" % p.get("name"), urllib.request.quote(str(v), safe=""))
                elif p.get("required") and p.get("in") == "query" and not CHIAVI.match(p.get("name", "")):
                    if v is None or isinstance(v, (list, dict)): ok = False; break
                    q.append((p["name"], str(v)))
            if ok and "{" not in path:
                out.append(sv.rstrip("/") + path + ("?" + urlencode(q) if q else ""))
    except Exception:
        pass
    return out


def lavora(r):
    nome, doc, auth = r[1], r[2], r[4]
    d = urlparse(doc); rd = reg(d.netloc)
    gettoni = [x for x in re.split(r"[^a-z0-9]+", nome.lower()) if len(x) > 3 and x not in ("data", "open", "free", "public", "json", "government", "city", "transport", "random", "football", "weather", "search", "world")]
    un = re.sub(r"[^a-z0-9]", "", nome.lower())

    def mio(h):
        h = h.lower()
        if reg(h) in ("github.com", "githubusercontent.com", "google.com", "npmjs.com", "schema.org", "w3.org"): return False
        if reg(h) == rd and rd not in OSPITI: return True
        if h == d.netloc: return True
        hh = re.sub(r"[^a-z0-9]", "", h)
        return len(un) > 4 and un in hh or any(g in hh for g in gettoni)

    pagine, viste, cand, spec = [doc], set(), {}, {}
    if d.netloc == "github.com":
        p = [x for x in d.path.split("/") if x][:2]
        if len(p) == 2: pagine = [f"https://raw.githubusercontent.com/{p[0]}/{p[1]}/HEAD/{f}" for f in ("README.md", "readme.md")]
        gettoni += [x for x in re.split(r"[^a-z0-9]+", (p[1] if len(p) > 1 else "").lower()) if len(x) > 4]
    i = 0
    while i < len(pagine) and i < 5:
        u = pagine[i]; i += 1
        if u in viste: continue
        viste.add(u)
        st, ct, b, ms, fin = scarica(u, accept="text/html,application/json,*/*")
        if st != 200: continue
        t = b.decode("utf-8", "replace")
        if t[:1] in "{[" and ("openapi" in t[:3000] or "swagger" in t[:3000]):
            try:
                for c in da_specifica(json.loads(t), fin)[:25]: spec[c] = 1
            except Exception: pass
            continue
        if "json" in ct and dati(ct, b, False): cand[u] = 9
        t = html.unescape(t).replace("\\/", "/").replace("\\u0026", "&")
        for m in re.findall(r"https?://[^\s\"'<>`\\)|,]{6,300}", t):
            c = pulisci(m)
            try: h = urlparse(c).netloc
            except ValueError: continue
            if not h or not mio(h): continue
            if re.search(r"(openapi|swagger)[^/]*\.json", c, re.I) and len(pagine) < 9: pagine.insert(i, c); continue
            if NO.search(c): continue
            cand[c] = punti(c)
        for m in re.findall(r"href=[\"']([^\"'#]{2,200})", t):
            try: c = urljoin(fin, html.unescape(m)).split("#")[0]; h = urlparse(c).netloc
            except ValueError: continue
            if not c.startswith("http") or not mio(h): continue
            if re.search(r"(openapi|swagger)[^/]*\.json", c, re.I): pagine.insert(i, c)
            elif re.search(r"\.json($|\?)|/api/.+", c) and not NO.search(c): cand.setdefault(c, punti(c))
            elif re.search(r"/(docs?|api|developers?|documentation|reference|endpoints?|examples?)(/|$|[-_.])", urlparse(c).path, re.I) and len(pagine) < 6: pagine.append(c)
    if not spec and d.netloc not in ("github.com",) and rd not in OSPITI:
        for c in {f"{d.scheme}://{d.netloc}/openapi.json", f"https://api.{rd}/openapi.json"}:
            st, ct, b, ms, fin = scarica(c, t=8)
            if st == 200 and b[:1] == b"{":
                try:
                    for x in da_specifica(json.loads(b), fin)[:25]: spec[x] = 1
                except Exception: pass
                if spec: break
    lista = [(u, True) for u in CUR.get(nome, [])] + ([(r[7], True)] if r[7] else [])
    resto = [(c, 5 + punti(c)) for c in spec if mio(urlparse(c).netloc)] + [(c, s) for c, s in cand.items()]
    resto = [x for x in resto if x[1] >= 2]
    resto.sort(key=lambda x: (-x[1], len(x[0])))
    chiave = None; provati = 0; fatti = set()
    for u, cur in lista + [(c, False) for c, _ in resto[:40]]:
        if provati >= 14: break
        orig = u
        if not cur and SEGNAPOSTO.search(unquote(u)):
            u = senza_chiave(u)
            if SEGNAPOSTO.search(unquote(u)): continue
        if u in fatti or any(ord(c) > 126 or c == " " for c in u): continue
        # non riutilizza chiavi personali trovate nelle pagine, solo quelle demo dichiarate
        if not cur and any(CHIAVI.match(k) and v.lower() not in ("demo", "demo_key", "test") for k, v in parse_qsl(urlparse(u).query)):
            u = senza_chiave(u)
            if u in fatti: continue
        fatti.add(u); provati += 1
        st, ct, b, ms, fin = scarica(u, t=15)
        if st == 200 and len(b) < 1_500_000 and dati(ct, b, cur):
            im = ct.lower().startswith("image")
            return nome, doc, {"tipo": "ok", "url": u, "ms": ms, "ct": ct.split(";")[0], "byte": len(b), "curato": cur, "testo": "" if im else b.decode("utf-8", "replace")[:700]}
        if chiave is None and not cur and chiede_chiave(st, ct, b) and punti(u) >= 2:
            chiave = {"tipo": "chiave", "url": u, "codice": st, "testo": b.decode("utf-8", "replace")[:200]}
    return nome, doc, chiave


if __name__ == "__main__":
    from collections import Counter
    from concurrent.futures import as_completed, TimeoutError as Scaduto
    parte, parti = int(sys.argv[1]), int(sys.argv[2])
    mie = R[parte::parti]; t0 = time.time(); ris = []
    def prot(r):
        try: return lavora(r)
        except Exception as e: return r[1], r[2], {"tipo": "errore", "testo": repr(e)[:200]}
    ex = ThreadPoolExecutor(64); fut = [ex.submit(prot, r) for r in mie]; n = 0
    try:
        for f in as_completed(fut, timeout=1500):
            x = f.result(); n += 1
            if x[2]: ris.append(x)
            if n % 50 == 0: print(n, len(ris), round(time.time() - t0), flush=True)
    except Scaduto:
        print("tempo scaduto, completate", n, "su", len(mie))
    (QUI / f"trovati-{parte}.json").write_text(json.dumps(ris, ensure_ascii=False), encoding="utf-8")
    print(n, Counter(x[2]["tipo"] for x in ris), flush=True)
    os._exit(0)
