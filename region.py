"""Public Pages data builder: simplified BKG boundaries and aggregated active MaStR units."""
import os,sys,glob,zipfile,json,re,datetime,collections,xml.etree.ElementTree as ET,itertools,subprocess
from pathlib import Path
from osgeo import ogr,osr
ogr.UseExceptions()
out=Path('bundesgebiet');out.mkdir(exist_ok=True)
def write(key,rows):
 (out/(key+'.json')).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'),allow_nan=False))

def mapdata():
 geo=osr.SpatialReference();geo.ImportFromEPSG(4326);geo.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 items={}
 for level,dist in [('LAN',450),('KRS',200),('GEM',65)]:
  dataset=ogr.Open(glob.glob('vg*/VG250_'+level+'.shp')[0]);layer=dataset.GetLayer()
  transform=osr.CoordinateTransformation(layer.GetSpatialRef(),geo)
  for rec in layer:
   if rec['GF']!=4:continue
   code=rec['AGS']
   if not code:continue
   g=rec.GetGeometryRef().SimplifyPreserveTopology(dist)
   g.Transform(transform)
   parts=[g] if g.GetGeometryName()=='POLYGON' else list(g)
   parts=[p for p in parts if p.GetArea()>0]
   mid=max(parts,key=lambda p:p.GetArea()).PointOnSurface()
   path=''
   for poly in parts:
    for ring in poly:
     path+='M'+' '.join(str(round(x*6400))+','+str(-round(y*10000)) for x,y,*_ in ring.GetPoints()[:-1])+'Z'
   west,east,south,north=g.GetEnvelope()
   items[code]=dict(id=code,n=rec['GEN'],kind=rec['BEZ'],x=round(mid.GetX(),5),y=round(mid.GetY(),5),box=[round(west*6400),-round(north*10000),round(east*6400),-round(south*10000)],d=path)
 print('Boundaries',collections.Counter(map(len,items)),flush=True)
 assert sum(len(c)==2 for c in items)==16 and sum(len(c)==8 for c in items)>10500
 return items

def nrw(items):
 z=zipfile.ZipFile('nrw.xlsx')
 strings=[''.join(r.itertext())for r in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 for _,r in ET.iterparse(z.open('xl/worksheets/sheet2.xml')):
  if not r.tag.endswith('}row'):continue
  row=[strings[int(c.findtext('{*}v'))] if c.get('t')=='s' else c.findtext('{*}v')for c in r];r.clear()
  if not row or not str(row[0]).isdigit():continue
  if row[0]!='2024':continue
  if row[5] not in items:continue
  for code in (row[5],row[5][:5],'05'):
   cell=items[code].setdefault('energy',[0]*4)
   for i,x in enumerate(row[6:10]):cell[i]+=float(x)
 assert items['05382060']['energy'][0]==203

def field(row,tag):
 start=row.find('<'+tag+'>')
 if start<0:return ''
 start+=len(tag)+2
 return row[start:row.index('<',start)]

def rows(z,f,kind):
 import io
 sep='</Einheit'+kind+'>'
 with io.TextIOWrapper(z.open(f),encoding='utf-16') as stream:
  last=''
  while chunk:=stream.read(1024*1024):
   lines=(last+chunk).split(sep);last=lines.pop()
   for row in lines:
    if '<EinheitBetriebsstatus>35</EinheitBetriebsstatus>' in row:yield row

def load(items):
 z=zipfile.ZipFile('mastr.zip')
 pins=collections.defaultdict(list);totals=collections.Counter();missing=collections.Counter()
 for f in sorted(z.namelist()):
  m=re.fullmatch(r'Einheiten(Solar|Wind|StromSpeicher|Wasser|Biomasse|Verbrennung|GeothermieGrubengasDruckentspannung)(?:_\d+)?\.xml',f)
  if not m:continue
  if 'SAMPLE' in os.environ and f not in ('EinheitenBiomasse.xml','EinheitenSolar_1.xml','EinheitenWind.xml'):continue
  kind=m[1]
  print(f,flush=True)
  for row in rows(z,f,kind):
   c=field(row,'Gemeindeschluessel')
   if not c or len(c)!=8:missing[kind]+=1;continue
   if kind=='Solar':
    k='plug' if '<SolaranlagenKategorie>3176<' in row or '<ArtDerSolaranlage>2961<' in row else 'ground' if '<ArtDerSolaranlage>852<' in row else 'pv'
   elif kind=='StromSpeicher':k={'524':'bat','1537':'pump'}.get(field(row,'Technologie'),'storage')
   elif kind=='Verbrennung':k={'2407':'coal','2408':'coal','2410':'gas'}.get(field(row,'Energietraeger'),'fuel')
   else:k={'Wind':'wind','Wasser':'hydro','Biomasse':'bio'}.get(kind,'other')
   power=round(float(field(row,'Bruttoleistung') or '0')*1000)
   if c not in items:missing[kind]+=1
   for code in [c,c[:5],c[:2]]:
    if code not in items:continue
    values=items[code].setdefault('a',{}).setdefault(k,[0,0]);values[0]+=1;values[1]+=power
   totals[k]+=1
   if power<1000000 or c not in items:continue
   x=float(field(row,'Laengengrad') or 0);y=float(field(row,'Breitengrad') or 0)
   ident=field(row,'EinheitMastrNummer')
   if 5<x<16 and 46<y<56 and re.fullmatch('SEE[0-9]+',ident):
    pins[c].append([k,power,round(x,5),round(y,5),ident,field(row,'Inbetriebnahmedatum')[:10]])
 print(totals,missing,flush=True)
 if 'SAMPLE' not in os.environ:assert totals['wind']>20000 and totals['bat']>1000000 and totals['plug']>400000 and totals['pv']>2000000
 for c,ps in pins.items():write('p'+c,sorted(ps,key=lambda p:-p[1]));items[c]['pins']=len(ps)

items=mapdata()
nrw(items)
load(items)
groups=collections.defaultdict(list)
for c,item in sorted(items.items()):
 groups[{2:'de',5:c[:2],8:c[:5]}[len(c)]].append(item)
for c,rows_ in groups.items():write(c,rows_)
write('index',dict(date=os.getenv('STAMP','2026-12-20'),places=[[c,x['n']] for c,x in items.items()]))
print(len(groups),len(items),flush=True)
