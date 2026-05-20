import os

os.environ.setdefault("VOICEWHEEL_ENGINE", "stub")


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICEWHEEL_DATA", str(tmp_path))
    from fastapi.testclient import TestClient

    from voicewheel.app import create_app

    return TestClient(create_app())


def test_speak_returns_audio_and_persists(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    r = client.post("/api/speak", json={"phrase": "hello world"})
    assert r.status_code == 200
    data = r.json()
    assert data["id"] > 0
    assert data["audio_url"].startswith("/audio/")
    assert data["description"]
    assert "gender" in data["profile"]

    audio = client.get(data["audio_url"])
    assert audio.status_code == 200
    assert audio.content[:4] == b"RIFF"


def test_rate_save_and_library_replay(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    speak = client.post("/api/speak", json={"phrase": "first"}).json()
    gen_id = speak["id"]

    assert client.post("/api/rate", json={"id": gen_id, "score": 5}).status_code == 200
    assert client.post("/api/save", json={"id": gen_id, "label": "narrator"}).status_code == 200

    lib = client.get("/api/library").json()
    assert len(lib["voices"]) == 1 and lib["voices"][0]["label"] == "narrator"

    replay = client.post("/api/replay", json={"library_id": gen_id, "phrase": "second"}).json()
    assert replay["from_library_id"] == gen_id
    assert replay["profile"] == speak["profile"]
    assert replay["id"] != gen_id


def test_rate_unknown_id_404s(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.post("/api/rate", json={"id": 9999, "score": 4}).status_code == 404


def test_adaptation_triggers_after_enough_ratings(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    last_id = None
    for _ in range(12):
        last_id = client.post("/api/speak", json={"phrase": "x"}).json()["id"]
        client.post("/api/rate", json={"id": last_id, "score": 5})
    assert client.get("/api/health").json()["rated"] >= 10
