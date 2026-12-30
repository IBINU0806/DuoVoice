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
  await page.addInitScript(()=>{
   window.sent=[];window.storageWrites=0;
   const original=Storage.prototype.setItem;
   Storage.prototype.setItem=function(...args){window.storageWrites++;return original.apply(this,args)};
   window.OneVoice={post:s=>sent.push(JSON.parse(s))};
  });
  await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  const click=s=>page.locator(s).first().click();
  await click('[data-mode=local]');
  await page.locator('#auto').uncheck();await click('#preferences summary');

  for(const lang of ['vi','en','zh','ko']){
   await page.selectOption('#lang',lang);
   assert.equal(await page.locator('html').getAttribute('lang'),lang);
   for(const id of ['face','fontSize','keepHistory','historyList','clearHistory','reportIssue'])
    assert(await page.locator('#'+id).count(),`${lang}: #${id} is present`);
   assert((await page.locator('#face').getAttribute('aria-label')||await page.locator('label[for="face"]').textContent()||'').trim().length>0,`${lang}: facing control has a name`);
   await page.locator('#face').check();
   assert(await page.locator('#conversation').evaluate(el=>el.classList.contains('facing')));
   await page.locator('#face').uncheck();
   assert.equal(await page.locator('#conversation').evaluate(el=>el.classList.contains('facing')),false);
   for(const size of ['100','125','150']){
    await page.selectOption('#fontSize',size);
    assert.equal(await page.locator('#fontSize').inputValue(),size);
   }
  }
  await page.selectOption('#lang','vi');await page.selectOption('#dst','en');

  async function addTurn(i){
   const source=`Local item ${i} 709`;
   await page.locator('#draft').fill(source);await click('#send');
   const m=await page.evaluate(()=>sent.filter(x=>x.op==='translate').at(-1));
   assert(m,'local free text emits translate');
   await page.evaluate(([id,value])=>ov('translated',id,value),[m.id,`English item ${i} 709`]);
  }
  await addTurn(0);
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),0,'history is off by default');
  await page.locator('#keepHistory').check();
  for(let i=1;i<=21;i++)await addTurn(i);
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),20,'RAM history is capped at twenty');
  await page.evaluate(()=>leave());
  await click('[data-mode=local]');
  await click('#preferences summary');
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),20,'opted-in history survives a local leave in RAM');
  await page.locator('#historyList [data-action=forget]').first().click();
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),19,'forget removes one saved turn');
  await click('#clearHistory');
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),0);
  await addTurn(40);
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),1);
  await page.locator('#keepHistory').uncheck();
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),0,'opt-out clears all saved turns');

  const beforeReport=await page.evaluate(()=>sent.length);
  await click('#reportIssue');
  await page.waitForFunction(n=>sent.slice(n).some(m=>m.op==='copy'),beforeReport);
  const report=await page.evaluate(n=>sent.slice(n).find(m=>m.op==='copy'),beforeReport);
  assert(report,'issue report uses copy');
  assert(!JSON.stringify(report).includes('Local item'),'issue report excludes conversation content');

  await page.locator('#keepHistory').check();
  // Group listener turns must not enter the local opt-in history.
  await page.evaluate(()=>leave());
  await click('[data-mode=join]');
  await page.evaluate(()=>ov('found','peer','OV1-C-1234'));
  await click('#devices button');
  await page.evaluate(()=>ov('connected','peer',''));
  await page.evaluate(()=>ov('packet','peer',JSON.stringify({v:1,op:'msg',src:'en',text:'Group item 932',index:-1,seq:1})));
  const pending=await page.evaluate(()=>sent.filter(m=>m.op==='translate').at(-1));
  if(pending)await page.evaluate(id=>ov('translated',id,'Nhóm 932'),pending.id);
  await page.evaluate(()=>{leave();begin('local')});
  assert.equal(await page.locator('#historyList [data-action=forget]').count(),0,'group messages are never stored in local history');
  assert.equal(await page.evaluate(()=>storageWrites),0,'session history does not write browser storage');
  console.log('PASS facing/font controls, four locale labels, opt-in RAM history, report privacy and group isolation');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
