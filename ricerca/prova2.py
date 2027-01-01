import json,re,collections,sys,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
sys.path.insert(0,'ricerca')
from prova import dati,apri,pul
V=json.load(open('ricerca/dateno.json'));gia={x[0] for x in json.load(open('ricerca/dati_ok.json'))}
try:
    q='SELECT ?i ?iLabel ?iDescription ?api ?paese WHERE { ?i wdt:P6269 ?api . FILTER(!REGEX(STR(?api),"nba.com|mlb.com|nhl|wiki|idp|shib|fandom|miraheze")) OPTIONAL{?i wdt:P17/wdt:P297 ?paese} SERVICE wikibase:label { bd:serviceParam wikibase:language "it,en,fr,de,es,mul". } } LIMIT 30000'
    b,_=apri('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q),t=90,mx=10**8)
    W=json.loads(b)['results']['bindings'];print('wikidata',len(W))
    for x in W:V.append([x['api']['value'],pul(x.get('iLabel',{}).get('value','')+': '+x.get('iDescription',{}).get('value','')),pul(x.get('iLabel',{}).get('value'),60),x.get('paese',{}).get('value',''),'Science'])
except Exception as e:print('wikidata',repr(e))
U={}
for v in V:
    if v[0].startswith('http') and v[0] not in gia:U.setdefault(v[0],v)
U=list(U.values());print('candidati',len(U),flush=True)
with ThreadPoolExecutor(150) as g:f=list(g.map(lambda c:dati(c[0]),U))
ok=[c+[x] for c,x in zip(U,f) if x];json.dump(ok,open('ricerca/dati2_ok.json','w'),ensure_ascii=False,indent=0);print('ok',len(ok),collections.Counter(c[4] for c in ok),collections.Counter(c[3] for c in ok).most_common(25))
# riprova
