// Keep file bytes out of the autosaved text, model prompts, audio and local drafts.
const maxBytes = 100 * 1024 * 1024;
const types = {
  image: /\.(png|jpe?g|gif|webp|bmp|avif)$/i,
  pdf: /\.pdf$/i, docx: /\.docx$/i, doc: /\.doc$/i,
  markdown: /\.(md|markdown|mdown)$/i,
  text: /\.(txt|text|log|csv|tsv|jsonl?|xml|yml|yaml|ini|toml|sql|py|java|html?|css|js|ts|sh|go|properties)$/i
};
const kind=file=>Object.keys(types).find(k=>types[k].test(file.name));
const reference=id=>'![图片](attachment:'+id+')';
const pattern=/!\[图片\]\(attachment:([a-zA-Z0-9-]+)\)/g;
export const withoutImages=text=>text.replace(pattern,'[图片]');
export function noteFiles(api, body, ensureSaved, toast, insertAt, onRemove) {
  const add = document.querySelector('#file-add');
  const input = document.querySelector('#file-input');
  const list = document.querySelector('#file-list');
  const status = document.querySelector('#file-status');
  const count = document.querySelector('#file-count');
  const hint = document.querySelector('#file-hint');
  const pending = new Map();
  let active, pickerId, generation = 0, viewer;
  let images = new Map();
  const reading=document.querySelector('#preview');
  const host=document.querySelector('#file-viewer');

  function close(){
    viewer?.abort();
    viewer=null;
    host.replaceChildren();
  }
  async function previewFile(id,file) {
    close();
    const task=viewer=new AbortController();
    try {
      const {openPreview}=await import('/account/note-preview.js?v=2');
      if(!task.signal.aborted) await openPreview(host,file,fileUrl(id,file.id),kind(file),task.signal,close,
        active.deleted ? undefined : ()=>remove(id,file));
    } catch {
      if(!task.signal.aborted) {close();toast('无法打开预览，请刷新或下载原件。');}
    }
  }

  function picture(id,file) {
    const button=document.createElement('button');
    button.type='button';
    button.className='note-picture';
    button.setAttribute('aria-label','查看图片 '+file.name);
    const img=document.createElement('img');
    img.alt='笔记图片';
    img.draggable=false;
    // Some browsers cannot display the original octet-stream download directly.
    img.onerror=async()=>{
      img.onerror=null;
      try {
        const response=await fetch(fileUrl(id,file.id),{cache:'no-store',credentials:'same-origin'});
        if(!response.ok) throw Error();
        const type=file.name.split('.').pop().toLowerCase().replace(/^jpg$/,'jpeg');
        const blob=new Blob([await response.arrayBuffer()],{type:'image/'+type});
        const src=URL.createObjectURL(blob);
        try {img.src=src;await img.decode();}
        finally {URL.revokeObjectURL(src);}
      } catch {button.textContent='图片加载失败，点击重试';}
    };
    img.loading='lazy';
    img.src=fileUrl(id,file.id);
    button.append(img);
    button.onclick=()=>previewFile(id,file);
    return button;
  }

  function updatePictures(loading=false){
    body.displayImages(pattern,key=>{
      const file=images.get(key);
      if(file) return picture(active.id,file);
      const message=document.createElement('span');
      message.className='picture-status';
      message.textContent=loading?'图片加载中…':'图片不可用';
      return message;
    });
  }
  function read(text){
    reading.replaceChildren();
    if(reading.hidden) return;
    let offset=0;
    for(const match of text.matchAll(pattern)){
      const file=images.get(match[1]);
      reading.append(text.slice(offset,match.index),file ? picture(active.id,file) : '[图片不可用]');
      offset=match.index+match[0].length;
    }
    reading.append(text.slice(offset)||(!text?'这条笔记还没有内容。':''));
  }
  function insertPictures(id,files,at){
    if(active?.id!==id || active.deleted || !body.release(at)){
      toast('图片已存入原笔记附件，可点「插入」加入正文。');
      return false;
    }
    for(const file of files) images.set(file.id,file);
    const moved=body.selectionStart!==at.start || body.selectionEnd!==at.end;
    insertAt(files.map(file=>reference(file.id)).join('\n'),at.start,at.end,moved);
    return true;
  }

  function size(bytes) {
    if (bytes < 1024) return bytes + ' B';
    return bytes < 1048576 ? (bytes/1024).toFixed(1)+' KB' : (bytes/1048576).toFixed(1)+' MB';
  }

  function fileUrl(id,fileId='') {
    return api+'/'+encodeURIComponent(id)+'/attachments'+(fileId?'/'+encodeURIComponent(fileId):'');
  }

  async function request(id, fileId='', options={}) {
    const path = fileUrl(id,fileId);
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
          response.status===413 ? '单个附件不能超过 100 MB。' : '附件操作失败，请检查登录状态并刷新重试。');
      }
      if (response.status===204) return;
      return response.json();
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

  function render(id, files, loading=false) {
    images=new Map(files.filter(f=>kind(f)==='image').map(f=>[f.id,f]));
    updatePictures(loading);
    read(body.value);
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
      if(images.has(file.id)) row.append(picture(id,file));
      row.append(label);
      function button(text, handler){
        const b=document.createElement('button');
        b.type='button';
        b.textContent=text;
        b.setAttribute('aria-label',text+' '+file.name);
        b.onclick=handler;
        row.append(b);
      }
      if(images.has(file.id) && !active.deleted) button('插入',()=>insertAt(reference(file.id),body.selectionStart,body.selectionEnd));
      if(kind(file)) button('预览',()=>previewFile(id,file));
      const link=document.createElement('a');
      link.href=fileUrl(id,file.id);
      link.textContent='下载';
      link.setAttribute('aria-label','下载 '+file.name);
      row.append(link);
      if (!active.deleted) button('删除原件',()=>remove(id,file));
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
    close();
    ++generation;
    active=note && {id:note.id,deleted:!!note.deleted};
    if (!active) return;
    add.hidden=active.deleted;
    hint.textContent=active.deleted?'恢复笔记后可以增删附件':'可多选 · 单个不超过 100 MB · 支持 PDF、Word、文本和图片预览';
    notice();
    render(note.id,[],!!note.revision);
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

  async function upload(id,files,at) {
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
    const errors=[], uploaded=[];
    for (const [index,file] of files.entries()) {
      const label='正在上传 '+(index+1)+' / '+files.length+' · '+file.name;
      progress(id,label);
      try {
        if (!file.size) throw Error('不能上传空文件。');
        if (file.size>maxBytes) throw Error('超过 100 MB。');
        uploaded.push(await send(id,file,label));
      } catch (error) { errors.push(file.name+' · '+error.message); }
    }
    const inserted=at && uploaded.length && insertPictures(id,uploaded,at);
    const message=inserted ? '已插入图片，点击图片可放大。'
      : '已上传 '+uploaded.length+' / '+files.length+' 个文件';
    await finish(id,[message,...errors].join('\n'),!!errors.length);
  }

  // Reset the idle timeout on progress so a slow connection can finish a large file.
  function send(id,file,label) {
    return new Promise((resolve,reject)=>{
      const xhr=new XMLHttpRequest();
      xhr.open('POST',fileUrl(id));
      xhr.setRequestHeader('X-Account-Request','1');
      xhr.setRequestHeader('Content-Type','application/octet-stream');
      xhr.setRequestHeader('X-File-Name',encodeURIComponent(file.name));
      xhr.responseType='json';
      let timer;
      function resetTimer(){
        clearTimeout(timer);
        timer=setTimeout(()=>xhr.abort(),300000);
      }
      xhr.upload.onprogress=event=>{
        resetTimer();
        const pct=Math.floor(100*event.loaded/file.size);
        progress(id,label+(pct>=100?' · 正在保存…':' · '+pct+'%'));
      };
      xhr.onload=()=>{
        if (xhr.status===201 && xhr.response?.id) return resolve(xhr.response);
        const detail=xhr.response?.detail;
        reject(Error(typeof detail==='string' ? detail :
          xhr.status===413 ? '单个附件不能超过 100 MB。' : '上传失败，请刷新后核对登录状态和附件列表。'));
      };
      xhr.onabort=xhr.onerror=()=>reject(Error('网络异常，请刷新附件列表核对结果后再试。'));
      xhr.onloadend=()=>clearTimeout(timer);
      xhr.send(file);
      resetTimer();
    });
  }

  async function remove(id,file) {
    if(active?.id!==id || active.deleted || pending.has(id)) return;
    const used=body.value.includes(reference(file.id));
    if (!window.confirm('从服务器永久删除「'+file.name+'」的原件？此操作无法撤销。'+
        (used?'正文中所有引用这张图片的位置也会移除。':''))) return;
    close();
    progress(id,'正在删除服务器原件…');
    try {
      await request(id,file.id,{method:'DELETE'});
      const synced=await onRemove(id,reference(file.id));
      await finish(id,synced===false ? '服务器原件已删除，正文更改尚未同步，请检查保存状态。'
        : '已从服务器删除原件 '+file.name,synced===false);
    } catch (error) { await finish(id,error.message,true); }
  }

  add.onclick=()=>{ pickerId=active.id; input.click(); };
  input.onchange=()=>{
    const files=Array.from(input.files);
    input.value='';
    if (active?.id!==pickerId || active.deleted) return toast('笔记已切换，请重新选择文件。');
    void upload(pickerId,files);
  };
  function pasteImages(id,blobs,at){
    if(active?.id!==id || active.deleted || !reading.hidden) return;
    if(pending.has(id)) return toast('请等当前上传完成后再粘贴。');
    const files=blobs.map((blob,i)=>{
      const type=blob.type.toLowerCase();
      if(!/^image\/(png|jpe?g|gif|webp|bmp|avif)$/.test(type)) return null;
      const ext=type.split('/')[1].replace('jpeg','jpg');
      const name='粘贴图片-'+Date.now()+'-'+(i+1)+'.'+ext;
      return new File([blob],name,{type});
    }).filter(Boolean);
    if(!files.length) return toast('未读取到图片，请复制截图或选择图片上传。');
    void upload(id,files,at);
  }
  body.onPaste(event=>{
    if(body.readOnly || !event.clipboardData) return;
    const images=Array.from(event.clipboardData.files).filter(f=>f.type.startsWith('image/'));
    if(!images.length) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if(!pending.has(active.id)) pasteImages(active.id,images,body.mark());
    else toast('请等当前上传完成后再粘贴。');
  });
  document.querySelector('#paste-image').onclick=async()=>{
    if(pending.has(active.id)) return toast('请等当前上传完成后再粘贴。');
    const id=active.id,at=body.mark();
    try {
      const items=await navigator.clipboard.read();
      const images=[];
      for(const item of items){
        const format=item.types.find(t=>t.startsWith('image/'));
        if(format) images.push(await item.getType(format));
      }
      pasteImages(id,images,at);
    } catch {
      body.focus();
      toast('请在正文按 Ctrl / ⌘ + V 或长按粘贴图片。');
    }
  };
  return {show,read};
}
