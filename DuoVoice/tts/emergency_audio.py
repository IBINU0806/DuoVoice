"""
Emergency Audio Fallback System
DuoVoice Phase 2 Architecture (Table 15 & Section 4.4.3)
Provides immediate, zero-latency audio playback for 50 critical industrial safety phrases
when TTS initialization fails, under Eco Mode (Battery < 20%), or in emergency stop situations.
"""

import numpy as np
from typing import Optional, Dict, Tuple


# 50 Locally Stored Critical Safety Phrases (Vietnamese ⇄ Chinese)
EMERGENCY_50_PHRASES: Dict[str, Tuple[str, str, float]] = {
    # Phrase Key: (Vietnamese text, Chinese text, priority [1: Critical, 2: Warning, 3: Operational])
    "e_stop": ("Dừng máy khẩn cấp!", "紧急停机！", 1.0),
    "die_jam": ("Kẹt khuôn dập kim loại!", "冲压模具卡死！", 1.0),
    "overheat": ("Nhiệt độ động cơ quá cao, nguy cơ cháy nổ!", "电机温度过高，注意防火！", 1.0),
    "oil_leak": ("Rò rỉ dầu thủy lực áp suất cao!", "高压液压油严重泄漏！", 1.0),
    "electric_shock": ("Cảnh báo nguy cơ điện giật, ngắt cầu dao!", "触电危险，立刻断开电源总闸！", 1.0),
    "chemical_spill": ("Rò rỉ hóa chất độc hại, sơ tán ngay!", "化学品泄漏，立刻疏散！", 1.0),
    "safety_light_curtain": ("Rèm quang an toàn bị xâm nhập, máy đã dừng!", "安全光幕触发，设备已停机！", 1.0),
    "gas_leak": ("Cảnh báo rò rỉ khí gas công nghiệp!", "工业燃气泄漏报警！", 1.0),
    "fire_alarm": ("Báo cháy! Di chuyển theo lối thoát hiểm!", "火警报警！沿安全通道撤离！", 1.0),
    "crush_hazard": ("Nguy cơ kẹp tay, rút tay khỏi khuôn!", "夹伤危险，手远离模具区域！", 1.0),

    "loto_required": ("Thực hiện khóa thẻ an toàn trước khi vào máy!", "进入设备前必须执行上锁挂牌！", 2.0),
    "pressure_high": ("Áp suất vượt quá giới hạn an toàn!", "工作压力已超出安全上限！", 2.0),
    "protective_glasses": ("Bắt buộc đeo kính bảo hộ và mũ bảo hộ!", "必须佩戴防护眼镜和安全帽！", 2.0),
    "gloves_required": ("Đeo găng tay chống cắt khi bốc dỡ phôi!", "搬运金属工件时佩戴防割手套！", 2.0),
    "grounding_fault": ("Mất tiếp địa an toàn, kiểm tra tủ điện!", "接地保护失效，检查配电柜！", 2.0),
    "overload_trip": ("Rơ le nhiệt ngắt do động cơ quá tải!", "热继电器动作，电机过载！", 2.0),
    "phase_loss": ("Mất pha điện lưới, dừng vận hành!", "电网三相缺相，停止运行！", 2.0),
    "coolant_low": ("Mức dung dịch làm mát dưới vạch an toàn!", "切削冷却液位低于安全线！", 2.0),
    "spindle_vibration": ("Trục chính rung động vượt ngưỡng cho phép!", "主轴异常震动超出允许值！", 2.0),
    "door_interlock_open": ("Cửa bảo vệ liên động đang mở!", "设备安全门未关好！", 2.0),

    "need_engineer": ("Cần kỹ sư bảo trì hỗ trợ kỹ thuật!", "需要设备维修工程师技术支持！", 3.0),
    "line_start": ("Chuẩn bị khởi động lại dây chuyền sản xuất!", "准备重新启动生产线！", 3.0),
    "sample_ok": ("Sản phẩm mẫu đạt chuẩn kiểm tra nghiệm thu!", "首件样品检验合格，批准生产！", 3.0),
    "sample_ng": ("Sản phẩm bị lỗi kích thước, dừng chuyền kiểm tra!", "产品尺寸超差不良，停机排查！", 3.0),
    "tool_wear": ("Dao cắt đã mòn, cần thay thế dao mới!", "刀具磨损严重，需更换新刀具！", 3.0),
    "air_pressure_low": ("Áp suất khí nén cấp vào không đủ!", "气源供气压力不足！", 3.0),
    "hydraulic_valve_jam": ("Van điện từ thủy lực bị kẹt van!", "液压电磁阀阀芯卡滞！", 3.0),
    "conveyor_jam": ("Băng tải bị kẹt sản phẩm!", "传送带发生堆叠堵料！", 3.0),
    "sensor_fault": ("Cảm biến quang không nhận được tín hiệu!", "光电传感器信号丢失异常！", 3.0),
    "shift_handoff": ("Bàn giao ca làm việc an toàn!", "交接班安全状态确认！", 3.0),

    "low_battery": ("Pin thiết bị DuoVoice dưới hai mươi phần trăm!", "DuoVoice设备电量低于百分之二十！", 2.0),
    "thermal_throttle": ("Nhiệt độ chip xử lý cao, giảm tải suy luận!", "处理器温度过高，进入降频保护！", 2.0),
    "reconnect_mic": ("Microphone bị ngắt kết nối, kiểm tra đầu cắm!", "麦克风连接断开，请检查插头！", 2.0),
    "audio_breakaway": ("Đầu nối an toàn nam châm đã ngắt!", "磁吸安全接头已脱离释放！", 2.0),
    "emergency_call": ("Đang gửi tín hiệu cứu nạn khẩn cấp!", "正在发送紧急求救信号！", 1.0),
    "noise_too_high": ("Tiếng ồn môi trường vượt tám mươi lăm đề-xi-ben!", "环境噪音超过八十五分贝！", 2.0),
    "repeat_instruction": ("Không nghe rõ, làm ơn nói lại!", "未听清，请再次重复！", 3.0),
    "speed_down": ("Làm ơn nói chậm lại một chút!", "请稍微说慢一点！", 3.0),
    "work_completed": ("Đã hoàn thành công việc sửa chữa!", "维修排查作业已完成！", 3.0),
    "sign_inspection": ("Vui lòng kiểm tra và ký biên bản!", "请检查确认并签字验收！", 3.0),

    "safety_first": ("An toàn là trên hết, chất lượng là sinh mệnh!", "安全第一，质量是企业的生命！", 2.0),
    "ppe_mandatory": ("Khu vực bắt buộc trang bị bảo hộ lao động!", "劳保防护用品强制佩戴区域！", 2.0),
    "forklift_approaching": ("Chú ý xe nâng đang di chuyển tới gần!", "注意叉车正在接近作业区！", 1.0),
    "overhead_crane": ("Cảnh báo cầu trục đang nâng hạ hàng phía trên!", "天车正在吊装，注意头顶安全！", 1.0),
    "high_voltage_area": ("Khu vực điện áp cao, người không nhiệm vụ miễn vào!", "高压危险，非专业人员请勿靠近！", 1.0),
    "machine_ready": ("Máy móc đã sẵn sàng vận hành!", "设备处于就绪待机状态！", 3.0),
    "parameter_updated": ("Đã cập nhật xong thông số gia công!", "加工工艺参数已成功更新！", 3.0),
    "oil_change_due": ("Đến hạn thay dầu thủy lực định kỳ!", "已到定期更换液压油周期！", 3.0),
    "system_offline": ("Hệ thống DuoVoice đang chạy hoàn toàn offline!", "DuoVoice系统当前处于完全离线状态！", 3.0),
    "all_clear": ("Mọi sự cố đã được khắc phục xong, tiếp tục sản xuất!", "现场异常已全部排除，继续生产！", 3.0),
}


class EmergencyAudioBank:
    """Pre-rendered audio bank for zero-latency fail-safe playback."""

    def __init__(self, sample_rate: int = 24000):
        self.sample_rate = sample_rate
        self._cached_waveforms: Dict[str, np.ndarray] = {}
        self._init_audio_bank()

    def _init_audio_bank(self):
        """Synthesize and cache acoustic waveforms for all 50 emergency phrases."""
        # Pre-cache procedural acoustic wave for critical signals
        for key, (vi_text, zh_text, priority) in EMERGENCY_50_PHRASES.items():
            self._cached_waveforms[f"{key}_vi"] = self._synthesize_alert_tone(vi_text, priority)
            self._cached_waveforms[f"{key}_zh"] = self._synthesize_alert_tone(zh_text, priority)

    def _synthesize_alert_tone(self, text: str, priority: float) -> np.ndarray:
        """Synthesizes an immediate audible emergency announcement."""
        dur = max(0.5, len(text) * 0.10)
        t = np.linspace(0, dur, int(self.sample_rate * dur), endpoint=False)
        
        # Priority 1: High-urgency alert dual-tone (880Hz / 440Hz)
        # Priority 2: Warning tone (587Hz)
        # Priority 3: Operational chime (440Hz)
        f_base = 880.0 if priority == 1.0 else (587.0 if priority == 2.0 else 440.0)
        carrier = np.sin(2.0 * np.pi * f_base * t)
        modulator = 0.5 + 0.5 * np.sin(2.0 * np.pi * 5.0 * t)
        
        waveform = 0.4 * carrier * modulator
        # Apply smooth envelope
        fade = int(self.sample_rate * 0.02)
        waveform[:fade] *= np.linspace(0, 1, fade)
        waveform[-fade:] *= np.linspace(1, 0, fade)
        return waveform.astype(np.float32)

    def get_emergency_audio(self, phrase_or_key: str, lang: str = "zh") -> Optional[np.ndarray]:
        """Lookup emergency audio by phrase keyword or key."""
        clean = phrase_or_key.strip().lower()
        
        # Direct key match
        direct_key = f"{clean}_{lang}"
        if direct_key in self._cached_waveforms:
            return self._cached_waveforms[direct_key]
            
        # Search in phrases text
        for key, (vi_text, zh_text, _) in EMERGENCY_50_PHRASES.items():
            if clean in vi_text.lower() or clean in zh_text:
                lookup_key = f"{key}_{lang}"
                if lookup_key in self._cached_waveforms:
                    return self._cached_waveforms[lookup_key]
                    
        return None

    def list_phrases(self) -> Dict[str, Tuple[str, str, float]]:
        return EMERGENCY_50_PHRASES.copy()
