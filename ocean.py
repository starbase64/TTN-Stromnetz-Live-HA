"""One shared hourly HYCOM surface analysis. Coordinates in increasing order."""
import gzip, json, time, shutil
from pathlib import Path
import numpy as np


def pack(x, y, fields, stamp):
    x = (np.asarray(x, dtype=float) + 180) % 360 - 180
    y = np.asarray(y, dtype=float)
    a, b = np.argsort(x), np.argsort(y)
    x, y = x[a], y[b]
    if min(np.diff(x)) <= 0 or min(np.diff(y)) <= 0 or np.ptp(x) < 350 or np.ptp(y) < 145:
        raise ValueError('incomplete ocean grid')
    # Centimetres per second and hundredths of a degree. Missing land is distinct from calm water.
    planes = []
    for field, low, high in zip(fields, (-4,-8,-8), (45,8,8)):
        z = np.ma.asarray(field, dtype=float).filled(np.nan)[np.ix_(b,a)]
        valid = (z >= low) & (z <= high)
        if valid.mean() < .15:
            raise ValueError('empty field')
        planes.append(np.where(valid,np.rint(z*100),-32768))
    meta = [stamp,x.round(5).tolist(),y.round(5).tolist()]
    return gzip.compress(json.dumps(meta,separators=(',',':')).encode()+b'\n'+
                         np.stack(planes,axis=-1).astype('<i2').tobytes(), compresslevel=5)


def fetch():
    from pydap.client import parse_das, add_attributes, dds_to_dataset, StreamReader, BytesIO, unpack_dap2_data
    import urllib.request
    url = 'https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice'
    # Use HTTPS for metadata as well as arrays (DAP2 can default to port 80).
    with urllib.request.urlopen(url+'.dds',timeout=25) as response:
        ds = dds_to_dataset(response.read().decode('ascii'))
    with urllib.request.urlopen(url+'.das',timeout=25) as response:
        add_attributes(ds,parse_das(response.read().decode('latin-1')))
    keys = ('sst','ssu','ssv')
    n,h,w = ds['sst'].shape
    if not ds['time'].attributes['units'].startswith('hours since 2000-01-01'):
        raise ValueError('unknown model epoch')
    # One request, same timestep for all three fields. Use the actual archive index.
    query = ','.join(f'{k}[{n-1}][0:10:{h-1}][0:10:{w-1}]' for k in keys)
    # pydap 3.5.11 expects a WebOb response in open_dods_url even for
    # network requests. Read the DAP2 envelope and use its array decoder.
    with urllib.request.urlopen(url+'.dods?'+query,timeout=110) as response:
        dds,raw = response.read(8000000).split(b'\nData:\n',1)
    values = dds_to_dataset(dds.decode('ascii'))
    values.data = unpack_dap2_data(StreamReader(BytesIO(raw)),values)
    _,t,y,x = values['sst'].data
    stamp = int(946684800 + t[0]*3600)
    if not -3600 <= time.time()-stamp <= 72*3600:
        raise ValueError('obsolete ocean data')
    fields = []
    for k in keys:
        a,ts,ys,xs = values[k].data
        if ts[0]!=t[0] or not np.array_equal(x,xs) or not np.array_equal(y,ys):
            raise ValueError('different analysis grids')
        attrs = ds[k].attributes
        field = np.ma.masked_equal(a[0],attrs['_FillValue'])
        fields.append(field*attrs['scale_factor']+attrs['add_offset'])
    return pack(x,y,fields,stamp)


if __name__ == '__main__':
    cache, out = Path('web-cache/ocean.gz'), Path('_site/globe/ocean.gz')
    for f in (cache,out):
        f.parent.mkdir(exist_ok=True,parents=True)
    if not cache.exists() or time.time()-cache.stat().st_mtime >= 3600:
        try:
            tmp = cache.with_suffix('.tmp')
            tmp.write_bytes(fetch())
            tmp.replace(cache)
        except Exception as exc:
            print('::warning::Ocean grid unavailable',exc)
    for candidate in (cache,Path('ocean-20261220.gz')):
        if candidate.exists():
            with gzip.open(candidate) as f:
                stamp = json.loads(f.readline())[0]
            if -3600 <= time.time()-stamp <= 72*3600:
                shutil.copyfile(candidate,out)
                print('Ocean grid',candidate,stamp)
                break
