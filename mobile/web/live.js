'use strict';
// A local conversation has a single owner of the microphone and the speaker.
// Each listen and each utterance has its own ticket, even across stop/start.
let live=null, livePacks=null, inventoryId='';
function loadLiveInventory(){
  inventoryId='local-'+(++modelQuery);
  if(window.OneVoice||window.webkit)post('models',inventoryId);
}
function needsPair(){
  return livePacks&&[lang,$('dst').value].some(code=>code!=='en'&&!livePacks.has(code));
}
async function prepareLivePair(session){
  session.phase='setup';
  set('liveLabel',t('cancel'));
  let i=0;
  for(const [src,dst] of directions([session.src,session.dst])){
    const key='pack-live-'+(++packRun)+'-'+src+dst;
    session.probe=key;
    set('liveState',t('prepareLive')+' '+(++i)+'/2 · '+langs[src]+' → '+langs[dst]);
    const ok=await checkModel(key,src,dst);
    if(live!==session)return;
    session.probe='';
    if(ok!==true){
      endLive();set('notice',t(ok==='storage'?'storage':'unavailable'));return;
    }
    packStatus.set(src+dst,'✓');
  }
  livePacks.add(session.src);livePacks.add(session.dst);
  set('liveLabel',t('endLive'));listenLive();
}
function refreshLive(){
  document.body.classList.toggle('handsfree',!!live);
  $('live').setAttribute('aria-pressed',String(!!live));
  set('liveLabel',t(live?'endLive':needsPair()?'startWithPacks':'startLive'));
  set('liveState',t(live?'listeningLive':needsPair()?'needLivePair':'liveHelp'));
  $('override').hidden=true;
  for(const key of ['dst','swap'])$(key).disabled=!!live;
  if(role==='local')$('lang').disabled=!!live;
}
function clearUncertain(){
  $('ambiguous').hidden=true;set('heardText','');set('directions','');
}
function startLive(){
  if(role!=='local'||live||recording||document.hidden)return;
  clearUncertain();hideSuggestion();post('quiet');
  for(const job of jobs.values())job.auto=false;
  for(const card of $('conversation').children)cancelRepair(card);
  $('preferences').open=false;
  set('notice','');
  live={src:lang,dst:$('dst').value,busy:0,timer:null,utterance:'',phase:'ready'};
  refreshLive();window.scrollTo(0,0);
  if(needsPair())prepareLivePair(live);else listenLive();
}
function endLive(){
  if(!live)return;
  const probe=probes.get(live.probe);
  if(probe)probe(false);
  clearTimeout(live.timer);live=null;
  post('cancel');post('quiet');stopListening();refreshLive();
}
function listenLive(forced){
  if(!live||role!=='local'||document.hidden){endLive();return}
  const {src,dst}=live;
  const ticket='voice-'+(++micSerial);
  live.phase='listen';
  recording={ticket,key:'live',src,dst,detect:!forced,detected:forced,timer:setTimeout(()=>{
    if(live&&recording&&recording.ticket===ticket){
      endLive();set('notice',t('unclear'));
    }
  },30000)};
  listening=true;talkKeys();
  set('liveState',forced?t('oneVoice')+' · '+langs[forced]:t('listeningLive'));
  $('override').hidden=!!forced||!live.hasText;
  set('forceA',langs[src]);set('forceB',langs[dst]);
  post('mic',locales[forced||src],ticket,{live:'1',detect:locales[forced===dst?src:dst],pause:'800',force:forced||''});
}
function resumeLive(delay=240){
  if(!live)return;
  const session=live;
  clearTimeout(session.timer);
  session.phase='waiting';session.utterance='';
  set('liveState',t('waitNext'));
  session.timer=setTimeout(()=>{if(live===session)listenLive()},delay);
}
function readLive(id,dst,text){
  if(!$('auto').checked){resumeLive();return}
  live.phase='reading';
  live.utterance='speech-'+id;
  const session=live;
  set('liveState',t('readingLive')+' · '+langs[dst]);
  session.timer=setTimeout(()=>{
    if(live===session&&session.utterance){endLive();set('notice',t('voice'))}
  },60000);
  post('speak',locales[dst],text,{turn:live.utterance});
}
function muteLive(){
  if(live.phase==='reading'){post('quiet');resumeLive(450)}
}
function ambiguousLive(text){
  const {src,dst}=live;
  endLive();
  $('ambiguous').hidden=false;set('heardText',text);set('notice',t('liveChoose'));
  for(const [a,b] of [[src,dst],[dst,src]]){
    $('directions').appendChild(button(langs[a]+' → '+langs[b],()=>{
      clearUncertain();set('notice','');
      present({text,src:a,index:-1},b);
    }));
  }
}
function liveEvent(type,id,value){
  if(!live)return false;
  if(type==='interrupted'||type==='suspended'||type==='closed'){endLive();return false}
  if(type==='speaking'||type==='spoken'){
    if(type==='spoken'&&live.utterance&&id===live.utterance)resumeLive(450);
    return true;
  }
  if(type==='error'&&value==='voice'){
    if(live.phase==='reading'&&(!id||id===live.utterance)){
      $('auto').checked=false;set('notice',t('liveMuted'));resumeLive();
    }
    return true;
  }
  if(type==='error'||type==='cancelled'){
    if(id&&(!recording||id!==recording.ticket))return true;
    if(type==='error'&&live.phase==='listen'&&
       (value==='unclear'||(value==='busy'&&++live.busy<=2))){
      stopListening();resumeLive(value==='busy'?1000:400);return true;
    }
    endLive();set('notice',type==='cancelled'?'':t(value));return true;
  }
  if(type==='processing'){
    if(recording&&id===recording.ticket){
      set('liveState',t('processing'));$('override').hidden=true;
    }
    return true;
  }
  if(type!=='heard')return false;
  if(!recording||recording.ticket!==id||recording.key!=='live')return true;
  const {src,dst,detected,mixed}=recording;
  const text=value.trim();
  stopListening();live.busy=0;
  if(!text){resumeLive();return true}
  if(text.length>420){endLive();set('notice',t('tooLong'));set('heardText',text);$('ambiguous').hidden=false;return true}
  if(mixed||!detected){ambiguousLive(text);return true}
  live.hasText=true;$('override').hidden=true;
  live.phase='translate';set('liveState',t('pending'));
  present({src:detected,text,index:-1,session:live},detected===src?dst:src);
  return true;
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)endLive()});
window.addEventListener('pagehide',endLive);
