'use strict';
// NODE_PATH can point at a local installation of playwright-core.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  const page=await browser.newPage({viewport:{width:360,height:740}});
  page.setDefaultTimeout(3000);
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  await page.addInitScript(()=>{window.sent=[];window.OneVoice={post:s=>sent.push(JSON.parse(s))}});
  await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT});
  const click=s=>page.locator(s).first().click();
  for(const lang of ['vi','en','zh','ko']){
   await page.selectOption('#lang',lang);await click('[data-mode=local]');
   for(const dst of ['vi','en','zh','ko'].filter(x=>x!==lang)){
    await page.selectOption('#dst',dst);await click('#phrases button');await click('#send');
    assert.equal(await page.locator('.card b').first().textContent(),await page.evaluate(k=>WORDS[0][k],dst));
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
   }
   await click('#leave');
  }
  await click('[data-mode=join]');
  await page.evaluate(()=>ov('found','NOPE','OV1-C-1234'));
  await click('#devices button');
  await page.evaluate(()=>ov('verify','NOPE','1400'));await click('#no');
  assert(await page.evaluate(()=>sent.at(-1).op==='reject'&&!sent.some(m=>m.op==='accept')));
  await page.evaluate(()=>ov('gone','NOPE',''));
  assert(await page.locator('#verify').isHidden());
  await click('[data-mode=join]');
  await page.evaluate(()=>ov('found','ABCD','OV1-C-1234'));
  await click('#devices button');
  await page.evaluate(()=>ov('verify','ABCD','0543'));await click('#yes');
  await page.evaluate(()=>{ov('connected','ABCD','');ov('packet','ABCD',JSON.stringify({v:1,op:'msg',src:'vi',text:WORDS[0].vi,index:0,seq:1}))});
  assert(await page.locator('#compose').isHidden());
  await click('#ack');
  assert(await page.evaluate(()=>sent.some(m=>m.op==='send'&&JSON.parse(m.value).op==='ack')));
  await page.evaluate(()=>{
    ov('packet','ABCD',JSON.stringify({v:1,op:'msg',src:'vi',text:'Thùng số 3',index:-1,seq:2}));
    ov('translated',sent[sent.length-1].id,'상자');
  });
  assert(await page.locator('#ack').isHidden());
  assert(await page.locator('.attention').isVisible());
  assert(await page.evaluate(()=>sent[sent.length-1].op==='translate'));
  await click('.attention+button');
  assert(await page.locator('#ack').isVisible());
  await page.evaluate(()=>{
    ov('packet','ABCD',JSON.stringify({v:1,op:'msg',src:'vi',text:'20 thùng',index:-1,seq:3}));
    const id=sent[sent.length-1].id;
    document.getElementById('quiet').click();
    ov('translated',id,'20개');
    if(sent[sent.length-1].op!=='quiet')throw Error('Late audio after Stop');
  });
  await click('#leave');assert.equal(await page.locator('.card').count(),0);
  await page.evaluate(()=>{
    const post=window.OneVoice.post;
    window.OneVoice.post=s=>{
      post(s);const m=JSON.parse(s);
      if(m.op==='translate')setTimeout(()=>ov('translated',m.id,'OK'),0);
    }
  });
  await click('#readiness summary');await click('#prepare');
  await page.waitForFunction(()=>document.getElementById('notice').textContent.includes('12/12'));
  assert.equal(await page.evaluate(()=>sent.filter(m=>m.id.startsWith('pack-')).length),12);
  await click('#micCheck');
  await page.evaluate(()=>{ov('micTest','','recording');ov('micTest','','silent')});
  assert(await page.locator('#micCheck').isEnabled());
  await click('#micCheck');
  await page.evaluate(()=>ov('error','','permission'));
  assert(await page.locator('#micCheck').isEnabled());
  assert(await page.evaluate(()=>$('notice').textContent===t('permission')));
  // Exercise the iOS message format separately. Chrome does not run Swift or WKWebView.
  const ios=await browser.newPage({viewport:{width:320,height:640}});
  ios.on('pageerror',e=>errors.push(String(e)));
  await ios.addInitScript(()=>{
    window.messages=[];
    window.webkit={messageHandlers:{bridge:{postMessage:m=>messages.push(m)}}};
  });
  await ios.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
  const turns=await ios.evaluate(()=>{
    if(!$('micCheck').hidden)throw Error('Android-only mic test exposed');
    let n=0;
    begin('local');
    for(const src of Object.keys(langs)){
      language(src);
      for(const dst of Object.keys(langs)){
        if(src===dst)continue;
        $('dst').value=dst;
        for(const [index,w] of WORDS.entries()){
          $('group').value=String(w.group);phrases();
          const choice=[...$('phrases').children].find(b=>b.textContent===w[src]);
          choice.click();
          if(chosen!==index)throw Error('Incorrect preset');
          $('send').click();
          const last=messages.at(-1);
          if(last.op!=='speak'||last.id!==locales[dst]||last.value!==w[dst]||
             document.querySelector('.card b').textContent!==w[dst])throw Error([src,dst,index]);
          n++;
        }
      }
    }
    if($('conversation').children.length!==10)throw Error('History limit');
    language('vi');$('dst').value='en';
    $('mic').click();ov('error','','permission');
    if(listening||$('send').disabled)throw Error('Cannot type after denying microphone');
    $('draft').value='Kiểm thử nhập tay 709';$('send').click();
    const m=messages.at(-1);
    if(m.op!=='translate'||m.src!=='vi'||m.dst!=='en'||typeof m.id!=='string')throw Error('Invalid bridge request');
    leave();ov('translated',m.id,'Late reply 709');
    if($('conversation').childElementCount||messages.at(-1).op!=='stop')throw Error('Late callback after exit');
    return n;
  });
  assert.equal(turns,720);
  console.log('PASS 720 phrase selections, iOS bridge simulation, permission fallback and exit');
  console.log('PASS manual review, delayed voice cancellation, offline setup, silence');
  assert.deepEqual(errors,[]);console.log('PASS UI 12 directions, approval, group listener, ACK, exit');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
