"""Publish hourly UBA readings and NDW bridge notices, retaining their timestamps."""
import gzip,json,urllib.request,datetime as dt,shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo
site=Path('_site/observations')
cache=Path('web-cache/obs436')
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz/4.36 (github.com/starbase64/TTN-Stromnetz-Live-HA)'}),timeout=30) as f:
        return f.read(12000000)
def air():
    base='https://luftdaten.umweltbundesamt.de/api/air-data/v4/'
    day=dt.datetime.now(ZoneInfo('Europe/Berlin')).date()
    stations=json.loads(get(base+'stations/json?lang=de'))['data']
    values=json.loads(get(base+f'airquality/json?date_from={day-dt.timedelta(days=1)}&date_to={day}&time_from=00&time_to=24&lang=de'))['data']
    for id,series in values.items():
        s=stations.get(id)
        if not s or not s[7] or not s[8]:continue
        for t in sorted(series,reverse=True):
            r=series[t]
            measures={str(x[0]):x[1] for x in r[3:] if isinstance(x,list) and len(x)>1 and isinstance(x[1],(int,float))}
            if measures:
                yield [float(s[7]),float(s[8]),s[2],s[1],r[0],r[1],measures]
                break
def bridges():
    raw=gzip.decompress(get('https://opendata.ndw.nu/planningsfeed_brugopeningen.xml.gz'))
    if b'<!DOCTYPE' in raw:raise ValueError()
    feed=ET.fromstring(raw)
    stamp=feed.findtext('.//{*}publicationTime')
    for s in feed.findall('.//{*}situationRecord'):
        def value(k):return s.findtext('.//{*}'+k)
        if not value('longitude') or not value('latitude') or not value('overallStartTime'):continue
        yield [float(value('longitude')),float(value('latitude')),value('externalLocationCode'),value('overallStartTime'),value('overallEndTime'),value('probabilityOfOccurrence'),stamp]
if __name__=='__main__':
    site.mkdir(exist_ok=True,parents=True)
    cache.mkdir(exist_ok=True,parents=True)
    for name,collect in [('air',air),('bridges',bridges)]:
        path=cache/(name+'.json')
        try:
            rows=list(collect())
            if not rows:raise ValueError()
            print(name,len(rows))
            path.write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
        except Exception as e:print('::warning::',name,type(e).__name__)
        if path.exists():shutil.copy(path,site)
    try:
        import hazards
        hazards.run()
    except Exception as exc:
        print('::warning::Events unavailable',type(exc).__name__)
