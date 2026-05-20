# Voicewheel

A "voice color wheel": give it a phrase, it speaks the phrase in a randomly generated but coherent human voice. Every utterance is distinct, every one belongs to the same harmonious family — no preset voices, no obvious synth artifacts. Rate what you like; the wheel tightens around what sounds good. Save voices you love to a library and replay them with new phrases.

## How it works

Voice is modeled as a vector of parameters (`pitch`, `rate`, `warmth`, `breathiness`, `articulation`, `expressiveness`, `accent`, …). Each parameter has a base value, a Gaussian sample range, and clamps. A correlation pass keeps related parameters moving together (slow speech gets warmer and breathier; high pitch gets brighter). The resulting profile is rendered into a natural-language description and handed to [Parler-TTS Large v1](https://github.com/huggingface/parler-tts), which produces speech matching the description — with some natural drift between calls. That drift is the manifold.

## Quick start (dev container, no GPU)

```bash
pip install -e ".[dev]"
VOICEWHEEL_ENGINE=stub python -m voicewheel.app
# open http://localhost:8000
```

The stub engine writes 1-second sine waves. It exists so the whole loop (UI, storage, scoring, adaptation) can be exercised without a model download or a GPU.

## Real synthesis (GPU box)

```bash
pip install -e ".[dev,parler]"
VOICEWHEEL_ENGINE=parler python -m voicewheel.app
```

First call downloads Parler-TTS Large (~9 GB). Subsequent calls run in a few seconds on a modern GPU. Set `VOICEWHEEL_PARLER_MODEL=parler-tts/parler-tts-mini-v1` to use the smaller model if VRAM is tight.

## API

- `POST /api/speak {phrase}` → samples a fresh voice, returns `{id, audio_url, description, profile}`
- `POST /api/rate {id, score}` → 1–5 star rating; ≥10 ratings retunes the base profile
- `POST /api/save {id, label}` → marks the voice as a library entry
- `GET  /api/library` → list saved voices
- `POST /api/replay {library_id, phrase}` → re-synthesize a saved voice with new text

## Tests

```bash
pytest
```

Unit tests cover parameter sampling, correlation rules, description rendering, and library CRUD. The web app is exercised end-to-end against the stub engine via `httpx`.
