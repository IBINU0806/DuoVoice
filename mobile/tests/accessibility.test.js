'use strict';
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const page=await browser.newPage({viewport:{width:320,height:640}});
  await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  for(const lang of ['vi','en','zh','ko']){
   await page.selectOption('#lang',lang);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`${lang}: narrow layout overflows`);
   await page.evaluate(()=>{document.body.style.fontSize='32px'});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`${lang}: large text overflows`);
   await page.evaluate(()=>{document.body.style.fontSize=''});
   await page.keyboard.press('Tab');
   const focused=await page.evaluate(()=>({tag:document.activeElement.tagName,outline:getComputedStyle(document.activeElement).outlineStyle,width:getComputedStyle(document.activeElement).outlineWidth}));
   assert.notEqual(focused.outline,'none',`${lang}: keyboard focus is not visible`);
   await page.evaluate(()=>{
    const lum=s=>{const v=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*v[0]+.7152*v[1]+.0722*v[2]};
    for(const el of document.querySelectorAll('button.go,.grid button,#mic,#micOther')){
     const cs=getComputedStyle(el),bg=cs.backgroundColor,fg=cs.color;
     const contrast=(Math.max(lum(bg),lum(fg))+.05)/(Math.min(lum(bg),lum(fg))+.05);
     if(contrast<4.5)throw Error(`Button contrast ${contrast.toFixed(2)}:1`);
    }
   });
  }
  for(const width of [320,360,390,412,768]){
   await page.setViewportSize({width,height:740});
   for(const language of ['vi','en','ko','zh']){
    await page.selectOption('#lang',language);
    await page.evaluate(()=>{
      if(document.querySelector('.grid').getBoundingClientRect().bottom>innerHeight)
        throw Error('Modes require scrolling');
      begin('local');
      for(const id of ['mic','micOther','swap','send','leave','phraseSearch']){
        if($(id).getBoundingClientRect().height<44)throw Error('Small control '+id);
      }
      if(!$('previous').hidden)throw Error('Empty history');
      for(let i=0;i<2;i++){$('phrases').children[i].click();$('send').click()}
      if($('previous').hidden||document.documentElement.scrollWidth>innerWidth)throw Error('Conversation layout');
      leave();
    });
   }
  }
  console.log('PASS narrow layout, 200% text, keyboard focus and primary button contrast in vi/en/zh/ko');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
