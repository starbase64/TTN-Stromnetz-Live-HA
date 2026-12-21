"""Publish short-lived DWD and Sensor.Community station layers independently."""
import datetime as dt
import gzip
import json

import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DWD='https://opendata.dwd.de/weather/weather_reports/synoptic/germany/geojson/'
COMMUNITY='https://data.sensor.community/airrohr/v1/filter/type=BME280,DHT22,SHT31'
CACHE=Path('web-cache/earth')
OUT=Path('_site/globe')

def fetch(url,limit=16000000):
    with urllib.request.urlopen(url,timeout=22) as r:
        data=r.read(limit+1)
        if len(data)>limit:raise ValueError('Station feed too large')
        return data

def valid(n,lo,hi):
    return n if isinstance(n,(float,int)) and lo<=n<=hi else None

def synop(file):
    try:
        rows=json.loads(gzip.decompress(fetch(DWD+file,3000000)))['features']
    except Exception as exc:
        print('DWD SYNOP',str(exc)[:100])
        return []
    result=[]
    for row in rows:
        try:
            fields={}
            for item in row['properties'].values():
                if isinstance(item,dict) and item.get('value') is not None:
                    fields.setdefault(item['shortname'],item['value'])
            x,y,*height=row['geometry']['coordinates']
            if not (4<x<17 and 46<y<56):continue
            k=fields['wigosLocalIdentifierCharacter'].strip()
            name=fields['stationOrSiteName'].strip().replace('Luedenscheid','Lüdenscheid')
            if not k or not name:continue
            t=int(dt.datetime(*(fields[key] for key in ['year','month','day','hour','minute']),tzinfo=dt.timezone.utc).timestamp())
            def reading(key,scale=1,offset=0):
                value=fields.get(key)
                if value is not None:return round(value*scale+offset,1)
            temp=valid(reading('airTemperature',1,-273.15),-60,55)
            if temp is None:continue
            result.append([name,x,y,'DWD '+k,t,temp,valid(fields.get('windDirection'),0,360),
                valid(reading('windSpeed',3.6),0,400),valid(reading('maximumWindGustSpeed',3.6),0,400),
                valid(reading('dewpointTemperature',1,-273.15),-80,55),valid(reading('pressureReducedToMeanSeaLevel',.01),850,1100),
                valid(reading('horizontalVisibility',.001),0,300),height[0] if height else None,None,
                valid(reading('relativeHumidity'),0,100),'DWD'])
        except (ValueError,TypeError,KeyError,AttributeError):continue
    return result

def dwd():
    index=fetch(DWD,2000000).decode()
    names=re.findall(r'href="(Z__C_EDZW_(\d{14})_[A-Za-z0-9_%.-]+\.geojson\.gz)"',index)
    latest=[name for name,stamp in names if -300<time.time()-dt.datetime.strptime(stamp,'%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc).timestamp()<4000]
    with ThreadPoolExecutor(3) as pool:
        for records in pool.map(synop,latest[-9:]):yield from records

def community():
    for item in json.loads(fetch(COMMUNITY)):
        try:
            loc=item['location']
            if loc.get('indoor')!=0:continue
            x,y=round(float(loc['longitude']),2),round(float(loc['latitude']),2)
            if not(-180<=x<=180 and -90<=y<=90) or (x==0 and y==0):continue
            t=int(dt.datetime.fromisoformat(item['timestamp']).replace(tzinfo=dt.timezone.utc).timestamp())
            data={v['value_type']:v['value'] for v in item['sensordatavalues']}
            def reading(key,low,high,scale=1):
                try:return valid(round(float(data[key])*scale,1),low,high)
                except (KeyError,ValueError,TypeError):return None
            temp=reading('temperature',-65,55)
            if temp is None:continue
            k='SC '+str(int(loc['id']))
            yield [k,x,y,k,t,temp,None,None,None,None,reading('pressure',400,1100,.01),
                   None,None,None,reading('humidity',0,100),'Sensor.Community']
        except (ValueError,TypeError,KeyError):continue

def publish(key,feed,age):
    path=CACHE/(key+'.json')
    stations={}
    def merge(rows):
        for row in rows:
            if not -180<=time.time()-row[4]<age:continue
            old=stations.get(row[3])
            if not old or (row[4],sum(x is not None for x in row))>(old[4],sum(x is not None for x in old)):
                stations[row[3]]=row
    try:
        if path.exists():merge(json.loads(path.read_text()))
        merge(feed())
    except Exception as exc:print(key,'unavailable',str(exc)[:120])
    print(key,len(stations))
    payload=json.dumps(list(stations.values()),ensure_ascii=False,allow_nan=False,separators=(',',':'))
    path.write_text(payload)
    (OUT/path.name).write_text(payload)

def build():
    for folder in (CACHE,OUT):folder.mkdir(parents=True,exist_ok=True)
    publish('dwd',dwd,5400)
    publish('community',community,3600)

if __name__=='__main__':build()
