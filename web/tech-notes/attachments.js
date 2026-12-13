// Keep file bytes out of the autosaved text, model prompts, audio and local drafts.
export function noteFiles(api, ensureSaved, toast) {
  const add = document.querySelector('#file-add');
  const input = document.querySelector('#file-input');
  const list = document.querySelector('#file-list');
  const status = document.querySelector('#file-status');
  const count = document.querySelector('#file-count');
  const hint = document.querySelector('#file-hint');
  const pending = new Map();
  let active, pickerId, generation = 0;

  function size(bytes) {
    if (bytes < 1024) return bytes + ' B';
    return bytes < 1048576 ? (bytes/1024).toFixed(1)+' KB' : (bytes/1048576).toFixed(1)+' MB';
  }

  async function request(id, fileId='', options={}) {
    const path = api+'/'+encodeURIComponent(id)+'/attachments'+(fileId?'/'+encodeURIComponent(fileId):'');
    const controller = new AbortController();
    const timer = setTimeout(()=>controller.abort(), 90000);
    try {
      const response = await fetch(path, {
        credentials:'same-origin', cache:'no-store', ...options, signal:controller.signal,
        headers:{'X-Account-Request':'1', ...options.headers}
      });
      if (!response.ok) {
        const body = await response.json().catch(()=>null);
        throw Error(typeof body?.detail === 'string' ? body.detail :
          response.status===413 ? '单个附件不能超过 10 MB。' : '附件操作失败，请检查登录状态并刷新重试。');
      }
      if (response.status===204) return;
      return fileId ? response.blob() : response.json();
    } catch (error) {
      if (error.name==='AbortError' || error instanceof TypeError) {
        throw Error('网络异常，请刷新附件列表核对结果后再试。');
      }
      throw error;
    } finally { clearTimeout(timer); }
  }

  function notice(text='', failed=false) {
    status.textContent=text;
    status.classList.toggle('file-error',failed);
  }

  function actions() {
    const waiting=pending.has(active?.id);
    add.disabled=waiting;
    list.querySelectorAll('button').forEach(button=>button.disabled=waiting);
    if (waiting) notice(pending.get(active.id));
  }

  function render(id, files) {
    list.replaceChildren();
    count.textContent=files.length ? String(files.length) : '';
    for (const file of files) {
      const row=document.createElement('li');
      const label=document.createElement('div');
      const title=document.createElement('strong');
      title.textContent=file.name;
      const details=document.createElement('small');
      details.textContent=size(file.size)+' · '+new Date(file.createdAt).toLocaleString('zh-CN',{hour12:false});
      label.append(title,details);
      row.append(label);
      function button(text, handler){
        const b=document.createElement('button');
        b.type='button';
        b.textContent=text;
        b.setAttribute('aria-label',text+' '+file.name);
        b.onclick=handler;
        row.append(b);
      }
      button('下载',()=>download(id,file));
      if (!active.deleted) button('删除',()=>remove(id,file));
      list.append(row);
    }
    actions();
  }

  async function load(id, message='', failed=false) {
    if (active?.id!==id) return;
    const seq=++generation;
    try {
      const rows=await request(id);
      if (seq!==generation) return;
      render(id,rows);
      if (!pending.has(id)) notice(message,failed);
    } catch (error) {
      if (seq===generation) notice([message,error.message,'点击笔记列表的“刷新”重试。'].join(' '),true);
    }
  }

  function show(note, refresh) {
    if (!refresh && note?.id===active?.id && note?.deleted===active?.deleted) return;
    ++generation;
    active=note && {id:note.id,deleted:!!note.deleted};
    if (!active) return;
    add.hidden=active.deleted;
    hint.textContent=active.deleted?'恢复笔记后可以增删附件':'可多选 · 单个不超过 10 MB';
    notice();
    render(note.id,[]);
    if (note.revision && !pending.has(note.id)) void load(note.id);
  }

  function progress(id,text) {
    pending.set(id,text);
    if (active?.id===id) actions();
  }

  async function finish(id,text,failed=false) {
    pending.delete(id);
    if (active?.id!==id) return toast(text);
    actions();
    notice(text,failed);
    await load(id,text,failed);
  }

  async function upload(id,files) {
    if (!files.length || pending.has(id)) return;
    progress(id,'正在准备上传…');
    try {
      await ensureSaved(id);
    } catch (error) {
      pending.delete(id);
      if (active?.id===id) { actions(); notice(error.message,true); }
      else toast(error.message);
      return;
    }
    const errors=[];
    for (const [index,file] of files.entries()) {
      progress(id,'正在上传 '+(index+1)+' / '+files.length+' · '+file.name);
      try {
        if (!file.size) throw Error('不能上传空文件。');
        if (file.size>10*1024*1024) throw Error('超过 10 MB。');
        await request(id,'',{method:'POST',body:file,headers:{
          'Content-Type':'application/octet-stream','X-File-Name':encodeURIComponent(file.name)
        }});
      } catch (error) { errors.push(file.name+' · '+error.message); }
    }
    await finish(id,['已上传 '+(files.length-errors.length)+' / '+files.length+' 个文件',...errors].join('\n'),!!errors.length);
  }

  async function download(id,file) {
    progress(id,'正在下载 '+file.name);
    try {
      const blob=await request(id,file.id);
      const a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      a.download=file.name;
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href),30000);
      await finish(id,'已开始下载 '+file.name);
    } catch (error) { await finish(id,error.message,true); }
  }

  async function remove(id,file) {
    if (!window.confirm('永久删除附件「'+file.name+'」？删除后无法恢复，笔记正文不受影响。')) return;
    progress(id,'正在删除附件…');
    try {
      await request(id,file.id,{method:'DELETE'});
      await finish(id,'已删除附件 '+file.name);
    } catch (error) { await finish(id,error.message,true); }
  }

  add.onclick=()=>{ pickerId=active.id; input.click(); };
  input.onchange=()=>{
    const files=Array.from(input.files);
    input.value='';
    if (active?.id!==pickerId || active.deleted) return toast('笔记已切换，请重新选择文件。');
    void upload(pickerId,files);
  };
  return {show};
}
