"""Static shapes and time-stamped METAR observations for the shared globe."""
from pathlib import Path
import csv,datetime,gzip,json,urllib.request,zipfile,shutil,time
import shapefile
from shapely.geometry import shape
cache=Path('web-cache/earth')
out=Path('_site/globe')
for d in (cache,out):d.mkdir(parents=True,exist_ok=True)
def get(url):
    with urllib.request.urlopen(url,timeout=60) as r:return r.read()
def local(name,url):
    f=cache/name
    if not f.exists():f.write_bytes(get(url))
    return f
def write(name,obj):
    (out/(name+'.json')).write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False,allow_nan=False))
def read(name,kind):
    return shapefile.Reader(str(local(name+'.zip','https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_'+kind+'.zip')))
def rings(s,tol):
    p=shape(s.__geo_interface__).simplify(tol)
    pieces=sorted(getattr(p,'geoms',[p]),key=lambda x:-x.area)
    return [[round(v,4) for pt in g.exterior.coords for v in pt[:2]] for i,g in enumerate(pieces) if not i or g.area>tol*tol*.25]
def atlas():
    caps={}
    for r in read('cities','populated_places').iterRecords():
        if r.ADM0CAP:caps[r.ADM0_A3]=[r.NAME_DE or r.NAME,r.NAME_EN or r.NAME,round(r.LONGITUDE,4),round(r.LATITUDE,4)]
    countries={}
    for s in read('ne','admin_0_countries').iterShapeRecords():
        r=s.record
        k=r.ADM0_A3
        iso={'GB':'uk','-99':k.lower()}.get(r.ISO_A2_EH,r.ISO_A2_EH.lower())
        countries[k]=dict(id=k,c=iso,n=r.NAME_DE or r.NAME,e=r.NAME_EN or r.NAME,p=int(r.POP_EST),seat=caps.get(k),g=rings(s.shape,.075),a=[],t=[])
    for s in read('pr','admin_1_states_provinces').iterShapeRecords():
        r=s.record
        if r.adm0_a3 in countries:
            countries[r.adm0_a3]['a'].append(dict(n=r.name_de or r.name,e=r.name_en or r.name,g=rings(s.shape,.021)))
    people=json.loads(Path('population.json').read_text())
    byiso={}
    for v in sorted(countries.values(),key=lambda x:-x['p']):
        if v['c'] in byiso:v['c']=v['id'].lower()
        byiso[v['c']]=v
        v['p']=people.get(v['c'],v['p'])
    with zipfile.ZipFile(local('towns.zip','https://download.geonames.org/export/dump/cities5000.zip')) as f:
        for l in f.open('cities5000.txt'):
            a=l.decode().split('\t')
            k=a[8].lower()
            v=byiso.get('uk' if k=='gb' else k)
            if v and a[7]=='PPLC' and (not v['seat'] or k in ('tz','za')):
                v['seat']=[a[1],a[1],float(a[5]),float(a[4])]
            if v:v['t'].append([a[1],float(a[5]),float(a[4]),int(a[14])])
    for k,v in countries.items():
        write(k,dict(a=v.pop('a'),t=sorted(v.pop('t'),key=lambda a:-a[3])))
    write('atlas',sorted(countries.values(),key=lambda v:-v['p']))
    f=local('blue.jpg','https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=BlueMarble_ShadedRelief_Bathymetry&STYLES=&SRS=EPSG:4326&BBOX=-180,-90,180,90&WIDTH=2048&HEIGHT=1024&FORMAT=image/jpeg')
    shutil.copy(f,out/f.name)
def stations():
    base='https://aviationweather.gov/data/cache/'
    meta={r['id']:r for r in json.loads(gzip.decompress(get(base+'stations.cache.json.gz')))}
    rows=gzip.decompress(get(base+'metars.cache.csv.gz')).decode().splitlines()
    result={}
    for r in csv.DictReader(rows):
        try:
            k=r['station_id']
            t=int(datetime.datetime.fromisoformat(r['observation_time'].replace('Z','+00:00')).timestamp())
            if t<=result.get(k,[0]*5)[4] or abs(time.time()-t)>10800:continue
            m=meta.get(k,{})
            def num(key,f=1):return round(float(r[key])*f,1) if r[key] else None
            result[k]=[m.get('site') or k,float(r['longitude']),float(r['latitude']),k,t,num('temp_c'),r['wind_dir_degrees'],num('wind_speed_kt',1.852),num('wind_gust_kt',1.852),num('dewpoint_c'),num('altim_in_hg',33.86389),r['visibility_statute_mi'],m.get('elev'),r['raw_text']]
        except (ValueError,TypeError,KeyError):continue
    print('METAR',len(result))
    if not result:raise ValueError('Empty METAR feed')
    write('stations',list(result.values()))
    shutil.copy(out/'stations.json',cache)
if __name__=='__main__':
    try:stations()
    except Exception as e:
        print('METAR unavailable',e)
        if (cache/'stations.json').exists():shutil.copy(cache/'stations.json',out)
    if not (cache/'atlas2/atlas.json').exists():
        atlas()
        shutil.copytree(out,cache/'atlas2',ignore=shutil.ignore_patterns('stations.json'),dirs_exist_ok=True)
    else:shutil.copytree(cache/'atlas2',out,dirs_exist_ok=True)
    from local_stations import build
    build()
