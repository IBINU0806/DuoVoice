#!/usr/bin/env python3
"""Quick verification of the anti-hallucination word-repetition filter."""
import sys
sys.path.insert(0, r"D:\IBINU\OneVoice")

from asr.phowhisper import AntiHallucinationFilter

f = AntiHallucinationFilter()

# 1. The exact hallucination from the user's log (should be REJECTED)
hallucination = "Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào. Xin chào."
r1 = f.validate(hallucination)
print(f"[1] 'Xin chào x21' -> {r1!r}  {'PASS (rejected)' if r1 is None else 'FAIL (leaked)'}")

# 2. Legitimate single greeting (should PASS)
r2 = f.validate("Xin chào")
print(f"[2] 'Xin chào' (single) -> {r2!r}  {'PASS (kept)' if r2 else 'FAIL (dropped)'}")

# 3. Legitimate Vietnamese sentence (should PASS)
r3 = f.validate("Cảm ơn các bạn đã theo dõi và hẹn gặp lại")
print(f"[3] normal sentence -> {r3!r}  {'PASS (kept)' if r3 else 'FAIL (dropped)'}")

# 4. Another normal sentence (should PASS)
r4 = f.validate("Hôm nay thời tiết rất đẹp và tôi muốn đi dạo công viên")
print(f"[4] normal sentence -> {r4!r}  {'PASS (kept)' if r4 else 'FAIL (dropped)'}")

# 5. Two-word greeting repeated a few times (should be REJECTED)
r5 = f.validate("Xin chào Xin chào Xin chào Xin chào Xin chào")
print(f"[5] 'Xin chào x5' -> {r5!r}  {'PASS (rejected)' if r5 is None else 'FAIL (leaked)'}")

# 6. Empty-ish / short noise (should PASS via min-length drop, not crash)
r6 = f.validate("hmm")
print(f"[6] 'hmm' -> {r6!r}  (short — expect None from min-length, no crash)")

print("\nAll checks exercised without exception.")
