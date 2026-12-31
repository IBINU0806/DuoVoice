'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const context=await browser.newContext({viewport:{width:390,height:844}});
  await context.addInitScript(()=>{window.sent=[];window.OneVoice={post:s=>sent.push(JSON.parse(s))}});
  async function app(){const page=await context.newPage();page.setDefaultTimeout(3000);await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);return page}
  const local=await app();
  const click=(page,s)=>page.locator(s).first().click();
  await click(local,'[data-mode=local]');
  await local.selectOption('#lang','vi');await local.selectOption('#dst','en');
  await click(local,'#builder summary');await local.selectOption('#pattern','delivery');
  await local.locator('#numberA').fill('20');await local.locator('#numberB').fill('18');
  const before=await local.evaluate(()=>sent.length);
  await click(local,'#insertPattern');
  const draft=await local.locator('#draft').inputValue();
  assert(draft.includes('20')&&draft.indexOf('20')<draft.indexOf('18')&&draft.includes('18'));
  assert.equal(await local.evaluate(n=>sent.slice(n).filter(m=>['send','translate'].includes(m.op)).length,before),0,'inserting a pattern must not send');
  await click(local,'#send');
  const card=local.locator('#conversation .card').first();
  assert((await card.locator('b').textContent()).includes('20'));
  assert((await card.locator('b').textContent()).includes('18'));
  assert.equal(await card.getAttribute('data-origin'),'work');
  assert.equal(await local.evaluate(()=>sent.filter(m=>m.op==='translate').length),0,'work pattern should not call translation');

  await click(local,'#builder summary');await local.selectOption('#pattern','carton');
  await local.locator('#numberA').fill('003');assert(await local.locator('#numberB').isHidden());
  await click(local,'#insertPattern');
  assert((await local.locator('#draft').inputValue()).includes('003'),'leading zeroes are preserved');
  await click(local,'#builder summary');
  for(const invalid of ['1.5','-1']){
   await local.locator('#numberA').fill(invalid);
   const old=await local.locator('#draft').inputValue();
   assert(await local.locator('#insertPattern').isDisabled());
   assert.equal(await local.locator('#draft').inputValue(),old,`${invalid} must be rejected`);
  }

  // Exercise an outgoing pair packet and a listener receiving that packet.
  const sender=await app(),listener=await app();
  await sender.evaluate(()=>{begin('pair');channel.connect('listener')});
  await click(sender,'#builder summary');
  await sender.selectOption('#pattern','delivery');
  await sender.locator('#numberA').fill('20');await sender.locator('#numberB').fill('18');
  await click(sender,'#insertPattern');await click(sender,'#send');
  const outgoing=await sender.evaluate(()=>sent.find(m=>m.op==='send'));
  assert(outgoing,'pair sender emits a packet');
  await listener.evaluate(()=>{role='peer';lang='en';makeChannel();channel.connect('sender');display()});
  await listener.evaluate(value=>ov('packet','sender',value),outgoing.value);
  const received=listener.locator('#conversation .card').first();
  assert.equal(await received.getAttribute('data-origin'),'work');
  assert((await received.locator('b').textContent()).includes('20'));
  assert((await received.locator('b').textContent()).includes('18'));
  console.log('PASS delivery/carton patterns, numeric validation, no immediate send, local and pair work-origin turns');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
