"""Publish measured transfers. Positive in the frontend means import."""
import csv, datetime as dt, io, json, math, re, time, urllib.request, zipfile
from pathlib import Path

NEM = 'https://www.nemweb.com.au/Reports/Current/DispatchIS_Reports/'
LINKS = {'NSW1-QLD1':('nsw','qld'),'N-Q-MNSP1':('nsw','qld'),
         'VIC1-NSW1':('vic','nsw'),'V-SA':('vic','sa1'),
         'V-S-MNSP1':('vic','sa1'),'T-V-MNSP1':('tas','vic')}
AEST = dt.timezone(dt.timedelta(hours=10))


def australian(rows):
    headings, readings = [], {}
    for row in csv.reader(rows):
        if row[1:3]!=['DISPATCH','INTERCONNECTORRES']:
            continue
        if row[0]=='I':
            headings = row
        elif row[0]=='D':
            r = dict(zip(headings,row))
            code = r['INTERCONNECTORID']
            if code not in LINKS or r.get('INTERVENTION')=='1' or not r.get('METEREDMWFLOW'):
                continue
            end = dt.datetime.strptime(r['SETTLEMENTDATE'],'%Y/%m/%d %H:%M:%S').replace(tzinfo=AEST)
            # METEREDMWFLOW is the initial reading of the five-minute interval.
            mw = float(r['METEREDMWFLOW'])
            if math.isfinite(mw):
                readings[code] = (int(end.timestamp())-300,mw)
    result = {}
    for a,b in set(LINKS.values()):
        codes = [k for k,p in LINKS.items() if p==(a,b)]
        if not all(c in readings for c in codes):
            continue
        t = readings[codes[0]][0]
        if any(readings[c][0]!=t for c in codes):
            continue
        result.setdefault(b,{'f':[t,{}]})['f'][1][a] = sum(readings[c][1] for c in codes)/1000
    return result


def nem():
    with urllib.request.urlopen(NEM,timeout=12) as res:
        names = re.findall(r'PUBLIC_DISPATCHIS_\d{12}_\d+\.zip',res.read().decode(),re.I)
    with urllib.request.urlopen(NEM+max(names),timeout=12) as res:
        with zipfile.ZipFile(io.BytesIO(res.read(5000000))) as z:
            csvfile = next(x for x in z.infolist() if x.filename.lower().endswith('.csv') and x.file_size<20000000)
            return australian(io.TextIOWrapper(z.open(csvfile),encoding='utf-8-sig'))


def publish(europe, cache, out):
    path = cache/'nem.json'
    try:
        extra = nem()
        if extra:
            path.write_text(json.dumps(extra))
    except Exception as exc:
        print('::warning::NEM data unavailable',exc)
    data = {k:{'f':v['f']} for k,v in europe.items() if v.get('f')}
    if path.exists():
        data.update(json.loads(path.read_text()))
    out.write_text(json.dumps({k:v for k,v in data.items() if 0<=time.time()-v['f'][0]<28800}))
