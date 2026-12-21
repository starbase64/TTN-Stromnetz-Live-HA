"""Desktop and phone checks of UTC, actual timezones, lights and ground tracks."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,os,urllib.request
root='https://starbase64.github.io/TTN-Stromnetz-Live-HA/'
html=Path('app/europa.html').read_text()
if os.getenv('CHECK_DEPLOYED'):
    for _ in range(34):
        html=urllib.request.urlopen(root+'europa.html?ci='+str(int(time.time())),timeout=15).read().decode()
        if 'const mid=wrap(west+' in html:break
        time.sleep(15)
probe="""
 window.testTicker=()=>{
  const base={source:'GDACS',t:now(),url:'https://www.gdacs.org/'}
  reports=[{...base,title:'Gewitterwarnung '.repeat(30)},{...base,title:'Kurz'}]
  tech=[];story=0;showNews()
  const timing=scrollNews.effect.getTiming()
  if(timing.iterations!==3)throw Error('ticker iterations')
  pauseNews.click()
  for(const n of [1,2]){
   scrollNews.currentTime=n*timing.duration+1
   if(!article.title.startsWith('Gewitter'))throw Error('skipped')
  }
  pauseNews.click();scrollNews.finish()
 }
 window.dayInfo=()=>[!!zoneMap,!!nightImage,layer,follow,loaded?.t,!!zonePaths]
 window.clocks=()=>[[13.4,52.5],[77.2,28.6],[85.32,27.7],[-74,40.7],[139.7,35.6]].map(p=>clockAt(zoneAt(...p)))
 window.nightView=()=>{pauseSpin();cx=15;cy=38;zoom=.55;camera();earthUpdate()}
 window.sweep=()=>{
   const save=[cx,cy,zoom,flat]
   const counts=[]
   const size=[W,H,R,S,C]
   W=1262;H=912;R=419;flat=false;cy=23;S=Math.sin(cy*rad);C=Math.cos(cy*rad)
   for(const [center,offsets] of [[42.5,['UTC+0','UTC+1','UTC+2','UTC+3','UTC+4','UTC+5','UTC+6','UTC+7']],[31.3,['UTC+1','UTC+2','UTC+3','UTC+4']],[-59,['UTC-2','UTC-3','UTC-4','UTC-5']]]){
    cx=center
    const fields=equatorFields()
    if(center===42.5){
     const visible=fields.slice().sort((a,b)=>a.x-b.x)
     console.log('zone positions',visible)
     if(visible.some(f=>f.clock.offset==='UTC+9')&&!visible.some(f=>f.clock.offset==='UTC+8'))throw Error('skipped UTC+8')
     const xs=offsets.slice(1,5).map(k=>fields.find(f=>f.clock.offset===k).x)
     if(xs[2]-xs[1]<85||xs[3]-xs[2]>150)throw Error('Central Africa spacing '+xs)
    }
    for(const offset of offsets){
     const f=fields.find(a=>a.clock.offset===offset)
     if(!f||f.fade<.9||clockAt(zoneAt(f.lon,0))?.offset!==offset)throw Error('missing or misplaced '+offset+' '+JSON.stringify(fields))
    }
   }
   ;[W,H,R,S,C]=size
   for(const mode of [false,true]){
    flat=mode;cy=mode?0:23;zoom=0
    const longitude=new Map()
    let last=new Map(),maxChange=0
    for(let i=0;i<=1440;i++){
     cx=i/4-180;camera()
     const fields=equatorFields()
     const next=new Map()
     for(const a of fields){
      const offset=a.clock.offset,p=screen(a.lon,0)
      if(clockAt(zoneAt(a.lon,0))?.offset!==offset)throw Error('wrong zone '+offset)
      if(!mode&&Math.hypot(Math.abs(a.x-W/2)+a.hw,Math.abs(a.y-H/2)+a.hh)>R+.001)throw Error('outside globe')
      if(!p||Math.hypot(p[0]-a.x,p[1]-a.y)>.01)throw Error('off equator')
      if(longitude.has(offset)&&longitude.get(offset)!==a.lon)throw Error('anchor changed')
      longitude.set(offset,a.lon);next.set(offset,a.fade)
      if(fields.some(b=>a!==b&&Math.abs(a.x-b.x)<a.hw+b.hw&&Math.abs(a.y-b.y)<2*a.hh))throw Error('overlap')
     }
     for(const k of new Set([...last.keys(),...next.keys()]))if(i)maxChange=Math.max(maxChange,Math.abs((last.get(k)||0)-(next.get(k)||0)))
     last=next
     if(!mode)counts.push(fields.length)
    }
    if(maxChange>.35)throw Error('abrupt opacity '+maxChange)
   }
   ;[cx,cy,zoom,flat]=save;camera()
   return [Math.min(...counts),Math.max(...counts),equatorAnchors().map(b=>[b.lon,b.clock.offset])]
 }
 window.seeLights=()=>{const a=ctx.getImageData(0,0,canvas.width,canvas.height).data;let n=0
 for(let j=0;j<a.length;j+=4)if(a[j]>110&&a[j]>a[j+2]&&a[j+3]>100)n++
 return n}
"""
anchor=' localize();initAtlas();'
assert html.count(anchor)==1
html=html.replace(anchor,probe+anchor)
with sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if 'CHROME_BIN' in os.environ else {'channel':'chrome'}),args=['--disable-webgl'])
    for width in [1540,390]:
        p=b.new_page(viewport={'width':width,'height':940},locale='de-DE')
        p.add_init_script("localStorage.setItem('ttn-pixelshift','off')")
        errors=[]
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.route('https://localhost/europa.html*',lambda r:r.fulfill(body=html,content_type='text/html'))
        p.add_init_script("""window.__dashCount=0;const g=CanvasRenderingContext2D.prototype,old=g.stroke;g.stroke=function(){if(this.getLineDash().length)window.__dashCount++;old.apply(this,arguments)}""")
        p.goto('https://localhost/europa.html#wetter',wait_until='domcontentloaded')
        assert p.input_value('#layerMenu')=='powerFlow'
        p.select_option('#categoryMenu','earth')
        p.wait_for_function('window.dayInfo && dayInfo()[4]')
        p.wait_for_timeout(2100)
        print('Initial',width,p.evaluate('dayInfo()'),errors)
        assert p.input_value('#layerMenu')=='night'
        assert 'UTC' in p.inner_text('#utcNow')
        p.evaluate('nightView()')
        p.wait_for_function('dayInfo()[0]&&dayInfo()[1]&&dayInfo()[5]')
        print('Equator',p.evaluate('sweep()'))
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        p.wait_for_function("document.querySelector('.wxFeed').clientWidth>0")
        p.evaluate('testTicker()')
        p.wait_for_function("document.querySelector('.wxFeed a').title.startsWith('Kurz')")
        assert p.evaluate("document.querySelector('.wxFeed a').getAnimations()[0].effect.getTiming().iterations===1")
        print('Ticker OK',width)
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
        assert p.is_hidden('#subMenu')
        for category,row,child in [('precip','snowfall','height'),('water','sea','wave_height'),('air','pm','pm10'),('airflow','winds','gust')]:
            p.select_option('#categoryMenu',category)
            p.select_option('#layerMenu',row)
            p.select_option('#subMenu',child)
            assert p.input_value('#subMenu')==child
            assert (width>820)==p.evaluate("['categoryMenu','layerMenu','subMenu'].every(x=>document.getElementById(x).offsetTop===document.getElementById('layerMenu').offsetTop)")
        p.select_option('#layerMenu','storm')
        assert p.is_hidden('#subMenu')
        p.select_option('#categoryMenu','space')
        for k in ('stations','starlink','weather','gnss','science'):
            p.evaluate('window.__dashCount=0')
            if k=='starlink':p.select_option('#layerMenu','satellites')
            elif k!='stations':p.select_option('#subMenu',k)
            assert p.input_value('#mapOptions select')==k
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
