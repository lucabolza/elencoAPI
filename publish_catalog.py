"""Generate bilingual static discovery pages and a versioned, read-only catalogue.

No external calls. Upstream example responses are not republished here.
"""
import argparse
import csv
from pricing import pricing_reviews
from collections import Counter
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
    "catalogue": "Source attribution is maintained in README.md and licenze/. Discovery evidence is mapped for exact matching reviewed entries; legacy provenance remains unmapped.",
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


def discovery_inventory(directory):
    """Match only exact catalogue identities; candidate rows cannot confer status."""
    mapped, paid = {}, []
    valid_kinds = {"api", "static_json", "static_feed", "mcp"}
    for path in sorted(directory.glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            required = {"name", "category", "kind", "official_documentation", "access", "evidence"}
            if not required.issubset(reader.fieldnames or []):
                continue
            for row in reader:
                docs = safe_url(row["official_documentation"])
                if not docs or not row["category"].isdigit():
                    continue
                identity = (int(row["category"]), row["name"], docs)
                if row["access"] == "paid_api_access":
                    paid.append({"name": row["name"], "category_id": identity[0], "documentation": docs,
                                 "access": "paid_api_access", "note": row["notes"], "inventory": path.name})
                    continue
                if row["kind"] not in valid_kinds or row["evidence"] not in {"documentation", "response_observed"}:
                    continue
                evidence = {"resource_type": row["kind"], "level": row["evidence"], "access": row["access"],
                            "inventory": path.name}
                previous = mapped.get(identity)
                if previous is None or (previous["level"] != "response_observed" and evidence["level"] == "response_observed"):
                    mapped[identity] = evidence
    return mapped, paid


def card_meta(r, it):
    """Accesso ed esito in parole semplici; niente sigle tecniche nelle pagine per i visitatori."""
    access = {"none": ("Senza chiave", "No key"), "api_key": ("Serve una chiave", "Needs a key"), "oauth": ("Accesso con account", "Account sign-in")}.get(r["auth"])
    parts = [access[0 if it else 1]] if access else []
    if r["test"]["state"] == "ok" and r["test"]["kind"] == "example":
        parts.append("Funziona" if it else "Works")
    elif r["test"]["state"] == "unreachable":
        parts.append("Non risponde" if it else "Not responding")
    return " · ".join(parts)


def quality_summary(items, cats, paid, snapshot):
    def counts(rows):
        return {"count": len(rows),
                "discovery_evidence": dict(Counter(r["discovery_evidence"]["level"] for r in rows)),
                "resource_types": dict(Counter(r["resource_type"] for r in rows)),
                "access_evidence": dict(Counter(r["discovery_evidence"]["access"] for r in rows)),
                "pricing": dict(Counter(r["pricing"]["pricing"] for r in rows)),
                "data_license": dict(Counter(r["data_license"]["data_license"] for r in rows)),
                "check_types": dict(Counter(r["test"]["kind"] for r in rows)),
                "successful_endpoint_or_example_checks": sum(r["test"]["kind"] in {"endpoint", "example", "mcp_handshake"} and r["test"]["state"] == "ok" for r in rows)}
    return {"version": "1", "snapshot": snapshot, **counts(items),
            "categories": [{"id": i, "category": {"it": cats["it"][i][0], "en": cats["en"][i][0]},
                            **counts([r for r in items if r["category_id"] == i])} for i in range(len(cats["it"]))],
            "paid_candidates_separate": len(paid),
            "notice": "Discovery evidence is not a current uptime check or a licence. Paid-only candidates are excluded from catalogue counts. Unmapped access does not imply free or paid."}


def license_reviews(directory):
    result={}
    if not directory or not (directory/"license_reviews.tsv").exists():
        return result
    with (directory/"license_reviews.tsv").open(encoding="utf-8",newline="") as stream:
        for row in csv.DictReader(stream,delimiter="\t"):
            if not safe_url(row["source"]) or not row["source"].startswith("https://"):
                raise ValueError("Invalid licence evidence source")
            key=(int(row["category"]),row["name"],row["documentation"])
            if key in result:
                raise ValueError("Duplicate licence review")
            result[key]={k:row[k] for k in ("data_license","source","reviewed","notes")}
    return result

def topic_normalize(value):
    value = unicodedata.normalize("NFD", str(value))
    value = "".join(c for c in value if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def topic_tags(taxonomy, category, name, it, en):
    text = " " + topic_normalize(name + " " + it + " " + en) + " "
    return [t["id"] for t in taxonomy["topics"] if category in t["categories"] and (t.get("all_category") or any(" " + topic_normalize(term) + " " in text for term in t["terms"]))]


def records(data, status, categories, discovery=None, pricing=None, licenses=None):
    pricing = pricing or {}
    licenses = licenses or {}
    discovery = discovery or {}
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
        evidence = discovery.get((cat, name, docs), {"resource_type": "mcp" if kind == "mcp" else "unmapped", "level": "unmapped", "access": "unknown", "inventory": None})
        price = pricing.get((cat, name, docs), {"pricing": "unknown"})
        licence = licenses.get((cat, name, docs))
        result.append({"id": ident, "name": name, "category_id": cat, "category": {"it": categories["it"][cat][0], "en": categories["en"][cat][0]}, "kind": kind, "description": {"it": it, "en": en}, "documentation": docs, "auth": AUTH.get(auth, "unknown"), "auth_verified": False, "cors": "reported_yes" if cors else "unknown", "example_available": bool(example), "test": {"kind": test_kind, "state": state, "last_snapshot": status.get("data") if last else None, "latency_ms": last[2] if last and state == "ok" else None, "history": "".join(c for c in last[3][-30:] if c in "ocgp") if len(last)>3 and isinstance(last[3],str) else ""}, "provider_license": "unverified", "data_license": licence or {"data_license":"unverified"}, "provenance": evidence["inventory"] or "unmapped", "resource_type": evidence["resource_type"], "discovery_evidence": evidence, "pricing": price, "featured": bool(featured)})
    return result


def page(base, path, alternate, lang, title, description, body):
    other = "en" if lang == "it" else "it"
    home = base + ("" if lang == "it" else "en.html")
    label = "Torna al catalogo" if lang == "it" else "Browse catalogue"
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)} | Ronzapi</title><meta name="description" content="{esc(description[:155])}"><link rel="canonical" href="{esc(base+path)}"><link rel="alternate" hreflang="{lang}" href="{esc(base+path)}"><link rel="alternate" hreflang="{other}" href="{esc(base+alternate)}"><link rel="stylesheet" href="{esc(base+'discover/style.css')}"></head><body><header><nav><a href="{esc(home)}"><img src="{esc(base+'logo.svg')}" alt="" width="34" height="34">Ronzapi</a><a href="{esc(home)}">{label}</a><a lang="{other}" href="{esc(base+alternate)}">{other.upper()}</a></nav></header><main>{body}</main><footer><a href="{esc(base+'discover/'+lang+'/index.html')}">Ronzapi · {"Categorie" if lang=="it" else "Categories"}</a> · <a href="{esc(base+'api/v1/sources.json')}">{"Fonti e condizioni" if lang=="it" else "Sources and terms"}</a></footer></body></html>"""


def render(out, base, data, status, cats, selection=None, discovery_dir=None):
    base = base.rstrip("/") + "/"
    discovery, paid = discovery_inventory(discovery_dir) if discovery_dir else ({}, [])
    prices = pricing_reviews(discovery_dir) if discovery_dir else {}
    items = records(data, status, cats, discovery, prices, license_reviews(discovery_dir))
    taxonomy = json.loads((ROOT / "taxonomy.json").read_text(encoding="utf-8"))
    for entry in items:
        entry["topics"] = topic_tags(taxonomy, entry["category_id"], entry["name"], entry["description"]["it"], entry["description"]["en"])
    dump(out, "api/v1/taxonomy.json", {**taxonomy,"topic_counts":dict(Counter(t for entry in items for t in entry["topics"]))})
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
:root{color-scheme:light dark;--accent:#d69e22;--line:#ac8b4b55}*{box-sizing:border-box}body{margin:0;font:16px/1.6 system-ui,sans-serif;background:Canvas;color:CanvasText}header,footer{border-block-end:1px solid var(--line);padding:1rem max(1rem,calc((100% - 1050px)/2))}nav{display:flex;align-items:center;gap:1.2rem;flex-wrap:wrap}nav a:first-child{display:flex;gap:.45rem;align-items:center;font-weight:800;font-size:1.2rem;margin-right:auto}a{color:inherit;text-decoration-color:var(--accent);text-underline-offset:.2em}a:focus-visible{outline:2px solid var(--accent)}main{max-width:1050px;padding:2rem 1rem;margin:auto}h1{font-size:clamp(1.7rem,5vw,2.7rem);line-height:1.16}h2{font-size:1.35rem}.grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:.8rem}.grid li,.panel{padding:1rem;border:1px solid var(--line);border-radius:12px}.grid li h2,.grid li h3{margin:0;font-size:1.1rem}.grid li p{margin:.4rem 0}.meta{font-size:.9rem;opacity:.82}dt{font-weight:700}dd{margin:0 0 .85rem}footer{border-block-start:1px solid var(--line);border-block-end:0;overflow-wrap:anywhere}main,nav{overflow-wrap:anywhere}nav a{min-height:44px;display:inline-flex;align-items:center}pre{max-width:100%;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;padding:12px;border:1px solid var(--line);border-radius:8px}input,select,button{font:inherit;color:inherit;min-height:44px;max-width:100%;border:1px solid var(--line);border-radius:8px;padding:8px;background:Canvas}button{cursor:pointer}form label{display:grid;gap:4px}form{display:grid;gap:10px}form button{font-weight:700}@media(max-width:600px){main{padding:1rem}header,footer{padding:.75rem 1rem}nav{gap:.65rem}nav a{font-size:.9rem}.grid li,.panel{padding:.75rem}}""".strip())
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
                evidence = r["discovery_evidence"]["level"]
                labels = {"documentation": ("Documentazione consultata", "Documentation reviewed"), "response_observed": ("Risposta osservata in precedenza", "Response previously observed")}
                evidence_label = labels.get(evidence, ("", ""))[0 if it else 1]
                extra = f" · {esc(evidence_label)}" if evidence_label else ""
                price_labels = {"free_access": ("Gratuità documentata", "Documented free access"), "free_tier": ("Quota gratuita", "Free tier"), "noncommercial": ("Gratuito non commerciale", "Free non-commercial"), "development_only": ("Solo sviluppo gratuito", "Free development only")}
                price = r["pricing"]
                if price["pricing"] in price_labels:
                    extra += f' · <a href="{esc(price["source"])}">{price_labels[price["pricing"]][0 if it else 1]}</a>' 
                links.append(f'<li><h3><a href="{esc(detail)}">{esc(r["name"])}</a></h3><p>{esc(r["description"][lang])}</p><span class="meta">{esc(card_meta(r, it))}{extra}</span></li>')
            save(lang, path, altroot+f"category-{i}.html", cat[0], cat[1], f'<h1>{esc(cat[0])}</h1><p>{esc(cat[1])}</p><p>{esc(cat[2])}</p><p class="meta">{len(subset)} {"schede. Accesso e licenze dei fornitori da verificare." if it else "entries. Provider access and terms require verification."}</p><ul class="grid">{"".join(links)}</ul>')
        paid_path = root + "paid.html"
        paid_title = "API a pagamento — archivio separato" if it else "Paid APIs — separate inventory"
        paid_intro = "Solo fonti con accesso API a pagamento documentato. Non fanno parte del conteggio principale, e non sono state acquistate." if it else "Only sources with documented paid API access. They are outside the main count and have not been purchased."
        paid_links = "".join(f'<li><h3><a href="{esc(r["documentation"])}">{esc(r["name"])}</a></h3><p>{"Accesso API a pagamento" if it else "Paid API access"}</p></li>' for r in paid)
        save(lang, paid_path, altroot+"paid.html", paid_title, paid_intro, f'<h1>{paid_title}</h1><p>{paid_intro}</p><ul class="grid">{paid_links}</ul>')
        free_path = root + "free.html"
        free_title = "API con accesso gratuito documentato" if it else "APIs with documented free access"
        free_intro = ("Schede con una fonte ufficiale verificata per il prezzo. Le quote, i termini commerciali e la redistribuzione sono distinti; nessuna garanzia di gratuità futura." if it else "Entries with a reviewed official pricing source. Quotas, commercial terms and redistribution are separate; future free access is not guaranteed.")
        labels = {"free_access": ("Accesso gratuito", "Free access"), "free_tier": ("Piano gratuito con limiti", "Free plan with limits"), "noncommercial": ("Gratuito per uso non commerciale", "Free for non-commercial use"), "development_only": ("Solo sviluppo e test gratuiti", "Free development and testing only")}
        sections = []
        reviewed = [r for r in items if r["pricing"]["pricing"] in labels]
        for kind, label in labels.items():
            subset = sorted((r for r in reviewed if r["pricing"]["pricing"] == kind), key=lambda r:r["name"].casefold())
            cards = []
            for r in subset:
                p = r["pricing"]
                notes = f'<p>{esc(p["notes"])}</p>' if it else ""
                cards.append(f'<li><h3><a href="{esc(r["documentation"])}">{esc(r["name"])}</a></h3><p>{esc(r["description"][lang])}</p>{notes}<p class="meta">{esc(r["category"][lang])} · <a href="{esc(p["source"])}">{"Fonte ufficiale" if it else "Official source"}</a> · {esc(p["reviewed"])}</p></li>')
            sections.append(f'<h2>{label[0 if it else 1]} ({len(subset)})</h2><ul class="grid">{"".join(cards)}</ul>')
        save(lang, free_path, altroot+"free.html", free_title, free_intro, f'<h1>{free_title}</h1><p>{free_intro}</p><p><a href="{esc(base+paid_path)}">{paid_title}</a></p>{"".join(sections)}')
        group_links = []
        for g in taxonomy["groups"]:
            slug_group = "group-" + g["id"] + ".html"
            title = g[lang]
            subset = [r for r in items if r["category_id"] in g["categories"]]
            sublinks = "".join(f'<li><h2><a href="{esc(base+root+f"category-{i}.html")}">{esc(cats[lang][i][0])}</a></h2><p>{esc(cats[lang][i][1])}</p></li>' for i in g["categories"] if i < len(cats[lang]))
            topiclinks = "".join(f'<li><a href="{esc(base+("" if it else "en.html")+"#topic-"+t["id"])}">{esc(t[lang])}</a></li>' for t in taxonomy["topics"] if set(t["categories"]) & set(g["categories"]) and any(t["id"] in r["topics"] for r in subset))
            # Small fixtures have fewer legacy categories; omit empty groups.
            if not subset:
                continue
            desc = (f"{len(subset)} risorse e API: esplora le categorie e gli argomenti." if it else f"{len(subset)} resources and APIs: browse categories and topics.")
            save(lang,root+slug_group,altroot+slug_group,title,desc,f'<h1>{esc(title)}</h1><p>{esc(desc)}</p><ul class="grid">{sublinks}</ul><h2>{"Argomenti" if it else "Topics"}</h2><ul>{topiclinks}</ul>')
            group_links.append(f'<li><a href="{esc(base+root+slug_group)}">{esc(title)} ({len(subset)})</a></li>')
        heading = "Categorie di API e dati" if it else "API and data categories"
        save(lang, root+"index.html", altroot+"index.html", heading, heading, f'<h1>{heading}</h1><p>{len(items)} {"schede del catalogo" if it else "catalogue entries"}</p><p><a href="{esc(base+free_path)}">{free_title}</a> · <a href="{esc(base+paid_path)}">{paid_title}</a></p><h2>{"Settori" if it else "Sectors"}</h2><ul>{"".join(group_links)}</ul><h2>{"Categorie" if it else "Categories"}</h2><ul class="grid">{"".join(catlinks)}</ul>')
        for r in selected:
            title = r["name"]
            notice = "L'esito riguarda l'ultimo esempio osservato; non garantisce disponibilità, gratuità futura o diritto di redistribuzione." if it else "The result refers to the last observed example; it is not a guarantee of availability, future free access or redistribution rights."
            terms = "Condizioni del fornitore: da verificare." if it else "Provider terms: verify independently."
            data_terms = r["data_license"]
            if data_terms["data_license"] != "unverified":
                terms = (("Licenza dati documentata: " if it else "Documented data licence: ")+data_terms["data_license"]+". "+terms)
            body = f'<p><a href="{esc(base+root+"category-"+str(r["category_id"])+".html")}">{esc(r["category"][lang])}</a></p><h1>{esc(title)}</h1><p>{esc(r["description"][lang])}</p><div class="panel"><dl><dt>{"Accesso dichiarato" if it else "Reported access"}</dt><dd>{esc(r["auth"])}</dd><dt>{"Ultimo controllo" if it else "Latest check"}</dt><dd>{esc(r["test"]["state"])} · {esc(r["test"]["last_snapshot"] or "—")}</dd><dt>{"Tipo di controllo" if it else "Check type"}</dt><dd>{esc(r["test"]["kind"])}</dd><dt>{"Condizioni" if it else "Terms"}</dt><dd>{terms}</dd></dl><a href="{esc(r["documentation"])}">{"Documentazione del fornitore" if it else "Provider documentation"}</a></div><p>{notice}</p>'
            save(lang, root+r["id"]+".html", altroot+r["id"]+".html", title, r["description"][lang], body)
    export = {"version": "1", "snapshot": status.get("data"), "count": len(items), "notice": SOURCE_NOTICE["provider_terms"], "items": items}
    dump(out, "api/v1/catalog.json", export)
    dump(out, "api/v1/sources.json", SOURCE_NOTICE)
    quality = quality_summary(items, cats, paid, status.get("data"))
    dump(out, "api/v1/quality.json", quality)
    dump(out, "api/v1/paid-candidates.json", {"version": "1", "count": len(paid), "items": paid,
         "notice": "Documented paid API access candidates, separate from the main catalogue; no account or subscription acquired."})
    # A lightweight index of IDs and text for offline browsing; no secrets or payloads.
    index = [{"id": r["id"], "name": r["name"], "category": r["category"], "category_id": r["category_id"], "kind": r["kind"], "auth": r["auth"], "state": r["test"]["state"], "test_kind": r["test"]["kind"], "history": r["test"]["history"], "resource_type": r["resource_type"], "evidence": r["discovery_evidence"]["level"], "access_evidence": r["discovery_evidence"]["access"], "pricing": r["pricing"]["pricing"], "pricing_note":r["pricing"].get("notes",""), "pricing_source":r["pricing"].get("source"), "description": r["description"], "documentation": r["documentation"], "cors": r["cors"], "latency_ms": r["test"]["latency_ms"], "featured": r["featured"], "topics":r["topics"], "data_license":r["data_license"]["data_license"]} for r in items]
    for r in index:
        r["_n"] = normalize(r["name"])
        r["_d"] = normalize(r["description"]["it"]+" "+r["description"]["en"])
        r["_c"] = normalize(r["category"]["it"]+" "+r["category"]["en"])
    index.sort(key=lambda r:(r["_n"], r["id"]))
    search_config = {"synonyms": (ROOT / "sinonimi.txt").read_text(encoding="utf-8"),
                     "taxonomy": taxonomy, "categories": [{"it": it[0], "dit": it[1], "en": en[0], "den": en[1]} for it, en in zip(cats["it"], cats["en"])]}
    dump(out, "api/v1/index.json", {"version": "1", "snapshot": status.get("data"), "count": len(index), "items": index, "search_config": search_config})
    # Studio uses the same pure rules as the Worker; no third-party calls.
    write(out, "discover/motore.mjs", (ROOT / "motore.js").read_text(encoding="utf-8").replace("if (typeof module != 'undefined') module.exports = creaMotore;", "export default creaMotore;"))
    write(out, "discover/studio.mjs", (ROOT / "studio.mjs").read_text(encoding="utf-8"))
    write(out, "discover/taxonomy.mjs", (ROOT / "taxonomy.mjs").read_text(encoding="utf-8"))
    for lang in ("it", "en"):
        it = lang == "it"
        heading = "Ronzapi Studio" 
        intro = "Cerca, confronta e pianifica API con evidenze su gratuità, licenze e controlli." if it else "Search, compare and plan APIs with documented pricing, licences and checks."
        body = (ROOT / "studio.html").read_text(encoding="utf-8").replace("{{BASE}}", esc(base)).replace("{{INTRO}}", esc(intro))
        save(lang, f"discover/{lang}/studio.html", f"discover/{'en' if it else 'it'}/studio.html", heading, intro, body)
    # Versioned public files work on static hosting without a Worker.
    paths = {}
    for filename, summary in (("catalog.json", "Full catalogue metadata"), ("index.json", "Search index"), ("sources.json", "Source and terms notice"), ("quality.json", "Evidence and category quality summary"), ("paid-candidates.json", "Separate paid API candidates"), ("taxonomy.json", "Stable categories, thematic groups and topics")):
        paths["/api/v1/" + filename] = {"get": {"summary": summary, "responses": {"200": {"description": "JSON document", "content": {"application/json": {"schema": {"type": "object"}}}}}}}
    dump(out, "api/v1/openapi.json", {"openapi": "3.1.0", "info": {"title": "Ronzapi Static Catalogue", "version": "1.0.0", "description": "Read-only catalogue metadata. Provider terms and individual sources remain unverified."}, "servers": [{"url": base.rstrip("/")}], "paths": paths})
    for lang in ("it", "en"):
        it = lang == "it"
        path = f"discover/{lang}/api.html"
        alt = f"discover/{'en' if it else 'it'}/api.html"
        title = "API per sviluppatori" if it else "Developer API"
        intro = "Scarica gratuitamente i metadati del catalogo. Non include dati dei fornitori né garantisce condizioni di utilizzo." if it else "Download catalogue metadata for free. Upstream provider data is not included; provider terms are not guaranteed."
        links = "".join(f'<li><a href="{esc(base+"api/v1/"+f)}">{esc(f)}</a></li>' for f in ("catalog.json", "index.json", "sources.json", "quality.json", "paid-candidates.json", "taxonomy.json", "openapi.json"))
        paid_info = ("Le API a pagamento documentate sono separate dal catalogo principale; i costi non accertati restano da verificare." if it else "Documented paid API candidates are separate from the main catalogue; unconfirmed costs require review.")
        remote = ("Anteprima REST su Cloudflare Free (snapshot, non sincronizzato automaticamente): " if it else "Cloudflare Free REST preview (snapshot, not automatically synchronized): ") + '<a href="https://ronzapi.lukabolza.workers.dev/api/v1/stats">REST stats</a> · <a href="https://ronzapi.lukabolza.workers.dev/api/v1/dynamic-openapi.json">OpenAPI REST</a> · <a href="https://ronzapi.lukabolza.workers.dev/playground">API Playground</a> · <a href="https://ronzapi.lukabolza.workers.dev/api/v1/search?q=meteo">REST search</a> · <a href="https://ronzapi.lukabolza.workers.dev/mcp">MCP endpoint (POST)</a>. ' + ("MCP remoto: compatibilità con i client ancora da verificare." if it else "Remote MCP: client compatibility remains to be verified.")
        save(lang, path, alt, title, intro, f'<h1>{title}</h1><p>{intro}</p><ul>{links}</ul><p>{paid_info}</p><p><a href="{esc(base+f'discover/{lang}/studio.html')}">Ronzapi Studio</a></p><p>{remote}</p><p><a href="https://github.com/lucabolza/elencoAPI">GitHub · README</a></p>')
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
    render(Path(args.out), args.base, *[json.loads((ROOT / x).read_text()) for x in ("api.json", "stato.json", "categorie.json")], selection=json.loads((ROOT / "seo_selection.json").read_text()), discovery_dir=ROOT / "discovery")


if __name__ == "__main__":
    main()
