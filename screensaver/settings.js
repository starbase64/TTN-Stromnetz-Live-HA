const select=document.getElementById('minutes')
chrome.storage.local.get({minutes:0}).then(s=>select.value=s.minutes)
select.onchange=async()=>{
 await chrome.storage.local.set({minutes:Number(select.value)})
 document.getElementById('status').textContent='Gespeichert'
}
document.getElementById('test').onclick=async()=>{
 if(await chrome.runtime.sendMessage('test'))window.close()
 else document.getElementById('status').textContent='Vollbild nicht möglich'
}
