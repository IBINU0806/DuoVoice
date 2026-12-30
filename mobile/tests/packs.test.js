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
  const getSent=()=>page.evaluate(()=>sent);
  await click('#readiness summary');
  await page.waitForFunction(()=>sent.some(m=>m.op==='models'));
  let models=(await getSent()).filter(m=>m.op==='models').at(-1);
  await page.evaluate(id=>ov('models',id,'vi,ko,zh'),models.id);
  assert.equal(await page.locator('#modelList button').count(),3);

  await page.locator('#modelList button').first().click();
  assert(await page.locator('#removePrompt').isVisible());
  await click('#keepModel');
  assert(await page.locator('#removePrompt').isHidden());
  assert.equal((await getSent()).filter(m=>m.op==='removeModel').length,0,'cancel must not remove a model');

  await page.locator('#modelList button').first().click();
  await click('#removeModel');
  let removal=(await getSent()).filter(m=>m.op==='removeModel').at(-1);
  assert.equal(removal.id,'vi');
  await page.evaluate(id=>ov('removed',id,'error'),removal.id);
  assert(await page.locator('#notice').textContent().then(s=>s.length>0));
  assert(await page.locator('#prepare').isEnabled());
  models=(await getSent()).filter(m=>m.op==='models').at(-1);
  await page.evaluate(id=>ov('models',id,'vi,ko,zh'),models.id);

  // Record successful direction statuses, then confirm deletion clears only matching entries.
  await click('#prepare');
  for(let i=0;i<12;i++){
   await page.waitForFunction(n=>sent.filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length>n,i);
   const msgs=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-'));
   await page.evaluate(id=>ov('translated',id,'OK'),msgs.at(-1).id);
  }
  await page.waitForFunction(()=>document.getElementById('prepare').disabled===false);
  models=(await getSent()).filter(m=>m.op==='models').at(-1);
  await page.evaluate(id=>ov('models',id,'vi,ko,zh'),models.id);
  const before=await page.evaluate(()=>[...packStatus.keys()]);
  assert.equal(before.length,12);
  await page.locator('#modelList button').first().click();
  await click('#removeModel');
  removal=(await getSent()).filter(m=>m.op==='removeModel').at(-1);
  await page.evaluate(id=>ov('removed',id,'ok'),removal.id);
  const after=await page.evaluate(()=>[...packStatus.keys()]);
  assert.equal(after.length,6);
  assert(after.every(pair=>!pair.includes('vi')));
  models=(await getSent()).filter(m=>m.op==='models').at(-1);
  await page.evaluate(id=>ov('models',id,'ko,zh'),models.id);

  // A delayed callback after cancellation must not continue the run.
  await click('#prepare');
  await page.waitForFunction(()=>sent.some(m=>m.op==='translate'&&m.id.startsWith('pack-')));
  const first=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).at(-1).id;
  const countBeforeCancel=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length;
  await click('#cancelSetup');
  await page.evaluate(id=>ov('translated',id,'late response'),first);
  await page.waitForTimeout(30);
  assert.equal((await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length,countBeforeCancel);
  assert(await page.locator('#prepare').isEnabled());

  // Storage failure stops the current run; retry can complete all directions.
  const startCount=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length;
  await click('#prepare');
  await page.waitForFunction(n=>sent.filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length>n,startCount);
  let translated=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).at(-1);
  await page.evaluate(id=>ov('storage',id,''),translated.id);
  await page.waitForFunction(()=>!document.getElementById('prepare').disabled);
  assert.equal(await page.locator('#notice').textContent(),await page.evaluate(()=>t('storage')));
  const retryStart=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length;
  await click('#prepare');
  for(let i=0;i<12;i++){
   await page.waitForFunction(n=>sent.filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).length>n,retryStart+i);
   translated=(await getSent()).filter(m=>m.op==='translate'&&m.id.startsWith('pack-')).at(-1);
   await page.evaluate(id=>ov('translated',id,'OK'),translated.id);
  }
  await page.waitForFunction(()=>document.getElementById('notice').textContent.includes('12/12'));
  console.log('PASS models, remove confirmation/cancel/failure/success, setup cancellation, storage error and retry');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
