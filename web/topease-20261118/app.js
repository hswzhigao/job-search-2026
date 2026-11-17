'use strict';
(async()=>{
  const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const KEY='topease-interview-20261118-v1';let saved={};try{saved=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch{}
  const state={id:saved.id||'01',extra:!!saved.extra,marks:saved.marks||{},checks:saved.checks||{},blind:false,revealed:true,track:['core','full'].includes(saved.track)?saved.track:'core',rate:[.85,1,1.25,1.5,1.75].includes(saved.rate)?saved.rate:1,positions:saved.positions||{},revision:saved.revision||''};
  let data,tracks,chapters=[],pendingSeek=null,loading=true,playingId='',lastSaved=0,toastTimer,deadline=null,timer=null,storageWarned=false;
  const audio=$('#audio');
  const fmt=t=>Number.isFinite(t)?`${Math.floor(Math.max(0,t)/60)}:${String(Math.floor(Math.max(0,t)%60)).padStart(2,'0')}`:'00:00';
  function toast(s){$('#toast').textContent=s;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),3500);}
  function persist(){try{localStorage.setItem(KEY,JSON.stringify({id:state.id,extra:state.extra,marks:state.marks,checks:state.checks,track:state.track,rate:state.rate,positions:state.positions,revision:state.revision}));}catch{if(!storageWarned){storageWarned=true;toast('当前浏览器无法保存标记；长期记录请用云端名词本。');}}}
  const visible=()=>data.questions.filter(q=>state.extra||q.core);
  const sourceLinks={jeesite:'https://jeesite.com/docs/catalog/',spring:'https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html',mysql:'https://dev.mysql.com/doc/refman/8.4/en/explain.html',vue:'https://vuejs.org/guide/essentials/watchers.html'};
  function paras(s){const sentences=s.match(/[^。！？]+[。！？]?/g)||[s];let result=[],buffer='';for(const x of sentences){buffer+=x;if(buffer.length>100){result.push(buffer);buffer='';}}if(buffer)result.push(buffer);return result.map(esc).join('\n\n');}
  function render(){
    const list=visible();if(!list.some(q=>q.id===state.id))state.id='01';
    const q=data.questions.find(q=>q.id===state.id),at=list.findIndex(q=>q.id===state.id);
    $('#question-nav').innerHTML=list.map(x=>`<button class="q-nav ${x.id===state.id?'active':''} ${x.id===playingId?'playing':''}" data-question="${x.id}" aria-current="${x.id===state.id?'step':'false'}"><span class="n">${x.id}</span><span>${esc(x.title)}</span>${state.marks[x.id]?'<small>✓</small>':''}</button>`).join('');
    const done=data.questions.filter(q=>q.core&&state.marks[q.id]).length;$('#progress').textContent=`${done} / 6 已能讲清`;$('#meter').style.width=`${done/6*100}%`;
    $('#question').className='question-card';
    $('#question').innerHTML=`<div class="question-inner"><div class="q-meta"><b>第 ${q.id} 题</b>${q.core?'必练':'加练'} · ${['01','02'].includes(q.id)?'真实经历为主':['03','04','05','06'].includes(q.id)?'设计／接手方案':'工程复习'}</div><h3>${esc(q.title)}</h3><p class="hook">${esc(q.hook)}</p><div class="anchors">${q.anchors.map(s=>`<span>${esc(s)}</span>`).join('')}</div><div class="q-actions"><button id="listen-current">▶ 从这题连续听</button><button id="rehearse">开始 90 秒复述</button><button id="mark" class="${state.marks[q.id]?'marked':''}">${state.marks[q.id]?'✓ 已能讲清':'标记已能讲清'}</button></div><p id="timer" class="tiny" ${deadline?'':'hidden'}></p><button id="show-answer" ${state.revealed?'hidden':''}>展开参考回答</button><div id="answer-wrap" ${state.revealed?'':'hidden'}><p class="answer-label">参考回答 · 理解后用自己的话讲</p><p class="answer">${paras(q.answer)}</p></div><details class="deep"><summary>需要时再看：追问、机制与示意代码</summary><h4>把过程讲清楚</h4><div class="steps">${q.steps.map(x=>`<span>${esc(x)}</span>`).join('')}</div>${q.followups.map(f=>`<div class="follow"><b>追问：${esc(f.q)}</b><p>${esc(f.a)}</p></div>`).join('')}${q.code?`<h4>示意提纲／代码（不代表生产实现）</h4><pre>${esc(q.code)}</pre>`:''}${q.source?`<a href="${sourceLinks[q.source]}" target="_blank" rel="noopener">相关官方资料 ↗</a>`:''}</details><p class="boundary">经历边界 · ${esc(q.boundary)}</p></div><div class="check-yourself"><b>脱稿验收</b>${esc(q.check)}</div>`;
    $('#position').textContent=`${at+1} / ${list.length}`;$('#previous').disabled=at===0;$('#next').disabled=at===list.length-1;
    $('#show-extra').checked=state.extra;$('#blind').checked=state.blind;
    $('#listen-current').onclick=()=>listen(q.id);$('#mark').onclick=()=>{state.marks[q.id]=!state.marks[q.id];persist();render();};
    $('#show-answer').onclick=()=>{state.revealed=true;$('#answer-wrap').hidden=false;$('#show-answer').hidden=true;};$('#rehearse').onclick=rehearse;
    tick();
  }
  function stopTimer(){clearInterval(timer);timer=null;deadline=null;}
  function choose(id,scroll=true){stopTimer();state.id=id;if(!data.questions.find(q=>q.id===id)?.core)state.extra=true;state.revealed=!state.blind;persist();render();if(scroll)$('#question').scrollIntoView({behavior:'smooth',block:'start'});}
  function rehearse(){stopTimer();audio.pause();state.blind=true;state.revealed=false;deadline=Date.now()+90000;render();timer=setInterval(tick,1000);}
  function tick(){if(!deadline)return;const remaining=Math.max(0,Math.ceil((deadline-Date.now())/1000));$('#timer').textContent=`复述剩余 ${fmt(remaining)} · 结论 → 例子 → 风险 → 验证`;if(remaining===0){stopTimer();$('#timer').textContent='时间到。展开核对，记下一个最关键的遗漏。';toast('90 秒结束，先核对一个遗漏即可。');}}
  function savePosition(){if(!loading&&audio.currentSrc&&Number.isFinite(audio.currentTime)){state.positions[state.track]=audio.ended?0:audio.currentTime;persist();}}
  function useTrack(mode,seek=null){savePosition();loading=true;state.track=mode;$('#track').value=mode;chapters=tracks[mode].chapters;pendingSeek=seek===null?Math.min(state.positions[mode]||0,Math.max(0,tracks[mode].duration-1)):seek;audio.src=tracks[mode].src;audio.playbackRate=state.rate;audio.load();$('#download').href=tracks[mode].src;$('#download').download='特易资讯-2026-11-18-'+tracks[mode].title+'.mp3';$('#audio-note').textContent=`共 ${fmt(tracks[mode].duration)} · ${chapters.length} 题 · 含追问与经历边界 · 记住本机听学位置`;$('#now-title').textContent=tracks[mode].title;persist();}
  function applySeek(){if(pendingSeek!==null&&audio.readyState>=1){try{audio.currentTime=pendingSeek;pendingSeek=null;loading=false;}catch{}}}
  function play(){audio.play().catch(()=>toast('请点击播放器开始，或下载 MP3 收听。'));}
  function listen(id){if(!tracks){toast('音频暂未就绪，请先阅读。');return;}const c=chapters.find(c=>c.id===id);if(c){pendingSeek=c.start;applySeek();}else useTrack('full',tracks.full.chapters.find(c=>c.id===id).start);play();}
  function moveChapter(dir){const at=Math.max(0,chapters.findIndex(c=>audio.currentTime>=c.start&&audio.currentTime<c.end)),c=chapters[Math.max(0,Math.min(chapters.length-1,at+dir))];if(c){audio.currentTime=c.start;play();}}
  function mediaState(){if(!('mediaSession'in navigator))return;try{navigator.mediaSession.playbackState=audio.paused?'paused':'playing';if(Number.isFinite(audio.duration)&&audio.duration>0)navigator.mediaSession.setPositionState({duration:audio.duration,playbackRate:audio.playbackRate,position:Math.max(0,Math.min(audio.duration,audio.currentTime))});}catch{}}
  try{
    const r=await fetch('content.json');if(!r.ok)throw Error('题目加载失败，请刷新。');data=await r.json();
    if(!data.questions.some(q=>q.id===state.id))state.id='01';
    $('#asks').innerHTML=data.asks.map(x=>`<div class="ask"><b>${esc(x[0])}</b><span>${esc(x[1])}</span></div>`).join('');
    $('#sources').innerHTML=data.sources.map(x=>`<a href="${esc(x[1])}" target="_blank" rel="noopener">${esc(x[0])} ↗</a>`).join('');
    const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());const part=k=>today.find(p=>p.type===k).value;const day=`${part('year')}-${part('month')}-${part('day')}`;
    $('#relative-day').textContent=day==='2026-11-17'?'明天 15:00 · 到场面试':day==='2026-11-18'?'今天 15:00 · 到场面试':'面试专题 · 2026-11-18';
    render();
    $('#question-nav').onclick=e=>{const b=e.target.closest('[data-question]');if(b)choose(b.dataset.question);};
    $('#show-extra').onchange=e=>{state.extra=e.target.checked;if(!state.extra&&Number(state.id)>6)state.id='01';stopTimer();state.revealed=!state.blind;persist();render();};
    $('#blind').onchange=e=>{state.blind=e.target.checked;state.revealed=!state.blind;render();};
    $('#previous').onclick=()=>{const list=visible(),at=list.findIndex(q=>q.id===state.id);if(at>0)choose(list[at-1].id);};$('#next').onclick=()=>{const list=visible(),at=list.findIndex(q=>q.id===state.id);if(at<list.length-1)choose(list[at+1].id);};
    $$('[data-check]').forEach(el=>{el.checked=!!state.checks[el.dataset.check];el.onchange=()=>{state.checks[el.dataset.check]=el.checked;persist();};});
  }catch(e){$('#question').textContent=e.message;toast(e.message);return;}
  try{
    const r=await fetch('audio-manifest.json');if(!r.ok)throw Error('音频目录尚未就绪。');tracks=await r.json();if(state.revision!==tracks.core.revision){state.revision=tracks.core.revision;state.positions={};}
    $('#speed').value=String(state.rate);$('#track').onchange=e=>{const wasPlaying=!audio.paused;useTrack(e.target.value);if(wasPlaying)play();};$('#speed').onchange=e=>{state.rate=Number(e.target.value);audio.playbackRate=state.rate;persist();mediaState();};
    $('#prev-chapter').onclick=()=>moveChapter(-1);$('#next-chapter').onclick=()=>moveChapter(1);$('#back').onclick=()=>{audio.currentTime=Math.max(0,audio.currentTime-15);};$('#open-playing').onclick=()=>{if(playingId)choose(playingId);};
    audio.addEventListener('loadedmetadata',()=>{applySeek();audio.playbackRate=state.rate;mediaState();});audio.addEventListener('canplay',applySeek);
    audio.addEventListener('timeupdate',()=>{const c=chapters.find(c=>audio.currentTime>=c.start&&audio.currentTime<c.end);if(c&&c.id!==playingId){playingId=c.id;const q=data.questions.find(q=>q.id===playingId);$('#now-title').textContent=`${q.id} · ${q.title}`;$$('.q-nav').forEach(el=>el.classList.toggle('playing',el.dataset.question===playingId));if('mediaSession'in navigator&&'MediaMetadata'in window)navigator.mediaSession.metadata=new MediaMetadata({title:q.title,artist:'特易资讯 · 2026-11-18 面试',album:tracks[state.track].title});}if(Date.now()-lastSaved>3000){savePosition();mediaState();lastSaved=Date.now();}});
    audio.addEventListener('pause',()=>{savePosition();mediaState();});audio.addEventListener('play',mediaState);audio.addEventListener('ended',()=>{state.positions[state.track]=0;persist();toast('听完后，挑一道题脱稿讲一遍。');});audio.addEventListener('error',()=>{$('#audio-note').textContent='音频加载失败，请检查网络后刷新或下载。';});
    if('mediaSession'in navigator){const actions={play,pause:()=>audio.pause(),previoustrack:()=>moveChapter(-1),nexttrack:()=>moveChapter(1),seekbackward:d=>{audio.currentTime=Math.max(0,audio.currentTime-(d.seekOffset||15));},seekforward:d=>{if(Number.isFinite(audio.duration))audio.currentTime=Math.min(audio.duration,audio.currentTime+(d.seekOffset||15));},seekto:d=>{if(Number.isFinite(d.seekTime))audio.currentTime=d.seekTime;}};for(const [name,fn]of Object.entries(actions)){try{navigator.mediaSession.setActionHandler(name,fn);}catch{}}}
    window.addEventListener('pagehide',savePosition);document.addEventListener('visibilitychange',()=>{if(document.hidden)savePosition();});useTrack(state.track);
  }catch(e){$('#audio-note').textContent=e.message;toast(e.message);}
})();
