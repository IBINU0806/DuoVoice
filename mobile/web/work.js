'use strict';
// Exact matches only. Preserve identifiers as strings and never infer missing numbers.
const WorkCards=(()=>{
  const fields={
    slip:['Theo phiếu','On slip','전표 수량','单据数量'],
    received:['Đã nhận','Received','실제 수량','实收数量'],
    carton:['Số thùng','Carton ID','상자 번호','箱号'],
    shift:['Số ca','Shift ID','근무조 번호','班次号'],
    area:['Số xưởng','Workshop ID','작업장 번호','车间号'],
    order:['Số đơn','Order ID','주문 번호','订单号'],
    count:['Số lượng','Quantity','수량','数量'],
    team:['Số tổ','Team ID','조 번호','组号'],
    room:['Số phòng','Room ID','방 번호','房间号'],
    station:['Số trạm','Station ID','작업대 번호','工位号'],
    drawing:['Số bản vẽ','Drawing ID','도면 번호','图纸号'],
    rack:['Số kệ','Shelf ID','선반 번호','货架号'],
    crew:['Số đội','Crew ID','팀 번호','队号'],
    sample:['Số mẫu','Sample ID','샘플 번호','样品编号'],
    people:['Số người','People','인원수','人数'],
    minutes:['Số phút','Minutes','분','分钟数'],
    excess:['Số chiếc dư','Extra units','초과 수량','超出件数'],
    deficit:['Số chiếc thiếu','Missing units','부족 수량','短缺件数'],
    warehouse:['Số kho','Warehouse ID','창고 번호','仓库号'],
    zone:['Số khu','Zone ID','구역 번호','区号'],
    line:['Số chuyền','Line ID','라인 번호','生产线号'],
    batch:['Số lô','Batch ID','로트 번호','批次号'],
    gate:['Số cổng','Gate ID','출입구 번호','门号']
  };
  const languages=['vi','en','ko','zh'];
  const patterns={
    delivery:{
      title:['Đối chiếu nhận hàng','Check delivery','입고 수량 대조','核对收货数量'],
      fields:['slip','received'],
      vi:'Số thùng trên phiếu là #, thực nhận #.',
      en:'Cartons on the slip: #. Cartons received: #.',
      ko:'전표상 상자 수는 #개이고 실제로 받은 수량은 #개입니다.',
      zh:'单据上是#箱，实际收到#箱。'
    },
    carton:{
      title:['Tra đơn theo thùng','Order for a carton','상자 주문 확인','查询箱子所属订单'],
      fields:['carton'],
      vi:'Thùng số # thuộc đơn nào?',
      en:'Which order does carton # belong to?',
      ko:'#번 상자는 어느 주문 건인가요?',
      zh:'#号箱属于哪个订单？',
      aliases:{ko:['#번 상자는 어느 주문에 속하나요?']}
    },
    lead:{
      title:['Người phụ trách ca','Shift lead','근무조 담당자','班次负责人'],
      fields:['shift'],
      vi:'Ca thứ # hôm nay do ai phụ trách?',
      en:'Who is responsible for shift # today?',
      ko:'오늘 #번 근무조는 누가 담당하나요?',
      zh:'今天谁负责第#班？',
      aliases:{vi:['Hôm nay ai phụ trách ca số #?','Hôm nay ai phụ trách ca #?'],
               en:['Who is in charge of shift # today?'],zh:['今天#号班次由谁负责？']}
    },
    workshop:{
      title:['Phân xưởng tuần này','Workshop this week','이번 주 작업장','本周车间'],
      fields:['area'],
      vi:'Tôi làm ở phân xưởng số # tuần này.',
      en:'I work in workshop # this week.',
      ko:'이번 주에는 #번 작업장에서 일합니다.',
      zh:'我这周在#号车间工作。'
    },
    team:{
      title:['Điểm danh tổ','Team attendance','조별 출석 확인','小组到齐情况'],
      fields:['team'],
      vi:'Tổ # có đủ người chưa?',
      en:'Is everyone in team # here?',
      ko:'#조 인원이 다 모였나요?',
      zh:'第#组人员到齐了吗？'
    },
    room:{
      title:['Phòng hướng dẫn','Briefing room','설명회 장소','说明会地点'],
      fields:['room'],
      vi:'Buổi hướng dẫn diễn ra ở phòng #.',
      en:'The briefing takes place in room #.',
      ko:'설명회는 #번 방에서 열립니다.',
      zh:'说明会在#号房间举行。'
    },
    station:{
      title:['Kỹ thuật viên đã đến','Technician arrival','기술자 도착','技术员到达'],
      fields:['station'],
      vi:'Kỹ thuật viên đã đến trạm số #.',
      en:'The technician has arrived at station #.',
      ko:'기술자가 #번 작업대에 도착했습니다.',
      zh:'技术员已经到达#号工位。'
    },
    label:{
      title:['Thùng thiếu nhãn','Missing carton label','상자 라벨 누락','箱子无标签'],
      fields:['carton'],
      vi:'Thùng số # không có nhãn.',
      en:'Carton # has no label.',
      ko:'#번 상자에는 라벨이 없습니다.',
      zh:'#号箱没有标签。'
    },
    staging:{
      title:['Đơn hàng trên kệ','Order on shelf','주문품 위치','订单货架位置'],
      fields:['order','rack'],
      vi:'Hàng của đơn số # đang ở kệ số #.',
      en:'The goods for order # are on shelf #.',
      ko:'#번 주문 상품은 #번 선반에 있습니다.',
      zh:'#号订单的货物在#号货架上。'
    },
    gate:{
      title:['Vị trí xe hàng','Truck location','화물차 위치','货车位置'],
      fields:['gate'],
      vi:'Xe hàng đang chờ ở cổng số #.',
      en:'The truck is waiting at gate #.',
      ko:'화물차가 #번 출입구에서 기다리고 있습니다.',
      zh:'货车在#号门等候。'
    },
    drawing:{
      title:['Người giữ bản vẽ','Drawing holder','도면 보관자','图纸保管人'],
      fields:['drawing'],
      vi:'Ai đang giữ bản vẽ số #?',
      en:'Who has drawing number #?',
      ko:'#번 도면을 누가 가지고 있나요?',
      zh:'谁拿着#号图纸？'
    },
    progress:{
      title:['Báo cáo tiến độ','Progress report','진행 상황 보고','汇报进度'],
      fields:['crew'],
      vi:'Đội # báo cáo tiến độ cho ai?',
      en:'Who does crew # report progress to?',
      ko:'#팀은 누구에게 진행 상황을 보고하나요?',
      zh:'第#队向谁汇报进度？'
    },
    sampleColor:{
      title:['Màu mẫu thử','Sample color','시험 샘플 색상','样品颜色'],
      fields:['sample'],
      vi:'Mẫu thử số # có màu gì?',
      en:'What color is test sample #?',
      ko:'#번 시험 샘플은 무슨 색인가요?',
      zh:'#号测试样品是什么颜色的？'
    },
    leaveCount:{
      title:['Nghỉ phép hôm qua','Yesterday’s leave','어제 휴가 인원','昨日请假人数'],
      fields:['people'],
      vi:'Hôm qua có # người nghỉ phép.',
      en:'People on leave yesterday: #.',
      ko:'어제 #명이 휴가를 냈습니다.',
      zh:'昨天有#个人请假。',
      aliases:{en:['Yesterday # people were on leave.']}
    },
    shuttle:{
      title:['Xe đưa đón trễ','Shuttle delay','통근 버스 지연','班车晚点'],
      fields:['minutes'],
      vi:'Xe đưa đón đến muộn # phút.',
      en:'Shuttle arrival delay in minutes: #.',
      ko:'통근 버스가 #분 늦게 도착했습니다.',
      zh:'班车晚到了#分钟。',
      aliases:{en:['The shuttle arrived # minutes late.']}
    },
    surplus:{
      title:['Vượt kế hoạch','Above plan','계획 초과','超出计划'],
      fields:['excess'],
      vi:'Số lượng thực tế nhiều hơn kế hoạch # chiếc.',
      en:'Actual quantity above plan, in units: #.',
      ko:'실제 수량이 계획보다 #개 많습니다.',
      zh:'实际数量比计划多#件。',
      aliases:{en:['The actual quantity exceeds the plan by # units.']}
    },
    shortage:{
      title:['Thiếu so với kế hoạch','Below plan','계획 미달','低于计划'],
      fields:['deficit'],
      vi:'Số lượng thực tế ít hơn kế hoạch # chiếc.',
      en:'Actual quantity below plan, in units: #.',
      ko:'실제 수량이 계획보다 #개 적습니다.',
      zh:'实际数量比计划少#件。'
    },
    warehouse:{
      title:['Lô hàng từ hôm qua','Stored since yesterday','어제 입고된 화물','昨日已入库'],
      fields:['warehouse'],
      vi:'Lô hàng đã ở kho # từ hôm qua.',
      en:'The shipment has been in warehouse # since yesterday.',
      ko:'화물이 어제부터 #번 창고에 있습니다.',
      zh:'这批货从昨天起就在#号仓库。'
    },
    survey:{
      title:['Vị trí đội khảo sát','Survey team location','측량팀 위치','测量队位置'],
      fields:['zone'],
      vi:'Đội khảo sát đang ở khu #.',
      en:'The survey team is in zone #.',
      ko:'측량팀은 #구역에 있습니다.',
      zh:'测量队在#区。'
    },
    inspection:{
      title:['Lô chờ kiểm tra','Batch awaiting inspection','검사 대기 로트','待检批次'],
      fields:['batch'],
      vi:'Lô số # đang chờ kiểm tra.',
      en:'Batch # is awaiting inspection.',
      ko:'#번 로트는 검사 대기 중입니다.',
      zh:'第#批货正在等待检验。'
    },
    transfer:{
      title:['Bàn giao chuyền','Line handover','라인 인계','生产线交接'],
      fields:['line','crew'],
      vi:'Chuyền số # đã bàn giao cho đội #.',
      en:'Line # has been handed over to crew #.',
      ko:'#번 라인을 #팀에 인계했습니다.',
      zh:'#号生产线已交给第#队。'
    },
    packing:{
      title:['Quy cách đóng thùng','Carton contents','상자 포장 수량','装箱数量'],
      fields:['carton','count'],
      vi:'Thùng số # chứa # sản phẩm.',
      en:'Carton # contains this many items: #.',
      ko:'#번 상자에는 제품이 #개 들어 있습니다.',
      zh:'#号箱内有#件产品。'
    },
    samples:{
      title:['Mẫu từ lô hàng','Batch samples','로트 샘플 수량','批次取样数'],
      fields:['batch','count'],
      vi:'Lô số # đã lấy # mẫu.',
      en:'Batch #, samples taken: #.',
      ko:'#번 로트에서 샘플을 #개 채취했습니다.',
      zh:'第#批货已取样#件。'
    },
    pending:{
      title:['Bản vẽ chờ duyệt','Unapproved drawing','미승인 도면','待审批图纸'],
      fields:['drawing'],
      vi:'Bản vẽ số # chưa được duyệt.',
      en:'Drawing # has not been approved.',
      ko:'#번 도면은 아직 승인되지 않았습니다.',
      zh:'#号图纸尚未获批。'
    }
  };
  const ascii=s=>s.replace(/[０-９]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xfee0));
  function clean(s){
    return ascii(s.normalize('NFC')).trim().toLowerCase().replace(/？/g,'?').replace(/[。.]$/u,'');
  }
  const expressions={};
  for(const src of languages){
    expressions[src]=[];
    for(const [key,p] of Object.entries(patterns)){
      for(const template of [p[src],...(p.aliases&&p.aliases[src]||[])]){
        const parts=clean(template).split('#').map(s=>s.replace(/[.*+?^{}()|[\]\\$]/g,'\\$&'));
        expressions[src].push([key,new RegExp('^'+parts.join('([0-9]{1,6})')+'$','u')]);
      }
    }
  }
  function render(key,lang,...numbers){
    if(!Object.prototype.hasOwnProperty.call(patterns,key)||!languages.includes(lang))return null;
    const p=patterns[key],args=numbers.slice(0,p.fields.length);
    if(args.length!==p.fields.length||!args.every(s=>typeof s==='string'&&/^[0-9]{1,6}$/.test(ascii(s))))return null;
    let i=0;
    return p[lang].replace(/#/g,()=>ascii(args[i++]));
  }
  function translate(s,src,dst){
    if(!languages.includes(src)||!languages.includes(dst)||typeof s!=='string'||s.length>420)return null;
    const value=clean(s);
    for(const [key,regex] of expressions[src]){
      const match=regex.exec(value);
      if(match)return render(key,dst,...match.slice(1));
    }
    return null;
  }
  return {patterns,fields,languages,render,translate};
})();
if(typeof module!=='undefined')module.exports=WorkCards;
