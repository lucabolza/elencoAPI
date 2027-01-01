"""Generate bilingual static discovery pages and a versioned, read-only catalogue.

No external calls. Upstream example responses are not republished here.
"""
import argparse
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
DEFAULT_BASE = "https://lucabolza.github.io/elencoAPI/"
AUTH = {"No": "none", "apiKey": "api_key", "OAuth": "oauth"}
STATES = {"ok": "ok", "giu": "unreachable", "chiave": "authentication_required", "protetta": "limited"}
MCP = 53
SOURCE_NOTICE = {
    "catalogue": "Source attribution is maintained in README.md and licenze/. Individual provenance is not yet mapped.",
    "provider_terms": "Not individually verified. Consult the provider's documentation and terms; no reuse permission is asserted.",
    "upstream_data": "Not included in this export.",
    "sources": [
        {"name": "public-apis", "url": "https://github.com/public-apis/public-apis", "license": "MIT (upstream notice in licenze/)"},
        {"name": "public-api-lists", "url": "https://github.com/public-api-lists/public-api-lists", "license": "MIT (upstream notice in licenze/)"},
        {"name": "marcelscruz/public-apis", "url": "https://github.com/marcelscruz/public-apis", "license": "MIT (upstream notice in licenze/)"},
        {"name": "FreeAPIList", "url": "https://github.com/freeapilist/freeapilist", "license": "MIT (upstream notice in licenze/)"},
        {"name": "AgentPopulation", "url": "https://agentpopulation.com", "license": "CC BY 4.0 as declared by source in existing project; archive only, not a provider license"},
        {"name": "Dateno, Wikidata, mobility databases and public registries", "license": "Mixed; provenance and individual terms need review"}
    ]
}


def esc(value):
    return html.escape(str(value), quote=True)


def safe_url(value):
    try:
        p = urlsplit(value)
        return value if p.scheme in ("https", "http") and p.hostname and not p.username and not p.password else ""
    except ValueError:
        return ""


def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFD", value) if not unicodedata.category(c).startswith("M")).lower()


def slug(value):
    s = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:65] or "entry"


def write(out, path, text):
    file = out / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def dump(out, path, obj):
    write(out, path, json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")


def records(data, status, categories):
    result = []
    seen = set()
    for row in data:
        if len(row) != 10 or not 0 <= row[0] < len(categories["it"]):
            raise ValueError("Invalid catalogue row")
        cat, name, docs, it, auth, cors, featured, example, en, check = row
        docs, example, check = map(safe_url, (docs, example, check))
        if not docs:
            raise ValueError(f"Invalid documentation link: {name}")
        ident = slug(name) + "-" + hashlib.sha256(f"{cat}|{name}|{docs}|{check}".encode()).hexdigest()[:12]
        if ident in seen:
            continue
        seen.add(ident)
        kind = "mcp" if cat == MCP else "api"
        tested = check if kind == "mcp" else example or check or docs
        test_kind = "mcp_handshake" if kind == "mcp" and check else "example" if example else "endpoint" if check else "documentation"
        last = status.get("url", {}).get(tested, [])
        state = STATES.get(last[0], "unknown") if last else "unknown"
        result.append({"id": ident, "name": name, "category_id": cat, "category": {"it": categories["it"][cat][0], "en": categories["en"][cat][0]}, "kind": kind, "description": {"it": it, "en": en}, "documentation": docs, "auth": AUTH.get(auth, "unknown"), "auth_verified": False, "cors": "reported_yes" if cors else "unknown", "example_available": bool(example), "test": {"kind": test_kind, "state": state, "last_snapshot": status.get("data") if last else None, "latency_ms": last[2] if last and state == "ok" else None}, "provider_license": "unverified", "provenance": "unmapped", "featured": bool(featured)})
    return result


def page(base, path, alternate, lang, title, description, body):
    other = "en" if lang == "it" else "it"
    home = base + ("" if lang == "it" else "en.html")
    label = "Torna al catalogo" if lang == "it" else "Browse catalogue"
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)} | Ronzapi</title><meta name="description" content="{esc(description[:155])}"><link rel="canonical" href="{esc(base+path)}"><link rel="alternate" hreflang="{lang}" href="{esc(base+path)}"><link rel="alternate" hreflang="{other}" href="{esc(base+alternate)}"><link rel="stylesheet" href="{esc(base+'discover/style.css')}"></head><body><header><nav><a href="{esc(home)}"><img src="{esc(base+'logo.svg')}" alt="" width="34" height="34">Ronzapi</a><a href="{esc(home)}">{label}</a><a lang="{other}" href="{esc(base+alternate)}">{other.upper()}</a></nav></header><main>{body}</main><footer><a href="{esc(base+'discover/'+lang+'/index.html')}">Ronzapi · {"Categorie" if lang=="it" else "Categories"}</a> · <a href="{esc(base+'api/v1/sources.json')}">{"Fonti e condizioni" if lang=="it" else "Sources and terms"}</a></footer></body></html>"""


def render(out, base, data, status, cats, selection=None):
    base = base.rstrip("/") + "/"
    items = records(data, status, cats)
    # Choose the initial 200 across categories from positive HTTPS examples.
    eligible = [r for r in items if r["kind"] == "api" and r["test"]["kind"] == "example" and r["test"]["state"] == "ok" and r["documentation"].startswith("https://") and r["description"]["it"] and r["description"]["en"]]
    groups = {}
    for r in sorted(eligible, key=lambda x: (not x["featured"], x["auth"] != "none", x["name"].casefold())):
        groups.setdefault(r["category_id"], []).append(r)
    selected = []
    while groups and len(selected) < 200:
        for i in list(sorted(groups)):
            if len(selected) >= 200:
                break
            selected.append(groups[i].pop(0))
            if not groups[i]:
                del groups[i]
    # Once published, keep URLs stable even if a temporary probe fails.
    if selection is not None:
        wanted = set(selection)
        selected = [r for r in items if r["id"] in wanted]
    chosen = {r["id"] for r in selected}
    pages = ["", "en.html"]
    write(out, "discover/style.css", """
:root{color-scheme:light dark;--accent:#d69e22;--line:#ac8b4b55}*{box-sizing:border-box}body{margin:0;font:16px/1.6 system-ui,sans-serif;background:Canvas;color:CanvasText}header,footer{border-block-end:1px solid var(--line);padding:1rem max(1rem,calc((100% - 1050px)/2))}nav{display:flex;align-items:center;gap:1.2rem;flex-wrap:wrap}nav a:first-child{display:flex;gap:.45rem;align-items:center;font-weight:800;font-size:1.2rem;margin-right:auto}a{color:inherit;text-decoration-color:var(--accent);text-underline-offset:.2em}a:focus-visible{outline:2px solid var(--accent)}main{max-width:1050px;padding:2rem 1rem;margin:auto}h1{font-size:clamp(1.7rem,5vw,2.7rem);line-height:1.16}h2{font-size:1.35rem}.grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:.8rem}.grid li,.panel{padding:1rem;border:1px solid var(--line);border-radius:12px}.grid li h2,.grid li h3{margin:0;font-size:1.1rem}.grid li p{margin:.4rem 0}.meta{font-size:.9rem;opacity:.82}dt{font-weight:700}dd{margin:0 0 .85rem}footer{border-block-start:1px solid var(--line);border-block-end:0;overflow-wrap:anywhere}""".strip())
    def save(lang, path, other, title, desc, body):
        write(out, path, page(base, path, other, lang, title, desc, body))
        pages.append(path)
    for lang in ("it", "en"):
        it = lang == "it"; other = "en" if it else "it"
        root = f"discover/{lang}/"
        altroot = f"discover/{other}/"
        catlinks = []
        for i, cat in enumerate(cats[lang]):
            subset = [r for r in items if r["category_id"] == i]
            path = root + f"category-{i}.html"
            catlinks.append(f'<li><h2><a href="{esc(base+path)}">{esc(cat[0])}</a></h2><p>{esc(cat[1])}</p><small>{len(subset)} {"schede" if it else "entries"}</small></li>')
            links = []
            for r in subset:
                detail = base + root + r["id"] + ".html" if r["id"] in chosen else r["documentation"]
                links.append(f'<li><h3><a href="{esc(detail)}">{esc(r["name"])}</a></h3><p>{esc(r["description"][lang])}</p><span class="meta">{esc(r["auth"])} · {esc(r["test"]["kind"])}: {esc(r["test"]["state"])}</span></li>')
            save(lang, path, altroot+f"category-{i}.html", cat[0], cat[1], f'<h1>{esc(cat[0])}</h1><p>{esc(cat[1])}</p><p>{esc(cat[2])}</p><p class="meta">{len(subset)} {"schede. Accesso e licenze dei fornitori da verificare." if it else "entries. Provider access and terms require verification."}</p><ul class="grid">{"".join(links)}</ul>')
        heading = "Categorie di API e dati" if it else "API and data categories"
        save(lang, root+"index.html", altroot+"index.html", heading, heading, f'<h1>{heading}</h1><p>{len(items)} {"schede del catalogo" if it else "catalogue entries"}</p><ul class="grid">{"".join(catlinks)}</ul>')
        for r in selected:
            title = r["name"]
            notice = "L'esito riguarda l'ultimo esempio osservato; non garantisce disponibilità, gratuità futura o diritto di redistribuzione." if it else "The result refers to the last observed example; it is not a guarantee of availability, future free access or redistribution rights."
            terms = "Licenza e condizioni del fornitore: non verificate individualmente." if it else "Provider licence and terms: not individually verified."
            body = f'<p><a href="{esc(base+root+"category-"+str(r["category_id"])+".html")}">{esc(r["category"][lang])}</a></p><h1>{esc(title)}</h1><p>{esc(r["description"][lang])}</p><div class="panel"><dl><dt>{"Accesso dichiarato" if it else "Reported access"}</dt><dd>{esc(r["auth"])}</dd><dt>{"Ultimo controllo" if it else "Latest check"}</dt><dd>{esc(r["test"]["state"])} · {esc(r["test"]["last_snapshot"] or "—")}</dd><dt>{"Tipo di controllo" if it else "Check type"}</dt><dd>{esc(r["test"]["kind"])}</dd><dt>{"Condizioni" if it else "Terms"}</dt><dd>{terms}</dd></dl><a href="{esc(r["documentation"])}">{"Documentazione del fornitore" if it else "Provider documentation"}</a></div><p>{notice}</p>'
            save(lang, root+r["id"]+".html", altroot+r["id"]+".html", title, r["description"][lang], body)
    export = {"version": "1", "snapshot": status.get("data"), "count": len(items), "notice": SOURCE_NOTICE["provider_terms"], "items": items}
    dump(out, "api/v1/catalog.json", export)
    dump(out, "api/v1/sources.json", SOURCE_NOTICE)
    # A lightweight index of IDs and text for offline browsing; no secrets or payloads.
    index = [{"id": r["id"], "name": r["name"], "category": r["category"], "kind": r["kind"], "auth": r["auth"], "state": r["test"]["state"], "test_kind": r["test"]["kind"], "description": r["description"], "documentation": r["documentation"]} for r in items]
    for r in index:
        r["_n"] = normalize(r["name"])
        r["_d"] = normalize(r["description"]["it"]+" "+r["description"]["en"])
        r["_c"] = normalize(r["category"]["it"]+" "+r["category"]["en"])
    index.sort(key=lambda r:(r["_n"], r["id"]))
    dump(out, "api/v1/index.json", {"version": "1", "snapshot": status.get("data"), "count": len(index), "items": index})
    # Versioned public files work on static hosting without a Worker.
    paths = {}
    for filename, summary in (("catalog.json", "Full catalogue metadata"), ("index.json", "Search index"), ("sources.json", "Source and terms notice")):
        paths["/api/v1/" + filename] = {"get": {"summary": summary, "responses": {"200": {"description": "JSON document", "content": {"application/json": {"schema": {"type": "object"}}}}}}}
    dump(out, "api/v1/openapi.json", {"openapi": "3.1.0", "info": {"title": "Ronzapi Static Catalogue", "version": "1.0.0", "description": "Read-only catalogue metadata. Provider terms and individual sources remain unverified."}, "servers": [{"url": base.rstrip("/")}], "paths": paths})
    for lang in ("it", "en"):
        it = lang == "it"
        path = f"discover/{lang}/api.html"
        alt = f"discover/{'en' if it else 'it'}/api.html"
        title = "API per sviluppatori" if it else "Developer API"
        intro = "Scarica gratuitamente i metadati del catalogo. Non include dati dei fornitori né garantisce condizioni di utilizzo." if it else "Download catalogue metadata for free. Upstream provider data is not included; provider terms are not guaranteed."
        links = "".join(f'<li><a href="{esc(base+"api/v1/"+f)}">{esc(f)}</a></li>' for f in ("catalog.json", "index.json", "sources.json", "openapi.json"))
        remote = "La ricerca REST dinamica e il server MCP remoto sono predisposti nel repository; richiedono un ambiente Workers attivo. Il server MCP locale è documentato nel README." if it else "Dynamic REST search and remote MCP are prepared in the repository; they require an active Workers environment. Local MCP is documented in the README."
        save(lang, path, alt, title, intro, f'<h1>{title}</h1><p>{intro}</p><ul>{links}</ul><p>{remote}</p><p><a href="https://github.com/lucabolza/elencoAPI">GitHub · README</a></p>')
    # Use the same URLs as the actual static deployment. GitHub Pages project paths
    # cannot publish a host-root robots.txt; this file is effective after migration.
    write(out, "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in pages:
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = base+path
    write(out, "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(root, encoding="unicode")+"\n")
    print(f"{len(items)} entries; {len(selected)} selected; {len(pages)} sitemap URLs")
    return export


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="_sito")
    parser.add_argument("--base", default=DEFAULT_BASE)
    args = parser.parse_args()
    base = urlsplit(args.base)
    if base.scheme != "https" or not base.hostname or base.query or base.fragment or base.username or base.password:
        parser.error("--base must be a public HTTPS base URL")
    render(Path(args.out), args.base, *[json.loads((ROOT / x).read_text()) for x in ("api.json", "stato.json", "categorie.json")], selection=json.loads((ROOT / "seo_selection.json").read_text()))


if __name__ == "__main__":
    main()
