'use strict';
// Retention is opt-in, volatile, limited to this process and never records a room.
function updatePrevious(){$('previous').hidden=role!=='local'||$('conversation').children.length<2}
function conversationOptions(){
  const ttl=15*60*1000,items=[];
  let timer,version=0;
  function prune(){
    clearTimeout(timer);
    while(items.length&&items[items.length-1].expires<=Date.now())items.pop();
    set('historyList','');
    if(items.length)timer=setTimeout(prune,Math.max(1,items[items.length-1].expires-Date.now()));
    if(role!=='local'||document.hidden)return;
    for(const item of items){
      const row=document.createElement('article');
      const from=document.createElement('p'),to=document.createElement('b');
      from.textContent=item.input;from.lang=item.src;
      to.textContent=item.value;to.lang=item.dst;
      const forget=button(t('forget'),()=>{
        const index=items.indexOf(item);
        if(index>=0)items.splice(index,1);
        prune();
      });
      forget.dataset.action='forget';
      row.append(from,to,forget);
      $('historyList').appendChild(row);
    }
    $('clearHistory').disabled=!$('keepHistory').checked;
  }
  function clear(){
    items.length=0;version++;prune();
  }
  function retain(job,value){
    if(role!=='local'||!$('keepHistory').checked||job.retention!==version)return;
    items.unshift({input:job.input,value,src:job.src,dst:job.dst,expires:Date.now()+ttl});
    if(items.length>20)items.pop();
    prune();
  }
  $('keepHistory').onchange=clear;
  $('clearHistory').onclick=clear;
  $('face').onchange=()=>$('conversation').classList.toggle('facing',$('face').checked);
  $('fontSize').onchange=()=>{
    const value=$('fontSize').value;
    if(['100','125','150'].includes(value))$('workspace').dataset.size=value;
  };
  $('reportIssue').onclick=()=>{
    // Only predefined categories and language codes cross the clipboard bridge.
    const code=['audio','translation','interface'].includes($('issueType').value)?$('issueType').value:'interface';
    const target=Object.prototype.hasOwnProperty.call(langs,$('dst').value)?$('dst').value:'?';
    post('copy','feedback','OneVoice · '+code+' · '+lang+' → '+target);
  };
  $('previous').onclick=()=>{
    const cards=[...$('conversation').children];
    const current=cards.findIndex(card=>card.getBoundingClientRect().bottom>$('conversation').getBoundingClientRect().top+12);
    const next=cards[current+1]||cards[0];
    if(next){
      const delta=next.getBoundingClientRect().top-$('conversation').getBoundingClientRect().top;
      $('conversation').scrollTop+=delta;
      next.focus({preventScroll:true});
    }
  };
  function refresh(){
    $('preferences').hidden=role!=='local';
    updatePrevious();
    $('speechOptions').hidden=!window.OneVoice;
    $('conversation').classList.toggle('facing',role==='local'&&$('face').checked);
    prune();
  }
  document.addEventListener('visibilitychange',prune);
  return {refresh,retain,clear,version:()=>version};
}
