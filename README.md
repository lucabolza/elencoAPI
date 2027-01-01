# elencoAPI

Catalogo in italiano delle API gratuite, divise per categoria, con verifica automatica del funzionamento.

## Cosa contiene

- `index.html`: il sito, con ricerca, categorie e filtri.
- `api.json`: l'elenco. Ogni riga è `[categoria, nome, indirizzo, descrizione, accesso, CORS, in evidenza, esempio]`.
- `verifica.py`: controlla tutti gli indirizzi e scrive `stato.json`.
- `.github/workflows/verifica.yml`: esegue il controllo ogni giorno e pubblica il sito.

## Provarlo sul proprio computer

```bash
python3 -m http.server 8000
```

Poi apri http://localhost:8000.

## Pubblicarlo con GitHub Pages

1. Apri **Settings → Pages**.
2. In **Source** scegli **GitHub Actions**.
3. Apri **Actions → Verifica API e pubblica** e premi **Run workflow**.

Con il piano gratuito di GitHub, Pages richiede un repository pubblico.

## Cosa significano gli stati

- **Funziona:** l'esempio dell'API ha risposto correttamente.
- **Sito attivo:** la pagina del servizio risponde, ma l'API non è stata chiamata.
- **Risponde, ma limita i controlli:** il sito blocca i controlli automatici.
- **Non risponde:** la pagina non esiste più o dà errore.

Per le API senza esempio si controlla solo la pagina: senza chiave non si può provare l'API stessa.

## Fonti

[public-apis](https://github.com/public-apis/public-apis) e [public-api-lists](https://github.com/public-api-lists/public-api-lists), entrambi con licenza MIT, più una selezione di fonti italiane. Prima di usare un'API in un progetto commerciale, controllane le condizioni.
