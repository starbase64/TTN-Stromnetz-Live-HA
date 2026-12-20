// GitHub Pages only. Keep the date of each observation, never the download time.
const liveEU=(()=>{
 const now=()=>Math.floor(Date.now()/1000), finite=Number.isFinite
 const key='ttn-eu-live-1', start='production.realised_output.actual_generation_per_type.'
 const ids={uk:'GB',de:'DE-LU',no:'Norway',se:'Sweden',dk:'Denmark',it:'Italy'}
 const entity=c=>ids[c]||c.toUpperCase()
 const prices={de:4169,be:4996,at:4170,dk:252,fr:254,it:255,nl:256,pl:257,ch:259,si:260,cz:261,hu:262}
 const groups=['wind_offshore wind_onshore','solar','hydro_water_reservoir hydro_run_of_river_and_poundage','biomass','nuclear','fossil_gas fossil_coal_derived_gas','fossil_hard_coal fossil_brown_coal_lignite','hydro_pumped_storage energy_storage'].map(x=>x.split(' '))
 const local={},attempt={},links={},catalog={},limits={grid:0,smard:0}
 let loading,worker,lastCheck=0,queue=[],recent=[]
 function save(){
  try{localStorage.setItem(key,JSON.stringify({local,attempt,links,limits,recent}))}catch{}
 }
 function merge(c,k,v,direct=false){
  if(!Array.isArray(v)||!v.length)return
  const a=db[c]??={},t=now()
  if(k==='p'){
   const valid=x=>Array.isArray(x)&&x.length===3&&x.every(finite)&&x[0]<x[1]&&x[1]>t-3600&&x[0]<t+172800
   const byTime=new Map((a.p||[]).filter(valid).map(x=>[x[0],x]))
   for(const x of v.filter(valid))byTime.set(x[0],x)
   a.p=[...byTime.values()]
  }else{
   if(!finite(v[0])||v[0]>t||(k!=='f'&&t-v[0]>=28800)||v[0]<=(a[k]?.[0]||0))return
   if(k==='g'&&(!Array.isArray(v[1])||v[1].length!==9||!v[1].every(x=>finite(x)&&x>=0)||!finite(v[2])||v[2]<0||v[2]>100))return
   if(k==='l'&&(!finite(v[1])||v[1]<=0))return
   if(k==='f'&&(!v[1]||!Object.values(v[1]).every(finite)))return
   a[k]=v
  }
  if(direct)(local[c]??={})[k]=a[k]
 }
 try{
  const state=JSON.parse(localStorage.getItem(key)||'{}')
  for(const c of cc)for(const k of ['l','g','p'])merge(c,k,state.local?.[c]?.[k],true)
  Object.assign(attempt,state.attempt);Object.assign(limits,state.limits)
  recent=(state.recent||[]).filter(t=>finite(t)&&t<=now()&&t>now()-61)
  for(const [pair,v] of Object.entries(state.links||{}))if(pair.split(',').every(c=>cc.includes(c))&&finite(v[1])&&v[0]<=now()&&v[0]>now()-28800)links[pair]=v
 }catch{}
 function flows(edges,t){
  for(const [pair,[s,w]] of Object.entries(links)){
   const [a,b]=pair.split(',')
   if(t-s<28800&&(!edges[pair]||edges[pair].t<s))edges[pair]={a:w>=0?a:b,b:w>=0?b:a,w:Math.abs(w),t:s}
  }
 }
 async function get(url,service){
  if(service&&now()<limits[service])throw Error('Pause')
  const r=await fetch(url,{cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(10000)})
  if(service&&r.status===429){
   const h=r.headers.get('Retry-After')
   limits[service]=now()+Math.max(90,Number(h)||(Date.parse(h)/1000-now())||180)
   save()
  }
  if(!r.ok)throw Error(String(r.status))
  return r.json()
 }
 const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms))
 async function grid(path){
  // Stay below the open tier's 20 series/minute. Stop on hidden tabs or 429.
  while(true){
   if(document.hidden||now()<limits.grid)throw Error('Pause')
   recent=recent.filter(t=>t>now()-61)
   if(recent.length<18)break
   await sleep(1000)
  }
  recent.push(now());save()
  return get('https://grid.rebase.energy/api/v1/entities/'+path,'grid')
 }
 async function points(id,type){
  const end=now(),iso=t=>new Date(t*1000).toISOString().slice(0,19)+'Z'
  const d=await grid(id+'/timeseries/'+type+'/values?provider=entsoe&start='+iso(end-28800)+'&end='+iso(end))
  if(d.provider!=='entsoe'||d.name!==type||d.entity!==id||d.unit!=='MW')throw Error('Serie')
  const m=new Map()
  for(const p of d.points){
   const s=Date.parse(p.valid_time)/1000
   if(s<=end&&s>end-28800&&finite(p.value))m.set(s,p.value/1000)
  }
  return m
 }
 async function generation(c){
  const id=entity(c)
  const list=catalog[c]??=await grid(id+'/timeseries?provider=entsoe')
  const fuels=list.timeseries.filter(a=>a.provider==='entsoe'&&a.name.startsWith(start)&&/^\w+$/.test(a.name.slice(start.length))).map(a=>a.name.slice(start.length))
  if(!fuels.length)return
  const rows=new Map()
  const pending=fuels.slice()
  async function part(){
   while(pending.length){
    const fuel=pending.shift()
    let m
    try{m=await points(id,start+fuel)}catch(e){pending.length=0;throw e}
    if(!m.size)continue
    const i=groups.findIndex(g=>g.includes(fuel))
    for(const [t,value] of m){
     const row=rows.get(t)||{mix:Array(9).fill(0),green:0,n:0}
     const v=Math.max(0,value)
     row.mix[i<0?8:i]+=v;row.n++
     if((i>=0&&i<4)||['geothermal','marine','other_renewable'].includes(fuel))row.green+=v
     rows.set(t,row)
    }
   }
  }
  const done=await Promise.allSettled([part(),part()])
  if(done.some(x=>x.status==='rejected'))throw Error('Unvollständig')
  // Prefer a complete interval over a newer, partially reported quarter hour.
  const best=[...rows].filter(([,r])=>sum(r.mix)>0).sort(([a,x],[b,y])=>y.n-x.n||b-a)[0]
  if(best){
   const [t,r]=best
   if(r.n>=Math.ceil(fuels.length*.65))merge(c,'g',[t,r.mix,Math.min(100,100*r.green/sum(r.mix))],true)
  }
 }
 async function load(c){
  const m=await points(entity(c),'consumption.realised_load.total_load')
  const s=Math.max(...[...m.keys()].filter(t=>m.get(t)>0))
  if(finite(s))merge(c,'l',[s,m.get(s)],true)
 }
 async function flow(pair){
  const [a,b]=pair.split(','),ids=[entity(a),entity(b)].sort()
  const m=await points('border:'+ids.join('~'),'exchange.physical_flow.physical_flow')
  const s=Math.max(...m.keys())
  if(s>(links[pair]?.[0]||0))links[pair]=[s,m.get(s)*(ids[0]===entity(a)?1:-1)]
 }
 async function markets(){
  const url='https://www.smard.de/app/chart_data/'
  const missing=Object.keys(prices).filter(c=>!db[c]?.p?.some(([a,b])=>a<=now()&&now()<b)&&now()-(attempt['p'+c]||0)>900)
  if(!missing.length||now()<limits.smard)return
  const index=await get(url+'4169/DE-LU/index_quarterhour.json','smard')
  const week=Math.max(...index.timestamps.filter(t=>finite(t)&&t<=Date.now()))
  if(!finite(week))return
  for(const c of missing){
   if(document.hidden||now()<limits.smard)break
   const id=prices[c];attempt['p'+c]=now()
   try{
    const d=await get(url+id+'/DE-LU/'+id+'_DE-LU_quarterhour_'+week+'.json','smard')
    merge(c,'p',d.series.filter(([t,x])=>finite(t)&&finite(x)).map(([t,x])=>[t/1000,t/1000+900,x/10]),true)
   }catch{}
   save();render()
  }
 }
 function plan(){
  const t=now(),order=layer===2?['l','g']:['g','l']
  const work=[]
  for(const c of cc)for(const k of order){
   const age=t-(db[c]?.[k]?.[0]||0)
   if(age>7200&&t-(attempt[k+c]||0)>1800)work.push({c,k,priority:(age>=28800?0:4)+(k===order[0]?0:1),age})
  }
  const pairs={}
  for(const c of cc){
   const [s,f]=db[c]?.f||[]
   for(const other in f)if(cc.includes(other)&&other!==c){
    const pair=[c,other].sort().join()
    pairs[pair]=Math.max(pairs[pair]||0,s,links[pair]?.[0]||0)
   }
  }
  for(const [c,s] of Object.entries(pairs))if(t-s>7200&&t-(attempt['f'+c]||0)>1800)work.push({c,k:'f',priority:t-s>=28800?2:6,age:t-s})
  queue=work.sort((a,b)=>a.priority-b.priority||b.age-a.age)
  // A single load series is much cheaper than the full mix. Interleave both.
  if(layer!==2){
   const loads=queue.filter(x=>x.k==='l'&&x.age>=28800)
   queue=queue.filter(x=>!loads.includes(x))
   for(let i=0;i<loads.length;i++)queue.splice(1+i+Math.floor(i/3),0,loads[i])
  }
 }
 async function drain(){
  while(queue.length&&!document.hidden&&now()>=limits.grid){
   const {c,k}=queue.shift()
   if(k!=='f'&&now()-(db[c]?.[k]?.[0]||0)<=7200)continue
   attempt[k+c]=now()
   try{await ({g:generation,l:load,f:flow})[k](c)}
   catch{if(document.hidden||now()<limits.grid)delete attempt[k+c]}
   save();render()
  }
 }
 async function refresh(manual=false){
  if(document.hidden||document.body.classList.contains('wx'))return
  if(loading)return loading
  loading=(async()=>{
   if(manual||now()-lastCheck>=260){
    lastCheck=now()
    const [a,b]=await Promise.allSettled([get('./europa.json'),get('./daten.json')])
    for(const c of cc)for(const k of ['g','l','p','f'])merge(c,k,a.value?.[c]?.[k])
    if(b.value?.fr?.v)fr=b.value.fr.v
    if(a.status==='rejected')lastCheck=now()-200
    if(manual&&!worker)for(const key of Object.keys(attempt))if(now()-attempt[key]>300)delete attempt[key]
    plan()
    if(!worker&&queue.length)worker=drain().finally(()=>{worker=null;render()})
    render()
    await markets().catch(()=>{})
   }
   render()
   return worker?'Europadaten werden schrittweise ergänzt':now()<limits.grid?'Datenquelle pausiert · neuer Versuch automatisch':'Datenstand geprüft'
  })().finally(()=>{loading=null})
  return loading
 }
 document.addEventListener('click',e=>{if(e.target.closest('#tabs [data-i]'))plan()})
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh(true)})
 window.addEventListener('online',()=>refresh(true))
 return {refresh,flows,pending:()=>!!worker&&now()>=limits.grid}
})()
const refresh=liveEU.refresh
