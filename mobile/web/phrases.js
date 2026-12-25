const WORDS = [
 {
  "group": 0,
  "vi": "Tôi chưa hiểu. Xin nói lại chậm hơn.",
  "en": "I didn't understand. Please speak more slowly.",
  "ko": "이해하지 못했어요. 조금 더 천천히 말씀해 주세요.",
  "zh": "我没听懂，请慢一点再说一遍。"
 },
 {
  "group": 0,
  "vi": "Tôi đã hiểu.",
  "en": "I understand.",
  "ko": "이해했습니다.",
  "zh": "我明白了。"
 },
 {
  "group": 0,
  "vi": "Xin viết con số ra giúp tôi.",
  "en": "Please write the number down.",
  "ko": "숫자를 적어 주세요.",
  "zh": "请把数字写下来。"
 },
 {
  "group": 0,
  "vi": "Bạn đang nói đến khu vực nào?",
  "en": "Which area do you mean?",
  "ko": "어느 구역을 말씀하시는 건가요?",
  "zh": "您指的是哪个区域？"
 },
 {
  "group": 0,
  "vi": "Xin xác nhận lại với quản lý.",
  "en": "Please check with the supervisor again.",
  "ko": "관리자에게 다시 확인해 주세요.",
  "zh": "请再跟主管确认一下。"
 },
 {
  "group": 0,
  "vi": "Ở đây ồn quá, tôi không nghe rõ.",
  "en": "It's too noisy here. I can't hear you clearly.",
  "ko": "여기는 너무 시끄러워서 잘 안 들려요.",
  "zh": "这里太吵了，我听不清。"
 },
 {
  "group": 0,
  "vi": "Tôi cần người phiên dịch.",
  "en": "I need an interpreter.",
  "ko": "통역사가 필요해요.",
  "zh": "我需要口译员。"
 },
 {
  "group": 0,
  "vi": "Có thể cho tôi xem bản mẫu không?",
  "en": "Can you show me the sample?",
  "ko": "견본을 보여 주시겠어요?",
  "zh": "可以给我看一下样品吗？"
 },
 {
  "group": 0,
  "vi": "Đã nhận thông báo, tôi cần hỏi thêm.",
  "en": "I received the message. I have another question.",
  "ko": "공지 확인했습니다. 질문이 더 있어요.",
  "zh": "通知收到了，我还有问题。"
 },
 {
  "group": 0,
  "vi": "Câu dịch có vẻ sai.",
  "en": "The translation seems wrong.",
  "ko": "번역이 잘못된 것 같아요.",
  "zh": "翻译好像有误。"
 },
 {
  "group": 1,
  "vi": "Ca sáng bắt đầu lúc sáu giờ.",
  "en": "The morning shift starts at six.",
  "ko": "오전 근무는 아침 여섯 시에 시작합니다.",
  "zh": "早班六点开始。"
 },
 {
  "group": 1,
  "vi": "Ai phụ trách ca này?",
  "en": "Who is in charge of this shift?",
  "ko": "이번 근무조의 책임자는 누구인가요?",
  "zh": "这班由谁负责？"
 },
 {
  "group": 1,
  "vi": "Nhóm mình họp ở đâu?",
  "en": "Where is our team meeting?",
  "ko": "우리 팀은 어디에서 회의하나요?",
  "zh": "我们小组在哪里开会？"
 },
 {
  "group": 1,
  "vi": "Tôi đang bàn giao ca.",
  "en": "I'm handing over my shift.",
  "ko": "교대 인수인계 중입니다.",
  "zh": "我正在交班。"
 },
 {
  "group": 1,
  "vi": "Ca sau chưa đến.",
  "en": "The next shift hasn't arrived yet.",
  "ko": "다음 근무조가 아직 오지 않았습니다.",
  "zh": "下一班的人还没到。"
 },
 {
  "group": 1,
  "vi": "Lịch làm việc ngày mai đã thay đổi.",
  "en": "Tomorrow's work schedule has changed.",
  "ko": "내일 근무 일정이 변경되었습니다.",
  "zh": "明天的工作安排变了。"
 },
 {
  "group": 1,
  "vi": "Giờ nghỉ kết thúc lúc mấy giờ?",
  "en": "What time does the break end?",
  "ko": "휴식 시간은 몇 시에 끝나나요?",
  "zh": "休息时间几点结束？"
 },
 {
  "group": 1,
  "vi": "Tổ trưởng đang ở phòng họp.",
  "en": "The team leader is in the meeting room.",
  "ko": "조장님은 회의실에 계세요.",
  "zh": "组长在会议室。"
 },
 {
  "group": 1,
  "vi": "Phiếu bàn giao thiếu chữ ký.",
  "en": "The handover form is missing a signature.",
  "ko": "인수인계서에 서명이 빠졌습니다.",
  "zh": "交接单上缺少签名。"
 },
 {
  "group": 1,
  "vi": "Hôm nay không tăng ca.",
  "en": "There is no overtime today.",
  "ko": "오늘은 연장 근무가 없습니다.",
  "zh": "今天不加班。"
 },
 {
  "group": 2,
  "vi": "Dây chuyền số hai đang tạm dừng.",
  "en": "Line two is temporarily stopped.",
  "ko": "2번 생산 라인은 일시 정지 상태입니다.",
  "zh": "二号生产线暂时停了。"
 },
 {
  "group": 2,
  "vi": "Máy đang báo lỗi.",
  "en": "The machine is showing an error.",
  "ko": "기계에 오류가 표시됩니다.",
  "zh": "机器显示故障。"
 },
 {
  "group": 2,
  "vi": "Tôi chưa được đào tạo để dùng máy này.",
  "en": "I haven't been trained to use this machine.",
  "ko": "이 기계의 사용 교육을 아직 받지 못했습니다.",
  "zh": "我还没接受过这台机器的操作培训。"
 },
 {
  "group": 2,
  "vi": "Cần gọi kỹ thuật viên.",
  "en": "We need to call a technician.",
  "ko": "기술자를 불러야 합니다.",
  "zh": "需要联系技术员。"
 },
 {
  "group": 2,
  "vi": "Mã lỗi trên màn hình là gì?",
  "en": "What error code is on the screen?",
  "ko": "화면에 표시된 오류 코드는 무엇인가요?",
  "zh": "屏幕上的故障代码是什么？"
 },
 {
  "group": 2,
  "vi": "Vật liệu chưa được giao đến.",
  "en": "The materials have not arrived yet.",
  "ko": "자재가 아직 도착하지 않았습니다.",
  "zh": "材料还没送到。"
 },
 {
  "group": 2,
  "vi": "Đơn hàng này còn thiếu mười sản phẩm.",
  "en": "This order is ten units short.",
  "ko": "이 주문은 제품 열 개가 부족합니다.",
  "zh": "这个订单还差十件产品。"
 },
 {
  "group": 2,
  "vi": "Máy phát ra tiếng lạ.",
  "en": "The machine is making an unusual noise.",
  "ko": "기계에서 이상한 소리가 납니다.",
  "zh": "机器发出异常声音。"
 },
 {
  "group": 2,
  "vi": "Công đoạn này chưa hoàn thành.",
  "en": "This step is not finished yet.",
  "ko": "이 공정은 아직 끝나지 않았습니다.",
  "zh": "这道工序还没完成。"
 },
 {
  "group": 2,
  "vi": "Xin cho biết mã linh kiện.",
  "en": "Please tell me the part number.",
  "ko": "부품 번호를 알려 주세요.",
  "zh": "请告诉我零件编号。"
 },
 {
  "group": 3,
  "vi": "Sản phẩm này bị xước.",
  "en": "This product is scratched.",
  "ko": "이 제품에 흠집이 있습니다.",
  "zh": "这件产品有划痕。"
 },
 {
  "group": 3,
  "vi": "Kích thước không khớp bản vẽ.",
  "en": "The dimensions don't match the drawing.",
  "ko": "치수가 도면과 일치하지 않습니다.",
  "zh": "尺寸与图纸不符。"
 },
 {
  "group": 3,
  "vi": "Màu sắc không giống mẫu.",
  "en": "The color doesn't match the sample.",
  "ko": "색상이 견본과 다릅니다.",
  "zh": "颜色与样品不符。"
 },
 {
  "group": 3,
  "vi": "Lô này chưa được kiểm tra.",
  "en": "This batch has not been inspected.",
  "ko": "이 로트는 아직 검사를 받지 않았습니다.",
  "zh": "这批货还没检验。"
 },
 {
  "group": 3,
  "vi": "Nhãn bị in sai ngày.",
  "en": "The date on the label is wrong.",
  "ko": "라벨에 날짜가 잘못 인쇄되었습니다.",
  "zh": "标签上的日期印错了。"
 },
 {
  "group": 3,
  "vi": "Có hai mẫu bị nứt.",
  "en": "Two samples are cracked.",
  "ko": "견본 두 개에 균열이 있습니다.",
  "zh": "有两个样品开裂了。"
 },
 {
  "group": 3,
  "vi": "Đơn vị đo là milimét hay xentimét?",
  "en": "Is the unit millimeters or centimeters?",
  "ko": "단위가 밀리미터인가요, 센티미터인가요?",
  "zh": "单位是毫米还是厘米？"
 },
 {
  "group": 3,
  "vi": "Chưa có kết quả kiểm tra.",
  "en": "The inspection results are not available yet.",
  "ko": "검사 결과가 아직 나오지 않았습니다.",
  "zh": "检验结果还没出来。"
 },
 {
  "group": 3,
  "vi": "Bao bì bị rách.",
  "en": "The packaging is torn.",
  "ko": "포장이 찢어졌습니다.",
  "zh": "包装破了。"
 },
 {
  "group": 3,
  "vi": "Vui lòng xác nhận số lô.",
  "en": "Please confirm the batch number.",
  "ko": "로트 번호를 확인해 주세요.",
  "zh": "请确认批次号。"
 },
 {
  "group": 4,
  "vi": "Kho vật tư ở đâu?",
  "en": "Where is the materials warehouse?",
  "ko": "자재 창고가 어디에 있나요?",
  "zh": "物料仓库在哪里？"
 },
 {
  "group": 4,
  "vi": "Xe giao hàng đang ở cổng phía đông.",
  "en": "The delivery truck is at the east gate.",
  "ko": "배송 차량은 동문에 있습니다.",
  "zh": "送货车在东门。"
 },
 {
  "group": 4,
  "vi": "Phiếu giao hàng ghi hai mươi thùng.",
  "en": "The delivery note lists twenty cartons.",
  "ko": "납품서에 스무 상자로 적혀 있습니다.",
  "zh": "送货单上写着二十箱。"
 },
 {
  "group": 4,
  "vi": "Chúng tôi chỉ nhận được mười tám thùng.",
  "en": "We only received eighteen cartons.",
  "ko": "저희는 열여덟 상자만 받았습니다.",
  "zh": "我们只收到了十八箱。"
 },
 {
  "group": 4,
  "vi": "Mã vạch này không quét được.",
  "en": "This barcode won't scan.",
  "ko": "이 바코드는 스캔되지 않습니다.",
  "zh": "这个条码扫不出来。"
 },
 {
  "group": 4,
  "vi": "Kiện hàng này nặng bao nhiêu?",
  "en": "How much does this package weigh?",
  "ko": "이 화물의 무게는 얼마인가요?",
  "zh": "这件货有多重？"
 },
 {
  "group": 4,
  "vi": "Đây có phải hàng trả lại không?",
  "en": "Is this a returned item?",
  "ko": "이건 반품된 상품인가요?",
  "zh": "这是退货吗？"
 },
 {
  "group": 4,
  "vi": "Hàng chưa được xuất kho.",
  "en": "The goods have not left the warehouse yet.",
  "ko": "아직 출고되지 않았습니다.",
  "zh": "货物还没出库。"
 },
 {
  "group": 4,
  "vi": "Vui lòng cho tôi xem phiếu nhập kho.",
  "en": "Please show me the goods receipt.",
  "ko": "입고 전표를 보여 주세요.",
  "zh": "请给我看一下入库单。"
 },
 {
  "group": 4,
  "vi": "Hàng của tổ mình ở kệ nào?",
  "en": "Which shelf holds our team's goods?",
  "ko": "우리 조 물품은 어느 선반에 있나요?",
  "zh": "我们组的货在哪个货架上？"
 },
 {
  "group": 5,
  "vi": "Văn phòng công trường ở đâu?",
  "en": "Where is the site office?",
  "ko": "현장 사무실이 어디인가요?",
  "zh": "工地办公室在哪里？"
 },
 {
  "group": 5,
  "vi": "Đây có phải bản vẽ mới nhất không?",
  "en": "Is this the latest drawing?",
  "ko": "이게 최신 도면인가요?",
  "zh": "这是最新的图纸吗？"
 },
 {
  "group": 5,
  "vi": "Đội thi công chưa đến.",
  "en": "The construction crew hasn't arrived yet.",
  "ko": "시공팀이 아직 도착하지 않았습니다.",
  "zh": "施工队还没到。"
 },
 {
  "group": 5,
  "vi": "Khu vực này đang chờ nghiệm thu.",
  "en": "This area is awaiting acceptance inspection.",
  "ko": "이 구역은 검수를 기다리고 있습니다.",
  "zh": "这个区域正在等待验收。"
 },
 {
  "group": 5,
  "vi": "Xin chỉ vị trí trên bản vẽ.",
  "en": "Please point to the location on the drawing.",
  "ko": "도면에서 위치를 짚어 주세요.",
  "zh": "请在图纸上指出位置。"
 },
 {
  "group": 5,
  "vi": "Tôi đang ở tầng trệt của tòa A.",
  "en": "I'm on the ground floor of building A.",
  "ko": "저는 A동 지상 1층에 있습니다.",
  "zh": "我在A栋的地面层。"
 },
 {
  "group": 5,
  "vi": "Tên người phụ trách công trường là gì?",
  "en": "What is the name of the site supervisor?",
  "ko": "현장 책임자의 성함은 무엇인가요?",
  "zh": "工地负责人叫什么名字？"
 },
 {
  "group": 5,
  "vi": "Tôi cần báo một vấn đề an toàn.",
  "en": "I need to report a safety concern.",
  "ko": "안전 문제를 보고해야 합니다.",
  "zh": "我需要报告一个安全问题。"
 },
 {
  "group": 5,
  "vi": "Giấy phép làm việc chưa được xác nhận.",
  "en": "The work permit has not been confirmed.",
  "ko": "작업 허가가 아직 확인되지 않았습니다.",
  "zh": "作业许可证尚未确认。"
 },
 {
  "group": 5,
  "vi": "Buổi họp đầu ca đã kết thúc chưa?",
  "en": "Has the shift briefing ended?",
  "ko": "작업 전 회의가 끝났나요?",
  "zh": "班前会结束了吗？"
 }
];
