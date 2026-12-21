"""Generate compact time-labelled overlay grids for Pages and the HA client."""
import datetime as dt, json, io, gzip, tarfile, threading, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import h5py, pyproj, eccodes as ec
from PIL import Image

now=int(time.time())
cache=Path('web-cache/maps2')
out=Path('_site/maps2')
for folder in cache,out:folder.mkdir(parents=True,exist_ok=True)
lock=threading.Lock()
def utc(t,pattern='%Y-%m-%dT%H:%M:00Z'):
    return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime(pattern)
def get(url,span=None,timeout=24):
    headers={'User-Agent':'TTN-Stromnetz-Live/4.12 (github.com/starbase64/TTN-Stromnetz-Live-HA)'}
    if span:headers['Range']='bytes=%d-%d'%span
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=timeout) as r:
        if span and (r.status!=206 or not r.headers.get('Content-Range','').startswith('bytes %d-%d/'%span)):raise ValueError('range mismatch')
        data=r.read(12000001)
        if len(data)>12000000:raise ValueError('oversize')
        return data
def safe(fn,*args):
    try:return fn(*args)
    except Exception as e:print(fn.__name__,str(args[0])[:40] if args else '',str(e)[:110],flush=True)

# Meteorological fields are stored as bytes, one complete plane per variable.
# The geographic grid contains cell centres from 30 W to 65 E and 75 N to 25 N.
names='2t tcc 10u 10v 100u 100v 10fg tprate msl 2d sf sd mucape ssrd'.split()
def index(run,step):
    base=utc(run,'%Y%m%d/%Hz/ifs/0p25/oper/%Y%m%d%H0000')+'-%dh-oper-fc'%step
    for host in ['https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/','https://data.ecmwf.int/forecasts/']:
        try:
            rows=[json.loads(line) for line in get(host+base+'.index',timeout=10).splitlines()]
            return host+base+'.grib2',{r['param']:(r['_offset'],r['_offset']+r['_length']-1) for r in rows if r['levtype']=='sfc'}
        except Exception:continue
    raise ValueError('IFS index missing')
def field(item):
    url,key,span=item
    for attempt in range(2):
        try:
            target=url
            if attempt and 'amazonaws.com' in url:
                target=url.replace('https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/','https://data.ecmwf.int/forecasts/')
            buf=get(target,span)
            with lock:
                g=ec.codes_new_from_message(buf)
                try:
                    if ec.codes_get(g,'Ni')!=1440 or ec.codes_get(g,'Nj')!=721:raise ValueError('grid')
                    first=ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')
                    data=ec.codes_get_values(g).reshape(721,1440)[:,(np.arange(-720,720)-round(4*first))%1440].astype('f')
                    return key,data
                finally:ec.codes_release(g)
        except Exception:
            if attempt:raise
            time.sleep(.6)
def fields(pool,run,step,prev=False):
    path=cache/f'geo-{run}-{step}.npz'
    if path.exists():
        with np.load(path) as a:
            if prev:return dict(a)
            existing={}
    else:existing={}
    url,idx=index(run,step)
    subset=['ssrd','sf'] if prev else names
    a=existing or dict(pool.map(field,[(url,k,idx[k]) for k in subset]))
    if not prev:
        a['rsn']=field((url,'rsn',idx['rsn']))[1]
    if not prev:np.savez_compressed(path,sf=a["sf"],ssrd=a["ssrd"])
    return a
def byte(a):return np.clip(np.rint(a),0,254).astype('uint8')
def encode(a,b):
    # Accumulations since model initialisation are differenced over 3 hours.
    planes=[(a['2t']-273.15)*2+120,a['tcc']*100,
        *[a[k]*2+127 for k in names[2:6]],a['10fg']*3.6,
        np.sqrt(a['tprate'].clip(0)*3600)*25,a['msl']/100-880,
        (a['2t']-a['2d'])*10,np.sqrt((a['sf']-b['sf']).clip(0)*1000)*28,
        np.sqrt(a['sd'].clip(0)*1000)*10,np.sqrt(a['mucape'].clip(0))*3,
        (a['ssrd']-b['ssrd'])/10800/5,
        np.sqrt(a['sd'].clip(0)*100000/a['rsn'].clip(50,600))*12]
    return np.stack(list(map(byte,planes)))
def model():
    run=(now-8*3600)//43200*43200
    if not safe(index,run,12):run-=43200
    with ThreadPoolExecutor(7) as pool:
        prev=None
        for step in range(3,49,3):
            t=run+step*3600
            if t<now-9*3600 or t>now+29*3600:continue
            path=cache/f'ifs-{t}-{run}.gz'
            world=cache/f"world-{t}-{run}.gz"
            if world.exists() and path.exists() and len(gzip.decompress(path.read_bytes()))==15*381*201:prev=None;continue
            a=safe(fields,pool,run,step)
            if a is None:prev=None;continue
            if prev is None:prev=safe(fields,pool,run,step-3,True)
            if prev is not None:
                packed=encode(a,prev)
                path.write_bytes(gzip.compress(packed[:,60:261,600:981].tobytes(),4))
                world.write_bytes(gzip.compress(packed[:,::2,np.r_[0:1440:2,0]].tobytes(),4))
                print('IFS',utc(t),packed.shape,flush=True)
            prev=a

# Georeference European and German composites using their ODIM grid attributes.
def radar(blob,kind,ref=0):
    with h5py.File(io.BytesIO(blob)) as h:
        meta=h['where'].attrs
        stamp=h['dataset1/what'].attrs
        t=int(dt.datetime.strptime((stamp['enddate']+stamp['endtime']).decode(),'%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc).timestamp())
        spec=h['dataset1/data1/what'].attrs
        raw=h['dataset1/data1/data'][:]
        eu=kind=='opera'
        if spec['quantity']!=(b'DBZH' if eu else b'ACRR'):raise ValueError('unexpected radar field')
        path=cache/f'{kind}-{t}-{ref}.gz'
        if path.exists():return
        proj=pyproj.Transformer.from_crs(4326,meta['projdef'].decode(),always_xy=True)
        w,n,step,nx,ny=(-30,75,.05,1901,1001) if eu else (1,57,.014,1301,851)
        x0,y0=proj.transform(meta['UL_lon'],meta['UL_lat'])
        grid=np.zeros((ny,nx),dtype=np.uint8)
        for i in range(0,ny,100):
            xs,ys=np.meshgrid(w+np.arange(nx)*step,n-np.arange(i,min(i+100,ny))*step)
            x,y=proj.transform(xs,ys)
            col=np.floor((x-x0)/meta['xscale']).astype(int)
            row=np.floor((y0-y)/meta['yscale']).astype(int)
            valid=(row>=0)&(col>=0)&(row<raw.shape[0])&(col<raw.shape[1])
            v=raw[row[valid],col[valid]]
            physical=v.astype('f')*spec['gain']+spec['offset']
            z=byte(physical+32 if eu else np.sqrt(physical.clip(0)*12)*25)
            z[v==spec['undetect']]=0
            z[v==spec['nodata']]=255
            grid[i:i+100].fill(255)
            grid[i:i+100][valid]=z
        path.write_bytes(gzip.compress(grid.tobytes(),3))
        print(kind,utc(t),path.stat().st_size,flush=True)
def opera():
    url='https://api.meteogate.eu/eu-eumetnet-weather-radar/collections/observations/locations/0-20010-0-OPERA?'
    params=dict(datetime=utc(now-7800)+'/'+utc(now),f='CoverageJSON',standard_name='DBZH',format='ODIM')
    data=json.loads(get(url+urllib.parse.urlencode(params)))
    def links(d):
        if isinstance(d,dict):
            if d.get('rel')=='items' and d.get('href','').endswith('DBZH.h5'):yield d['href']
            for v in d.values():yield from links(v)
        if isinstance(d,list):
            for v in d:yield from links(v)
    def grab(url):
        parsed=urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or not parsed.hostname.endswith(('.eumetsat.int','.cloudferro.com')):return
        date=url.split('@')[-3]
        t=int(dt.datetime.strptime(date,'%Y%m%dT%H%M').replace(tzinfo=dt.timezone.utc).timestamp())
        if not (cache/f'opera-{t}-0.gz').exists():radar(get(url,timeout=40),'opera')
    urls=sorted(set(links(data)),reverse=True)
    print('OPERA links',len(urls),flush=True)
    with ThreadPoolExecutor(3) as pool:list(pool.map(lambda u:safe(grab,u),urls[:25]))
def dwd():
    with tarfile.open(fileobj=io.BytesIO(get('https://opendata.dwd.de/weather/radar/composite/rv/composite_rv_LATEST.tar',timeout=45))) as f:
        for m in f:
            if m.isfile() and m.name.endswith('-hd5') and m.size<5000000:
                stamp=m.name.split('_')
                ref=int(dt.datetime.strptime(stamp[2]+stamp[3],'%Y%m%d%H%M').replace(tzinfo=dt.timezone.utc).timestamp())
                radar(f.extractfile(m).read(),'dwd',ref)
def wms(item):
    kind,t=item
    path=cache/f'{kind}-{t}-0.gz'
    if path.exists():return
    sat=kind=='sat'
    layer='Satellite_meteosat_1km_euat_rgb_day_hrv_and_night_ir108_3h' if sat else 'Blitzdichte'
    bbox,w,h=('-30,25,65,75',950,500) if sat else ('1,46,19,56',540,300)
    url=f'https://maps.dwd.de/geoserver/dwd/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=dwd:{layer}&STYLES=&SRS=EPSG:4326&BBOX={bbox}&WIDTH={w}&HEIGHT={h}&FORMAT=image/png&TRANSPARENT=true&TIME='+utc(t)
    im=Image.open(io.BytesIO(get(url,timeout=40))).convert('RGBA')
    if im.size!=(w,h):raise ValueError('WMS size')
    if sat and not im.getbbox():return
    path.write_bytes(gzip.compress(im.tobytes(),4))
    print(kind,utc(t),flush=True)
def images():
    tasks=[('sat',now//10800*10800-i*10800) for i in range(6)]+[('flash',now//300*300-i*300) for i in range(1,14,2)]
    with ThreadPoolExecutor(3) as pool:list(pool.map(lambda item:safe(wms,item),tasks))
def waves():
    """Global significant wave height in cm, valid at the last three-hour boundary."""
    stamp=now//10800*10800
    path=cache.parent/'waves.gz'
    target=out.parent/'globe'/'waves.gz'
    target.parent.mkdir(exist_ok=True)
    if path.exists():
        with gzip.open(path) as f:previous=json.loads(f.readline())[0]
        if 0<=now-previous<86400:
            target.write_bytes(path.read_bytes())
            if previous==stamp:return
    run=(now-8*3600)//43200*43200
    for cycle in (run,run-43200):
        step=(stamp-cycle)//3600
        base=utc(cycle,'%Y%m%d/%Hz/ifs/0p25/wave/%Y%m%d%H0000')+f'-{step}h-wave-fc'
        for host in ('https://storage.googleapis.com/ecmwf-open-data/','https://data.ecmwf.int/forecasts/','https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/'):
            try:
                rows=map(json.loads,get(host+base+'.index',timeout=12).splitlines())
                row=next(r for r in rows if r['param']=='swh' and int(r['step'])==step)
                start=row['_offset']
                buf=get(host+base+'.grib2',(start,start+row['_length']-1))
                with lock:
                    g=ec.codes_new_from_message(buf)
                    try:
                        keys='shortName Ni Nj longitudeOfFirstGridPointInDegrees latitudeOfFirstGridPointInDegrees validityDate validityTime'
                        if [ec.codes_get(g,k) for k in keys.split()]!=['swh',1440,721,180,90,int(utc(stamp,'%Y%m%d')),int(utc(stamp,'%H%M'))]:
                            raise ValueError('unexpected wave grid')
                        a=ec.codes_get_values(g).reshape(721,1440)[::-2,::2]
                    finally:ec.codes_release(g)
                ok=(a>=0)&(a<=40)
                if ok.mean()<.3:raise ValueError('missing wave field')
                meta=[stamp,[i/2-180 for i in range(720)],[i/2-90 for i in range(361)],cycle]
                body=np.where(ok,np.rint(a*100),-32768).astype('<i2').tobytes()
                data=gzip.compress(json.dumps(meta).encode()+b'\n'+body)
                path.write_bytes(data)
                target.write_bytes(data)
                print('ECMWF waves',stamp,len(data),flush=True)
                return
            except Exception as exc:print('Wave grid',host,type(exc).__name__,flush=True)
    if not target.exists():raise ValueError('no recent ECMWF wave grid')

def publish():
    frames={}
    files=list(cache.glob('*.gz'))
    latest=max([int(p.stem.split('-')[2]) for p in files if p.name.startswith('dwd-')]+[0])
    for p in sorted(files):
        k,stamp,base=p.stem.split('-')
        t,run=int(stamp),int(base)
        age=now-t
        if age>dict(world=11*3600,sat=20*3600,ifs=11*3600,opera=8100,dwd=8100,flash=5400)[k] or (k=='dwd' and run<latest and t>run):
            p.unlink();continue
        if k=='ifs' and len(gzip.decompress(p.read_bytes()))!=15*381*201:continue
        frames.setdefault(k,{})[t]=[t,run,p.name]
    for p in cache.glob('geo-*.npz'):
        if now-int(p.name.split('-')[1])>86400:p.unlink()
    for k,items in frames.items():
        for _,_,name in items.values():(out/name).write_bytes((cache/name).read_bytes())
        frames[k]=list(items.values())
    print('Maps', {k:len(v) for k,v in frames.items()},flush=True)
    (out/'frames.json').write_text(json.dumps(dict(built=now,frames=frames)))
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:list(pool.map(safe,[waves,model,opera,dwd,images]))
    publish()
