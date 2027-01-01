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

[public-apis](https://github.com/public-apis/public-apis) e [public-api-lists](https://github.com/public-api-lists/public-api-lists), con licenza MIT (vedi `licenze/`), [marcelscruz/public-apis](https://github.com/marcelscruz/public-apis), anch'esso MIT, più fonti scelte a mano. Prima di usare un'API in un progetto commerciale, controllane le condizioni.
