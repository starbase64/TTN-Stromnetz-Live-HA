"""Public aggregate transfers in MW. Positive means from A to B.
Regional conventions checked against electricitymaps-contrib (see ELECTRICITYMAPS-LICENSE.txt).
"""
import os, re, csv, io, json, math, time, urllib.request, datetime as dt
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
from pathlib import Path
UTC=dt.timezone.utc

def get(url,limit=8000000,seconds=None):
    req=urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz-Live (public grid dashboard)'})
    with urllib.request.urlopen(req,timeout=40 if seconds is None else seconds) as r:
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

# Balancing authority regions from EIA-930 interchange, second half 2026.
REGIONS={'AECI': 'MIDW', 'AESO': 'CAN', 'AVA': 'NW', 'AVRN': 'NW', 'AZPS': 'SW', 'BANC': 'CAL', 'BCHA': 'CAN', 'BHBA': 'NW', 'BPAT': 'NW', 'CEN': 'MEX', 'CHPD': 'NW', 'CISO': 'CAL', 'CPLE': 'CAR', 'CPLW': 'CAR', 'DEAA': 'SW', 'DOPD': 'NW', 'DUK': 'CAR', 'EPE': 'SW', 'ERCO': 'TEX', 'FMPP': 'FLA', 'FPC': 'FLA', 'FPL': 'FLA', 'GCPD': 'NW', 'GRID': 'NW', 'GVL': 'FLA', 'GWA': 'NW', 'HQT': 'CAN', 'HST': 'FLA', 'IESO': 'CAN', 'IID': 'CAL', 'IPCO': 'NW', 'ISNE': 'NE', 'JEA': 'FLA', 'LDWP': 'CAL', 'LGEE': 'MIDW', 'MHEB': 'CAN', 'MISO': 'MIDW', 'NBSO': 'CAN', 'NEVP': 'NW', 'NWMT': 'NW', 'NYIS': 'NY', 'PACE': 'NW', 'PACW': 'NW', 'PGE': 'NW', 'PJM': 'MIDA', 'PNM': 'SW', 'PSCO': 'NW', 'PSEI': 'NW', 'SC': 'CAR', 'SCEG': 'CAR', 'SCL': 'NW', 'SEC': 'FLA', 'SEPA': 'SE', 'SIKE': 'MIDW', 'SOCO': 'SE', 'SPA': 'CENT', 'SPC': 'CAN', 'SRP': 'SW', 'SWPP': 'CENT', 'SWPW': 'NW', 'TAL': 'FLA', 'TEC': 'FLA', 'TEPC': 'SW', 'TIDC': 'CAL', 'TPWR': 'NW', 'TVA': 'TEN', 'WALC': 'SW', 'YAD': 'CAR'}
CANADA={'BCHA':'BC','MHEB':'MB','SPC':'SK','HQT':'QC','NBSO':'NB','AESO':'AB'}

def eia_api(key):
    from urllib.parse import urlencode
    # Request a few UTC hours per attempt. Reject truncated sets.
    for lag in (26,36,46,56,66,76,86,96,106):
        end=dt.datetime.now(UTC)-dt.timedelta(hours=lag)
        query=urlencode({'frequency':'hourly','data[0]':'value','api_key':key,'length':5000,
            'start':(end-dt.timedelta(hours=9)).strftime('%Y-%m-%dT%H'),'end':end.strftime('%Y-%m-%dT%H')})
        payload=json.loads(get('https://api.eia.gov/v2/electricity/rto/interchange-data/data/?'+query))['response']
        if int(payload['total'])!=len(payload['data']):continue
        samples=defaultdict(dict)
        for row in payload['data']:
            x,y=row['fromba'],row['toba']
            a,b=REGIONS.get(x),REGIONS.get(y)
            if a in (None,'CAN','MEX') or not b or a==b or row['value'] in ('',None):continue
            if b=='CAN':b=CANADA.get(y)
            if b=='MEX':b='MX'
            if not b:continue
            t=int(dt.datetime.strptime(row['period'],'%Y-%m-%dT%H').replace(tzinfo=UTC).timestamp())
            v=float(row['value'])
            if math.isfinite(v):samples[t].setdefault(tuple(sorted((x,y))),(a,b,v))
        if any(len(x)>=30 for x in samples.values()):return aggregate(samples)
    raise ValueError('incomplete EIA hours')

def ree():
    zone=ZoneInfo('Europe/Madrid')
    day=dt.datetime.now(zone).date()
    raw=get('https://demanda.ree.es/WSvisionaMovilesPeninsulaRest/resources/demandaGeneracionPeninsula?curva=DEMANDAAU&fecha='+day.isoformat()).decode().strip().rstrip(';')
    if not raw.startswith('null(') or not raw.endswith(')'):raise ValueError('REE wrapper')
    latest={}
    for row in json.loads(raw[5:-1])['valoresHorariosGeneracion']:
        stamp=row['ts']
        try:
            local=dt.datetime.strptime(stamp.replace('A','').replace('B',''),'%Y-%m-%d %H:%M')
        except ValueError:continue
        t=int(local.replace(tzinfo=zone,fold=int('B' in stamp)).timestamp())
        if not 0<=time.time()-t<14400:continue
        for suffix,other in [('Mar','ma'),('And','ad'),('Por','pt'),('Fra','fr')]:
            ex,im=row.get('exp'+suffix),row.get('imp'+suffix)
            if all(isinstance(v,(int,float)) and math.isfinite(v) for v in [ex,im]) and ex<=0<=im and t>latest.get(other,[0])[-1]:
                latest[other]=['es',other,-ex-im,t]
    return list(latest.values()),[]

def caucasus(require_license=False):
    end=int(time.time())
    d=json.loads(get(f'https://api.energy-charts.info/v2/cbpf?country=ge&start={end-28800}&end={end}'))
    if require_license and not re.fullmatch(r'CC BY 4[.]0(?:\s*\((?:https?://creativecommons.org/licenses/by/4[.]0/?|Energy-Charts[.]info)\))?',str(d.get('license','')).strip()):raise ValueError('license')
    if d['unit']!='GW' or d['country']!='ge':raise ValueError('unit or country')
    row=max((r for r in d['data'] if ts(r['timestamp'])<=end),key=lambda r:ts(r['timestamp']))
    return [[node,'GE',v*1000,ts(row['timestamp'])] for k,node in
        [('russia','RUW'),('armenia','AM'),('azerbaijan','AZ'),('turkey','tr')]
        if isinstance(v:=row['values'].get(k),(int,float)) and math.isfinite(v)],[]

def eastern():
    # SO UPS flowDiagramm IDs and directions per electricitymaps-contrib RU.
    pairs={764:('RUE','CN'),276:('RUS','MNG'),2394:('RUW','KZ'),344:('RUS','KZ'),
           139:('RUS','RUW'),752:('RUW','GE'),598:('AZ','RUW'),321:('BY','RUW')}
    hour=(dt.datetime.now(UTC)-dt.timedelta(hours=1)).replace(minute=0,second=0,microsecond=0)
    d=json.loads(get(hour.strftime('https://br.so-ups.ru/webapi/api/flowDiagramm/GetData?Date=%Y-%m-%d&Hour=%H')))
    rows=[[*pairs[r['Id']],r['NumValue'],int(hour.timestamp())] for r in d['Flows']
          if r.get('Id') in pairs and isinstance(r.get('NumValue'),(float,int)) and math.isfinite(r['NumValue'])]
    return (rows if any(r[2] for r in rows) else []),[]

def monitor():
    # The public Grid Monitor includes regional totals and imputed values.
    # Only use reported authority pairs, once per pair and UTC hour.
    today=dt.datetime.now(UTC)
    start=(today-dt.timedelta(days=2)).strftime('%m%d%Y')
    end=today.strftime('%m%d%Y')
    url=f'https://www.eia.gov/electricity/930-api/interchange/data?start={start}&end={end}&limit=25000'
    payload=json.loads(get(url,seconds=22))
    if len(payload['data'])!=int(payload['totalCount']):raise ValueError('partial EIA monitor')
    samples=defaultdict(dict)
    for row in payload['data']:
        x,y,v=row['RESPONDENT_ID'],row['TO_RESPONDENT_ID'],row['REPORTED_VAL']
        a,b=REGIONS.get(x),REGIONS.get(y)
        if b=='CAN':b=CANADA.get(y)
        if b=='MEX':b='MX'
        if a in (None,'CAN','MEX') or not b or a==b or v in ('',None):continue
        stamp=dt.datetime.strptime(row['TIMESTAMP_'],'%m/%d/%Y %H:%M:%S').replace(tzinfo=UTC)
        if stamp<=today and math.isfinite(float(v)):
            samples[int(stamp.timestamp())].setdefault(tuple(sorted((x,y))),(a,b,float(v)))
    return aggregate(samples)

def usa():
    now=dt.datetime.now(UTC)-dt.timedelta(days=3)
    suffix=str(now.year)+('_Jan_Jun' if now.month<7 else '_Jul_Dec')
    url='https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_INTERCHANGE_'+suffix+'.csv'
    data=get(url,180000000)
    if not data.endswith(b'\n'):raise ValueError('incomplete csv')
    return interchange_csv(data,time.time())

def interchange_csv(data,now):
    # Source hours refer to UTC end times. Newest hours may only include eastern BAs.
    times={}
    for hour in range(120):
        t=int(now//3600-hour)*3600
        stamp=dt.datetime.fromtimestamp(t,UTC)
        times[stamp.strftime('%m/%d/%Y %I:%M:%S %p').replace(' 0',' ')]=t
    samples=defaultdict(dict)
    for row in csv.reader(io.StringIO(data.decode('utf-8-sig'))):
        if len(row)!=9 or row[6] not in times or row[7]==row[8] or not row[4]:continue
        a,b=row[7:9]
        if b=='CAN':
            b={'BCHA':'BC','MHEB':'MB','SPC':'SK','HQT':'QC','NBSO':'NB','AESO':'AB'}.get(row[3])
            if not b:continue # IESO is covered at higher resolution
        if b=='MEX':b='MX'
        key=tuple(sorted((row[0],row[3])))
        v=float(row[4])
        if math.isfinite(v):samples[times[row[6]]].setdefault(key,(a,b,v))
    return aggregate(samples)

def aggregate(samples):
    required=max(30,math.ceil(.95*max(map(len,samples.values()),default=0)))
    t=max(t for t,x in samples.items() if len(x)>=required)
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
    base='https://data.elexon.co.uk/bmrs/api/v1/'
    query='?from='+(now-dt.timedelta(hours=3)).strftime(fmt)+'&to='+now.strftime(fmt)
    stats=[]
    try:
        rows=json.loads(get(base+'system/frequency'+query))['data']
        t,hz=max((ts(r['measurementTime']),r['frequency']) for r in rows if 45<r['frequency']<55)
        stats.append(['uk',t,None,None,hz])
    except Exception as exc:print('GB frequency',type(exc).__name__)
    try:
        gen=json.loads(get(base+'generation/outturn/summary'+query))
        stats.append(gb_generation(gen,time.time()))
    except Exception as exc:print('GB generation',type(exc).__name__)
    try:
        load=json.loads(get(base+'demand/outturn'+query))['data']
        t,mw=max((ts(r['startTime']),r['initialDemandOutturn']) for r in load if r.get('initialDemandOutturn') and ts(r['startTime'])+1800<=time.time())
        stats.append(['uk',t,None,mw,None])
    except Exception as exc:print('GB demand',type(exc).__name__)
    return [],stats

def gb_generation(rows,now):
    # Metered generation in Great Britain only. Interconnectors represent imports/exports.
    for row in sorted(rows,key=lambda x:x['startTime'],reverse=True):
        t=ts(row['startTime'])
        if t+1800>now:continue
        fuels={x['fuelType']:x['generation'] for x in row['data'] if not x['fuelType'].startswith('INT') and isinstance(x.get('generation'),(int,float)) and math.isfinite(x['generation'])}
        if {'NUCLEAR','CCGT','WIND','BIOMASS'}<=fuels.keys():
            return ['uk',t,sum(max(v,0) for v in fuels.values()),None,None]
    raise ValueError('incomplete GB generation')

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

def ons_hourly(raw,now):
    # ONS hourly average, interval starting in Brasilia local time.
    codes={'N':'BRN','NE':'BRNE','SE':'BRSE','S':'BRS'}
    hours=defaultdict(dict)
    for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';'):
        a=codes.get(r['id_subsistema_origem'])
        b=codes.get(r['id_subsistema_destino'])
        if not a or not b or a==b:continue
        try:
            t=int(dt.datetime.fromisoformat(r['din_instante']).replace(tzinfo=ZoneInfo('America/Sao_Paulo')).timestamp())
            mw=float(r['val_intercambiomwmed'].replace(',','.'))
        except (ValueError,AttributeError):continue
        if t+3600<=now and math.isfinite(mw):
            hours[t][tuple(sorted((a,b)))]=[a,b,mw,t]
    # Require all four reporting corridors in the same interval.
    for t in sorted(hours,reverse=True):
        if len(hours[t])==4:return list(hours[t].values()),[]
    raise ValueError('incomplete ONS interval')

def ons_open():
    now=time.time()
    year=dt.datetime.fromtimestamp(now,ZoneInfo('America/Sao_Paulo')).year
    for y in (year,year-1):
        try:
            return ons_hourly(get(f'https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/intercambio_nacional_ho/INTERCAMBIO_NACIONAL_{y}.csv'),now)
        except Exception:
            if y!=year or now-dt.datetime(year,1,1,tzinfo=UTC).timestamp()>6*86400:raise

def ge_open():
    return caucasus(require_license=True)

SMARD={'no':(4990,4988),'dk':(4880,4736),'se':(4886,4742),'nl':(4883,4739),'be':(4994,4992),'lu':(4882,4738),'fr':(4881,4737),'pl':(4885,4741),'cz':(4888,4744),'at':(4884,4740),'ch':(4887,4743)}
def smard():
    now=int(time.time())
    root='https://www.smard.de/app/chart_data/'
    weeks=json.loads(get(root+'4990/DE/index_quarterhour.json',seconds=8))['timestamps']
    def fetch_series(i):
        result={}
        for week in reversed(weeks[-2:]):
            if not now-8*86400<week/1000<=now:continue
            raw=json.loads(get(f'{root}{i}/DE/{i}_DE_quarterhour_{week}.json',seconds=9))
            for ms,value in raw['series']:
                if (isinstance(value,(int,float)) and math.isfinite(value) and ms%900000==0
                        and now-8*3600<ms//1000<=now-900):
                    result[ms//1000]=value
            if result or now-week/1000>28800:break
        return result
    def border(item):
        code,(i,j)=item
        try:
            a,b=fetch_series(i),fetch_series(j)
            t=max(a.keys()&b.keys())
            # MWh in the same completed quarter hour, positive towards DE.
            return [code,'de',round(4*(abs(a[t])-abs(b[t])),3),t]
        except urllib.error.HTTPError as exc:
            if exc.code==429:raise
        except (ValueError,TypeError,KeyError,OSError):pass
    with ThreadPoolExecutor(3) as pool:
        return [v for v in pool.map(border,SMARD.items()) if v],[]

# Physical exchanges and frequency. No scheduled transfers, no imputed zeros.
def real(v):
    return type(v) in (float,int) and math.isfinite(v)

def elia_lines():
    url='https://opendata.elia.be/api/explore/v2.1/catalog/datasets/ods160/records?limit=100&order_by=datetime%20desc'
    countries={'France':'fr','Germany':'de','Luxembourg':'lu','Netherlands':'nl','United Kingdom':'uk'}
    now=time.time()
    best={}
    for row in json.loads(get(url,seconds=12))['results']:
        code=countries.get(row.get('controlarea'))
        mw=row.get('physicalflowatborder')
        if not code or not real(mw) or row.get('resolutioncode')!='PT15M':continue
        t=ts(row['datetime'])
        if t%900==0 and now-8*3600<t<=now-900 and (code not in best or best[code][3]<t):
            best[code]=['be',code,mw,t]
    return list(best.values()),[]

def danish_lines():
    d=json.loads(get('https://api.energidataservice.dk/dataset/ElectricityProdex5MinRealtime?limit=24',seconds=12))
    if d.get('dataset')!='ElectricityProdex5MinRealtime':raise ValueError('dataset')
    now=time.time()
    samples=defaultdict(dict)
    for r in d['records']:
        t=int(dt.datetime.fromisoformat(r['Minutes5UTC'].removesuffix('Z')).replace(tzinfo=UTC).timestamp())
        if t%300==0 and now-8*3600<t<=now-300:samples[t][r['PriceArea']]=r
    edges=[]
    for name,code in [('Germany','de'),('Sweden','se'),('Netherlands','nl'),('Norway','no'),('GreatBritain','uk')]:
        # DK2 to Sweden already includes Bornholm. Great Belt is internal.
        for t in sorted(samples,reverse=True):
            values=[samples[t].get(k,{}).get('Exchange'+name) for k in (['DK1','DK2'] if code in ('se','de') else ['DK1'])]
            if all(map(real,values)):
                edges.append([code,'dk',round(sum(values),3),t])
                break
    return edges,[]

def hz_stats(code,rows,step):
    now=time.time()
    series=sorted({t:v for t,v in rows if t%step==0 and now-604800<t<=now-step and real(v) and 45<v<55}.items())
    if not series:return [],[]
    t,v=series[-1]
    return [],[[code,t,None,None,v,series]]

def estonian_frequency():
    d=json.loads(get('https://public-data.volton.energy/v1/grid-frequency/latest.json',seconds=12))
    m=d['meta']
    if (m.get('license',{}).get('name')!='CC-BY-4.0' or m.get('dataset')!='grid-frequency'
        or m.get('source')!='Elering' or m.get('resolution_minutes')!=5 or m.get('unit')!='Hz'):
        raise ValueError('license or schema')
    return hz_stats('ee',((ts(r['mtu_start']),r.get('frequency_hz')) for r in d['rows']),300)

def belgian_frequency():
    url='https://opendata.elia.be/api/explore/v2.1/catalog/datasets/ods057/exports/json?select=datetime%2Cactualfrequency&order_by=datetime%20desc&limit=8640'
    return hz_stats('be',((ts(r['datetime']),r.get('actualfrequency')) for r in json.loads(get(url,seconds=18))),10)

# Default deny. New sources need an explicit release decision and credit.
providers={'Elia':(elia_lines,8,900),'Energinet':(danish_lines,8,300),
           'Volton EE':(estonian_frequency,24,1800),'Elia Hz':(belgian_frequency,72,10800),
           'SMARD':(smard,8,900),'Energy-Charts GE':(ge_open,8,1800),'ONS Open Data':(ons_open,120,21600),
           'IESO':(ontario,8,0),'EIA-930':(usa,120,3600)}

def newest(data):
    return max([0]+[r[3] for r in data[0]]+[r[1] for r in data[1]])

def publish():
    cache=Path('web-cache');cache.mkdir(exist_ok=True)
    out=Path('_site/globe');out.mkdir(parents=True,exist_ok=True)
    def single(item):
        name,(fn,ttl,delay)=item;f=cache/('flow-'+name+'.json')
        api=os.getenv('EIA_API_KEY','').strip() if name=='EIA-930' else None
        state='cache'
        if not f.exists() or time.time()-f.stat().st_mtime>delay:
            try:
                state='ok'
                if name=='EIA-930':
                    try:
                        edges,stats=monitor()
                        state='Monitor'
                    except Exception as exc:
                        print('::warning::EIA monitor unavailable',type(exc).__name__,getattr(exc,'code',''))
                        try:
                            if not api:raise ValueError('no API key')
                            edges,stats=eia_api(api)
                            state='API'
                        except Exception as exc:
                            print('::warning::EIA API unavailable',type(exc).__name__,getattr(exc,'code',''))
                            if f.exists() and time.time()-f.stat().st_mtime<21600:
                                edges,stats=json.loads(f.read_text())
                                state='API → cache'
                            else:
                                edges,stats=fn()
                                state='API → CSV'
                else:edges,stats=fn()
                if not edges and not stats:raise ValueError('empty')
                if state!='API → cache' and newest([edges,stats])>=newest(json.loads(f.read_text()) if f.exists() else [[],[]]):
                    f.write_text(json.dumps([edges,stats],allow_nan=False))
                else:state='cache' if state!='API → cache' else state
            except Exception as e:
                state='error'
                print('::warning::',name,type(e).__name__,getattr(e,'code',''))
        if name=='EIA-930' and not f.exists():
            state='archive'
            f=Path(__file__).with_name('eia_20261219.json')
            print('::warning::EIA-930 archived readings only')
        edges,stats=json.loads(f.read_text()) if f.exists() else ([],[])
        edges=[e for e in edges if 0<=time.time()-e[3]<ttl*3600 and math.isfinite(e[2])]
        stats=[s for s in stats if 0<=time.time()-s[1]<ttl*3600]
        print('flows',name,len(edges),len(stats))
        return name,[ttl,edges,stats,state]
    with ThreadPoolExecutor(6) as pool:db=dict(pool.map(single,providers.items()))
    (out/'global.json').write_text(json.dumps(db,allow_nan=False))
if __name__=='__main__':publish()
