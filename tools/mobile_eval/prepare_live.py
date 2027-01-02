"""Create the six Whisper language allowlists, sharing a single set of weights."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import onnx

base = Path(__file__).resolve().parents[2] / ".local/g1"
source = base / "sherpa-onnx-whisper-base"
out = base / "live-pairs"
out.mkdir(exist_ok=True)
for name, digest in {
    "base-encoder.int8.onnx": "0b8fb1304b6109976038efff5ace81720e00386f3ff6b54ee8c75291ca0a1e11",
    "base-decoder.int8.onnx": "9759d217388a01b3a4c7c15533201067b48ae819c4daafc8624e64b9409dc02d",
    "base-tokens.txt": "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126",
    "sherpa.aar": "e3905b1258b577d8d374db798618602ceaaff5805cbf9b356ab25267cd98144d",
}.items():
    if sha256(((base if name=="sherpa.aar" else source)/name).read_bytes()).hexdigest()!=digest:
        raise ValueError("Different speech dependency: "+name)

raw = (source / "base-encoder.int8.onnx").read_bytes()
model = onnx.load_from_string(raw)
meta = {p.key:p for p in model.metadata_props}
tokens = meta["all_language_tokens"]
codes = meta["all_language_codes"]
ids = dict(zip(codes.value.split(","),tokens.value.split(",")))
# The model metadata is at the end of this exact, pinned encoder.
boundary = len(raw)-4096
for pair in combinations(("en","ko","vi","zh"),2):
    codes.value = ",".join(pair)
    tokens.value = ",".join(ids[k] for k in pair)
    encoded = model.SerializeToString()
    if encoded[:boundary]!=raw[:boundary]:
        raise ValueError("Weight bytes changed during serialization")
    (out/("".join(pair)+".meta")).write_bytes(encoded[boundary:])
print("Prepared six bilingual Whisper configurations")
