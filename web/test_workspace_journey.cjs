// Run after building both Vue apps. All requests are intercepted locally.
const {chromium}=require('playwright');
const fs=require('fs');
const assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({channel:'chrome'});
try {
const page=await browser.newPage({viewport:{width:1366,height:920}});
page.setDefaultTimeout(6000);
const errors=[];
page.on('pageerror',err=>errors.push(err.message));
let note, sent, hasModel=false;
const sid='11223344-1122-4455-aabb-112233445566';
const session={id:sid,title:'工程师',created_at:'2026-12-13',finished_at:'2026-12-13',mode:'mock',
 topics:['数据库'],report:{overview:'说明了索引',practice:['复习事务']},turns:[{number:1,question:{text:'什么是索引？',topic:'数据库',knowledge_point:'索引'},feedback:{score:7,missing_points:['性能'],correct_points:[]}}]};
const jd='Java 高级开发，具备 MySQL 和 Redis 项目经验。';
const base='https://localhost';
const revs=['项目一','项目二','项目三'];
const modules=['resumes','match','model','mock','library','notes'].map(id=>({id,title:id,href:'/?view='+id}));
const user={id:'123',username:'demo',display_name:'小林',created_at:'2026-06-20'};
const home={user,modules,interview_count:2,recent_interviews:[{id:'m1',title:'AI 应用开发工程师',created_at:'2026-12-10'}],recent_resumes:['后端工程师 · AI 应用方向','Java 开发工程师','全栈研发工程师'].map((title,i)=>({id:'r'+i,title,revision:3-i,updated_at:'2026-12-10'}))};
await page.route('**/*',async route=>{
 const path=new URL(route.request().url()).pathname;
 if(path.startsWith('/api/')){
 if(path.endsWith('/me'))return route.fulfill({status:200,json:user});
 const key=path.split('/').pop();
 const mock={navigation:home,home,resumes:home.recent_resumes,providers:hasModel?[{name:'demo',model:'demo'}]:[], 'resume-quota':{maximum:20,used:3}};
 const req=route.request();
 let json=mock[key]||[];
 if(key==='profile') {
   const {username,display_name,email,account_id}=req.postDataJSON();
   if(account_id!==user.id) return route.fulfill({status:409,json:{detail:'账号已切换'}});
   json=Object.assign(user,{username,display_name,email});
 }
 if(key==='r0') {
   if(req.method()==='PUT') {
     revs.push(req.postDataJSON().text);
     home.recent_resumes[0].revision=revs.length;
   }
   const revision=Number(new URL(req.url()).searchParams.get('revision'))||revs.length;
   json={...home.recent_resumes[0],selected:{title:'工程师',revision},text:revs[revision-1],versions:revs.map((v,i)=>({revision:i+1,created_at:'2026-12-13'}))};
 }
 if(key==='jd-match'){
   sent=req.postDataJSON();
   json={resume_revision:sent.resume_revision,score:81,role_fit:80,technical_fit:85,evidence_quality:70,summary:'方向匹配',
   matched:[{requirement:'项目经验',evidence:'项目一',evidence_id:'S1'}],sources:[{id:'S1',text:'项目一'}],gaps:[{requirement:'RAG',next_step:'验证语义查询'}],edits:['增加耗时证据'],interview_topics:['索引与分页']};
 }
 if(key==='rewrite') json={draft:'项目一改写'};
 if(key==='interviews') json=[session];
 if(key===sid) json=session;
 if(path.includes('/notes/')){
    if(req.method()==='PUT'){
      if(note) return route.fulfill({status:409,json:{detail:'已有笔记'}});
      note={...req.postDataJSON(),id:sid,revision:1,updatedAt:'2026-12-12'};
      json=note;
    } else json=note?[{id:'another',title:'其他笔记',updatedAt:'2026-12-13',body:'abc'},note]:[];
 }
 if(key==='documents')json=[{id:'d1',name:'学习资料',pages:2,chunks:8}];
 if(key==='ask')json={answer:'命中资料',sources:[]};
 return route.fulfill({json});
 }
 const file=path==='/'?'web/account/dist/index.html':'web'+path.replace('/account/','/account/dist/').replace('/mock-interview/','/mock-interview/dist/')+(path.endsWith('/')?'index.html':'');
 if(!fs.existsSync(file))return route.fulfill({status:404});
 return route.fulfill({path:file});
});

const click=text=>page.getByText(text,{exact:false}).first().click();
await page.goto(base+'/');
await page.waitForSelector('.desk');
const source=page.getByRole('link',{name:/GitHub 源码/});
assert.equal(await source.getAttribute('href'),'https://github.com/hswzhigao/job-search-2026');
assert.equal(await source.getAttribute('target'),'_blank');
for (const width of [320,390,961,1366]) {
  await page.setViewportSize({width,height:920});
  assert(await source.isVisible());
  assert(await page.locator('.js-bar').evaluate(bar=>bar.scrollWidth<=bar.clientWidth));
}
await page.goto(base+'/account/?view=profile');
await page.fill('#nickname','小方');
await page.fill('#profile-name','qa_demo');
await page.fill('#contact','oops');
await click('保存修改');
await page.locator('#email-tip.invalid').waitFor();
await page.fill('#contact','qa@example.org');
await click('保存修改');
await page.getByText('基本信息已保存。').waitFor();
await page.reload();
await page.waitForSelector('#nickname');
assert.equal(await page.inputValue('#nickname'),'小方');
assert.equal(await page.inputValue('#profile-name'),'qa_demo');
assert.equal(await page.inputValue('#contact'),'qa@example.org');
await page.goto(base+'/?view=resumes&id=r0');
await click('查看建议');
await click('带入 AI 改写');
assert((await page.inputValue('.cv-main textarea[maxlength="5000"]')).includes('个人分工'));
await page.getByRole('button',{name:'隐藏简历体检'}).click();
await page.reload();
await page.getByRole('button',{name:'显示简历体检'}).click();
await page.waitForSelector('.meter');
console.log('profile / suggestions / hidden preference OK');
const cv=page.locator('.resume-grid textarea').first();
await cv.fill('重要修改');
page.once('dialog',d=>d.dismiss());
const select=page.locator('.resume-grid select').first();
await select.selectOption('1');
assert.equal(await select.inputValue(),'3');
assert.equal(await cv.inputValue(),'重要修改');
page.once('dialog',d=>d.accept());
await select.selectOption('1');
await page.waitForFunction(()=>document.querySelector('.resume-grid textarea').value==='项目一');
await click('匹配岗位 JD · v1');
await page.fill('#match-jd',jd);
hasModel=true;
await click('刷新模型列表');
await click('分析匹配度');
await page.waitForSelector('.match-result');
assert.equal(sent.resume_revision,1);
assert.equal(await page.locator('.match-result a[href*="project-"]').getAttribute('href'),'/ai-agent-sprint/#project-3');
await click('[S1]');
assert(await page.locator('details[open]').count());
await page.fill('#match-jd',jd+'补充');
await page.waitForSelector('.match-result',{state:'detached'});
await page.fill('#match-jd',jd);
await click('分析匹配度');
const interview=await page.locator('.journey-links a').last().getAttribute('href');
if (process.env.CAPTURE) await page.screenshot({path:'/tmp/match-journey.png'});
await click('按建议修改简历');
await page.waitForFunction(()=>document.querySelector('.resume-grid textarea[maxlength="5000"]')?.value.includes('耗时证据'));
await page.getByRole('button',{name:'生成草稿'}).click();
await page.getByRole('button',{name:'载入编辑区'}).click();
await click('保存为新版本');
await click('用原 JD 重新匹配 · v4');
await page.waitForFunction(()=>document.querySelector('#match-jd')?.value.includes('MySQL'));
assert.equal(await page.inputValue('#match-jd'),jd);
await click('分析匹配度');
await page.getByText(/本次持平/).waitFor();
assert.equal(sent.resume_revision,4);
console.log('dirty / cancel / historical v1 / stale result / source / rewrite / v4 OK');
// The next analysis superseded the earlier brief. Its revision still resolves independently.
await page.goto(base+interview);
await page.getByText(/未找到对应的匹配材料/).waitFor();
assert.equal(await page.inputValue('#jd'),'');
assert.equal(await page.inputValue('#resume'),'项目一');
await page.goto(base+'/?view=match&resume=r0&revision=1');
await page.fill('#match-jd',jd);
await click('分析匹配度');
await page.locator('.journey-links a').last().click();
await page.waitForFunction(()=>document.querySelector('#resume')?.value==='项目一');
await page.reload();
await page.waitForFunction(()=>document.querySelector('#resume')?.value==='项目一');
assert.equal(await page.inputValue('#jd'),jd);
assert((await page.inputValue('[name=notes]')).includes('索引与分页'));
await page.setViewportSize({width:390,height:850});
assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
if (process.env.CAPTURE) await page.screenshot({path:'/tmp/mobile-interview.png'});
page.once('dialog',d=>d.dismiss());
await page.click('#new');
assert.equal(await page.inputValue('#jd'),jd);
await page.click('.history-toggle');
await page.click('[data-session]');
await click('保存复盘到我的笔记');
await click('打开笔记');
await page.waitForSelector('#review-source');
assert((await page.innerText('#body .cm-content')).includes('复习事务'));
assert(!note.body.includes(jd));
await page.click('#review-source');
await click('保存复盘到我的笔记');
await page.getByText(/未覆盖/).waitFor();
console.log('pinned JD / refresh / interview / note / 409 OK');
await page.goto(base+'/?view=library');
await page.fill('.tools-panel textarea','测试问题');
await click('提问并查看引用');
await page.getByText('命中资料').waitFor();
await page.fill('.tools-panel textarea','其他问题');
await page.getByText('命中资料').waitFor({state:'detached'});
assert.deepEqual(errors,[]);
console.log('library reset OK');
}finally{await browser.close()}
})()
