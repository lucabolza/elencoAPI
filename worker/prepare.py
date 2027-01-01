"""Generate bundled metadata from the already built static site, offline."""
import json
import sys
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = Path(sys.argv[1] if len(sys.argv)>1 else ROOT.parent / "_sito").resolve()
total = 0
for name in ("catalog", "index"):
    data = json.loads((SITE / "api/v1" / (name+".json")).read_text())
    target = ROOT / ("generated-"+name+".mjs")
    payload = "export default "+json.dumps(data, ensure_ascii=True,separators=(",",":"))+";\n"
    target.write_text(payload)
    total += len(gzip.compress(payload.encode()))
print(f"Generated offline metadata modules; compressed size approximately {total:,} bytes")
files = [p for p in SITE.rglob("*") if p.is_file()]
if len(files)>20000 or any(p.stat().st_size>25*1024*1024 for p in files):
    sys.exit("Static assets exceed conservative Cloudflare Free deployment limits")
