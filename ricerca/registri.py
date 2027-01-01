"""Scarica i registri pubblici di API. Ogni fonte e' indipendente: se una non risponde, le altre vanno avanti."""
import json,urllib.request,urllib.parse,time,re,os,csv,io
from concurrent.futures import ThreadPoolExecutor
UA='Ronzapi/1.0 (+https://github.com/lucabolza/elencoAPI)'
def get(u,acc='application/json',t=90,data=None,h=None):
    q=urllib.request.Request(u,data=data,headers={'User-Agent':UA,'Accept':acc,**(h or {})})
    with urllib.request.urlopen(q,timeout=t) as r:return r.read()
J=lambda u,**k:json.loads(get(u,**k))
def wikidata():
    s='SELECT ?i ?iLabel ?iDescription ?api ?sito ?paese WHERE { ?i wdt:P6269 ?api . OPTIONAL{?i wdt:P856 ?sito} OPTIONAL{?i wdt:P17/wdt:P297 ?paese} SERVICE wikibase:label { bd:serviceParam wikibase:language "it,en,fr,de,es,mul". } } LIMIT 20000'
    return [{k:v['value'] for k,v in b.items()} for b in J('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(s))['results']['bindings']]
def mcp():
    o=[];c=''
    for _ in range(400):
        j=J('https://registry.modelcontextprotocol.io/v0/servers?limit=100&version=latest'+('&cursor='+urllib.parse.quote(c) if c else ''))
        for x in j.get('servers',[]):
            s=x.get('server',x)
            if s.get('remotes'):o.append({k:s.get(k) for k in('name','title','description','websiteUrl','remotes','repository')})
        c=(j.get('metadata') or {}).get('nextCursor') or ''
        if not c:break
    return o
def olanda():
    o=[]
    for p in range(1,60):
        j=J(f'https://api.developer.overheid.nl/api-register/v1/apis?page={p}&perPage=100');a=j if isinstance(j,list) else j.get('results',j.get('apis',[]))
        o+=a
        if len(a)<100:break
    return o
def ukgov():return list(csv.DictReader(io.StringIO(get('https://raw.githubusercontent.com/co-cddo/api-catalogue/main/data/catalogue.csv','*/*').decode('utf-8','replace'))))
def francia():return J('https://www.data.gouv.fr/api/1/dataservices/?page_size=1000')['data']
def re3data():
    import xml.etree.ElementTree as E
    l=[x.findtext('id') for x in E.fromstring(get('https://www.re3data.org/api/v1/repositories','application/xml')).iter('repository')]
    def uno(i):
        try:
            x=get('https://www.re3data.org/api/v1/repository/'+i,'application/xml').decode();r=re.findall(r'<r3d:api apiType="([^"]+)">([^<]+)<',x)
            if not r:return
            f=lambda t:(re.search(rf'<r3d:{t}[^>]*>([^<]+)<',x) or ['',''])[1]
            return {'id':i,'nome':f('repositoryName'),'url':f('repositoryURL'),'desc':f('description')[:400],'paese':f('institutionCountry'),'api':r,'accesso':re.findall(r'<r3d:dataAccessType>([^<]+)<',x)}
        except Exception:return
    with ThreadPoolExecutor(8) as g:return [x for x in g.map(uno,l) if x]
def smartapi():return [{'t':h['info'].get('title'),'d':(h['info'].get('description')or'')[:300],'s':[x.get('url') for x in h.get('servers',[])],'id':h.get('_id')} for h in J('https://smart-api.info/api/query?q=__all__&size=1000&fields=info,servers')['hits']]
def biotools():
    o=[];p='?page=1'
    for _ in range(80):
        j=J('https://bio.tools/api/t/'+p+'&format=json&toolType=%22Web%20API%22')
        o+=[{k:x.get(k) for k in('name','description','homepage','cost','documentation','accessibility')} for x in j['list']];p=j.get('next')
        if not p:break
    return o
def gbfs():return list(csv.DictReader(io.StringIO(get('https://raw.githubusercontent.com/MobilityData/gbfs/master/systems.csv','*/*').decode())))
def gtfs():return list(csv.DictReader(io.StringIO(get('https://files.mobilitydatabase.org/feeds_v2.csv','*/*').decode())))
def stac():return [x for x in J('https://stacindex.org/api/catalogs') if x.get('isApi')]
def erddap():return J('https://raw.githubusercontent.com/IrishMarineInstitute/awesome-erddap/master/erddaps.json')
def oparl():return J('https://dev.oparl.org/api/endpoints')
def opendatasoft():return [x['metas']['default'] and {'id':x['dataset_id'],'t':x['metas']['default'].get('title'),'p':x['metas']['default'].get('publisher')} for x in J('https://data.opendatasoft.com/api/explore/v2.1/catalog/datasets?limit=100')['results']]
def socrata():return J('https://api.us.socrata.com/api/catalog/v1/domains')['results']
def cataloghi():return J('https://registry.opendata.aws/index.ndjson') if 0 else [json.loads(l) for l in get('https://s3.amazonaws.com/registry.opendata.aws/roda/ndjson/index.ndjson','*/*').decode().splitlines()]
def dateno():return [json.loads(l) for l in get('https://raw.githubusercontent.com/commondataio/dataportals-registry/main/data/datasets/full.jsonl','*/*',180).decode().splitlines()]
def brasile():return J('https://www.gov.br/conecta/catalogo/apis.json')
def italia():return get('https://raw.githubusercontent.com/italia/api-oas-checker/master/README.md','*/*').decode()[:200]
def libreapi():return J('https://api.publicapis.dev/entries')
def freepublic():return J('https://www.freepublicapis.com/api/apis?limit=2000&sort=best')
def uno(f):
    n=f.__name__
    try:
        d=f();open(f'ricerca/registri/{n}.json','w').write(json.dumps(d,ensure_ascii=False));return n,len(d)
    except Exception as e:return n,repr(e)[:160]
os.makedirs('ricerca/registri',exist_ok=True)
with ThreadPoolExecutor(12) as g:
    for r in g.map(uno,[wikidata,mcp,olanda,ukgov,francia,re3data,smartapi,biotools,gbfs,gtfs,stac,erddap,oparl,socrata,cataloghi,dateno,brasile,freepublic]):print(*r,flush=True)
# seconda prova
# terza
