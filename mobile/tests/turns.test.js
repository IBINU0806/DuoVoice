'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const page=await browser.newPage({viewport:{width:360,height:740}});
  page.setDefaultTimeout(3000);
  await page.addInitScript(()=>{window.sent=[];window.OneVoice={post:s=>sent.push(JSON.parse(s))}});
  await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  const click=s=>page.locator(s).first().click();
  await click('[data-mode=local]');
  await page.locator('#auto').uncheck();
  await page.selectOption('#lang','vi');
  await page.selectOption('#dst','en');

  let ticket=0;
  async function turn(button,index){
   const dir=await page.evaluate(key=>{
    const lang=document.getElementById('lang').value,dst=document.getElementById('dst').value;
    return key==='#mic'?{src:lang,dst}:{src:dst,dst:lang};
   },button);
   const {src,dst}=dir;
   const locale={vi:'vi-VN',en:'en-US',ko:'ko-KR',zh:'zh-CN'}[src];
   const text=`Test turn ${index} 709`;
   const before=await page.evaluate(()=>sent.length);
   await click(button);
   await page.waitForFunction(n=>sent.slice(n).some(m=>m.op==='mic'),before);
   const mic=await page.evaluate(n=>sent.slice(n).find(m=>m.op==='mic'),before);
   assert.equal(mic.id,locale,'recording uses the selected source locale');
   assert.equal(typeof mic.value,'string');
   assert(mic.value.length>0,'recording includes a turn ticket');
   await click(button);
   await page.waitForFunction(([n,id])=>sent.slice(n).some(m=>m.op==='finishMic'&&m.value===id),[before,mic.value]);
   await page.evaluate(([id,value])=>ov('heard',id,value),[mic.value,text]);
   assert.equal(await page.locator('#draft').inputValue(),text);
   await click('#send');
   const translate=await page.evaluate(n=>sent.slice(n).find(m=>m.op==='translate'),before);
   assert(translate,`${src}->${dst}: free text must request translation`);
   assert.equal(translate.src,src);assert.equal(translate.dst,dst);
   await page.evaluate(([id,value])=>ov('translated',id,value),[translate.id,`Translated ${index} 709`]);
   assert.equal(await page.locator('#conversation .card').first().locator('b').textContent(),`Translated ${index} 709`);
   return translate;
  }

  let last;
  for(let i=0;i<50;i++){
   last=await turn('#mic',i);
   last=await turn('#micOther',i);
  }
  assert.equal(await page.locator('#conversation .card').count(),10,'history stays capped at ten cards');

  // A cancelled turn and its late transcript must not replace a newer transcript.
  const start=await page.evaluate(()=>sent.length);
  await click('#mic');
  await page.waitForFunction(n=>sent.slice(n).some(m=>m.op==='mic'),start);
  const stale=await page.evaluate(n=>sent.slice(n).find(m=>m.op==='mic'),start);
  await click('#cancelMic');
  assert(await page.evaluate(n=>sent.slice(n).some(m=>m.op==='cancel'),start));
  await click('#mic');
  await page.waitForFunction(([n,id])=>sent.slice(n).some(m=>m.op==='mic'&&m.value!==id),[start,stale.value]);
  const fresh=await page.evaluate(([n,id])=>sent.slice(n).find(m=>m.op==='mic'&&m.value!==id),[start,stale.value]);
  await page.evaluate(([id,value])=>ov('heard',id,value),[fresh.value,'Newer transcript 991']);
  await page.evaluate(([id,value])=>ov('heard',id,value),[stale.value,'Stale transcript 112']);
  assert.equal(await page.locator('#draft').inputValue(),'Newer transcript 991');
  // Editing a completed translation restores the original text and its direction.
  const card=page.locator('#conversation .card').first();
  const source=await card.locator('p').textContent();
  await card.locator('[data-action=edit]').click();
  assert.equal(await page.locator('#draft').inputValue(),source);
  assert.equal(await page.locator('#lang').inputValue(),last.src);
  assert.equal(await page.locator('#dst').inputValue(),last.dst);

  const actions=page.locator('#conversation .card').first();
  const prior=await page.evaluate(()=>sent.length);
  await actions.locator('[data-action=slow]').click();
  await page.waitForFunction(n=>sent.slice(n).some(m=>m.op==='speak'&&m.rate==='slow'),prior);
  const copyStart=await page.evaluate(()=>sent.length);
  await actions.locator('[data-action=copy]').click();
  await page.waitForFunction(n=>sent.slice(n).some(m=>m.op==='copy'),copyStart);
  console.log('PASS 50 turns each direction, cancellation ticketing, edit direction, slow playback and copy');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
