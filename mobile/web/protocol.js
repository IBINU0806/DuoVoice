'use strict';
// Exact phrase matches and deliberately narrow work-shift patterns.
// Extra words (including negation, minutes or AM/PM) must not be dropped.
function workTranslation(text,src,dst,words) {
  function normalize(s) {
    return s.normalize('NFC').trim().toLowerCase().replace(/？/g,'?').replace(/[.!。！]+$/u,'').replace(/\s+/g,' ');
  }
  const clean=normalize(text);
  const entry=words.find(w=>normalize(w[src])===clean);
  if(entry)return entry[dst];
  if(src!=='en'||dst==='en')return null;
  const match=/^(?:the )?(next|morning|night) shift (?:starts|begins) at ([a-z]+|[0-9]{1,2})(?: o'clock)?$/.exec(clean);
  if(!match)return null;
  const digit=['','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve'];
  const n=/^[0-9]+$/.test(match[2])?Number(match[2]):digit.indexOf(match[2]);
  if(n<1||n>23)return null;
  const terms={
    next:['Ca tiếp theo','다음 근무','下一班'],
    morning:['Ca sáng','오전 근무','早班'],
    night:['Ca đêm','야간 근무','夜班']
  }[match[1]];
  return {vi:terms[0]+' bắt đầu lúc '+n+' giờ.',ko:terms[1]+'는 '+n+'시에 시작합니다.',
          zh:terms[2]+n+'点开始。'}[dst];
}
// Conservative flags for manual review. A clean result is not a semantic score.
function reviewFlags(source,src,translated,dst) {
  const flags=[];
  const numbers=s=>(s.normalize('NFKC').match(/[0-9]+(?:[.,:/-][0-9]+)*%?/g)||[]).join('|');
  const dozen={vi:/(?:^|\s)một tá(?=$|[\s.,!?])/iu,en:/\bdozen\b/i,ko:/한\s*다스/,zh:/一打/};
  if(numbers(source)!==numbers(translated)||
     dozen[src].test(source.normalize('NFC'))!==dozen[dst].test(translated.normalize('NFC')))flags.push('number');
  // Compare explicit part codes separately: the same digits can refer to another item.
  const ids=s=>(s.normalize('NFKC').match(/[A-Za-z]{1,10}[-_][0-9]+(?:[-_][A-Za-z0-9]+)*/g)||[]).join('|');
  if(ids(source)!==ids(translated))flags.push('identifier');
  const units={
    kg:/kg(?![a-z])|키로그램|킬로그램|公斤|千克/i,
    mm:/mm(?![a-z])|밀리미터|毫米/i,
    cm:/cm(?![a-z])|센티미터|厘米/i,
    celsius:/°\s*C|℃|摄氏|섭씨/i,
    currency:/VND|đồng|越南盾|베트남동|₫/i
  };
  if(Object.values(units).some(rx=>rx.test(source.normalize('NFKC'))!==rx.test(translated.normalize('NFKC'))))
    flags.push('unit');
  const polarity={
    vi: /(^|[\s.,!?])(không|chưa|đừng|chẳng|cấm)(?=$|[\s.,!?])/i,
    en: /\b(no|not|never|none|without|nobody|nothing|cannot)\b|n['’]t\b/i,
    zh: /不|没|无|禁止|未|勿|别再/,
    ko: /않|없|못|아니|금지|마세요|(?:^|\s)안(?=\s)/
  };
  const negatives=(s,k)=>(s.normalize('NFC').match(new RegExp(polarity[k],'gi'))||[]).length;
  if(negatives(source,src)!==negatives(translated,dst))
    flags.push('negation');
  return flags;
}
function session(role, words, send, show, changed) {
  const peers=new Set(), last=new Map(), received=new Set(), understood=new Set();
  const recipients=new Set(),repeat=new Set();
  let issued=0;
  let seq=0, recent=null, read=0;
  const limit=role==='cast'?30:1;
  function state(){return {count:peers.size,seen:received.size,confirmed:understood.size,seq};}
  function delivery(){
    const invited=recipients.size;
    return {invited,waiting:invited-received.size,repeat:repeat.size,
            left:issued-invited,late:seq?peers.size-invited:0};
  }
  function retryMissing(){
    if(role!=='cast'||!recent)return 0;
    const missing=[...recipients].filter(id=>!received.has(id));
    for(const id of missing)send(id,recent);
    return missing.length;
  }
  function requestRepeat(){
    if(role!=='listen'||!read||!peers.size)return false;
    for(const id of peers)send(id,{v:1,op:'repeat',seq:read});
    return true;
  }
  function connect(id){
    if(peers.size>=limit||peers.has(id))return false;
    peers.add(id);changed(state());return true;
  }
  function drop(id){
    if(role==='listen'&&peers.has(id))read=0;
    repeat.delete(id);peers.delete(id);recipients.delete(id);last.delete(id);received.delete(id);understood.delete(id);changed(state());
  }
  function emit(text,src,index){
    if(role==='listen'||!peers.size||!text.trim()||text.length>420)return false;
    recent={v:1,op:'msg',seq:++seq,src,text,index};
    received.clear();understood.clear();recipients.clear();repeat.clear();issued=peers.size;
    for(const id of peers)recipients.add(id);
    for(const id of recipients)send(id,recent);
    changed(state());return true;
  }
  function ack(){
    if(!read||role!=='listen')return;
    for(const id of peers)send(id,{v:1,op:'ack',seq:read});
  }
  function receive(id,raw){
    if(!peers.has(id)||typeof raw!=='string'||raw.length>4096)return;
    let p;try{p=JSON.parse(raw)}catch(e){return}
    if(!p||p.v!==1||!Number.isSafeInteger(p.seq)||p.seq<=0)return;
    if(p.op==='seen'||p.op==='ack'||(role==='cast'&&p.op==='repeat')){
      if(recent&&p.seq===seq&&recipients.has(id)){
        const before=received.size+understood.size;
        const asked=repeat.size;
        received.add(id);
        if(p.op==='ack'){understood.add(id);repeat.delete(id)}
        if(p.op==='repeat'&&!understood.has(id))repeat.add(id);
        if(before!==received.size+understood.size||asked!==repeat.size)changed(state());
      }
      return;
    }
    if(role==='cast'||p.op!=='msg'||!['vi','en','ko','zh'].includes(p.src)||
      typeof p.text!=='string'||!p.text.trim()||p.text.length>420)return;
    if(p.index!==-1&&(!Number.isInteger(p.index)||!words[p.index]||words[p.index][p.src]!==p.text))return;
    const before=last.get(id)||0;
    if(p.seq<before)return;
    send(id,{v:1,op:'seen',seq:p.seq});
    if(p.seq===before)return;
    last.set(id,p.seq);read=p.seq;show(p);
  }
  return {connect,drop,emit,ack,receive,state,delivery,retryMissing,requestRepeat};
}
if(typeof module!=='undefined'){module.exports=Object.assign(session,{session,workTranslation,reviewFlags})}
