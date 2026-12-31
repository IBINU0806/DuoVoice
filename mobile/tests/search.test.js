'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844}});
  page.setDefaultTimeout(3000);
  await page.addInitScript(()=>{window.sent=[];window.OneVoice={post:s=>sent.push(JSON.parse(s))}});
  await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  await page.locator('[data-mode=local]').click();
  await page.locator('#auto').uncheck();
  const count=()=>page.locator('#phrases button').count();
  const base=await count();
  for(const lang of ['vi','en','ko','zh']){
   await page.selectOption('#lang',lang);
   const target=await page.evaluate(k=>WORDS.find(w=>w.group!==Number(document.getElementById('group').value))[k],lang);
   assert(target,`${lang}: test phrase exists outside selected group`);
   await page.locator('#phraseSearch').fill(target.replace(/\s+/g,'   '));
   assert(await page.locator('#phrases button').count()>0,`${lang}: search finds another category`);
   assert.equal(await page.locator('#phrases button').first().textContent(),target);
   const before=await page.evaluate(()=>sent.length);
   await page.locator('#phrases button').first().click();
   assert.equal(await page.locator('#draft').inputValue(),target,`${lang}: selecting result fills draft`);
   assert.equal(await page.evaluate(n=>sent.slice(n).filter(m=>['send','translate'].includes(m.op)).length,before),0,'selection never sends');
   await page.locator('#phraseSearch').fill('no-such-phrase-999');
   assert.equal(await page.locator('#phrases button').count(),0);
   assert((await page.locator('#searchStatus').textContent()).trim().length>0,`${lang}: localized no-match feedback`);
   await page.locator('#clearSearch').click();
   assert.equal(await page.locator('#phraseSearch').inputValue(),'');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'phraseSearch');
   assert.equal(await count(),base,`${lang}: empty query restores selected category`);
  }

  await page.selectOption('#lang','vi');
  const vietnamese=await page.evaluate(()=>WORDS.find(w=>w.group!==Number($('group').value)).vi);
  const folded=vietnamese.normalize('NFD').replace(/\p{M}/gu,'').replace(/[đĐ]/g,'d');
  await page.locator('#phraseSearch').fill(folded);
  assert.equal(await page.locator('#phrases button').first().textContent(),vietnamese,'Vietnamese accents and đ/d fold together');
  await page.selectOption('#lang','en');
  assert.equal(await page.locator('#phraseSearch').inputValue(),'','language change clears search');
  await page.locator('#phraseSearch').fill('temporary');
  await page.evaluate(()=>leave());
  await page.locator('[data-mode=local]').click();
  assert.equal(await page.locator('#phraseSearch').inputValue(),'','leaving clears search');
  console.log('PASS cross-category search, four source languages, Vietnamese folding, clear/focus, selection and reset');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
