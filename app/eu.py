import os,time,tempfile,math,json,datetime as dt,concurrent.futures as cf,urllib.request,sys
from pathlib import Path
C='de fr es it uk ie pt nl be at ch cz sk pl dk no se fi ee lv lt hu ro bg gr si hr rs'.split()
Z={'it':'IT-North','de':'DE-LU','dk':'DK1','no':'NO1','se':'SE3','ie':'IE(SEM)'}
N=dict(zip('germany france spain italy united_kingdom ireland portugal netherlands belgium austria switzerland czech_republic slovakia poland denmark norway sweden finland estonia latvia lithuania hungary romania bulgaria greece slovenia croatia serbia'.split(),C))
N.update(great_britain='uk',czechia='cz',germany_luxembourg='de')
G=['wind_onshore wind_offshore','solar','hydro_water_reservoir hydro_run_of_river','biomass','nuclear','fossil_gas fossil_coal_derived_gas','fossil_hard_coal fossil_brown_coal_lignite','hydro_pumped_storage battery','others other other_renewables geothermal waste fossil_oil fossil_peat fossil_oil_shale marine']
def ok(x):return isinstance(x,(int,float)) and math.isfinite(x)
def parse(k,a,t):
    r=sorted([(int(dt.datetime.fromisoformat(x['timestamp']).timestamp()),x['values']) for x in a['data']],key=lambda x:x[0],reverse=True)
    if k=="p":
        step=60*(a.get('interval_minutes') or 15)
        return [[s,s+step,round(v['day_ahead_price']/10,3)] for s,v in r if t-3600<s<t+90000 and ok(v.get('day_ahead_price'))]
    for s,v in r:
        if not t-8*3600<s<=t:continue
        if k=='l' and ok(v.get('load')) and v['load']>0:return [s,v['load']/1000]
        if k=='f':
            f={N[key]:x for key,x in v.items() if key in N and ok(x)}
            if f and any(f.values()):return [s,f]
        if k=='g':
            m=[round(sum(max(v[x],0) for x in g.split() if ok(v.get(x)))/1000,5) for g in G]
            q=v.get('renewable_share_of_generation')
            if sum(m)>0 and ok(q) and 0<=q<=100:return [s,m,q]
def run():
    p=Path('europa.json')
    try:d=json.loads(p.read_text())
    except (OSError,ValueError):d={}
    t=int(time.time())
    import urllib.error
    state=Path('.europa-abrufe.json')
    try:hist=json.loads(state.read_text())
    except (OSError,ValueError):hist={}
    def write_json(path,val):
        with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as tmp:
            json.dump(val,tmp,allow_nan=False,separators=(',',':'))
        os.chmod(tmp.name,0o644 if path==p else 0o600)
        os.replace(tmp.name,path)
    for k,route in [('g','public_power'),('f','cbpf'),('p','price')]:
        t=int(time.time())
        h=hist.setdefault(k,{'until':0,'attempt':{},'errors':0})
        if t<h['until']:continue
        def usable(c):
            v=d.get(c,{}).get(k)
            if not v:return False
            if k!='p':return t-28800<v[0]<=t
            return all(any(a<=u<b for a,b,_ in v) for u in (t,t+1800))
        choices=[c for c in C if (k!='p' or (c!='uk' and not usable(c))) and t-h['attempt'].get(c,0)>=1200]
        if not choices:continue
        c=min(choices,key=lambda c:(h['attempt'].get(c,0),usable(c)))
        h['until']=t+45
        arg='bzn='+Z.get(c,c.upper()) if k=='p' else 'country='+c
        url='https://api.energy-charts.info/v2/'+route+'?'+arg+(f'&start={t-28800}&end={t}' if k!='p' else '')
        h['attempt'][c]=t
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Stromnetz-HA/4.1'}),timeout=15) as res:a=json.loads(res.read(4000000))
            for j in ('gl' if k=='g' else k):
                val=parse(j,a,t)
                old=d.get(c,{}).get(j)
                if val and (j=='p' or not old or val[0]>=old[0]):d.setdefault(c,{})[j]=val
            h['errors']=0
        except urllib.error.HTTPError as e:
            if e.code==429:
                h['errors']=min(6,h['errors']+1)
                try:retry=int(e.headers.get('Retry-After','0'))
                except (ValueError,TypeError):retry=0
                delay=max(retry,60*2**h['errors'])
                h['until']=int(time.time())+delay
                h['attempt'][c]=0
                print(route,'HTTP 429, Pause mindestens',delay,'s')
            else:print(k,c,e,file=sys.stderr)
        except Exception as e:print(k,c,e,file=sys.stderr)
        write_json(state,hist)
    if d:write_json(p,d)
    print('Europa',sum('g' in v for v in d.values()),'Länder im Cache')
if __name__=='__main__':run()
