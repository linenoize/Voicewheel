"""Render a VoiceProfile into a Parler-TTS natural-language description."""

from __future__ import annotations

from .profile import VoiceProfile


def _bucket(value: float, *thresholds_and_labels: tuple[float, str]) -> str:
    """Pick a label for `value` from (upper_bound, label) pairs (last is fallback)."""
    for upper, label in thresholds_and_labels[:-1]:
        if value < upper:
            return label
    return thresholds_and_labels[-1][1]


def _age(v: float) -> str:
    return _bucket(v, (0.30, "young"), (0.60, "middle-aged"), (1.01, "mature"))


def _pitch(v: float) -> str:
    return _bucket(v, (0.35, "low-pitched"), (0.65, "medium-pitched"), (1.01, "high-pitched"))


def _pitch_var(v: float) -> str:
    return _bucket(v, (0.35, "monotone"), (0.65, "moderately expressive"), (1.01, "very expressive"))


def _rate(v: float) -> str:
    return _bucket(v, (0.40, "slowly"), (0.65, "at a measured pace"), (1.01, "quite fast"))


def _warmth(v: float) -> str:
    return _bucket(v, (0.40, "bright"), (0.65, "balanced"), (1.01, "warm"))


def _breathiness(v: float) -> str:
    return _bucket(v, (0.25, "dry"), (0.55, "slightly breathy"), (1.01, "breathy"))


def _articulation(v: float) -> str:
    return _bucket(v, (0.40, "slightly mumbled"), (0.70, "clear"), (1.01, "very crisp"))


def _expressiveness(v: float) -> str:
    return _bucket(v, (0.40, "flat in delivery"), (0.70, "engaged"), (1.01, "very animated"))


_ACCENT_PHRASE: dict[str, str] = {
    "neutral_american": "",
    "british": "with a British accent",
    "irish": "with an Irish accent",
    "australian": "with an Australian accent",
    "southern_us": "with a Southern American accent",
    "indian_english": "with an Indian English accent",
}

_ENV_PHRASE: dict[str, str] = {
    "studio": "recorded in a quiet studio",
    "room": "recorded in a small room with mild ambience",
    "close_mic": "recorded very close to the microphone",
}


def render(profile: VoiceProfile) -> str:
    """Compose a Parler-TTS description string from a sampled voice profile."""
    parts: list[str] = [f"A {_age(profile.age)} {profile.gender} speaker"]

    accent = _ACCENT_PHRASE.get(profile.accent, "")
    if accent:
        parts.append(accent)

    voice_clause = (
        f"speaks {_rate(profile.rate)} in a {_pitch(profile.pitch)}, "
        f"{_warmth(profile.warmth)} voice"
    )
    parts.append(voice_clause)

    parts.append(f"sounding {_expressiveness(profile.expressiveness)} and {_pitch_var(profile.pitch_variability)}")
    parts.append(f"with {_breathiness(profile.breathiness)} delivery and {_articulation(profile.articulation)} articulation")

    env = _ENV_PHRASE.get(profile.environment, "")
    if env:
        parts.append(env)

    return ", ".join(parts) + "."
