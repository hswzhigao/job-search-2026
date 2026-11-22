// Run with NODE_PATH pointing to the installed Playwright package and a preview
// server exposing /api/listen (the test fixture uses deterministic audio).
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const origin = process.env.PREVIEW_ORIGIN || 'http://127.0.0.1:8773';
(async () => {
  const browser = await chromium.launch({headless:true,args:['--autoplay-policy=no-user-gesture-required']});
  try {
    const page = await browser.newPage();
    const errors=[]; page.on('pageerror',e=>errors.push(e.message));
    await page.goto(origin);
    await page.evaluate(()=>{window.realPlay ||= BackgroundAudio.play;BackgroundAudio.play=options=>{window.captured=options;};});
    await page.locator('#read-overview').click();
    assert.equal(await page.evaluate(()=>captured.chapters.length),186);
    const first=await page.evaluate(()=>captured.chapters[0].text);
    assert(first.includes('详细讲解。') && first.includes('口语回答示例。'));
    // Hidden answer panels must be included, with all eight sets in stable order.
    await page.goto(origin+'/#java');
    await page.evaluate(()=>{window.realPlay ||= BackgroundAudio.play;BackgroundAudio.play=options=>{window.captured=options;};});
    for(const [mode,want,absent]of [['full','口语回答示例。',null],['spoken','口语回答示例。','详细讲解。'],['explanation','详细讲解。','口语回答示例。'],['questions','要点：','口语回答示例。']]){
      await page.selectOption('#listen-mode',mode);await page.locator('#read-all').click();
      const result=await page.evaluate(()=>({count:captured.chapters.length,text:captured.chapters[0].text}));
      assert.equal(result.count,29);assert(result.text.includes(want));if(absent)assert(!result.text.includes(absent));
    }
    await page.selectOption('#listen-mode','full');
    await page.locator('#card-java-28').getByText('从本题连续听').click();
    assert.equal(await page.evaluate(()=>captured.chapters.length),2);
    assert((await page.evaluate(()=>captured.chapters[0].text)).startsWith('第28题。'));
    await page.evaluate(()=>{marks['java-28']='ok';});
    await page.locator('#only-weak').check();
    await page.locator('#read-all').click();
    assert.equal(await page.evaluate(()=>captured.chapters.length),28);
    await page.locator('#only-weak').uncheck();
    await page.evaluate(()=>location.hash='guide-ai');
    await page.locator('#read-guide-all').click();
    assert.equal(await page.evaluate(()=>captured.chapters.length),31);
    assert((await page.evaluate(()=>captured.chapters[0].text)).includes('口语回答示例。'));
    // Use the real native-audio component and API, rather than a JS playback mock.
    await page.evaluate(()=>{BackgroundAudio.play=realPlay;void BackgroundAudio.play({title:'连续播放回归',chapters:[{label:'第一段',text:'第一段测试。'},{label:'第二段',text:'第二段测试。'}]});});
    await page.waitForFunction(()=>BackgroundAudio.audio.readyState>=2&&!BackgroundAudio.audio.paused,{timeout:30000});
    const src=await page.evaluate(()=>BackgroundAudio.audio.src);
    await page.locator('#ba-close').click();
    await page.evaluate(()=>location.hash='middleware');
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.src),src);
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.paused),false);
    const chapter=await page.evaluate(async()=>{const j=await fetch('/api/listen/tracks/'+BackgroundAudio.audio.src.split('/').at(-2)).then(r=>r.json());return j.chapters[1].start;});
    await page.evaluate(t=>{BackgroundAudio.audio.currentTime=t-1;},chapter);
    const session=await page.context().newCDPSession(page);await session.send('Debugger.enable');
    await session.send('Debugger.pause');
    await new Promise(r=>setTimeout(r,2500));
    await session.send('Debugger.resume');
    const after=await page.evaluate(()=>({time:BackgroundAudio.audio.currentTime,paused:BackgroundAudio.audio.paused}));
    assert(!after.paused && after.time>chapter,'Native audio must cross chapters while page JS is suspended');
    await page.locator('#bg-launch').click();
    await page.locator('#ba-rate').selectOption('1.5');
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.playbackRate),1.5);
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:'/tmp/background-audio-20261120-mobile.png'});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.evaluate(()=>location.hash='overview');
    await page.waitForSelector('.portal-card');
    assert.equal(await page.locator('button[onclick^="listenPortal"]').count(),8);
    const portalLinks=await page.locator('.portal-grid a[href]').evaluateAll(as=>as.map(a=>({url:a.getAttribute('href'),target:a.target})));
    for(const url of ['/interview-yuezhi-20261116/','/interview-hushangayi-20261117/','/interview-topease-20261118/','/learning-agent-20261117/','/tech-notes/','/web/work-fit.html','/简历升级/简历数据支撑看板-2026-11-11.html']){
      assert(portalLinks.some(a=>a.url===url&&a.target==='_blank'),url);
    }
    await page.locator('button[onclick="listenPortal(0,this)"]').click();
    await page.waitForFunction(()=>BackgroundAudio.audio.currentSrc.includes('/interview-yuezhi-20261116/audio/')&&!BackgroundAudio.audio.paused);
    const staticSource=await page.evaluate(()=>BackgroundAudio.audio.src);
    await page.evaluate(()=>{BackgroundAudio.audio.currentTime=10;});
    await page.reload();await page.locator('#bg-launch').click();await page.locator('#ba-resume').click();
    await page.waitForFunction(()=>!BackgroundAudio.audio.paused&&BackgroundAudio.audio.currentTime>=9);
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.src),staticSource);
    await page.evaluate(()=>location.hash='java');
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.src),staticSource);
    assert.equal(await page.evaluate(()=>BackgroundAudio.audio.paused),false);
    await page.evaluate(()=>location.hash='overview');
    await page.screenshot({path:'/tmp/overview-portal-mobile.png'});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    console.log('PASS portal: all page links, eight listening entries, native topic audio, reload resume, SPA navigation and mobile layout');
    for(const path of ['interview-yuezhi-20261116','interview-hushangayi-20261117','learning-agent-20261117','interview-topease-20261118']){
      await page.goto(origin+'/'+path+'/');
      await page.waitForFunction(()=>document.querySelector('audio')?.readyState>=1);
      const result=await page.evaluate(async()=>{
        const tracks=await fetch('audio-manifest.json').then(r=>r.json());
        for(const track of Object.values(tracks)){
          const r=await fetch(track.src,{headers:{Range:'bytes=0-1023'}});
          if(r.status!==206||!r.headers.get('Content-Type')?.startsWith('audio/mpeg'))throw Error('Invalid audio range: '+track.src);
        }
        const a=document.querySelector('audio');await a.play();return {duration:a.duration,paused:a.paused,count:Object.keys(tracks).length};
      });
      assert(!result.paused && result.duration>60);
      console.log('PASS existing interview player:',path,result.count,'continuous tracks');
    }
    assert.deepEqual(errors,[]);
    console.log('PASS: 186 full lessons, four modes, hidden answers, start-here, weak filter, AI guide, native cross-chapter playback with JS suspended, navigation, collapse, speed, mobile layout');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
