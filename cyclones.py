"""Publish NOAA IBTrACS by first observed year, plus open NASA EONET tracks."""
import csv,json,sys,datetime as dt,urllib.request as url,shutil,time
from pathlib import Path
out=Path('_site/atlas-data/solar')
cache=Path('web-cache/cyclones')
cache.mkdir(parents=True,exist_ok=True)
out.mkdir(parents=True,exist_ok=True)
def write(p,x):
 t=p.with_suffix('.tmp')
 t.write_text(json.dumps(x,separators=(',',':')))
 t.replace(p)
def archive(f):
 groups={}
 for r in csv.reader(f):
  if len(r)<25 or not r[0][:4].isdigit() or r[13].strip().lower() in ('spur','provisional_spur'):continue
  try:
   y=r[0][:4]
   a,b=float(r[9]),float(r[8])
   if not(-180<=a<=360 and abs(b)<=90):continue
   v=int(r[10].strip() or r[23].strip() or 0)
   p=int(r[11].strip() or r[24].strip() or 0)
   t=int(dt.datetime.fromisoformat(r[6]).replace(tzinfo=dt.timezone.utc).timestamp())
  except ValueError:continue
  groups.setdefault(y,{}).setdefault(r[0],[r[5].strip(),r[3],r[0],[]])[3].append([t,a if a<=180 else a-360,b,v or None,p or None])
 assert len(groups)>150
 for y,d in groups.items():
  write(cache/('storms'+y+'.json'),list(d.values()))
 write(cache/'seasons.json',sorted(groups,reverse=True))
 print(len(groups),min(groups),max(groups),sum(map(len,groups.values())))
def active(f):
 storms=[]
 for e in json.load(f)['events']:
  if not any(w in e['title'].lower() for w in ('storm','cyclone','hurricane','typhoon','depression')):continue
  pts=[]
  for g in e['geometry']:
   if g['type']!='Point':continue
   x,y=g['coordinates']
   t=int(dt.datetime.fromisoformat(g['date'].replace('Z','+00:00')).timestamp())
   pts.append([t,x,y,g.get('magnitudeValue') if g.get('magnitudeUnit')=='kts' else None,None])
  if pts and max(z[0] for z in pts)>time.time()-36*3600:storms.append([e['title'],'',e['id'],sorted(pts)])
 write(cache/'stormsactive.json',[int(time.time()),storms])
if __name__=='__main__':
 local=len(sys.argv)>1
 try:
  with open(sys.argv[1]+'/eonet') if local else url.urlopen('https://eonet.gsfc.nasa.gov/api/v3/events?category=severeStorms&status=open',timeout=18) as f:active(f)
 except Exception as e:print('::warning::EONET',e)
 try:
  idx=cache/'seasons.json'
  if local or not idx.exists() or time.time()-idx.stat().st_mtime>86400:
   import io
   with open(sys.argv[1]+'/ALL','rb') if local else url.urlopen('https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.ALL.list.v04r01.csv',timeout=45) as f:archive(io.TextIOWrapper(f,encoding='utf-8'))
 except Exception as e:print('::warning::IBTrACS',e)
 for path in cache.glob('*.json'):shutil.copy(path,out)
