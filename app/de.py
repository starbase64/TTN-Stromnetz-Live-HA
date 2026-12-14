import os,json,time,math,sys,urllib.request,datetime as dt,concurrent.futures as cf
from pathlib import Path
from zoneinfo import ZoneInfo
zone=ZoneInfo('Europe/Berlin')
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Stromnetz-DE-HA/1.0'}),timeout=15) as r:
        s=r.read(8000000).decode()
        return json.loads(s[s.index('{'):s.rindex('}')+1])
def stamp(r):
    return int(dt.datetime.fromisoformat(r['timestamp']).timestamp())
def valid(v):
    return isinstance(v,(int,float)) and math.isfinite(v)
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
        fc=[[x['t'],x['ren_share']] for x in ((a.get('forecast') or {}).get('series_48h') or []) if nums(x,'t ren_share')]
        if fc:out['fc']=fc[:200]
        return out
    if k=='wd':
        return [a['time']//1000, sorted([[w['level'],w['regionName'],w['event'],w['start']//1000,w['end']//1000,w.get('state','')] for group in a['warnings'].values() for w in group if w.get('level',0)>=2 and w.get('end',0)>t*1000],reverse=True)]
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
        result.append([s,v['load']/1000,v['renewable_share_of_generation'],v['renewable_share_of_load'],mix])
    return [x for x in result if x[0]>=result[-1][0]-86400]
def run():
    p=Path('daten.json')
    try: data=json.loads(p.read_text())
    except (OSError,ValueError):data={}
    t=int(time.time())
    today=dt.datetime.fromtimestamp(t,zone).date()
    span=f'?country=de&start={today-dt.timedelta(days=1)}&end={today}'
    base='https://api.energy-charts.info/v2/'
    urls={'extra':'https://stromnetz-live.de/api/live','gen':base+'public_power'+span,'trade':base+'cbet'+span,'cb':base+'cbpf'+span,'pr':base+'price?bzn=DE-LU&start='+str(today),'fr':base+f'frequency?start={t-1800}&end={t}','wd':'https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json'}
    def read(k):
        old=data.get(k,{})
        if not (k=='wd' and old.get('v') and old['v'][1] and len(old['v'][1][0])<6) and t-old.get('at',0)<{'extra':900,'fr':45,'wd':300,'pr':1800,'gen':600,'trade':600,'cb':600}[k] and (k!='pr' or dt.datetime.fromtimestamp(old['at'],zone).date()==today):return
        try:
            values=parse(k,fetch(urls[k]),t)
            if not values: raise ValueError('Keine Daten')
            data[k]=dict(at=t,v=values)
        except Exception as e:print(k,str(e),file=sys.stderr)
    with cf.ThreadPoolExecutor(4) as pool:list(pool.map(read,urls))
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w',dir='.',delete=False) as f:
        json.dump(data,f,allow_nan=False,separators=(',',':'))
    os.chmod(f.name,0o644)
    os.replace(f.name,p)
    print('Vorhandene Daten:',', '.join(sorted(data)) or 'Noch keine')
if __name__=='__main__':run()
