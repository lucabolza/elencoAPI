"""Raccoglie i voti lasciati nelle issue di GitHub e scrive voti.json: {indirizzo della scheda: [media, numero di voti]}.

Vale un voto per utente e per scheda: conta l'ultimo. Le issue di voto lette vengono chiuse. I nomi degli utenti non vengono salvati.
"""
import json, os, re, urllib.request
from pathlib import Path

QUI = Path(__file__).parent
REPO, CHIAVE = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
TITOLO = re.compile(r"^(?:Voto|Vote) ([1-5])/5: ")
SCHEDA = re.compile(r"^(?:scheda|entry): (https?://\S+)\s*$", re.M)


def api(via, metodo="GET", dati=None):
    q = urllib.request.Request("https://api.github.com/repos/" + REPO + via, method=metodo, data=json.dumps(dati).encode() if dati else None,
                               headers={"Authorization": "Bearer " + CHIAVE, "Accept": "application/vnd.github+json", "User-Agent": "Ronzapi"})
    with urllib.request.urlopen(q, timeout=30) as r:
        return json.load(r)


if __name__ == "__main__":
    leggi = lambda f: json.loads((QUI / f).read_text(encoding="utf-8"))
    schede = {r[2] for r in leggi("api.json")} | {r[3] for r in leggi("tor.json")}
    voti, pagina = {}, 1
    while True:
        blocco = api(f"/issues?state=all&sort=created&direction=asc&per_page=100&page={pagina}")
        for i in blocco:
            t, s = TITOLO.match(i["title"]), SCHEDA.search((i["body"] or "").replace("\r", ""))
            if "pull_request" in i or not t or not s or s[1] not in schede or not i["user"]:
                continue
            voti[(s[1], i["user"]["id"])] = int(t[1])
            if i["state"] == "open":
                api(f"/issues/{i['number']}", "PATCH", {"state": "closed", "state_reason": "completed"})
        if len(blocco) < 100:
            break
        pagina += 1
    per_scheda = {}
    for (u, _), v in voti.items():
        per_scheda.setdefault(u, []).append(v)
    (QUI / "voti.json").write_text(json.dumps({u: [round(sum(v) / len(v), 1), len(v)] for u, v in sorted(per_scheda.items())}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(voti), "voti su", len(per_scheda), "schede")
