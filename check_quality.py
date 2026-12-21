"""Measure rendering resolution and verify both drawing paths, rotation and zoom."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,os,urllib.request,base64
html=Path('app/europa.html').read_text()
if os.getenv('CHECK_DEPLOYED'):
 for _ in range(40):
  html=urllib.request.urlopen('https://starbase64.github.io/TTN-Stromnetz-Live-HA/europa.html?test='+str(int(time.time())),timeout=15).read().decode()
  if 'const mid=wrap(west+' in html:break
  time.sleep(15)
probe="""
 window.inspectQuality=()=>({cx,zoom,gl:gpuEarth.active(),img:texture.get('marble')?.width,lines:zonePaths?.length,
  data:!!nightImage&&!!atlas.length,base:base.width,baseHeight:base.height,ink:ink.width,canvas:gpuEarth.surface.width,W,H,R})
 window.testView=(z,lon,lat)=>{pauseSpin();zoom=z;cx=lon;cy=lat;camera();earthUpdate()}
 window.bench=async()=>{
  const results=[];spinning=true;clearTimeout(spinTimer)
  for(let i=0;i<7;i++){
   await new Promise(requestAnimationFrame)
   const start=performance.now()
   cx+=.12;camera();ground();decorate();render(true)
   results.push(performance.now()-start)
  }
  spinning=false;return results.sort((a,b)=>a-b)[3]
 }
"""
anchor=' localize();initAtlas();'
assert html.count(anchor)==1
html=html.replace(anchor,probe+anchor)
with sync_playwright() as pw:
 b=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if 'CHROME_BIN' in os.environ else {'channel':'chrome'}),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
 for gpu,width in [(True,1910),(True,390),(False,1280)]:
  p=b.new_page(viewport={'width':width,'height':1410 if width>500 else 855},device_scale_factor=1 if width>500 else 2,locale='de-DE')
  p.add_init_script("localStorage.setItem('ttn-pixelshift','off')")
  errors=[]
  p.on('pageerror',lambda e: errors.append(str(e)))
  p.on('console',lambda msg:print(msg.text[:240]) if 'fallback' in msg.text else None)
  if not gpu:p.add_init_script("const gc=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){return k==='webgl2'?null:gc.call(this,k,...a)}")
  p.route('https://localhost/europa.html*',lambda r:r.fulfill(body=html,content_type='text/html'))
  p.goto('https://localhost/europa.html#wetter',wait_until='domcontentloaded')
  p.select_option('#categoryMenu','earth')
  p.click('#earthRotate')
  if width>1500:p.add_style_tag(content='#weather .wmap{width:100%!important;min-height:1100px!important}#weather{display:block!important}body.wx #weather #wsvg{height:68vh!important;min-height:68vh!important;flex:none!important}')
  p.wait_for_function("window.inspectQuality&&inspectQuality().data")
  p.wait_for_timeout(2000)
  print('Render',p.evaluate('inspectQuality()'),errors)
  p.wait_for_function("inspectQuality().lines>0&&inspectQuality().img===4096",timeout=30000)
  q=p.evaluate('inspectQuality()')
  assert q['gl']==gpu and q['ink']>=q['W']
  if gpu:assert q['canvas']>=q['W']*.95
  else:assert q['base']*q['baseHeight']>=min(440000,q['W']*q['H'])
  p.wait_for_function('inspectQuality().cx!=='+str(q['cx']))
  p.evaluate('testView(0,42.5,23)')
  p.wait_for_timeout(700)
  def capture():
   if not os.getenv('SCREEN'):return
   data=base64.b64encode(p.locator('#wsvg').screenshot(type='jpeg',quality=84)).decode()
   print('PICstart')
   for i in range(0,len(data),3000):print('PIC'+data[i:i+3000])
   print('PICend')
  capture()
  print('Render median main thread ms',p.evaluate('bench()'))
  for z in [1.4,2.4,0]:
   p.evaluate('z=>testView(z,12,49)',z)
   p.wait_for_function('inspectQuality().gl==='+str(gpu and z<=2.25).lower())
   result=p.evaluate('inspectQuality()')
   print('quality',z,result)
   assert result['gl']==(gpu and z<2.25)
  p.click('#earthFlat')
  p.wait_for_function('!inspectQuality().gl')
  assert not p.evaluate('inspectQuality().gl')
  p.click('#earthFlat')
  p.wait_for_timeout(1000)
  assert not errors,errors
  p.close()
