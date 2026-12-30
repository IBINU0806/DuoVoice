'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    const page=await browser.newPage({viewport:{width:360,height:740}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.addInitScript(()=>{
      window.sent=[];window.OneVoice={post:s=>sent.push(JSON.parse(s))};
    });
    await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
    await page.evaluate(()=>{
      const check=(v,k)=>{if(!v)throw Error(k)};
      begin('local');
      $('detect').checked=true;
      for(let i=0;i<20;i++){
        const before=lang,other=$('dst').value;
        $('silence').value=['350','450','650'][i%3];
        $('mic').click();
        const request=sent.at(-1);
        check(request.id===locales[before]&&request.detect===locales[other],'pair mismatch');
        check(request.pause===$('silence').value,'pause length lost');
        ov('detected',request.value,other);
        ov('heard',request.value,WORDS[i][other]);
        check(lang===before&&!$('suggest').hidden&&sent.at(-1)===request,'must wait for direction confirmation');
        $('suggest').click();
        check($('draft').value===WORDS[i][other]&&lang===other&&$('dst').value===before,'draft lost');
        $('send').click();
        check(sent.at(-1).op==='speak'&&sent.at(-1).id===locales[before],'incorrect voice');
      }
      for(const detected of [[],['vi','en'],['de']]){
        $('mic').click();const id=sent.at(-1).value;
        for(const speech of detected)ov('detected',id,speech);
        ov('heard',id,'Alex');
        check($('suggest').hidden&&$('notice').textContent===t('uncertain'),'ambiguous language');
      }
      $('mic').click();const forgotten=sent.at(-1).value;
      ov('interrupted','','');ov('heard',forgotten,'must ignore');
      check(!listening&&$('draft').value==='Alex','interruption lost original draft');
      $('mic').click();ov('heard',sent.at(-1).value,'X'.repeat(421));
      check($('notice').textContent===t('tooLong')&&$('draft').value==='Alex','oversize transcript silently cut');
      $('mic').click();ov('heard',sent.at(-1).value,'  ');
      check($('notice').textContent===t('unclear'),'silence');
      $('keepHistory').click();
      $('draft').value=WORDS[0][lang];$('send').click();
      check($('historyList').children.length===1,'missing history');
      const now=Date.now;
      Date.now=()=>now()+901000;
      options.refresh();
      check(!$('historyList').children.length,'expired history');
      Date.now=now;
      $('draft').value='Delayed source 300';$('send').click();
      const old=sent.at(-1);
      $('clearHistory').click();
      ov('translated',old.id,'Delayed result 300');
      check(!$('historyList').children.length,'cleared history resurrected');
    });
    assert.deepEqual(errors,[]);
    console.log('PASS 20 simulated turn confirmations, ambiguous inputs, all pauses, interruptions, expiry and clear');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
