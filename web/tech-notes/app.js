'use strict';
(async () => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const API = '/api/tech-notes', KEY = 'tech-notes-mysql-drafts-v1';
  let notes = new Map(), drafts = {}, selected = '', trash = false, preview = false;
  let loading = true, importing = false, toastTimer;
  const busy = new Set(), errors = {}, conflicts = {}, timers = new Map();
  try { const raw = JSON.parse(localStorage.getItem(KEY) || '{}'); for (const [id,d] of Object.entries(raw)) if (d && d.id===id && typeof d.title==='string' && typeof d.body==='string' && Number.isInteger(d.revision) && d.revision>=0) drafts[id]=d; } catch {}
  const date = value => value ? new Date(value).toLocaleString('zh-CN', {hour12:false}) : '尚未同步';
  const fields = n => ({revision:n.revision,title:n.title,body:n.body,deleted:!!n.deleted});
  const same = (a,b) => a && b && a.title===b.title && a.body===b.body && !!a.deleted===!!b.deleted;
  function toast(s) { $('#toast').textContent=s; $('#toast').classList.add('show'); clearTimeout(toastTimer); toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),4000); }
  function persist() { try { localStorage.setItem(KEY,JSON.stringify(drafts)); return true; } catch { $('#notice').hidden=false; $('#notice').textContent='本机草稿备份失败。请保持此页打开，重试云端保存或导出备份。'; return false; } }
  async function request(path='', options={}) {
    const controller = new AbortController(), timer = setTimeout(()=>controller.abort(),15000);
    try {
      const r = await fetch(API+path, {credentials:'same-origin',cache:'no-store',...options,headers:{'Content-Type':'application/json',...options.headers},signal:controller.signal});
      let payload; try { payload=await r.json(); } catch { payload={}; }
      if (!r.ok) { const e=new Error(r.status===401?'登录已失效，请刷新并重新登录。':r.status===409?'云端已有更新，未覆盖。':`保存失败（${r.status}），草稿仍保留。`); e.status=r.status; e.current=payload.detail?.current; throw e; }
      return payload;
    } finally { clearTimeout(timer); }
  }
  function current(id=selected) { return drafts[id] || notes.get(id); }
  function all() { const m=new Map(notes); Object.values(drafts).forEach(d=>m.set(d.id,d)); return [...m.values()]; }
  function list() {
    const q=$('#search').value.trim().toLowerCase();
    const rows=all().filter(n=>!!n.deleted===trash && (!q||(n.title+' '+n.body).toLowerCase().includes(q))).sort((a,b)=>String(b.localUpdatedAt||b.updatedAt||'').localeCompare(String(a.localUpdatedAt||a.updatedAt||''))||a.id.localeCompare(b.id));
    $('#count').textContent=loading?'正在读取…':`${rows.length} 条${trash?'已删除':'笔记'}`;
    $('#trash').classList.toggle('active',trash); $('#trash').setAttribute('aria-pressed',String(trash));
    $('#list').innerHTML=rows.length?rows.map(n=>`<button class="note-item ${n.id===selected?'selected':''}" data-id="${esc(n.id)}"><strong>${esc(n.title||'未命名笔记')}${drafts[n.id]?'<span class="draft-tag">待同步</span>':''}</strong><span class="excerpt">${esc(n.body.replace(/\s+/g,' ').slice(0,70)||'还没有内容')}</span><span class="time">${esc(date(n.localUpdatedAt||n.updatedAt))}</span></button>`).join(''):`<p class="empty-list">${loading?'正在读取云端笔记…':q?'没有找到相关笔记':trash?'回收站是空的':'还没有笔记，点“新建笔记”开始。'}</p>`;
  }
  function status() {
    const n=current(); if (!n) return;
    const message=conflicts[selected]?'版本冲突：草稿已保留':busy.has(selected)?'正在保存到 MySQL…':errors[selected]?'尚未同步 · 草稿在本机':drafts[selected]?'待保存到云端…':'✓ 已保存到 MySQL';
    $('#save-state').textContent=message; $('#save-state').classList.toggle('error',!!errors[selected]||!!conflicts[selected]);
    $('#retry').hidden=!errors[selected]||!!conflicts[selected]; $('#conflict').hidden=!conflicts[selected];
    $('#chars').textContent=`${n.body.length.toLocaleString()} 字`;
    $('#dates').textContent=`创建：${date(n.createdAt)} · 云端更新：${date(notes.get(selected)?.updatedAt)}${n.deleted?' · 位于回收站，可恢复':''}`;
    $('#delete').textContent=n.deleted?'恢复笔记':'移到回收站';
    $('#title').readOnly=!!n.deleted; $('#body').readOnly=!!n.deleted; $('#bullet').disabled=!!n.deleted;
  }
  function editor(fill=true) {
    const n=current(); $('#welcome').hidden=!!n; $('#editor').hidden=!n;
    if (!n) return;
    if (fill) { $('#title').value=n.title; $('#body').value=n.body; }
    $('#body').hidden=preview; $('#preview').hidden=!preview; $('#preview').textContent=n.body||'这条笔记还没有内容。';
    $('#preview-toggle').textContent=preview?'继续编辑':'阅读预览'; $('#preview-toggle').setAttribute('aria-pressed',String(preview));
    status();
  }
  function choose(id) { if (selected && drafts[selected]) void save(selected); selected=id; preview=false; list(); editor(); }
  function makeDraft(id=selected) {
    if (!drafts[id]) drafts[id]={...notes.get(id),localUpdatedAt:new Date().toISOString()};
    return drafts[id];
  }
  function schedule(id) { clearTimeout(timers.get(id)); timers.set(id,setTimeout(()=>void save(id),900)); }
  function edit() { const d=makeDraft(); d.title=$('#title').value; d.body=$('#body').value; d.localUpdatedAt=new Date().toISOString(); delete errors[selected]; persist(); list(); status(); schedule(selected); }
  async function save(id) {
    clearTimeout(timers.get(id));
    if (!drafts[id] || busy.has(id) || conflicts[id]) return false;
    const snapshot={...drafts[id]}; busy.add(id); delete errors[id]; if (selected===id) status();
    try {
      let record;
      try { record=await request('/'+id,{method:'PUT',body:JSON.stringify(fields(snapshot))}); }
      catch(e) { if(e.status===409 && same(e.current,snapshot)) record=e.current; else throw e; }
      notes.set(id,record);
      if (same(drafts[id],snapshot)) delete drafts[id];
      else if (drafts[id]) drafts[id].revision=record.revision;
      persist(); list(); if(selected===id) editor(false); return true;
    } catch(e) {
      errors[id]=e.message||'网络异常'; if(e.status===409 && e.current) conflicts[id]=e.current;
      if(selected===id) { status(); if(!conflicts[id]) toast(e.name==='AbortError'?'保存超时，草稿已保留，可重试。':e.message||'网络暂不可用，草稿已保留。'); }
      return false;
    } finally {
      busy.delete(id); if(selected===id) status();
      if(drafts[id] && !errors[id] && !conflicts[id]) schedule(id);
    }
  }
  function newNote() {
    const id=crypto.randomUUID(), now=new Date().toISOString();
    drafts[id]={id,title:'',body:'',revision:0,deleted:false,createdAt:now,localUpdatedAt:now};
    trash=false; $('#search').value=''; persist(); choose(id); $('#title').focus(); schedule(id);
  }
  async function refresh() {
    $('#refresh').disabled=true;
    try {
      const rows=await request('?include_deleted=true'); notes=new Map(rows.map(n=>[n.id,n]));
      for (const [id,d] of Object.entries(drafts)) {
        const cloud=notes.get(id);
        if (same(d,cloud)) {delete drafts[id]; delete errors[id]; delete conflicts[id];}
        else if(cloud && d.revision!==cloud.revision) conflicts[id]=cloud;
      }
      persist(); loading=false; $('#notice').hidden=true;
      if(!selected) selected=all().filter(n=>!n.deleted).sort((a,b)=>String(b.localUpdatedAt||b.updatedAt||'').localeCompare(String(a.localUpdatedAt||a.updatedAt||'')))[0]?.id||'';
      list(); editor();
      for(const id of Object.keys(drafts)) if(!conflicts[id]) void save(id);
    } catch(e) {
      loading=false; $('#notice').hidden=false; $('#notice').textContent=(e.status===401?e.message:'暂时无法读取云端，仅显示本机草稿。请检查网络后点“刷新”。');
      if(!selected) selected=Object.keys(drafts)[0]||''; list(); editor();
    } finally { $('#refresh').disabled=false; }
  }
  function download(data,name) { const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})); const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000); }
  function listenNotes(items) {
    const chapters=items.filter(n=>!n.deleted).map(n=>({label:n.title||'未命名笔记',text:(n.title||'未命名笔记')+'。\n'+n.body}));
    void BackgroundAudio.play({title:items.length===1?(items[0].title||'技术笔记'):'我的技术名词笔记',chapters});
  }
  $('#listen-note').onclick=()=>{const n=current();if(n)listenNotes([n]);};
  $('#listen-all').onclick=()=>listenNotes(all());
  BackgroundAudio.setReader(()=>{const n=current();return {title:n?.title||'技术笔记',chapters:n?[{label:n.title||'未命名笔记',text:(n.title||'未命名笔记')+'。\n'+n.body}]:[]};});
  $('#new').onclick=$('#first-note').onclick=newNote;
  $('#search').oninput=list; $('#list').onclick=e=>{const b=e.target.closest('[data-id]');if(b)choose(b.dataset.id);};
  $('#title').oninput=$('#body').oninput=edit;
  $('#preview-toggle').onclick=()=>{preview=!preview;editor(false);};
  $('#bullet').onclick=()=>{const el=$('#body');if(preview){preview=false;editor(false);}el.focus();const start=el.value.lastIndexOf('\n',el.selectionStart-1)+1;el.setRangeText('- ',start,start,'end');edit();};
  $('#body').onkeydown=e=>{if(e.key==='Tab'&&!e.shiftKey){e.preventDefault();const el=e.target;el.setRangeText('  ',el.selectionStart,el.selectionEnd,'end');edit();}};
  document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='s'){e.preventDefault();if(selected)void save(selected);}});
  $('#retry').onclick=()=>void save(selected);
  $('#refresh').onclick=async()=>{if(busy.size){toast('正在保存，请稍后刷新。');return;}for(const id of Object.keys(drafts)) await save(id); await refresh();};
  $('#trash').onclick=()=>{if(selected&&drafts[selected])void save(selected);trash=!trash;selected=all().find(n=>!!n.deleted===trash)?.id||'';list();editor();};
  $('#delete').onclick=async()=>{const id=selected,d=makeDraft();d.deleted=!d.deleted;d.localUpdatedAt=new Date().toISOString();persist();list();editor(false);const deleted=d.deleted;await save(id);if(!drafts[id]){selected=all().find(n=>!!n.deleted===trash)?.id||'';list();editor();toast(deleted?'已移到回收站，可随时恢复。':'笔记已恢复。');}};
  $('#keep-copy').onclick=()=>{const id=selected,old={...drafts[id]},cloud=conflicts[id];notes.set(id,cloud);delete drafts[id];delete conflicts[id];delete errors[id];const copy=crypto.randomUUID();drafts[copy]={...old,id:copy,title:old.title.slice(0,192)+'（本机副本）',revision:0,deleted:false,createdAt:new Date().toISOString(),localUpdatedAt:new Date().toISOString()};selected=copy;trash=false;persist();list();editor();void save(copy);};
  $('#use-cloud').onclick=()=>{const id=selected;notes.set(id,conflicts[id]);delete drafts[id];delete conflicts[id];delete errors[id];persist();list();editor();};
  $('#export').onclick=()=>download({format:'tech-notes-v1',exportedAt:new Date().toISOString(),notes:all().filter(n=>!n.deleted).map(n=>({title:n.title,body:n.body,createdAt:n.createdAt,updatedAt:n.localUpdatedAt||n.updatedAt}))},`技术名词笔记-${new Date().toLocaleDateString('en-CA')}.json`);
  $('#import').onclick=()=>$('#import-file').click();
  $('#import-file').onchange=async e=>{
    const file=e.target.files[0];if(!file||importing)return;importing=true;$('#import').disabled=true;
    try {
      if(file.size>5*1024*1024)throw Error('导入文件不能超过 5 MB。');
      const data=JSON.parse(await file.text());
      if(data.format!=='tech-notes-v1'||!Array.isArray(data.notes)||data.notes.length>1000||!data.notes.every(n=>n&&typeof n.title==='string'&&n.title.length<=200&&typeof n.body==='string'&&n.body.length<=200000))throw Error('笔记文件格式不正确，请使用本页导出的 JSON。');
      let count=0;const seen=new Set(all().filter(n=>!n.deleted).map(n=>JSON.stringify([n.title,n.body])));
      for(const n of data.notes){const signature=JSON.stringify([n.title,n.body]);if(seen.has(signature))continue;seen.add(signature);const id=crypto.randomUUID(),now=new Date().toISOString();drafts[id]={id,title:n.title,body:n.body,revision:0,deleted:false,createdAt:now,localUpdatedAt:now};persist();count++;selected=id;}
      trash=false;$('#search').value='';list();editor();
      // 原始内容先全部进入本机草稿，再逐项同步；中途失败不会丢掉剩余导入项。
      for(const id of Object.keys(drafts)){if(!await save(id))break;}
      toast(`已新增 ${count} 条；重复内容跳过。待同步记录会显示在列表中。`);
    }catch(err){toast(err instanceof SyntaxError?'JSON 无法解析，已有笔记未改变。':err.message);}finally{importing=false;$('#import').disabled=false;e.target.value='';}
  };
  window.addEventListener('online',()=>{for(const id of Object.keys(drafts))void save(id);});
  window.addEventListener('pagehide',persist);
  list();await refresh();
})();
