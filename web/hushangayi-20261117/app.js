'use strict';
(async () => {
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const KEY='hushangayi-interview-20261117-v1';
let saved={};try{saved=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch{}
const state={filter:'sprint',category:'全部',search:'',blind:false,marks:saved.marks||{},notes:saved.notes||{},checks:saved.checks||{},preset:'all',audioRevision:saved.audioRevision||'',track:['sprint','core','full'].includes(saved.track)?saved.track:'sprint',positions:saved.positions||{},rate:Number(saved.rate)||1};
const FLOWS={
'02':{steps:['岗位维度／简历材料','招聘业务与租户上下文','解析／模型依赖','结构化校验与日志','AI 字段回写','页面展示／人工复核'],note:'职责示意：评分字段与候选人流程状态分开。队列、部署和重试细节以实际实现为准。'},
'07':{steps:['身份、输入与 runId','组装授权上下文','模型返回回答或工具意图','校验参数／权限／预算','工具执行与结果持久化','按调用标识回填，继续或停止'],note:'设计方案：保存模型消息与工具结果的对应关系。写入超时先核对业务结果。'},
'09':{steps:['支付回调／主动查单','验签与业务校验','共用幂等入账流程','订单／流水事务＋outbox','worker 领取与重试','外部通知／失败处理'],note:'已核验的支付与通知职责链。outbox 不保证外部恰好一次。'},
'33':{steps:['会话：身份、历史与配置','编排：任务状态与权限等待','模型循环：请求与输出解析','工具意图交回执行层','授权执行／持久化结果','回填模型／停止与收尾'],note:'学习用的通用分层，非个人主导成果；不展示公司未公开源码和内部运行细节。'},
'34':{steps:['业务系统调用方','开放 API／账号权限','黑名单与分维度频控','消息处理链路','接收端与维护反馈'],note:'本人确认的业务职责示意。原始算法、消息中间件与吞吐未核对，不自行补齐。'}
};
function flowHtml(id){const f=FLOWS[id];return f?`<details class="architecture"><summary>架构／数据流提纲（先自己画，再展开）</summary><div class="flow">${f.steps.map(x=>`<span>${esc(x)}</span>`).join('')}</div><p>${esc(f.note)}</p></details>`:'';}
const PRESETS={knowledge:['03','04','05','06','13','14','15','19','21'],platform:['05','07','08','09','16','17','18','19','21','27','28','29','30','31','32','33','35'],business:['01','02','10','11','12','22','23','24','25','26','34']};
const audio=$('#audio');let data,tracks,chapters=[],pendingSeek=null,currentId='',lastSaved=0,simStart=null,toastTimer;
function toast(text){$('#toast').textContent=text;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),2600);}
function persist(){try{localStorage.setItem(KEY,JSON.stringify({marks:state.marks,notes:state.notes,checks:state.checks,audioRevision:state.audioRevision,track:state.track,positions:state.positions,rate:state.rate}));}catch{}}
function format(t){if(!Number.isFinite(t))return '00:00';return `${Math.floor(Math.max(0,t)/60)}:${String(Math.floor(Math.max(0,t)%60)).padStart(2,'0')}`;}
function paras(text){const sentences=text.match(/[^。！？]+[。！？]?/g)||[text];let groups=[],buffer='';for(const s of sentences){buffer+=s;if(buffer.length>105){groups.push(buffer);buffer='';}}if(buffer)groups.push(buffer);return groups.map(esc).join('\n\n');}
function render(){
 const weak=Object.values(state.marks).filter(x=>x==='weak').length,done=Object.values(state.marks).filter(x=>x==='done').length;
 $('#weak-count').textContent=weak;$('#review-count').textContent=`${done} / ${data.questions.length} 已巩固`;$('#review-meter').style.width=`${done/data.questions.length*100}%`;
 const cats=['全部',...new Set(data.questions.map(q=>q.category))];
 $('#nav').innerHTML=cats.map(c=>`<button class="${state.category===c?'active':''}" data-category="${esc(c)}">${esc(c)}<span>${c==='全部'?data.questions.length:data.questions.filter(q=>q.category===c).length}</span></button>`).join('');
 $$('.tabs button').forEach(b=>b.classList.toggle('active',b.dataset.filter===state.filter));
 $$('[data-preset]').forEach(b=>b.classList.toggle('active',state.preset===b.dataset.preset));
 $('#preset-note').textContent=state.preset==='all'?'先练复盘 6 题；安全方向另重点看 27、28。':({knowledge:'当前专题：知识库与 RAG',platform:'当前专题：Agent 中台与安全',business:'当前专题：业务、项目与软性技能'}[state.preset]);
 const list=data.questions.filter(q=>(state.preset==='all'||PRESETS[state.preset].includes(q.id))&&(state.filter==='all'||state.filter==='sprint'&&data.sprintIds.includes(q.id)||state.filter==='core'&&q.priority==='P0'||state.filter==='weak'&&state.marks[q.id]==='weak')&&(state.category==='全部'||q.category===state.category)&&(!state.search||[q.title,q.answer,q.category,...q.keys,...q.followups.flatMap(f=>[f.question,f.answer])].join(' ').toLowerCase().includes(state.search)));
 $('.result').textContent=`${list.length} 道题 · ${state.blind?'先独立回答，再展开核对':'建议每题先说 60–90 秒，再练追问'}`;
 $('#cards').innerHTML=list.length?list.map(q=>`<article class="card ${q.id===currentId?'playing':''}" id="q-${q.id}"><div class="card-head"><span class="num">${q.id}</span><div><div class="qmeta"><span class="tag">${q.priority==='P0'?'核心必练':'加练追问'}</span> ${esc(q.category)}</div><h3>${esc(q.title)}</h3><p class="why">面试官在看：${esc(q.why)}</p></div></div>${flowHtml(q.id)}<div class="card-actions"><button data-listen="${q.id}">▶ 从这里连续听</button><button class="${state.marks[q.id]==='done'?'marked':''}" data-mark="${q.id}" data-value="done">${state.marks[q.id]==='done'?'✓ 已巩固':'标记已巩固'}</button><button class="${state.marks[q.id]==='weak'?'weak':''}" data-mark="${q.id}" data-value="weak">${state.marks[q.id]==='weak'?'● 待巩固':'还需再练'}</button></div><details class="answer" ${state.blind?'':'open'}><summary>你的口语回答与追问</summary><p class="answer-text">${paras(q.answer)}</p><div class="keys">${q.keys.map(k=>`<span>${esc(k)}</span>`).join('')}</div>${q.followups.map(f=>`<div class="follow"><strong>追问：${esc(f.question)}</strong><p>${esc(f.answer)}</p></div>`).join('')}<div class="check-answer"><b>脱稿验收</b>${esc(q.id==='02'||q.id==='09'?'能否画出输入、数据流与状态归属，并讲一个真实故障、取舍和验证？':q.id==='07'||q.id==='33'||q.id==='35'?'能否解释工具调用如何执行、保存、回填，以及取消或未知结果怎样收尾？':'先说一句结论，再给真实例子或明确标注的方案；控制重复和无依据的数字。')}</div><p class="edge">经历边界 · ${esc(q.boundary)}</p><details class="personal-note"><summary>我的真实细节与练习要点</summary><textarea data-note="${q.id}" aria-label="第 ${q.id} 题个人练习要点" placeholder="补充你记得的事实：当时谁参与、你怎么判断、验证结果是什么。">${esc(state.notes[q.id]||'')}</textarea><small>只保存在本浏览器，不会上传。</small></details></details></article>`).join(''):'<div class="empty">当前没有符合条件的题目。可切换「全部 35 题」或清空搜索。</div>';
}
// Native continuous MP3 is intentional: background playback does not depend on per-question JS timers.
function useTrack(mode,seek=null){
 if(tracks&&tracks[state.track]&&audio.currentSrc)state.positions[state.track]=audio.ended?0:audio.currentTime;
 state.track=mode;$('#track').value=mode;chapters=tracks[mode].chapters;
 pendingSeek=seek===null?Math.min(state.positions[mode]||0,Math.max(0,tracks[mode].duration-1)):seek;
 audio.src=tracks[mode].src;audio.playbackRate=state.rate;audio.load();
 const dl=$('#download');dl.href=tracks[mode].src;dl.download=`沪上阿姨面试-${tracks[mode].title}.mp3`;
 $('#now-title').textContent=tracks[mode].title+' · 连续音频';
 $('#audio-note').textContent=`共 ${format(tracks[mode].duration)} · 含口语回答、追问与经历边界 · 点击播放后可锁屏`;
 persist();
}
function applySeek(){if(pendingSeek!==null&&audio.readyState>=1){try{audio.currentTime=pendingSeek;pendingSeek=null;}catch{}}}
function play(){audio.play().catch(()=>toast('播放未开始，请点击播放器重试；也可以下载 MP3。'));}
function listen(id){
 let chapter=chapters.find(c=>c.id===id);
 if(!chapter){useTrack('full',tracks.full.chapters.find(c=>c.id===id).start);}else{pendingSeek=chapter.start;applySeek();}
 play();
}
function jump(id){state.preset='all';const q=data.questions.find(x=>x.id===id);if(!q)return;state.filter=q.priority==='P0'?'core':'all';state.category='全部';state.search='';$('#search').value='';render();requestAnimationFrame(()=>$('#q-'+id)?.scrollIntoView({behavior:'smooth',block:'start'}));}
function chapterMove(dir){const at=Math.max(0,chapters.findIndex(c=>audio.currentTime>=c.start&&audio.currentTime<c.end));const target=chapters[Math.min(chapters.length-1,Math.max(0,at+dir))];if(target){audio.currentTime=target.start;play();}}
function savePosition(){if(audio.currentSrc&&pendingSeek===null&&Number.isFinite(audio.currentTime)){state.positions[state.track]=audio.ended?0:audio.currentTime;persist();}}
function mediaState(){if(!('mediaSession'in navigator))return;try{navigator.mediaSession.playbackState=audio.paused?'paused':'playing';if(Number.isFinite(audio.duration)&&audio.duration>0)navigator.mediaSession.setPositionState({duration:audio.duration,playbackRate:audio.playbackRate,position:Math.max(0,Math.min(audio.currentTime,audio.duration))});}catch{}}
try{
 const res=await fetch('content.json?v=fullstack-20261117-v3');if(!res.ok)throw new Error('题目文件加载失败');data=await res.json();
 const search=$('#search');
 $$('[data-check]').forEach(el=>{el.checked=!!state.checks[el.dataset.check];el.addEventListener('change',()=>{state.checks[el.dataset.check]=el.checked;persist();});});
 document.addEventListener('input',e=>{if(e.target.dataset.note){state.notes[e.target.dataset.note]=e.target.value;persist();}});
 $('#timeline').innerHTML=data.timeline.map((t,i)=>`<button data-stage="${i}" data-jump="${t[2]}"><b>${t[0]} min</b><span>${t[1]}</span></button>`).join('');
 $('#sources').innerHTML=data.sources.filter(s=>s[1].startsWith('https://')).map(s=>`<a href="${esc(s[1])}" target="_blank" rel="noopener noreferrer">${esc(s[0])} ↗</a>`).join('');
 render();
 document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
 if(b.dataset.filter){state.preset='all';state.filter=b.dataset.filter;render();}
 if(b.dataset.preset){state.preset=b.dataset.preset;state.category='全部';state.filter='all';state.search='';search.value='';render();$('#questions').scrollIntoView({behavior:'smooth'});}
 if(b.dataset.category){state.preset='all';state.category=b.dataset.category;state.filter='all';render();$('#questions').scrollIntoView({behavior:'smooth'});}
 if(b.dataset.mark){const id=b.dataset.mark;state.marks[id]=state.marks[id]===b.dataset.value?'':b.dataset.value;persist();render();}
 if(b.dataset.listen){if(tracks)listen(b.dataset.listen);else toast('音频尚未就绪，请稍后刷新或先阅读答案。');}
 if(b.dataset.jump)jump(b.dataset.jump);
 });
 $('#blind').onchange=e=>{state.blind=e.target.checked;render();};
 search.oninput=e=>{state.search=e.target.value.trim().toLowerCase();render();};
 $('#simulate').onclick=()=>{simStart=Date.now();state.blind=true;$('#blind').checked=true;audio.pause();render();$('#simulation').hidden=false;jump('01');tick();toast('模拟开始：先独立回答，30 分钟后结束。');};
 $('#end-sim').onclick=()=>{simStart=null;$('#simulation').hidden=true;state.blind=false;$('#blind').checked=false;render();$$('.timeline button').forEach(b=>b.classList.remove('current'));toast('模拟结束，优先复盘卡住的三道题。');};
 function tick(){
  const remaining=(new Date(data.interviewAt).getTime()-Date.now())/1000;
  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const get=k=>parts.find(p=>p.type===k).value;const day=`${get('year')}-${get('month')}-${get('day')}`;
  const diff=Math.round((Date.parse(data.interviewAt.slice(0,10)+'T00:00:00Z')-Date.parse(day+'T00:00:00Z'))/86400000);
  $('#interview-label').textContent=diff===1?'明天 10:00，':diff===0?'今天 10:00，':'11 月 17 日 10:00，';
  $('#countdown').textContent=remaining>0?`距面试 ${Math.floor(remaining/3600)} 时 ${Math.floor(remaining%3600/60)} 分`:'11 月 17 日 · 10:00';
  if(simStart!==null){const elapsed=(Date.now()-simStart)/1000;let idx=data.timeline.map(t=>t[3]).findIndex(x=>elapsed<x);$('#sim-clock').textContent=format(Math.max(0,Math.ceil(1800-elapsed)));$('#sim-stage').textContent=idx<0?'时间到，请做简短收尾':data.timeline[idx][1];$$('.timeline button').forEach((b,i)=>b.classList.toggle('current',i===idx));if(elapsed>=1800){simStart=null;toast('30 分钟结束，记录三个待改进点。');}}
 }
 tick();setInterval(tick,1000);
 const ar=await fetch('audio-manifest.json?v=fullstack-20261117-v3');if(!ar.ok)throw new Error('音频文件尚未就绪');tracks=await ar.json();if(state.audioRevision!==tracks.core.revision){state.positions={};state.audioRevision=tracks.core.revision;state.track='sprint';}
 const speeds=[...$('#speed').options].map(o=>Number(o.value));if(!speeds.includes(state.rate))state.rate=1;$('#speed').value=String(state.rate);
 $('#track').onchange=e=>{const playing=!audio.paused;useTrack(e.target.value);if(playing)play();};
 $('#speed').onchange=e=>{state.rate=Number(e.target.value);audio.playbackRate=state.rate;persist();mediaState();};
 $('#start-sprint').onclick=()=>{useTrack('sprint',0);play();};
 $('#start-core').onclick=()=>{useTrack('core',0);play();};
 $('#back').onclick=()=>{audio.currentTime=Math.max(0,audio.currentTime-15);};$('#forward').onclick=()=>{audio.currentTime=Math.min(audio.duration||0,audio.currentTime+15);};
 $('#prev').onclick=()=>chapterMove(-1);$('#next').onclick=()=>chapterMove(1);
 audio.addEventListener('loadedmetadata',()=>{applySeek();audio.playbackRate=state.rate;mediaState();});audio.addEventListener('canplay',applySeek);
 audio.addEventListener('timeupdate',()=>{const chapter=chapters.find(c=>audio.currentTime>=c.start&&audio.currentTime<c.end);if(chapter&&chapter.id!==currentId){currentId=chapter.id;const q=data.questions.find(x=>x.id===currentId);$('#now-title').textContent=`${currentId} · ${q.title}`;$$('.card').forEach(el=>el.classList.toggle('playing',el.id==='q-'+currentId));if('mediaSession'in navigator&&'MediaMetadata'in window)navigator.mediaSession.metadata=new MediaMetadata({title:q.title,artist:'沪上阿姨 · 面试冲刺',album:tracks[state.track].title});}
 if(Date.now()-lastSaved>3000){savePosition();mediaState();lastSaved=Date.now();}});
 audio.addEventListener('pause',()=>{savePosition();mediaState();});audio.addEventListener('play',mediaState);audio.addEventListener('ended',()=>{state.positions[state.track]=0;persist();toast('这一轮听完了，挑三道题脱稿复述。');});audio.addEventListener('error',()=>{$('#audio-note').textContent='音频加载失败，请检查网络后刷新，或下载 MP3。';});
 if('mediaSession'in navigator){const actions={play:()=>play(),pause:()=>audio.pause(),seekbackward:d=>{audio.currentTime=Math.max(0,audio.currentTime-(d.seekOffset||15));},seekforward:d=>{audio.currentTime=Math.min(audio.duration,audio.currentTime+(d.seekOffset||15));},seekto:d=>{if(Number.isFinite(d.seekTime))audio.currentTime=d.seekTime;},previoustrack:()=>chapterMove(-1),nexttrack:()=>chapterMove(1)};for(const [name,fn]of Object.entries(actions)){try{navigator.mediaSession.setActionHandler(name,fn);}catch{}}}
 document.addEventListener('visibilitychange',()=>{if(document.hidden)savePosition();});window.addEventListener('pagehide',savePosition);
 useTrack(state.track);
}catch(e){$('#audio-note').textContent=e.message;toast(e.message);if(!data){$('.library').insertAdjacentHTML('beforeend','<p>加载失败，请刷新重试。</p>');}}
})();
