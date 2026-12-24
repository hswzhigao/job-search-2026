// Browser regression for personal files. All network traffic is mocked.
const {chromium}=require('playwright');
const fs=require('fs');
const assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({channel:'chrome'});
try {
const page=await browser.newPage({viewport:{width:1366,height:920}});
page.setDefaultTimeout(7000);
const errors=[];
page.on('pageerror',err=>errors.push(err.message));
const url='https://localhost';
const me={id:'user',username:'test',display_name:'测试'};
const notes=new Map(), attachments=new Map();
let serial=0;
await page.route('**/*',async route=>{
 const req=route.request(), path=new URL(req.url()).pathname;
 if(path.startsWith('/api/workspace/notes/')){
   const [, , , , , noteId, part, id]=path.split('/');
   if(!noteId)return route.fulfill({json:[...notes.values()]});
   if(!part){
     assert.equal(req.method(),'PUT');
     const data=req.postDataJSON();
     const note={...data,id:noteId,revision:data.revision+1,updatedAt:new Date().toISOString()};
     notes.set(noteId,note);
     return route.fulfill({json:note});
   }
   assert(notes.has(noteId));
   const store=attachments.get(noteId)||new Map();
   attachments.set(noteId,store);
   if(req.method()==='POST'){
      const name=decodeURIComponent(req.headers()['x-file-name']);
      const body=req.postDataBuffer();
      const info={id:String(++serial),name,size:body.length,createdAt:new Date().toISOString()};
      if(name==='slow.txt'||name.startsWith('粘贴图片'))await new Promise(resolve=>setTimeout(resolve,450));
      store.set(info.id,{info,body});
      return route.fulfill({json:info,status:201});
   }
   if(req.method()==='DELETE'){
     store.delete(id);
     return route.fulfill({status:204});
   }
   if(id)return route.fulfill({body:store.get(id).body,headers:{
     'content-type':'application/octet-stream',
     'x-content-type-options':'nosniff',
     'content-security-policy':"default-src 'none'; sandbox",
     'content-disposition':"attachment; filename*=UTF-8''"+encodeURIComponent(store.get(id).info.name)
   }});
   return route.fulfill({json:[...store.values()].map(f=>f.info)});
 }
 if(path.startsWith('/api/'))return route.fulfill({json:path.endsWith('/me')?me:{modules:[],user:me}});
 const file='web'+path.replace('/account/','/account/dist/')+(path.endsWith('/')?'index.html':'');
 return fs.existsSync(file)?route.fulfill({path:file}):route.fulfill({status:404});
});
const fileName='面试 笔记+示例.txt', bytes=Buffer.from('test\u0000内容');
const files=page.locator('#file-list li');
const waitCount=async n=>page.waitForFunction(k=>document.querySelectorAll('#file-list li').length===k,n);
await page.goto(url+'/tech-notes/');
await page.waitForSelector('#first-note');
await page.waitForFunction(()=>document.querySelector('#count').textContent.includes('0 条'));
await page.click('#new');
assert((await page.innerText('#file-hint')).includes('100 MB'));
await page.fill('#title','检索实验');
await page.click('#body .cm-content');
await page.keyboard.insertText('观察分块效果');
const chooser=page.waitForEvent('filechooser');
await page.click('#file-add');
await (await chooser).setFiles([
  {name:fileName,mimeType:'text/plain',buffer:bytes},
  {name:'empty.txt',mimeType:'text/plain',buffer:Buffer.alloc(0)},
  {name:'二次记录.md',mimeType:'text/markdown',buffer:Buffer.from('## review')}
]);
await waitCount(2);
assert((await page.innerText('#file-status')).includes('空文件'));
// Supply a large File via the browser without copying 100 MB over the automation channel.
await page.evaluate(()=>{
  const add=document.querySelector('#file-add'),input=document.querySelector('#file-input');
  input.click=()=>{};
  add.click();
  delete input.click;
  const dt=new DataTransfer();
  const mb=new Blob([new Uint8Array(1024*1024)]);
  dt.items.add(new File([...Array(100).fill(mb),'x'],'over.txt'));
  input.files=dt.files;
  input.dispatchEvent(new Event('change'));
});
await page.getByText(/超过 100 MB。/).waitFor();
assert.equal(await files.count(),2);
await page.reload();
await waitCount(2);
assert.equal(await page.innerText('#body .cm-content'),'观察分块效果');
const file=files.filter({hasText:fileName});
const downloading=page.waitForEvent('download');
await file.getByText('下载').click();
const item=await downloading;
assert.equal(item.suggestedFilename(),fileName);
assert.deepEqual(fs.readFileSync(await item.path()),bytes);
await page.waitForFunction(()=>!document.querySelector('#file-add').disabled);
if(url.includes('localhost'))await page.screenshot({path:'/tmp/note-files.png'});
await page.setViewportSize({width:390,height:844});
assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
if(url.includes('localhost'))await page.locator('.note-files').screenshot({path:'/tmp/note-files-mobile.png'});
await page.click('#delete');
await page.waitForSelector('#editor',{state:'hidden'});
await page.click('#trash');
await waitCount(2);
assert(await page.isHidden('#file-add'));
assert.equal(await files.getByText('删除原件').count(),0);
await page.click('#delete');
await page.waitForSelector('#editor',{state:'hidden'});
await page.click('#trash');
await waitCount(2);
page.once('dialog',d=>d.dismiss());
await file.getByText('删除原件').click();
assert.equal(await files.count(),2);
page.once('dialog',d=>d.accept());
await file.getByText('删除原件').click();
await waitCount(1);
await page.reload();
await waitCount(1);
assert.equal(await file.count(),0);
assert.equal(await page.innerText('#body .cm-content'),'观察分块效果');
console.log('new note, mixed batch, persisted download, trash/restore, cancel and delete, 390px OK');
const nextChooser=page.waitForEvent('filechooser');
await page.click('#file-add');
await (await nextChooser).setFiles({name:'slow.txt',mimeType:'text/plain',buffer:bytes});
await page.click('#new');
await page.fill('#title','另一条笔记');
await page.getByText('已上传 1 / 1 个文件',{exact:true}).waitFor();
assert.equal(await files.count(),0);
await page.locator('.note-item').filter({hasText:'检索实验'}).click();
await waitCount(2);
assert.equal(await files.filter({hasText:'slow.txt'}).count(),1);
const viewer=page.locator('#file-viewer dialog[open]');
const preview=async name=>{
  await page.getByRole('button',{name:'预览 '+name,exact:true}).click();
  await viewer.waitFor();
};
const close=async()=>{
  await viewer.getByRole('button',{name:/关闭/}).click();
  await viewer.waitFor({state:'detached'});
};
const addFiles=async data=>{
  const picking=page.waitForEvent('filechooser');
  await page.click('#file-add');
  await (await picking).setFiles(data);
};
const makeFile=(name,buffer)=>({name,buffer,mimeType:'application/octet-stream'});
const sheet=await browser.newPage();
await sheet.setContent('<p>Example 1</p><p style="break-before:page">Example 2</p>');
const pdf=await sheet.pdf();
await sheet.close();
const samples=[makeFile('sample.pdf',pdf),
  makeFile('example.txt',Buffer.from('第一段\n第二段')),
  makeFile('sample.md',Buffer.from('# 检索测试\n\n**正文**\n\n![测试](https://example.invalid/image.png)\n\n<img src=x onerror=alert(1)>')),
  makeFile('broken.docx',Buffer.from('bad')),
  makeFile('large.log',Buffer.from('a'.repeat(30000)+'末页内容')),
];
if(process.platform==='darwin'){
  const {execFileSync}=require('node:child_process');
  for(const type of ['doc','docx'])samples.push(makeFile('test.'+type,
    execFileSync('textutil',['-convert',type,'-format','txt','-stdin','-stdout'],{input:'Word 预览测试\nJava to AI 123\n第二段示例'})));
}
await addFiles(samples);
await page.getByRole('button',{name:'预览 sample.pdf',exact:true}).waitFor();
await preview('example.txt');
await viewer.locator('pre').waitFor();
assert.equal(await viewer.locator('pre').innerText(),'第一段\n第二段');
await close();
await preview('large.log');
await viewer.getByText('下一页').click();
assert.equal(await viewer.locator('pre').innerText(),'末页内容');
await close();
await preview('sample.md');
await viewer.locator('h1').waitFor();
assert.equal(await viewer.locator('h1').innerText(),'检索测试');
assert.equal(await viewer.locator('img').count(),0);
await viewer.getByText('查看源码').click();
assert((await viewer.locator('pre').innerText()).startsWith('# 检索测试'));
await close();
for(const file of samples.filter(f=>f.name.startsWith('test.'))){
  await preview(file.name);
  await viewer.getByText(/Java to AI 123/).first().waitFor();
  assert((await viewer.innerText()).includes('第二段示例'));
  await close();
}
await preview('broken.docx');
await viewer.getByText(/未能读取正文/).waitFor();
await close();
await preview('sample.pdf');
await viewer.getByLabel('PDF 第 1 页').waitFor();
await viewer.getByText('删除原件').waitFor();
await viewer.getByLabel('下一页').click();
await viewer.getByLabel('PDF 第 2 页').waitFor();
await viewer.getByLabel('放大').click();
await viewer.getByText('125%').waitFor();
await close();
console.log('text, restricted markdown, Word, malformed input, PDF pages and zoom OK');
await page.click('#new');
await page.fill('#title','粘贴图片测试');
await page.click('#body .cm-content');
await page.keyboard.insertText('前后');
await page.keyboard.press('ArrowLeft');
await page.evaluate(async()=>{
  const canvas=document.createElement('canvas');
  canvas.width=64;canvas.height=32;
  canvas.getContext('2d').fillRect(0,0,64,32);
  const blob=await new Promise(resolve=>canvas.toBlob(resolve));
  const data=new DataTransfer();
  data.items.add(new File([blob],'pic.png',{type:'image/png'}));
  const field=document.querySelector('#body .cm-content');
  field.dispatchEvent(new ClipboardEvent('paste',{clipboardData:data,cancelable:true,bubbles:true}));
});
await waitCount(1);
await page.waitForFunction(()=>document.querySelector('#file-list img')?.naturalWidth===64);
const inline='#body .note-picture img';
const seeImage=()=>page.waitForFunction(selector=>document.querySelector(selector)?.naturalWidth===64,inline);
await seeImage();
assert(!(await page.innerText('#body')).includes('attachment:'));
const placement=()=>page.locator(inline).evaluate(img=>{
  const line=img.closest('.cm-line');
  const before=document.createRange();
  before.selectNodeContents(line);
  before.setEndBefore(img.closest('button'));
  return [Array.from(line.parentNode.querySelectorAll('.cm-line')).indexOf(line),before.toString()];
});
assert.deepEqual(await placement(),[0,'前']);
const dimensions=await page.locator('#body .note-picture').boundingBox();
assert.equal(dimensions.width,64);
assert.equal(dimensions.height,32);
await page.keyboard.press('ArrowLeft');
await page.keyboard.insertText('左');
assert.deepEqual(await placement(),[0,'前左']);
await page.keyboard.press('Backspace');
await page.keyboard.press('ArrowRight');
await page.keyboard.press('Alt+ArrowLeft');
assert.deepEqual(await placement(),[0,'']);
await page.keyboard.press('Alt+ArrowRight');
assert.deepEqual(await placement(),[0,'前']);
await page.keyboard.insertText('右');
assert.equal(await page.locator('#body .cm-line').first().textContent(),'前右后');
await page.keyboard.press('Backspace');
await page.keyboard.press('Backspace');
await page.waitForSelector(inline,{state:'detached'});
assert.equal(await files.count(),1);
await page.keyboard.press('ControlOrMeta+z');
await seeImage();
await page.locator(inline).click();
await viewer.locator('img').waitFor();
await close();
await page.waitForFunction(()=>document.querySelector('#save-state').textContent.includes('已保存'));
await page.reload();
await waitCount(1);
await seeImage();
assert(!(await page.innerText('#body')).includes('attachment:'));
assert.equal(await page.locator('#body .cm-line').first().textContent(),'前后');
await page.click('#preview-toggle');
await page.waitForFunction(()=>document.querySelector('#preview img')?.naturalWidth===64);
await page.locator('#preview img').click();
await viewer.locator('img').waitFor();
await viewer.getByText('原始大小').click();
await page.evaluate(()=>{
  // Exercise the reader's ClipboardItem and paste-button paths without changing the OS clipboard.
  let saved=[];
  Object.defineProperty(navigator,'clipboard',{value:{
    write:async items=>{saved=items;},read:async()=>saved
  },configurable:true});
});
await viewer.getByText('复制图片').click();
await viewer.getByText('图片已复制').waitFor();
await close();
await page.click('#preview-toggle');
await page.locator(inline).click();
page.once('dialog',d=>d.dismiss());
await viewer.getByText('删除原件').click();
assert.equal(await files.count(),1);
page.once('dialog',d=>d.accept());
await viewer.getByText('删除原件').click();
await viewer.waitFor({state:'detached'});
await waitCount(0);
assert.equal(await page.innerText('#body .cm-content'),'前后');
await page.click('#body .cm-content');
await page.keyboard.press('End');
await page.click('#paste-image');
await page.focus('#body .cm-content');
await page.keyboard.insertText('继续输入');
await waitCount(1);
await seeImage();
assert.equal(await page.locator('#body .cm-line').first().textContent(),'前后继续输入');
assert(await page.locator(inline).evaluate(img=>img.closest('button').nextSibling.nextSibling.textContent.includes('继续输入')));
await page.keyboard.press('Enter');
await page.keyboard.press('Tab');
await page.keyboard.insertText('下一段');
await page.waitForFunction(()=>document.querySelector('#save-state').textContent.includes('已保存'));
await page.reload();
await seeImage();
assert.equal(await page.locator('#body .cm-line').last().textContent(),'  下一段');
await page.waitForFunction(()=>document.querySelector('#body .cm-content').innerText.includes('下一段'));
const dragToLine=async n=>{
  await page.locator('#body').scrollIntoViewIfNeeded();
  const line=await page.locator('#body .cm-line').nth(n).boundingBox();
  const image=await page.locator(inline).boundingBox();
  await page.mouse.move(image.x+12,image.y+12);
  await page.mouse.down();
  await page.mouse.move(line.x+1,line.y+line.height/2,{steps:8});
  await page.mouse.up();
};
await dragToLine(1);
assert.deepEqual(await placement(),[1,'']);
await page.keyboard.press('ControlOrMeta+z');
assert.deepEqual(await placement(),[0,'前后']);
await page.keyboard.press('ControlOrMeta+Shift+z');
assert.deepEqual(await placement(),[1,'']);
assert.equal(await viewer.count(),0);
await page.keyboard.press('Alt+ArrowUp');
assert.equal((await placement())[0],0);
await page.keyboard.press('Alt+ArrowDown');
assert.equal((await placement())[0],1);
await page.waitForFunction(()=>document.querySelector('#save-state').textContent.includes('已保存'));
await page.reload();
await seeImage();
assert.equal((await placement())[0],1);
console.log('inline size, four directions, drag and reload OK');
console.log('image paste, save, reload, inline preview, zoom and delete OK');
assert.deepEqual(errors,[]);
console.log('switch notes during upload OK');
} finally {await browser.close();}
})();
