"""Small, independent map layers. Generalised geometry for display only."""
import csv, json, shutil, time, urllib.request, re
from pathlib import Path
import pyarrow.parquet as pq
import numpy as np
import pycountry
from infrastructure import cache, out, put
from shapely.geometry import LineString

src='© OpenStreetMap · graid-ch · ODbL 1.0 · 2026-12'
base='https://huggingface.co/datasets/graid-ch/osm-power-grid/resolve/7dc00a20c9e04733329d260be44b71db0e1eb7db/'

def retrieve(path, url):
    f=cache/path
    if not f.exists() or time.time()-f.stat().st_mtime>1209600:
        temp=f.with_suffix('.tmp')
        try:
            with urllib.request.urlopen(url,timeout=100) as r,temp.open('wb') as w:shutil.copyfileobj(r,w)
            if path.endswith('parquet'):pq.ParquetFile(temp)
            temp.replace(f)
        except Exception:
            if not f.exists():raise
    return f

def table(name,cols):
    f=cache/(name.split('/')[-1]+'.parquet')
    try:
        for part in pq.ParquetFile(retrieve(f.name,base+name+'.parquet')).iter_batches(64000,columns=cols.split()):
            yield from zip(*(a.to_pylist() for a in part.columns))
    finally:
        if f.exists() and not f.is_symlink():f.unlink()

def electric():
    rows=[]
    for lon,lat,name,volts,tags in table('extract/substations','lon lat name voltage all_tags'):
        kv=max([0]+[int(x)//1000 for x in re.findall(r'\d+',volts or '')])
        tag=json.loads(tags or '{}')
        if tag.get('substation') in ('minor_distribution','industrial','traction','transition') or tag.get('construction'):continue
        if not lon or not lat or kv and not 100<=kv<=1500:continue
        rows.append([round(lon,2),round(lat,2),name or 'OSM',str(kv)+' kV' if kv else '—',tag.get('substation','')])
    put('switchyards',src,rows)
    cable={}
    for way,kind,hz,tags in table('extract/transmission_lines','way_id power_value frequency all_tags'):
        dc='0' in (hz or '').split(';')
        sea=kind=='cable' and json.loads(tags or '{}').get('location') in ('underwater','submarine')
        if dc or sea:cable[way]=(dc,sea)
    special={'hvdc':[],'seaPower':[]}
    lines=[]
    def finish():
        if len(pts)<2 or not 220<=kv<=1500:return
        dc,sea=cable.get(last,(False,False))
        x,y=pts[0]
        if not (dc or sea) and len(pts)<8 and max(abs(x-pts[-1][0]),abs(y-pts[-1][1]))<.025:return
        coords=list(LineString(pts).simplify(.015 if dc or sea else .035,preserve_topology=False).coords) if len(pts)>2 else pts
        flat=[round(c,2) for pair in coords for c in pair]
        if flat[:2]==flat[-2:] and len(flat)==4:return
        label=str(round(kv))+' kV'+(' · HVDC' if dc else '')
        lines.append([4 if kv>=345 else 6,flat,label])
        for yes,k in [(dc,'hvdc'),(sea,'seaPower')]:
            if yes:special[k].append([0,flat,label])
    # File rows are unordered. Reconnect only consecutive endpoints within the same OSM way.
    key='network/power_grid_edges_220kv.parquet'
    f=retrieve(key.split('/')[-1],base+key)
    cols='way_id start_lon start_lat end_lon end_lat voltage_kv'.split()
    tb=pq.read_table(f,columns=cols)
    if not f.is_symlink():f.unlink()
    ids=tb.column(0).to_numpy()
    idx=np.argsort(ids,kind='stable')
    ids=ids[idx]
    arrays=[tb.column(i).to_numpy()[idx] for i in range(1,6)]
    start=0
    for end in np.r_[np.flatnonzero(ids[1:]!=ids[:-1])+1,len(ids)]:
        last=int(ids[start]);kv=arrays[4][start]
        edges={(x,y):(u,v) for x,y,u,v in zip(*(a[start:end].tolist() for a in arrays[:4]))}
        for seed in list(edges.keys()-set(edges.values()))+list(edges):
            if seed not in edges:continue
            pts=[seed]
            while pts[-1] in edges:pts.append(edges.pop(pts[-1]))
            finish()
        start=end
    put('highvolt',src,lines=lines)
    for k,ll in special.items():put(k,src,lines=ll)

def annual():
    c=retrieve('countries.csv','https://raw.githubusercontent.com/gavinr/world-countries-centroids/master/dist/countries.csv')
    center={}
    for r in csv.DictReader(c.open()):
        country=pycountry.countries.get(alpha_2=r['ISO'])
        if country and r['COUNTRY']==r['COUNTRYAFF']:center[country.alpha_3]=[round(float(r['longitude']),2),round(float(r['latitude']),2)]
    f=retrieve('owid.csv','https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv')
    rows={}
    for r in csv.DictReader(f.open()):
        k=r['iso_code']
        if k not in center or int(r['year'])<2020:continue
        nums=[r.get(col) for col in ('electricity_generation','electricity_demand','net_elec_imports')]
        if all(nums) and (k not in rows or rows[k][3]<r['year']):
            rows[k]=center[k]+[r['country'],r['year'],k]+[float(v) for v in nums]
    put('annual','Our World in Data · Ember · CC BY 4.0',list(rows.values()))

if __name__=='__main__':
    cache.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    for fn,keys in [(annual,['annual']),(electric,['switchyards','highvolt','hvdc','seaPower'])]:
        paths=[Path('infra-'+k+'.gz') for k in keys]
        if any(not (cache/p).exists() or time.time()-(cache/p).stat().st_mtime>1209600 for p in paths):
            try:fn()
            except Exception as e: print('::warning::',fn.__name__,type(e).__name__,str(e)[:110])
        for p in paths:
            if (out/p).exists():shutil.copyfile(out/p,cache/p)
            elif (cache/p).exists():shutil.copyfile(cache/p,out/p)
