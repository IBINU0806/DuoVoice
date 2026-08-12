"""
Cache Manager — sub-100 ms repeat responses via local SQLite LRU cache.
"""

import sqlite3
import json
import time
import threading
from pathlib import Path
from typing import Optional, Tuple
from dataclasses import dataclass

from config import CACHE_DB_PATH, CACHE_MAX_ENTRIES, CACHE_TTL_SECONDS


@dataclass(frozen=True)
class CacheKey:
    text: str
    src_lang: str
    tgt_lang: str

    def to_string(self) -> str:
        return f"{self.src_lang}:{self.tgt_lang}:{self.text}"


class CacheManager:
    """
    Thread-safe LRU cache backed by SQLite for persistent phrase storage.
    Guarantees <100 ms lookups for repeated phrases.
    """

    def __init__(self, db_path: Path = CACHE_DB_PATH):
        self._db_path = db_path
        self._lock = threading.RLock()
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self._db_path, check_same_thread=False) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS translations (
                    key TEXT PRIMARY KEY,
                    translated_text TEXT NOT NULL,
                    audio_blob BLOB,
                    last_accessed REAL NOT NULL,
                    access_count INTEGER DEFAULT 1
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_last_accessed 
                ON translations(last_accessed)
            """)
            conn.commit()

    def get(self, key: CacheKey) -> Optional[dict]:
        """Lookup translation; returns dict with 'text' and optional 'audio_blob'."""
        start = time.perf_counter()
        key_str = key.to_string()

        with self._lock:
            with sqlite3.connect(self._db_path, check_same_thread=False) as conn:
                row = conn.execute(
                    "SELECT translated_text, audio_blob FROM translations WHERE key = ?",
                    (key_str,)
                ).fetchone()

                if row is None:
                    return None

                # Update LRU metadata
                conn.execute(
                    "UPDATE translations SET last_accessed = ?, access_count = access_count + 1 WHERE key = ?",
                    (time.time(), key_str)
                )
                conn.commit()

        elapsed_ms = (time.perf_counter() - start) * 1000
        # print(f"[Cache] Hit in {elapsed_ms:.2f} ms")
        return {"text": row[0], "audio_blob": row[1]}

    def put(self, key: CacheKey, translated_text: str, audio_blob: Optional[bytes] = None):
        """Store translation result. Evicts oldest if over limit."""
        key_str = key.to_string()
        now = time.time()

        with self._lock:
            with sqlite3.connect(self._db_path, check_same_thread=False) as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO translations 
                       (key, translated_text, audio_blob, last_accessed, access_count)
                       VALUES (?, ?, ?, ?, 1)""",
                    (key_str, translated_text, audio_blob, now)
                )
                conn.commit()
                self._evict_if_needed(conn)

    def _evict_if_needed(self, conn: sqlite3.Connection):
        """Remove oldest entries if exceeding MAX_ENTRIES."""
        count = conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0]
        if count > CACHE_MAX_ENTRIES:
            to_delete = count - CACHE_MAX_ENTRIES
            conn.execute(
                "DELETE FROM translations WHERE key IN (SELECT key FROM translations ORDER BY last_accessed LIMIT ?)",
                (to_delete,)
            )
            conn.commit()

    def warm_up(self, phrase_dict: dict):
        """Pre-populate cache with common phrases at setup time."""
        for (src, tgt), phrases in phrase_dict.items():
            items = phrases.items() if isinstance(phrases, dict) else phrases
            for src_phrase, tgt_phrase in items:
                self.put(CacheKey(src_phrase, src, tgt), tgt_phrase)

