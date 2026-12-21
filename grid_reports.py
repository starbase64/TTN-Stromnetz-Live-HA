"""Public aggregate transfers in MW. Positive means from A to B.
Regional conventions checked against electricitymaps-contrib (see ELECTRICITYMAPS-LICENSE.txt).
"""
import re, csv, io, json, math, time, urllib.request, datetime as dt
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
from pathlib import Path
UTC=dt.timezone.utc

def get(url,limit=8000000):
    req=urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz-Live/4.25 (public grid dashboard)'})
    with urllib.request.urlopen(req,timeout=40) as r:
        raw=r.read(limit+1)
        if len(raw)>limit:raise ValueError('size')
        return raw

def ts(x):return int(dt.datetime.fromisoformat(x).timestamp())

def brazil():
    d=json.loads(get('https://integra.ons.org.br/api/energiaagora/GetBalancoEnergetico/null'))
    t=ts(d['Data']);v=d['intercambio'];i=d['internacional']
    edges=[['BRS','BRSE',v['sul_sudeste'],t],['BRSE','BRNE',v['sudeste_nordeste'],t],
           ['BRSE','BRX',v['sudeste_norteFic'],t],['BRN','BRX',v['norte_norteFic'],t],
           ['BRX','BRNE',v['norteFic_nordeste'],t],['BRS','ARNEA',i['argentina'],t],
           ['BRS','UY',i['uruguai'],t],['PY','BRS',i['paraguai'],t]]
    stats=[]
    for k,node in zip(['sul','sudesteECentroOeste','norte','nordeste'],['BRS','BRSE','BRN','BRNE']):
        stats.append([node,t,d[k]['geracao']['total'],d[k]['cargaVerificada']])
    return edges,stats

def argentina():
    d=json.loads(get('https://api.cammesa.com/demanda-svc/demanda/IntercambioCorredoresGeo/'))
    # CAMMESA uses arrow azimuths, e.g. east = 0 degrees.
    angles={'COM-PAT':270,'PBA-COM':225,'PBA-LIT':90,'CUY-COM':315,'CEN-CUY':225,'LIT-CEN':225,
            'PBA-CEN':135,'CEN-COM':270,'CEN-NOA':135,'CUY-NOA':45,'LIT-NEA':45,'NEA-NOA':180,
            'LIT-NOA':135,'ARG-CHI':180,'ARG-PAR':45,'ARG-URU':0,'ARG-BRA':45}
    nodes={'ARG':'AR','CHI':'CL','PAR':'PY','URU':'UY','BRA':'BRS'}
    edges=[]
    for f in d['features']:
        p=f['properties'];k=p['nombre']
        if k not in angles:continue
        a,b=[nodes.get(s,'AR'+s) for s in k.split('-')]
        if b=='BRS':a='ARNEA'
        delta=(int(p['url'].removeprefix('flecha'))-angles[k])%360
        if delta in [0,180]:edges.append([a,b,float(p['text'])*(1 if delta==0 else -1),ts(p['fecha'])])
    return edges,[]

def ontario():
    root=ET.fromstring(get('https://reports-public.ieso.ca/public/IntertieScheduleFlow/PUB_IntertieScheduleFlow.xml'))
    day=ts(root.findtext('.//{*}Date')+'T00:00:00-05:00')
    groups=defaultdict(list)
    for z in root.findall('.//{*}IntertieZone'):
        name=z[0].text
        code={'MANITOBA':'MB','MANITOBA SK':'MB','MICHIGAN':'MI','MINNESOTA':'MN','NEW-YORK':'NY'}.get(name)
        if name.startswith('PQ.'):code='QC'
        if not code:continue
        vals={}
        for r in z.findall('.//{*}Actual'):
            t=day+(int(r[0].text)-1)*3600+int(r[1].text)*300
            if r[2].text and t<=time.time():vals[t]=float(r[2].text)
        groups[code].append(vals)
    edges=[]
    for node,parts in groups.items():
        times=set.intersection(*(set(p) for p in parts))
        if times:
            t=max(times);edges.append(['ON',node,round(sum(p[t] for p in parts),2),t])
    return edges,[]

def usa():
    now=dt.datetime.now(UTC)-dt.timedelta(days=3)
    suffix=str(now.year)+('_Jan_Jun' if now.month<7 else '_Jul_Dec')
    url='https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_INTERCHANGE_'+suffix+'.csv'
    data=get(url,180000000)
    if not data.endswith(b'\n'):raise ValueError('incomplete csv')
    # One common UTC hour. Keep one report per BA pair, never add both directions.
    times={(now-dt.timedelta(days=i)).strftime('%m/%d/%Y 12:00:00 AM'):int((now-dt.timedelta(days=i)).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()) for i in [0,1,-1]}
    samples=defaultdict(dict)
    for row in csv.reader(io.StringIO(data.decode('utf-8-sig'))):
        if len(row)!=9 or row[6] not in times or row[7]==row[8] or not row[4]:continue
        a,b=row[7:9]
        if b=='CAN':
            b={'BCHA':'BC','MHEB':'MB','SPC':'SK','HQT':'QC','NBSO':'NB','AESO':'AB'}.get(row[3])
            if not b:continue # IESO is covered at higher resolution
        if b=='MEX':b='MX'
        key=tuple(sorted((row[0],row[3])))
        samples[times[row[6]]].setdefault(key,(a,b,float(row[4])))
    t=max(t for t,x in samples.items() if len(x)>=30)
    sums=defaultdict(float)
    for a,b,v in samples[t].values():
        if b<a:a,b,v=b,a,-v
        sums[a,b]+=v
    return [[a,b,v,t] for (a,b),v in sums.items()],[]

def japan(kyushu):
    day=dt.datetime.now(ZoneInfo('Asia/Tokyo'))
    for d in [day,day-dt.timedelta(days=3)]:
        base='https://www.kyuden.co.jp/td_area_jukyu/csv/' if kyushu else 'https://www.hepco.co.jp/network/con_service/public_document/supply_demand_results/csv/'
        try:raw=get(base+'eria_jukyu_'+d.strftime('%Y%m')+('_09.csv' if kyushu else '_01.csv'))
        except Exception:
            if day.month!=d.month:raise
            if day.day<=3:continue
            raise
        reader=csv.reader(io.StringIO(raw.decode('cp932')))
        next(reader);labels=next(reader);idx=labels.index('連系線')
        values=[]
        for r in reader:
            try:
                date=dt.datetime.strptime(r[0].replace('/',''),'%Y%m%d').replace(tzinfo=ZoneInfo('Asia/Tokyo'))
                h,m=map(int,r[1].split(':'))
                t=int(date.timestamp())+3600*h+60*m+(0 if kyushu else 1800)
                val=float(r[idx])
                # Verify sign against the published total, since the two CSV files use opposite conventions.
                rest=sum(float(v or 0) for i,v in enumerate(r[3:len(labels)-1],3) if i!=idx and '制御' not in labels[i])
                diff=float(r[len(labels)-1])-rest
                if t<=time.time() and abs(abs(diff)-abs(val))<=12 and abs(val)>12:values.append((t,math.copysign(abs(val),diff)))
                elif t<=time.time() and val==0 and abs(diff)<=12:values.append((t,0))
            except (ValueError,IndexError):continue
        if values:
            t,v=max(values)
            return [['JPC' if kyushu else 'JPT','JPK' if kyushu else 'JPH',v,t]],[]
    raise ValueError('no interval')

def nz():
    html=get('https://www.transpower.co.nz/system-operator/live-system-and-market-data/consolidated-live-data').decode()
    data=json.JSONDecoder().raw_decode(html.split('"soHVDCDailyGraph":')[1])[0]
    def series(k):
        return {int(dt.datetime(d['year'],d['month']+1,d['day'],d['hour'],d['minute'],tzinfo=ZoneInfo('Pacific/Auckland')).timestamp()):v for d,v in data['data'][k] if isinstance(v,(int,float))}
    n,s=series('dcn_flow'),series('dcs_flow')
    t=max(t for t in n.keys()&s.keys() if t<=min(data['last_import'],time.time()))
    return [['NZS','NZN',n[t]-abs(s[t]),t]],[]

def britain():
    now=dt.datetime.now(UTC)
    fmt='%Y-%m-%dT%H:%MZ'
    url='https://data.elexon.co.uk/bmrs/api/v1/system/frequency?from='+(now-dt.timedelta(hours=1)).strftime(fmt)+'&to='+now.strftime(fmt)
    rows=json.loads(get(url))['data']
    t,hz=max((ts(r['measurementTime']),r['frequency']) for r in rows if 45<r['frequency']<55)
    return [],[['uk',t,None,None,hz]]

def new_york():
    zone=ZoneInfo('America/New_York')
    day=dt.datetime.now(zone).strftime('%Y%m%d')
    raw=get('https://mis.nyiso.com/public/csv/ExternalLimitsFlows/'+day+'ExternalLimitsFlows.csv')
    rows=defaultdict(dict)
    for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        rows[r['Timestamp']][r['Interface Name']]=float(r['Flow (MWH)'])
    last=max(k for k in rows if dt.datetime.strptime(k,'%m/%d/%Y %H:%M').replace(tzinfo=zone).timestamp()<=time.time());d=rows[last]
    t=int(dt.datetime.strptime(last,'%m/%d/%Y %H:%M').replace(tzinfo=zone).timestamp())
    links={'QC':['HQ_CEDARS','HQ - NY','HQ_CHPE'],'MIDA':['PJ - NY','PJM_HTP','PJM_NEPTUNE','PJM_VFT'],
           'NE':['NE - NY','NPX_1385','NPX_CSC'],'ON':['OH - NY']}
    return [[node,'NY',sum(d['SCH - '+k] for k in keys),t] for node,keys in links.items() if all('SCH - '+k in d for k in keys)],[]

def bc():
    rows=get('https://www.bchydro.com/bctc/system_cms/actual_flow/latest_values.txt').decode().splitlines()
    stamp,us,ab=rows[1].split(',')
    t=int(dt.datetime.strptime(stamp,'%d-%b-%y %H:%M:%S').replace(tzinfo=ZoneInfo('America/Vancouver')).timestamp())
    return [['BC','NW',float(us),t],['BC','AB',float(ab),t]],[]

def nova():
    html=get('https://resourcesprd-nspower.aws.silvertech.net/oasis/current_report.shtml').decode()
    stamp=re.search(r'Last Updated: <i>([^<]+)',html)[1]
    t=int(dt.datetime.strptime(stamp,'%d-%b-%y %H:%M').replace(tzinfo=ZoneInfo('America/Halifax')).timestamp())
    def value(k):return float(re.search(k+r'</td><td[^>]*>([-.0-9]+)',html)[1])
    return [['NS','NB',value('NS Export'),t],['NL','NS',value('Maritime Link Import'),t]],[]

def pjm():
    zone=ZoneInfo('America/New_York')
    base='https://www.pjm.com/Charts/'
    def load(k):
        url=base+('MISO.aspx' if k=='MISO' else 'InterfaceChartDM2.aspx?open=SOUTH%7C'+k)
        html=get(url).decode()
        def array(n):return json.loads(re.search('var '+n+r' = (\[.*?\])\s*;',html)[1])
        values=dict(zip(array('timeArray'),array('load')[0]))
        return {dt.datetime.strptime(k,'%I:%M %p').time():v for k,v in values.items() if isinstance(v,(float,int))}
    edges=[]
    for node,keys in [('TEN',['TVA']),('MIDW',['MISO','LGEE']),('CAR',['DUKE','CPLE','CPLW'])]:
        try:
            with ThreadPoolExecutor(3) as pool:parts=list(pool.map(load,keys))
            instant=max(v for v in set.intersection(*(set(p) for p in parts)) if v<=dt.datetime.now(zone).time())
            today=dt.datetime.now(zone)
            t=int(dt.datetime.combine(today.date(),instant,zone).timestamp())
            if 0<=time.time()-t<3600:edges.append([node,'MIDA',round(sum(p[instant] for p in parts),3),t])
        except Exception as e:print('PJM',node,type(e).__name__)
    return edges,[]

providers={'PJM':(pjm,4,0),'NYISO':(new_york,4,0),'BC Hydro':(bc,4,0),'NS Power':(nova,4,0),'ONS':(brazil,8,0),'CAMMESA':(argentina,8,0),'IESO':(ontario,8,0),'EIA-930':(usa,120,21600),
           'HEPCO':(lambda:japan(False),72,3600),'Kyuden':(lambda:japan(True),72,1800),'Transpower':(nz,8,0),'Elexon':(britain,2,0)}

def publish():
    cache=Path('web-cache');cache.mkdir(exist_ok=True)
    out=Path('_site/globe');out.mkdir(parents=True,exist_ok=True)
    def single(item):
        name,(fn,ttl,delay)=item;f=cache/('flow-'+name+'.json')
        if not f.exists() or time.time()-f.stat().st_mtime>delay:
            try:
                edges,stats=fn()
                if not edges and not stats:raise ValueError('empty')
                f.write_text(json.dumps([edges,stats],allow_nan=False))
            except Exception as e:print('::warning::',name,type(e).__name__,str(e)[:95])
        if not f.exists() and name=='EIA-930':f=Path(__file__).with_name('eia_20261219.json')
        edges,stats=json.loads(f.read_text()) if f.exists() else ([],[])
        edges=[e for e in edges if 0<=time.time()-e[3]<ttl*3600 and math.isfinite(e[2])]
        stats=[s for s in stats if 0<=time.time()-s[1]<ttl*3600]
        print('flows',name,len(edges),len(stats))
        return name,[ttl,edges,stats]
    with ThreadPoolExecutor(6) as pool:db=dict(pool.map(single,providers.items()))
    (out/'global.json').write_text(json.dumps(db,allow_nan=False))
if __name__=='__main__':publish()
