// Public site only. Every series keeps its source timestamp.
;(()=>{
 const cacheKey='ttn-web-de-1', finite=Number.isFinite,stamp=()=>Math.floor(Date.now()/1000)
 const smard='https://www.smard.de/app/chart_data/'
 const dwd='https://www.dwd.de/DWD/warnungen/warnapp/json/warnings.json'
 const borders=['norway','denmark','sweden','netherlands','belgium','luxembourg','france','poland','czech_republic','austria','switzerland']
 // Import, export by country per SMARD market_data_configuration.
 const flows={
  cb:[[4990,4988],[4880,4736],[4886,4742],[4883,4739],[4994,4992],[4882,4738],[4881,4737],[4885,4741],[4888,4744],[4884,4740],[4887,4743]],
  trade:[[4724,4722],[4545,4403],[4551,4409],[4548,4406],[4712,4998],[4547,4405],[4546,4404],[4550,4408],[4553,4412],[4549,4407],[4552,4410]]
 }
 const generation=[410,4067,1225,4068,4066,1226,1223,4071,4069,1227,1228,4070]
 const dataTime=(k,v)=>k==='gen'||k==='fr'?v.at(-1)?.[0]:v[0]
 let updating=false,checking=false,blocked=0,lastStatic=0,lastDwd=0,lastGrid=0
 const local={}
 function merge(key,row){
  if(!row||!finite(row.at)||row.at>now()+300)return
  if(key==='sites'){
   if(!row.v||typeof row.v!=='object')return
  }else if(!Array.isArray(row.v)||!row.v.length)return
  const prev=D[key]
  if(prev){
   if(['wd','fr','cb','trade','gen'].includes(key)){
    const diff=dataTime(key,row.v)-dataTime(key,prev.v)
    if(diff<0||(diff===0&&prev.at>=row.at))return
   }else if(prev.at>=row.at)return
  }
  D[key]=row
  if(row.direct)local[key]=row
 }
 function restore(){
  try{
   const stored=JSON.parse(localStorage.getItem(cacheKey)||'{}')
   for(const k of ['wd','gen','pr','cb','trade']){
    const x=stored[k]
    if(x?.direct&&now()-x.at<86400)merge(k,x)
   }
  }catch{}
 }
 function commit(k,v){
  merge(k,{v,at:stamp(),direct:true})
  try{localStorage.setItem(cacheKey,JSON.stringify(local))}catch{}
  render()
 }
 async function request(url){
  const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),12000)
  try{
   const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:ctrl.signal,cache:'no-store'})
   if(!res.ok){
    if(res.status===429&&url.startsWith(smard))blocked=stamp()+Math.max(1800,Number(res.headers.get('Retry-After'))||0)
    throw Error('HTTP '+res.status)
   }
   return await res.text()
  }finally{clearTimeout(timer)}
 }
 async function warningsDirect(){
  if(checking||now()-lastDwd<270||now()-(D.wd?.v[0]||0)<300)return
  checking=true;lastDwd=stamp()
  try{
   const text=await request(dwd)
   // DWD serves a JSONP wrapper. Only decode the JSON payload.
   const a=JSON.parse(text.slice(text.indexOf('{'),text.lastIndexOf('}')+1))
   if(!finite(a.time)||a.time> Date.now()+300000||!a.warnings||typeof a.warnings!=='object')throw Error('DWD')
   const rows=[]
   for(const alerts of Object.values(a.warnings)){
    for(const w of alerts){
     if(!finite(w.level)||(w.end!==null&&!finite(w.end))||!finite(w.start))throw Error('DWD')
     if(w.level<2||(w.end!==null&&w.end<=Date.now()))continue
     rows.push([w.level,String(w.regionName),String(w.event),Math.floor(w.start/1000),w.end===null?null:Math.floor(w.end/1000),String(w.state||'')])
    }
   }
   rows.sort((a,b)=>b[0]-a[0]||(a[1]<b[1]?-1:a[1]>b[1]?1:0))
   commit('wd',[Math.floor(a.time/1000),rows])
  }catch{render()}finally{checking=false}
 }
 async function weeks(id,region){
  const {timestamps}=JSON.parse(await request(smard+id+'/'+region+'/index_quarterhour.json'))
  const starts=timestamps.filter(t=>finite(t)&&t<=Date.now()).sort((a,b)=>b-a)
  if(!starts.length||Date.now()-starts[0]>8*86400000)throw Error('SMARD index')
  return starts
 }
 async function series(id,region,week){
  if(stamp()<blocked)throw Error('SMARD limit')
  const url=smard+id+'/'+region+'/'+id+'_'+region+'_quarterhour_'+week+'.json'
  const points=JSON.parse(await request(url)).series
  const map=new Map()
  for(const [ms,y] of points)if(finite(ms)&&finite(y)&&ms%900000===0)map.set(ms/1000,y)
  return map
 }
 async function prices(){
  const [week]=await weeks(4169,'DE-LU')
  const p=await series(4169,'DE-LU',week)
  const day=t=>new Date(t*1000).toLocaleDateString('de-DE',{timeZone:'Europe/Berlin'})
  const rows=[...p].filter(([s])=>s>=now()||day(s)===day(now())).map(([s,y])=>[s,y/10])
  if(rows.some(([s])=>s<=now()&&s+900>now()))commit('pr',rows)
 }
 async function measures(ids,week){
  const queue=ids.slice(),tables={}
  await Promise.all(Array.from({length:4},async()=>{
   while(queue.length){
    const id=queue.shift()
    try{tables[id]=await series(id,'DE',week)}
    catch{queue.length=0;break}
   }
  }))
  if(ids.some(id=>!tables[id]))throw Error('SMARD incomplete')
  return [...tables[ids[0]].keys()].filter(s=>s<=now()&&s>now()-40*3600&&ids.every(id=>tables[id].has(s)))
   .sort((a,b)=>a-b).map(s=>[s,...ids.map(id=>tables[id].get(s)/250)]) // MWh per quarter-hour -> GW
 }
 async function power(starts){
  let rows=await measures(generation,starts[0])
  if(starts[1]&&now()-starts[0]/1000<86400){
   try{rows=(await measures(generation,starts[1])).concat(rows)}catch{}
  }
  const result=[]
  for(const [s,load,on,off,pv,bio,water,brown,gas,coal,other,green,pump] of rows){
   const mix=[on+off,pv,bio,water,brown,gas,coal,other+green+pump]
   const sum=mix.reduce((a,b)=>a+b,0),ren=on+off+pv+bio+water+green
   if(load>0&&sum>0)result.push([s,load,100*ren/sum,100*ren/load,mix])
  }
  if(result.length)commit('gen',result.filter(r=>r[0]>=result.at(-1)[0]-86400))
 }
 async function border(k,week){
  const last=(await measures(flows[k].flat(),week)).at(-1)
  if(!last||now()-last[0]>14400)return
  const values={sum:0}
  borders.forEach((b,i)=>{values[b]=Math.abs(last[1+2*i])-Math.abs(last[2+2*i]);values.sum+=values[b]})
  commit(k,[last[0],values])
 }
 async function grid(){
  if(updating||now()<blocked||now()-lastGrid<900)return
  const due=k=>now()-(D[k]?.at||0)>1200
  const work=['gen','cb','trade'].filter(due)
  const priceMissing=!D.pr?.v.some(([s])=>s<=now()&&s+900>now())
  if(!work.length&&!priceMissing)return
  updating=true;lastGrid=stamp()
  try{
   if(priceMissing)try{await prices()}catch{}
   if(work.length&&now()>=blocked){
    const starts=await weeks(410,'DE')
    for(const k of work){
     if(now()<blocked||document.hidden)break
     try{if(k==='gen')await power(starts);else await border(k,starts[0])}catch{}
    }
   }
  }catch{}finally{updating=false}
 }
 async function refresh(){
  if(document.hidden)return
  restore()
  if(now()-lastStatic>=260){
   lastStatic=stamp()
   try{
    const snapshot=JSON.parse(await request('./daten.json'))
    for(const k of ['wd','gen','fr','cb','trade','pr','sites','gasDE','fleet'])merge(k,snapshot[k])
   }catch{}
  }
  render();await Promise.all([warningsDirect(),grid()])
 }
 window.refreshTTN=async()=>{
  lastStatic=0
  if(now()-lastDwd>60)lastDwd=0
  if(now()-lastGrid>300)lastGrid=0
  await refresh()
  return updating||checking?'Direktabruf läuft …':'Deutschland · Datenstand geprüft'
 }
 restore()
 if(D.wd||D.gen)render()
 refresh();setInterval(refresh,60000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})
 window.addEventListener('online',()=>{lastStatic=lastDwd=lastGrid=0;refresh()})
})()
