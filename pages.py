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
        html=(root/'web'/(name+'.html')).read_text()
        if name=='europa':
            marker='"TTN_WEATHER_SEED_434"'
            if html.count(marker)!=1:raise ValueError('Missing weather bootstrap')
            seed=json.dumps(read('wetter.json').get('data',{}),allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
            html=html.replace(marker,seed)
        (site/(name+'.html')).write_text(html)

if __name__=='__main__':
    if '--offline' not in sys.argv:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda f:f(),[update_grid,weather,headlines]))
    build()
