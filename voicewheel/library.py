"""SQLite-backed generation log + voice library + adaptation rule."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .profile import CONTINUOUS_SPECS, ParamSpec, VoiceProfile

SCHEMA = """
CREATE TABLE IF NOT EXISTS generations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  phrase TEXT NOT NULL,
  profile_json TEXT NOT NULL,
  description TEXT NOT NULL,
  audio_path TEXT NOT NULL,
  score INTEGER,
  saved_to_library INTEGER NOT NULL DEFAULT 0,
  label TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS gen_saved_idx ON generations (saved_to_library);
CREATE INDEX IF NOT EXISTS gen_score_idx ON generations (score);
"""

ADAPT_THRESHOLD = 10
STDDEV_SHRINK = 0.75
STDDEV_FLOOR_RATIO = 0.30


@dataclass
class GenerationRow:
    id: int
    phrase: str
    profile: VoiceProfile
    description: str
    audio_path: str
    score: int | None
    saved_to_library: bool
    label: str | None
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "phrase": self.phrase,
            "profile": self.profile.to_dict(),
            "description": self.description,
            "audio_path": self.audio_path,
            "score": self.score,
            "saved_to_library": self.saved_to_library,
            "label": self.label,
            "created_at": self.created_at,
        }


class Library:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def record(self, phrase: str, profile: VoiceProfile, description: str, audio_path: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO generations(phrase, profile_json, description, audio_path, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (phrase, profile.to_json(), description, audio_path, datetime.now(timezone.utc).isoformat()),
            )
            return cur.lastrowid

    def rate(self, gen_id: int, score: int) -> None:
        if not 1 <= score <= 5:
            raise ValueError("score must be 1..5")
        with self._connect() as conn:
            conn.execute("UPDATE generations SET score = ? WHERE id = ?", (score, gen_id))

    def save(self, gen_id: int, label: str | None = None) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE generations SET saved_to_library = 1, label = COALESCE(?, label) WHERE id = ?",
                (label, gen_id),
            )

    def get(self, gen_id: int) -> GenerationRow | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM generations WHERE id = ?", (gen_id,)).fetchone()
        return _row_to_generation(row) if row else None

    def list_saved(self) -> list[GenerationRow]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM generations WHERE saved_to_library = 1 ORDER BY created_at DESC"
            ).fetchall()
        return [_row_to_generation(r) for r in rows]

    def rated_count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM generations WHERE score IS NOT NULL").fetchone()[0]

    def adapt_base_profile(self) -> tuple[VoiceProfile, dict[str, ParamSpec]] | None:
        """Re-fit base + stddevs from rated samples. Returns (base, specs) or None."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT profile_json, score FROM generations WHERE score IS NOT NULL"
            ).fetchall()

        weighted: list[tuple[dict, float]] = []
        for row in rows:
            weight = max(0.0, float(row["score"]) - 3.0)
            if weight > 0:
                weighted.append((json.loads(row["profile_json"]), weight))

        if not weighted:
            return None

        total_weight = sum(w for _, w in weighted)
        base = VoiceProfile()
        new_specs: dict[str, ParamSpec] = {}
        for name, original in CONTINUOUS_SPECS.items():
            mean = sum(p.get(name, original.base) * w for p, w in weighted) / total_weight
            mean = max(original.lo, min(original.hi, mean))
            setattr(base, name, mean)
            new_specs[name] = ParamSpec(
                base=mean,
                stddev=max(original.stddev * STDDEV_FLOOR_RATIO, original.stddev * STDDEV_SHRINK),
                lo=original.lo,
                hi=original.hi,
            )
        return base, new_specs


def _row_to_generation(row: sqlite3.Row) -> GenerationRow:
    return GenerationRow(
        id=row["id"],
        phrase=row["phrase"],
        profile=VoiceProfile.from_dict(json.loads(row["profile_json"])),
        description=row["description"],
        audio_path=row["audio_path"],
        score=row["score"],
        saved_to_library=bool(row["saved_to_library"]),
        label=row["label"],
        created_at=row["created_at"],
    )
