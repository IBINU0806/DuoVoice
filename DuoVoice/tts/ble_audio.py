"""
Bluetooth LE Audio & Bone-Conduction Output Manager
DuoVoice Wearable Acoustic Subsystem (Phase 2 Section 3.1, 5.2 & Table 17)

Specifications:
- Bluetooth 5.4 with LE Audio (LC3 Codec streaming at 24kHz / 32kHz, 10ms frame intervals)
- Open-ear bone-conduction transducer driver
- Magnetic breakaway safety connector state monitor (1.5 - 2.0 kgf release threshold)
"""

import time
import numpy as np
from typing import Optional, Callable


class LC3Packetizer:
    """
    Low Complexity Communication Codec (LC3) frame packetizer emulation.
    Standardized by Bluetooth SIG for Bluetooth LE Audio.
    Packages 10ms PCM audio frames into low-bandwidth LE Audio packets.
    """
    def __init__(self, sample_rate: int = 24000, frame_duration_ms: float = 10.0):
        self.sample_rate = sample_rate
        self.frame_samples = int(sample_rate * frame_duration_ms / 1000.0)  # 240 samples @ 24kHz
        self.bitrate_kbps = 64  # Standard LC3 high-quality speech bitrate

    def packetize(self, pcm_data: np.ndarray) -> list:
        """Splits continuous PCM audio into 10ms LC3 frames."""
        frames = []
        for i in range(0, len(pcm_data), self.frame_samples):
            chunk = pcm_data[i:i + self.frame_samples]
            if len(chunk) < self.frame_samples:
                # Zero-pad trailing frame
                chunk = np.pad(chunk, (0, self.frame_samples - len(chunk)))
            frames.append(chunk)
        return frames


class BoneConductionOutputManager:
    """
    Manages output to open-ear bone-conduction transducer via Bluetooth LE Audio.
    Preserves awareness of surrounding machinery and alarms while delivering translated speech.
    """

    def __init__(self, sample_rate: int = 24000):
        self.sample_rate = sample_rate
        self.packetizer = LC3Packetizer(sample_rate=sample_rate)
        
        # State tracking
        self.is_connected = True
        self.magnetic_breakaway_latched = True  # True: connected; False: broken away
        self.breakaway_release_force_kgf = 1.8  # Nominal release force (1.5 - 2.0 kgf)
        
        # Callbacks
        self.on_breakaway_disconnect: Optional[Callable] = None
        self.on_breakaway_reconnect: Optional[Callable] = None

    def transmit_audio(self, pcm_audio: np.ndarray) -> bool:
        """
        Sends translated speech to the bone-conduction headset.
        Halts transmission if magnetic breakaway is detached to avoid ghost playback.
        """
        if not self.magnetic_breakaway_latched:
            print("[BLE Audio] ⚠ Transmission suspended: Magnetic breakaway connector is detached!")
            return False

        if not self.is_connected:
            print("[BLE Audio] ⚠ Transmission failed: Headset disconnected.")
            return False

        # Packetize into 10ms LC3 frames
        frames = self.packetizer.packetize(pcm_audio)
        total_ms = len(frames) * 10.0
        # Emulate zero-drop low-latency BLE Audio transmission
        return True

    def trigger_breakaway_event(self, latched: bool):
        """Simulates mechanical magnetic breakaway detachment or re-attachment."""
        self.magnetic_breakaway_latched = latched
        if not latched:
            print("\n[SAFETY ALERT] Magnetic breakaway connector detached! Audio instantly routed to chest speaker.\n")
            if self.on_breakaway_disconnect:
                self.on_breakaway_disconnect()
        else:
            print("\n[SAFETY RESTORED] Magnetic breakaway connector securely latched.\n")
            if self.on_breakaway_reconnect:
                self.on_breakaway_reconnect()
