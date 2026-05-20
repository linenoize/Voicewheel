"""FastAPI app: speak / rate / save / library / replay endpoints + static UI."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .description import render
from .engines import get_engine
from .library import Library
from .profile import CONTINUOUS_SPECS, ParamSpec, VoiceProfile, sample


DATA_DIR = Path(os.environ.get("VOICEWHEEL_DATA", "data"))
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = DATA_DIR / "voicewheel.db"
STATIC_DIR = Path(__file__).parent / "static"


class SpeakRequest(BaseModel):
    phrase: str = Field(min_length=1, max_length=1000)


class RateRequest(BaseModel):
    id: int
    score: int = Field(ge=1, le=5)


class SaveRequest(BaseModel):
    id: int
    label: str | None = None


class ReplayRequest(BaseModel):
    library_id: int
    phrase: str = Field(min_length=1, max_length=1000)


class AppState:
    """Holds the live engine, library, and adaptive base/specs."""

    def __init__(self) -> None:
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        self.engine = get_engine()
        self.library = Library(DB_PATH)
        self.base: VoiceProfile = VoiceProfile()
        self.specs: dict[str, ParamSpec] = dict(CONTINUOUS_SPECS)

    def maybe_adapt(self) -> None:
        result = self.library.adapt_base_profile()
        if result is not None:
            self.base, self.specs = result

    def reset_base(self) -> None:
        self.base = VoiceProfile()
        self.specs = dict(CONTINUOUS_SPECS)


def create_app() -> FastAPI:
    app = FastAPI(title="Voicewheel", version="0.1.0")
    state = AppState()
    app.state.vw = state

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.mount("/audio", StaticFiles(directory=AUDIO_DIR), name="audio")

    def _synthesize(phrase: str, profile: VoiceProfile) -> tuple[int, str, str]:
        description = render(profile)
        result = state.engine.synthesize(phrase, description)
        filename = f"{uuid.uuid4().hex}.wav"
        audio_path = AUDIO_DIR / filename
        audio_path.write_bytes(result.audio)
        gen_id = state.library.record(phrase, profile, description, str(audio_path))
        return gen_id, f"/audio/{filename}", description

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True, "engine": state.engine.name, "rated": state.library.rated_count()}

    @app.post("/api/speak")
    def speak(req: SpeakRequest) -> dict:
        profile = sample(base=state.base, specs=state.specs)
        gen_id, audio_url, description = _synthesize(req.phrase, profile)
        return {
            "id": gen_id,
            "audio_url": audio_url,
            "description": description,
            "profile": profile.to_dict(),
        }

    @app.post("/api/rate")
    def rate(req: RateRequest) -> dict:
        if state.library.get(req.id) is None:
            raise HTTPException(404, "generation not found")
        state.library.rate(req.id, req.score)
        state.maybe_adapt()
        return {"ok": True, "rated": state.library.rated_count()}

    @app.post("/api/save")
    def save(req: SaveRequest) -> dict:
        if state.library.get(req.id) is None:
            raise HTTPException(404, "generation not found")
        state.library.save(req.id, req.label)
        return {"ok": True}

    @app.get("/api/library")
    def library() -> dict:
        return {"voices": [g.to_dict() for g in state.library.list_saved()]}

    @app.post("/api/replay")
    def replay(req: ReplayRequest) -> dict:
        saved = state.library.get(req.library_id)
        if saved is None or not saved.saved_to_library:
            raise HTTPException(404, "library voice not found")
        gen_id, audio_url, description = _synthesize(req.phrase, saved.profile)
        return {
            "id": gen_id,
            "audio_url": audio_url,
            "description": description,
            "profile": saved.profile.to_dict(),
            "from_library_id": saved.id,
        }

    @app.post("/api/reset")
    def reset() -> dict:
        state.reset_base()
        return {"ok": True}

    return app


def main() -> None:
    import uvicorn
    host = os.environ.get("VOICEWHEEL_HOST", "127.0.0.1")
    port = int(os.environ.get("VOICEWHEEL_PORT", "8000"))
    uvicorn.run(create_app(), host=host, port=port)


if __name__ == "__main__":
    main()
