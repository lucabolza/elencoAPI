"""Controlla ogni API del catalogo e scrive stato.json. Usa solo la libreria standard.

Per ogni indirizzo salva [esito, dettaglio, millisecondi, storia]:
  ok        risponde correttamente; per gli esempi, restituisce dati
  chiave    l'API risponde e chiede una chiave di accesso
  protetta  il sito risponde, ma limita i controlli automatici
  giu       non risponde, non esiste più o dà errore
La storia contiene gli ultimi 30 esiti, una lettera ciascuno: o, c, p, g.
"""
import json, ssl, sys, threading, time, urllib.error, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

QUI = Path(__file__).parent
AGENTE = "Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)"
PROTETTA = {401, 402, 403, 405, 406, 407, 409, 412, 418, 421, 425, 429, 451, 503, 999}
CHIAVE = {400, 401, 402, 403, 422, 429}
MCP = 53  # categoria dei server per assistenti IA
_host, _blocco = {}, threading.Lock()


def prova(url, tipo):
    """tipo: 'pagina', 'esempio' oppure 'chiave'."""
    with _blocco:
        turno = _host.setdefault(urlparse(url).netloc, threading.Semaphore(2))
    richiesta = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
    with turno:
        inizio = time.time()
        try:
            with urllib.request.urlopen(richiesta, timeout=20) as r:
                inizio_testo = r.read(4096).lstrip()[:200].lower()
                ms = round((time.time() - inizio) * 1000)
                if tipo == "esempio" and inizio_testo.startswith((b"<!doctype html", b"<html")):
                    return "giu", "pagina al posto dei dati", ms
                if tipo == "chiave" and inizio_testo.startswith((b"<!doctype html", b"<html")):
                    return "giu", "pagina al posto dei dati", ms
                return "ok", r.status, ms
        except urllib.error.HTTPError as e:
            if tipo == "chiave" and e.code in CHIAVE:
                return "chiave", e.code, 0
            return ("protetta" if e.code in PROTETTA else "giu"), e.code, 0
        except Exception as e:
            motivo = getattr(e, "reason", e)
            if isinstance(motivo, ssl.SSLError):
                return "giu", "certificato", 0
            return "giu", "timeout" if "timed out" in str(motivo) else "connessione", 0


def prova_mcp(url):
    dati = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "ronzapi-check", "version": "1.0"}}}).encode()
    q = urllib.request.Request(url, data=dati, headers={"User-Agent": AGENTE, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    inizio = time.time()
    try:
        with urllib.request.urlopen(q, timeout=20) as r:
            testo = b""
            while len(testo) < 20000 and time.time() < inizio + 20 and b"serverInfo" not in testo:
                x = r.read1(4096)
                if not x:
                    break
                testo += x
            return ("ok" if b"serverInfo" in testo else "giu"), r.status, round((time.time() - inizio) * 1000)
    except urllib.error.HTTPError as e:
        return ("chiave" if e.code in (401, 403) else "protetta" if e.code == 429 else "giu"), e.code, 0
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
    with ThreadPoolExecutor(96) as gruppo:
        risultati = dict(gruppo.map(controlla, sorted(voci.items())))
    conteggio = Counter(e[0] for e in risultati.values())
    print(len(voci), dict(conteggio))
    if conteggio["giu"] > len(voci) * 0.6:
        sys.exit("Troppi errori: probabile problema di rete, stato.json non aggiornato.")
    url = {}
    for u, (esito, dettaglio, ms) in risultati.items():
        vecchia = prima.get(u, [])
        storia = vecchia[3] if len(vecchia) > 3 else ""
        url[u] = [esito, dettaglio, ms, (storia + esito[0])[-30:]]
    dati = {"data": datetime.now(timezone.utc).isoformat(timespec="seconds"), "url": url}
    righe_json = ",\n".join(f"{json.dumps(k, ensure_ascii=False)}:{json.dumps(v, ensure_ascii=False)}" for k, v in url.items())
    file.write_text('{"data":' + json.dumps(dati["data"]) + ',"url":{\n' + righe_json + "\n}}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
