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
