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
import urllib.parse,urllib.error
places="""de Berlin 52.52 13.41 Hamburg 53.55 9.99 Köln 50.94 6.96 München 48.14 11.58 Frankfurt 50.11 8.68
fr Paris 48.86 2.35 Marseille 43.3 5.37 Bordeaux 44.84 -0.58
it Rom 41.9 12.5 Mailand 45.46 9.19 Palermo 38.12 13.36
es Madrid 40.42 -3.7 Barcelona 41.39 2.17 Sevilla 37.39 -5.99
pt Lissabon 38.72 -9.14 Porto 41.15 -8.61
uk London 51.51 -0.13 Edinburgh 55.95 -3.19 Manchester 53.48 -2.24
ie Dublin 53.35 -6.26 Cork 51.9 -8.47
nl Amsterdam 52.37 4.9 Rotterdam 51.92 4.48
be Brüssel 50.85 4.35 Antwerpen 51.22 4.4
at Wien 48.21 16.37 Innsbruck 47.27 11.4
ch Bern 46.95 7.45 Zürich 47.38 8.54 Genf 46.2 6.14
pl Warschau 52.23 21.01 Krakau 50.06 19.94 Danzig 54.35 18.65
cz Prag 50.08 14.43 Brünn 49.2 16.61
sk Bratislava 48.15 17.11 Košice 48.72 21.26
hu Budapest 47.5 19.04 Debrecen 47.53 21.63
dk Kopenhagen 55.68 12.57 Aarhus 56.16 10.2
no Oslo 59.91 10.75 Bergen 60.39 5.32 Tromsø 69.65 18.96
se Stockholm 59.33 18.07 Göteborg 57.71 11.97 Kiruna 67.86 20.23
fi Helsinki 60.17 24.94 Rovaniemi 66.5 25.73
ee Tallinn 59.44 24.75 Tartu 58.38 26.73
lv Riga 56.95 24.11 Liepāja 56.51 21.01
lt Vilnius 54.69 25.28 Klaipėda 55.71 21.13
ro Bukarest 44.43 26.1 Cluj 46.77 23.59
bg Sofia 42.7 23.32 Warna 43.21 27.91
gr Athen 37.98 23.73 Thessaloniki 40.64 22.94
si Ljubljana 46.05 14.51 Maribor 46.56 15.65
hr Zagreb 45.81 15.98 Split 43.51 16.44
rs Belgrad 44.81 20.46 Niš 43.32 21.9
lu Luxemburg 49.61 6.13
is Reykjavík 64.15 -21.94
ba Sarajevo 43.86 18.41
me Podgorica 42.44 19.26
al Tirana 41.33 19.82
mk Skopje 42 21.43
ua Kyjiw 50.45 30.52 Lwiw 49.84 24.03
md Chișinău 47.01 28.86
by Minsk 53.9 27.57
tr Ankara 39.93 32.86 Istanbul 41.01 28.98
xk Pristina 42.66 21.16
ru Moskau 55.75 37.62
ad Andorra 42.51 1.52
li Vaduz 47.14 9.52
mt Valletta 35.9 14.51"""
def locations():
    for line in places.splitlines():
        c,*parts=line.split()
        for i in range(0,len(parts),3):
            yield c,*parts[i:i+3]

def forecast(group):
    params=dict(latitude=','.join(x[2] for x in group),longitude=','.join(x[3] for x in group),
        current='temperature_2m,apparent_temperature,weather_code,cloud_cover,wind_speed_10m,relative_humidity_2m,precipitation,snowfall,is_day',
        hourly='temperature_2m,weather_code,precipitation_probability,wind_speed_10m,shortwave_radiation',
        timeformat='unixtime',forecast_hours=26)
    req=urllib.request.Request('https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(params,safe=','),headers={'User-Agent':'TTN-Stromnetz-HA/4.4'})
    with urllib.request.urlopen(req,timeout=36) as res:
        data=json.loads(res.read(2000000))
    if isinstance(data,dict):data=[data]
    if len(data)!=len(group):raise ValueError('Unvollständige Wetterantwort')
    return data

def weather():
    # One request per invocation. Keep energy requests on their own schedule.
    cache=Path('wetter.json')
    try:
        db=json.loads(cache.read_text())
    except (OSError,ValueError):
        db={}
    now=int(time.time())
    if now<db.get('retry',0):return
    points=list(locations())
    groups=[points[i:i+24] for i in range(0,len(points),24)]
    due=db.setdefault('due',{})
    i=min(range(len(groups)),key=lambda i:due.get(str(i),0))
    if due.get(str(i),0)>now:return
    try:
        result=forecast(groups[i])
        entries={}
        for (c,city,lat,lon),r in zip(groups[i],result):
            current=r['current']
            hourly=r['hourly']
            if not isinstance(current['time'],int) or abs(current['time']-now)>10800:continue
            if not isinstance(current.get('temperature_2m'),(int,float)):continue
            fields='temperature_2m apparent_temperature weather_code cloud_cover wind_speed_10m relative_humidity_2m precipitation snowfall is_day interval time'.split()
            cur={k:current.get(k) for k in fields}
            hours=list(zip(*(hourly[k] for k in 'time temperature_2m weather_code precipitation_probability wind_speed_10m shortwave_radiation'.split())))
            if not all(v is None or isinstance(v,(float,int)) and math.isfinite(v) for row in [list(cur.values()),*hours] for v in row):continue
            entries[city]=dict(cur=cur,hours=hours)
        if not entries:raise ValueError('Keine aktuellen Wetterdaten')
        db.setdefault('data',{}).update(entries)
        due[str(i)]=now+1800
        print('Wetter',len(entries),'Orte aktualisiert')
    except Exception as e:
        print('Wetter:',str(e),file=sys.stderr)
        due[str(i)]=now+300
        if isinstance(e,urllib.error.HTTPError) and e.code==429:
            wait=e.headers.get('Retry-After','')
            db['retry']=now+max(1800,int(wait) if wait.isdigit() else 0)
    with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as tmp:
        json.dump(db,tmp,allow_nan=False,separators=(',',':'))
    os.chmod(tmp.name,0o644)
    os.replace(tmp.name,cache)

if __name__=='__main__':
    try: run()
    finally: weather()
