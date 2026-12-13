'use strict';
(()=>{
  const account = window.workspaceListeningAccount;
  const API = account ? '/api/workspace/listen/tracks' : '/api/listen/tracks';
  const KEY = account ? 'jobsearch-background-audio-v1:' + account : 'jobsearch-background-audio-v1';
  const host=document.createElement('section');host.id='bg-listener';host.hidden=true;host.setAttribute('aria-label','后台语音播放器');
  host.innerHTML=`<div class="ba-top"><strong id="ba-title">连续语音</strong><button id="ba-close" type="button" aria-label="收起播放器">收起</button></div><p id="ba-status" role="status"></p><audio id="ba-audio" controls preload="metadata" playsinline></audio><div class="ba-actions"><button id="ba-start" type="button" hidden>开始播放</button><button id="ba-prev" type="button">上一段</button><button id="ba-back" type="button">退15秒</button><button id="ba-next" type="button">下一段</button><label>倍速 <select id="ba-rate"><option value="0.85">0.85×</option><option value="1">1×</option><option value="1.1">1.1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="1.75">1.75×</option><option value="2">2×</option></select></label><label>音色 <select id="ba-voice"><option value="yunjian">稳健男声</option><option value="yunxi">自然男声</option><option value="yunyang">播报男声</option><option value="xiaoxiao">温和女声</option></select></label><a id="ba-download" hidden download>下载 MP3</a><button id="ba-resume" type="button" hidden>继续上次收听</button><button id="ba-read-current" type="button">重新听本页</button></div><small>生成完成后点播放，再切后台或锁屏。音频为生成时的内容快照，修改后可重新生成。</small>`;
  document.body.append(host);
  const launch=document.createElement('button');launch.id='bg-launch';launch.type='button';launch.textContent='♫ 后台听本页';document.body.append(launch);
  const $=id=>document.getElementById(id),a=$('ba-audio');let saved={};try{saved=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch{}
  let positions=saved.positions||{},last=saved.last||null,rate=Number(saved.rate)||1,voice=saved.voice||(account?'yunjian':'yunxi'),track=null,epoch=0,loading=false,preparing=false,seek=null,current=-1,lastSave=0,chapterCallback=null;
  function persist(){try{localStorage.setItem(KEY,JSON.stringify({positions,last,rate,voice}));}catch{}}
  function save(){if(track&&!loading&&Number.isFinite(a.currentTime)){positions[track.id]=a.ended?0:a.currentTime;persist();}}
  function show(){host.hidden=false;document.body.classList.add('has-bg-listener');if(account&&!track&&!preparing)note('选择音色，再点击「播放当前内容」。');}
  function note(s){$('ba-status').textContent=s;}
  function format(t){return `${Math.floor(t/60)}:${String(Math.floor(t%60)).padStart(2,'0')}`;}
  function media(){if(!('mediaSession'in navigator))return;try{navigator.mediaSession.playbackState=a.paused?'paused':'playing';if(Number.isFinite(a.duration)&&a.duration>0)navigator.mediaSession.setPositionState({duration:a.duration,playbackRate:a.playbackRate,position:Math.min(a.duration,Math.max(0,a.currentTime))});}catch{}}
  async function playAudio(){try{await a.play();note('正在连续播放 · 可切后台收听');}catch{if(track){$('ba-start').hidden=false;note('音频已就绪，请点击「开始播放」再切后台。');}}}
  async function request(path='',options={}){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),20000);try{const r=await fetch(API+path,{credentials:'same-origin',cache:'no-store',...options,headers:{'Content-Type':'application/json',...(account?{'X-Account-Request':'1'}:{})},signal:controller.signal});let data={};try{data=await r.json();}catch{}if(!r.ok)throw Error(r.status===401?'请刷新并重新登录网站。':typeof data.detail==='string'?data.detail:`语音服务暂不可用（${r.status}），请稍后重试。`);return data;}finally{clearTimeout(timer);}}
  function attach(job,start){
    save();
    loading=true;
    track=job;
    current=-1;
    seek=Math.min(start??(positions[job.id]||0),Math.max(0,job.duration-1));
    $('ba-start').hidden=true;
    a.src=job.src||API+'/'+job.id+'/file';
    a.playbackRate=rate;
    a.load();
    $('ba-download').href=a.src;
    $('ba-download').download=job.title+'.mp3';
    $('ba-download').hidden=false;
    const multiple=job.chapters.length>1;
    $('ba-prev').hidden=$('ba-next').hidden=!multiple;
    note(`音频已就绪 · ${format(job.duration)}${multiple?` · ${job.chapters.length} 段`:''}`);
    $('ba-resume').hidden=true;
    void playAudio();
  }
  async function wait(job,token){while(token===epoch){if(job.status==='ready'){attach(job);return;}if(job.status==='failed')throw Error(job.error);note(job.status==='queued'?'正在排队生成连续音频，完成后再开始收听。':job.done===job.total?'正在合并完整音频，完成后即可连续播放。':`正在准备完整音频 ${job.done}/${job.total}；请稍候，准备好后再锁屏。`);await new Promise(r=>setTimeout(r,1500));if(token!==epoch)return;job=await request('/'+job.id);}}
  function playStatic(job,start){const src=new URL(job.src,location.origin);if(src.origin!==location.origin||!src.pathname.endsWith('.mp3'))throw Error('音频地址无效');++epoch;preparing=false;save();a.pause();chapterCallback=null;show();$('ba-title').textContent=job.title;last={id:job.id,path:location.pathname,title:job.title,staticTrack:job};persist();attach(job,start);}
  async function play(options){const token=++epoch;save();a.pause();show();preparing=true;track=null;chapterCallback=options.onChapter||null;$('ba-download').hidden=true;$('ba-title').textContent=options.title||document.title;note('正在准备连续音频…');try{const chapters=(options.chapters||[]).map(c=>({label:String(c.label||options.title||'正文').slice(0,200),text:String(c.text||'').trim()})).filter(c=>c.text);if(!chapters.length)throw Error('当前没有可朗读的内容。');if(chapters.length>300||chapters.reduce((n,c)=>n+c.text.length,0)>250000)throw Error('本次内容较多，请选择部分内容或分批收听（最多 300 段、25 万字）。');setRate(options.rate??rate);const job=await request('',{method:'POST',body:JSON.stringify({title:String(options.title||document.title).slice(0,200),voice:options.voice||voice,chapters})});if(token!==epoch)return;last={id:job.id,path:location.pathname,title:job.title};persist();await wait(job,token);}catch(e){if(token===epoch){note(e.name==='AbortError'?'语音请求超时，请重新点收听。':e.message);$('ba-resume').hidden=!(last&&last.path===location.pathname);}}finally{if(token===epoch)preparing=false;}}
  function hide(){host.hidden=true;document.body.classList.remove('has-bg-listener');}
  function stop(){++epoch;preparing=false;save();a.pause();hide();}
  function move(dir){if(!track||track.chapters.length<2||loading)return;const at=Math.max(0,track.chapters.findIndex(c=>a.currentTime>=c.start&&a.currentTime<c.end));a.currentTime=track.chapters[Math.max(0,Math.min(track.chapters.length-1,at+dir))].start;void playAudio();}
  function applySeek(){if(seek!==null&&a.readyState>=1){try{a.currentTime=seek;seek=null;loading=false;}catch{}}}
  function textOf(root){const out=[],walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);while(walker.nextNode()){const node=walker.currentNode,p=node.parentElement;if(!p||p.closest('script,style,nav,button,select,textarea,svg,canvas,#bg-listener,#bg-launch,[data-no-audio]')||!p.getClientRects().length)continue;const text=node.textContent.trim();if(text)out.push(text);}return out.join('。\n');}
  let reader=()=>({title:document.title,chapters:[{label:document.title,text:textOf(document.querySelector('main')||document.body)}]});
  let selection=null;
  function playSelection(payload){selection=payload;return play(payload);}
  function readCurrent(){const selected=selection||reader();if(selected.src)playStatic(selected);else void play(selected);}
  $('ba-voice').value=voice;
  $('ba-voice').addEventListener('change', (event)=>{voice=event.target.value;persist();note('已选择新音色，点击播放按钮重新生成。');});
  launch.onclick=()=>{if(!host.hidden){hide();return;}show();if(track||preparing||account)return;if(last&&last.path===location.pathname){$('ba-title').textContent=last.title;$('ba-resume').hidden=false;note('可继续上次收听，也可重新生成当前页面的音频。');}else readCurrent();};
  $('ba-read-current').onclick=readCurrent;
  $('ba-start').onclick=()=>void playAudio();
  if(account)$('ba-read-current').textContent='播放当前内容';
  $('ba-close').onclick=hide;$('ba-prev').onclick=()=>move(-1);$('ba-next').onclick=()=>move(1);$('ba-back').onclick=()=>{if(!loading)a.currentTime=Math.max(0,a.currentTime-15);};
  function setRate(value){const n=Number(value);rate=Number.isFinite(n)&&n>=.5&&n<=2?n:1;const select=$('ba-rate');if(![...select.options].some(o=>Number(o.value)===rate))select.add(new Option(rate+'×',String(rate)));select.value=String(rate);a.playbackRate=rate;persist();media();}
  setRate(rate);$('ba-rate').onchange=e=>setRate(e.target.value);
  $('ba-resume').hidden=!(last&&last.path===location.pathname);$('ba-resume').onclick=async()=>{if(!last)return;const token=++epoch;preparing=true;show();$('ba-title').textContent=last.title;try{if(last.staticTrack)attach(last.staticTrack);else await wait(await request('/'+last.id),token);}catch(e){note(e.message);}finally{if(token===epoch)preparing=false;}};
  a.addEventListener('loadedmetadata',()=>{applySeek();a.playbackRate=rate;media();});a.addEventListener('canplay',applySeek);a.addEventListener('play',()=>{$('ba-start').hidden=true;note('正在连续播放 · 可切后台收听');media();});a.addEventListener('pause',()=>{save();media();});a.addEventListener('ended',()=>{save();note('这一轮已听完。');});a.addEventListener('error',()=>note('音频加载失败，请检查登录和网络，或重新生成。'));
  a.addEventListener('timeupdate',()=>{const c=track?.chapters.find(c=>a.currentTime>=c.start&&a.currentTime<c.end);if(c&&c.index!==current){current=c.index;$('ba-title').textContent=c.label;if(chapterCallback)chapterCallback(c.index);if('mediaSession'in navigator&&'MediaMetadata'in window)navigator.mediaSession.metadata=new MediaMetadata({title:c.label,artist:'个人学习档案',album:track.title});}if(Date.now()-lastSave>2500){save();media();lastSave=Date.now();}});
  if('mediaSession'in navigator){const handlers={play:()=>void playAudio(),pause:()=>a.pause(),previoustrack:()=>move(-1),nexttrack:()=>move(1),seekbackward:d=>{if(!loading)a.currentTime=Math.max(0,a.currentTime-(d.seekOffset||15));},seekforward:d=>{if(!loading&&Number.isFinite(a.duration))a.currentTime=Math.min(a.duration,a.currentTime+(d.seekOffset||15));},seekto:d=>{if(!loading&&Number.isFinite(d.seekTime))a.currentTime=d.seekTime;}};for(const [name,fn]of Object.entries(handlers)){try{navigator.mediaSession.setActionHandler(name,fn);}catch{}}}
  window.addEventListener('pagehide',save);document.addEventListener('visibilitychange',()=>{if(document.hidden)save();});
  window.BackgroundAudio={show,play,playSelection,playStatic,stop,setReader:fn=>{reader=fn;selection=null;},setRate,textOf,audio:a};
})();
