"""Small event index. Tsunami bulletins mark the earthquake, not inundation."""
from observations import get,site,ET,dt,json
from concurrent.futures import ThreadPoolExecutor

def events(data):
    keys={'wildfires':'Fire','severeStorms':'Storm','volcanoes':'Vol','floods':'Flood'}
    for event in data['events']:
        typ=keys.get(event['categories'][0]['id'])
        if not typ or not event['geometry']:continue
        point=event['geometry'][-1]
        coords=point['coordinates']
        if point['type']=='Polygon':
            coords=[sum(axis)/len(axis) for axis in zip(*coords[0])]
        elif point['type']!='Point':continue
        x,y=coords[:2]
        yield [round(x,3),round(y,3),point['date'][:16],typ,event['title'][:95],'NASA EONET']

def bulletin(code):
    raw=get('https://www.tsunami.gov/events/xml/'+code+'Atom.xml')
    if b'<!DOCTYPE' in raw:raise ValueError()
    feed=ET.fromstring(raw)
    for e in feed.findall('{*}entry'):
        x,y=e.findtext('{*}long'),e.findtext('{*}lat')
        if x and y:
            yield [float(x),float(y),e.findtext('{*}updated')[:16],'Tsu',e.findtext('{*}title').strip()[:90],'NOAA '+code+' · '+feed.findtext('{*}title').strip()[:100]]

def run():
    rows=[];missing=[]
    feeds={'EONET':lambda:events(json.loads(get('https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=500'))),'PHEB':lambda:bulletin('PHEB'),'PAAQ':lambda:bulletin('PAAQ')}
    with ThreadPoolExecutor(3) as pool:
        jobs={k:pool.submit(lambda f:list(f()),f) for k,f in feeds.items()}
        for k,job in jobs.items():
            try:rows.extend(job.result())
            except Exception:missing.append(k)
    (site/'events.json').write_text(json.dumps({'at':dt.datetime.now(dt.timezone.utc).isoformat()[:16],'rows':rows,'missing':missing},ensure_ascii=False,separators=(',',':')))
if __name__=='__main__':run()
