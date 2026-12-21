"""Build independent gzip layers for TTN. Each source retains its own attribution."""
import csv, gzip, json, math, sys, time, urllib.request, re, shutil
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shapefile
from shapely.geometry import LineString

cache=Path('web-cache/infra')
out=Path('_site/globe')
gh='https://raw.githubusercontent.com/'
urls={
 'power':gh+'wri/global-power-plant-database/master/output_database/global_power_plant_database.csv',
 'hydro':gh+'energy-modelling-toolkit/hydro-power-database/master/data/jrc-hydro-power-plant-database.csv',
 'airport':gh+'jpatokal/openflights/master/data/airports.dat',
 'routes':gh+'jpatokal/openflights/master/data/routes.dat',
 'stations':gh+'trainline-eu/stations/master/stations.csv',
 'seanet':gh+'genthalili/searoute-py/main/searoute/data/marnet_searoute.geojson',
 'charger':'https://data.bundesnetzagentur.de/Bundesnetzagentur/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenregister_BNetzA_2026-12-08.csv',
 'trains':'https://rata.digitraffic.fi/api/v1/train-locations/latest',
 'ships':'https://meri.digitraffic.fi/api/ais/v1/locations',
}
for k in ('Storages','LNGs','PipeSegments'):
    urls[k]=gh+'Netizine/SciGRID_gas-IGGIELGNC-3/main/IGGIELGNC3_'+k+'.geojson'
for k in ('roads','railroads','ports','rivers_lake_centerlines'):
    urls[k.split('_')[0]+'.zip']='https://naturalearth.s3.amazonaws.com/10m_'+('physical' if k.startswith('riv') else 'cultural')+'/ne_10m_'+k+'.zip'


def fetch(k):
    f=cache/k
    if f.exists() and time.time()-f.stat().st_mtime<604800:return f
    try:
        headers={'Accept-Encoding':'gzip','User-Agent':'TTN-Stromnetz-Live/4.24'}
        req=urllib.request.Request(urls[k],headers=headers)
        with urllib.request.urlopen(req,timeout=85) as r:
            raw=r.read()
            if r.headers.get('Content-Encoding')=='gzip':raw=gzip.decompress(raw)
        if len(raw)<100 or raw.lstrip().startswith(b'<'):raise ValueError(k)
        f.write_bytes(raw)
    except Exception:
        if not f.exists():raise
    return f


def put(k,source,points=None,lines=None,ttl=604800):
    if not points and not lines:raise ValueError('no entries: '+k)
    p=out/('infra-'+k+'.gz')
    payload=[source,int(time.time()),ttl,points or [],lines or []]
    packed=gzip.compress(json.dumps(payload,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode(),compresslevel=5)
    p.write_bytes(packed)
    print(k,len(payload[3]),len(payload[4]),len(packed),flush=True)


def xy(x,y):
    try:x,y=float(x),float(y)
    except (ValueError,TypeError):return None
    if -180<=x<=180 and -90<=y<=90 and (x or y):return [round(x,5),round(y,5)]


def join(*words):
    return ' · '.join(str(s).strip() for s in words if s)


def number(n,unit):
    if n and math.isfinite(float(n)):return f'{float(n):,.2f}'.rstrip('0').rstrip('.').replace(',',' ')+unit


def power():
    rows=[]
    for r in csv.DictReader(fetch('power').open(encoding='utf-8-sig')):
        p=xy(r['longitude'],r['latitude'])
        if p:
            rows.append(p+[r['name'],join(r['country_long'],number(r['capacity_mw'],' MW'),r['owner'],r['year_of_capacity_data']),r['primary_fuel'],float(r['capacity_mw'] or 0)])
    put('plants','WRI · Global Power Plant Database · 2021 · CC BY 4.0',sorted(rows,key=lambda a:-a[5]))


def hydro():
    rows=[]
    for r in csv.DictReader(fetch('hydro').open()):
        p=xy(r['lon'],r['lat'])
        if p:
            rows.append(p+[r['name'],join(r['country_code'],number(r['installed_capacity_MW'],' MW'),number(r['pumping_MW'],' MW (P)'),number(r['storage_capacity_MWh'],' MWh'),number(r['volume_Mm3'],' hm³')),r['type']])
    put('waterworks','JRC Hydro-power plants database · CC BY 4.0',rows)


def germany():
    root=Path('regional-checkout/bundesgebiet')
    date=json.loads((root/'index.json').read_text())['date']
    places=dict(json.loads((root/'index.json').read_text())['places'])
    rows=[]
    for f in root.glob('p[0-9]*.json'):
        for k,w,x,y,code,day,*_ in json.loads(f.read_text()):
            p=xy(x,y)
            if p and w>=1e6:
                rows.append(p+[join(places.get(f.stem[1:]),code),join(number(w/1e6,' MW'),day),k,w/1e6])
    put('mastr','Bundesnetzagentur.de · MaStR ≥ 1 MW · '+date,sorted(rows,key=lambda a:-a[5]))


def gas():
    rows=[]
    for k in ('Storages','LNGs'):
        for f in json.loads(fetch(k).read_bytes())['features']:
            r=f['properties'];p=xy(*f['geometry']['coordinates'][:2])
            if p:rows.append(p+[r['name'],join(r['country_code'],number(r['param'].get('max_workingGas_M_m3'),' Mio. m³')),k])
    put('gasstores','SciGRID_gas · IGGIELGNC 3',rows)


def stations():
    rows=[]
    for r in csv.DictReader(fetch('stations').open(),delimiter=';'):
        p=xy(r['longitude'],r['latitude'])
        if p and r['is_city']!='t' and r['is_airport']!='t' and r['uic']:
            rows.append(p+[r['name'],join(r['country'],'UIC '+r['uic'])])
    put('stations','Trainline EU · ODbL 1.0',rows)


def chargers():
    rows=[]
    with fetch('charger').open(encoding='utf-8-sig') as file:
        for line in file:
            if 'Ladeeinrichtungs-ID;' in line:break
        for r in csv.DictReader(file,delimiter=';',fieldnames=line.strip().split(';')):
            p=xy(r['Längengrad'].replace(',','.'),r['Breitengrad'].replace(',','.'))
            if p and r['Status']=='In Betrieb':
                kw=r['Nennleistung Ladeeinrichtung [kW]'].replace(',','.')
                rows.append(p+[join(r['Ort'],r['Anzeigename (Karte)'] or r['Betreiber']),join(r['Straße'],number(kw,' kW'),r['Anzahl Ladepunkte']+' ×'), 'fast' if r['Art der Ladeeinrichtung'].startswith('Schnell') else 'normal'])
    put('ev','Bundesnetzagentur.de · 08.12.2026 · CC BY 4.0',rows)


def air():
    airports={}
    for r in csv.reader(fetch('airport').open()):
        p=xy(r[7],r[6])
        if p:airports[r[0]]=p+[r[1],join(r[2],r[3],r[4] if len(r[4])==3 else '')]
    put('airports','OpenFlights · ODbL 1.0',list(airports.values()))
    routes={}
    for r in csv.reader(fetch('routes').open()):
        a,b=r[3],r[5]
        if a in airports and b in airports and a!=b and r[7]=='0':
            routes.setdefault(tuple(sorted([a,b])),[airports[a][:2]+airports[b][:2],r[2]+' ↔ '+r[4]])
    put('flights','OpenFlights · 2014 · ODbL 1.0',lines=[[0,coords,label] for coords,label in routes.values()])


def line(coords,rank=0,label=''):
    pts=[[round(x,3),round(y,3)] for x,y,*_ in coords]
    if len(pts)>3:pts=LineString(pts).simplify(.019,preserve_topology=False).coords
    return [int(rank),[n for p in pts for n in p],label]


def natural(k):
    with shapefile.Reader(str(fetch(k+'.zip'))) as reader:
        if k=='ports':
            put(k,'Natural Earth',[list(f.shape.points[0])+[f.record.name,''] for f in reader.iterShapeRecords()])
            return
        lines=[]
        for f in reader.iterShapeRecords():
            r=f.record.as_dict()
            for a,b in zip(f.shape.parts,list(f.shape.parts[1:])+[len(f.shape.points)]):
                if b-a>1:lines.append(line(f.shape.points[a:b],r['scalerank'],r.get('name') or r.get('label') or ''))
        put(k,'Natural Earth · 1:10m',lines=sorted(lines,key=lambda a:a[0]))


def network(k):
    paths=[]
    for f in json.loads(fetch(k).read_bytes())['features']:
        g=f['geometry']
        if g['type']=='LineString' and len(g['coordinates'])>=2:
            paths.append(line(g['coordinates'],0,f['properties'].get('passage','')))
    put(k,'SciGRID_gas · IGGIELGNC 3' if k=='PipeSegments' else 'Eurostat · searoute / G. Halili · searoute-py',lines=paths)


def positions(k):
    req=urllib.request.Request(urls[k],headers={'Accept-Encoding':'gzip','Digitraffic-User':'TTN-Stromnetz-Live/4.24'})
    with urllib.request.urlopen(req,timeout=25) as r:
        raw=r.read()
    obj=json.loads(gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw)
    rows=[]
    for f in obj if k=='trains' else obj['features']:
        if k=='trains':
            if not f.get('isGpsLocation'):continue
            t=dt.datetime.fromisoformat(f['timestamp'].replace('Z','+00:00')).timestamp()
            p=xy(*f['location']['coordinates']);v=f.get('speed')
            name='#'+str(f['trainNumber']);desc=str(v)+' km/h' if v is not None else ''
        else:
            a=f['properties'];t=(a.get('timestampExternal') or 0)/1000
            p=xy(*f['geometry']['coordinates']);v=a.get('sog')
            if v is None or not 0<v<102.3:continue
            name='AIS';desc=str(v)+' kn'
            if 0<=(a.get('cog') or 0)<360 and a.get('cog') is not None:desc+=' · '+str(a['cog'])+'°'
        if p and -90<time.time()-t<3600:rows.append(p+[name,desc,'',int(t)])
    put(k,'Fintraffic / digitraffic.fi · CC BY 4.0',rows,ttl=3600)


def run(job):
    try:job()
    except Exception as exc:print('::warning::Infrastructure layer',job,repr(exc),flush=True)


if __name__=='__main__':
    for d in (out,cache):d.mkdir(parents=True,exist_ok=True)
    if 'regional' in sys.argv:
        run(germany)
        with ThreadPoolExecutor(2) as pool:list(pool.map(lambda k:run(lambda:positions(k)),('trains','ships')))
    else:
        jobs=[power,hydro,stations,air,gas,chargers]+[lambda k=k:natural(k) for k in ('railroads','roads','ports','rivers')]+[lambda k=k:network(k) for k in ('seanet','PipeSegments')]
        with ThreadPoolExecutor(4) as pool:list(pool.map(run,jobs))
