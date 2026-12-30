'use strict';
const assert=require('node:assert/strict');
const {reviewFlags,session,workTranslation}=require('../web/protocol');
assert.equal(workTranslation('The next shift starts at six?', 'en','vi',[]),null);
assert.equal(workTranslation('Ready?', 'en','vi',[{en:'Ready.',vi:'Sẵn sàng.'}]),null);
assert.deepEqual(reviewFlags('Nhận 18 thùng, thiếu 2 so với 20','vi','18 received, short by 2 of 20','en'),[]);
assert.deepEqual(reviewFlags('Nhận 18 thùng, thiếu 2 so với 20','vi','18 received out of 20','en'),['number']);
assert.deepEqual(reviewFlags('Không xuất lô này trước 15h','vi','Ship this batch before 15:00','en'),['number','negation']);
assert.deepEqual(reviewFlags('Không phải không giao','vi','Do not deliver','en'),['negation']);
assert.deepEqual(reviewFlags('1.000 thùng','vi','1,000 boxes','en'),['number']);
assert.deepEqual(reviewFlags('Một tá thùng','vi','One box','en'),['number']);
assert.deepEqual(reviewFlags('한 다스','ko','一打','zh'),[]);
for(const [text,src,translation,dst] of [
 ['Thùng số 3 thuộc đơn nào?','vi','어떤 번호 상자?','ko'],
 ['Who is responsible for shift 7 today?','en','谁对今天的班次负责？','zh'],
 ['오늘 13번 근무조는 누가 담당하나요?','ko','Who is the consolidated tank today?','en']
])assert.deepEqual(reviewFlags(text,src,translation,dst),['number']);
assert.deepEqual(reviewFlags('Box 3','en','Thùng 3','vi'),[]);
assert.deepEqual(reviewFlags('Box 3','en','Thùng','vi'),['number']);
assert.deepEqual(reviewFlags('3 vs 50','en','50 và 3','vi'),['number']);
assert.deepEqual(reviewFlags('1.5 mm','en','15 mm','vi'),['number']);
assert.deepEqual(reviewFlags('Không nhận 18 thùng','vi','Received 18 boxes','en'),['negation']);
assert.deepEqual(reviewFlags('Chưa có hàng','vi','货还没到','zh'),[]);
assert.deepEqual(reviewFlags("We didn't receive 18 boxes",'en','已收到15箱','zh'),['number','negation']);
assert.deepEqual(reviewFlags("This batch is not ready",'en','아직 준비되지 않았습니다','ko'),[]);
assert.deepEqual(reviewFlags("23:10",'en','23.10','vi'),['number']);
assert.deepEqual(reviewFlags('AB-2048','en','BA-2048','zh'),['identifier']);
assert.deepEqual(reviewFlags('30 mm','vi','30 cm','en'),['unit']);
assert.deepEqual(reviewFlags('30 kg','en','30公斤','zh'),[]);
assert.deepEqual(reviewFlags('서류를 확인하는 동안 기다리세요.','ko','Wait while I check the papers.','en'),[]);
assert.deepEqual(reviewFlags('안 됩니다','ko','You can do it','en'),['negation']);
const s=session('cast',[],()=>{},()=>{},()=>{});
s.connect('old');s.emit('One','en',-1);s.connect('new');
s.receive('new',JSON.stringify({op:'ack',v:1,seq:1}));
assert.equal(s.state().confirmed,0);
s.receive('old',JSON.stringify({op:'ack',v:1,seq:1}));
assert.equal(s.state().confirmed,1);
s.drop('old');s.connect('old');
s.receive('old',JSON.stringify({op:'ack',v:1,seq:1}));
assert.equal(s.state().confirmed,0);
const displayed=[],replies=[];
const client=session('listen',[],(id,p)=>replies.push([id,p.seq]),p=>displayed.push(p.text),()=>{});
client.connect('boss');
for(const seq of [2,1,2])client.receive('boss',JSON.stringify({v:1,op:'msg',src:'vi',seq,index:-1,text:'Ca '+seq}));
assert.deepEqual(displayed,['Ca 2']);
client.drop('boss');client.connect('other');client.ack();
assert(!replies.some(([id])=>id==='other'));
console.log('PASS numbers, polarity, membership, reordered delivery and stale ACK checks');
