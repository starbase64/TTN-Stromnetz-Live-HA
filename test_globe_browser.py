from playwright.sync_api import sync_playwright
import time,struct,gzip,json,os
from pathlib import Path
from PIL import Image
import io
def route(r):
 u=r.request.url
 if 'europa.html' in u:return r.fulfill(body=Path('app/europa.html').read_text(),content_type='text/html')
 if 'gauges' in u:v=json.dumps([[12,39,'TEST',{'W':[33,'cm','2026-12-01T10:00:00Z']}]]).encode()
 elif 'gws.gz' in u:v=gzip.compress(b'["20261201",-180,90,90,90,4,2]\n'+bytes([42]*8))
 elif 'starlink.gz' in u:v=gzip.compress(json.dumps([time.time()-1,2,[['test',i] for i in range(15000)]]).encode()+b'\n'+struct.pack('<hhhh',1200,3900,1200,3900)*15000)
 elif 'lights.jpg' in u:
  buf=io.BytesIO();Image.new('RGB',(16,8),'orange').save(buf,'JPEG');v=buf.getvalue()
 elif 'air-quality' in u:v=json.dumps([{'current':{'time':time.time(),'dust':18},'current_units':{'dust':'µg/m³'}}]*25).encode()
 else:return r.abort()
 r.fulfill(body=v,headers={'Access-Control-Allow-Origin':'*'})
if __name__=='__main__':
 with sync_playwright() as pw:
  b=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if 'CHROME_BIN' in os.environ else {'channel':'chrome'}),args=['--no-sandbox'])
  for width in [1300,390]:
   p=b.new_page(viewport={'width':width,'height':850},locale='de-DE')
   errors=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.add_init_script("localStorage.setItem('ttn-pixelshift','off')")
   p.route('**/*',route)
   p.goto('https://localhost/europa.html#wetter');p.wait_for_timeout(500)
   print(errors,p.locator('#envTools').count(),p.evaluate('document.body.scrollWidth'))
   p.select_option('#categoryMenu','earth')
   for key in ['W','gws','lights','starlink','dust','']:
    p.click('#optionsToggle') if p.is_hidden('#mapOptions') else None
    p.select_option('#mapOptions select',key,timeout=2000)
    p.click('#optionsToggle')
    if key=='dust':p.click('#envTools button')
    p.wait_for_timeout(350)
    if key in ['W','gws']:p.locator('#wsvg').click()
    print(key,p.locator('#envTools span').text_content(),p.locator('#envTools output').text_content(),errors[:2])
   p.click('#languageSwitch',timeout=2000)
   print(p.locator('#mapOptions option').first.text_content())
   assert not errors,errors
   p.close()
