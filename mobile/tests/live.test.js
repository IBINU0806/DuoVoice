'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const platform of ['Android','iOS']){
      const page=await browser.newPage({viewport:{width:360,height:720}});
      page.setDefaultTimeout(1500);
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.addInitScript(os=>{
        window.sent=[];
        if(os==='Android')window.OneVoice={post:s=>sent.push(JSON.parse(s))};
        else window.webkit={messageHandlers:{bridge:{postMessage:m=>sent.push(m)}}};
      },platform);
      await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
      await page.locator('[data-mode=local]').click();
      const codes=['vi','en','ko','zh'];
      const word=await page.evaluate(()=>WORDS[0]);
      const mic=async()=>{
        await page.waitForFunction(()=>recording&&recording.key==='live',null,{timeout:4000});
        return page.evaluate(()=>sent.filter(m=>m.op==='mic').at(-1));
      };
      const say=async(m,src,text)=>page.evaluate(([ticket,src,text])=>{
        ov('detected',ticket,src);ov('heard',ticket,text);
      },[m.value,src,text]);
      for(const [i,a] of codes.entries())for(const b of codes.slice(i+1)){
        await page.selectOption('#lang',a);
        await page.selectOption('#dst',b);
        await page.locator('#auto').check();
        await page.locator('#live').click();
        for(const src of [a,b]){
          const dst=src===a?b:a;
          const m=await mic();
          assert.equal(m.live,'1');assert.equal(m.id.slice(0,2),a);assert.equal(m.detect.slice(0,2),b);
          const before=await page.evaluate(()=>sent.length);
          await say(m,src,word[src]);
          const card=page.locator('.card').first();
          assert.equal(await card.locator('p').textContent(),word[src]);
          assert.equal(await card.locator('b').textContent(),word[dst]);
          const playback=await page.evaluate(i=>sent.slice(i).filter(m=>m.op==='speak'),before);
          if(src===a){
            assert.equal(playback.length,1);assert.equal(playback[0].value,word[dst]);
            assert.equal(playback[0].id.slice(0,2),dst);assert(playback[0].turn);
            await page.evaluate(()=>ov('spoken','old',''));
            assert.equal(await page.evaluate(()=>live.phase),'reading');
            await page.evaluate(id=>ov('spoken',id,''),playback[0].turn);
            await page.locator('#auto').uncheck();
          }else assert.equal(playback.length,0);
        }
        const old=await mic();
        await page.locator('#live').click();
        const stopped=await page.evaluate(()=>sent.length);
        await say(old,a,word[a]);
        assert.equal(await page.evaluate(()=>sent.length),stopped);
      }
      await page.locator('#live').click();
      const first=await mic();
      await say(first,'ko','알려 주세요 103');
      await page.evaluate(()=>ov('translated',sent.at(-1).id,'请告诉我'));
      assert(await page.locator('.card').first().locator('.attention').isVisible());
      const second=await mic();
      await page.evaluate(id=>ov('heard',id,'OK'),second.value);
      assert(await page.locator('#ambiguous').isVisible());
      await page.locator('#directions button').first().click();
      await page.locator('#live').click();
      const late=await mic();
      await page.evaluate(()=>ov('suspended','',''));
      await say(late,'zh',word.zh);
      assert(await page.evaluate(()=>!live&&!recording));
      // New installations can get just this pair, then listen with no extra tap.
      await page.evaluate(()=>{
        language('vi');$('dst').value='en';
        ov('models',inventoryId,'');
        if($('liveLabel').textContent!==t('startWithPacks'))throw Error('First-run affordance');
        $('live').click();
        const probe=sent.at(-1);
        if(probe.op!=='translate'||!probe.id.startsWith('pack-live-')||recording)throw Error('Premature mic');
        $('live').click();
        ov('translated',probe.id,'late');
      });
      await page.evaluate(async()=>{
        if(live||recording||probes.size)throw Error('Cancelled setup restarted');
        $('live').click();ov('storage',sent.at(-1).id,'');await Promise.resolve();
        if(live||$('notice').textContent!==t('storage'))throw Error('No space');
        $('live').click();
        for(const [src,dst] of [['vi','en'],['en','vi']]){
          const probe=sent.at(-1);
          if(probe.src!==src||probe.dst!==dst||recording)throw Error('Wrong setup order');
          ov('translated',probe.id,'OK');await Promise.resolve();
        }
        if(!live||!recording||sent.at(-1).op!=='mic')throw Error('Did not start');
        $('live').click();
      });
      await page.locator('#leave').click();
      await page.locator('[data-mode=pair]').click();
      assert(await page.locator('#live').isHidden());
      assert.deepEqual(errors,[]);
      console.log('PASS',platform,'live six pairs both directions, TTS tickets, auto off, review, ambiguity, suspension and stop');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
