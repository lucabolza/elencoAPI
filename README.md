<img src="logo.svg" width="96" alt="Logo di Ronzapi: un'ape in un esagono">

# Ronzapi

Le API gratuite che ronzano ancora: un catalogo in italiano e inglese, controllato ogni notte.

**Sito:** https://lucabolza.github.io/elencoAPI/ · **English:** https://lucabolza.github.io/elencoAPI/en.html

## Com'è fatto

- `api.json`: il catalogo. Ogni riga è `[categoria, nome, documentazione, descrizione, accesso, CORS, in evidenza, esempio, descrizione inglese, indirizzo di controllo]`.
- `categorie.json`: nomi e spiegazioni delle categorie nelle due lingue.
- `modello.html` e `costruisci.py`: creano `index.html` ed `en.html`. Non modificare a mano le due pagine.
- `esempi.py`: salva una versione abbreviata delle risposte di esempio.
- `verifica.py`: controlla ogni indirizzo e scrive `stato.json`, con velocità e storico.
- `motore.js` e `sinonimi.txt`: la ricerca. Per insegnarle una parola nuova basta una riga `parole cercate > parole equivalenti` in `sinonimi.txt`.
- `tor.json` e `tor.py`: la scheda «Dark web», solo servizi legali con gestore noto, controllati passando dalla rete Tor (`stato_tor.json`).
- `archivio.py` e `pacchetti.txt`: l'archivio mondiale, oltre 4 milioni di indirizzi di [AgentPopulation](https://agentpopulation.com) (CC BY 4.0), trasformati in file statici cercabili. Si crea durante la pubblicazione e non sta nel repository.
- `extra.tsv.gz`: voci aggiunte all'archivio dopo averle provate una per una. Fonti: [Dateno](https://github.com/commondataio/dataportals-registry) (MIT), [Wikidata](https://www.wikidata.org) (CC0), [Mobility Database](https://mobilitydatabase.org), [GBFS](https://github.com/MobilityData/gbfs), re3data, registro MCP ufficiale, registri delle API di Francia e Regno Unito.
- `voti.py`: legge i voti lasciati nelle issue, scrive `voti.json` e chiude le issue. Un voto per utente e per scheda.
- `.github/workflows/verifica.yml`: esegue tutto ogni notte e pubblica il sito.

## Cosa significano gli stati

- **Funziona:** l'esempio ha restituito dati.
- **API attiva:** l'API risponde, ma non c'è un esempio pronto.
- **Viva, serve la chiave:** l'API risponde e chiede la registrazione.
- **Sito attivo:** risponde la pagina del servizio, ma l'API non è stata chiamata.
- **Limita i controlli:** il sito blocca i controlli automatici.
- **Da verificare dall'Italia:** il controllo parte dall'estero e alcuni siti pubblici italiani non rispondono fuori dall'Italia.
- **L'esempio non risponde / Non risponde:** il controllo non è riuscito.

## Provarlo sul proprio computer

```bash
python3 costruisci.py
python3 -m http.server 8000
```

## Fonti

[public-apis](https://github.com/public-apis/public-apis) e [public-api-lists](https://github.com/public-api-lists/public-api-lists), con licenza MIT (vedi `licenze/`), [marcelscruz/public-apis](https://github.com/marcelscruz/public-apis), anch'esso MIT, [FreeAPIList](https://github.com/freeapilist/freeapilist), MIT, [DataPortals](https://dataportals.org/), più fonti scelte a mano. Prima di usare un'API in un progetto commerciale, controllane le condizioni.

Gli indirizzi in `tor.json` vengono in gran parte da [Real-World Onion Sites](https://github.com/alecmuffett/real-world-onion-sites) di Alec Muffett, licenza CC BY-SA 4.0: `tor.json` si può riusare con la stessa licenza.


## Qualità dei controlli

Il verificatore distingue gli esempi con risposta non vuota e senza errori
applicativi evidenti dalle pagine di documentazione. Le risposte JSON brevi
sono analizzate; le risposte grandi e di altri formati restano test di
raggiungibilità, non una validazione completa dello schema o della licenza.
Un 429 è un limite, non una prova di autenticazione richiesta.
Un 400, 403 o 422 vale «serve la chiave» solo se la risposta dice che la
chiave manca. Dopo un push si controllano solo gli indirizzi mai provati
(`verifica.py --nuove`); il controllo completo gira ogni notte.
I server MCP sono verificati soltanto per handshake: non costituisce una
verifica di sicurezza o di autorizzazione a invocare strumenti.

L'archivio contiene indirizzi indicizzati, non milioni di API distinte e
non implica assenza di autenticazione o diritto di redistribuzione.
AgentPopulation (CC BY 4.0): dati riorganizzati, deduplicati e indicizzati;
licenza: https://creativecommons.org/licenses/by/4.0/.
Gli avvisi MIT delle fonti sono in `licenze/`. Altre licenze e permessi per
gli esempi di risposta richiedono verifica per fonte prima del riuso.

Il controllo di rete accetta soltanto HTTP(S) su porte standard e indirizzi
IP pubblici, anche nei redirect. Non sostituisce un ambiente di verifica
isolato con egress controllato; le connessioni HTTP(S) usano indirizzi numerici pubblici già verificati (DNS pinning).

## API e MCP (gratuiti, senza credenziali Ronzapi)

Dal sito pubblico: `api/v1/catalog.json`, `api/v1/index.json`,
`api/v1/sources.json` e `api/v1/openapi.json`. Le pagine bilingui
`discover/it/` e `discover/en/` hanno URL stabili e sitemap.
Il catalogo JSON contiene metadati e non nuove copie delle risposte dei
fornitori. L'attribuzione puntuale e le condizioni dei singoli provider
non sono ancora verificate.

Server MCP locale (Node.js 20+ e Python 3, nessuna dipendenza aggiuntiva):

```bash
python3 publish_catalog.py --out _sito
node worker/stdio.mjs
```

Per un client MCP locale configurare il comando `node` e il percorso
assoluto di `worker/stdio.mjs`. Strumenti: `search_apis`,
`get_api_details`, `find_free_apis`, `check_api_status`,
`search_mcp_servers`. Il termine "free" indica accesso dichiarato senza
chiave, non una garanzia di gratuità o diritto di uso commerciale.
Il servizio REST dinamico e MCP remoto sono predisposti: vedere
[worker/DEPLOY.md](worker/DEPLOY.md). Non risultano ancora attivi su
Cloudflare.

Test offline:

```bash
python3 -m unittest discover -s tests -v
python3 publish_catalog.py --out _sito
node --test tests/worker.test.mjs
```

## Sostenibilità

Priorità: catalogo e API pubblici gratuiti, correzioni collaborative,
donazioni volontarie e in futuro schede sponsorizzate chiaramente
identificate. Non vendere dati dei provider; nessun piano a pagamento,
pubblicità o tracciamento viene attivato da questo aggiornamento.

### Qualità e accesso

Il report statico `api/v1/quality.json` distingue l'evidenza di ricerca
(documentazione, risposta osservata in precedenza, non mappata) dal risultato
del monitoraggio, e mostra la copertura di ciascuna categoria. I feed statici
mappati hanno un tipo di risorsa dedicato. Le schede a pagamento documentate
e non promosse sono separate in `api/v1/paid-candidates.json` e
`discover/it/paid.html` / `discover/en/paid.html`. Le schede legacy senza
evidenza di prezzo richiedono ancora revisione; senza chiave non significa
necessariamente gratuito o redistribuibile.

Il filtro della homepage distingue accesso gratuito documentato, piano
gratuito con limiti e gratuità non commerciale. La fonte e la data di
revisione sono in `discovery/pricing_reviews.tsv` e nel catalogo JSON.
Le voci non revisionate rimangono `unknown`, non vengono dichiarate gratuite.
Il server REST/MCP predisposto accetta `pricing=free_access`, `free_tier`,
`noncommercial`, `development_only` o `unknown` nella ricerca; il tool legacy `find_free_apis`
continua a indicare soltanto l'assenza di chiave dichiarata.

Il filtro prezzo distingue anche `development_only`: accesso di prova o
sviluppo gratuito, ma produzione pubblica soggetta a piano distinto.
Il sito non dichiara gratuite le risorse con prezzo non revisionato.
Il rilascio su main riutilizza lo snapshot precedente; i controlli esterni
completi avvengono tramite pianificazione notturna o esecuzione manuale.

### Aggiornamento 2027: ricerca, confronto e licenze
- Confronta fino a quattro voci dalla pagina principale; la ricerca REST e MCP condivide il motore del sito.
- REST dinamica (Worker): `GET /api/v1/compare?ids=id1,id2`, `GET /api/v1/alternatives/{id}?limit=10`; le alternative privilegiano argomenti condivisi, poi la categoria; restituiscono il motivo della corrispondenza, non equivalenze garantite.
- MCP: `compare_apis`, `find_documented_free_apis` e `find_alternatives`. Il precedente `find_free_apis` conserva la semantica senza chiave; non implica gratuità commerciale.
- Le licenze dei dati sono distinte dai prezzi, dall'autenticazione e dalle licenze del software. Le evidenze sono registrate in `discovery/license_reviews.tsv`; le licenze sconosciute non sono un'autorizzazione alla redistribuzione.
- I payload di esempio sono pubblicabili solo dopo revisione esplicita in `discovery/sample_reviews.tsv`; il catalogo e i link ai provider restano disponibili. Le candidature non ancora approvate sono in `discovery/review_2027-01-02.tsv`.

Test locali: `python3 -m unittest discover -s tests -v`, `python3 publish_catalog.py --out _sito`, `node --test tests/worker.test.mjs`.

### Settori e Project Builder
`taxonomy.json` organizza le 54 categorie storiche in 12 settori e 41 argomenti
tematici (voli, hotel, treni, calcio, ricette, cinema ecc.). Gli ID e i link
`category-N.html` restano stabili; i tag sono euristici su nome e descrizione
bilingue, non nuove classificazioni certificate. Il Project Builder propone
fonti per ogni argomento riconosciuto, separa gratuità documentata e assenza
di chiave e mostra le limitazioni. Non esegue richieste ai provider né
garantisce compatibilità o diritti commerciali.
- REST: `GET /api/v1/taxonomy`, `GET /api/v1/search?topic=rail`, `GET /api/v1/search?group=travel`.
- REST: `GET /api/v1/project?q=voli%20hotel%20treni%20meteo&free_only=true`.
- MCP: `plan_project` (descrizione `q`, filtri booleani `free_only`, `no_key`).
- Il piano può essere copiato in JSON; i candidati senza gratuità documentata
  sono esclusi per impostazione predefinita. I piani freemium possono avere
  eccedenze fatturate: controllare i termini prima di usare i servizi.

### Strumenti per sviluppatori

- Schede: **API simili** ordina per argomenti condivisi e categoria, con confronto aggiungibile fino a quattro voci.
- **Prova qui** è disponibile soltanto per tre esempi pubblici selezionati (Digitraffic, StatFin, TVMaze). GET esplicito dal browser, senza proxy, chiavi o credenziali, nessun redirect, timeout di 8 secondi, limite risposta 32 KB. Il fornitore riceve l’IP del visitatore. CORS e condizioni del fornitore restano applicabili.
- Project Builder: codice di partenza REST Ronzapi in cURL, JavaScript, Python, Java, Go, C# e PHP. Non integra automaticamente i provider.
