import os, threading, functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('RONZAPI_CHROMIUM'))
 for width,height in [(320,640),(360,800),(390,844),(430,932),(768,1024),(1440,900)]:
  for lang in ['index.html','en.html']:
   page=browser.new_page(viewport={'width':width,'height':height},is_mobile=width<701,has_touch=width<701)
   errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
   page.route('https://fonts.googleapis.com/**',lambda route:route.abort())
   page.goto(f'{url}/{lang}');page.locator('#num b').first.wait_for()
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(width,lang,'home overflow')
   if width<=700:
    assert page.locator('#mobile-filters').is_visible()
    page.locator('#mobile-filters').click()
    assert page.locator('#f-price').is_visible()
    assert page.locator('#f-license').is_visible()
    page.locator('#f-nokey').click()
    assert '(1)' in page.locator('#mobile-filters').inner_text()
    page.locator('#f-nokey').click()
    page.locator('#mobile-filters').click()
   assert page.locator('#group-nav [data-group]').count()==13
   page.locator('[data-group="travel"]').click()
   assert page.locator('#cats a').count()==4
   page.locator('[data-group=""]').click()
   page.locator('#topic-select').select_option('rail')
   page.locator('#l li').first.wait_for()
   assert page.locator('#h').inner_text() in ('Treni e ferrovie','Trains & railways')
   page.locator('#back').click()
   page.locator('#project-title').click()
   page.locator('#project-query').fill('voli hotel treni meteo' if lang=='index.html' else 'flights hotels trains weather')
   page.locator('#project-submit').click()
   assert page.locator('#project-result .project-component').count()>=4
   assert page.locator('#project-copy').is_visible()
   page.locator('#project-code-title').click()
   page.locator('#project-language').select_option('Python')
   assert 'requests.get' in page.locator('#project-code-text').inner_text()
   page.locator('#project-code-title').click()
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(width,lang,'project overflow')
   page.locator('#project-title').click()
   page.locator('#q').fill('treni senza chiave' if lang=='index.html' else 'trains without key')
   page.locator('#l li').first.wait_for()
   assert page.locator('#l li').count()>=2
   page.locator('#l [data-a=related]').first.click()
   assert page.locator('#l .related-panel').first.is_visible()
   assert page.locator('#l .related-panel [data-related-compare]').count()>0
   page.locator('#l [data-a=related]').first.click()
   compare=page.locator('#l [data-a=compare]')
   for i in range(min(4,compare.count())): compare.nth(i).click()
   assert '(4/4)' in page.locator('#cmp h2').inner_text()
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(width,lang,'compare overflow')
   if width<=700:
    assert page.locator('#compare-dock').is_visible()
    page.locator('#compare-jump').click()
    assert page.locator('#cmp .scroll').evaluate('(e)=>e.scrollWidth>e.clientWidth')
    if width==390 and lang=='index.html' and os.environ.get('RONZAPI_MOBILE_SCREENSHOT'):page.screenshot(path=os.environ['RONZAPI_MOBILE_SCREENSHOT'])
    page.locator('#compare-reset').click()
   else:page.locator('#cmp [data-clear]').click()
   assert not page.locator('#cmp').is_visible()
   if width in (390,1440):
    # The only outbound trial request is intercepted: test rendering without hitting providers in CI.
    page.route('https://**',lambda route:route.abort())
    page.route('https://api.tvmaze.com/**',lambda route:route.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body='[{"id":123}]'))
    page.locator('#q').fill('TVMaze')
    # Wait for the debounced search to replace the previous railway results.
    card=page.locator('#l li').filter(has=page.get_by_role('heading',name='TVMaze',exact=True))
    trial=card.locator('[data-a=trial]')
    trial.wait_for();trial.click()
    page.locator('.trial-send').click()
    try: page.locator('.trial-result').wait_for(timeout=12000)
    except Exception: raise AssertionError(page.locator('.trial-status').inner_text())
    assert '123' in page.locator('.trial-result').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(width,lang,'trial overflow')
   assert not errors,errors
   print(width,lang,'OK')
   page.close()
 browser.close()
server.shutdown()
