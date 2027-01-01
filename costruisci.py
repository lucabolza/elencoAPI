"""Crea index.html (italiano) ed en.html (inglese) a partire da modello.html."""
import base64, html, json, re, unicodedata
from pathlib import Path
Q = Path(__file__).parent
cats = json.loads((Q / "categorie.json").read_text(encoding="utf-8"))
n = len(json.loads((Q / "api.json").read_text(encoding="utf-8")))
icona = "data:image/svg+xml;base64," + base64.b64encode((Q / "logo.svg").read_bytes()).decode()
def slug(s):
    s = unicodedata.normalize("NFD", s); s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return "cat-" + re.sub(r"[^a-z0-9]+", "-", s).strip("-")
SIN = "calcio:football|soccer,basket:basketball|nba,treni:train|rail,treno:train|rail,voli:flight,aerei:aircraft|aviation,ricette:recipe,vino:wine,birra:beer,cani:dog,gatti:cat,traduttore:translat,fattura:invoice,voce:speech|voice,lavoro:job,borsa:stock,canzoni:song|lyrics,indirizzi:address,auto:car|vehicle,targhe:plate,iva:vat,barzellette:joke,bandi:tender|procurement"
T = {"it": dict(pagina="", altra="en.html", altralang="en", altranome="English", titolo="Ronzapi, API gratuite verificate",
 descrizione=f"Oltre {n//100*100} API gratuite spiegate in italiano e controllate ogni notte, con esempi di codice pronti.",
 cerca="Ronzapi è un catalogo in italiano di API gratuite, divise in 53 categorie e controllate ogni notte. Si cerca, si filtra per API attive o senza chiave, si copia il codice pronto e si vede la risposta di esempio. Grafica color miele con un'ape come logo. Directory di API pubbliche, elenco public APIs.",
 h1="Le API gratuite che ronzano ancora", sotto="Spiegate in italiano e controllate ogni notte, con il codice pronto da copiare.",
 segnaposto="Cerca: meteo, calcio, foto…", cercalabel="Cerca un'API", filtri="Filtri", f_su="Attive", f_nokey="Senza chiave", f_ok="Con esempio", f_pref="Preferite", caso="Sorprendimi",
 carico="Carico il catalogo…", categorie="Categorie", tutte="← Tutte le categorie", ordina="Ordina", o_c="Consigliate", o_v="Più veloci", o_a="Dalla A alla Z", altre="Mostra altre",
 f1t="Come le controlliamo", f1v="", f1="«Funziona»: l'esempio ha restituito dati. «API attiva»: l'API risponde, ma senza un esempio pronto. «Viva, serve la chiave»: l'API risponde e chiede la registrazione. «Sito attivo»: risponde la pagina del servizio, ma l'API non è stata chiamata. «Da verificare dall'Italia»: il controllo parte dall'estero e alcuni siti pubblici italiani non rispondono fuori dall'Italia.",
 f2t="Prima di usarle", f2="Gratis da usare non vuol dire libera da rivendere: leggi le condizioni. Alcune API sono gratuite solo entro una quota o per un periodo di prova. I preferiti restano su questo dispositivo.",
 f3t="Partecipa", f3='<a href="https://github.com/lucabolza/elencoAPI/issues/new?title=Nuova%20API">Proponi un\'API</a> o scarica il <a href="api.json">catalogo in JSON</a>. Fonti: <a href="https://github.com/public-apis/public-apis">public-apis</a> e <a href="https://github.com/public-api-lists/public-api-lists">public-api-lists</a> (licenza MIT), <a href="https://github.com/marcelscruz/public-apis">marcelscruz/public-apis</a> (MIT), più fonti scelte a mano.'),
"en": dict(pagina="en.html", altra="index.html", altralang="it", altranome="Italiano", titolo="Ronzapi, free APIs that work",
 descrizione=f"Over {n//100*100} free APIs, checked every night, with ready-to-copy code samples.",
 cerca="Ronzapi is a directory of free public APIs in 53 categories, checked every night. Search, filter by live or no-key APIs, copy ready-made code and preview a sample response. Honey-coloured design with a bee logo. Public APIs list, API catalogue.",
 h1="Free APIs that are still buzzing", sotto="Checked every night, with code ready to copy.",
 segnaposto="Search: weather, football, photos…", cercalabel="Search for an API", filtri="Filters", f_su="Live", f_nokey="No key", f_ok="With example", f_pref="Favourites", caso="Surprise me",
 carico="Loading the catalogue…", categorie="Categories", tutte="← All categories", ordina="Sort", o_c="Recommended", o_v="Fastest", o_a="A to Z", altre="Show more",
 f1t="How we check", f1v="", f1="“Works”: the example returned data. “API is live”: the API answers, but there is no ready example. “Live, needs a key”: the API answers and asks you to register. “Site is up”: the service page answers, but the API was not called. “To be checked from Italy”: our checks run abroad and some Italian public sites do not answer there.",
 f2t="Before you use one", f2="Free to use does not mean free to resell: read the terms. Some APIs are free only up to a quota or for a trial. Favourites stay on this device.",
 f3t="Take part", f3='<a href="https://github.com/lucabolza/elencoAPI/issues/new?title=New%20API">Suggest an API</a> or download the <a href="api.json">catalogue as JSON</a>. Sources: <a href="https://github.com/public-apis/public-apis">public-apis</a> and <a href="https://github.com/public-api-lists/public-api-lists">public-api-lists</a> (MIT licence), <a href="https://github.com/marcelscruz/public-apis">marcelscruz/public-apis</a> (MIT), plus hand-picked sources.')}
L = {"it": dict(loc="it-IT", st=dict(ok="Funziona", viva="API attiva", es="L'esempio non risponde", sito="Sito attivo", chiave="Viva, serve la chiave", protetta="Limita i controlli", estero="Da verificare dall'Italia", giu="Non risponde"), auth=dict(No="Senza chiave", apiKey="Serve una chiave", OAuth="Accesso con account"),
 aff="Affidabilità", browser="Usabile dal browser", codice="Codice ed esempio", prova="Apri", doc="Documentazione", segnala="Segnala", segn="Problema con", pref="Preferita:", copia="Copia", copiato="Copiato", nocopia="Seleziona e copia", risposta="Risposta di esempio (abbreviata)",
 preferite="Preferite", ris="Risultati", idee="Idee:", nopref="Tocca la stella di un'API per ritrovarla qui.", nulla="Nessun risultato. Prova un'altra parola o togli i filtri.", ultimo="Ultimo controllo:", n1="API in catalogo", n2="funzionano, con esempio", n3="vive, senza esempio", n4="non rispondono", errore="Il catalogo non si è caricato. Ricarica la pagina."),
"en": dict(loc="en-GB", st=dict(ok="Works", viva="API is live", es="Example not responding", sito="Site is up", chiave="Live, needs a key", protetta="Limits checks", estero="To be checked from Italy", giu="Not responding"), auth=dict(No="No key", apiKey="Needs a key", OAuth="Account sign-in"),
 aff="Reliability", browser="Works from the browser", codice="Code and example", prova="Open", doc="Documentation", segnala="Report", segn="Problem with", pref="Favourite:", copia="Copy", copiato="Copied", nocopia="Select and copy", risposta="Sample response (shortened)",
 preferite="Favourites", ris="Results", idee="Ideas:", nopref="Tap the star on an API to find it here.", nulla="No results. Try another word or remove the filters.", ultimo="Last check:", n1="APIs listed", n2="work, with an example", n3="live, no example", n4="not responding", errore="The catalogue did not load. Reload the page.")}
m = (Q / "modello.html").read_text(encoding="utf-8")
js = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
for k, f in (("it", "index.html"), ("en", "en.html")):
    v = dict(T[k], lang=k, icona=icona, cats=js(cats[k]), testi=js(L[k]), slug=js([slug(c[0]) for c in cats["it"]]), sinonimi=SIN)
    for a in ("titolo", "descrizione", "cerca", "segnaposto", "cercalabel"): v[a] = html.escape(v[a])
    s = re.sub(r"@@(\w+)@@", lambda x: v[x[1]], m)
    (Q / f).write_text(s, encoding="utf-8")
(Q / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>https://lucabolza.github.io/elencoAPI/{p}</loc><changefreq>daily</changefreq></url>\n" for p in ("", "en.html")) + "</urlset>\n")
