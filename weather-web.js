// Web only. A complete first frame needs no separate JSON request.
 const stations=__COORDS__, seed=__WXDATA__
 const key='ttn-web-weather-v1', keys=Object.keys(stations)
 const fields=['time','temperature_2m','weather_code','precipitation_probability','wind_speed_10m','shortwave_radiation']
 const clock=()=>Math.floor(Date.now()/1000)
 let busy=false,nextTry=0,failures=0,limitUntil=0
 function merge(rows){
  for(const name of keys){
   const row=rows?.[name],c=row?.cur
   if(!Number.isFinite(c?.time)||c.time>clock()+900||clock()-c.time>=7200||
     !Number.isFinite(c.temperature_2m)||!Array.isArray(row.hours)||row.hours.length>30||
     !row.hours.every(h=>Array.isArray(h)&&h.length===6&&Number.isFinite(h[0])&&h.every(n=>n===null||Number.isFinite(n)))||
     !Object.values(c).every(n=>n==null||Number.isFinite(n)))continue
   if(!db[name]||c.time>=db[name].cur.time)db[name]=row
  }
 }
 function restore(){try{merge(JSON.parse(localStorage.getItem(key)))}catch{}}
 function save(){try{localStorage.setItem(key,JSON.stringify(db))}catch{}}
 async function get(url,ms){
  const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),ms)
  try{
   const r=await fetch(url,{signal:abort.signal,credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'})
   if(!r.ok){
    if(r.status===429)limitUntil=nextTry=clock()+Math.max(1800,Number(r.headers?.get('Retry-After'))||0)
    throw Error('HTTP '+r.status)
   }
   return await r.json()
  }finally{clearTimeout(timer)}
 }
 async function direct(batch){
  const query=new URLSearchParams({
    latitude:batch.map(n=>stations[n][0]).join(','),longitude:batch.map(n=>stations[n][1]).join(','),
    current:'temperature_2m,apparent_temperature,weather_code,cloud_cover,wind_speed_10m,relative_humidity_2m,precipitation,snowfall,is_day',
    hourly:fields.slice(1).join(','),timeformat:'unixtime',forecast_hours:'26'
  })
  let rows=await get('https://api.open-meteo.com/v1/forecast?'+query.toString().replaceAll('%2C',','),18000)
  if(!Array.isArray(rows))rows=[rows]
  if(rows.length!==batch.length)throw Error('Unvollständige Wetterdaten')
  rows.forEach(({current,hourly},i)=>{
   if(Array.isArray(hourly?.time))merge({[batch[i]]:{cur:current,hours:hourly.time.map((_,j)=>fields.map(f=>hourly[f]?.[j]??null))}})
  })
  save();renderWeather()
 }
 const needs=n=>!snap(n)||clock()-db[n].cur.time>=3600
 async function read(first=false){
  if(busy||document.hidden)return
  restore()
  busy=true
  try{
   // Subsequent visits to this loop may see a more recent deployment.
   if(!first){
    try{merge((await get('./wetter.json',4000)).data)}catch{}
   }
   if(clock()>=nextTry){
    const missing=[...new Set([city,...towns[land],...Object.values(towns).map(t=>t[0]),...keys])].filter(needs)
    if(missing.length){
     const groups=[]
     while(missing.length)groups.push(missing.splice(0,24))
     await Promise.all([0,1].map(async()=>{
      while(groups.length&&clock()>=nextTry){
       try{await direct(groups.shift())}catch{}
      }
     }))
     if(keys.some(needs)){
      failures=Math.min(4,failures+1)
      nextTry=Math.max(nextTry,clock()+60*2**(failures-1))
     }else{failures=0;nextTry=clock()+1800}
    }
   }
  }finally{busy=false;save();renderWeather()}
 }
 window.refreshTTN=async()=>{
  if(busy)return 'Wetterabruf läuft …'
  nextTry=limitUntil
  await read()
  return needs(city)?'Wetterdaten noch nicht aktuell':'Wetterstand geprüft'
 }
 merge(seed);restore()
 read(true);renderWeather()
 setInterval(()=>read(),300000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){renderWeather();if(keys.some(needs))read()}})
 window.addEventListener('online',()=>{nextTry=limitUntil;read()})
 $('wxretry').onclick=()=>{if(clock()>=limitUntil){nextTry=0;read(true)}}
