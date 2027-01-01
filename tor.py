"""Controlla i servizi .onion di tor.json passando dalla rete Tor (serve Tor in ascolto sulla porta 9050). Scrive stato_tor.json."""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

QUI = Path(__file__).parent


def prova(voce):
    url = voce[6] or voce[2]
    for _ in range(3):
        r = subprocess.run(["curl", "-sSL", "--proto", "=http,https", "--proto-redir", "=http,https", "--max-time", "60", "--socks5-hostname", "127.0.0.1:9050", "-H", "Accept: application/dns-json, application/json, text/html",
                            "-A", "Mozilla/5.0 (compatible; Ronzapi/1.0)", "-o", "/dev/null", "-w", "%{http_code} %{time_total}", "--", url], capture_output=True, text=True)
        codice, tempo = (r.stdout.split() + ["0", "0"])[:2]
        if codice != "000":
            break
        time.sleep(5)
    c = int(codice)
    esito = "ok" if 200 <= c < 400 else "chiave" if voce[6] and c in (400, 401, 402, 403) else "protetta" if c in (401, 403, 405, 429, 503) else "giu"
    return voce[2], esito, c, round(float(tempo) * 1000)


if __name__ == "__main__":
    voci = json.loads((QUI / "tor.json").read_text(encoding="utf-8"))
    file = QUI / "stato_tor.json"
    prima = json.loads(file.read_text(encoding="utf-8"))["url"] if file.exists() else {}
    with ThreadPoolExecutor(6) as g:
        esiti = list(g.map(prova, voci))
    for e in esiti:
        print(*e)
    if all(e[1] == "giu" for e in esiti):
        sys.exit("Nessun sito raggiunto: la rete Tor non risponde, stato non aggiornato.")
    dati = {"data": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "url": {u: [s, c, ms, ((prima.get(u) or ["", 0, 0, ""])[3] + s[0])[-30:]] for u, s, c, ms in esiti}}
    file.write_text(json.dumps(dati, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

