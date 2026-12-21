import urllib.request,json,collections
from playwright.sync_api import sync_playwright
from pathlib import Path
import time
root='https://starbase64.github.io/TTN-Stromnetz-Live-HA/globe/'
rows=json.load(urllib.request.urlopen(root+'gauges.json'))
print(collections.Counter(k for *_,m in rows for k in m))
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport={'width':390,'height':840},locale='de-DE')
 p.on('pageerror',lambda e: print('ERROR',e))
 p.on('response',lambda r:print('API',r.status,r.url[:60]) if 'open-meteo' in r.url else None)
 p.route('https://localhost/europa.html*',lambda r:r.fulfill(body=Path('app/europa.html').read_text(),content_type='text/html'))
 p.goto('https://localhost/europa.html#wetter')
 for k in ['W','Q','WT','gws','lights','dust','ocean_current_velocity','soil_moisture_0_to_1cm','starlink','stations']:
  p.select_option('#envTools select',k)
  if p.is_visible('#envTools button'):p.click('#envTools button')
  p.wait_for_timeout(1800)
  print(k,p.locator('#envTools span').text_content())
  if k=='starlink':
   p.wait_for_timeout(2000)
   print('Starlink',p.locator('#envTools span').text_content())
