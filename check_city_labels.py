"""Exercise the actual dashboard with public production data in a headless browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,os
root='https://starbase64.github.io/TTN-Stromnetz-Live-HA/'
html=Path('app/europa.html').read_text()
if os.getenv('CHECK_DEPLOYED'):
    import urllib.request
    for _ in range(32):
        html=urllib.request.urlopen(root+'europa.html?ci='+str(int(time.time())),timeout=15).read().decode()
        if 'const mid=wrap(west+' in html:break
        time.sleep(15)
probe="""
 window.spinStatus=()=>[spinning,cx,inView,cy]
 window.inspectMap=(x,y,z,mode)=>{
   cx=x;cy=y;zoom=z;flat=mode;dragging=false;camera();decorate()
   return hits.map(({a,b,w,h,text,name,kind,extra,v})=>({a,b,w,h,text,name,kind,extra,c:v.c,p:v.p}))
 }
 window.mapReady=()=>[!!cityBins,atlas.length,!!temps,temps?.t]
"""
anchor=' localize();initAtlas();'
assert html.count(anchor)==1
html=html.replace(anchor,probe+anchor)
with sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if 'CHROME_BIN' in os.environ else {'channel':'chrome'}))
    for width in [1540,390]:
        p=b.new_page(viewport={'width':width,'height':940},locale='de-DE')
        p.add_init_script("localStorage.setItem('ttn-pixelshift','off')")
        errors=[]
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.route('https://localhost/europa.html*',lambda r:r.fulfill(body=html,content_type='text/html'))
        p.add_init_script("localStorage.setItem('ttn.globe.autorotate','0')")
        p.goto('https://localhost/europa.html#wetter',wait_until='domcontentloaded')
        p.wait_for_function('window.mapReady && mapReady().slice(0,3).every(Boolean)',timeout=50000)
        print('ready',width,p.evaluate('mapReady()'))
        p.locator('#earthRotate').scroll_into_view_if_needed()
        p.wait_for_function('spinStatus()[0]&&spinStatus()[1]!==31.3&&spinStatus()[3]===23')
        p.click('#earthRotate')
        stopped=p.evaluate('spinStatus()')
        p.wait_for_timeout(450)
        assert not stopped[0] and stopped[1]==p.evaluate('spinStatus()[1]')
        p.reload(wait_until='domcontentloaded')
        p.wait_for_function('window.mapReady && mapReady().slice(0,3).every(Boolean)',timeout=50000)
        assert p.evaluate('spinStatus()[0]')
        p.wait_for_function('spinStatus()[0]&&spinStatus()[1]!==31.3&&spinStatus()[3]===23')
        p.click('#zoomIn')
        assert not p.evaluate('spinStatus()[0]')
        p.wait_for_timeout(400)
        p.click('#earthFlat')
        assert p.is_disabled('#earthRotate')
        p.click('#earthFlat')
        print('Rotation OK',width)
        p.select_option('#categoryMenu','earth')
        p.select_option('#layerMenu','base')
        for x,y,z,flat in [(-101,46,2,False),(-100,48,1.5,False),(-77,39,3,False),(98,61,2.4,False),(14,24,2.8,False),(79,31,2,False),(-105,52,2,True),(37.62,55.75,3.8,False),(139.75,35.67,4.2,False),(179,0,1.7,True)]:
            data=p.evaluate('args=>inspectMap(...args)',[x,y,z,flat])
            cities=[a for a in data if a['kind'] in ('capital','town')]
            models=[a for a in data if a['kind']=='model']
            print('view',width,x,z,flat,len(cities),len(models),[(a['name'],a.get('p')) for a in cities[:9]])
            assert data
            if x==-101: assert {'us','ca'}<={a['c'] for a in cities}
            for i,a in enumerate(data):
                if a['kind']=='model':assert a['text'].endswith('°')
                if a['kind']=='capital':
                    assert int(''.join(c for c in a['extra'] if c.isdigit()) or '0')==a['p']
                    if a['c']=='us':assert 100000<a['p']<2000000
                for d in data[:i]:
                    assert a['a']+a['w']<=d['a'] or d['a']+d['w']<=a['a'] or a['b']+a['h']<=d['b'] or d['b']+d['h']<=a['b']
        p.click('#languageSwitch')
        assert not errors,errors
        p.close()
