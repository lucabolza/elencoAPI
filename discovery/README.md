# Discovery — 2027-01-01

Research across public API documentation, scientific repositories, library
metadata, astronomy and operator-published Tor directories. Candidate
inventory: `deepweb_2027-01-01.tsv`.

- `response_observed`: a public HTTP response was observed through the web
  retrieval tool, without credentials. It may be cached; it is not an
  independent uptime measurement or permission to redistribute data.
- `documentation`: public documentation exists, but live data responses,
  exact authentication, costs, and terms may still require validation.
- `official_onion_unprobed`: a v3 address was published by the service operator,
  but it has not been tested over Tor in this environment.

Only the observed APIs have been integrated into the main JSON catalogue
in this batch. The EMODnet example payload is intentionally not stored.
Reactome and Debian Sources use lightweight service-version/status samples
rather than data records. Do not copy upstream datasets before checking
their terms. The other candidates do not change the homepage count.

The next discovery passes should focus on OAI-PMH Identify/metadata
repositories, IVOA RegTAP service endpoints, and OGC catalogues. Deduplicate
service identity rather than adding every dataset or endpoint as a new API.
The historic OAI-PMH ListFriends dump is not a current registry. OpenDOAR
requires a key; do not register or incur charges automatically.

For Tor, rely only on operator-published v3 addresses. Do not crawl
arbitrary onion sites, restricted resources, administration hosts,
marketplaces, or leak sites. Tor CollecTor is a machine-readable data
archive; Debian packages and the Tor Metrics website are repositories or
sites, not confirmed unique REST APIs. No Tor reachability is asserted.

## Second pass

`deepweb_2027-01-01_batch2.tsv` adds 17 documented services after
deduplication. Eight are listed in the catalogue: Historic Hansard
(response observed via web retrieval, potentially cached) and seven with
documented public, no-key access. Three already inventoried candidates —
OpenAIRE, ROR and Openverse — are promoted to documentation-only catalogue
entries after review of their official access terms. The remaining nine
stay in the discovery inventory, not counted as catalogue entries.

Documentation-only entries have no sample URL; checking their documentation
page does not establish API data availability. No payloads have been copied.
Useful provenance: Finna CC0 metadata only; ROR CC0 data according to
https://ror.readme.io/docs/basics; Statistics Denmark and Statistics Finland
CC BY 4.0 with attribution; OpenAIRE anonymous access per
https://graph.openaire.eu/faq; Openverse records report individual rights.
These notices do not grant rights to upstream linked resources.

## Global sports and football pass

`sport_global_2027-01-01.tsv` inventories 29 distinct prospective sources,
including football, odds, cricket, volleyball, esports, climbing, rugby,
orienteering and sports facilities. Eight catalogue entries were added:
seven documented interfaces and one static JSON feed (Openfootball).
The Serie A sample was observed through GitHub repository retrieval, not
an independent uptime measurement. All other entries have documentation
evidence only; no keys, accounts, subscriptions or data downloads were
obtained. The API-Sports volleyball product is distinct from its football
interface. Singapore is already represented by the government portal.
The remaining inventory is not counted in the catalogue. In particular,
a free tier does not imply a redistributable or commercially licensed
dataset. No changes were made to other projects or third-party services.

## General discovery and category coverage

`global_general_2027-01-01.tsv` covers food, recipes, tourism, transport,
aviation, TV and legal streaming, health, education, dictionaries, culture,
employment and other domains. Eight new documented interfaces are promoted
to the catalogue; other candidates are documented separately or identified
as already present. No credentials were obtained. The catalogue keeps the
same 54 stable category IDs and names. Descriptions and search aliases are
expanded for recipes, travel, aviation, rail, tourism, football and TV/streaming.

The initial web search covers all 54 category IDs; the actual queries and
first result links are logged in `category_coverage_2027-01-01.tsv`.
A result is not validation, endorsement, or a new catalogue entry.
Follow-up documentation review promotes seven additional entries, including
public calendars, dictionaries, library metadata, classical music metadata,
scientific dataset search and sandbox/test APIs. The general inventory
therefore contains 35 rows, 15 of which are new catalogue entries. No
protected content is downloaded or republished. Repeat category-by-category
research with local-language and registry queries before making any claim
of comprehensive coverage.

## Regional pass and evidence quality

The 27-row regional inventory adds seven documented services/feeds from
France, Portugal, South Korea, South Africa, Canada and New Zealand.
Known duplicates remain in the research inventory, not the catalogue.
Taiwan TDX is listed separately because the published pricing distinguishes
free browser visitor access from paid programmatic service. Other unclear
or conditional sources remain candidates; none was activated.

The generator now maps evidence only by exact name, category and official
documentation URL. Candidate/registry records do not confer catalogue
verification. Historical response observations are distinct from nightly
checks, and static feeds are distinguished as such. `api/v1/quality.json`
exposes counts and category-level coverage. `api/v1/paid-candidates.json`
and bilingual paid-inventory pages separate known paid sources. Existing
legacy entries are not presumed free just because they lack a mapped
pricing record; no bulk deletion or reclassification was performed.

## Underrepresented categories and reviewed pricing (2027-01-01)

Six documented entries were added; two Edamam products with only paid
plans and time-limited trial access were moved to the paid inventory. Their
original rows are preserved in `paid_legacy_2027-01-01.json`. The reviewed
pricing inventory records exact catalogue identities, official pricing
sources, date and usage limitations. Unreviewed entries are explicitly
unknown. Documentary evidence does not imply a successful call or a
redistribution licence. No keys, subscriptions or paid API calls were used.

## Pricing pass 2 and transport

22 additional entries have pricing evidence (42 total). IPinfo Lite is a
distinct free product; Japan ODPT and Vienna Wiener Linien are documented
transport sources, with pricing still unknown. Ireland NTA was already
present and was not duplicated. Official provider terms and quotas are
linked from the bilingual free-access landing pages. No upstream accounts,
API calls or subscriptions were created. English pages show provider
sources and catalogue descriptions; the detailed pricing notes are Italian.

## Education, safety and MCP (2027-01-01)

Ten newly documented entries and eight pricing reviews. OpenF1 live,
TheMealDB public app-store production and TheCocktailDB public production
are recorded separately as paid offerings; their distinct free historical
or development access remains in the catalogue. Metadata and official
documentation only; no provider credentials, subscriptions, personal
complaint records or MCP sessions were accessed. Newly discovered remote
MCP servers await the next scheduled handshake.

## Public-source pass — 2027-01-02
Five documented catalogue entries (SMHI SNOW, UK NaPTAN/NPTG, UK BODS, INSEE Melodi, TriMet), plus FinHub as a candidate only. No provider payload, keys, or subscriptions obtained. Documentation does not establish a successful API call; feed-specific access and reuse rules remain separate. Existing providers were matched by exact identity before adding pricing and scoped licensing evidence. Crossref abstracts, Finna linked resources and Eurostat exceptions are explicitly excluded from broad reuse claims. No license was inferred from a site's availability.

## Official statistical and central-bank sources — 2027-01-02
Six documented catalogue interfaces (Canada Valet, Riksbank, Chile BDE,
Australia ABS, Spain INE and Ireland CSO). Five additional free-access
reviews including existing BLS and ONS entries; ABS, INE and CSO pricing
remains unverified until explicitly confirmed. No accounts or data
downloads. Riksbank rates are indicative only, and the Chile API requires
account activation and an API token. Catalogue metadata only.
