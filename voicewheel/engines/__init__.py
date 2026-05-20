"""TTS engine adapters."""

from __future__ import annotations

import os

from .base import TTSEngine


def get_engine(name: str | None = None) -> TTSEngine:
    """Resolve a TTSEngine by env or explicit name. Defaults to the stub."""
    name = (name or os.environ.get("VOICEWHEEL_ENGINE") or "stub").lower()

    if name == "stub":
        from .stub import StubEngine
        return StubEngine()
    if name == "parler":
        from .parler import ParlerEngine
        return ParlerEngine()
    if name == "qwen3":
        from .qwen3 import Qwen3Engine
        return Qwen3Engine()

    raise ValueError(f"Unknown VOICEWHEEL_ENGINE: {name!r}")
