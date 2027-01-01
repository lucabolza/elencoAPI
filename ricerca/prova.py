import json,re,time,sys,collections,urllib.request,urllib.parse,urllib.error,gzip,html
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
L=lambda n:json.load(open(f'ricerca/registri/{n}.json'))
UA='Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)'
pul=lambda s,n=150:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s or ''))).strip()[:n]
def apri(u,data=None,h={},t=15,mx=300000):
    q=urllib.request.Request(urllib.parse.quote(u,safe="%/:=&?~#+!$,;'@()*[]"),data=data,headers={'User-Agent':UA,'Accept':'application/json, */*;q=0.5',**h})
    with urllib.request.urlopen(q,timeout=t) as r:
        b=b'';i=time.time()
        while len(b)<mx and time.time()<i+t:
            x=r.read1(65536)
            if not x:break
            b+=x
        return b,r.headers
def dati(u):
    try:return _dati(u)
    except Exception:return None
def _dati(u):
    try:b,h=apri(u)
    except Exception as e:return None
    if h.get('Content-Encoding')=='gzip':b=gzip.decompress(b)
    ct=h.get('Content-Type','');s=b[:300].lstrip()
    if s[:1] in b'[{' and s:return 'json'
    if b'<!doctype html' in s.lower() or b'<html' in s.lower():return None
    if s[:5]==b'<?xml' or 'xml' in ct:return 'xml'
    if s[:2]==b'PK':return 'zip'
    return 'csv' if 'csv' in ct else 'txt' if s else None
def rpc(u,m,p,h={},i=1):
    b,hd=apri(u,json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':p}).encode(),{'Content-Type':'application/json','Accept':'application/json, text/event-stream',**h},12)
    t=b.decode('utf-8','replace')
    if t.lstrip()[:1]!='{':t=next((l[5:].strip() for l in t.splitlines() if l.startswith('data:') and '{' in l),'{}')
    return json.loads(t),hd
def mcp(x):
    n,d,u=x
    try:
        j,h=rpc(u,'initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'ronzapi-check','version':'1.0'}})
        if 'serverInfo' not in json.dumps(j):return None
        hh={'MCP-Protocol-Version':'2025-06-18'};s=h.get('Mcp-Session-Id')
        if s:hh['Mcp-Session-Id']=s
        t,_=rpc(u,'tools/list',{},hh,2);T=t.get('result',{}).get('tools',[])
        return [n,d,u,len(T),[a.get('name') for a in T[:6]]] if T else None
    except Exception:return None
if __name__=='__main__':
    R=[l.rstrip('\n').split('|',2) for l in open('ricerca/rarita.txt')]
    with ThreadPoolExecutor(20) as g:f=list(g.map(lambda r:dati(r[2]) or dati(r[2]),R))
    json.dump([r+[x] for r,x in zip(R,f)],open('ricerca/rarita_ok.json','w'),ensure_ascii=False,indent=0);print('rarita',sum(map(bool,f)),len(f),flush=True)
    C=[]  # url,titolo,servizio,paese,categoria
    for x in L('francia'):
        if x['access_type']=='open' and x.get('base_api_url'):C.append([x.get('machine_documentation_url') or x['base_api_url'],pul(x['title']),pul((x.get('organization')or{}).get('name'),60),'FR','Government & Open Data'])
    for x in L('gbfs'):
        if not x['Authentication Type']:C.append([x['Auto-Discovery URL'],f"Bike sharing: {x['Name']}, {x['Location']}",x['Name'][:60],x['Country Code'],'Transport & Mobility'])
    for x in L('gtfs'):
        if x['urls.authentication_type'] in('','0') and x['status'] not in('deprecated','inactive') and x['data_type']!='gbfs' and x['urls.direct_download']:
            C.append([x['urls.direct_download'],pul(f"{'Orari' if x['data_type']=='gtfs' else 'Tempo reale'} GTFS: {x['provider']} {x['name']}, {x['location.municipality'] or x['location.subdivision_name']}"),pul(x['provider'],60),x['location.country_code'],'Transport & Mobility'])
    for x in L('stac'):
        if not x['isPrivate']:C.append([x['url'],'Immagini satellitari STAC: '+pul(x['title'],120),x['title'][:60],'','Navigation & Geo/Maps'])
    for x in L('erddap'):C.append([x['url'].rstrip('/')+'/info/index.json?page=1&itemsPerPage=5','Dati di mari e clima ERDDAP: '+x['name'],x.get('short_name') or x['name'][:60],'','Hydrology & Oceans'])
    for x in L('re3data'):
        if 'open' in x['accesso']:
            for t,u in x['api'][:2]:C.append([u,pul(f"{x['nome']} ({t}): {pul(x['desc'],200)}"),pul(x['nome'],60),'','Science'])
    for x in L('ukgov'):
        if x['url']:C.append([x['url'],pul(x['name']+': '+x['description']),pul(x['provider'],60).replace('-',' '),'GB','Government & Open Data'])
    for x in L('wikidata'):
        h=urlparse(x['api']).netloc
        if re.search(r'nba\.com|mlb|wiki|fandom|^idp|shib|miraheze|nhl',h+x['api'],re.I):continue
        C.append([x['api'],pul((x.get('iLabel')or'')+': '+(x.get('iDescription')or'')),pul(x.get('iLabel'),60),x.get('paese',''),'Science'])
    V={};
    for c in C:
        if c[0].startswith('http'):V.setdefault(c[0],c)
    print('candidati',len(V),flush=True)
    V=list(V.values())
    with ThreadPoolExecutor(80) as g:f=list(g.map(lambda c:dati(c[0]),V))
    ok=[c+[x] for c,x in zip(V,f) if x];json.dump(ok,open('ricerca/dati_ok.json','w'),ensure_ascii=False,indent=0);print('dati',len(ok),collections.Counter(c[4] for c in ok),flush=True)
    NO=re.compile(r'x402|usdc|\bpaid\b|pay[- ]per|payment|metered|oauth|authenticat|api[- ]key|your (account|workspace|team|crm|store|company|business)|sign[- ]in|login|subscri|casino|betting|gambl|adult|escort|nsfw|token sale|arbitrage|leads?\b|scrap|captcha|dossier|people search|background check',re.I)
    P=collections.Counter();M=[]
    for m in L('mcp'):
        d=pul(m.get('description'));n=pul(m.get('title')) or m['name'].split('/')[-1]
        r=[r for r in m['remotes'] if r.get('type')=='streamable-http' and not r.get('headers') and '{' not in r.get('url','') and r.get('url','').startswith('https')]
        if not r or NO.search(d+' '+n):continue
        k='.'.join(m['name'].split('/')[0].split('.')[:2])
        if P[k]>=2:continue
        P[k]+=1;M.append([n,d,r[0]['url']])
    print('mcp candidati',len(M),flush=True)
    with ThreadPoolExecutor(120) as g:o=[x for x in g.map(mcp,M) if x]
    json.dump(o,open('ricerca/mcp_ok.json','w'),ensure_ascii=False,indent=0);print('mcp',len(o))
