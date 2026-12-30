'use strict';
const langs={vi:'Tiếng Việt',en:'English',ko:'한국어',zh:'简体中文'};
const locales={vi:'vi-VN',en:'en-US',ko:'ko-KR',zh:'zh-CN'};
const strings={
 "swap":["Đổi chiều dịch","Swap languages","언어 전환","交换语言"],
 "category":["Nhóm câu mẫu","Phrase category","예문 분류","例句分类"],
 "draftLabel":["Câu gốc","Original text","원문","原文"],
 "langLabel":["Ngôn ngữ của tôi","My language","내 언어","我的语言"],
 "cancelSetup":["Dừng kiểm tra","Stop checking","확인 중지","停止检查"],
 "stopped":["Đã dừng. Gói đang tải có thể tải xong trong nền.","Stopped. The current download may finish in the background.","확인을 중지했습니다. 진행 중인 다운로드는 완료될 수 있습니다.","已停止检查，当前下载可能仍会完成。"],
 "remove":["Xóa gói","Remove model","모델 삭제","删除模型"],
 "removeWarning":["Mọi chiều dùng tiếng này sẽ cần tải lại qua Wi-Fi. Xóa gói?","All directions using this language will need Wi-Fi to download it again. Remove model?","이 언어를 사용하는 모든 번역은 Wi-Fi로 다시 받아야 합니다. 삭제할까요?","此语言的所有翻译方向都需通过 Wi-Fi 重新下载。确认删除？"],
 "deleted":["Đã xóa gói dịch.","Model removed.","모델을 삭제했습니다.","已删除翻译模型。"],
 "modelFailed":["Không thể quản lý gói. Kiểm tra dung lượng rồi thử lại.","Model operation failed. Check free space and try again.","저장 공간을 확인한 후 다시 시도하세요.","操作失败，请检查存储空间后重试。"],
 "storage":["Không đủ dung lượng. Giải phóng bộ nhớ rồi thử lại.","Not enough space. Free up storage and retry.","저장 공간을 확보한 후 다시 시도하세요.","存储空间不足，请清理后重试。"],
 "interrupted":["Đã dừng âm thanh. Kiểm tra tai nghe trước khi thử lại.","Audio stopped. Check your headset before retrying.","오디오가 중지됐습니다. 헤드셋을 확인하세요.","音频已停止，请检查耳机后重试。"],
 "readyTitle":["Chuẩn bị ngoại tuyến","Offline setup","오프라인 준비","离线准备"],
 "readyInfo":["Dùng Wi-Fi để tải gói dịch. Sau khi tải, tắt Internet và thử lại. Kiểm tra từng giọng bằng nút Nghe. Giọng đọc được cài riêng trong hệ điều hành.","Use Wi-Fi to download translation models. Disconnect and retry. Check each voice with Play. Install voices in system settings.","Wi-Fi로 번역 모델을 받고 연결을 끊은 후 다시 확인하세요. 듣기로 각 음성을 확인하세요. 음성은 기기 설정에서 설치합니다.","用 Wi-Fi 下载翻译模型，断网后重新测试。请逐一试听，在系统设置中安装语音。"],
 "prepare":["Tải và thử 12 chiều","Download and test 12 directions","12개 번역 방향 준비 및 확인","下载并测试12个方向"],
 "testMic":["Thử mic 5 giây và nghe lại","Record and play back 5 seconds","5초 녹음 후 재생","录音5秒并回放"],
 "recording":["Đang thu 5 giây…","Recording 5 seconds…","5초 녹음 중…","正在录音5秒…"],
 "playing":["Đang phát lại…","Playing back…","재생 중…","正在回放…"],
 "micDone":["Đã phát xong. Đoạn thu đã được bỏ.","Playback finished. Recording discarded.","재생 완료. 녹음이 삭제되었습니다.","回放完成，录音已丢弃。"],
 "silent":["Không phát hiện tín hiệu từ mic.","No microphone signal detected.","마이크 신호가 없습니다.","未检测到麦克风信号。"],
 "number":["Số có thể đã thay đổi. Hãy đối chiếu câu gốc.","Numbers may have changed. Check the original.","숫자가 달라졌을 수 있습니다. 원문을 확인하세요.","数字可能有变化，请核对原文。"],
 "negation":["Kiểm tra lại ý phủ định với người nói.","Confirm the negative wording with the speaker.","말한 사람에게 부정 표현을 확인하세요.","请向说话人核对否定含义。"],
 "review":["Tôi đã đối chiếu, cho phép nghe","I checked the original, enable playback","원문 확인 후 듣기 허용","已核对原文，允许播放"],
 "networkWait":["Đang kiểm tra","Checking","확인 중","正在检查"],
 "playServices": ["Cần Google Play services để ghép máy. Thoát rồi chọn Dùng chung máy.", "Pairing needs Google Play services. Exit and share one phone.", "기기 연결에는 Google Play 서비스가 필요합니다. 한 기기로 대화하세요.", "配对需要 Google Play 服务。请退出并选择共用手机。"],
 "how": [
  "Bạn muốn làm gì?",
  "Choose a mode",
  "모드 선택",
  "选择模式"
 ],
 "local": [
  "Dùng chung máy",
  "Share a phone",
  "한 기기로 대화",
  "共用手机"
 ],
 "pair": [
  "Tạo phòng đôi",
  "Start a pair",
  "두 사람 연결",
  "双人房间"
 ],
 "cast": [
  "Quản lý phát nhóm",
  "Broadcast to team",
  "관리자 방송",
  "主管广播"
 ],
 "join": [
  "Tìm phòng gần đây",
  "Join nearby",
  "주변 방 찾기",
  "附近房间"
 ],
 "near": [
  "Bật Bluetooth và Wi-Fi trên cả hai máy. Mở app liên tục. Mỗi người chọn tiếng của mình ở góc trên.",
  "Keep Bluetooth, Wi-Fi and the app on. Select your language above.",
  "블루투스와 Wi-Fi를 켜고 앱을 열어 두세요. 위에서 언어를 선택하세요.",
  "开启蓝牙和 Wi-Fi，保持应用在前台。请在上方选择语言。"
 ],
 "leave": [
  "Thoát",
  "Exit",
  "나가기",
  "退出"
 ],
 "check": [
  "Chỉ đồng ý nếu mã trên hai máy giống nhau",
  "Only accept if both codes match",
  "두 기기의 코드가 같을 때만 수락하세요",
  "仅在两台设备验证码相同时接受"
 ],
 "yes": [
  "Trùng mã",
  "Match",
  "일치",
  "一致"
 ],
 "no": [
  "Từ chối",
  "Reject",
  "거절",
  "拒绝"
 ],
 "read": [
  "Tự đọc",
  "Read aloud",
  "자동 읽기",
  "自动朗读"
 ],
 "quiet": [
  "Dừng đọc",
  "Stop audio",
  "읽기 중지",
  "停止朗读"
 ],
 "ack": [
  "Tôi đã hiểu",
  "I understand",
  "이해했습니다",
  "我已理解"
 ],
 "book": [
  "Câu mẫu",
  "Phrases",
  "예문",
  "常用语"
 ],
 "say": [
  "Nói",
  "Speak",
  "말하기",
  "说话"
 ],
 "cancel": [
  "Hủy",
  "Cancel",
  "취소",
  "取消"
 ],
 "sendBtn": [
  "Gửi",
  "Send",
  "보내기",
  "发送"
 ],
 "translate": [
  "Dịch",
  "Translate",
  "번역",
  "翻译"
 ],
 "play": [
  "Nghe",
  "Play",
  "듣기",
  "播放"
 ],
 "text": [
  "Nhập hoặc chọn câu rồi kiểm tra trước khi gửi",
  "Enter or pick a phrase and review it",
  "입력하거나 예문을 선택 후 확인하세요",
  "请输入或选择短语并核对"
 ],
 "warn": [
  "Bản thử · Kiểm tra lại số và ý nghĩa. Không dùng thay báo động, lệnh an toàn hoặc phiên dịch chuyên môn.",
  "Pilot · Check numbers and meaning. Never replace alarms, safety instructions or qualified interpreters.",
  "시험판 · 숫자와 의미를 확인하세요. 경보, 안전 지시나 전문 통역을 대신하지 않습니다.",
  "试用版 · 请核对数字和含义。不可替代警报、安全指令或专业口译。"
 ],
 "about": [
  "Dữ liệu và gói dịch",
  "Privacy and models",
  "개인정보 및 모델",
  "隐私与模型"
 ],
 "info": [
  "Câu mẫu có sẵn. Câu tự do cần tải gói Google qua Wi-Fi lần đầu, có thể tốn dữ liệu. SDK Google có thể gửi số liệu sử dụng. Chỉ gửi chữ tới máy đã ghép, không ghi âm vào tệp. Nội dung phiên xóa khi thoát phòng.",
  "Presets work offline. Free text needs an initial Google model download over Wi-Fi. Google SDKs may send usage metrics. Only text is sent to paired devices. Audio is not saved. Leaving clears the session.",
  "예문은 오프라인으로 작동합니다. 자유 입력은 처음에 Wi-Fi로 Google 모델을 다운로드합니다. Google SDK가 사용 통계를 보낼 수 있습니다. 연결된 기기에 문자만 보내며 녹음을 저장하지 않습니다. 나가면 대화가 삭제됩니다.",
  "内置短语可离线使用。自由输入首次需用 Wi-Fi 下载谷歌模型。谷歌 SDK 可能发送使用统计。仅向已配对设备发送文字，不保存录音。退出清空会话。"
 ],
 "peers": [
  "Đã kết nối",
  "Connected",
  "연결됨",
  "已连接"
 ],
 "seen": [
  "Máy nhận",
  "Devices reached",
  "수신 기기",
  "已送达"
 ],
 "confirmed": [
  "Đã hiểu",
  "Understood",
  "이해 확인",
  "已理解"
 ],
 "wait": [
  "Đang chờ kết nối…",
  "Waiting for connection…",
  "연결 대기 중…",
  "等待连接…"
 ],
 "pending": [
  "Đang dịch hoặc tải gói Wi-Fi…",
  "Translating or downloading via Wi-Fi…",
  "번역 또는 Wi-Fi 다운로드 중…",
  "正在翻译或通过 Wi-Fi 下载…"
 ],
 "permission": [
  "Thiếu quyền. Hãy kiểm tra cài đặt.",
  "Check app permissions.",
  "앱 권한을 확인하세요.",
  "请检查应用权限。"
 ],
 "radio": [
  "Không kết nối được. Kiểm tra Bluetooth, Wi-Fi, vị trí và quyền. Thoát rồi thử lại.",
  "Check Bluetooth, Wi-Fi, location and permissions. Leave and retry.",
  "블루투스, Wi-Fi, 위치 및 권한을 확인하고 다시 시도하세요.",
  "检查蓝牙、Wi-Fi、位置及权限，退出重试。"
 ],
 "speech": [
  "Không nhận được giọng ngoại tuyến. Nhập chữ hoặc chọn câu mẫu.",
  "On-device speech unavailable. Type or use presets.",
  "오프라인 인식 불가. 직접 입력하거나 예문을 사용하세요.",
  "无法离线识别，请输入文字或使用短语。"
 ],
 "voice": [
  "Thiếu giọng đọc ngoại tuyến. Kiểm tra cài đặt giọng nói.",
  "Check offline voices in system settings.",
  "설정에서 오프라인 음성을 확인하세요.",
  "请检查系统离线语音设置。"
 ],
 "send": [
  "Chưa gửi được. Kiểm tra kết nối.",
  "Unable to send. Check connection.",
  "전송 실패. 연결을 확인하세요.",
  "发送失败，请检查连接。"
 ],
 "failed": [
  "Thao tác lỗi. Thử lại.",
  "Action failed. Retry.",
  "다시 시도하세요.",
  "操作失败，请重试。"
 ],
 "unavailable": [
  "Chưa có bản dịch. Kiểm tra gói và Wi-Fi.",
  "No translation. Check Wi-Fi and models.",
  "번역 불가. Wi-Fi와 모델을 확인하세요.",
  "暂无译文，请检查 Wi-Fi 和模型。"
 ],
 "closed": [
  "Phiên đã đóng. Kết nối lại để tiếp tục.",
  "Room closed. Reconnect to continue.",
  "방이 종료되었습니다. 다시 연결하세요.",
  "房间已关闭，请重新连接。"
 ],
 "inApp": [
  "Chức năng này cần bản cài trên điện thoại.",
  "Use the installed mobile app.",
  "설치된 앱에서 사용하세요.",
  "请使用手机安装版。"
 ],
 "listen": [
  "Nghe thông báo",
  "Listen to team",
  "방송 듣기",
  "收听广播"
 ],
 "groups": [
  "Trao đổi,Đổi ca,Sản xuất,Kiểm tra,Kho hàng,Công trường",
  "Basics,Shifts,Production,Quality,Warehouse,Site",
  "대화,교대,생산,검사,창고,현장",
  "沟通,交班,生产,质检,仓库,工地"
 ]
};
const $=id=>document.getElementById(id);
let lang='vi', role='', room='', channel=null, listening=false,chosen=-1, counter=0, latest=0;
const devices=new Map(), checks=new Map(), jobs=new Map();
let packRun=0, micTest=false;
const packStatus=new Map(), probes=new Map();
const examples={vi:'Tôi làm việc ở đây.',en:'I work here.',ko:'저는 여기서 일합니다.',zh:'我在这里工作。'};
let removing='',removalPending=false,modelQuery=0;
function modelList(value){
  set('modelList','');
  for(const code of value.split(',')){
    if(!['vi','ko','zh'].includes(code))continue;
    const action=button(t('remove')+' · '+langs[code],()=>{
      if(removalPending||$('prepare').disabled)return;
      removing=code;
      set('removeLabel',langs[code]+' · '+t('removeWarning'));
      $('removePrompt').hidden=false;$('keepModel').focus();
    });
    $('modelList').appendChild(action);
  }
}
function refreshModels(){
  if(!role&&$('readiness').open&&!removalPending)post('models',String(++modelQuery));
}
$('readiness').ontoggle=refreshModels;
$('keepModel').onclick=()=>{removing='';$('removePrompt').hidden=true};
$('removeModel').onclick=()=>{
  if(!removing||removalPending||role||$('prepare').disabled)return;
  removalPending=true;$('removePrompt').hidden=true;
  $('prepare').disabled=true;set('modelList','');modelQuery++;
  post('removeModel',removing);
};
$('cancelSetup').onclick=()=>{cancelPreparation();set('packProgress',t('stopped'));refreshModels()};
function readiness(){
  set('voiceList','');
  $('micCheck').hidden=!window.OneVoice;
  for(const [src,name] of Object.entries(langs)){
    const row=document.createElement('div'),box=document.createElement('div'),title=document.createElement('b'),state=document.createElement('small');
    row.className='line';title.textContent=name;
    state.textContent=Object.keys(langs).filter(dst=>dst!==src)
      .map(dst=>dst.toUpperCase()+' '+(packStatus.get(src+dst)||'—')).join('  ·  ');
    box.append(title,state);
    row.append(box,button(t('play'),()=>post('speak',locales[src],examples[src])));
    $('voiceList').appendChild(row);
  }
}
function cancelPreparation(){
  packRun++;
  $('cancelSetup').hidden=true;
  $('removePrompt').hidden=true;
  if(!removalPending)removing='';
  for(const done of [...probes.values()])done(false);
  $('prepare').disabled=removalPending;set('prepare',t('prepare'));
  if(micTest){post('cancel');micTest=false;$('micCheck').disabled=false;set('micStatus','')}
}
$('prepare').onclick=async()=>{
  if(removalPending)return;
  const pass=++packRun;
  $('removePrompt').hidden=true;removing='';modelQuery++;set('modelList','');
  $('cancelSetup').hidden=false;set('packProgress','');set('notice','');
  $('prepare').disabled=true;packStatus.clear();readiness();
  let n=0,outOfSpace=false;
  pairs: for(const src of Object.keys(langs))for(const dst of Object.keys(langs)){
    if(src===dst)continue;
    if(pass!==packRun)return;
    const id='pack-'+pass+'-'+src+dst;
    set('prepare',t('networkWait')+' '+(++n)+'/12');
    set('packProgress',langs[src]+' → '+langs[dst]+' · '+n+'/12');
    const ok=await new Promise(resolve=>{
      const timer=setTimeout(()=>{if(probes.has(id))probes.get(id)(false)},90000);
      probes.set(id,success=>{clearTimeout(timer);probes.delete(id);resolve(success)});
      post('translate',id,examples[src],{src,dst});
    });
    if(pass!==packRun)return;
    packStatus.set(src+dst,ok?'✓':'×');readiness();
    if(ok==='storage'){outOfSpace=true;packStatus.set(src+dst,'×');break pairs}
  }
  $('prepare').disabled=false;set('prepare',t('prepare'));
  $('cancelSetup').hidden=true;set('packProgress','');readiness();refreshModels();
  if([...packStatus.values()].includes('×'))set('notice',t(outOfSpace?'storage':'unavailable'));
  else set('notice','✓ 12/12');
};
$('micCheck').onclick=()=>{
  micTest=true;$('micCheck').disabled=true;set('micStatus','');post('testMic');
};
const t=k=>strings[k][Object.keys(langs).indexOf(lang)];
const set=(id,s)=>$(id).textContent=s;
function post(op,id='',value='',extra={}){
  const m={op,id,value,...extra};
  if(window.OneVoice)window.OneVoice.post(JSON.stringify(m));
  else if(window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.bridge)webkit.messageHandlers.bridge.postMessage(m);
  else if(!['stop','quiet','cancel'].includes(op))ov('error','','inApp');
}
function option(id,k,s){$(id).add(new Option(s,k))}
function button(s,fn){const b=document.createElement('button');b.textContent=s;b.onclick=fn;return b}
function phrases(){
  const group=Number($('group').value);set('phrases','');
  WORDS.forEach((w,i)=>{
    if(w.group===group)$('phrases').appendChild(button(w[lang],()=>{
      chosen=i;$('draft').value=w[lang];$('draft').scrollIntoView({block:'center'});
    }));
  });
}
function display(){
  readiness();
  document.documentElement.lang=lang;
  for(const [id,key] of [['swap','swap'],['group','category'],['lang','langLabel']])$(id).setAttribute('aria-label',t(key));
  document.querySelectorAll('[data-t]').forEach(n=>n.textContent=t(n.dataset.t));
  $('lang').value=lang;$('draft').placeholder=t('text');
  const old=$('dst').value, g=$('group').value;
  set('dst','');set('group','');
  Object.keys(langs).forEach(k=>{if(k!==lang)option('dst',k,langs[k])});
  if(old&&old!==lang)$('dst').value=old;
  t('groups').split(',').forEach((s,i)=>option('group',i,s));if(g)$('group').value=g;
  set('to',langs[lang]+' →');set('leave',t('leave'));phrases();
  $('modes').hidden=!!role;$('leave').hidden=!role;
  $('connection').hidden=!role||role==='local';
  $('workspace').hidden=!role||role==='join';
  $('target').hidden=role!=='local';
  $('compose').hidden=role==='listen';$('lang').disabled=!!role&&role!=='local';
  set('send',t(role==='local'?'translate':'sendBtn'));set('mic',t(listening?'cancel':'say'));
  statusLine(channel?channel.state():{count:0});
}
function statusLine(s){
  let label=room?room+' · ':'';
  if(role&&role!=='local'&&role!=='join'){
    label+=t('peers')+' '+s.count;
    if(s.seq)label+=' · '+t('seen')+' '+s.seen+(role==='cast'?' · '+t('confirmed')+' '+s.confirmed:'');
    if(s.count)set('notice','');
  }
  set('room',label);
}
function makeChannel(){
  channel=session(role,WORDS,(id,p)=>post('send',id,JSON.stringify(p)),p=>present(p,lang),statusLine);
}
function begin(mode){
  cancelPreparation();post('quiet');
  role=mode;
  if(role==='pair'||role==='cast'){
    const n=crypto.getRandomValues(new Uint16Array(1))[0]%10000;
    room='OV1-'+(role==='pair'?'P':'C')+'-'+String(n).padStart(4,'0');
    makeChannel();
  }
  set('notice',role==='local'?'':t('wait'));display();
  if(role!=='local')post('start','',room);
}
function leave(){
  cancelPreparation();
  post('stop');channel=null;role='';stopListening();room='';listening=false;chosen=-1;latest=0;
  devices.clear();checks.clear();for(const job of jobs.values())clearTimeout(job.timer);jobs.clear();
  $('draft').value='';$('verify').hidden=true;$('ack').hidden=true;
  for(const k of ['notice','conversation','devices','code'])set(k,'');
  display();
}
function refreshRooms(){
  set('devices','');if(role!=='join'||room)return;
  devices.forEach((name,id)=>$('devices').appendChild(button(name+' · '+t(name.startsWith('OV1-C')?'listen':'pair'),()=>{
    room=name;refreshRooms();set('room',name);post('connect',id);
  })));
}
function checkCode(){
  const first=checks.entries().next().value;
  $('verify').hidden=!first;
  if(!first)return;
  const [id,digits]=first;set('code',digits);
  for(const act of ['yes','no'])$(act).onclick=()=>{
    checks.delete(id);checkCode();post(act==='yes'?'accept':'reject',id);
  };
}
function present(p,dst){
  const id=String(++counter);latest=counter;
  $('ack').hidden=true;
  const card=document.createElement('article');card.className='card';
  const title=document.createElement('small'),source=document.createElement('p'),out=document.createElement('b');
  title.textContent=langs[p.src]+' → '+langs[dst];source.textContent=p.text;
  card.append(title,source,out);$('conversation').prepend(card);
  const old=$('conversation').children[10];if(old){clearTimeout(jobs.get(old.dataset.id)?.timer);jobs.delete(old.dataset.id);old.remove()}
  card.dataset.id=id;
  $('conversation').scrollTop=0;
  jobs.set(id,{card,out,dst,src:p.src,input:p.text,auto:$('auto').checked});
  const preset=p.index>=0?WORDS[p.index][dst]:workTranslation(p.text,p.src,dst,WORDS);
  window.scrollTo(0,0);
  if(p.src===dst)finish(id,p.text,false);
  else if(preset)finish(id,preset,false);
  else{
    out.textContent=t('pending');
    jobs.get(id).timer=setTimeout(()=>finish(id,'',false),30000);
    post('translate',id,p.text,{src:p.src,dst});
  }
}
function finish(id,value,google){
  const job=jobs.get(id);if(!job)return;clearTimeout(job.timer);
  jobs.delete(id);
  const {card,out,dst,src,input,auto}=job;
  out.textContent=value||t('unavailable');
  if(!value)return;
  const say=()=>post('speak',locales[dst],value);
  if(google){const tag=document.createElement('small');tag.textContent='Translated by Google';card.appendChild(tag)}
  const flags=google?reviewFlags(input,src,value,dst):[];
  if(flags.length){
    const alert=document.createElement('p');
    alert.className='attention';alert.setAttribute('role','alert');
    alert.textContent=flags.map(t).join(' ');
    const allow=button(t('review'),()=>{
      allow.remove();card.prepend(button(t('play'),say));
      if(role==='listen'&&Number(id)===latest)$('ack').hidden=false;
    });
    card.append(alert,allow);return;
  }
  card.prepend(button(t('play'),say));
  if(Number(id)===latest){
    if(auto&&$('auto').checked&&!listening)say();
    if(role==='listen')$('ack').hidden=false;
  }
}
function ov(type,id,v){
  if(type==='models'){
    if(id===String(modelQuery)&&!role&&!$('prepare').disabled)modelList(v);
    return;
  }
  if(type==='removed'&&removalPending&&id===removing){
    removalPending=false;removing='';$('prepare').disabled=false;
    if(v==='ok')for(const pair of [...packStatus.keys()])if(pair.includes(id))packStatus.delete(pair);
    if(!role){set('notice',t(v==='ok'?'deleted':'modelFailed'));readiness();refreshModels()}
    return;
  }
  if(type==='interrupted'||type==='suspended'){
    for(const job of jobs.values())job.auto=false;
    stopListening();cancelPreparation();if(type==='interrupted')set('notice',t('interrupted'));return;
  }
  if(probes.has(id)){
    probes.get(id)(type==='storage'?'storage':type==='translated'&&!!v.trim());return;
  }
  if(type==='micTest'){
    if(!micTest)return;
    if(!['recording','playing'].includes(v)){micTest=false;$('micCheck').disabled=false}
    set('micStatus',t(v));return;
  }
  switch(type){
    case 'found':if(/^OV1-[PC]-\d{4}$/.test(v)){devices.set(id,v);refreshRooms()}break;
    case 'lost':devices.delete(id);refreshRooms();break;
    case 'verify':if(role){checks.set(id,v);checkCode()}break;
    case 'connected':
      if(role==='join'){role=room.startsWith('OV1-C')?'listen':'peer';makeChannel();set('devices','');display()}
      if(channel)channel.connect(id);break;
    case 'gone':
      checks.delete(id);checkCode();
      if(['listen','peer','join'].includes(role)){leave();set('notice',t('closed'))}
      else if(channel)channel.drop(id);
      break;
    case 'packet':if(channel)channel.receive(id,v);break;
    case 'translated':finish(id,v,true);break;
    case 'unavailable':finish(id,'',false);break;
    case 'closed':leave();set('notice',t('closed'));break;
    case 'heard':if(listening){$('draft').value=v.slice(0,420);chosen=-1}stopListening();break;
    case 'cancelled':stopListening();break;
    case 'error':
      if(v==='speech'||v==='permission'||v==='failed'||v==='inApp')stopListening();
      if(v==='permission'||v==='failed'){micTest=false;$('micCheck').disabled=false;set('micStatus','')}
      set('notice',t(v));$('notice').scrollIntoView({block:'center'});
      if(v==='inApp'){cancelPreparation();for(const k of jobs.keys())finish(k,'',false)}
      break;
  }
}
function stopListening(){listening=false;set('mic',t('say'));$('send').disabled=false}
$('mic').onclick=()=>{
  if(listening){post('cancel');stopListening();return}
  set('notice','');listening=true;set('mic',t('cancel'));$('send').disabled=true;post('mic',locales[lang]);
};
$('ack').onclick=()=>{channel.ack();$('ack').hidden=true};
$('quiet').onclick=()=>{for(const job of jobs.values())job.auto=false;post('quiet')};
$('auto').onchange=()=>{if(!$('auto').checked)post('quiet')};
$('send').onclick=()=>{
  const text=$('draft').value.trim();if(!text)return;
  set('notice','');
  const index=chosen>=0&&WORDS[chosen][lang]===text?chosen:-1;
  if(role==='local')present({text,src:lang,index},$('dst').value);
  else if(!channel||!channel.emit(text,lang,index)){set('notice',t('send'));return}
  else{set('notice','✓ '+text)}
  $('draft').value='';chosen=-1;
};
$('draft').oninput=()=>{chosen=-1};
function cancelTurn(){
  post('quiet');latest=0;
  if(listening){post('cancel');stopListening()}
  for(const job of jobs.values()){clearTimeout(job.timer);job.card.remove()}
  jobs.clear();
}
$('dst').onchange=cancelTurn;
function language(k){
  if(listening){post('cancel');stopListening()}
  if(role==='local')cancelTurn();
  if(!role){cancelPreparation();set('modelList','');set('packProgress','');refreshModels()}
  lang=k;chosen=-1;$('draft').value='';set('notice','');display()
}
$('swap').onclick=()=>{const old=lang;language($('dst').value);$('dst').value=old};
$('group').onchange=phrases;
$('lang').onchange=()=>language($('lang').value);
$('leave').onclick=leave;
Object.keys(langs).forEach(k=>option('lang',k,langs[k]));
document.querySelectorAll('[data-mode]').forEach(n=>n.onclick=()=>begin(n.dataset.mode));
display();
