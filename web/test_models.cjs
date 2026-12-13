const {chromium}=require('playwright');
const fs=require('fs');
const assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({channel:'chrome'});
try {
const page=await browser.newPage({viewport:{width:1366,height:920}});
page.setDefaultTimeout(6000);
page.on('pageerror',err=>errors.push(err.message));
let models=[];const errors=[];
const modules=fs.readFileSync('server/app/workspace.py','utf8').split('\n').filter(s=>s.trim().startsWith('{"id":')).map(s=>JSON.parse(s.trim().replace(/,$/,'')));
const user={id:'123',username:'demo',display_name:'小林',created_at:'2026-06-20'};
const home={user,modules,interview_count:2,recent_interviews:[{id:'m1',title:'AI 应用开发工程师',created_at:'2026-12-10'}],recent_resumes:['后端工程师 · AI 应用方向','Java 开发工程师','全栈研发工程师'].map((title,i)=>({id:'r'+i,title,revision:3-i,updated_at:'2026-12-10'}))};
await page.route('**/*',async route=>{
 const path=new URL(route.request().url()).pathname;
 if(path.startsWith('/api/')){
 if(path.endsWith('/me'))return route.fulfill({status:200,json:user});
 const key=path.split('/').pop();
 const req=route.request(), method=req.method();
 if(path.includes('/workspace/models')){
   const id=path.split('/')[4];
   if(key==='test')return route.fulfill({json:{connected:true}});
   if(key==='default')models.sort((a,b)=>(b.name===id)-(a.name===id));
   else if(method==='DELETE')models=models.filter(m=>m.name!==id);
   else if(method==='POST' || method==='PUT'){
     const {model,base_url}=req.postDataJSON();
     const label=base_url.includes('deepseek')?'DeepSeek':base_url.includes('openrouter')?'OpenRouter':'OpenAI';
     const item={name:'personal-model-'+label,model,base_url,label};
     if(method==='POST')models.push(item);
     else Object.assign(models.find(r=>r.name===id),item);
   }
   return route.fulfill({json:models.map((r,i)=>({...r,default:i===0}))});
 }
 const mock={navigation:home,home,'resume-quota':{used:0,maximum:20},providers:[...models,{name:'demo',model:'demo'}]};
 return route.fulfill({json:mock[key]||[]});
 }
 const file=path==='/'?'web/account/dist/index.html':'web'+path.replace('/account/','/account/dist/').replace('/mock-interview/','/mock-interview/dist/')+(path.endsWith('/')?'index.html':'');
 if(!fs.existsSync(file))return route.fulfill({status:404});
 return route.fulfill({path:file});
});
const url='https://localhost';
const btn=(text,root=page)=>root.getByRole('button',{name:text,exact:true});
const panel=page.locator('.editor');
const rows=page.locator('.model-row');
const row=label=>rows.filter({has:page.getByText(label,{exact:true})});
await page.goto(url+'/?view=model');
await page.getByText('还没有个人模型').waitFor();
for(const [service,address,model] of [
  ['DeepSeek','https://api.deepseek.com','deepseek-flash'],
  ['OpenAI','https://api.openai.com/v1','gpt-4.1-mini'],
  ['OpenRouter','https://openrouter.ai/api/v1','openai/gpt-4.1-mini']
]){
  await btn('添加模型').click();
  if(service!=='DeepSeek') await panel.getByLabel('API Key').fill('do-not-reuse');
  await btn(service,panel).click();
  assert.equal(await panel.getByLabel('API Key').inputValue(),'');
  assert.equal(await panel.getByLabel('API 基础地址').inputValue(),address);
  await panel.getByLabel('模型 ID').fill(model);
  await panel.getByLabel('API Key').fill('test-only-not-a-key');
  await btn('保存模型',panel).click();
  await panel.waitFor({state:'hidden'});
  await row(service).waitFor();
}
await btn('设为默认',row('OpenRouter')).click();
await row('OpenRouter').locator('.badge').waitFor();
await page.reload();
await row('OpenRouter').locator('.badge').waitFor();
assert.equal(await rows.count(),3);
assert(!(await page.content()).includes('test-only-not-a-key'));
await btn('编辑',row('OpenAI')).click();
assert.equal(await panel.getByLabel('API Key').inputValue(),'');
await panel.getByLabel('模型 ID').fill('gpt-4.1');
await btn('保存模型',panel).click();
await panel.waitFor({state:'hidden'});
if(url.includes('localhost')){
  await btn('测试连接',row('DeepSeek')).click();
  await page.getByText(/连接测试通过/).waitFor();
  await page.screenshot({path:'/tmp/models-desktop.png'});
}
await page.setViewportSize({width:390,height:844});
const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth));
await fit();
if(url.includes('localhost'))await page.screenshot({path:'/tmp/models-mobile.png'});
await btn('添加模型').click();
await btn('OpenRouter',panel).click();
await fit();
await btn('取消',panel).click();
await page.goto(url+'/?view=match');
await page.waitForSelector('#match-provider option[value^="personal-model-"]',{state:'attached'});
assert((await page.locator('#match-provider option:checked').textContent()).includes('OpenRouter'));
await page.goto(url+'/?view=model');
for(const name of ['DeepSeek','OpenAI','OpenRouter']){
  page.once('dialog',d=>d.accept());
  await btn('删除',row(name)).click();
  await row(name).waitFor({state:'detached'});
}
await page.getByText('还没有个人模型').waitFor();
console.log('3 presets, no key reuse, list, edit, default, JD selection, mobile layout, delete OK');
assert.deepEqual(errors,[]);
} finally {await browser.close()}
})();
