import os,json,time,math,sys,urllib.request,datetime as dt,concurrent.futures as cf
from pathlib import Path
from zoneinfo import ZoneInfo
zone=ZoneInfo('Europe/Berlin')
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Stromnetz-DE-HA/1.0'}),timeout=15) as r:
        s=r.read(8000000).decode()
        result=json.loads(s[s.index('{'):s.rindex('}')+1])
        if url.startswith('https://api.energy-charts.info/') and not open_license(result):
            raise ValueError('Missing CC BY 4.0 notice')
        return result

def measured(data,key,read):
    start=time.monotonic()
    status,count,latest='network',0,0
    try:
        raw=read()
        if raw is None:status='license';return
        count=len(raw.get('data',[]))
        latest=max((stamp(r) for r in raw.get('data',[])),default=0)
        status='ok' if count else 'empty'
        return raw
    except Exception as exc:
        if hasattr(exc,'code'):status='HTTP '+str(exc.code)
        elif isinstance(exc,ValueError):status='license' if 'CC BY' in str(exc) else 'JSON'
        raise
    finally:
        data.setdefault('_probes',{})[key]=[status,round((time.monotonic()-start)*1000),count,latest,0]

def open_license(result):
    import re
    return bool(re.fullmatch(r'CC BY 4[.]0(?:\s*\((?:https?://creativecommons.org/licenses/by/4[.]0/?|Energy-Charts[.]info)\))?',str(result.get('license','')).strip()))
def stamp(r):
    return int(dt.datetime.fromisoformat(r['timestamp']).timestamp())
def valid(v):
    return isinstance(v,(int,float)) and math.isfinite(v)
def excursions(data,rows):
    # Persist the most recent out-of-band samples independently of chart retention.
    log=data.setdefault('excursions',{})
    for t,v in rows:
        if not valid(v) or not 45<v<55:continue
        for key,hit in [('low',v<49.95),('high',v>50.05),('deep',v<=49.9),('peak',v>=50.1)]:
            if hit and log.get(key,[0])[0]<t:log[key]=[t,v]

def weekly_frequency(data,now,fetch_day,limit=6):
    """Five-minute extrema for the six days preceding the detailed day."""
    cutoff=now-7*86400
    buckets={}
    def merge(rows):
        for t,v in rows:
            if not (cutoff<=t<=now and valid(v) and 45<v<55):continue
            pair=buckets.setdefault(t//300,[(t,v),(t,v)])
            if v<pair[0][1]:pair[0]=(t,v)
            if v>=pair[1][1]:pair[1]=(t,v)
    merge(data.get('frWeek',[]))
    merge(data.get('frDay',[]))
    retry=data.setdefault('frRetry',{})
    remaining=limit
    for i in range(1,7):
        end=now-i*86400
        start=end-86400
        # Ignore partial bins at the edges of a rolling day.
        missing=sum(k not in buckets for k in range((start+299)//300,end//300))
        if not missing or now-retry.get(str(i),0)<21600:continue
        if not remaining:break
        remaining-=1
        retry[str(i)]=now
        try:
            raw=fetch_day(f'frequency?start={start}&end={end}')
            merge((stamp(r),r['values'].get('frequency')) for r in raw['data'])
        except Exception as exc:print('Frequency week',i,type(exc).__name__,file=sys.stderr)
    data['frWeek']=sorted({p for pair in buckets.values() for p in pair})
    excursions(data,data['frWeek'])

def frequency_history(data,now,fetch_day):
    """Retain measured extrema with their timestamps in each 30-second interval."""
    cutoff=now-86400
    buckets={}
    def merge(rows):
        for t,v in rows:
            if not (cutoff<=t<=now and valid(v) and 45<v<55):continue
            pair=buckets.setdefault(t//30,[(t,v),(t,v)])
            if v<pair[0][1]:pair[0]=(t,v)
            if v>=pair[1][1]:pair[1]=(t,v)
    merge(data.get('frDay',[]))
    merge(data.get('fr',{}).get('v',[]))
    # Seed on install and recover after an interrupted collection.
    times=sorted(buckets)
    if (not times or times[0]*30>cutoff+180 or any(b-a>6 for a,b in zip(times,times[1:]))) and now-data.get('frAttempt',0)>=1800:
        data['frAttempt']=now
        try:
            raw=fetch_day(f'frequency?start={cutoff}&end={now}')
            merge((stamp(r),r['values'].get('frequency')) for r in raw['data'])
        except Exception as exc:print('Frequency history',type(exc).__name__,file=sys.stderr)
    history=sorted({p for pair in buckets.values() for p in pair})
    data['frDay']=history
    excursions(data,history)

def parse(k,a,t):
    if k=='extra':
        out={}
        def nums(obj,keys):
            return all(valid(obj.get(key)) for key in keys.split())
        z=(a.get('control_areas') or {}).get('zones') or {}
        zones=[]
        for key in ('50Hertz','TenneT','Amprion','TransnetBW'):
            obj=z.get(key) or {}
            if obj.get('available') and nums(obj,'timestamp_unix load_gw generation_gw balance_gw'):
                zones.append([key,obj['timestamp_unix'],obj['load_gw'],obj['generation_gw'],obj['balance_gw'],obj.get('states',[])])
        if len(zones)==4:out['zones']=zones
        gas=a.get('gas_infra') or {}
        summary=gas.get('summary') or {}
        stores=[[str(x['name'])[:32],x['lat'],x['lon'],x['full_pct'],x['cap_twh']] for x in (gas.get('storages') or []) if nums(x,'lat lon full_pct cap_twh') and 0<=x['full_pct']<=100 and x.get('name')]
        if gas.get('ok') and stores and nums(summary,'total_import_gwh_d total_export_gwh_d lng_gwh_d'):
            out['gas']=[gas.get('gas_day'),sorted(stores,key=lambda r:-r[-1])[:12],summary['total_import_gwh_d'],summary['total_export_gwh_d'],summary['lng_gwh_d']]
        pump=a.get('storage_soc') or {}
        hist=[[x['t'],x['soc_pct']] for x in (pump.get('series_24h') or []) if nums(x,'t soc_pct')]
        if len(hist)>2 and nums(pump,'current_pump_gw current_turb_gw soc_pct'):
            out['pump']=[hist[-100:],pump['current_pump_gw'],pump['current_turb_gw'],pump['soc_pct']]
        if gas.get('ok'):
            rows=[]
            for x in gas.get('storages') or []:
                if not nums(x,'lat lon full_pct cap_twh gas_twh') or not 0<=x['full_pct']<=100:continue
                rows.append([str(x['name'])[:45],x['lat'],x['lon'],x['full_pct'],x['cap_twh'],x['gas_twh'],x.get('gas_day') or gas.get('gas_day')])
            if rows:out['reservoirs']=sorted(rows,key=lambda a:-a[4])[:40]
        if hist and nums(pump,'soc_pct capacity_gwh soc_gwh current_pump_gw current_turb_gw') and 0<=pump['soc_pct']<=100:
            out['psw']=[hist[-1][0],pump['soc_pct'],pump['capacity_gwh'],pump['soc_gwh'],pump['current_pump_gw'],pump['current_turb_gw']]
        fc=[[x['t'],x['ren_share']] for x in ((a.get('forecast') or {}).get('series_48h') or []) if nums(x,'t ren_share')]
        if fc:out['fc']=fc[:200]
        return out
    if k=='wd':
        # DWD marine alerts can have an explicit null expiry. A later
        # complete bulletin, including an empty one, supersedes them.
        rows=[]
        for group in a['warnings'].values():
            for w in group:
                level,start,end=w['level'],w['start'],w['end']
                if level<2 or (end is not None and end<=t*1000):
                    continue
                rows.append([level,w['regionName'],w['event'],start//1000,
                             None if end is None else end//1000,w.get('state','')])
        rows.sort(key=lambda r:(-r[0],r[1]))
        return [a['time']//1000,rows]
    rows=sorted((stamp(r),r['values']) for r in a['data'] if k=='pr' or stamp(r)<=t)
    if k=='pr':
        return [[s,v['day_ahead_price']/10] for s,v in rows if valid(v.get('day_ahead_price'))]
    if k=='fr':
        return [[s,v['frequency']] for s,v in rows if valid(v.get('frequency'))][-1900:]
    if k in ('cb','trade'):
        return next([s,v] for s,v in reversed(rows) if valid(v.get('sum')) and sum(valid(x) and x!=0 for x in v.values())>=9)
    groups=['wind_onshore wind_offshore','solar','biomass','hydro_water_reservoir hydro_run_of_river','fossil_brown_coal_lignite','fossil_gas fossil_coal_derived_gas','fossil_hard_coal','others waste fossil_oil geothermal hydro_pumped_storage nuclear']
    result=[]
    for s,v in rows:
        if not all(valid(v.get(m)) for m in 'load wind_onshore wind_offshore solar renewable_share_of_generation renewable_share_of_load fossil_gas fossil_hard_coal fossil_brown_coal_lignite biomass hydro_run_of_river'.split()) or v['load']<=0: continue
        mix=[round(sum(v[m] for m in g.split() if valid(v.get(m)))/1000,4) for g in groups]
        result.append([s,round(v['load']/1000,5),v['renewable_share_of_generation'],v['renewable_share_of_load'],mix])
    return [x for x in result if x[0]>=result[-1][0]-86400]

def national_gas(t):
    import csv, re
    url='https://www.bundesnetzagentur.de/SiteGlobals/Functions/SVG/_functions/csv_export.html?view=renderCSV&id=870304'
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz-HA'}),timeout=15) as response:
        rows=csv.reader(response.read(500000).decode('latin1').splitlines(),delimiter=';')
        columns=list(enumerate(next(rows)))
        today=dt.datetime.fromtimestamp(t,zone).date()
        values={}
        for row in rows:
            if not row or not re.fullmatch(r'\d{2}\.\d{2}\.',row[0].strip()):continue
            day,month=map(int,row[0].strip()[:-1].split('.'))
            for i,title in columns:
                m=re.search(r'04/(\d{4})-03/(\d{4})',title)
                if not m or i>=len(row) or not row[i].strip():continue
                try:
                    date=dt.date(int(m[1 if month>=4 else 2]),month,day)
                    pct=float(row[i].replace(',','.'))
                except ValueError:continue
                if date<=today and 0<=pct<=100:values[date.isoformat()]=pct
        if values:return sorted(values.items())[-31:]

def storage(data,t,public=False):
    for k,period in [('gasDE',10800),('fleet',86400),('sites',900)]:
        if t-data.get(k,{}).get('at',0)<period:continue
        try:
            if k=='gasDE':v=national_gas(t)
            elif k=='fleet':
                a=fetch('https://api.energy-charts.info/v2/installed_power?country=de')
                if not str(a.get('license')).startswith('CC BY 4.0'):continue
                keys=['battery_storage_power','battery_storage_capacity','hydro_pumped_storage','biomass']
                v=max([stamp(r),*[r['values'][f] for f in keys]] for r in a['data'] if stamp(r)<=t and all(valid(r['values'].get(f)) for f in keys))
            else:
                if public:
                    parsed=parse('extra',fetch('https://stromnetz-live.de/api/live'),t)
                else:parsed=data.get('extra',{}).get('v',{})
                v={k:parsed[k] for k in ('reservoirs','psw') if k in parsed}
            if v:data[k]=dict(at=t,v=v)
        except Exception as exc:print(k,str(exc),file=sys.stderr)

def run():
    p=Path('daten.json')
    try: data=json.loads(p.read_text())
    except (OSError,ValueError):data={}
    if data.get('_grid_policy')!=437:
        data={k:v for k,v in data.items() if k in ('wd','gasDE','extra','sites')}
        data['_grid_policy']=437
    t=int(time.time())
    today=dt.datetime.fromtimestamp(t,zone).date()
    span=f'?country=de&start={today-dt.timedelta(days=1)}&end={today}'
    base='https://api.energy-charts.info/v2/'
    urls={'extra':'https://stromnetz-live.de/api/live','gen':base+'public_power'+span,'trade':base+'cbet'+span,'cb':base+'cbpf'+span,'pr':base+'price?bzn=DE-LU&start='+str(today),'fr':base+f'frequency?start={t-1800}&end={t}','wd':'https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json'}
    def read(k):
        old=data.get(k,{})
        if not (k=='wd' and old.get('v') and old['v'][1] and len(old['v'][1][0])<6) and t-old.get('at',0)<{'extra':900,'fr':45,'wd':300,'pr':1800,'gen':600,'trade':600,'cb':600}[k] and (k!='pr' or dt.datetime.fromtimestamp(old['at'],zone).date()==today):return
        try:
            raw=measured(data,k,lambda:fetch(urls[k])) if k in ('fr','cb') else fetch(urls[k])
            values=parse(k,raw,t)
            if not values: raise ValueError('Keine Daten')
            if k=='fr':excursions(data,values)
            data[k]=dict(at=t,v=values)
        except Exception as e:print(k,str(e),file=sys.stderr)
    with cf.ThreadPoolExecutor(4) as pool:list(pool.map(read,urls))
    weekly_frequency(data,t,lambda q:fetch(base+q),limit=1)
    frequency_history(data,t,lambda q:fetch(base+q))
    storage(data,t)
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w',dir='.',delete=False) as f:
        json.dump(data,f,allow_nan=False,separators=(',',':'))
    os.chmod(f.name,0o644)
    os.replace(f.name,p)
    print('Vorhandene Daten:',', '.join(sorted(data)) or 'Noch keine')
if __name__=='__main__':run()
