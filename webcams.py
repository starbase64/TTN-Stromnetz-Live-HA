"""Public camera metadata only. No images proxied or archived."""
import gzip,json,re,time
from pathlib import Path
from urllib.request import Request,urlopen
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

def fetch(url):
    req=Request(url,headers={'Accept-Encoding':'gzip','Digitraffic-User':'TTN-Stromnetz-Live/4.41.0','User-Agent':'TTN-Stromnetz-Live/4.41.0'})
    with urlopen(req,timeout=15) as f:
        b=f.read(3000000)
        if f.headers.get('Content-Encoding')=='gzip':b=gzip.decompress(b)
    return json.loads(b)

def finland(d):
    rows=[]
    for f in d['features']:
        p=f['properties']
        if p.get('collectionStatus')!='GATHERING' or p.get('state') not in (None,'OK','OK_FAULT_DOUBT_CANCELLED','REPAIR_MAINTENANCE_DONE'):continue
        x,y=f['geometry']['coordinates'][:2]
        ids=[a['id'] for a in p['presets'] if a.get('inCollection') is True and re.fullmatch('C[0-9]{7}',a['id'])]
        if ids and 19<x<33 and 59<y<71:
            rows.append([x,y,p['name'].replace('_',' ')[:80],ids])
    return rows

def singapore(d):
    rows=[]
    for c in d['items'][0]['cameras']:
        x,y=c['location']['longitude'],c['location']['latitude']
        m=re.fullmatch(r'https://images.data.gov.sg/api/traffic-images/(\d{4}/\d\d/[a-f0-9-]+\.jpg)',c['image'])
        if m and 103<x<105 and 1<y<2 and str(c['camera_id']).isdigit():
            rows.append([x,y,str(c['camera_id']),m[1],int(datetime.fromisoformat(c['timestamp']).timestamp())])
    return rows

def collect(spec):
    code,url,parse,ttl=spec
    cache=Path('web-cache')/('camera-'+code+'.json')
    try:
        rows=parse(fetch(url))
        if not rows:raise ValueError('no eligible stations')
        value=dict(at=int(time.time()),rows=rows)
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps(value))
    except Exception as e:
        print('::warning::Camera metadata',code,type(e).__name__)
        try:value=json.loads(cache.read_text())
        except Exception:return code,None
        if time.time()-value['at']>ttl:return code,None
    print(code,len(value['rows']),'stations',sum(len(r[3]) for r in value['rows']) if code=='fi' else len(value['rows']),'views')
    return code,value

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        result=dict(pool.map(collect,[('fi','https://tie.digitraffic.fi/api/weathercam/v1/stations',finland,86400*7),('sg','https://api.data.gov.sg/v1/transport/traffic-images',singapore,3600)]))
    out=Path('_site/globe/webcams.json')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))
