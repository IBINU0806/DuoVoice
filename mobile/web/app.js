'use strict';
const langs={vi:'Tiếng Việt',en:'English',ko:'한국어',zh:'简体中文'};
const locales={vi:'vi-VN',en:'en-US',ko:'ko-KR',zh:'zh-CN'};
const strings={
 "checkAudio":["Kiểm tra giọng trên máy","Check device speech","기기 음성 확인","检查设备语音"],
 "voiceFound":["Có giọng đọc","Voices found","사용 가능한 음성","检测到语音"],
 "voiceNone":["Chưa tìm thấy giọng đọc","No voices found","사용 가능한 음성 없음","未找到语音"],
 "asrOff":["Chưa có nhận dạng ngoại tuyến. Hãy gõ hoặc chọn câu.","No on-device recognition. Type or pick a phrase.","오프라인 음성 인식이 없습니다. 직접 입력하거나 예문을 고르세요.","无法离线识别，请输入文字或选择短语。"],
 "asrTest":["Có dịch vụ nhận dạng. Thử từng ngôn ngữ bằng nút Nói.","Speech service found. Test each language with Speak.","음성 인식 서비스가 있습니다. 말하기로 언어별로 확인하세요.","检测到识别服务，请用说话按钮逐一测试语言。"],
 "asrLocales":["Hỗ trợ nhận dạng trên máy","On-device recognition support","기기 내 인식 지원","支持设备端识别"],
 "audioNote":["Hãy ngắt mạng và bấm Nghe để kiểm tra từng giọng. Bước này chưa thử mic.","Disconnect and tap Play to test each voice. Microphone not tested.","인터넷을 끄고 듣기로 각 음성을 확인하세요. 마이크는 아직 확인하지 않았습니다.","请断网后逐一试听。本次尚未测试麦克风。"],
 "deviceFail":["Chưa kiểm tra được. Hãy thử lại.","Could not check. Try again.","확인할 수 없습니다. 다시 시도하세요.","无法检查，请重试。"],
 "retryVoice":["Nhầm tiếng? Nói lại bằng","Wrong language? Repeat in","언어가 다르면 다시 말하기","识别有误？请选择语言重说"],
 "readingLive":["Đang đọc","Speaking","읽는 중","正在朗读"],
 "waitNext":["Chuẩn bị nghe…","Getting ready…","준비 중…","准备中…"],
 "oneVoice":["Đang nghe","Listening","듣는 중","正在聆听"],
 "secondLang":["Ngôn ngữ thứ hai","Second language","두 번째 언어","第二种语言"],
 "manualTitle":["Nhập hoặc nói từng câu","Type or dictate a sentence","입력 또는 한 문장씩 말하기","输入或逐句说话"],
 "startWithPacks":["Tải gói và bắt đầu","Download and start","다운로드 후 시작","下载并开始"],
 "needLivePair":["Cần Wi-Fi để tải gói lần đầu. Máy sẽ nghe sau khi kiểm tra cả hai chiều.","Wi-Fi required for the first download. Listening starts after both directions are checked.","첫 다운로드에는 Wi-Fi가 필요합니다. 양방향 확인 후 듣기를 시작합니다.","首次下载需要 Wi-Fi。确认双向翻译后开始聆听。"],
 "prepareLive":["Đang chuẩn bị","Preparing","준비 중","正在准备"],
 "startLive":["Bắt đầu hội thoại","Start conversation","대화 시작","开始对话"],
 "endLive":["Dừng hội thoại","Stop conversation","대화 종료","停止对话"],
 "liveHelp":["Tự nhận tiếng và dịch hai chiều. Nói lần lượt, ngắt một nhịp giữa các câu.","Both languages are detected automatically. Take turns and pause between sentences.","두 언어를 자동으로 감지합니다. 한 문장씩 번갈아 말하고 잠시 쉬세요.","自动识别两种语言并双向翻译。请轮流说话，句间稍作停顿。"],
 "listeningLive":["Đang nghe cả hai tiếng","Listening in both languages","두 언어 듣는 중","正在聆听两种语言"],
 "liveChoose":["Chưa rõ ngôn ngữ. Chọn chiều dịch cho câu vừa nghe.","Language unclear. Choose the direction for this sentence.","언어가 불분명합니다. 번역 방향을 선택하세요.","语言不确定，请选择翻译方向。"],
 "liveMissing":["Không có nhận dạng hai chiều. Kiểm tra gói giọng nói hoặc dùng từng nút mic.","Two-way recognition unavailable. Check speech packs or use the individual microphones.","양방향 인식이 불가능합니다. 음성 팩을 확인하거나 개별 마이크를 사용하세요.","无法双向识别，请检查语音包或使用单独的麦克风。"],
 "liveMuted":["Không phát được tiếng. Vẫn dịch ra chữ.","Voice unavailable. Text translation stays on.","음성 재생 불가. 텍스트 번역을 계속합니다.","无法朗读，继续显示文字翻译。"],
 "buildWork":["Mẫu điền số","Number templates","번호 입력 예문","数字模板"],
 "patternName":["Tình huống","Situation","상황","场景"],
 "fillNumber":["Nhập từ 1 đến 6 chữ số vào mỗi ô.","Enter 1 to 6 digits per field.","각 칸에 숫자 1~6자리를 입력하세요.","每栏请输入1到6位数字。"],
 "insertPattern":["Đưa vào câu gốc","Insert into draft","원문에 넣기","填入原文"],
 "workOrigin":["Mẫu công việc · kiểm tra lại số","Work template · verify numbers","작업 예문 · 숫자 확인","工作模板 · 核对数字"],
 "preferences":["Tùy chọn hội thoại","Conversation options","대화 설정","对话选项"],
 "face":["Xoay bản dịch cho người đối diện","Rotate translation for the other person","상대방 쪽으로 번역문 회전","为对面的人旋转译文"],
 "fontSize":["Cỡ chữ hội thoại","Conversation text size","대화 글자 크기","对话字号"],
 "previous":["Xem lượt trước","Previous turn","이전 대화","上一条"],
 "detect":["Gợi ý tiếng đang nói · Android 14+","Suggest spoken language · Android 14+","음성 언어 제안 · Android 14+","建议语音语言 · Android 14+"],
 "silence":["Khoảng lặng thử nghiệm","Experimental pause","시험용 무음 길이","试验停顿时长"],
 "standard":["Theo máy","System default","기본값","系统默认"],
 "experimental":["Tùy dịch vụ trên máy. Gợi ý có thể sai. Nếu chưa rõ, dùng hai nút nói.","Depends on your speech service. Suggestions can be wrong. Use the two buttons if unsure.","기기에 따라 다릅니다. 제안이 틀릴 수 있으니 불확실하면 두 버튼을 사용하세요.","取决于设备服务，建议可能有误。不确定时请使用两个说话按钮。"],
 "suggest":["Dùng chiều dịch này?","Use this direction?","이 방향으로 번역할까요?","使用此翻译方向？"],
 "uncertain":["Chưa xác định được tiếng. Kiểm tra chiều dịch trước khi tiếp tục.","Language uncertain. Verify the direction first.","언어가 불확실합니다. 번역 방향을 확인하세요.","语言不确定，请确认翻译方向。"],
 "keepHistory":["Giữ bản dịch trên máy trong 15 phút","Keep translations for 15 minutes","번역문을 15분간 보관","在本机保留译文15分钟"],
 "retention":["Tối đa 20 lượt dùng chung máy trong RAM. Xóa khi tắt tùy chọn hoặc đóng tiến trình. Không giữ tin trong phòng.","Up to 20 shared-phone turns in memory. Cleared when disabled or the process ends. No room messages.","한 기기 대화를 최대 20개까지 메모리에 보관합니다. 끄거나 앱을 종료하면 삭제됩니다. 방 메시지는 제외됩니다.","仅在内存中保留最多20条共用手机对话，关闭选项或进程后清除，不含房间消息。"],
 "clearHistory":["Xóa lịch sử đã giữ","Clear saved history","보관 기록 삭제","清除保留记录"],
 "forget":["Xóa lượt này","Delete turn","이 항목 삭제","删除此条"],
 "issueLabel":["Phản hồi","Feedback","피드백","反馈"],
 "audio":["Âm thanh","Audio","소리","声音"],
 "translation":["Bản dịch","Translation","번역","翻译"],
 "interface":["Giao diện","Interface","화면","界面"],
 "reportIssue":["Chép mã phản hồi","Copy feedback code","피드백 코드 복사","复制反馈代码"],
 "issueNote":["Chỉ chép nhóm lỗi và cặp ngôn ngữ. Không gửi dữ liệu hoặc kèm hội thoại.","Copies category and language pair only. No messages attached or sent.","문제 유형과 언어 쌍만 복사합니다. 대화 첨부나 전송은 없습니다.","仅复制问题类别和语言对。不会附加或发送对话。"],
 "feedbackCopied":["Đã chép mã phản hồi.","Feedback code copied.","피드백 코드를 복사했습니다.","已复制反馈代码。"],
 "identifier":["Mã hàng có thể đã thay đổi. Kiểm tra cả chữ và số.","Item ID may have changed. Check letters and digits.","품목 코드의 문자와 숫자를 확인하세요.","物料编码可能已变化，请核对字母和数字。"],
 "unit":["Kiểm tra đơn vị đo hoặc tiền tệ.","Check units or currency.","단위나 통화를 확인하세요.","请核对计量单位或币种。"],
 "pairOnly":["Chỉ chuẩn bị cặp đang chọn","Prepare selected pair","선택한 언어 쌍 준비","仅准备所选语言对"],
 "pairChoice":["Chọn cặp ngoại tuyến","Offline language pair","오프라인 언어 쌍","离线语言对"],
 "firstRun":["Bắt đầu trong 3 bước","Three steps to start","시작하기 · 3단계","三步开始"],
 "guideText":["Tải gói dịch qua Wi-Fi và bấm Nghe để thử loa. Vào Dùng chung máy, chọn hai tiếng rồi bấm Bắt đầu hội thoại. Tắt Đọc bản dịch nếu chỉ cần chữ.","Prepare translation packs over Wi-Fi and test the speaker. Choose Share a phone, select both languages and tap Start conversation. Turn off Read aloud for text only.","Wi-Fi로 번역 팩을 받고 스피커를 확인하세요. 한 기기로 대화에서 두 언어를 선택하고 대화 시작을 누르세요. 글만 보려면 자동 읽기를 끄세요.","用 Wi-Fi 下载翻译包并试听。进入共用手机，选好两种语言后点击开始对话。只看文字时请关闭自动朗读。"],
 "sizeHint":["Ước tính khoảng 30 MB mỗi gói. Dung lượng thực tế có thể khác.","About 30 MB per model. Actual size varies.","모델당 약 30MB이며 실제 크기는 다를 수 있습니다.","每个模型约 30 MB，实际大小可能不同。"],
 "edit":["Sửa câu","Edit original","원문 수정","编辑原文"],
 "slow":["Nghe chậm","Play slowly","느리게 듣기","慢速播放"],
 "copy":["Chép bản dịch","Copy translation","번역 복사","复制译文"],
 "copied":["Đã chép bản dịch vào bộ nhớ tạm.","Translation copied to clipboard.","번역이 클립보드에 복사되었습니다.","译文已复制到剪贴板。"],
 "stopMic":["Dừng nói","Finish speaking","말하기 종료","结束说话"],
 "hearing":["Đang nghe","Listening","듣는 중","正在聆听"],
 "processing":["Đang nhận dạng…","Recognizing…","인식 중…","正在识别…"],
 "unclear":["Không nghe rõ. Nói lại gần mic hoặc nhập chữ.","No clear speech. Move closer or type.","잘 들리지 않습니다. 가까이 말하거나 입력하세요.","未听清，请靠近麦克风重试或打字。"],
 "tooLong":["Câu quá dài. Chia thành các câu dưới 421 ký tự.","Too long. Split into parts of up to 420 characters.","420자 이내로 나눠 주세요.","内容太长，请分成不超过420个字符的短句。"],
 "busy":["Mic đang bận. Đóng ứng dụng đang dùng mic rồi thử lại.","Microphone busy. Close other audio apps and retry.","마이크 사용 중입니다. 다른 앱을 닫고 다시 시도하세요.","麦克风正忙，请关闭其他录音应用后重试。"],
 "empty":["Chưa có nội dung. Nói hoặc nhập một câu.","Speak or type a phrase first.","먼저 말하거나 입력하세요.","请先说话或输入文字。"],
 "reviewDraft":["Kiểm tra câu vừa nghe rồi nhấn Dịch hoặc Gửi.","Check the draft before translating or sending.","인식한 문장을 확인한 후 번역하거나 보내세요.","请核对识别内容后再翻译或发送。"],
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
 "localHint":["Tự nghe và dịch hai chiều","Automatic two-way voice","자동 양방향 통역","自动双向语音翻译"],
 "pairHint":["Mỗi người một máy","One phone each","각자 휴대폰으로","每人一台手机"],
 "castHint":["Một người nói","One speaker","한 사람이 말하기","一人发言"],
 "joinHint":["Nghe nhóm hoặc ghép đôi","Listen or pair up","방송 듣기 또는 연결","听广播或配对"],
 "how": [
  "Chọn cách trò chuyện",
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
  "Phát cho nhóm",
  "Broadcast to team",
  "관리자 방송",
  "主管广播"
 ],
 "join": [
  "Tìm phòng",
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
  "Đọc bản dịch",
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
  "Câu mẫu có sẵn. Câu tự do cần tải gói Google qua Wi-Fi lần đầu, có thể tốn dữ liệu. SDK Google có thể gửi số liệu sử dụng. Chỉ gửi chữ tới máy đã ghép, không ghi âm vào tệp. Thoát sẽ xóa hội thoại, trừ lịch sử tự chọn trên máy dùng chung (15 phút).",
  "Presets work offline. Free text needs an initial Google model download over Wi-Fi. Google SDKs may send usage metrics. Only text is sent to paired devices. Audio is not saved. Leaving clears the conversation except for optional 15-minute shared-phone history.",
  "예문은 오프라인으로 작동합니다. 자유 입력은 처음에 Wi-Fi로 Google 모델을 다운로드합니다. Google SDK가 사용 통계를 보낼 수 있습니다. 연결된 기기에 문자만 보내며 녹음을 저장하지 않습니다. 나가면 대화가 삭제됩니다. 선택한 한 기기 기록은 15분간 보관됩니다.",
  "内置短语可离线使用。自由输入首次需用 Wi-Fi 下载谷歌模型。谷歌 SDK 可能发送使用统计。仅向已配对设备发送文字，不保存录音。退出清空会话，共用手机可选保留15分钟记录。"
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
 "waiting": ["Chưa báo nhận","No receipt","수신 미확인","未回执"],
 "retry": ["Gửi lại cho máy chưa báo nhận","Retry missing receipts","수신 미확인 기기에 다시 보내기","重发给未回执的设备"],
 "again": ["Xin nhắc lại","Please repeat","다시 말씀해 주세요","请再说一遍"],
 "requests": ["Đề nghị nhắc lại","Repeat requests","반복 요청","请求重复"],
 "leftRoom": ["Đã rời","Left","퇴장","已离开"],
 "late": ["Vào sau lượt này","Joined later","나중에 입장","之后加入"],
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
  "Đang dịch…",
  "Translating…",
  "번역 중…",
  "正在翻译…"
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
 "retryText":["Dịch lại","Retry translation","다시 번역","重新翻译"],
 "repairPack":["Tải gói qua Wi-Fi và dịch lại","Get models on Wi-Fi and retry","Wi-Fi로 모델을 받고 다시 번역","使用 Wi-Fi 下载模型并重试"],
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
 "search": ["Tìm trong cả 6 nhóm câu","Search all six categories","6개 분류에서 검색","搜索全部六类短语"],
 "noResults": ["Không tìm thấy câu phù hợp.","No matching phrases.","일치하는 문구가 없습니다.","未找到匹配的短语。"],
 "clearSearch": ["Xóa","Clear","지우기","清空"],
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
let joinTarget='', retryTimer;
let packRun=0, micTest=false;
let audioQuery=0, audioTimer;
function resetAudioCheck(){
  clearTimeout(audioTimer);audioQuery++;
  $('deviceCheck').disabled=false;
  set('deviceStatus','');
}
$('deviceCheck').onclick=()=>{
  resetAudioCheck();$('deviceCheck').disabled=true;
  set('deviceStatus',t('networkWait'));
  const ticket=String(audioQuery);
  audioTimer=setTimeout(()=>audioResult(ticket,''),8000);
  post('audioStatus',ticket);
};
function audioResult(id,value){
  if(role||id!==String(audioQuery)||!$('deviceCheck').disabled)return;
  resetAudioCheck();
  let state;
  try{state=JSON.parse(value)}catch(e){}
  if(!state||!Array.isArray(state.voices)||typeof state.engine!=='boolean'||
     (state.recognition!==undefined&&!Array.isArray(state.recognition))){
    set('deviceStatus',t('deviceFail'));return;
  }
  const names=list=>Object.keys(langs).filter(k=>list.includes(k)).map(k=>langs[k]).join(', ');
  const voice=names(state.voices);
  const recognition=state.recognition?names(state.recognition):'';
  const lines=[voice?t('voiceFound')+' · '+voice:t('voiceNone'),
    recognition?t('asrLocales')+' · '+recognition:t(state.engine?'asrTest':'asrOff'),t('audioNote')];
  set('deviceStatus',lines.join('\n'));
}
let micSerial=0,recording=null;
$('setupLink').onclick=()=>{
  $('guide').open=false;$('readiness').open=true;
  $('readiness').scrollIntoView({block:'start'});$('prepare').focus();
};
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
  setPreparing(true);set('modelList','');modelQuery++;
  post('removeModel',removing);
};
$('cancelSetup').onclick=()=>{cancelPreparation();set('packProgress',t('stopped'));refreshModels()};
function readiness(){
  const ready=[...packStatus.values()].filter(x=>x==='✓').length;
  set('modelCount',packStatus.size?ready+'/12':'');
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
  resetAudioCheck();packRun++;
  $('cancelSetup').hidden=true;
  $('removePrompt').hidden=true;
  if(!removalPending)removing='';
  for(const done of [...probes.values()])done(false);
  setPreparing(false);set('prepare',t('prepare'));
  if(micTest){post('cancel');micTest=false;$('micCheck').disabled=false;set('micStatus','')}
}
function directions(codes){
  return [].concat(...codes.map(src=>codes.filter(dst=>dst!==src).map(dst=>[src,dst])));
}
function setPreparing(active){
  for(const control of ['prepare','pairOnly','pairChoice'])$(control).disabled=active||removalPending;
}
$('prepare').onclick=()=>prepareModels(Object.keys(langs));
$('pairOnly').onclick=()=>prepareModels($('pairChoice').value.split('-'));
function checkModel(id,src,dst){
  return new Promise(resolve=>{
    const timer=setTimeout(()=>{if(probes.has(id))probes.get(id)(false)},90000);
    probes.set(id,success=>{clearTimeout(timer);probes.delete(id);resolve(success)});
    post('translate',id,examples[src],{src,dst});
  });
}
async function prepareModels(codes){
  if(removalPending||$('prepare').disabled)return;
  const pass=++packRun;
  $('removePrompt').hidden=true;removing='';modelQuery++;set('modelList','');
  $('cancelSetup').hidden=false;set('packProgress','');set('notice','');
  setPreparing(true);
  const todo=directions(codes);
  for(const [src,dst] of todo)packStatus.delete(src+dst);
  readiness();
  let n=0,outOfSpace=false;
  for(const [src,dst] of todo){
    if(pass!==packRun)return;
    const id='pack-'+pass+'-'+src+dst;
    set('prepare',t('networkWait')+' '+(++n)+'/'+todo.length);
    set('packProgress',langs[src]+' → '+langs[dst]+' · '+n+'/'+todo.length);
    const ok=await checkModel(id,src,dst);
    if(pass!==packRun)return;
    packStatus.set(src+dst,ok===true?'✓':'×');readiness();
    if(ok==='storage'){outOfSpace=true;break}
  }
  setPreparing(false);set('prepare',t('prepare'));
  $('cancelSetup').hidden=true;set('packProgress','');readiness();refreshModels();
  if(todo.some(([a,b])=>packStatus.get(a+b)!=='✓'))set('notice',t(outOfSpace?'storage':'unavailable'));
  else set('notice','✓ '+todo.length+'/'+todo.length);
};
$('micCheck').onclick=()=>{
  micTest=true;$('micCheck').disabled=true;set('micStatus','');post('testMic');
};
const t=k=>strings[k][Object.keys(langs).indexOf(lang)];
const set=(id,s)=>$(id).textContent=s;
function post(op,id='',value='',extra={}){
  const m=Object.assign({op,id,value},extra);
  if(window.OneVoice)window.OneVoice.post(JSON.stringify(m));
  else if(window.webkit&&webkit.messageHandlers&&webkit.messageHandlers.bridge)webkit.messageHandlers.bridge.postMessage(m);
  else if(!['stop','quiet','cancel'].includes(op))ov('error','','inApp');
}
function option(id,k,s){$(id).add(new Option(s,k))}
function button(s,fn){const b=document.createElement('button');b.textContent=s;b.onclick=fn;return b}
function workPreview(){
  const selected=WorkCards.patterns[$('pattern').value];
  const [a,b]=selected.fields,languageIndex=WorkCards.languages.indexOf(lang);
  set('numberALabel',WorkCards.fields[a][languageIndex]);
  $('secondNumber').hidden=!b;
  set('numberBLabel',b?WorkCards.fields[b][languageIndex]:'');
  const value=WorkCards.render($('pattern').value,lang,$('numberA').value,$('numberB').value);
  set('patternPreview',value||t('fillNumber'));
  $('insertPattern').disabled=!value||listening;
  return value;
}
function clearNumbers(){
  $('numberA').value='';$('numberB').value='';
  workPreview();
}
function workPicker(){
  const key=$('pattern').value;
  set('pattern','');
  for(const [id,entry] of Object.entries(WorkCards.patterns))
    option('pattern',id,entry.title[WorkCards.languages.indexOf(lang)]);
  if(key)$('pattern').value=key;
  clearNumbers();
}
$('pattern').onchange=clearNumbers;
$('numberA').oninput=$('numberB').oninput=workPreview;
$('insertPattern').onclick=()=>{
  const value=workPreview();
  if(!value||listening)return;
  hideSuggestion();chosen=-1;$('draft').value=value;
  $('builder').open=false;clearNumbers();
  $('draft').scrollIntoView({block:'center'});
};
function foldQuery(value){
  const clean=value.trim().toLowerCase().replace(/\s+/g,' ');
  return lang==='vi'?clean.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d'):clean.normalize('NFC');
}
function phrases(){
  const query=foldQuery($('phraseSearch').value);
  $('clearSearch').hidden=!$('phraseSearch').value;
  $('phraseSearch').placeholder=t('search');
  $('phraseSearch').setAttribute('aria-label',t('search'));
  const group=Number($('group').value);set('phrases','');
  WORDS.forEach((w,i)=>{
    if(query?foldQuery(w[lang]).includes(query):w.group===group)$('phrases').appendChild(button(w[lang],()=>{
      hideSuggestion();chosen=i;$('draft').value=w[lang];$('draft').scrollIntoView({block:'center'});
    }));
  });
  set('searchStatus',query&&!$('phrases').childElementCount?t('noResults'):'');
}
$('phraseSearch').oninput=phrases;
$('clearSearch').onclick=()=>{$('phraseSearch').value='';phrases();$('phraseSearch').focus()};
function display(){
  readiness();options.refresh();
  document.documentElement.lang=lang;
  for(const [id,key] of [['swap','swap'],['group','category'],['lang','langLabel']])$(id).setAttribute('aria-label',t(key));
  document.querySelectorAll('[data-t]').forEach(n=>n.textContent=t(n.dataset.t));
  $('lang').value=lang;$('draft').placeholder=t('text');
  const old=$('dst').value, g=$('group').value;
  set('dst','');set('group','');
  Object.keys(langs).forEach(k=>{if(k!==lang)option('dst',k,langs[k])});
  if(old&&old!==lang)$('dst').value=old;
  t('groups').split(',').forEach((s,i)=>option('group',i,s));if(g)$('group').value=g;
  document.body.classList.toggle('shared',role==='local');
  if(role==='local')$('target').insertBefore($('lang'),$('swap'));
  else document.querySelector('header .line').appendChild($('lang'));
  $('dst').setAttribute('aria-label',t('secondLang'));set('leave',t('leave'));phrases();workPicker();
  document.body.classList.toggle('active',!!role);
  $('modes').hidden=!!role;$('leave').hidden=!role;
  $('connection').hidden=!role||role==='local';
  $('workspace').hidden=!role||role==='join';
  $('target').hidden=role!=='local';
  $('livePanel').hidden=$('manualTitle').hidden=role!=='local';refreshLive();
  $('audioBar').hidden=role==='cast';
  $('compose').hidden=role==='listen';$('lang').disabled=!!role&&role!=='local';
  set('send',t(role==='local'?'translate':'sendBtn'));talkKeys();
  statusLine(channel?channel.state():{count:0});
}
function statusLine(s){
  let label=room?room+' · ':'';
  if(role&&role!=='local'&&role!=='join'){
    label+=t('peers')+' '+s.count;
    if(s.seq)label+=' · '+t('seen')+' '+s.seen+(role==='cast'?' · '+t('confirmed')+' '+s.confirmed:'');
    if(s.count&&$('notice').textContent===t('wait'))set('notice','');
    if(role==='cast'&&s.seq){
      const d=channel.delivery();
      $('dispatch').hidden=false;
      const counts=[['waiting',d.waiting],['leftRoom',d.left],['late',d.late]];
      set('progressLine',counts.filter(([key,n])=>key==='waiting'||n).map(([key,n])=>t(key)+' '+n).join(' · '));
      set('repeatLine',d.repeat?t('requests')+' '+d.repeat:'');
      $('retry').hidden=!d.waiting;
    }
  }
  set('room',label);
}
function makeChannel(){
  channel=session(role,WORDS,(id,p)=>post('send',id,JSON.stringify(p)),p=>present(p,lang),statusLine);
}
function begin(mode){
  cancelPreparation();post('quiet');
  role=mode;$('guide').open=false;window.scrollTo(0,0);
  if(role==='pair'||role==='cast'){
    const n=crypto.getRandomValues(new Uint16Array(1))[0]%10000;
    room='OV1-'+(role==='pair'?'P':'C')+'-'+String(n).padStart(4,'0');
    makeChannel();
  }
  set('notice',role==='local'?'':t('wait'));display();
  if(role!=='local')post('start','',room);
  else loadLiveInventory();
}
function leave(){
  endLive();clearUncertain();livePacks=null;
  cancelPreparation();
  $('preferences').open=false;$('builder').open=false;post('stop');channel=null;role='';stopListening();room='';listening=false;chosen=-1;latest=0;
  $('phraseSearch').value='';devices.clear();joinTarget='';clearTimeout(retryTimer);$('retry').disabled=false;
  for(const check of checks.values())clearTimeout(check.timer);
  checks.clear();$('dispatch').hidden=true;$('again').hidden=true;
  for(const key of ['lastSent','progressLine','repeatLine'])set(key,'');
  for(const job of jobs.values())clearTimeout(job.timer);jobs.clear();
  $('draft').value='';$('verify').hidden=true;$('ack').hidden=true;
  for(const k of ['notice','conversation','devices','code'])set(k,'');
  display();
}
function refreshRooms(){
  set('devices','');if(role!=='join'||room)return;
  devices.forEach((name,id)=>$('devices').appendChild(button(name+' · '+t(name.startsWith('OV1-C')?'listen':'pair'),()=>{
    room=name;joinTarget=id;refreshRooms();set('room',name);post('connect',id);
  })));
}
function removeCheck(id){
  const item=checks.get(id);
  if(!item)return false;
  clearTimeout(item.timer);checks.delete(id);checkCode();return true;
}
function queueCheck(id,digits){
  if((role!=='cast'&&role!=='pair'&&!(role==='join'&&id===joinTarget))||
     checks.has(id)||!digits){return}
  const timer=setTimeout(()=>{if(removeCheck(id))post('reject',id)},60000);
  checks.set(id,{digits,timer});checkCode();
}
function checkCode(){
  const first=checks.entries().next().value;
  $('verify').hidden=!first;
  if(!first){set('code','');$('yes').onclick=$('no').onclick=null;return}
  const [id,{digits}]=first;set('code',digits);
  for(const act of ['yes','no'])$(act).onclick=()=>{
    if(removeCheck(id))post(act==='yes'?'accept':'reject',id);
  };
}
function present(p,dst){
  const id=String(++counter);latest=counter;
  $('again').hidden=role!=='listen';$('again').disabled=false;
  $('ack').hidden=true;
  const card=document.createElement('article');card.className='card';
  const title=document.createElement('small'),source=document.createElement('p'),out=document.createElement('b');
  source.lang=p.src;out.lang=dst;title.textContent=langs[p.src]+' → '+langs[dst];source.textContent=p.text;
  card.append(title,source,out);$('conversation').prepend(card);
  const old=$('conversation').children[10];
  if(old){
    const previous=jobs.get(old.dataset.id);
    if(previous){clearTimeout(previous.timer);jobs.delete(old.dataset.id)}
    cancelRepair(old);old.remove();
  }
  card.dataset.id=id;card.tabIndex=-1;
  $('conversation').scrollTop=0;updatePrevious();
  jobs.set(id,{card,out,dst,src:p.src,input:p.text,auto:$('auto').checked,session:p.session,
               retention:$('keepHistory').checked?options.version():null});
  const work=p.index<0&&p.src!==dst?WorkCards.translate(p.text,p.src,dst):null;
  const preset=p.index>=0?WORDS[p.index][dst]:work||workTranslation(p.text,p.src,dst,WORDS);
  card.dataset.origin=p.src===dst?'source':work?'work':preset?'preset':'model';
  if(work)title.textContent+=' · '+t('workOrigin');
  window.scrollTo(0,0);
  if(p.src===dst)finish(id,p.text,false);
  else if(preset)finish(id,preset,false);
  else translateCard(id,jobs.get(id));
}
function translateCard(id,job){
  job.out.textContent=t('pending');
  job.timer=setTimeout(()=>finish(id,'',false),30000);
  post('translate',id,job.input,{src:job.src,dst:job.dst});
}
function cancelRepair(card){
  const stop=probes.get(card.dataset.probe);
  if(stop)stop(false);
}
function recovery(id,job,tools,action){
  const {card,out,src,dst}=job;
  function retry(){
    if(!card.isConnected||card.dataset.id!==id)return;
    // Keep the original card and history consent, but use a fresh request id.
    const next=String(++counter);
    if(latest===Number(id))latest=counter;
    tools.remove();card.dataset.id=next;
    job.auto=false;jobs.set(next,job);translateCard(next,job);
  }
  action('retryText',retry);
  action('repairPack',async()=>{
    if(card.dataset.probe||!card.isConnected||card.dataset.id!==id)return;
    const key='pack-retry-'+(++counter);
    card.dataset.probe=key;
    out.textContent=t('networkWait')+' · '+langs[src]+' → '+langs[dst];
    const buttons=Array.from(tools.children);
    for(const b of buttons)b.hidden=true;
    let stopped=false;
    const cancel=button(t('cancel'),()=>{stopped=true;cancelRepair(card)});
    cancel.dataset.action='cancel';tools.appendChild(cancel);
    const ok=await checkModel(key,src,dst);
    delete card.dataset.probe;
    if(!card.isConnected||card.dataset.id!==id)return;
    cancel.remove();
    for(const b of buttons)b.hidden=false;
    if(ok===true){
      packStatus.set(src+dst,'✓');
      retry();
    }else out.textContent=t(stopped?'stopped':ok==='storage'?'storage':'unavailable');
  });
}
function finish(id,value,google){
  const job=jobs.get(id);if(!job)return;clearTimeout(job.timer);
  jobs.delete(id);
  const {card,out,dst,src,input,auto}=job;
  const tools=document.createElement('div');tools.className='tools';
  const action=(key,fn)=>{
    const b=button(t(key),fn);b.dataset.action=key;tools.appendChild(b);
  };
  if(role==='local')action('edit',()=>{
    language(src);$('dst').value=dst;refreshLive();talkKeys();
    $('draft').value=input;$('draft').focus();
  });
  card.appendChild(tools);
  out.textContent=value||t('unavailable');
  if(!value){if(job.session&&job.session===live)endLive();recovery(id,job,tools,action);return}
  const say=()=>post('speak',locales[dst],value);
  function playback(){
    options.retain(job,value);
    action('play',say);
    action('slow',()=>post('speak',locales[dst],value,{rate:'slow'}));
    action('copy',()=>post('copy','',value));
  }
  if(google){const tag=document.createElement('small');tag.textContent='Translated by Google';card.appendChild(tag)}
  const flags=google?reviewFlags(input,src,value,dst):[];
  if(flags.length){
    const alert=document.createElement('p');
    alert.className='attention';alert.setAttribute('role','alert');
    alert.textContent=flags.map(t).join(' ');
    const allow=button(t('review'),()=>{
      allow.remove();playback();
      if(role==='listen'&&Number(id)===latest)$('ack').hidden=false;
    });
    card.append(alert,allow);
    if(job.session&&job.session===live)resumeLive();return;
  }
  playback();
  if(Number(id)===latest){
    if(job.session){if(job.session===live)readLive(id,dst,value)}
    else if(auto&&$('auto').checked&&!listening&&!live)say();
    if(role==='listen')$('ack').hidden=false;
  }
}
function ov(type,id,v){
  if(type==='models'&&id.startsWith('local-')){
    if(role==='local'&&id===inventoryId){
      livePacks=new Set(v.split(','));
      if(!live)refreshLive();
    }
    return;
  }
  if(!probes.has(id)&&liveEvent(type,id,v))return;
  if(type==='audioStatus'){audioResult(id,v);return}
  if(type==='models'){
    if(id===String(modelQuery)&&!role&&!$('prepare').disabled)modelList(v);
    return;
  }
  if(type==='removed'&&removalPending&&id===removing){
    removalPending=false;removing='';setPreparing(false);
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
    case 'verify':queueCheck(id,v);break;
    case 'connected':
      if(role==='join'&&id===joinTarget){role=room.startsWith('OV1-C')?'listen':'peer';makeChannel();set('devices','');display()}
      if(channel)channel.connect(id);break;
    case 'gone':
      removeCheck(id);
      if(id===joinTarget&&['listen','peer','join'].includes(role)){leave();set('notice',t('closed'))}
      else if(channel)channel.drop(id);
      break;
    case 'packet':if(channel)channel.receive(id,v);break;
    case 'translated':finish(id,v,true);break;
    case 'unavailable':finish(id,'',false);break;
    case 'closed':leave();set('notice',t('closed'));break;
    case 'copied':set('notice',t(id==='feedback'?'feedbackCopied':'copied'));break;
    case 'detected':
      if(recording&&recording.ticket===id&&recording.detect){
        const candidate=[recording.src,recording.dst].find(k=>k===v);
        recording.mixed=recording.mixed||!candidate||!!(recording.detected&&recording.detected!==candidate);
        recording.detected=candidate;
      }
      break;
    case 'speaking':if(!listening)set('turnStatus',t('playing'));break;
    case 'spoken':if(!listening)set('turnStatus','');break;
    case 'heard':{
      if(!recording||id!==recording.ticket)break;
      const {src,dst,detected,mixed,detect}=recording;stopListening();
      if(!v.trim()){set('notice',t('unclear'));break}
      if(v.length>420){set('notice',t('tooLong'));break}
      if(role==='local'&&src!==lang){language(src);$('dst').value=dst;refreshLive();talkKeys()}
      $('draft').value=v;chosen=-1;
      set('notice',t(detect&&(mixed||!detected)?'uncertain':'reviewDraft'));
      if(detect&&!mixed&&detected===dst){
        set('suggest',t('suggest')+' '+langs[dst]+' → '+langs[src]);
        $('suggest').hidden=false;
        $('suggest').onclick=()=>{
          const text=$('draft').value;
          $('swap').click();$('draft').value=text;chosen=-1;hideSuggestion();
        };
      }
      break;
    }
    case 'cancelled':stopListening();break;
    case 'error':
      if(id&&(!recording||id!==recording.ticket))break;
      if(['speech','permission','failed','inApp','unclear','busy'].includes(v))stopListening();
      if(v==='permission'||v==='failed'){micTest=false;$('micCheck').disabled=false;set('micStatus','')}
      set('notice',t(v));$('notice').scrollIntoView({block:'center'});
      if(v==='inApp'){cancelPreparation();for(const k of jobs.keys())finish(k,'',false)}
      break;
  }
}
function talkKeys(){
  $('micOther').hidden=role!=='local';
  for(const [id,code] of [['mic',lang],['micOther',$('dst').value]]){
    const current=!!recording&&recording.key===id;
    set(id,(current?t('stopMic'):t('say'))+' · '+langs[code]);
    const ns='http://www.w3.org/2000/svg';
    const icon=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
    icon.setAttribute('aria-hidden','true');icon.setAttribute('viewBox','0 0 24 24');
    path.setAttribute('d',current?'M5 5h14v14H5Z':'M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10a7 7 0 0 0 14 0m-7 7v5m-4 0h8');
    icon.appendChild(path);$(id).insertBefore(icon,$(id).firstChild);
    $(id).setAttribute('aria-pressed',String(current));
    $(id).disabled=!!recording&&(!current||recording.finishing);
  }
  $('live').disabled=listening&&!live;
  $('cancelMic').hidden=!listening;
  $('send').disabled=listening;$('draft').readOnly=listening;
  $('lookup').hidden=listening;$('searchStatus').hidden=listening;$('phrases').hidden=listening;$('builder').hidden=listening;workPreview();
}
function hideSuggestion(){$('suggest').hidden=true;$('suggest').onclick=null}
function stopListening(){
  hideSuggestion();
  clearTimeout(recording&&recording.timer);recording=null;listening=false;
  set('turnStatus','');talkKeys();
}
function speakFrom(key){
  if(recording){
    recording.finishing=true;
    post('finishMic','',recording.ticket);set('turnStatus',t('processing'));talkKeys();return;
  }
  const other=key==='micOther',src=other?$('dst').value:lang,dst=other?lang:$('dst').value;
  const ticket='voice-'+(++micSerial);
  hideSuggestion();
  const localAndroid=role==='local'&&!!window.OneVoice;
  const detect=localAndroid&&$('detect').checked;
  recording={ticket,key,src,dst,detect,timer:setTimeout(()=>{
    if(recording&&recording.ticket===ticket){post('cancel');stopListening();set('notice',t('unclear'))}
  },20000)};
  for(const job of jobs.values())job.auto=false;
  set('notice','');listening=true;talkKeys();set('turnStatus',t('hearing')+' · '+langs[src]);
  post('mic',locales[src],ticket,{detect:detect?locales[dst]:'',pause:localAndroid?$('silence').value:'0'});
}
for(const id of ['mic','micOther'])$(id).onclick=()=>speakFrom(id);
$('cancelMic').onclick=()=>{post('cancel');stopListening()};
$('again').onclick=()=>{if(channel&&channel.requestRepeat())$('again').disabled=true};
$('retry').onclick=()=>{
  if(!channel||!channel.retryMissing())return;
  $('retry').disabled=true;
  retryTimer=setTimeout(()=>{$('retry').disabled=false},2000);
};
$('ack').onclick=()=>{channel.ack();$('ack').hidden=true;$('again').hidden=true};
$('live').onclick=()=>live?endLive():startLive();
$('quiet').onclick=()=>{if(live){muteLive();return}for(const job of jobs.values())job.auto=false;post('quiet')};
$('auto').onchange=()=>{if(!$('auto').checked){if(live)muteLive();else post('quiet')}};
$('send').onclick=()=>{
  const text=$('draft').value.trim();
  if(!text||text.length>420){set('notice',t(text?'tooLong':'empty'));return}
  set('notice','');
  const index=chosen>=0&&WORDS[chosen][lang]===text?chosen:-1;
  if(role==='local')present({text,src:lang,index},$('dst').value);
  else if(!channel||!channel.emit(text,lang,index)){set('notice',t('send'));return}
  else if(role==='cast'){
    clearTimeout(retryTimer);$('retry').disabled=false;set('lastSent',text);
    window.scrollTo(0,0);
  }else{set('notice','✓ '+text)}
  $('draft').value='';chosen=-1;hideSuggestion();
};
$('draft').oninput=()=>{chosen=-1;hideSuggestion()};
function cancelTurn(){
  endLive();clearUncertain();
  hideSuggestion();
  post('quiet');latest=0;
  for(const card of $('conversation').children)cancelRepair(card);
  if(listening){post('cancel');stopListening()}
  for(const job of jobs.values()){clearTimeout(job.timer);job.card.remove()}
  jobs.clear();updatePrevious();
}
$('dst').onchange=()=>{cancelTurn();refreshLive();talkKeys()};
function language(k){
  if(listening){post('cancel');stopListening()}
  if(role==='local')cancelTurn();
  if(!role){cancelPreparation();set('modelList','');set('packProgress','');refreshModels()}
  $('phraseSearch').value='';lang=k;chosen=-1;$('draft').value='';set('notice','');display()
}
$('swap').onclick=()=>{const old=lang;language($('dst').value);$('dst').value=old;refreshLive();talkKeys()};
$('group').onchange=()=>{$('phraseSearch').value='';phrases()};
$('lang').onchange=()=>{
  if(role==='local'&&$('lang').value===$('dst').value)$('swap').click();
  else language($('lang').value);
};
for(const id of ['forceA','forceB'])$(id).onclick=()=>{
  if(!live)return;
  clearTimeout(live.timer);live.utterance='';
  if(recording){post('cancel');stopListening()}
  post('quiet');listenLive(id==='forceA'?live.src:live.dst);
};
$('leave').onclick=leave;
const options=conversationOptions();
const codes=Object.keys(langs);
codes.forEach((k,i)=>{
  option('lang',k,langs[k]);
  for(const other of codes.slice(i+1))option('pairChoice',k+'-'+other,langs[k]+' ⇄ '+langs[other]);
});
document.querySelectorAll('[data-mode]').forEach(n=>n.onclick=()=>begin(n.dataset.mode));
display();
