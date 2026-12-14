const url=chrome.runtime.getURL("show.html")
const settings=()=>chrome.storage.local.get({minutes:0})
let opening=false
async function start(test=false){
 if(opening)return
 opening=true
 try{
  const {minutes}=await settings()
  if(!test && (!minutes || await chrome.idle.queryState(minutes*60)!=="idle"))return
  const windows=await chrome.windows.getAll({populate:true})
  if(!windows.some(w=>w.type==="normal"&&!w.incognito)||windows.some(w=>w.tabs?.some(t=>t.url===url)))return
  if((await chrome.runtime.getContexts({contextTypes:["TAB"],documentUrls:[url]})).length)return
  await chrome.windows.create({url,state:"fullscreen",focused:true,type:"normal"})
 }finally{opening=false}
}
function end(){chrome.runtime.sendMessage("end").catch(()=>{})}
async function configure(){
 const {minutes}=await settings()
 chrome.idle.setDetectionInterval((minutes||5)*60)
}
chrome.runtime.onStartup.addListener(configure)
chrome.runtime.onInstalled.addListener(configure)
chrome.storage.onChanged.addListener(()=>{end();configure()})
chrome.idle.onStateChanged.addListener(state=>{if(state==="idle")start();else end()})
chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
 if(msg==="test"&&sender.url===chrome.runtime.getURL('settings.html')){
  start(true).then(()=>reply(true),()=>reply(false));return true
 }
 if(msg==="ready"&&sender.url===url){
  settings().then(async ({minutes})=>reply(minutes?await chrome.idle.queryState(minutes*60):'active'));return true
 }
})
configure()
