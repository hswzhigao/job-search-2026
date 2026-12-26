// Run from the repository root after building web/account. All requests stay local.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {modules} = require('./java-learning/courses.json');
const {days} = require('./ai-agent-sprint/plan.json');
const engineering = require('./ai-agent-sprint/engineering.json');

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    const errors = [];
    let account = 'student';
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const {pathname} = new URL(route.request().url());
      const user = {id:account, username:account};
      if (pathname.startsWith('/api/'))
        return route.fulfill({json:pathname.endsWith('/me') ? user : {user,modules:[]}});
      const file = 'web'+pathname.replace('/account/','/account/dist/')+(pathname.endsWith('/')?'index.html':'');
      return fs.existsSync(file) ? route.fulfill({path:file}) : route.fulfill({status:404});
    });
    const base = 'https://localhost';
    const java = base+'/java-learning/';
    const agent = base+'/ai-agent-sprint/advanced.html';
    const phase = (nav,id) => page.click(nav+' [data-phase="'+id+'"]');
    const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth));
    await page.goto(java);
    await page.waitForSelector('#chapter');
    assert.equal(await page.locator('#catalog a').count(),12);
    await page.fill('#find','不存在的课题');
    await page.waitForSelector('#catalog p');
    await page.fill('#find','');
    await page.waitForFunction(() => !!window.BackgroundAudio);
    await page.evaluate(() => {window.BackgroundAudio.playSelection = data => {window.selectionData=data;};});
    await page.click('[data-listen="concept-0"]');
    assert.equal(await page.evaluate(() => window.selectionData.chapters[0].text),modules[0].concepts[0][1]);
    await phase('.lesson-nav','lab');
    await page.fill('#lab-notes','输入 <pid> 与预期');
    await phase('.lesson-nav','check');
    await page.locator('#quiz input').nth(modules[0].correct).check();
    await page.click('#quiz button[type=submit]');
    await page.waitForSelector('.feedback[data-pass=true]');
    assert.equal(await page.innerText('#passed'),'1');
    await page.reload();
    await phase('.lesson-nav','lab');
    assert.equal(await page.inputValue('#lab-notes'),'输入 <pid> 与预期');
    await page.setViewportSize({width:390,height:844});
    for (const c of modules) {
      await page.goto(java+'#'+c.id);
      await page.getByRole('heading',{name:c.title,exact:true}).waitFor();
      await fits();
    }
    account = 'other';
    await page.reload();
    await page.waitForSelector('#passed');
    assert.equal(await page.innerText('#passed'),'0');
    account = 'student';
    console.log('Java lessons, account scope, listening payload, lab and quiz OK');

    await page.goto(agent+'#day-1');
    await page.waitForSelector('#lesson h2');
    await page.evaluate(() => {
      const entry = {checks:[true,false,false,false], evidence:'旧记录'};
      const scores = {scores:Array(5).fill(null), evidence:''};
      localStorage.setItem('jobsearch:ai-agent-sprint:v1:student',JSON.stringify({
        daily:Array(7).fill(entry),baseline:scores,retest:scores,final:{checks:Array(4).fill(false),evidence:''}
      }));
    });
    await page.reload();
    await page.click('#start-recall');
    assert.equal(await page.inputValue('#evidence-daily'),'旧记录');
    await page.click('#timer-start');
    await page.waitForFunction(() => document.querySelector('#timer-readout').textContent==='1:29');
    await page.click('#timer-start');
    assert.equal(await page.innerText('#timer-status'),'已暂停。');
    await page.click('#timer-reset');
    for (const n of [1,2]) await page.check('[data-check="'+n+'"]');
    await page.fill('#evidence-daily','<script>记录</script>');
    assert.equal(await page.innerText('#passed-days'),'1');
    await phase('.sprint-tabs','lab');
    await page.locator('#engineering-quiz input').nth(engineering[0].correct).check();
    await page.click('#engineering-quiz button');
    await page.waitForSelector('#engineering-result[data-pass=true]');
    await page.reload();
    await phase('.sprint-tabs','lab');
    await page.waitForSelector('#engineering-result[data-pass=true]');
    for (let i=0; i<days.length; i++) {
      await page.goto(agent+'#day-'+(i+1));
      await page.getByRole('heading',{name:days[i].title,exact:true}).waitFor();
      await phase('.sprint-tabs','check');
      await fits();
      assert.equal(await page.innerText('#timer-start'),'开始计时');
      await page.click('#timer-start');
    }
    await page.click('[data-day=final]');
    await page.waitForSelector('#baseline-total');
    await fits();
    for (const kind of ['baseline','retest']) {
      for (const el of await page.locator('[data-score='+kind+']').all())
        await el.selectOption(kind==='baseline'?'1':'2');
      await page.fill('#evidence-'+kind,'口述记录');
    }
    for (const box of await page.locator('[data-check]').all()) await box.check();
    await page.fill('#evidence-final','测试证据');
    await page.waitForSelector('#assessment-status[data-pass=true]');
    assert.equal(await page.innerText('#change-score'),'+5 分');
    const [download] = await Promise.all([page.waitForEvent('download'),page.click('[data-export]')]);
    const text = fs.readFileSync(await download.path(),'utf8');
    assert(text.includes('<script>记录</script>') && text.includes('总分 10 / 10'));
    await page.reload();
    await page.waitForSelector('#assessment-status[data-pass=true]');
    assert.deepEqual(errors,[]);
    console.log('Agent legacy records, day changes, timer, scoring, reload and export OK');
  } finally { await browser.close(); }
})();
