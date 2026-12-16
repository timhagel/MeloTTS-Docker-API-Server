import multiprocessing
import os
import tempfile
import threading
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

load_dotenv()


def setting(name, fallback):
    return os.getenv(name, "").strip() or fallback


DEFAULT_SPEED = float(setting("DEFAULT_SPEED", "1"))
DEFAULT_LANGUAGE = setting("DEFAULT_LANGUAGE", "EN")
DEFAULT_SPEAKER_ID = setting("DEFAULT_SPEAKER_ID", "EN-Default")
MODEL_IDLE_TIMEOUT = int(setting("MODEL_IDLE_TIMEOUT", "900"))
if MODEL_IDLE_TIMEOUT < -1:
    raise ValueError("MODEL_IDLE_TIMEOUT must be -1 or a number of seconds >= 0")


class TextModel(BaseModel):
    text: str = Field(pattern=r"\S")
    speed: float = Field(
        default=DEFAULT_SPEED, gt=0, allow_inf_nan=False, validate_default=True
    )
    language: str = Field(default=DEFAULT_LANGUAGE, validate_default=True)
    speaker_id: str | None = None

    @field_validator("language")
    @classmethod
    def supported_language(cls, value):
        language = value.strip().upper()
        if language not in {"EN", "EN_V2", "EN_NEWEST", "ES", "FR", "ZH", "JP", "KR"}:
            raise ValueError("Unsupported MeloTTS language")
        return language


class UnknownSpeaker(ValueError):
    pass


@lru_cache(maxsize=1)
def load_model(language):
    # Import only in the spawned worker. MeloTTS also keeps global BERT models.
    from melo.api import TTS

    return TTS(language=language, device="auto")


def synthesize(body, output_path):
    model = load_model(body.language)
    speakers = model.hps.data.spk2id
    speaker = body.speaker_id
    if speaker is None:
        if DEFAULT_SPEAKER_ID in speakers:
            speaker = DEFAULT_SPEAKER_ID
        elif "EN-Default" in speakers:
            speaker = "EN-Default"
        else:
            speaker = next(iter(speakers.keys()))
    if speaker not in speakers:
        raise UnknownSpeaker(
            f"Valid speakers for {body.language}: {', '.join(speakers.keys())}"
        )
    model.tts_to_file(
        body.text, speakers[speaker], output_path, speed=body.speed, quiet=True
    )


class SpeechWorker:
    """Keep one language warm. Exiting the process releases upstream GPU caches too."""

    def __init__(self, timeout):
        self.timeout = timeout
        self.lock = threading.Lock()
        self.pool = None
        self.language = None
        self.timer = None

    def _stop(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.pool:
            self.pool.shutdown()
            self.pool = None

    def close(self):
        with self.lock:
            self._stop()

    def _expire(self):
        with self.lock:
            # A canceled timer may already be waiting for the inference lock.
            if self.timer is threading.current_thread():
                self._stop()

    def convert(self, body, output_path):
        with self.lock:
            if self.timer:
                self.timer.cancel()
                self.timer = None
            if self.language != body.language:
                self._stop()
            if self.pool is None:
                self.pool = ProcessPoolExecutor(
                    max_workers=1, mp_context=multiprocessing.get_context("spawn")
                )
                self.language = body.language
            try:
                self.pool.submit(synthesize, body, output_path).result()
            except BrokenProcessPool:
                self._stop()
                raise
            finally:
                if self.pool and self.timeout >= 0:
                    self.timer = threading.Timer(self.timeout, self._expire)
                    self.timer.daemon = True
                    self.timer.start()


@asynccontextmanager
async def lifespan(app):
    app.state.speech = SpeechWorker(MODEL_IDLE_TIMEOUT)
    try:
        yield
    finally:
        app.state.speech.close()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


async def wav_path():
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        path = Path(tmp.name)
    try:
        yield str(path)
    finally:
        path.unlink(missing_ok=True)


@app.post(
    "/convert/tts",
    # Existing OpenAPI clients use the operation ID from the original handler.
    operation_id="create_upload_file_convert_tts_post",
    summary="Convert text to speech",
    response_class=FileResponse,
    responses={
        200: {
            "description": "WAV attachment with the legacy audio/mpeg header by default.",
            "content": {
                media_type: {"schema": {"type": "string", "format": "binary"}}
                for media_type in ("audio/mpeg", "audio/wav")
            },
        },
    },
)
def convert(body: TextModel, request: Request, path: str = Depends(wav_path)):
    try:
        request.app.state.speech.convert(body, path)
    except UnknownSpeaker as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Older clients expect audio/mpeg even though the payload has always been WAV.
    media_type = (
        "audio/wav" if request.headers.get("accept") == "audio/wav" else "audio/mpeg"
    )
    return FileResponse(path, media_type=media_type, filename=os.path.basename(path))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
