from voicewheel.description import render
from voicewheel.profile import VoiceProfile


def test_render_includes_core_descriptors():
    p = VoiceProfile(
        gender="female",
        age=0.25,
        pitch=0.75,
        pitch_variability=0.55,
        rate=0.30,
        warmth=0.30,
        breathiness=0.20,
        articulation=0.80,
        expressiveness=0.80,
        accent="british",
        environment="studio",
    )
    out = render(p)
    assert "young female" in out
    assert "British accent" in out
    assert "high-pitched" in out
    assert "bright" in out
    assert "slowly" in out
    assert "very animated" in out
    assert "studio" in out
    assert out.endswith(".")


def test_render_omits_neutral_accent_phrase():
    p = VoiceProfile(accent="neutral_american")
    out = render(p)
    assert "accent" not in out


def test_render_is_deterministic():
    p = VoiceProfile()
    assert render(p) == render(p)
