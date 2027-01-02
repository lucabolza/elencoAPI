"""Browser regression tests for Studio, entirely local; no provider requests."""
import functools
import os
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(ROOT/"_sito")))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        opts={"headless":True}
        if os.environ.get("CHROMIUM_PATH"): opts["executable_path"]=os.environ["CHROMIUM_PATH"]
        browser=p.chromium.launch(**opts)
        for width in (320,390,1440):
            for lang in ("it","en"):
                page=browser.new_page(viewport={"width":width,"height":850},is_mobile=width<700,has_touch=width<700)
                errors=[]
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.route("https://lucabolza.github.io/elencoAPI/discover/style.css",lambda route:route.fulfill(path=str(ROOT/"_sito/discover/style.css"),content_type="text/css"))
                page.route("https://lucabolza.github.io/elencoAPI/logo.svg",lambda r:r.fulfill(body="",content_type="image/svg+xml"))
                page.goto(f"http://127.0.0.1:{server.server_port}/discover/{lang}/studio.html")
                page.locator("#studio-query").fill("treni" if lang=="it" else "trains")
                page.locator("#studio-panel button[type=submit]").click()
                page.locator(".studio-card").first.wait_for()
                assert page.locator(".studio-card").count()>=2
                page.locator(".studio-card > button").nth(0).click()
                page.locator(".studio-card > button").nth(1).click()
                page.locator('[data-mode=compare]').click()
                assert page.locator("table tr").count()>=5
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),("compare",width,lang)
                page.locator('[data-mode=zero]').click()
                page.locator("#studio-project").fill("voli treni meteo" if lang=="it" else "flights trains weather")
                page.locator("#studio-panel button[type=submit]").click()
                page.locator("#studio-result h2").wait_for()
                assert page.locator("#studio-result section").count()>=3
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),("zero",width,lang)
                page.locator('[data-mode=health]').click()
                page.locator("#studio-health-query").wait_for()
                page.locator("#studio-health-query").fill("Digitraffic")
                page.locator("#studio-panel button[type=submit]").click()
                page.locator("#studio-result .studio-card").first.wait_for()
                assert page.locator(".studio-history").count()>0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),("health",width,lang)
                assert not errors,errors
                print(width,lang,"OK")
                page.close()
        browser.close()
finally:
    server.shutdown()
