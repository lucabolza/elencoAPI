"""Controlla ogni API del catalogo e scrive stato.json. Usa solo la libreria standard.

Per ogni indirizzo salva [esito, dettaglio, millisecondi, storia]:
  ok        risponde correttamente; per gli esempi, restituisce dati
  chiave    l'API risponde e chiede una chiave di accesso
  protetta  il sito risponde, ma limita i controlli automatici
  giu       non risponde, non esiste più o dà errore
La storia contiene gli ultimi 30 esiti, una lettera ciascuno: o, c, p, g.
"""
import json, re, ssl, sys, threading, time, urllib.error, urllib.request
from netguard import urlopen
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

QUI = Path(__file__).parent
AGENTE = "Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)"
PROTETTA = {401, 402, 403, 405, 406, 407, 409, 412, 418, 421, 425, 429, 451, 503, 999}
CHIAVE = re.compile(rb"api[ _-]?key|access[ _-]?key|map_key|consumerkey|\bkey\b|(?<!unexpected )token|authenticat|authoriz", re.I)
MCP = 53  # categoria dei server per assistenti IA
_host, _blocco = {}, threading.Lock()


def chiede_chiave(errore):
    """401 chiede sempre una chiave; 400, 403 e 422 solo se la risposta (non una pagina web) lo dice."""
    if errore.code == 401:
        return True
    if errore.code not in (400, 403, 422):
        return False
    try:
        corpo = errore.read(3000)
    except Exception:
        return False
    return not corpo.lstrip().lower().startswith((b"<!doctype html", b"<html")) and bool(CHIAVE.search(corpo))


def prova(url, tipo):
    """tipo: 'pagina', 'esempio' oppure 'chiave'."""
    with _blocco:
        turno = _host.setdefault(urlparse(url).netloc, threading.Semaphore(2))
    richiesta = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
    with turno:
        inizio = time.time()
        try:
            with urlopen(richiesta, timeout=20) as r:
                corpo = r.read(8193)
                inizio_testo = corpo.lstrip().lower()[:300]
                content_type = r.headers.get("Content-Type", "").lower()
                ms = round((time.time() - inizio) * 1000)
                if tipo in ("esempio", "chiave"):
                    if not corpo.strip():
                        return "giu", "risposta vuota", ms
                    if "text/html" in content_type or inizio_testo.startswith((b"<!doctype html", b"<html")):
                        return "giu", "pagina al posto dei dati", ms
                    if "json" in content_type and len(corpo) <= 8192:
                        try:
                            obj = json.loads(corpo)
                        except (ValueError, UnicodeError):
                            return "giu", "JSON non valido", ms
                        if isinstance(obj, dict) and (obj.get("success") is False or obj.get("ok") is False or bool(obj.get("error"))):
                            return "giu", "errore applicativo", ms
                return "ok", r.status, ms
        except urllib.error.HTTPError as e:
            if tipo == "chiave" and chiede_chiave(e):
                return "chiave", e.code, 0
            return ("protetta" if e.code in PROTETTA else "giu"), e.code, 0
        except Exception as e:
            motivo = getattr(e, "reason", e)
            if isinstance(motivo, ssl.SSLError):
                return "giu", "certificato", 0
            return "giu", "timeout" if "timed out" in str(motivo) else "connessione", 0


def mcp_response_valid(raw):
    # JSON response or a complete SSE data event; do not treat an arbitrary
    # page containing the word "serverInfo" as an MCP handshake.
    candidates = [raw]
    candidates += [line[5:].strip() for line in raw.splitlines() if line.startswith(b"data:")]
    for item in candidates:
        try:
            obj = json.loads(item)
            if isinstance(obj, dict) and obj.get("jsonrpc") == "2.0" and obj.get("id") == 1:
                result = obj.get("result")
                if isinstance(result, dict) and isinstance(result.get("serverInfo"), dict) and isinstance(result.get("protocolVersion"), str):
                    return True
        except (ValueError, UnicodeError):
            pass
    return False


def prova_mcp(url):
    dati = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "ronzapi-check", "version": "1.0"}}}).encode()
    q = urllib.request.Request(url, data=dati, headers={"User-Agent": AGENTE, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    inizio = time.time()
    try:
        with urlopen(q, timeout=20) as r:
            testo = b""
            while len(testo) < 20000 and time.time() < inizio + 20 and not mcp_response_valid(testo):
                x = r.read1(4096)
                if not x:
                    break
                testo += x
            return ("ok" if mcp_response_valid(testo) else "giu"), r.status, round((time.time() - inizio) * 1000)
    except urllib.error.HTTPError as e:
        return ("chiave" if e.code == 401 else "protetta" if e.code in PROTETTA else "giu"), e.code, 0
    except Exception:
        return "giu", "connessione", 0


def controlla(voce):
    url, tipo = voce
    prova_url = (lambda u, t: prova_mcp(u)) if tipo == "mcp" else prova
    esito = prova_url(url, tipo)
    if esito[0] == "giu":  # un secondo tentativo evita i falsi allarmi
        time.sleep(3)
        esito = prova_url(url, tipo)
    return url, esito


def main():
    righe = json.loads((QUI / "api.json").read_text(encoding="utf-8"))
    voci = {r[2]: "pagina" for r in righe}
    voci.update({r[9]: "mcp" if r[0] == MCP else "chiave" for r in righe if r[9]})
    voci.update({r[7]: "esempio" for r in righe if r[7]})
    file = QUI / "stato.json"
    prima = json.loads(file.read_text(encoding="utf-8"))["url"] if file.exists() else {}
    nuove = "--nuove" in sys.argv  # pubblicazione rapida: solo gli indirizzi mai controllati
    if nuove:
        tenute = {u: prima[u] for u in voci if u in prima}
        voci = {u: t for u, t in voci.items() if u not in prima}
    with ThreadPoolExecutor(48) as gruppo:
        risultati = dict(gruppo.map(controlla, sorted(voci.items())))
    conteggio = Counter(e[0] for e in risultati.values())
    print(len(voci), dict(conteggio))
    if not nuove and conteggio["giu"] > len(voci) * 0.6:
        sys.exit("Troppi errori: probabile problema di rete, stato.json non aggiornato.")
    url = tenute if nuove else {}
    for u, (esito, dettaglio, ms) in risultati.items():
        vecchia = prima.get(u, [])
        storia = vecchia[3] if len(vecchia) > 3 else ""
        url[u] = [esito, dettaglio, ms, (storia + esito[0])[-30:]]
    data = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if nuove and file.exists():
        data = json.loads(file.read_text(encoding="utf-8"))["data"]
    dati = {"data": data, "url": url}
    righe_json = ",\n".join(f"{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}" for k, v in url.items())
    file.write_text('{"data":' + json.dumps(dati["data"]) + ',"url":{\n' + righe_json + "\n}}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

