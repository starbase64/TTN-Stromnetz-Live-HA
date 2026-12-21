// A continuous figure eight. Translate leaves the dock's own transform untouched.
(()=>{
 const targets=[...document.querySelectorAll('body > main,body > #ttn-top,body > .ttn-bottom-dock')]
 const toggle=document.getElementById('pixelShift')
 let enabled=true,active=[]
 try{enabled=localStorage.getItem('ttn-pixelshift')!=='off'}catch{}
 const frames=Array.from({length:181},(_,i)=>{
  const t=i*Math.PI/90
  return {translate:(2.8*Math.sin(t)).toFixed(4)+'px '+(2.4*Math.sin(2*t)).toFixed(4)+'px'}
 })
 function apply(){
  for(const a of active)a.cancel()
  active=[]
  if(enabled&&CSS.supports('translate','1px 1px')){
   active=targets.map(el=>el.animate(frames,{duration:360000,iterations:Infinity,easing:'linear'}))
  }
 }
 if(toggle)toggle.checked=enabled
 document.addEventListener('change',e=>{
  if(e.target.id!=='pixelShift')return
  enabled=e.target.checked
  try{localStorage.setItem('ttn-pixelshift',enabled?'on':'off')}catch{}
  apply()
 })
 document.addEventListener('visibilitychange',()=>{
  for(const a of active)document.hidden?a.pause():a.play()
 })
 window.ttnDriftEnabled=()=>enabled
 apply()
})()
