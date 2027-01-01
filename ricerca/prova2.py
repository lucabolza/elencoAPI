"""Prova gli esempi candidati per le API aggiunte il 1/1/2027. Scrive nome, codice, tipo e inizio della risposta."""
import json, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
L = """EMODnet Bathymetry|https://rest.emodnet-bathymetry.eu/depth_sample?geom=POINT%283.3233642578125%2055.01953125%29
UK Historic Hansard|https://api.parliament.uk/historic-hansard/sittings/2002/apr/16.js
Finna|https://api.finna.fi/v1/search?lookfor=history&limit=1
StatBank Denmark|https://api.statbank.dk/v1/subjects?lang=en
StatBank Denmark|https://api.statbank.dk/v1/subjects?lang=en&format=JSON
Statistics Finland PX-Web|https://pxdata.stat.fi/pxweb/api/v1/en/StatFin/
Statistics Finland PX-Web|https://pxdata.stat.fi/PXWeb/api/v1/en/StatFin/
Malaysia Open Data Catalogue|https://api.data.gov.my/data-catalogue?id=fuelprice&limit=1
Hong Kong Monetary Authority Open API|https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=1
Brazil Federal Senate Open Data|https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json
EU Publications Office CELLAR|https://publications.europa.eu/webapi/rdf/sparql?query=SELECT%20*%20WHERE%20%7B%3Fs%20%3Fp%20%3Fo%7D%20LIMIT%203&format=application%2Fsparql-results%2Bjson
OpenAIRE Graph|https://api.openaire.eu/graph/v3/research-products?search=climate&page=1&pageSize=1
OpenAIRE Graph|https://api.openaire.eu/graph/v1/researchProducts?search=climate&page=1&pageSize=1
Research Organization Registry (ROR)|https://api.ror.org/v2/organizations?query=bologna
Openverse|https://api.openverse.org/v1/images/?q=cat&page_size=1
Disc Golf Buzz|https://discgolf.buzz/api/categories
Speedrun.com REST API|https://www.speedrun.com/api/v1/games?name=mario&max=1
Data.Sports France|https://data.sports.gouv.fr/api/explore/v2.1/catalog/datasets?limit=1
Data.Sports France|https://data.sports.gouv.fr/api/explore/v2.1/catalog/datasets/clubs_cc/records?limit=1
BC Parks Data API|https://bcparks.api.gov.bc.ca/api/protected-areas?pagination%5BpageSize%5D=1
BC Parks Data API|https://bcparks.api.gov.bc.ca/api/public-advisories?pagination%5BpageSize%5D=1
Forkue Recipe API|https://forkue.com/api/v1/substitute?for=buttermilk
Forkue Recipe API|https://forkue.com/api/v1/recipe?q=hayacas
UK Food Safety Alerts|https://data.food.gov.uk/food-alerts/id?_limit=1
WHO Africa Regional Data Hub|https://data.afro.who.int/api/data/in/dpc_who_gho_malaria/Y/2020/2023/MALARIA_CONF_CASES.json
WHO Africa Regional Data Hub|https://data.afro.who.int/api/indicators
UK Explore Education Statistics|https://api.education.gov.uk/statistics/v1/publications?page=1&pageSize=1
Dicionário Aberto|https://api.dicionario-aberto.net/word/casa
ToolboxDay Holidays|https://toolboxday.com/data/v1/holidays/it/2027.json
FreeDictionaryAPI.com|https://freedictionaryapi.com/api/v1/entries/en/hello
BnF Catalogue SRU|https://catalogue.bnf.fr/api/SRU?version=1.2&operation=searchRetrieve&query=bib.title%20all%20%22dante%22&maximumRecords=1
Open Opus|https://api.openopus.org/composer/list/pop.json
Scigantic Dataset Search|https://api.scigantic.com/api/archives?limit=2
France National Access Point for Mobility|https://transport.data.gouv.fr/api/datasets
Coimbra Public Transport NeTEx|https://dados.gov.pt/api/1/datasets/transportes-urbanos-de-coimbra-netex/
South Africa Municipal Money|https://municipaldata.treasury.gov.za/api/cubes
Health Canada Recalls and Safety Alerts|https://recalls-rappels.canada.ca/sites/default/files/opendata-donneesouvertes/HCRSAMOpenData.json
Urban Institute Education Data Portal|https://educationdata.urban.org/api/v1/college-university/ipeds/directory/2022/?fips=11
GEOFON FDSN Event|https://geofon.gfz.de/fdsnws/event/1/query?format=text&limit=3
GitHub Actions Workflow Runs|https://api.github.com/repos/lucabolza/elencoAPI/actions/runs?per_page=1
Vienna Wiener Linien Real-Time|https://www.wienerlinien.at/ogd_realtime/monitor?stopId=147
GitLab CI/CD Pipelines|https://gitlab.com/api/v4/projects/278964/pipelines?per_page=1
UNESCO UIS Data Browser API|https://api.uis.unesco.org/api/public/versions/default
UNESCO UIS Data Browser API|https://api.uis.unesco.org/api/public/data/indicators?indicator=LR.AG15T99&geoUnit=ITA
Copernicus GloFAS|https://ows.globalfloods.eu/glofas-ows/ows.py?service=WMS&version=1.3.0&request=GetCapabilities
OpenSSF Scorecard API|https://api.scorecard.dev/projects/github.com/ossf/scorecard
GitHub Global Security Advisories|https://api.github.com/advisories?per_page=1
The Odds API|https://api.the-odds-api.com/v4/sports
API-Sports Volleyball|https://v1.volleyball.api-sports.io/leagues
WeatherAPI.com|https://api.weatherapi.com/v1/current.json?q=Rome
IPinfo Lite|https://api.ipinfo.io/lite/8.8.8.8
NASA FIRMS Fire Data|https://firms.modaps.eosdis.nasa.gov/api/area/csv/CHIAVE/VIIRS_SNPP_NRT/world/1
Japan ODPT Public Transportation|https://api.odpt.org/api/v4/odpt:Operator
Ireland NTA GTFS Realtime|https://api.nationaltransport.ie/gtfsr/v2/Vehicles?format=json
DATAtourisme France|https://api.datatourisme.fr/v1/catalog
VisitKorea TourAPI English|https://apis.data.go.kr/B551011/EngService2/areaCode2?MobileOS=ETC&MobileApp=test
Korea SME Business Notices|https://apis.data.go.kr/1421000/mssBizService_v2/getbizList_v2
FTC Do Not Call Reported Calls|https://api.ftc.gov/v0/dnc-complaints
Velib|https://velib-metropole-opendata.smovengo.cloud/opendata/Velib_Metropole/station_status.json
@Cats|https://api.thecatapi.com/v1/breeds?lang=it
@NekosBest|https://nekos.best/api/v2/hug?amount=2
@Proofile|https://proofile.ai/api/stats
@Shumi|https://api.shumi.ai/api/cli/watch/funding?interval=30
@OOPSpam|https://api.oopspam.com/v1
@domscout|https://api.domscout.io/jobs
@Host.io|https://host.io/api/full/facebook.com?token=
@JSONsilo.com|https://api.jsonsilo.com/api/v1/manage/silos
@QR Codes|https://qr-api.62-238-102-93.sslip.io/me
@ScrapingAnt|https://api.scrapingant.com/v2/usage?x-api-key=
@ScrapingDog|https://api.scrapingdog.com/google/ai_mode/?query=scrapingdog
@Stophy|https://api.stophy.dev/v1/browsers/br_YrVfk8-ZcWfe6tfs/live
@DynamicDocs|https://api.advicement.io/v1/templates/
@OCR.Space|https://api.ocr.space/parse/imageurl?url=https://dl.a9t9.com/ocr/solarcell.jpg&language=chs&isOverlayRequired=true
@EIA Open Data|https://api.eia.gov/v2/electricity/retail-sales
@AuraStream|https://api.aurastream.unbiased-alpha.com/timeseries
@VAT Validation|https://vat.abstractapi.com/v1/calculate
@CalorieNinjas|https://api.calorieninjas.com/v1/recipe?query=
@LotteryData.io|https://api.lotterydata.io/powerball/v1/latest
@PandaScore|https://api.pandascore.co/additions
@geoPlugin|https://api.geoplugin.com/me
@IP Address Details|https://api.ipinfo.io/lite/me?token=
@Geocod.io|https://api.geocod.io/v2.2/lists
@IP Geolocation|https://ipgeolocation.abstractapi.com/v1/
@ShelfWatch CPSC Recalls|https://stxai.app/api/scan?url=https://stxai.app
@BuildData|https://api.builddata.ca/zone?lat=43.65&lng=-79.38
@FEC|https://api.open.fec.gov/v1/legal/search/
@National Park Service, US|https://developer.nps.gov/api/v1/parks?stateCode=me
@ProcureData|https://api.procuredata.ca/award
@ERstat|https://erstat.ca/api/v1/history
@Voxell Forge|https://api.voxell.ai/api/v1/e
@GNews|https://gnews.io/api/v4/search?q=AI&lang=en
@Enigma Public|https://api.enigma.com/v2/kyb/?package=verify
@LinkPreview|https://api.linkpreview.net/?q=https://google.com
@NASA|https://api.nasa.gov/planetary/apod
@Whoisfreaks|https://api.whoisfreaks.com/v2.0/whois/live?domainName=whoisfreaks.com&format=json
@Best Buy|https://api.bestbuy.com/v1/stores?format=json&show=city
@Ayrshare|https://api.ayrshare.com/api
@TrendsMCP|https://api.trendsmcp.ai/api
@Vessel Class Finder|https://api.vesselclassfinder.com/usage
@UrlBae|https://urlbae.com/api/qr?limit=2&page=1
@CarAPI|https://api.carapi.dev/v1/plate-to-vin/WO91287?country=PL
@Meteosource|https://www.meteosource.com/api/v1/flexi/map?key=
@Weatherbit|https://api.weatherbit.io/v2.0/alerts
@Abstract Public Holidays|https://api.abstractapi.com/v1/usage/
@API Ninjas Horoscope|https://api.api-ninjas.com/v1/horoscope?zodiac=virgo
@Climate Data Online|https://www.ncei.noaa.gov/cdo-web/api/v2/data?datasetid=
@Quran Foundation Content API|https://apis.quran.foundation/content/api/v4
@ScrapingAnt Markdown|https://api.scrapingant.com/v2/usage?x-api-key=
@TimeZoneDB|http://api.timezonedb.com/v2.1/get-time-zone?format=json&by=zone&zone=America/Chicago
@YouTube Data API|https://youtube.googleapis.com/youtube/v3/videos""".splitlines()
A = "Mozilla/5.0 (compatible; Ronzapi/1.0; +https://github.com/lucabolza/elencoAPI)"
def una(x):
    n, u = x.split("|", 1); t = time.time()
    def esito(c, h, b): return [n, u, c, h.get("Content-Type", ""), h.get("Access-Control-Allow-Origin", ""), round((time.time()-t)*1000), len(b), b[:220].decode("utf-8", "replace")]
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": A, "Accept": "*/*", "Origin": "https://lucabolza.github.io"}), timeout=30) as r: return esito(r.status, r.headers, r.read(6_000_000))
    except urllib.error.HTTPError as e: return esito(e.code, e.headers, e.read(3000))
    except Exception as e: return [n, u, 0, str(e)[:120], "", 0, 0, ""]
with ThreadPoolExecutor(20) as g:
    for r in g.map(una, L): print(json.dumps(r, ensure_ascii=False))
