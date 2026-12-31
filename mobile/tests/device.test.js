'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  for(const ios of [false,true]){
   const page=await browser.newPage({viewport:{width:320,height:640}});
   await page.addInitScript(ios=>{
    window.sent=[];
    if(ios)window.webkit={messageHandlers:{bridge:{postMessage:m=>sent.push(m)}}};
    else window.OneVoice={post:s=>sent.push(JSON.parse(s))};
   },ios);
   await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
   await page.locator('#readiness summary').click();
   for(const code of ['vi','en','ko','zh']){
    await page.selectOption('#lang',code);
    const result=await page.evaluate(ios=>{
     const button=$('deviceCheck'),status=$('deviceStatus');
     button.click();button.click();
     const id=sent.at(-1).id;
     ov('audioStatus',id,JSON.stringify(ios?
       {voices:['en','zh','other'],recognition:['ko'],engine:true}:
       {voices:['en','zh'],engine:false}));
     const first=status.textContent;
     if(button.disabled||!first.includes(langs.en)||!first.includes(langs.zh)||first.includes('other'))return false;
     if(!first.includes(ios?t('asrLocales'):t('asrOff'))||!first.includes(t('audioNote')))return false;
     button.click();
     const next=sent.at(-1).id;
     ov('audioStatus',id,'');
     if(!button.disabled)return false;
     ov('audioStatus',next,'{');
     if(button.disabled||status.textContent!==t('deviceFail'))return false;
     button.click();
     ov('audioStatus',sent.at(-1).id,'{"voices":[],"engine":true}');
     if(!status.textContent.includes(t('voiceNone'))||!status.textContent.includes(t('asrTest')))return false;
     return document.documentElement.scrollWidth<=innerWidth;
    },ios);
    assert(result,code);
   }
   assert.equal(await page.evaluate(()=>sent.filter(m=>m.op==='audioStatus').length),12);
   assert(await page.evaluate(()=>sent.every(m=>['audioStatus','models'].includes(m.op))));
   await page.evaluate(()=>{
    $('deviceCheck').click();
    const id=sent.at(-1).id;
    begin('local');leave();ov('audioStatus',id,'invalid');
    if($('deviceStatus').textContent||$('deviceCheck').disabled)throw Error('stale audio status');
   });
   await page.close();
  }
  console.log('PASS speech inventory, four languages, Android and iOS bridges, no microphone or download request');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
