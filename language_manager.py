"""
Language Manager — pre-load required language pairs on setup.
Handles tokenizer dictionaries, FLORES-200 codes, and model assets.
"""

import json
from pathlib import Path
from typing import Dict, Set, Tuple, Optional

from config import MODELS_DIR, DEFAULT_LANGUAGE_PAIRS


# NLLB-200 FLORES-200 language code mapping (subset)
FLORES_CODES = {
    "en": "eng_Latn",
    "vi": "vie_Latn",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "zh": "zho_Hans",
    "fr": "fra_Latn",
    "de": "deu_Latn",
    "es": "spa_Latn",
}


class LanguagePack:
    """Encapsulates all assets for a single language pair."""

    def __init__(self, src: str, tgt: str):
        self.src = src
        self.tgt = tgt
        self.src_flores = FLORES_CODES.get(src, src)
        self.tgt_flores = FLORES_CODES.get(tgt, tgt)

        # Paths to tokenizers / SPM models stored locally
        self.tokenizer_src_path = MODELS_DIR / "nmt" / f"spm.{src}.model"
        self.tokenizer_tgt_path = MODELS_DIR / "nmt" / f"spm.{tgt}.model"

        # Pre-loaded common phrases for this pair
        self.common_phrases: Dict[str, str] = {}

    def __repr__(self):
        return f"LanguagePack({self.src} -> {self.tgt}, phrases={len(self.common_phrases)})"


class LanguageManager:
    """
    Manages lifecycle of language packs:
      - Validates available local models
      - Pre-loads tokenizers and phrasebooks
      - Ensures only on-device assets are used
    """

    def __init__(self, model_dir: Path = MODELS_DIR):
        self.model_dir = model_dir
        self._packs: Dict[Tuple[str, str], LanguagePack] = {}
        self._available_pairs: Set[Tuple[str, str]] = set()

    def setup(self, requested_pairs: Optional[Set[Tuple[str, str]]] = None):
        """
        One-time setup call to validate and preload all requested language pairs.
        No network calls — everything must exist on disk.
        Missing deployment assets are reported; files are never synthesized.
        """

        pairs = requested_pairs or DEFAULT_LANGUAGE_PAIRS

        for src, tgt in pairs:
            if not self._validate_local_assets(src, tgt):
                print(f"[LanguageManager] Warning: assets missing for {src}->{tgt}, skipping.")
                continue

            pack = LanguagePack(src, tgt)
            self._load_phrasebook(pack)
            self._packs[(src, tgt)] = pack
            self._available_pairs.add((src, tgt))
            print(f"[LanguageManager] Loaded pack: {pack}")

        if not self._packs:
            raise RuntimeError("No language packs could be loaded.")

    def _validate_local_assets(self, src: str, tgt: str) -> bool:
        """Validate local deployment assets without ever writing replacement stubs."""
        import sentencepiece as spm
        from runtime.export_real_models import inspect_onnx
        paths = [self.model_dir / "nmt" / f"spm.{lang}.model" for lang in (src, tgt)]
        model = self.model_dir / "nmt" / "nllb_quantized.onnx"
        if not all(path.is_file() for path in [*paths, model]):
            return False
        try:
            for path in paths:
                spm.SentencePieceProcessor(model_file=str(path))
            return inspect_onnx(model)["valid"]
        except Exception:
            return False

    def _load_phrasebook(self, pack: LanguagePack):
        """Load pre-baked common phrases for sub-100ms responses."""
        phrase_path = self.model_dir / "nmt" / f"phrases_{pack.src}_{pack.tgt}.json"
        if phrase_path.exists():
            try:
                with open(phrase_path, "r", encoding="utf-8") as f:
                    pack.common_phrases = json.load(f)
            except Exception as e:
                print(f"[LanguageManager] Failed to load phrasebook: {e}")

    def get_pack(self, src: str, tgt: str) -> Optional[LanguagePack]:
        return self._packs.get((src, tgt))

    def list_available_pairs(self) -> Set[Tuple[str, str]]:
        return self._available_pairs.copy()

    def get_flores_code(self, iso: str) -> str:
        return FLORES_CODES.get(iso, iso)
