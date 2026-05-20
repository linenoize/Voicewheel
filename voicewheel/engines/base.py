"""TTSEngine ABC. Engines synthesize a phrase given a voice description."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SynthesisResult:
    audio: bytes        # WAV-encoded PCM
    sample_rate: int


class TTSEngine(ABC):
    name: str = "abstract"

    @abstractmethod
    def synthesize(self, phrase: str, description: str) -> SynthesisResult:
        """Render `phrase` in a voice matching `description`."""
