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
      const errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.addInitScript(os=>{
        window.sent=[];
        if(os==='Android')window.OneVoice={post:s=>sent.push(JSON.parse(s))};
        else window.webkit={messageHandlers:{bridge:{postMessage:m=>sent.push(m)}}};
      },platform);
      await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
      const results=await page.evaluate(async()=>{
        const check=(ok,reason)=>{if(!ok)throw Error(reason)};
        $('readiness').open=true;
        const pairs=Array.from($('pairChoice').options,o=>o.value);
        const directionsSeen=new Set();
        for(const value of pairs){
          $('pairChoice').value=value;
          sent.length=0;
          $('pairOnly').click();
          for(const [src,dst] of directions(value.split('-'))){
            const request=sent.filter(m=>m.op==='translate').at(-1);
            check(request.src===src&&request.dst===dst,'wrong download pair');
            directionsSeen.add(src+dst);
            ov('translated',request.id,'ok');await Promise.resolve();
          }
          check(!$('pairOnly').disabled&&$('notice').textContent.includes('2/2'),'pair not ready');
        }
        check(packStatus.size===12,'incomplete model matrix');
        begin('local');
        for(const [src,dst] of directions(Object.keys(langs))){
          language(src);$('dst').value=dst;$('dst').dispatchEvent(new Event('change'));
          $('draft').value='ID QP-2027 50 mm';$('send').click();
          const pending=sent.at(-1);
          check(pending.op==='translate'&&pending.src===src&&pending.dst===dst,'wrong translation pair');
          $('swap').click();
          const before=sent.length;
          ov('translated',pending.id,'old reply 50 mm QP-2027');
          check(sent.length===before&&!document.querySelector('.card'),'stale translation after swap');
          $('draft').value='ID QP-2027 50 mm';$('send').click();
          const reply=sent.at(-1);
          ov('translated',reply.id,'ID QB-2027 50 cm');
          const alert=document.querySelector('.attention');
          check(alert?.textContent.includes(t('identifier'))&&alert.textContent.includes(t('unit')),'missed ID/unit flag');
          check(!document.querySelector('[data-action="play"]'),'unexpected playback before confirmation');
          leave();begin('local');
        }
        return [pairs.length,directionsSeen.size];
      });
      assert.deepEqual(results,[6,12]);assert.deepEqual(errors,[]);
      console.log('PASS simulated',platform,'bridge, six model pairs, 12 directions, late translations, changed code and unit');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
