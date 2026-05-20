"""Voice parameter manifold: sampling, correlations, clamping."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field, fields
from typing import Any


ACCENTS: tuple[str, ...] = (
    "neutral_american",
    "british",
    "irish",
    "australian",
    "southern_us",
    "indian_english",
)
ACCENT_WEIGHTS: tuple[float, ...] = (5, 3, 1, 1, 1, 1)

ENVIRONMENTS: tuple[str, ...] = ("studio", "room", "close_mic")
ENVIRONMENT_WEIGHTS: tuple[float, ...] = (6, 2, 1)


@dataclass
class ParamSpec:
    base: float
    stddev: float
    lo: float
    hi: float


# Continuous parameters and their default Gaussian specs. Order matters for
# stable serialization.
CONTINUOUS_SPECS: dict[str, ParamSpec] = {
    "age":               ParamSpec(0.40, 0.15, 0.15, 0.85),
    "pitch":             ParamSpec(0.50, 0.15, 0.20, 0.80),
    "pitch_variability": ParamSpec(0.50, 0.15, 0.20, 0.85),
    "rate":              ParamSpec(0.50, 0.12, 0.25, 0.80),
    "warmth":            ParamSpec(0.55, 0.15, 0.25, 0.85),
    "breathiness":       ParamSpec(0.35, 0.15, 0.10, 0.70),
    "articulation":      ParamSpec(0.60, 0.12, 0.30, 0.85),
    "expressiveness":    ParamSpec(0.55, 0.15, 0.25, 0.85),
}


@dataclass
class VoiceProfile:
    gender: str = "female"          # "male" | "female"
    age: float = 0.40
    pitch: float = 0.50
    pitch_variability: float = 0.50
    rate: float = 0.50
    warmth: float = 0.55
    breathiness: float = 0.35
    articulation: float = 0.60
    expressiveness: float = 0.55
    accent: str = "neutral_american"
    environment: str = "studio"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VoiceProfile":
        valid = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in valid})


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _weighted_choice(rng: random.Random, options: tuple[str, ...], weights: tuple[float, ...]) -> str:
    return rng.choices(options, weights=weights, k=1)[0]


def sample(
    base: VoiceProfile | None = None,
    specs: dict[str, ParamSpec] | None = None,
    rng: random.Random | None = None,
) -> VoiceProfile:
    """Draw a fresh voice profile from a Gaussian around `base` using `specs`.

    `base` supplies the center for continuous params and the default accent /
    environment / gender weights for discrete ones. `specs` overrides per-param
    base/stddev/clamps (used by the adaptation loop to tighten the manifold).
    """
    rng = rng or random.Random()
    base = base or VoiceProfile()
    specs = specs or CONTINUOUS_SPECS

    sampled = VoiceProfile(
        gender=rng.choice(("male", "female")),
        accent=_weighted_choice(rng, ACCENTS, ACCENT_WEIGHTS),
        environment=_weighted_choice(rng, ENVIRONMENTS, ENVIRONMENT_WEIGHTS),
    )
    for name, spec in specs.items():
        center = getattr(base, name, spec.base)
        raw = rng.gauss(center, spec.stddev)
        setattr(sampled, name, _clamp(raw, spec.lo, spec.hi))

    return apply_correlations(sampled, specs)


def apply_correlations(p: VoiceProfile, specs: dict[str, ParamSpec] | None = None) -> VoiceProfile:
    """Nudge correlated parameters so the sample stays psychoacoustically coherent."""
    specs = specs or CONTINUOUS_SPECS

    if p.rate < 0.40:
        p.warmth += 0.08
        p.breathiness += 0.05
    if p.pitch > 0.65:
        p.warmth -= 0.08
    if p.expressiveness > 0.70:
        p.pitch_variability += 0.10

    for name, spec in specs.items():
        setattr(p, name, _clamp(getattr(p, name), spec.lo, spec.hi))
    return p
