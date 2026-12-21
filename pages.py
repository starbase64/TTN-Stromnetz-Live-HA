"""Build a standalone public snapshot. The HA installation is never accessed."""
import json, os, sys, time, shutil, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from app import de, eu, news

root = Path(__file__).resolve().parent
cache = root / 'web-cache'
site = root / '_site'
cache.mkdir(exist_ok=True)
site.mkdir(exist_ok=True)
os.chdir(cache)

def read(name):
    return json.loads(Path(name).read_text()) if Path(name).exists() else {}

def save(name, value):
    Path(name).write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',',':')))

def api(query):
    data = de.fetch('https://api.energy-charts.info/v2/' + query)
    license = data.get('license') or ''
    if (query.startswith('price?') or license) and not str(license).startswith('CC BY 4.0'):
        return None
    return data

def update_grid():
    now = int(time.time())
    today = de.dt.datetime.fromtimestamp(now, de.zone).date()
    span = f'?country=de&start={today-de.dt.timedelta(days=1)}&end={today}'
    queries = dict(gen='public_power'+span, cb='cbpf'+span, trade='cbet'+span,
                   pr='price?bzn=DE-LU&start='+str(today), wd='warnings',
                   fr=f'frequency?start={now-1800}&end={now}')
    data = read('daten.json')
    europe = read('europa.json')
    attempts = read('attempts.json')
    if not attempts.get('_validated'):
        for c in ('it','uk'):
            for field in ('g','l'):europe.get(c,{}).pop(field,None)
            attempts[c]=-1
        attempts['_validated']=now
    from highlights import pumps
    def task(key):
        try:
            raw = de.fetch('https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json') if key=='wd' else api(queries[key])
            if not raw:
                data.pop(key,None)
                return
            values = de.parse(key, raw, now)
            if values:
                data[key] = dict(v=values,at=now)
            if key=='fr':de.excursions(data,values)
            if key=='gen':europe.setdefault('de',{})['pumps']=pumps(raw,now)
            if key in ['gen','cb','pr']:
                for k in {'gen':'gl','cb':'f','pr':'p'}[key]:
                    val=eu.parse(k,raw,now)
                    if val:europe.setdefault('de',{})[k]=val
        except Exception as exc:
            print(key,exc)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(task,queries))
    de.storage(data,now,public=True)
    de.weekly_frequency(data,now,api)
    de.frequency_history(data,now,api)
    save('daten.json',data)
    blocked=set()
    def country(c):
        for k,route in [('g','public_power'),('f','cbpf'),('p','price')]:
            if k in blocked or (k=='p' and (c=='uk' or now-attempts.get('price-'+c,0)<3600)):continue
            try:
                args='bzn='+eu.Z.get(c,c.upper()) if k=='p' else f'country={c}&start={now-28800}&end={now}'
                raw=api(route+'?'+args)
                if k=='p':attempts['price-'+c]=now
                if not raw:
                    europe.get(c,{}).pop(k,None)
                    continue
                if k=='g':europe.setdefault(c,{})['pumps']=pumps(raw,now)
                for field in ('gl' if k=='g' else k):
                    val=eu.parse(field,raw,now)
                    if val:europe.setdefault(c,{})[field]=val
            except eu.urllib.error.HTTPError as e:
                if e.code==429:blocked.add(k)
                print(c,k,e)
            except Exception as e:print(c,k,e)
        attempts[c]=now
    # Stagger requests and rotate through the least recently attempted countries.
    for i,c in enumerate(sorted(eu.C[1:],key=lambda c:attempts.get(c,0))[:6 if len(attempts)>3 else 2]):
        if 'g' in blocked:break
        if i:time.sleep(32)
        country(c)
    save('attempts.json',attempts)
    save('europa.json',europe)

def weather():
    for _ in range(4):eu.weather()

def headlines():
    if time.time()-read('nachrichten.json').get('at',0)>3500:
        news.fetch = lambda k: eu.urllib.request.urlopen(eu.urllib.request.Request(
            news.feeds[k][1],headers={'User-Agent':'TTN-Stromnetz-Web/1.0 (+https://github.com/starbase64/TTN-Stromnetz-Live-HA)'}),timeout=15).read(4000001)
        news.run()

def replace_once(html,old,new):
    count=html.count(old)
    if count!=1:raise ValueError(f'Expected one match for {old[:60]!r}, found {count}')
    return html.replace(old,new,1)

def fast_weather(html):
    coords={name:[lat,lon] for _,name,lat,lon in eu.locations()}
    def literal(data):
        return json.dumps(data,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    block=(root/'weather-web.js').read_text().replace('__COORDS__',literal(coords)).replace(
        '__WXDATA__',literal(read('wetter.json').get('data',{})))
    start=html.index(' async function read(){',html.index('function weatherView(){'))
    end=html.index('\n}',start)
    html=html[:start]+block+html[end:]
    html=replace_once(html,'<p id="wxmsg"></p>', '<div><span id="wxmsg" role="status"></span> <button hidden id="wxretry">Neu laden</button></div>')
    left=html.index("  put('wxmsg',")
    right=html.index('\n',left)
    html=html[:left]+"""  const stale=!data||needs(city)
  put('wxmsg',!data?(busy?'Aktuelles Wetter wird geladen …':'Wetter gerade nicht verfügbar. Neuer Versuch automatisch.'):(stale?'Letzter Stand · Aktualisierung ausstehend':''))
  $('wxretry').hidden=!!data||busy||clock()<limitUntil"""+html[right:]
    return replace_once(html,'Wetterdaten · <a','Wetterdaten · bei veraltetem Stand Direktabruf bei <a')

def build():
    shutil.copytree(root/"wetterkarten",site/"wetterkarten",dirs_exist_ok=True)
    (site/'globe').mkdir(exist_ok=True)
    from world_grid import publish
    if '--offline' not in sys.argv:publish(read('europa.json'),cache,site/'globe/flows.json')
    else:shutil.copyfile('europa.json',site/'globe/flows.json')
    if not read('daten.json').get('gen'):raise SystemExit('Missing German generation data')
    for f in ('daten.json','europa.json','wetter.json','nachrichten.json'):
        shutil.copyfile(f,site/f)
    from highlights import publish as highlights
    if '--offline' not in sys.argv:highlights(cache,site)
    shutil.make_archive(str(site/'Stromnetz-Bildschirmschoner'),'zip',root/'screensaver')
    version=json.loads((root/'app/manifest.json').read_text())['version']
    save(site/'version.json',dict(version=version,checked=int(time.time())))
    for name in ('index','europa','nachrichten'):
        source=root/'app'/(name+'.html')
        if name=='europa':
            # Rebuild the public globe without touching the signed-off HA bundle.
            from integrate import embed
            with tempfile.TemporaryDirectory() as work:
                page=Path(work)/source.name
                shutil.copyfile(source,page)
                embed(page,version,web=True)
                html=replace_once(page.read_text(),"$('ticker').textContent='Wetter in Europa'", "$('ticker').textContent=''")
        else:html=source.read_text().replace((root/'ha-update.html').read_text(),'')
        html,marker,tools=html.partition('<!-- tools:begin -->')
        start=html.index(' async function check(){',html.index('<dialog id="releaseInfo"'))
        end=html.index('})()',start)
        html=html[:start]+""" async function check(){
  try{
   const {version,checked}=await (await fetch('version.json',{cache:'no-store'})).json()
   if(version!=='VERSION_ID' && !sessionStorage.getItem('loaded-'+version)){
    sessionStorage.setItem('loaded-'+version,'1');location.reload();return
   }
   const late=Date.now()/1000-checked>5400
   button.textContent=late?'Stand prüfen':'Web · Info'
   status.textContent='Webversion '+version+' · Letzter Seitenaufbau '+new Date(checked*1000).toLocaleString('de-DE',{timeZone:'Europe/Berlin'})+' (Berlin). Die Datenquellen melden zeitversetzt. Nur öffentlich freigegebene Preise. Netzfrequenz mit Verlauf bis zu sieben Tagen.'
  }catch{button.textContent='Info'}
 }
 check();setInterval(check,300000)
""".replace('VERSION_ID',version)+html[end:]
        html=html.replace("fetch('../","fetch('./").replace('TTN Stromnetz Live · Home Assistant','TTN Stromnetz Live · Web').replace('Update-Status und Quellen','Datenstand und Quellen')
        html=html.replace('Energy-Charts / Fraunhofer ISE · ENTSO-E · SMARD · DWD · StromLive DE · GIE · ENTSOG','<a style="color:var(--accent)" href="https://energy-charts.info/">Energy-Charts.info</a> / Fraunhofer ISE · ENTSO-E · Bundesnetzagentur / SMARD.de · Open-Meteo · <a style="color:var(--accent)" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · gruppiert und gerundet · DWD')
        html=html.replace('Abruf ungefähr minütlich','Momentaufnahme beim Seitenaufbau').replace('f.at(-1)[0]>300','f.at(-1)[0]>3600')
        if name=='europa':html=fast_weather(html)
        if name=='index':
            left=html.index("['Zusatzdaten über")+1
            html=html[:left]+html[html.index("'Speicher · Deutschland",left):]
            start=html.index('async function refresh(){')
            html=html[:start]+(root/'grid-web.js').read_text()+html[html.index('\n',start):]
            html=html.replace("bad.includes('DWD')?'Stand prüfen':w.length+' Warnmeldungen'",
                              "!w?'Keine Daten':bad.includes('DWD')?'Veraltet · '+time(D.wd.v[0]):w.length+(w.length===1?' Meldung · ':' Meldungen · ')+tm(D.wd.v[0])")
            html=html.replace("let w=warnings();modal(", "let w=warnings();if(!w||now()-D.wd.v[0]>1800)return modal('DWD · Kein aktueller Warnstand',['Bitte die Warnungen direkt auf www.dwd.de prüfen.']);modal(")
            html=html.replace("'Netzlast · '+time(t)", "'Netzlast · '+(D.gen.direct?'SMARD · ':'')+time(t)")
            html=html.replace("'DE-LU · '+tm(p[0])", "'DE-LU · '+(D.pr.direct?'SMARD · ':'')+tm(p[0])")
            html=html.replace("put('ft',(trade?", "put('ft',((trade?D.trade:D.cb)?.direct?'SMARD · ':'')+(trade?")
            html=html.replace("put('ht',time(t)", "put('ht','Stand · '+time(t)")
            html=html.replace("Erneuerbarenquoten laut ISE.", "Erneuerbarenquoten laut ISE oder aus SMARD berechnet. Bei verzögertem Seitenaufbau fragt der Browser DWD und Bundesnetzagentur | SMARD.de direkt ab. SMARD (CC BY 4.0) liefert Viertelstundenwerte, hier umgerechnet in GW und ct/kWh.")
        if name=='europa':
            start=html.index('async function refresh(){')
            html=html[:start]+(root/'europa-web.js').read_text()+html[html.index('function tick()',start):]
            html=html.replace('let e=Object.values(edges)', 'liveEU.flows(edges,t);let e=Object.values(edges)')
            html=html.replace("let svg='<svg viewBox=", "if(liveEU.pending())$('status').textContent+=' · Lade nach …'\nlet svg='<svg viewBox=",1)
            html=html.replace('28 ausgewählte Länder.', '28 ausgewählte Länder. Fehlende und ältere Messwerte werden im Browser schrittweise ergänzt. Quelle: ENTSO-E Transparency Platform über <a href="https://grid.rebase.energy/docs/v1">Rebase Grid</a>. Erzeugung nach Energieträger in GW, erneuerbarer Anteil aus Wind, Sonne, Lauf- und Speicherwasser ohne Pumpspeicher, Biomasse, Geothermie, Meeresenergie und sonstigen Erneuerbaren. Preise ergänzend von Bundesnetzagentur / SMARD.de (CC BY 4.0).')
            html=html.replace('else{render();refresh();setInterval(refresh,30000)', 'else{window.refreshTTN=()=>refresh(true);render();refresh();setInterval(refresh,30000)')
        if name=='nachrichten':
            html=html.replace('draw();refresh();setInterval(refresh,60000)',"window.refreshTTN=async()=>{await refresh();return $('warning').textContent.startsWith('Abruf fehl')?'Abruf fehlgeschlagen':'Nachrichtenstand geprüft'};draw();refresh();setInterval(refresh,60000)")
        (site/(name+'.html')).write_text(html+marker+tools)

if __name__=='__main__':
    if '--offline' not in sys.argv:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda f:f(),[update_grid,weather,headlines]))
    build()
