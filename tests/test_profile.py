import random

from voicewheel.profile import (
    ACCENTS,
    CONTINUOUS_SPECS,
    ENVIRONMENTS,
    VoiceProfile,
    apply_correlations,
    sample,
)


def test_sample_stays_within_clamps_over_many_draws():
    rng = random.Random(0)
    for _ in range(1000):
        p = sample(rng=rng)
        for name, spec in CONTINUOUS_SPECS.items():
            value = getattr(p, name)
            assert spec.lo <= value <= spec.hi, f"{name}={value} outside [{spec.lo}, {spec.hi}]"
        assert p.gender in ("male", "female")
        assert p.accent in ACCENTS
        assert p.environment in ENVIRONMENTS


def test_correlation_slow_rate_warms_and_breathes():
    p = VoiceProfile(rate=0.30, warmth=0.50, breathiness=0.30)
    apply_correlations(p)
    assert p.warmth > 0.50
    assert p.breathiness > 0.30


def test_correlation_high_pitch_dims_warmth():
    p = VoiceProfile(pitch=0.75, warmth=0.60)
    apply_correlations(p)
    assert p.warmth < 0.60


def test_correlation_high_expressiveness_lifts_variability():
    p = VoiceProfile(expressiveness=0.80, pitch_variability=0.50)
    apply_correlations(p)
    assert p.pitch_variability > 0.50


def test_correlations_respect_clamps():
    p = VoiceProfile(rate=0.25, warmth=0.85, breathiness=0.70)
    apply_correlations(p)
    assert p.warmth <= CONTINUOUS_SPECS["warmth"].hi
    assert p.breathiness <= CONTINUOUS_SPECS["breathiness"].hi


def test_to_from_dict_roundtrip():
    rng = random.Random(42)
    original = sample(rng=rng)
    restored = VoiceProfile.from_dict(original.to_dict())
    assert restored == original
