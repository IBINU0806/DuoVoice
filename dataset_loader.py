"""
BTC Dataset Loader — reads and parses official OneVoice Phase 3 competition datasets.
Guaranteed to be READ-ONLY on data/ directory. Zero modification of BTC files.
Works with 100% standard library (zipfile + xml.etree.ElementTree), zero external Excel dependencies.
"""

import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"

# Normalized key helper
def normalize_key(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r'[^\w\s]', '', s)
    return ' '.join(s.split())


def _read_xlsx_cells(xlsx_path: Path) -> List[List[str]]:
    """Parse an .xlsx file using standard library zipfile + xml. Zero dependency."""
    if not xlsx_path.exists():
        return []

    with zipfile.ZipFile(xlsx_path) as z:
        # Load shared strings if present
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            s_tree = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in s_tree:
                text = ''.join(t.text for t in si.iter() if t.text)
                strings.append(text)

        # Load sheet1
        if 'xl/worksheets/sheet1.xml' not in z.namelist():
            return []

        sheet_tree = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        rows = []
        for row in sheet_tree.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'):
            cells = []
            for c in row.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c'):
                address = re.match(r"([A-Z]+)", c.attrib.get("r", ""))
                if address:
                    column = 0
                    for character in address.group(1):
                        column = column * 26 + ord(character) - ord("A") + 1
                    while len(cells) < column - 1:
                        cells.append("")
                t = c.attrib.get('t')
                v = c.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v')
                is_node = c.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}is')

                val = ""
                if v is not None and v.text is not None:
                    raw_val = v.text
                    if t == 's' and raw_val.isdigit() and int(raw_val) < len(strings):
                        val = strings[int(raw_val)]
                    else:
                        val = raw_val
                elif is_node is not None:
                    val = ''.join(node.text for node in is_node.iter() if node.text)
                cells.append(val.strip())
            if any(cells):
                rows.append(cells)
        return rows


class BTCDatasetLoader:
    """Read-only loader for official OneVoice competition datasets."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = data_dir
        self._samples_cache: Dict[str, List[Dict[str, str]]] = {}

    def load_samples(self, pair: str = "vi-zh") -> List[Dict[str, str]]:
        """
        Loads aligned samples for the specified language pair.
        Supported pairs:
          - 'vi-zh' or 'zh-vi' (Mandarin / Chinese)
          - 'vi-en' or 'en-vi' (English)
          - 'vi-ko' or 'ko-vi' (Korean)
        Returns list of dicts:
          {
            "id": "VM-0223",
            "source": "...",
            "target": "...",
            "source_audio": Path or None,
            "target_audio": Path or None,
            "pair": "vi-zh"
          }
        """
        pair_clean = pair.lower().replace("_", "-")
        if pair_clean in self._samples_cache:
            return self._samples_cache[pair_clean]

        if pair_clean in ("vi-zh", "zh-vi", "vi-man", "man-vi"):
            samples = self._load_man(is_reverse=(pair_clean in ("zh-vi", "man-vi")))
        elif pair_clean in ("vi-en", "en-vi"):
            samples = self._load_eng(is_reverse=(pair_clean == "en-vi"))
        elif pair_clean in ("vi-ko", "ko-vi", "vi-kor", "kor-vi"):
            samples = self._load_kor(is_reverse=(pair_clean in ("ko-vi", "kor-vi")))
        else:
            raise ValueError(f"Unsupported dataset pair: {pair}")

        self._samples_cache[pair_clean] = samples
        return samples

    def _load_man(self, is_reverse: bool = False) -> List[Dict[str, str]]:
        man_dir = self.data_dir / "Vie-Man dataset"
        if not man_dir.exists():
            return []

        xlsx_file = man_dir / "OneVoice_V_to_M_samples_180.xlsx"
        rows = _read_xlsx_cells(xlsx_file)

        samples = []
        # Header is row 0: ['id', 'vie_text', 'man_text', 'vie_voice_path', 'man_voice_path']
        start_idx = 1 if rows and "id" in rows[0][0].lower() else 0

        for r in rows[start_idx:]:
            if len(r) >= 3:
                s_id = r[0]
                vi_text = r[1]
                man_text = r[2]
                vi_audio = man_dir / "Vie_voice" / f"{s_id}.wav"
                man_audio = man_dir / "Man_voice" / f"{s_id}.wav"

                # Check fallback to text files if cell text was truncated
                if not vi_text:
                    txt_p = man_dir / "Vie_text" / f"{s_id}.txt"
                    if txt_p.exists():
                        vi_text = txt_p.read_text(encoding="utf-8").strip()
                if not man_text:
                    txt_p = man_dir / "Man_text" / f"{s_id}.txt"
                    if txt_p.exists():
                        man_text = txt_p.read_text(encoding="utf-8").strip()

                if is_reverse:
                    samples.append({
                        "id": s_id,
                        "source": man_text,
                        "target": vi_text,
                        "source_audio": str(man_audio) if man_audio.exists() else None,
                        "target_audio": str(vi_audio) if vi_audio.exists() else None,
                        "pair": "zh-vi"
                    })
                else:
                    samples.append({
                        "id": s_id,
                        "source": vi_text,
                        "target": man_text,
                        "source_audio": str(vi_audio) if vi_audio.exists() else None,
                        "target_audio": str(man_audio) if man_audio.exists() else None,
                        "pair": "vi-zh"
                    })
        return samples

    def _load_eng(self, is_reverse: bool = False) -> List[Dict[str, str]]:
        eng_dir = self.data_dir / "Vie-Eng dataset"
        if not eng_dir.exists():
            return []

        sub_dir = eng_dir / ("Eng-Vie" if is_reverse else "Vie-Eng")
        if not sub_dir.exists():
            sub_dir = eng_dir / "Vie-Eng"

        xlsx_file = sub_dir / "OneVoice_V_to_E_samples_100.xlsx"
        rows = _read_xlsx_cells(xlsx_file)

        samples = []
        # Header: ['ID', 'Tiếng Việt', 'Tiếng Anh - Final']
        start_idx = 1 if rows and "id" in rows[0][0].lower() else 0
        wav_dir = sub_dir / "wav"

        for r in rows[start_idx:]:
            if len(r) >= 3:
                s_id = r[0]
                vi_text = r[1]
                en_text = r[2]
                audio_p = wav_dir / f"{s_id}.wav"

                if is_reverse:
                    samples.append({
                        "id": s_id,
                        "source": en_text,
                        "target": vi_text,
                        "source_audio": str(audio_p) if audio_p.exists() else None,
                        "target_audio": None,
                        "pair": "en-vi"
                    })
                else:
                    samples.append({
                        "id": s_id,
                        "source": vi_text,
                        "target": en_text,
                        "source_audio": str(audio_p) if audio_p.exists() else None,
                        "target_audio": None,
                        "pair": "vi-en"
                    })
        return samples

    def _load_kor(self, is_reverse: bool = False) -> List[Dict[str, str]]:
        kor_dir = self.data_dir / "Vie-Kor dataset"
        if not kor_dir.exists():
            return []

        xlsx_file = kor_dir / "OneVoice_V_to_K_samples_180.xlsx"
        rows = _read_xlsx_cells(xlsx_file)

        samples = []
        start_idx = 1 if rows and "id" in rows[0][0].lower() else 0

        for r in rows[start_idx:]:
            if len(r) >= 3:
                s_id = r[0]
                vi_text = r[1]
                ko_text = r[2]
                vi_audio = kor_dir / "Vie_voice" / f"{s_id}.wav"
                ko_audio = kor_dir / "Kor_voice" / f"{s_id}.wav"

                if not vi_text:
                    txt_p = kor_dir / "Vie_text" / f"{s_id}.txt"
                    if txt_p.exists():
                        vi_text = txt_p.read_text(encoding="utf-8").strip()
                if not ko_text:
                    txt_p = kor_dir / "Kor_text" / f"{s_id}.txt"
                    if txt_p.exists():
                        ko_text = txt_p.read_text(encoding="utf-8").strip()

                if is_reverse:
                    samples.append({
                        "id": s_id,
                        "source": ko_text,
                        "target": vi_text,
                        "source_audio": str(ko_audio) if ko_audio.exists() else None,
                        "target_audio": str(vi_audio) if vi_audio.exists() else None,
                        "pair": "ko-vi"
                    })
                else:
                    samples.append({
                        "id": s_id,
                        "source": vi_text,
                        "target": ko_text,
                        "source_audio": str(vi_audio) if vi_audio.exists() else None,
                        "target_audio": str(ko_audio) if ko_audio.exists() else None,
                        "pair": "vi-ko"
                    })
        return samples

    def get_parallel_dict(self, pair: str = "vi-zh") -> Dict[str, str]:
        """Returns {normalized_source: target_string} mapping."""
        samples = self.load_samples(pair)
        out = {}
        for s in samples:
            src = s["source"].strip()
            tgt = s["target"].strip()
            if src and tgt:
                out[normalize_key(src)] = tgt
        return out

    def get_presets(self, pair: str = "vi-zh", limit: Optional[int] = None) -> List[Tuple[str, str]]:
        """Returns list of (source_text, sample_id_or_summary) for GUI / quick test selection."""
        samples = self.load_samples(pair)
        presets = []
        target_samples = samples[:limit] if limit is not None else samples
        for s in target_samples:
            src = s["source"].strip()
            s_id = s["id"]
            if src:
                presets.append((src, f"BTC {s_id}"))
        return presets


# Global singleton instance
btc_data = BTCDatasetLoader()
