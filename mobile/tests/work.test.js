'use strict';
const assert=require('node:assert/strict');
const {render,translate,patterns}=require('../web/work');
const codes=['vi','en','ko','zh'];
let checked=0;
assert.equal(Object.keys(patterns).length,24);
const {fields}=require('../web/work');
for(const pattern of Object.values(patterns)){
  assert.equal(pattern.title.length,4);
  for(const f of pattern.fields)assert(fields[f].length===4&&fields[f].every(Boolean));
  for(const code of codes){
    for(const template of [pattern[code],...((pattern.aliases||{})[code]||[])]){
      assert.equal(template.split('#').length-1,pattern.fields.length);
    }
  }
}
assert.equal(translate('实际数量比计划多007件。','zh','vi'),'Số lượng thực tế nhiều hơn kế hoạch 007 chiếc.');
assert.equal(translate('实际数量比计划少007件。','zh','vi'),'Số lượng thực tế ít hơn kế hoạch 007 chiếc.');
assert.equal(translate('Chuyền số 03 đã bàn giao cho đội 7.','vi','ko'),'03번 라인을 7팀에 인계했습니다.');
assert.equal(translate('Số lượng thực tế không ít hơn kế hoạch 3 chiếc.','vi','en'),null);
assert.equal(translate('The shuttle arrived 2.5 minutes late.','en','vi'),null);
assert.equal(translate('第3队向谁汇报进度？','zh','en'),'Who does crew 3 report progress to?');
assert.equal(translate('어제 5명이 휴가를 냈습니다.','ko','vi'),'Hôm qua có 5 người nghỉ phép.');
for(const [key,p] of Object.entries(patterns)){
  for(const args of [['0','1'],['0003','020'],['123456','987654']]){
    for(const src of codes){
      const input=render(key,src,...args);
      assert(input&&input.includes(args[0]));
      if(p.fields.length===2)assert(input.includes(args[1]));
      for(const dst of codes.filter(d=>d!==src)){
        assert.equal(translate(input,src,dst),render(key,dst,...args),key+' '+src+dst);
        assert.equal(translate('NOT '+input,src,dst),null);
        assert.equal(translate(input+' now',src,dst),null);
        assert.equal(translate(input.replace(args[0],'-'+args[0]),src,dst),null);
        checked++;
      }
    }
  }
}
assert.equal(translate('Thùng số 3 thuộc đơn nào?','vi','ko'),'3번 상자는 어느 주문 건인가요?');
assert.equal(translate('Who is responsible for shift 7 today?','en','zh'),'今天谁负责第7班？');
assert.equal(translate('오늘 13번 근무조는 누가 담당하나요?','ko','en'),'Who is responsible for shift 13 today?');
assert.equal(translate('我这周在007号车间工作。','zh','vi'),'Tôi làm ở phân xưởng số 007 tuần này.');
assert.equal(translate('Thùng số ００３ thuộc đơn nào？','vi','zh'),'003号箱属于哪个订单？');
assert.equal(translate('Thùng số 3 không thuộc đơn nào?','vi','ko'),null);
assert.equal(translate('I work in workshop 5 this week?','en','ko'),null);
assert.equal(translate('I work in workshop 5 this week. No.','en','ko'),null);
assert.equal(translate('Thùng số 3 thuộc đơn nào.','vi','ko'),null);
for(const n of ['','-3','1234567','½','3.1','7:15','1e2','2+2','1,000','x','3 4',' 3','02A']){
  assert.equal(render('delivery','vi','10',n),null);
  assert.equal(translate('Thùng số '+n+' thuộc đơn nào?','vi','ko'),null);
}
console.log('PASS',checked,'workplace translations plus rejection of ambiguous input');
