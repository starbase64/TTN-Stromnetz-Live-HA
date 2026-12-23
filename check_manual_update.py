"""Simulate the HA dashboard, version endpoint and action without a host restart."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,re,os
update,=[v for v in re.findall(r'<script>.*?</script>',Path('app/europa.html').read_text(),re.S) if 'id="checkRelease"' in v]
with sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if 'CHROME_BIN' in os.environ else {'channel':'chrome'}))
    for scenario in ['ok','error','hold','missing','denied','upgrade']:
        p=b.new_page()
        data=dict(version='v4.22.0',state='hold' if scenario=='hold' else 'ok',checked=100)
        def route(r):
            url=r.request.url
            if url.endswith('/dashboard'):
                return r.fulfill(content_type='text/html',body="""<home-assistant></home-assistant><script>
                window.calls=[]
                document.querySelector('home-assistant').hass={services:{shell_command:{ttn_stromnetz_update:{}}},callService:async(...a)=>{
                calls.push(a);if(window.deny)throw Error();await fetch('/signal')}}
                </script><iframe src="/local/stromnetz-live/v4.22.0/europa.html#wetter"></iframe>""")
            if url.endswith('version.json'):return r.fulfill(json=data)
            if url.endswith('/signal'):
                data.update(checked=101,state='error' if scenario=='error' else 'ok')
                if scenario=='upgrade':data.update(version='v4.23.0')
                return r.fulfill(body='ok')
            if url.endswith('/latest'):return r.fulfill(json={'tag_name':'v4.23.0'},headers={'Access-Control-Allow-Origin':'*'})
            if 'europa.html' in url:
                return r.fulfill(content_type='text/html',body='<html lang="de"><p id="updateStatus"></p>'+update+'</html>')
            return r.abort()
        p.route('**/*',route)
        p.goto('http://localhost/dashboard')
        if scenario=='missing':p.evaluate("document.querySelector('home-assistant').hass.services={}")
        if scenario=='denied':p.evaluate('window.deny=true')
        f=p.frames[1]
        f.locator('#checkRelease').click()
        if scenario=='upgrade':f.wait_for_url('**/v4.23.0/europa.html#wetter',timeout=6500)
        else:
            expected=dict(ok='ist aktuell',error='fehlgeschlagen',hold='pausiert',missing='Aktion fehlt',denied='nicht starten')[scenario]
            f.get_by_text(expected).wait_for(timeout=5500)
            f.locator('#checkRelease:enabled').wait_for(timeout=4000)
        assert p.evaluate('calls')==([] if scenario in ('missing','hold') else [['shell_command','ttn_stromnetz_update',{}]])
        print(scenario,'OK')
        p.close()
    for page in ['index.html','europa.html','nachrichten.html']:
        p=b.new_page()
        def local(r):
            if 'europa.html' in r.request.url:return r.fulfill(content_type='text/html',body=Path('app','europa.html').read_text())
            if r.request.url.endswith(page):return r.fulfill(content_type='text/html',body=Path('app',page).read_text())
            if r.request.url.endswith('version.json'):return r.fulfill(json={'version':'v4.22.0','state':'ok','checked':100})
            return r.abort()
        p.route('**/*',local)
        p.goto('http://localhost/local/stromnetz-live/v4.22.0/'+page)
        p.locator('#releaseState').evaluate('b=>b.click()',timeout=5000)
        p.locator('#releaseInfo #checkRelease').wait_for(timeout=4000)
        assert p.locator('#checkRelease').inner_text() in ('Stromnetz jetzt aktualisieren','Update Stromnetz now')
        print(page,'OK')
        p.close()
