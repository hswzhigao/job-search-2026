// Browser coverage for the owner-only report and registration. No network calls.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror',e => errors.push(e.message));
    let releaseCaptcha;
    const pendingCaptcha = new Promise(resolve => {releaseCaptcha=resolve;});
    let owner = true, query, requests = 0, signup;
    const admin = {id:'admin',title:'访问统计',href:'/?view=admin'};
    await page.route('**/*',async route => {
      const req = route.request();
      const {pathname,searchParams} = new URL(req.url());
      if (pathname==='/api/workspace/navigation')
        return route.fulfill({json:{modules:owner?[admin]:[],user:{username:'example'}}});
      if (pathname==='/api/workspace/admin/activity') {
        requests++;
        query=searchParams;
        const row = {at:'2026-01-01T02:00:00Z',ip:'192.0.2.1',username:'reader',
          event:'visit',detail:'工作台',device:'电脑',method:'Google'};
        return route.fulfill({json:{summary:{visits:1,ips:1,members:1,logins:0,registered:0,accounts:1},
          items:[row],total:1,limit:25}});
      }
      if (pathname==='/api/account/me') return route.fulfill({status:401,json:{}});
      if (pathname==='/api/account/captcha') {
        await pendingCaptcha;
        return route.fulfill({headers:{'X-Captcha-Id':'a'.repeat(32)},body:''});
      }
      if (pathname==='/api/account/register') {
        signup=req.postDataJSON();
        return route.fulfill({status:409,json:{detail:'该邮箱已被使用'}});
      }
      const file=pathname==='/'?'web/account/dist/index.html':'web'+pathname.replace('/account/','/account/dist/')+(pathname.endsWith('/')?'index.html':'');
      return fs.existsSync(file)?route.fulfill({path:file}):route.fulfill({status:404});
    });
    await page.goto('https://localhost/?view=admin');
    await page.waitForSelector('.audit table');
    assert.equal(await page.textContent('.audit code'),'192.0.2.*');
    await page.getByLabel('显示完整 IP').check();
    assert.equal(await page.textContent('.audit code'),'192.0.2.1');
    await page.getByRole('button',{name:'昨天'}).click();
    await page.waitForSelector('.audit table');
    assert.equal(query.get('period'),'yesterday');
    await page.getByLabel('排除我的账号').check();
    await page.waitForSelector('.audit table');
    assert.equal(query.get('exclude_self'),'true');
    await page.getByRole('button',{name:/注册账号/}).click();
    await page.getByText('Google').waitFor();
    await page.setViewportSize({width:375,height:812});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    owner=false;
    const before=requests;
    await page.reload();
    await page.getByText('当前账号没有此模块权限。').waitFor();
    assert.equal(requests,before);
    await page.goto('https://localhost/account/');
    await page.getByRole('button',{name:'注册',exact:true}).click();
    await page.locator('#signup-email').waitFor();
    releaseCaptcha();
    await page.fill('#username','reader');
    await page.fill('#signup-email','user@example.org');
    await page.fill('#password','sample');
    await page.fill('#confirmation','sample');
    await page.fill('#captcha-answer','ABC12');
    await page.getByRole('button',{name:'注册并登录'}).click();
    await page.getByText('该邮箱已被使用').waitFor();
    assert.equal(signup.email,'user@example.org');
    assert.deepEqual(errors,[]);
    console.log('Access report, masked IP, filters, mobile layout, permissions, email conflict OK');
  } finally {await browser.close();}
})();
