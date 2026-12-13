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
      if(name==='slow.txt')await new Promise(resolve=>setTimeout(resolve,450));
      store.set(info.id,{info,body});
      return route.fulfill({json:info,status:201});
   }
   if(req.method()==='DELETE'){
     store.delete(id);
     return route.fulfill({status:204});
   }
   if(id)return route.fulfill({body:store.get(id).body});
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
await page.fill('#title','检索实验');
await page.fill('#body','观察分块效果');
const chooser=page.waitForEvent('filechooser');
await page.click('#file-add');
await (await chooser).setFiles([
  {name:fileName,mimeType:'text/plain',buffer:bytes},
  {name:'empty.txt',mimeType:'text/plain',buffer:Buffer.alloc(0)},
  {name:'二次记录.md',mimeType:'text/markdown',buffer:Buffer.from('## review')}
]);
await waitCount(2);
assert((await page.innerText('#file-status')).includes('空文件'));
await page.reload();
await waitCount(2);
assert.equal(await page.inputValue('#body'),'观察分块效果');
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
assert.equal(await files.getByText('删除').count(),0);
await page.click('#delete');
await page.waitForSelector('#editor',{state:'hidden'});
await page.click('#trash');
await waitCount(2);
page.once('dialog',d=>d.dismiss());
await file.getByText('删除').click();
assert.equal(await files.count(),2);
page.once('dialog',d=>d.accept());
await file.getByText('删除').click();
await waitCount(1);
await page.reload();
await waitCount(1);
assert.equal(await file.count(),0);
assert.equal(await page.inputValue('#body'),'观察分块效果');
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
assert.deepEqual(errors,[]);
console.log('switch notes during upload OK');
} finally {await browser.close();}
})();
