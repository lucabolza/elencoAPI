# Cloudflare — staged migration (Free only)

GitHub Pages remains the production site until the account owner authorizes
the Cloudflare connection and the preview passes. No paid plan is required
for the intended architecture; free quotas may limit usage. Do not enable
paid usage, KV, D1, R2, AI, or a third-party analytics subscription.

1. Obtain the complete successful GitHub Pages build artifact (including
   archive and attribution files); extract as `_sito/`. Never deploy a partial
   build. For an offline catalogue-only preview run `python3 publish_catalog.py`.
2. Run `python3 worker/prepare.py _sito` and the Python/Node tests.
3. In a Cloudflare Workers Free project named `ronzapi`, use
   `worker/entry.mjs` as the module entry, bundle imports, and attach
   `_sito` as static assets with binding `ASSETS`. Route the dynamic paths
   `/api/v1/search`, `/api/v1/stats`, `/api/v1/categories`,
   `/api/v1/apis/*` and `/mcp` to the Worker. Other paths should use static
   assets first. Configure HTTPS; no secrets are needed. The generated
   modules must be included in the bundle, not in public assets.
4. Test the workers.dev address: home, archive chunks, source notices, JSON,
   REST, MCP initialize/list/call and invalid inputs. Inspect actual CPU and
   request quotas in the dashboard; the Node benchmark is not a Workers
   measurement. If limits are exceeded, keep static endpoints available.
5. For a chosen domain, rebuild using `python3 publish_catalog.py --out _sito
   --base https://YOUR-DOMAIN/` and update homepage canonical/hreflang
   links and structured data to the same base. Verify redirects, sitemap and
   both languages before changing DNS. No DNS or domain changes have been made.
6. Connect the existing GitHub build to Cloudflare only after reviewing
   permissions. Use a scoped deployment token and keep it out of the repo.
   Enable free analytics only with an appropriate privacy notice. Submit
   the final sitemap to Search Console. Keep Pages as an immediate fallback.

The dynamic service is read-only and does not proxy or execute upstream
APIs/MCP servers. Five MCP tools use recorded catalogue metadata. The
local stdio implementation can be tested without Cloudflare. Remote
interoperability, registry submission, and live free-tier performance
remain to be verified before announcing a hosted MCP service.

## API-only preview (deployed 2027-01-02)

Free account `lukabolza`, Worker `ronzapi`:
https://ronzapi.lukabolza.workers.dev/api/v1/stats

The preview is not a full-site migration. The root redirects to GitHub Pages;
static JSON files are served by GitHub Pages. The bundled snapshot is
immutable until redeployed. The live stats, search and compare GET routes
were tested successfully in a browser. MCP tool calls passed local tests;
remote client interoperability and sustained CPU usage still require testing.

To reproduce the API-only module bundle, run `python3 publish_catalog.py --out _sito`,
then `python3 worker/prepare.py _sito`. Upload modules with
`worker/preview.mjs` as entry point: `worker.mjs`, both generated modules,
and `motore.js` bundled as ESM. No asset binding, credentials, or paid
products are required. If uploading raw ESM modules rather than bundling,
convert the last CommonJS export of motore.js to `export default creaMotore;`
and update the import in worker.mjs accordingly.

## Automatic snapshot synchronization
The Pages workflow now uploads a compact catalogue/index artifact and, only
after successful Pages publication, can upload the read-only preview. Enable
it by adding a GitHub Actions repository secret named `RONZAPI_CF_TOKEN`
with a scoped Cloudflare account API token for Workers Scripts write in the
lukabolza account only. Never paste the token into chat or commit it.
If the secret is absent, the job explicitly skips deployment. The existing
Worker and GitHub Pages stay available. The script uploads no asset archive
and smoke-tests the published snapshot, REST search and legacy MCP tool list.
The Cloudflare account must remain on Free.
