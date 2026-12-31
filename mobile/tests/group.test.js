'use strict';
// Run one real UI per endpoint, substituting only the native transport and voice.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {resolve}=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const errors=[];
 try{
  const context=await browser.newContext({viewport:{width:360,height:760}});
  await context.addInitScript(()=>{
   window.outgoing=[];
   window.OneVoice={post:s=>outgoing.push(JSON.parse(s))};
  });
  async function app(){
   const page=await context.newPage();
   page.on('pageerror',e=>errors.push(String(e)));
   await page.goto(pathToFileURL(resolve('mobile/web/index.html')).href);
   return page;
  }
  const boss=await app();
  const name=await boss.evaluate(()=>{begin('cast');return room});
  const listeners=[];
  for(let i=0;i<30;i++){
   const page=await app(),id='L'+i;
   await page.evaluate(([i,name])=>{
     language(['en','vi','ko','zh'][i%4]);begin('join');
     ov('found','B',name);document.querySelector('#devices button').click();
     ov('verify','B','1234');$('yes').click();ov('connected','B','');
     if(!$('compose').hidden||role!=='listen')throw Error('listener sent content');
   },[i,name]);
   await boss.evaluate(id=>{ov('verify',id,'1234');$('yes').click();ov('connected',id,'')},id);
   listeners.push(page);
  }
  for(const index of [0,42,43]){
   const all=await boss.evaluate(index=>{
    outgoing.length=0;chosen=index;$('draft').value=WORDS[index][lang];$('send').click();
    return outgoing.filter(m=>m.op==='send');
   },index);
   assert.equal(all.length,30);
   const answers=await Promise.all(all.map(m=>listeners[Number(m.id.slice(1))].evaluate(([m,index])=>{
     outgoing.length=0;ov('packet','B',m.value);ov('packet','B',m.value);
     if(document.querySelector('.card b').textContent!==WORDS[index][lang]||
        outgoing.filter(a=>a.op==='speak').length!==1||$('ack').hidden)throw Error('bad or repeated delivery');
     $('ack').click();return outgoing.filter(a=>a.op==='send').map(a=>[m.id,a.value]);
   },[m,index])));
   const s=await boss.evaluate(messages=>{
     for(const [id,value] of messages)ov('packet',id,value);
     return channel.state();
   },answers.flat());
   assert.equal(s.seen,30);assert.equal(s.confirmed,30);
  }
  // A missing packet and a missing receipt must not cause group-wide replay.
  const first=await boss.evaluate(()=>{
    outgoing.length=0;chosen=0;$('draft').value=WORDS[0][lang];$('send').click();
    return outgoing.filter(m=>m.op==='send');
  });
  for(const msg of first.slice(0,29)){
    const replies=await listeners[Number(msg.id.slice(1))].evaluate(m=>{
      outgoing.length=0;ov('gone','unrelated','');ov('packet','B',m.value);
      if($('again').hidden||role!=='listen')throw Error('missing repeat control');
      if(m.id==='L0')$('again').click();
      return outgoing.filter(r=>r.op==='send').map(r=>r.value);
    },msg);
    if(msg.id!=='L28')await boss.evaluate(([id,list])=>list.forEach(v=>ov('packet',id,v)),[msg.id,replies]);
  }
  const retry=await boss.evaluate(()=>{
    if(!$('repeatLine').textContent.endsWith(' 1')||!$('progressLine').textContent.endsWith(' 2'))throw Error('counts');
    outgoing.length=0;$('retry').click();$('retry').click();
    return outgoing.filter(r=>r.op==='send');
  });
  assert.deepEqual(retry.map(m=>m.id),['L28','L29']);
  for(const m of retry){
   const seen=await listeners[Number(m.id.slice(1))].evaluate(m=>{
    outgoing.length=0;ov('packet','B',m.value);
    if(outgoing.filter(r=>r.op==='speak').length!==(m.id==='L29'?1:0))throw Error('duplicate playback');
    return outgoing.find(r=>r.op==='send').value;
   },m);
   await boss.evaluate(([id,v])=>ov('packet',id,v),[m.id,seen]);
  }
  assert.equal(await boss.locator('#retry').isHidden(),true);
  const left=await boss.evaluate(()=>{ov('gone','L29','');return channel.state()});
  assert.equal(left.count,29);assert.equal(left.confirmed,0);
  await boss.evaluate(()=>{
    leave();
    if($('lastSent').textContent||!$('dispatch').hidden)throw Error('retained old message');
    begin('pair');
    const original=window.setTimeout,timers=[];
    window.setTimeout=(cb,delay)=>delay===60000?timers.push(cb):original(cb,delay);
    ov('verify','pending','3441');ov('verify','next','5213');timers[0]();
    window.setTimeout=original;
    if($('code').textContent!=='5213'||outgoing.at(-1).op!=='reject')throw Error('expiration');
    leave();
  });
  assert.deepEqual(errors,[]);
  console.log('PASS simulated native bridge: 31 pages, 4 languages, 120 deliveries, repeat, retry, expiration, ACK, 1 departure');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
