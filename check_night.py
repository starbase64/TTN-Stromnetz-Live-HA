"""Desktop and phone checks of UTC, actual timezones, lights and ground tracks."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,os,urllib.request
root='https://starbase64.github.io/TTN-Stromnetz-Live-HA/'
html=Path('app/europa.html').read_text()
if os.getenv('CHECK_DEPLOYED'):
    for _ in range(34):
        html=urllib.request.urlopen(root+'europa.html?ci='+str(int(time.time())),timeout=15).read().decode()
        if 'function zoneLabels()' in html:break
        time.sleep(15)
probe="""
 window.dayInfo=()=>[!!zoneMap,!!nightImage,layer,follow,loaded?.t]
 window.clocks=()=>[[13.4,52.5],[77.2,28.6],[85.32,27.7],[-74,40.7],[139.7,35.6]].map(p=>clockAt(zoneAt(...p)))
 window.nightView=()=>{pauseSpin();cx=15;cy=38;zoom=.55;camera();earthUpdate()}
 window.seeLights=()=>{const a=ctx.getImageData(0,0,canvas.width,canvas.height).data;let n=0
 for(let j=0;j<a.length;j+=4)if(a[j]>110&&a[j]>a[j+2]&&a[j+3]>100)n++
 return n}
"""
anchor=' localize();initAtlas();earthUpdate()'
assert html.count(anchor)==1
html=html.replace(anchor,probe+anchor)
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    for width in [1540,390]:
        p=b.new_page(viewport={'width':width,'height':940},locale='de-DE')
        errors=[]
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.route('https://localhost/europa.html*',lambda r:r.fulfill(body=html,content_type='text/html'))
        p.add_init_script("""window.__dashCount=0;const g=CanvasRenderingContext2D.prototype,old=g.stroke;g.stroke=function(){if(this.getLineDash().length)window.__dashCount++;old.apply(this,arguments)}""")
        p.goto('https://localhost/europa.html#wetter',wait_until='domcontentloaded')
        p.wait_for_function('window.dayInfo && dayInfo()[4]')
        p.wait_for_timeout(2100)
        print('Initial',width,p.evaluate('dayInfo()'),errors)
        assert p.input_value('#layerMenu')=='night'
        assert 'UTC' in p.inner_text('#utcNow')
        p.evaluate('nightView()')
        p.wait_for_function('dayInfo()[0]&&dayInfo()[1]')
        clocks=p.evaluate('clocks()')
        print('Clocks',clocks)
        assert clocks[1]['offset']=='UTC+5:30' and clocks[2]['offset']=='UTC+5:45'
        assert clocks[4]['offset']=='UTC+9'
        p.locator('#mapScrub').evaluate("(el)=>{el.value=4;el.dispatchEvent(new Event('input'))}")
        p.wait_for_timeout(500)
        print('Lights',width,p.evaluate('seeLights()'))
        assert p.evaluate('seeLights()')>0
        if os.getenv('SCREEN'):
            import base64
            def shot():
                data=base64.b64encode(p.locator('#wsvg').screenshot(type='jpeg',quality=78)).decode()
                print('PICstart')
                for i in range(0,len(data),3000): print('PIC'+data[i:i+3000])
                print('PICend')
            shot()
        for rate in ['12×','16×','20×']:
            p.select_option('#rate',rate)
            v=p.input_value('#mapScrub')
            p.click('#playFrames');p.wait_for_timeout(660);p.click('#playFrames')
            print('Playback',rate,v,p.input_value('#mapScrub'))
            assert p.input_value('#mapScrub')!=v
        p.click('#nowFrame')
        for k in ('stations','starlink','weather','gnss','science'):
            p.evaluate('window.__dashCount=0')
            p.select_option('#envTools select',k)
            p.wait_for_function("document.querySelector('#envTools span').textContent.includes('SGP4')")
            p.wait_for_timeout(950)
            print('Tracks',k,p.evaluate('window.__dashCount'))
            if k in ('stations','starlink'):assert p.evaluate('window.__dashCount')>0
            if os.getenv('SCREEN') and k=='starlink' and width==390:shot()
        p.click('#optionsToggle')
        assert len(p.locator('#mapOptions input[type=checkbox]').all())>=8
        print('Errors',errors)
        assert not errors
        p.close()
