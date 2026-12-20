 const points=__POINTS__
 window.weatherCapital=c=>{
  const n=towns[c][0],[y,x]=points[n]
  return {n,y,x,report:snap(n)}
 }
 window.showLocalWeather=showCurrent
 const dailyCache=new Map(),widgets=new Map()
 let period=24,blockedUntil=0
 const berlinDate=()=>new Date().toLocaleDateString('sv-SE',{timeZone:'Europe/Berlin'})
 function dailyAt(coords){
  const key=coords.join(','),today=berlinDate(),prev=dailyCache.get(key)
  if(prev&&prev.date===today&&prev.until>Date.now())return prev.promise
  if(Date.now()<blockedUntil)return Promise.resolve(null)
  const entry={date:today,until:Date.now()+1800000}
  const params=new URLSearchParams({latitude:coords[0],longitude:coords[1],timezone:'Europe/Berlin',forecast_days:15,
   daily:'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max'})
  entry.promise=fetch('https://api.open-meteo.com/v1/forecast?'+params.toString().replaceAll('%2C',','),{
   signal:AbortSignal.timeout(15000),credentials:'omit',referrerPolicy:'no-referrer'
  }).then(async r=>{
   if(r.status===429)blockedUntil=Date.now()+1000*Math.max(300,Number(r.headers.get('Retry-After'))||0)
   if(!r.ok)throw Error()
   const {daily:d}=await r.json()
   if(d.time[0]!==today)throw Error()
   return d.time.slice(1).map((date,i)=>[date,d.temperature_2m_max[i+1],d.weather_code[i+1],
    d.precipitation_probability_max[i+1],d.wind_speed_10m_max[i+1],d.temperature_2m_min[i+1]])
  }).catch(()=>{entry.until=Date.now()+60000;return null})
  dailyCache.set(key,entry)
  return entry.promise
 }
 function hourlyChart(rows){
  if(rows.length<2||rows.some(r=>!Number.isFinite(r[1])))return ''
  const temps=rows.map(r=>r[1]),min=Math.min(...temps),max=Math.max(...temps)
  const dots=temps.map((v,i)=>[26+i*448/(temps.length-1),81-55*(v-min)/Math.max(1,max-min)])
  let svg='<svg class="fcChart" viewBox="0 0 500 118"><polygon fill="var(--accent)" opacity=".12" points="26,90 '+dots.join(' ')+' 474,90"/><polyline fill="none" stroke="var(--accent)" stroke-width="3" points="'+dots.join(' ')+'"/>'
  for(let i=0;i<Math.min(6,rows.length);i++){
   const j=Math.round(i*(rows.length-1)/Math.min(5,rows.length-1)),[x,y]=dots[j]
   svg+='<g text-anchor="middle" fill="var(--ink)" font-size="16"><circle cx="'+x+'" cy="'+y+'" r="4" fill="var(--accent)"/><text x="'+x+'" y="'+(y-9)+'">'+value(temps[j],'°')+'</text><text x="'+x+'" y="111">'+tm(rows[j][0])+'</text></g>'
  }
  return svg+'</svg>'
 }
 function refreshForecasts(){
  for(const [el,w] of widgets)if(!el.closest('dialog:not([open])'))displayForecast(el,w.coords,w.hours)
 }
 async function displayForecast(el,coords,hours){
  const state={coords,hours},n=period,daily=![8,24].includes(n),en=document.documentElement.lang==='en'
  widgets.set(el,state)
  const tr=(de,eng)=>en?eng:de
  if(!el.firstElementChild){
   el.innerHTML='<div class="fcSelect" role="group" data-original></div><div class="fcBody" aria-live="polite" data-original></div>'
   for(const count of [8,24,3,7,14]){
    const button=document.createElement('button')
    button.type='button'
    button.value=count
    button.onclick=()=>{period=count;refreshForecasts()}
    el.firstElementChild.append(button)
   }
  }
  const group=el.firstElementChild,body=el.lastElementChild
  group.ariaLabel=tr('Vorhersagezeitraum','Forecast period')
  for(const btn of group.children){
   const hourly=[8,24].includes(+btn.value)
   btn.textContent=btn.value+(hourly?tr(' Std.',' h'):tr(' Tage',' days'))
   btn.setAttribute('aria-pressed',String(+btn.value===n))
  }
  let rows
  if(daily){
   body.textContent=tr('Tageswerte werden geladen …','Loading daily forecast …')
   rows=(await dailyAt(coords))?.slice(0,n)
   if(widgets.get(el)!==state)return
  }else rows=hours.filter(r=>r[0]>Date.now()/1000).slice(0,n)
  if(!rows?.length){
   body.textContent=tr('Vorhersage derzeit nicht verfügbar.','Forecast currently unavailable.')
   return
  }
  const cells=rows.map(r=>{
   const label=daily?new Date(r[0]+'T12:00Z').toLocaleDateString(en?'en-GB':'de-DE',{day:'2-digit',month:'2-digit',timeZone:'UTC'}):tm(r[0])
   const condition={snow:['Schnee','Snow'],rain:['Regen','Rain'],storm:['Gewitter','Thunderstorm'],fog:['Nebel','Fog'],cloud:['Bedeckt','Overcast'],sun:['Klar','Clear'],part:['Teils bewölkt','Partly cloudy'],unknown:['—','—']}[kind(r[2])][+en]
   return '<div title="'+condition+' · Wind '+value(r[4],' km/h')+'"><small>'+label+'</small>'+icon(r[2],daily||!!(r[6]??(r[5]>0)))+'<b>'+value(r[1],'°')+'</b>'+(daily?'<small>'+value(r[5],'°')+'</small>':'')+'<small class="fcRain">'+value(r[3],' %')+'</small></div>'
  })
  const cols=n===8?4:n===24?6:n===3?3:7
  const hint=daily?tr('Ab morgen · Höchst- und Tiefstwerte','From tomorrow · Highs and lows'):tr('Stündlich','Hourly')
  const partial=rows.length<n||rows.some(r=>!Number.isFinite(r[1])||(daily&&!Number.isFinite(r[5])))
  body.innerHTML='<small>'+hint+' · '+tr('Berliner Zeit','Berlin time')+'</small>'+(!daily?hourlyChart(rows):'')+
   '<div class="fcCells" style="grid-template-columns:repeat('+cols+',minmax(0,1fr))">'+cells.join('')+'</div><small>'+
   tr('Niederschlagswahrscheinlichkeit','Chance of precipitation')+(partial?' · '+tr('Daten unvollständig','Incomplete data'):'')+'</small>'
 }
 window.displayForecast=displayForecast
 window.addEventListener('ttnlanguage',refreshForecasts)
 for(const id of ['refreshData','rUpdate'])document.addEventListener('click',e=>{
  if(e.target.closest('#'+id)){dailyCache.clear();refreshForecasts()}
 },true)
