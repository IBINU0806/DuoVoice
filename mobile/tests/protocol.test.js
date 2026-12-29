'use strict';
const assert=require('node:assert/strict');
const session=require('../web/protocol');
const words=[{vi:'Thử',en:'Test',ko:'시험',zh:'测试'}];
const {workTranslation}=session;
const shift=(s,k='vi')=>workTranslation(s,'en',k,words);
assert.equal(shift('The next shift starts at six.'),'Ca tiếp theo bắt đầu lúc 6 giờ.');
assert.equal(shift('Night shift starts at 22','zh'),'夜班22点开始。');
assert.equal(shift('The morning shift begins at 8','ko'),'오전 근무는 8시에 시작합니다.');
assert.equal(shift('TEST!'),'Thử');
for(const s of ['The next shift does not start at six','The next shift starts at six thirty',
 'Next shift starts at 18:10','Next shift starts at 24','Next shift starts at 6 pm']){
  assert.equal(shift(s),null);
}
for(const count of [1,11,20,30]){
  const listeners=[], delivered=Array(count).fill(0);
  const host=session('cast',words,(i,p)=>listeners[i].receive('manager',JSON.stringify(p)),
    ()=>assert.fail('listener injection'),()=>{});
  for(let i=0;i<count;i++){
    const l=session('listen',words,(id,p)=>host.receive(i,JSON.stringify(p)),
      p=>{assert.equal(p.text,'Thử');delivered[i]++},()=>{});
    assert(l.connect('manager'));assert(host.connect(i));listeners.push(l);
    assert(!l.emit('test','en',-1));
  }
  if(count===30)assert(!host.connect(31));
  for(let n=1;n<=100;n++){
    assert(host.emit('Thử','vi',0));
    assert.deepEqual(host.state(),{count,seen:count,confirmed:0,seq:n});
    for(const l of listeners){l.ack();l.ack()}
    assert.equal(host.state().confirmed,count);
  }
  const msg={v:1,op:'msg',seq:101,src:'vi',index:0,text:'Thử'};
  host.receive(0,JSON.stringify(msg));
  listeners[0].receive('stranger',JSON.stringify(msg));
  for(const extra of [{seq:1},{seq:100},{text:'x'},{index:20},{src:'xx'},{v:2},{seq:-2}]){
    listeners[0].receive('manager',JSON.stringify({...msg,...extra}));
  }
  assert(delivered.every(n=>n===100));
  host.drop(0);assert.equal(host.state().confirmed,count-1);
  console.log('PASS',count,'listeners × 100 turns');
}
let delivered=0;
const a=session('pair',words,(i,p)=>b.receive('a',JSON.stringify(p)),()=>delivered++,()=>{});
const b=session('peer',words,(i,p)=>a.receive('b',JSON.stringify(p)),()=>delivered++,()=>{});
assert(a.connect('b')&&b.connect('a')&&!a.connect('x'));
a.emit('Hello','en',-1);b.emit('Chào','vi',-1);assert.equal(delivered,2);
console.log('PASS duplex text and pair limit');
