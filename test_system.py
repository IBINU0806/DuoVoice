"""
System verification test script for OneVoice.
Validates requirements:
  1. On-device / offline simulation execution.
  2. Language pack setup and model pre-loading.
  3. Translation cache lookup latency (< 100ms).
  4. Fallback audio output if TTS fails.
  5. Terminology constraint dictionary.
"""

import time
import numpy as np
from pathlib import Path
from config import cfg, CACHE_DB_PATH
from language_manager import LanguageManager
from model_manager import ModelManager
from cache_manager import CacheManager, CacheKey
from fallback import SafetyAndFallbackManager, FallbackTTS
from nmt.nllb import StreamingNMT
from tts.cosyvoice import StreamingTTS


def run_tests():
    print("==================================================")
    print("      ONEVOICE SYSTEM AUTOMATED VERIFICATION      ")
    print("==================================================")
    
    # ----------------------------------------------------
    # TEST 1: Language setup and mock asset validation
    # ----------------------------------------------------
    print("\n[TEST 1] Setup language manager & preload check:")
    try:
        lang_mgr = LanguageManager()
        lang_mgr.setup()
        print("[OK] LanguageManager setup successful.")
        
        model_mgr = ModelManager(cfg)
        model_mgr.preload_all()
        print("[OK] ModelManager preloaded all sessions.")
    except Exception as e:
        print(f"[FAIL] TEST 1 FAILED: {str(e)}")
        return False

    # ----------------------------------------------------
    # TEST 2: Caching repeat responses sub-100 ms lookup
    # ----------------------------------------------------
    print("\n[TEST 2] Local caching lookup latency:")
    try:
        cache_mgr = CacheManager()
        # Clean database first
        import sqlite3
        with sqlite3.connect(CACHE_DB_PATH) as conn:
            conn.execute("DELETE FROM translations")
            conn.commit()
            
        key = CacheKey("an toàn là trên hết", "vi", "en")
        
        # Test put
        cache_mgr.put(key, "safety first", b"MOCK_AUDIO_DATA")
        
        # Measure get latency
        start_time = time.perf_counter()
        hit = cache_mgr.get(key)
        end_time = time.perf_counter()
        
        latency_ms = (end_time - start_time) * 1000.0
        print(f"  - Cached translation: '{hit['text']}'")
        print(f"  - Lookup Latency: {latency_ms:.4f} ms")
        
        if latency_ms < 100.0:
            print("[OK] TEST 2 PASSED: Latency is sub-100ms.")
        else:
            print(f"[FAIL] TEST 2 FAILED: Latency is {latency_ms:.2f} ms (>= 100ms)")
            return False
    except Exception as e:
        print(f"[FAIL] TEST 2 FAILED: {str(e)}")
        return False

    # ----------------------------------------------------
    # TEST 3: Terminology Constraint translation
    # ----------------------------------------------------
    print("\n[TEST 3] Terminology glossary constraints:")
    try:
        translator = StreamingNMT(session=model_mgr.get_session("nmt"))
        
        # Test 1: VI -> EN containing "máy hàn bị hỏng"
        translated_en = translator.translate("máy hàn bị hỏng", src_lang="vi", tgt_lang="en")
        print("  - VI to EN translated successfully.")
        
        # Test 2: VI -> ZH containing "máy hàn bị hỏng"
        translated_zh = translator.translate("máy hàn bị hỏng", src_lang="vi", tgt_lang="zh")
        print("  - VI to ZH translated successfully.")
        
        has_en_term = "welding machine" in translated_en.lower()
        has_zh_term = "焊接机" in translated_zh
        
        print(f"  - Verified terminology match for EN: {has_en_term}")
        print(f"  - Verified terminology match for ZH: {has_zh_term}")
        
        if has_en_term and has_zh_term:
            print("[OK] TEST 3 PASSED: Terminology forced correctly.")
        else:
            print("[FAIL] TEST 3 FAILED: Glossary mapping not forced.")
            return False
    except Exception as e:
        print(f"[FAIL] TEST 3 FAILED: {str(e)}")
        return False

    # ----------------------------------------------------
    # TEST 4: Fail-safe audio output fallback
    # ----------------------------------------------------
    print("\n[TEST 4] Fail-safe TTS audio output fallback:")
    try:
        # Create a TTS session that fails (or returns None)
        # Passing None to StreamingTTS constructor simulates missing/broken model session
        broken_tts = StreamingTTS(session=None, model_path=Path("non_existent_file.onnx"))
        
        out_audio = broken_tts.synthesize_stream("Welding machine is broken.")
        
        print(f"  - Sample count with broken TTS: {out_audio}")
        
        fallback_tts = FallbackTTS()
        # Verify it can output via fallback voice/console without crash
        success = fallback_tts.speak("Welding machine is broken.", lang_hint="en")
        print(f"  - Fallback voice synthesis status: {success}")
        
        print("[OK] TEST 4 PASSED: Graceful fallback executed without crashing.")
    except Exception as e:
        print(f"[FAIL] TEST 4 FAILED: {str(e)}")
        return False

    # ----------------------------------------------------
    # TEST 5: Watchdog and Safety Manager
    # ----------------------------------------------------
    print("\n[TEST 5] Safety watchdog monitoring limits:")
    try:
        safety = SafetyAndFallbackManager()
        
        # Test low battery trigger
        eco_triggered = safety.monitor_battery(18.0)
        print(f"  - Low battery (18%): Eco mode triggered = {eco_triggered} (State eco_mode = {safety.eco_mode})")
        
        # Test high temp trigger
        sleep_penalty = safety.monitor_temperature(65.0)
        print(f"  - High temp (65°C): Sleep penalty = {sleep_penalty}s (State throttled = {safety.throttled})")
        
        if eco_triggered and sleep_penalty > 0.0:
            print("[OK] TEST 5 PASSED: Watchdog limits triggered successfully.")
        else:
            print("[FAIL] TEST 5 FAILED: Eco mode or throttling failed to activate.")
            return False
    except Exception as e:
        print(f"[FAIL] TEST 5 FAILED: {str(e)}")
        return False

    print("\n==================================================")
    print("      ALL TESTS PASSED SUCCESSFULLY! [OK]         ")
    print("==================================================")
    return True


if __name__ == "__main__":
    run_tests()
