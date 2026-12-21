from playwright.sync_api import sync_playwright
import time,urllib.request,json
root='https://starbase64.github.io/TTN-Stromnetz-Live-HA/'
rows=json.load(urllib.request.urlopen(root+'globe/gauges.json'))
print('V series',[(n,m['V']) for x,y,n,m in rows if 'V' in m][:3])
for attempt in range(32):
    url=root+'europa.html?test='+str(int(time.time()))+'#wetter'
    try:
        if b'envTools' in urllib.request.urlopen(url,timeout=12).read():break
    except Exception as e: print(e)
    time.sleep(15)
else: raise RuntimeError('No new version')
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    p=b.new_page(viewport={'width':390,'height':840},locale='de-DE')
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(url,wait_until='domcontentloaded')
    print(p.locator('#envTools option').all_text_contents())
    for k in ['W','Q','WT','gws','rtzsm','lights','pm2_5','wave_height','starlink','stations','gnss','weather','science']:
        p.select_option('#envTools select',k)
        if p.is_visible('#envTools button'):
            p.click('#envTools button')
        p.wait_for_timeout(350)
        p.wait_for_function("()=>{const t=document.querySelector('#envTools span').textContent;return t && !/Lade|Loading/.test(t)}")
        print(k,p.locator('#envTools span').text_content())
        if k=='starlink':
            print('render',p.evaluate("""async()=>{let start=performance.now();for(let i=0;i<8;i++){document.getElementById('zoomIn').click();await new Promise(requestAnimationFrame)}return performance.now()-start}"""))
    print('Browser errors',errors)
    assert not errors
