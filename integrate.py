"""Embed shared regional controls into the six-file HA release."""
from pathlib import Path
import re
root=Path(__file__).parent

def buttons(html):
    pos=html.index('<button type="button" id="themeSwitch"')
    end=html.index('</button>',pos)+9
    control='<button type="button" id="refreshData" title="Daten aktualisieren" aria-label="Daten aktualisieren"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 10a8.3 8.3 0 1 0-.8 6M20 4v6h-6"/></svg></button>'
    return html[:pos]+'<div class="webActions">'+html[pos:end]+control+'</div>'+html[end:]

def embed(page,web=False):
    s=page.read_text().replace('>4.13</small>','>4.14</small>').replace('>4.14</small>','>4.14.1</small>').replace('>4.14.1</small>','>4.15.0</small>').replace('>4.15.0</small>','>4.16.0</small>').replace('>4.16.0</small>','>4.17.0</small>').replace('>4.17.0</small>','>4.17.1</small>').replace('>4.17.1</small>','>4.18.0</small>').replace('>4.18.0</small>','>4.19.0</small>').replace('>4.19.0</small>','>4.20.0</small>').replace('>4.20.0</small>','>4.21.0</small>').replace('>4.21.0</small>','>4.22.0</small>').replace('>4.22.0</small>','>4.23.0</small>').replace('>4.23.0</small>','>4.24.0</small>').replace('>4.24.0</small>','>4.25.0</small>').replace('>4.25.0</small>','>4.26.0</small>').replace('>4.26.0</small>','>4.26.1</small>').replace('>4.26.1</small>','>4.27.0</small>')
    s=s.replace('>4.27.0</small>','>4.28.0</small>').replace('>Wetter</button>','>Weltkarte</button>').replace('Stromnetz · Wetter','Stromnetz · Weltkarte')
    s=re.sub(r'<!-- tools:begin -->.*?<!-- tools:end -->\n','',s,flags=re.S)
    if 'id="refreshData"' not in s:s=buttons(s)
    if page.stem=='europa':
        import json
        from app import eu
        points={n:[float(y),float(x)] for _,n,y,x in eu.locations()}
        forecast=(root/'forecast.js').read_text().replace('__POINTS__',json.dumps(points,ensure_ascii=False))
        s=re.sub(r'// forecast:start.*?// forecast:end',lambda _:'// forecast:start\n'+forecast+' // forecast:end',s,flags=re.S)
        if 'window.refreshTTN=async()=>{await read()' not in s:
            s=s.replace(' renderWeather();read();setInterval(read,60000)'," renderWeather();read();setInterval(read,60000);window.refreshTTN=async()=>{await read();return failed?'Wetterabruf fehlgeschlagen':'Wetterstand geprüft'}")
        s=s.replace("if(!results[0].value)$('status').textContent='Warte auf Europa-Daten · erster Durchlauf ca. 25 min'}","if(!results[0].value){$('status').textContent='Warte auf Europa-Daten · erster Durchlauf ca. 25 min';return 'Europadaten nicht verfügbar'}}")
    if page.stem=='index':
        s=s.replace("put('status','Keine Aktualisierung · Datenabruf prüfen')}}refresh();","put('status','Keine Aktualisierung · Datenabruf prüfen');return 'Abruf fehlgeschlagen'}}refresh();")
    if page.stem=='nachrichten':
        s=s.replace("Nächste Prüfung in einer Minute.'}}","Nächste Prüfung in einer Minute.';return 'Abruf fehlgeschlagen'}}")
    add='<script>if(!window.refreshTTN)window.refreshTTN=()=>refresh()</script>\n'+(root/'refresh-web.html').read_text()
    if not web:add+=(root/'ha-update.html').read_text()
    if page.stem!='nachrichten':
        seats=(root/'verwaltung.json').read_text().strip() if page.stem=='europa' else '{}'
        people=(root/'population.json').read_text().strip() if page.stem=='europa' else '{}'
        region=(root/'region.html').read_text()
        if page.stem=='index':add+=region.replace('__SEATS__',seats).replace('__POPULATION__',people)
        else:
            add+=region[:region.index('</style>')+8]
            add+=(root/'layers.html').read_text().replace('/*GLOBE*/',(root/'globe.js').read_text().replace('__SEATS__',seats).replace('__POPULATION__',people))
    s=re.sub(r'<!-- sources:start -->.*?<!-- sources:end -->\n','',s,flags=re.S)
    pos=s.index('<a ',s.index('<dialog id="releaseInfo"'))
    s=s[:pos]+'<!-- sources:start -->'+(root/'sources.html').read_text()+'<!-- sources:end -->\n'+s[pos:]
    s=s.replace('>4.28.0</small>','>4.28.1</small>').replace('>4.28.1</small>','>4.29.0</small>')
    add+='<script>'+(root/'drift.js').read_text()+'</script>'
    add+=(root/'grid-status.html').read_text()+(root/'language.html').read_text().replace('__ENGLISH__',(root/'en.json').read_text())
    page.write_text(s.replace('</html>','<!-- tools:begin -->'+add+'<!-- tools:end -->\n</html>'))
