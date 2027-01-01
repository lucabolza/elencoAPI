"""Controlla ogni API del catalogo e scrive stato.json. Usa solo la libreria standard.

Esiti:
  ok        la pagina (o l'esempio «Prova») risponde correttamente
  protetta  il sito risponde, ma blocca i controlli automatici (401, 403, 429...)
  giu       non risponde, non esiste più o dà errore
"""
import json, ssl, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

QUI = Path(__file__).parent
AGENTE = "Mozilla/5.0 (compatible; elencoAPI/1.0; +https://github.com/lucabolza/elencoAPI)"
PROTETTA = {401, 402, 403, 405, 406, 407, 409, 412, 418, 421, 425, 429, 451, 503, 999}


def esito(codice):
    if 200 <= codice < 400:
        return "ok"
    return "protetta" if codice in PROTETTA else "giu"


def prova(url):
    richiesta = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(richiesta, timeout=20) as r:
            r.read(2048)
            return esito(r.status), r.status
    except urllib.error.HTTPError as e:
        return esito(e.code), e.code
    except (ssl.SSLError, ssl.CertificateError):
        return "giu", "certificato"
    except Exception as e:
        motivo = getattr(e, "reason", e)
        if isinstance(motivo, ssl.SSLError):
            return "giu", "certificato"
        return "giu", "timeout" if "timed out" in str(motivo) else "connessione"


def controlla(url):
    stato, dettaglio = prova(url)
    if stato == "giu":  # un secondo tentativo evita i falsi allarmi
        time.sleep(3)
        stato, dettaglio = prova(url)
    return url, [stato, dettaglio]


def main():
    righe = json.loads((QUI / "api.json").read_text(encoding="utf-8"))
    indirizzi = sorted({r[2] for r in righe} | {r[7] for r in righe if r[7]})
    with ThreadPoolExecutor(64) as gruppo:
        risultati = dict(gruppo.map(controlla, indirizzi))
    conteggio = {s: sum(v[0] == s for v in risultati.values()) for s in ("ok", "protetta", "giu")}
    print(len(indirizzi), conteggio)
    if conteggio["giu"] > len(indirizzi) * 0.6:
        sys.exit("Troppi errori: probabile problema di rete, stato.json non aggiornato.")
    dati = {"data": datetime.now(timezone.utc).isoformat(timespec="seconds"), "url": risultati}
    (QUI / "stato.json").write_text(json.dumps(dati, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
