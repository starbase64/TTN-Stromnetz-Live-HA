"""Small rolling list of dated weather headlines and direct source URLs."""
import datetime as dt
import html,json,re,time,urllib.request,xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path

cache=Path('web-cache/weather-news.json')
public=Path('_site/globe/weather-news.json')
now=int(time.time())
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TTN-Stromnetz-Live/4.14'}),timeout=14) as r:
        raw=r.read(4000001)
        if len(raw)>4000000:raise ValueError('Feed too large')
        return raw.decode('utf-8-sig')

def wetter():
    page=fetch('https://www.wetter.com/news/unwetter/')
    pattern=r'<a [^>]*href="(https://www\.wetter\.com/news/[\w-]+_aid_[a-f0-9]+\.html)"[^>]*aria-label="([^"]+)"[^>]*>[^<]{0,100}<time [^>]*datetime="([^"]+)"'
    for url,title,date in re.findall(pattern,page):
        yield dict(t=int(dt.datetime.fromisoformat(date).timestamp()),title=html.unescape(title),source='wetter.com',url=url)

def ard(term):
    data=json.loads(fetch('https://www.tagesschau.de/api2u/search?searchText='+term))
    for item in data['searchResults']:
        title=item.get('title','')
        url=item.get('shareURL','')
        if not re.match('https://www.tagesschau.de/',url) or not re.search(r'tornado|starkregen|unwetter|hochwasser|überschwemm|sturzflut|hurrikan|orkan|hagelsturm|taifun|zyklon|hitze(welle|rekord)|schneesturm',title,re.I):continue
        if re.search('Newsticker|Jahre nach|Livestream',title,re.I):continue
        yield dict(t=int(dt.datetime.fromisoformat(item['date']).timestamp()),title=html.unescape(title),source='tagesschau',url=url)

def gdacs():
    names={c['id']:c for c in json.loads(Path('_site/globe/atlas.json').read_text())}
    xml=fetch('https://www.gdacs.org/xml/rss.xml')
    if '<!DOCTYPE' in xml.upper():return
    for item in ET.fromstring(xml).findall('channel/item'):
        def field(k):return item.findtext('{http://www.gdacs.org}'+k,'')
        kind=field('eventtype')
        if kind not in ('FL','TC'):continue
        ts=int(parsedate_to_datetime(item.findtext('pubDate')).timestamp())
        iso=field('iso3').strip()
        country=names.get(iso)
        url=item.findtext('link','').replace('http://www.gdacs.org/','https://www.gdacs.org/')
        if not country or not url.startswith('https://www.gdacs.org/report.aspx?'):continue
        de,en=('Überschwemmungen','Flooding') if kind=='FL' else ('Tropischer Wirbelsturm','Tropical cyclone')
        yield dict(t=ts,title=de+' · '+country['n'],en=en+' · '+country['e'],source='GDACS',url=url)

def collect(fn):
    try:return list(fn())
    except Exception as e:print('Weather news',str(e)[:100]);return []

def save(items):
    for r in items:
        if r.get("en"):r["en"]=r["en"].replace("Storm roll over Europe","Storms sweep across Europe").replace("meteorological snow","metres of snow")
    text=json.dumps(items,ensure_ascii=False)
    cache.write_text(text)
    public.write_text(text)

def build():
    old=json.loads(cache.read_text()) if cache.exists() else []
    rows={r['url']:r for r in old}
    with ThreadPoolExecutor(5) as pool:
        for batch in pool.map(collect,[wetter,gdacs,lambda:ard('Tornado'),lambda:ard('Unwetter'),lambda:ard('Starkregen')]):
            for row in batch:
                prev=rows.get(row['url'],{})
                if prev.get('title')==row['title'] and prev.get('en'):row.setdefault('en',prev['en'])
                rows[row['url']]=row
    selected=[]
    for row in sorted(rows.values(),key=lambda r:-r['t']):
        if not now-7*86400<row['t']<=now+120 or not 5<len(row['title'])<=240:continue
        if any(r['title']==row['title'] for r in selected):continue
        selected.append(row)
    save(selected[:20])
    print('Weather news',len(selected[:20]))
if __name__=='__main__':build()
