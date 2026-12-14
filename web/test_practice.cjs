const {chromium}=require('playwright');
const fs=require('fs');
const assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({channel:'chrome'});
try {
const page=await browser.newPage({viewport:{width:1366,height:920}});
page.setDefaultTimeout(6000);
page.on('pageerror',err=>errors.push(err.message));
const tutorCalls=[];const errors=[];
const modules=fs.readFileSync('server/app/workspace.py','utf8').split('\n').filter(s=>s.trim().startsWith('{"id":')).map(s=>JSON.parse(s.trim().replace(/,$/,'')));
const user={id:'123',username:'demo',display_name:'小林',created_at:'2026-06-20'};
const home={user,modules,interview_count:2,recent_interviews:[{id:'m1',title:'AI 应用开发工程师',created_at:'2026-12-10'}],recent_resumes:['后端工程师 · AI 应用方向','Java 开发工程师','全栈研发工程师'].map((title,i)=>({id:'r'+i,title,revision:3-i,updated_at:'2026-12-10'}))};
await page.route('**/*',async route=>{
 const path=new URL(route.request().url()).pathname;
 if(path.startsWith('/api/')){
 if(path.endsWith('/me'))return route.fulfill({status:200,json:user});
 const key=path.split('/').pop();
 if(key==='tutor'){
   tutorCalls.push(route.request().postDataJSON());
   return route.fulfill({json:{reply:'提示 '+tutorCalls.length}});
 }
 if(key==='run')return route.fulfill({json:{rows:[['查询','模拟结果']]}});
 if(key==='coach')return route.fulfill({json:{accurate:'回答',correction:'完善',question:'为什么？'}});
 const mock={navigation:home,home,providers:[{name:'demo',model:'demo'}]};
 return route.fulfill({json:mock[key]||[]});
 }
 const file=path==='/'?'web/account/dist/index.html':'web'+path.replace('/account/','/account/dist/').replace('/mock-interview/','/mock-interview/dist/')+(path.endsWith('/')?'index.html':'');
 if(!fs.existsSync(file))return route.fulfill({status:404});
 return route.fulfill({path:file});
});
const url='https://localhost';
const course='/ai-agent-sprint/';
const button=text=>page.locator('#practice button').filter({hasText:text}).first().click();
const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await page.goto(url+course);
await page.waitForSelector('.sprint-hero');
await fits();
// Enter oral practice before doing either prerequisite, then revisit both directions.
const tab=label=>page.locator('.lab-steps button').filter({hasText:label}).click();
const answer=page.getByLabel('我的回答',{exact:true});
await tab('面试追问');
await answer.fill('先练回答');
await tab('Python 实操');
await page.fill('#python','未提交');
await tab('对照实验');
await tab('面试追问');
assert.equal(await answer.inputValue(),'先练回答');
await page.reload();
assert.equal(await answer.inputValue(),'先练回答');
assert.equal(await page.locator('.lab-count span').innerText(),'0 / 21 项');
await tab('Python 实操');
assert.equal(await page.inputValue('#python'),'未提交');
await tab('对照实验');
const closeTutor=()=>page.getByRole('button',{name:'关闭指导'}).click();
await button('我卡住了');
await button('我完全没懂');
await button('发送给助教');
await page.getByText('提示 1',{exact:true}).waitFor();
await closeTutor();
await button('我卡住了');
await page.getByLabel('问学习助教').fill('还不懂');
await button('继续追问');
await page.getByText('提示 2',{exact:true}).waitFor();
assert.equal(tutorCalls[1].history[0].reply,'提示 1');
assert.equal(tutorCalls[1].stage,'experiment');
await closeTutor();
// Quiz progress must not mark the practical lessons complete.
const {bank}=await import('./account/src/quiz.js');
const quiz=page.locator('.daily');
const quizClick=text=>quiz.getByRole('button',{name:text,exact:true}).click();
const option=text=>quiz.locator('.daily-options button').filter({hasText:text}).first().click();
await quizClick('开始答题');
assert.equal(await quiz.locator('.daily-options button').count(),3);
assert.equal(await quiz.locator('.daily-feedback').count(),0);
await option('请求头');
await quiz.getByText(/正确答案 .*JSON 请求体/).waitFor();
assert.equal(await quiz.locator('.daily-options button:disabled').count(),3);
await quizClick('追问本题');
await quizClick('用 Java 类比讲解这个考点');
await quizClick('发送给助教');
await quiz.getByText('提示 3',{exact:true}).waitFor();
assert(tutorCalls[2].material.includes('我的选择 请求头'));
assert.deepEqual(tutorCalls[2].history,[]);
await closeTutor();
await quizClick('听本题讲解');
await page.locator('#ba-title').filter({hasText:'请求体绑定'}).waitFor();
await page.evaluate(()=>window.BackgroundAudio.stop());
await fits();
await quizClick('下一题');
await page.reload();
await quizClick('继续答题');
assert.equal(await quiz.locator('h3').innerText(),bank[1].stem);
await page.setViewportSize({width:360,height:800});
for(let i=1;i<12;i++){
  assert.equal(await quiz.locator('h3').innerText(),bank[i].stem);
  const texts=await quiz.locator('.daily-options button span').allTextContents();
  await quiz.locator('.daily-options button').nth(texts.indexOf(bank[i].choices[0])).click();
  await quiz.locator('.daily-options .good').waitFor();
  await fits();
  await quizClick(i===11?'本轮总结':'下一题');
}
await quiz.getByText('本轮答对 11 / 12 题').waitFor();
await quizClick('重练本轮错题');
await option('JSON 请求体');
await quizClick('本轮总结');
await quiz.getByText(/当天首答 11 \/ 12 对 · 待订正 0/).waitFor();
await quizClick('回到今日');
await quiz.getByText('本轮答对 11 / 12 题').waitFor();
await quizClick('收起');
await tab('Python 实操');
await quizClick('跨天混练');
await quiz.locator('.daily-options button').first().click();
await fits();
await quizClick('收起');
await tab('对照实验');
assert.equal(await page.locator('.lab-count span').innerText(),'0 / 21 项');
await page.setViewportSize({width:1366,height:920});
console.log('daily quiz, hidden answers, explanations, tutor, audio, resume, wrong-only review, first score and mixed practice OK');
for(let i=0;i<7;i++){
  if(i===1)await page.setViewportSize({width:390,height:850});
  await page.locator('.lab-options button').first().click();
  await button('运行 A / B 对照');
  await page.waitForSelector('.lab-pair dl');
  await fits();
  if(i===0){
    await page.reload();
    await page.waitForSelector('.lab-pair dl');
  }
  if(i===2 && !url.includes('localhost'))console.log(await page.locator('.lab-pair dd').allTextContents());
  await button('自己写代码');
  await button('我卡住了');
  await page.getByText('跟着助教学 · Python 实操').waitFor();
  await fits();
  assert.equal(await page.locator('dialog[open] .tutor-reply').count(),0);
  await closeTutor();
  await page.fill('#python','错误');
  await button('检查答案');
  await page.waitForSelector('form [role=alert]');
  await tab('面试追问');
  await answer.waitFor();
  await tab('Python 实操');
  assert.equal(await page.inputValue('#python'),'错误');
  await page.fill('#python',['model_validate','1','&','1','.42','in','<'][i]);
  await button('检查答案');
  await page.waitForSelector('.code-lab textarea');
  if(!i){
    const data=decodeURIComponent((await page.locator('.code-lab a[download]').getAttribute('href')).split(',')[1]);
    assert.equal(data.match(/raise NotImplementedError/g).length,7);
    assert(!data.includes('# solution'));
  }
  await fits();
  await page.locator('.code-lab textarea').fill(i<6?'PASS '+(i+1):'PASS 1\nPASS 2\nPASS 3\nPASS 4\nPASS 5\nPASS 6\nPASS 7\nPASS API 4/4');
  await button('登记测试结果');
  await button('开始脱稿练习');
  await page.getByLabel('我的回答',{exact:true}).fill('核对原文');
  await button('对照示范');
  if(i===0 && url.includes('localhost')){
    await page.getByText('可选 · 请 AI 针对我的文字追问').click();
    await button('点评文字回答');
    await page.getByLabel('回答 AI 追问').fill('先查用户归属');
    await button('点评追问回答');
    await page.getByText(/留到下次/).waitFor();
  }
  await page.getByLabel('复盘',{exact:true}).fill('先拿一组样本复核');
  await button(i===6?'去换题复测':'保存复盘');
}
for(const i of [1,2,0,2,0,2,1]) await page.locator('.lab-options button').nth(i).click();
await page.getByText('答对 7 / 7 道').waitFor();
await fits();
await page.goto(url+'/');
await page.getByText(/21\s*\/\s*21 项/).waitFor();
await page.locator('a[href*="ai-agent-sprint/#review"]').first().click();
await page.getByText('答对 7 / 7 道').waitFor();
await page.goto(url+course+'#project-3');
await page.getByText('验证同义表达能否找回简历证据',{exact:true}).waitFor();
await button('我卡住了');
await page.getByText('跟着助教学 · 项目练习').waitFor();
await closeTutor();
for(const field of await page.locator('article > label textarea').all()) await field.fill('测试记录');
await page.getByText('简历素材草稿 · 待人工核实').waitFor();
await page.reload();
await page.getByText('简历素材草稿 · 待人工核实').waitFor();
await button('返回当天练习');
await button('我卡住了');
await page.getByText('跟着助教学 · 面试追问').waitFor();
await closeTutor();
await page.goto(url+course+'advanced.html');
await page.waitForSelector('.sprint-hero');
console.log('7 experiments, Python practice, oral, retest, home, archive OK');
assert.deepEqual(errors,[]);
} finally {await browser.close()}
})();
