"""Stub engine — emits a short sine wave. Lets the whole loop run without a model."""

from __future__ import annotations

import hashlib
import io
import math
import struct
import wave

from .base import SynthesisResult, TTSEngine


SAMPLE_RATE = 22050
DURATION_S = 1.0


class StubEngine(TTSEngine):
    name = "stub"

    def synthesize(self, phrase: str, description: str) -> SynthesisResult:
        # Pitch is a hash of the description so different descriptions sound different.
        digest = hashlib.sha256(description.encode("utf-8")).digest()
        freq = 180.0 + (digest[0] / 255.0) * 320.0   # 180..500 Hz

        n_samples = int(SAMPLE_RATE * DURATION_S)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            for i in range(n_samples):
                # Linear fade-in/out so it doesn't click.
                envelope = min(1.0, i / 1000, (n_samples - i) / 1000)
                value = envelope * 0.4 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)
                wav.writeframesraw(struct.pack("<h", int(value * 32767)))

        return SynthesisResult(audio=buf.getvalue(), sample_rate=SAMPLE_RATE)
