"""Public, cached environmental layers. No device coordinates needed."""
import datetime as dt
import gzip, io, json, math, shutil, time, urllib.request, concurrent.futures
from pathlib import Path
import numpy as np
from PIL import Image
from sgp4.api import Satrec, SatrecArray

cache=Path('web-cache/environment')
out=Path('_site/globe')
for d in (cache,out): d.mkdir(parents=True,exist_ok=True)

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz/4.15 (+https://github.com/starbase64/TTN-Stromnetz-Live-HA)'}),timeout=15) as r:
        return r.read()

def encode(v):
    return json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()

def cached(name,ttl,build,maxage):
    f=cache/name
    age=lambda: time.time()-f.stat().st_mtime if f.exists() else math.inf
    if age()>ttl:
        try:
            data=build()
            if not data: raise ValueError('empty response')
            f.write_bytes(data)
        except Exception as e: print('Unavailable',name,e,flush=True)
    if age()<maxage:
        shutil.copyfile(f,out/name)
        print(name,f.stat().st_size,flush=True)

def timezone_grid():
    """Derived from timezone-boundary-builder and OpenStreetMap, ODbL 1.0.
    Keep zone IDs, not time offsets, so clients can apply current DST rules.
    """
    from PIL import ImageDraw
    import zipfile
    import shapefile
    url='https://github.com/evansiroky/timezone-boundary-builder/releases/latest/download/timezones-with-oceans-now.shapefile.zip'
    with urllib.request.urlopen(url,timeout=75) as response:
        source=response.geturl().split('?')[0]
        archive=zipfile.ZipFile(io.BytesIO(response.read()))
    def part(ext):
        return io.BytesIO(archive.read(next(n for n in archive.namelist() if n.lower().endswith(ext))))
    reader=shapefile.Reader(shp=part('.shp'),dbf=part('.dbf'),shx=part('.shx'))
    w,h=3600,1800
    grid=Image.new('L',(w,h))
    names=['']
    for feature in reader.iterShapeRecords():
        tz=feature.record.as_dict()['tzid']
        if tz not in names:names.append(tz)
        if len(names)>256:raise ValueError('too many zones')
        geo=feature.shape.__geo_interface__
        polys=geo['coordinates'] if geo['type']=='MultiPolygon' else [geo['coordinates']]
        for poly in polys:
            if not poly:continue
            def coords(ring):
                return [(round((x+180)*10),round((90-y)*10)) for x,y in ring]
            ring=coords(poly[0])
            xs,ys=zip(*ring)
            l,t,r,b=min(xs),min(ys),max(xs),max(ys)
            if r<=l or b<=t:continue
            mask=Image.new('1',(r-l+1,b-t+1))
            draw=ImageDraw.Draw(mask)
            for i,line in enumerate(poly):
                draw.polygon([(x-l,y-t) for x,y in (coords(line) if i else ring)],fill=int(i==0))
            grid.paste(names.index(tz),(l,t,r+1,b+1),mask)
    a=np.asarray(grid)
    if len(names)<30 or np.mean(a==0)>.03:raise ValueError('timezone map incomplete')
    print('Time zones',len(names)-1,'coverage',round(np.mean(a>0),5))
    return gzip.compress(encode([names,w,h,'Timezone Boundary Builder / OpenStreetMap contributors · ODbL 1.0'])+b'\n'+grid.tobytes())

def gauges():
    rows=[]
    for s in json.loads(get('https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations.json?includeTimeseries=true&includeCurrentMeasurement=true')):
        if not (s.get('longitude') and s.get('latitude')): continue
        values={}
        for t in s.get('timeseries',[]):
            m=t.get('currentMeasurement') or {}
            if t['shortname'] in ('W','Q','WT','V') and isinstance(m.get('value'),(int,float)) and m['value']>-999:
                values[t['shortname']]=[m['value'],t.get('unit',''),m['timestamp']]
        if values: rows.append([s['longitude'],s['latitude'],s['longname']+' · '+s['water']['longname'],values])
    if rows: return encode(rows)

def grace(product):
    monday=dt.date.today()-dt.timedelta(days=dt.date.today().weekday())
    for i in range(10):
        day=(monday-dt.timedelta(weeks=i)).strftime('%Y%m%d')
        try:
            data=get(f'https://nasagrace.unl.edu/globaldata/{day}/{product}_perc_025deg_GL_{day}.tif')
            im=Image.open(io.BytesIO(data))
            x,y=im.tag_v2[33922][3:5]
            dx,dy=im.tag_v2[33550][:2]
            a=np.asarray(im)
            if a.ndim!=2 or not (0<dx<1 and 0<dy<1): continue
            nodata=float(str(im.tag_v2.get(42113,'-9999')).strip('\x00'))
            v=np.where((a>=0)&(a<=100)&(a!=nodata),a,255).astype('u1')
            print(product,day,x,y,dx,dy,v.shape,np.percentile(v[v<=100],[5,50,95]))
            return gzip.compress(encode([day,x,y,dx,dy,*im.size])+b'\n'+v.tobytes())
        except Exception as e: print(product,day,e)
    raise ValueError('no weekly map')

def lights():
    # Store one equirectangular image, avoiding hundreds of tile requests per device.
    n=8
    img=Image.new('RGB',(256*n,256*n))
    def tile(k):
        j,i=divmod(k,n)
        url=f'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_CityLights_2012/default//GoogleMapsCompatible_Level8/3/{j}/{i}.jpg'
        data=get(url)
        return i,j,Image.open(io.BytesIO(data)).convert('RGB')
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for i,j,t in pool.map(tile,range(n*n)): img.paste(t,(256*i,256*j))
    lat=np.radians(90-(np.arange(1024)+.5)*180/1024)
    row=((1-np.arcsinh(np.tan(lat))/np.pi)*1024).astype(int)
    a=np.asarray(img)[row.clip(0,2047)].copy()
    a[np.abs(lat)>np.radians(85)]=0
    buf=io.BytesIO()
    Image.fromarray(a).save(buf,'JPEG',quality=93)
    return buf.getvalue()

def orbit(group):
    # Reuse GP sets for at least 3 hours. Propagate outside the client.
    f=cache/(group+'.tle')
    if not f.exists() or time.time()-f.stat().st_mtime>10800:
        try:
            raw=get('https://celestrak.org/NORAD/elements/gp.php?GROUP='+group+'&FORMAT=tle')
            if b'\n1 ' not in raw or b'\n2 ' not in raw: raise ValueError(raw[:80])
            f.write_bytes(raw)
        except Exception as e: print(group,e)
    if not f.exists() or time.time()-f.stat().st_mtime>86400: return
    lines=f.read_text().splitlines()
    start=int(time.time()//60)*60
    jd=start/86400+2440587.5+np.arange(121)/1440
    t=jd-2451545
    theta=(280.46061837+360.98564736629*t+.000387933*(t/36525)**2)%360
    names=[]; chunks=[]
    for k in range(0,len(lines)-2,3*256):
        batch=[]
        for i in range(k,min(k+3*256,len(lines)-2),3):
            sat=Satrec.twoline2rv(lines[i+1],lines[i+2])
            if abs(jd[0]-sat.jdsatepoch-sat.jdsatepochF)<10:
                batch.append((sat,lines[i].strip().removeprefix('0 ')))
        if not batch: continue
        err,r,_=SatrecArray([s for s,n in batch]).sgp4(np.floor(jd),jd%1)
        x,y,z=r.transpose(2,0,1)
        lon=(np.degrees(np.arctan2(y,x))-theta+180)%360-180
        rho=np.hypot(x,y)
        lat=np.arctan2(z,rho)
        for _ in range(4):
            N=6378.137/np.sqrt(1-.00669438*np.sin(lat)**2)
            lat=np.arctan2(z+.00669438*N*np.sin(lat),rho)
        valid=(err==0).all(axis=1)&np.isfinite(lat+lon).all(axis=1)
        for (s,n),v in zip(batch,valid):
            if v: names.append([n,s.satnum])
        chunks.append(np.rint(np.stack([lon[valid],np.degrees(lat[valid])],axis=-1)*100).astype('<i2').tobytes())
    if names:
        print(group,len(names),flush=True)
        return gzip.compress(encode([start,121,names])+b'\n'+b''.join(chunks),compresslevel=2)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        pool.submit(cached,'zones.gz',604800,timezone_grid,math.inf)
        pool.submit(cached,'gauges.json',600,gauges,86400)
        pool.submit(cached,'lights.jpg',31536000,lights,math.inf)
        for p in ['gws','rtzsm']: pool.submit(cached,p+'.gz',43200,lambda p=p:grace(p),1209600)
        for g in ['stations','weather','gnss','starlink','science']:
            pool.submit(cached,g+'.gz',900,lambda g=g:orbit(g),7000)
