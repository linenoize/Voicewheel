"""Qwen3-TTS adapter — stub. Fill in if Parler's ceiling isn't high enough.

Qwen3-TTS supports free-form natural-language voice design, so the existing
description string from voicewheel.description.render() should map directly
into its prompt. Wire up with the same TTSEngine.synthesize contract.
"""

from __future__ import annotations

from .base import SynthesisResult, TTSEngine


class Qwen3Engine(TTSEngine):
    name = "qwen3"

    def synthesize(self, phrase: str, description: str) -> SynthesisResult:
        raise NotImplementedError(
            "Qwen3 adapter not implemented yet — see voicewheel/engines/qwen3.py docstring."
        )
