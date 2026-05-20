import random

from voicewheel.library import ADAPT_THRESHOLD, Library
from voicewheel.profile import CONTINUOUS_SPECS, sample


def _new_lib(tmp_path):
    return Library(tmp_path / "vw.db")


def test_record_and_get_roundtrip(tmp_path):
    lib = _new_lib(tmp_path)
    rng = random.Random(7)
    profile = sample(rng=rng)
    gen_id = lib.record("hello world", profile, "a warm voice", "data/audio/1.wav")

    fetched = lib.get(gen_id)
    assert fetched is not None
    assert fetched.phrase == "hello world"
    assert fetched.description == "a warm voice"
    assert fetched.profile == profile
    assert fetched.score is None
    assert not fetched.saved_to_library


def test_rate_and_save(tmp_path):
    lib = _new_lib(tmp_path)
    rng = random.Random(7)
    gen_id = lib.record("hi", sample(rng=rng), "desc", "p.wav")

    lib.rate(gen_id, 4)
    lib.save(gen_id, label="narrator-warm")

    fetched = lib.get(gen_id)
    assert fetched.score == 4
    assert fetched.saved_to_library
    assert fetched.label == "narrator-warm"

    saved = lib.list_saved()
    assert len(saved) == 1 and saved[0].id == gen_id


def test_adapt_returns_none_when_no_positive_ratings(tmp_path):
    lib = _new_lib(tmp_path)
    rng = random.Random(0)
    for _ in range(5):
        gid = lib.record("x", sample(rng=rng), "d", "p.wav")
        lib.rate(gid, 2)   # below weighting threshold
    assert lib.adapt_base_profile() is None


def test_adapt_pulls_base_toward_high_scoring_samples(tmp_path):
    lib = _new_lib(tmp_path)
    rng = random.Random(0)

    # Seed with low-warmth samples scored low.
    for _ in range(5):
        p = sample(rng=rng)
        p.warmth = 0.30
        gid = lib.record("x", p, "d", "p.wav")
        lib.rate(gid, 2)

    # And high-warmth samples scored high.
    for _ in range(5):
        p = sample(rng=rng)
        p.warmth = 0.80
        gid = lib.record("x", p, "d", "p.wav")
        lib.rate(gid, 5)

    result = lib.adapt_base_profile()
    assert result is not None
    base, specs = result
    assert base.warmth > 0.70
    assert specs["warmth"].stddev < CONTINUOUS_SPECS["warmth"].stddev


def test_threshold_constant_is_sane():
    assert ADAPT_THRESHOLD >= 5
