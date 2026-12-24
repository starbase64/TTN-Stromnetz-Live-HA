"""Public geodata. Preserve source-specific attribution and separate ODbL peak tiles."""
import csv, gzip, io, json, math, os, re, shutil, time, urllib.request, zipfile, zlib
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree as ET

cache=Path('web-cache/geology-v1')
site=Path('_site/globe/geo')
cache.mkdir(parents=True,exist_ok=True)
site.mkdir(parents=True,exist_ok=True)
urls={
 'month':'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson',
 'weekly':'https://volcano.si.edu/news/WeeklyVolcanoRSS.xml',
 'v5':'https://webservices.volcano.si.edu/geoserver/GVP-VOTW/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=GVP-VOTW:Smithsonian_VOTW_Holocene_Volcanoes&outputFormat=application/json',
 'plate':'https://raw.githubusercontent.com/fraxen/tectonicplates/master/GeoJSON/PB2002_steps.json',
 'fault':'https://raw.githubusercontent.com/GEMScienceTools/gem-global-active-faults/master/geojson/gem_active_faults.geojson',
 'top':'https://codeload.github.com/Levan2002/toposcope/zip/refs/heads/main'}
def read(k,ttl):
 p=cache/k
 if not p.exists() or time.time()-p.stat().st_mtime>ttl:
  try:
   if os.getenv('GEO_TEST_DIR'): raw=(Path(os.environ['GEO_TEST_DIR'])/k).read_bytes()
   else:
    with urllib.request.urlopen(urllib.request.Request(urls[k],headers={'User-Agent':'TTN-Stromnetz-Live/4.35 (+https://github.com/starbase64/TTN-Stromnetz-Live-HA)'}),timeout=45) as r:raw=r.read(65000000)
   if k=='weekly':
    if b'<!DOCTYPE' in raw.upper() or not ET.fromstring(raw).findall('.//item'):raise ValueError(k)
   elif k=='top':
    if len(zipfile.ZipFile(io.BytesIO(raw)).namelist())<500:raise ValueError(k)
   elif len(json.loads(raw)['features'])<500:raise ValueError(k)
   p.write_bytes(raw)
  except Exception as e:print('::warning::Geology',k,str(e)[:100])
 return p.read_bytes()
def save(name,rows):
 print(name,len(rows)) if not name.startswith('p/') else None
 target=site/(name+'.json')
 target.parent.mkdir(exist_ok=True)
 target.write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'),allow_nan=False))
def plates():
 out=[]
 for row in json.loads(read('plate',2592000))['features']:
  a=row['properties']
  out.append([a['STEPCLASS'],a['PLATEBOUND'],a['VELOCITYLE'],a['VELOCITYAZ'],a['STARTLONG'],a['STARTLAT'],a['FINALLONG'],a['FINALLAT']])
 save('plates',out)
def faults():
 rows=[]
 for row in json.loads(read('fault',2592000))['features']:
  a=row['properties'];points=row['geometry']['coordinates']
  rows.append([a.get('name') or a.get('catalog_id'),a.get('slip_type'),[round(v,5) for pt in points for v in pt[:2]]])
 (site/'faults.gz').write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode()+b'\n',compresslevel=5))
def volcano():
 rows=[]
 for row in json.loads(read('v5',604800))['features']:
  a=row['properties']
  rows.append([a[k] for k in ('Longitude','Latitude','Volcano_Name','Volcano_Number','Elevation','Country','Primary_Volcano_Type','Last_Eruption_Year')])
 save('volcano',rows)
def quakes():
 feed=json.loads(read('month',300));rows=[]
 for f in feed['features']:
  a=f['properties']
  if a['type']!='earthquake' or a['mag'] is None:continue
  x,y,z=f['geometry']['coordinates']
  rows.append([x,y,a['place'],round(a['mag'],2),round(z,1),a['time']//1000,f['id'],a['magType']])
 rows.sort(key=lambda r:r[5],reverse=True)
 save('quakes',rows)
 save('recent',[r for r in rows if r[5]>=feed['metadata']['generated']//1000-90000])
 save('strong',[r for r in rows if r[3]>=5 and r[5]>=feed['metadata']['generated']//1000-259200])
def weekly():
 root=ET.fromstring(read('weekly',7200))
 rows=[]
 for item in root.findall('.//item'):
  num=re.search(r'vn_(\d+)',item.findtext('guid',''))
  if not num:continue
  title=item.findtext('title','')
  status=title.split(' - ')[-1]
  date=int(parsedate_to_datetime(item.findtext('pubDate') or root.findtext('channel/pubDate')).timestamp())
  y,x=map(float,item.findtext('{http://www.georss.org/georss}point').split())
  rows.append([x,y,title.split(' (')[0],int(num[1]),date,status])
 save('weekly',rows)
def peaks():
 archive=zipfile.ZipFile(io.BytesIO(read('top',2592000)))
 groups=[];count=0
 for n in archive.namelist():
  m=re.search(r'/p_(\d+)_(\d+).tsv.z$',n)
  if not m:continue
  a,b=map(int,m.groups());rows=[]
  for line in zlib.decompress(archive.read(n),-15).decode().splitlines()[1:]:
   r=line.split('\t')
   if len(r)<5 or not r[3]:continue
   try:h=float(r[3])
   except ValueError:continue
   if not -430<h<=8849:continue
   names=dict(k.split('=',1) for k in r[5].split('|') if '=' in k)
   name=names.get('en') or r[4]
   if h>=8000 and name not in ("Mount Everest","K2","Kangchenjunga","Lhotse","Mount Makalu","Cho Oyu","Dhaulagiri","Manaslu","Nanga Parbat","Annapurna I","Gasherbrum I","Broad Peak","Gasherbrum II","Shishapangma"):continue
   rows.append([float(r[2]),float(r[1]),name,round(h,1),names.get('de') if names.get('de')!=name else None])
  if not rows:continue
  rows.sort(key=lambda r:-r[3]);count+=len(rows)
  groups.append([a,b,len(rows),rows[:5]])
  if len(rows)>5:save('p/'+str(a)+'_'+str(b),rows[5:])
 save('peaks',sorted(groups,key=lambda g:-g[3][0][3]))
 print('Named summits with elevation',count)
def run(fn):
 try:fn()
 except Exception as e:print('::warning::',fn.__name__,repr(e)[:120])
if __name__=='__main__':
 with ThreadPoolExecutor(6) as pool:list(pool.map(run,[quakes,weekly,volcano,plates,faults,peaks]))
 for f in ['quakes.json','weekly.json','volcano.json','plates.json','faults.gz','peaks.json']:
  if not (site/f).exists():raise RuntimeError('Missing '+f)
