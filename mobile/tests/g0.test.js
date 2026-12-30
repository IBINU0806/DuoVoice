'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const page=await browser.newPage({viewport:{width:360,height:740}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(resolve('docs/mobile/g0/prototype.html')).href);
  const count=await page.evaluate(async()=>{
   const check=condition=>{if(!condition)throw Error(pair+' '+mode+' '+el('status').textContent)};
   const click=act=>document.querySelector('[data-act='+act+']').click();
   const select=(id,value)=>{el(id).value=value;el(id).dispatchEvent(new Event('change',{bubbles:true}))};
   let count=0;
   for(const a of Object.keys(names))for(const b of Object.keys(names)){
    if(a===b)continue;
    reset();select('a',a);select('b',b);check(pair.join() === [a,b].join());
    click('load');el('network').click();check(mode==='setup'&&!packs.size);
    click('load');check(mode==='setup'&&!packs.size);el('network').click();
    click('load');await new Promise(resolve=>setTimeout(resolve,1050));
    el('network').click();check(!online&&packs.has(key()));
    click('talk');click('first');click('deny');check(mode==='type'&&!mic);
    click('submit');check(document.querySelector('.answer p').textContent===lines[0][b]);
    click('talk');click('allow');click('first');click('talk');check(mode==='talk');
    click('first');click('finish');check(document.querySelector('.answer p').textContent.includes('18'));
    click('edit');click('submit');check(mode==='edit');
    el('input').value=lines[0][a];click('submit');click('replay');
    check(el('status').textContent.includes(lines[0][b]));
    click('second');click('finish');check(document.querySelector('.answer p').textContent===lines[1][a]);
    check(document.body.scrollWidth<=innerWidth);count++;
   }
   return count;
  });
  assert.equal(count,12);assert.deepEqual(errors,[]);
  console.log('PASS G0 12 directions, interruption, offline recovery, mic denial, typing, correction, replay, reply');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
