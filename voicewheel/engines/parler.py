"""Parler-TTS adapter. Lazy-loads the model on first synthesis call."""

from __future__ import annotations

import io
import os
import wave

from .base import SynthesisResult, TTSEngine


DEFAULT_MODEL = "parler-tts/parler-tts-large-v1"


class ParlerEngine(TTSEngine):
    """Runs Parler-TTS locally. Heavy import — keep this file lazy-only."""

    name = "parler"

    def __init__(self, model_id: str | None = None):
        self.model_id = model_id or os.environ.get("VOICEWHEEL_PARLER_MODEL", DEFAULT_MODEL)
        self._model = None
        self._tokenizer = None
        self._device = None
        self._sample_rate = None

    def _load(self) -> None:
        if self._model is not None:
            return

        import torch
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer

        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self._device == "cuda" else torch.float32

        self._model = ParlerTTSForConditionalGeneration.from_pretrained(
            self.model_id, torch_dtype=dtype
        ).to(self._device)
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        self._sample_rate = self._model.config.sampling_rate

    def synthesize(self, phrase: str, description: str) -> SynthesisResult:
        self._load()

        import torch

        description_ids = self._tokenizer(description, return_tensors="pt").input_ids.to(self._device)
        prompt_ids = self._tokenizer(phrase, return_tensors="pt").input_ids.to(self._device)

        with torch.inference_mode():
            generation = self._model.generate(
                input_ids=description_ids, prompt_input_ids=prompt_ids
            )
        audio_arr = generation.cpu().to(torch.float32).numpy().squeeze()

        # Encode as 16-bit PCM WAV in-memory.
        import numpy as np

        pcm = np.clip(audio_arr, -1.0, 1.0)
        pcm = (pcm * 32767.0).astype(np.int16)

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(self._sample_rate)
            wav.writeframes(pcm.tobytes())

        return SynthesisResult(audio=buf.getvalue(), sample_rate=self._sample_rate)
