chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
 if(msg.type!=='NTP_SEND'||!sender.url?.startsWith('https://tkdvnhoivien.netlify.app/'))return;
 (async()=>{try{const tabs=await chrome.tabs.query({url:['http://localhost:8000/*','http://127.0.0.1:8000/*']});if(tabs.length!==1)throw Error('Mở đúng một tab App Giám sát localhost:8000.');const r=await chrome.tabs.sendMessage(tabs[0].id,{type:'NTP_RECEIVE',payload:msg.payload});if(!r?.ok)throw Error('Tải lại trang App Giám sát sau khi cập nhật V3.3.');await chrome.tabs.update(tabs[0].id,{active:true});await chrome.windows.update(tabs[0].windowId,{focused:true});reply({ok:true});}catch(e){reply({error:e.message})}})();return true;
});
