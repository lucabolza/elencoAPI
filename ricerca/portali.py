import json,ssl,urllib.request,concurrent.futures as cf,time
from urllib.parse import urlparse
P=json.load(open('ricerca/portali.json'))
def get(u):
    r=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; Ronzapi-check; +https://github.com/lucabolza/elencoAPI)','Accept':'application/json'})
    with urllib.request.urlopen(r,timeout=12) as x:
        return json.loads(x.read(400000)), x.headers.get('Access-Control-Allow-Origin','')
def prova(p):
    u=urlparse(p[1]);b=f'{u.scheme}://{u.netloc}';basi=[b]
    if u.path.strip('/'):basi.append(b+'/'+u.path.strip('/').split('/')[0])
    T=[('CKAN','/api/3/action/package_search?rows=3',lambda j:j.get('success') and j['result']['count']),
       ('Opendatasoft','/api/explore/v2.1/catalog/datasets?limit=3',lambda j:j['total_count']),
       ('uData','/api/1/datasets/?page_size=3',lambda j:j['total']),
       ('Socrata',f'/api/catalog/v1?domains={u.netloc}&search_context={u.netloc}&limit=3',lambda j:j['resultSetSize']),
       ('ArcGIS Hub','/api/search/v1/collections/dataset/items?limit=3',lambda j:j['numberMatched'])]
    for base in basi:
        for n,t,f in T:
            try:
                j,c=get(base+t);k=f(j)
                if k and int(k)>=5:return p+[n,base+t,int(k),c]
            except Exception:pass
    return None
ok=[]
with cf.ThreadPoolExecutor(60) as x:
    fs=[x.submit(prova,p) for p in P]
    for f in cf.as_completed(fs):
        r=f.result()
        if r:ok.append(r)
json.dump(ok,open('ricerca/portali_ok.json','w'),ensure_ascii=False,indent=0)
print(len(P),len(ok))
