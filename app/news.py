import os,re,json,time,tempfile,html,datetime as dt,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
berlin=ZoneInfo('Europe/Berlin')
bn='https://www.bundesnetzagentur.de/SiteGlobals/Functions/RSSFeed/DE/RSSNewsfeed/RSSNewsfeed_'
feeds={'pv':('pv magazine','https://www.pv-magazine.de/feed/'),'solar':('Solarserver','https://www.solarserver.de/feed/'),'bk2':('Balkon.Solar','https://balkon.solar/feed/'),'ere':('Erneuerbare Energien','https://www.erneuerbareenergien.de/rss_feed/ere-rss-feed-meldungen'),'press':('Bundesnetzagentur',bn+'Pressemitteilungen.xml?nn=693926'),'gb':('BNetzA · Beschlusskammer',bn+'GrosseBeschlusskammer.xml')}
rules={'Steckersolar':r'balkon|stecker[\s-]?(solar|pv|fertig)|mini[ -]?(pv|solar)|plug.in solar','Recht & Politik':r'gesetz|verordnung|richtlinie|\beeg|\benwg|bundestag|bundesrat|urteil|beschluss|beschließ|beschloss|novell|pflicht|rechtlich|reform|gesetzgeber|norm\b|\bvde\b|förder|genehmig|konsultation|festlegung|regulier|entwurf|netzpake|bundesregierung|gericht|verbot|regelung|ministerium|subvention|ausschreibung|beihilfe','Stromnetz':r'stromnetz|verteilnetz|übertragungsnetz|netz(entgelt|betreiber|anschluss|stabil|ausbau|paket|kapazität|kosten|entwicklung|dienlich|engpass|regel|planung|reserve|zugang)|stromausfall|blackout|redispatch|smart.meter|stromleitung|stromtrasse|umspann|regelenergie|einspeis|netzfrequenz|abregel|stromversorgung','Photovoltaik':r'solar|photovolta|fotovolta|\bpv\b|wechselrichter|sonnenstrom','Speicher':r'speicher|batterie|akku','Strommarkt':r'strompreis|energiepreis|strommarkt|stromhandel|börsenpreis|strombörse|stromtarif|stromkosten|marktwert|stromsteuer|stromvertrag|stromanbieter'}
def clean(s):return ' '.join(html.unescape(re.sub('<[^>]*>',' ',s or '')).split())
def parse(k,body,now):
 if len(body)>4000000 or b'<!DOCTYPE' in body.upper():raise ValueError('Unzulässiges Format')
 root=ET.fromstring(body)
 if root.find('channel') is None:raise ValueError('Kein RSS-Kanal')
 out=[]
 for el in root.findall('channel/item')[:100]:
  try:
   title=clean(el.findtext('title'))[:300]
   src=feeds[k][1]
   link=(el.findtext('link') or '').strip()
   if not title or not link or '\\' in link:continue
   u=urllib.parse.urlsplit(urllib.parse.urljoin(src,link))
   if u.scheme not in ('http','https') or u.netloc.lower().removeprefix('www.')!=urllib.parse.urlsplit(src).hostname.removeprefix('www.'):continue
   url=u._replace(scheme='https',fragment='').geturl()
   date=el.findtext('pubDate','').strip()
   if date:
    t=parsedate_to_datetime(date.replace(' CEST',' +0200').replace(' CET',' +0100'))
    if not t.tzinfo:t=t.replace(tzinfo=berlin)
   elif k=='press':
    m=re.search(r'/(20\d{6})(?:_|-|\.)',u.path)
    if not m:continue
    t=dt.datetime.strptime(m[1],'%Y%m%d').replace(tzinfo=berlin)
   else:continue
   ts=int(t.timestamp())
   if not now-90*86400<ts<=now+120:continue
   text=(title+' '+clean(el.findtext('description'))[:300]).lower()
   if k=='press' and not re.search('strom|elektriz|energie|solar|windkraft|windenergie|speicher|photovolta|netzentgelt|redispatch|offshore|wasserstoff|einspeis|netzausbau',text):continue
   tags=[n for n,r in rules.items() if re.search(r,title.lower() if n=='Recht & Politik' else text)]
   if k=='bk2' and 'Steckersolar' not in tags:tags.insert(0,'Steckersolar')
   if k=='gb' and 'Recht & Politik' not in tags:tags.append('Recht & Politik')
   if not tags:tags=['Energiewende']
   if k in ('press','gb'):tags.append('Behörden')
   out.append(dict(t=ts,title=title,url=url,k=k,tags=tags))
  except (ValueError,TypeError,OverflowError):continue
 return out
def fetch(k):
 req=urllib.request.Request(feeds[k][1],headers={'User-Agent':'TTN-Stromnetz-HA (private RSS reader)','Accept':'application/rss+xml, application/xml, text/xml, */*'})
 with urllib.request.urlopen(req,timeout=12) as res:return res.read(4000001)
def run():
 p=Path('nachrichten.json')
 try:old=json.loads(p.read_text())
 except (OSError,ValueError):old={}
 now=int(time.time())
 items={x['url']:x for x in old.get('items',[]) if x['k'] in feeds and x['t']>now-90*86400}
 status={}
 def read(k):
  try:return k,parse(k,fetch(k),now)
  except Exception as e:print(k,str(e)[:120],flush=True);return k,None
 with ThreadPoolExecutor(3) as pool:
  for k,rows in pool.map(read,feeds):
   status[k]=dict(name=feeds[k][0],ok=rows is not None,last=now if rows is not None else old.get('sources',{}).get(k,{}).get('last',0))
   for x in rows or []:items[x['url']]=x
 seen=set();rows=[];counts={}
 for x in sorted(items.values(),key=lambda x:-x['t']):
  key=re.sub(r'\W','',x['title'].casefold())
  if key in seen or counts.get(x['k'],0)>=60:continue
  rows.append(x);seen.add(key);counts[x['k']]=counts.get(x['k'],0)+1
 with tempfile.NamedTemporaryFile('w',dir='.',delete=False) as tmp:
  json.dump(dict(at=now,items=rows,sources=status),tmp,ensure_ascii=False)
 os.chmod(tmp.name,0o644);os.replace(tmp.name,p)
 print(len(rows),'Meldungen,',sum(x['ok'] for x in status.values()),'von',len(feeds),'Feeds erreichbar')
if __name__=='__main__':run()
