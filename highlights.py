"""Public grid highlights shared by the globe clients."""
import datetime as dt, json, math, time, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

def ontario(raw):
    root=ET.fromstring(raw)
    for el in root.iter():el.tag=el.tag.split('}')[-1]
    # IESO market clock is fixed EST. Hour 1 ends at 01:00 EST.
    day=dt.datetime.fromisoformat(root.findtext('.//Date')+'T00:00:00-05:00')
    sites={'BRUCEA':'Bruce','BRUCEB':'Bruce','PICKERINGB':'Pickering B','DARLINGTON':'Darlington'}
    series={}
    for gen in root.findall('.//Generator'):
        if gen.findtext('FuelType')!='NUCLEAR':continue
        ident=gen.findtext('GeneratorName')
        plant=sites.get(ident.split('-')[0])
        if not plant:continue
        rows={}
        for el in gen.findall('Outputs/Output'):
            v=el.findtext('EnergyMW')
            if not v:continue
            t=int((day+dt.timedelta(hours=int(el.findtext('Hour')))).timestamp())
            if t<=time.time() and math.isfinite(float(v)):rows[t]=float(v)
        series[ident]=(plant,rows)
    if len(series)!=16:return []
    common=set.intersection(*(set(r) for _,r in series.values()))
    if not common:return []
    t=max(common)
    totals=defaultdict(float)
    for plant,r in series.values():totals[plant]+=r[t]
    return [[site,v,t] for site,v in sorted(totals.items(),key=lambda i:-i[1])]

def pumps(raw,now):
    if raw.get('unit')!='MW':return []
    vals=[]
    for r in raw['data']:
        t=int(dt.datetime.fromisoformat(r['timestamp']).timestamp())
        v=r['values'].get('hydro_pumped_storage')
        if 0<=now-t<28800 and isinstance(v,(float,int)) and math.isfinite(v) and v>=0:vals.append([t,v])
    return vals

def publish(cache,site):
    def read(p):
        try:return json.loads(p.read_text())
        except (OSError,ValueError):return {}
    now=int(time.time())
    f=cache/'highlights.json'
    d=read(f)
    try:
        with urllib.request.urlopen('https://reports-public.ieso.ca/public/GenOutputCapability/PUB_GenOutputCapability.xml',timeout=15) as res:
            n=ontario(res.read(3000000))
            if n:d['nuclear']=n
    except Exception as exc:print('IESO generation',type(exc).__name__)
    d['nuclear']=[r for r in d.get('nuclear',[]) if 0<=now-r[2]<4*3600]
    db=read(cache/'europa.json')
    bytime=defaultdict(dict)
    for code,rec in db.items():
        for t,mw in rec.get('pumps',[]):
            if 0<=now-t<14400:bytime[t][code]=mw
    t=max((t for t,v in bytime.items() if len(v)>=2),default=None)
    d['pumps']=[t,sorted(bytime[t].items(),key=lambda x:-x[1])] if t else []
    f.write_text(json.dumps(d,allow_nan=False))
    (site/'globe/highlights.json').write_bytes(f.read_bytes())
