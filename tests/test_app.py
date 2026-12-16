import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app

VOICES = {
    "EN": {"EN-US": 0, "EN-BR": 1, "EN_INDIA": 2, "EN-AU": 3, "EN-Default": 4},
    "ES": {"ES": 0},
    "FR": {"FR": 0},
    "ZH": {"ZH": 1},
    "JP": {"JP": 0},
    "KR": {"KR": 0},
}


@pytest.fixture
def api(monkeypatch):
    calls = []

    def fake_model(language):
        def synthesize(text, speaker, output_path, *, speed, quiet):
            path = Path(output_path)
            calls.append((language, speaker, speed, text, path))
            assert quiet
            path.write_bytes(b"RIFF....WAVE")
            if text == "simulate failure":
                raise RuntimeError("Failed")

        data = SimpleNamespace(spk2id=VOICES[language])
        return SimpleNamespace(hps=SimpleNamespace(data=data), tts_to_file=synthesize)

    monkeypatch.setattr(app, "load_model", fake_model)
    monkeypatch.setattr(app, "DEFAULT_SPEAKER_ID", "EN-Default")
    monkeypatch.setattr(app, "ProcessPoolExecutor", lambda **kw: ThreadPoolExecutor(1))
    with TestClient(app.app) as client:
        yield client, calls
    assert all(not call[-1].exists() for call in calls)


def test_original_readme_examples(api, capsys):
    client, calls = api
    assert client.get("/health").json() == {"status": "ok"}
    assert app.app.state.speech.pool is None
    text = "Put input here"
    response = client.post("/convert/tts", json={"text": text})
    assert response.status_code == 200
    assert response.content == b"RIFF....WAVE"
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["content-disposition"].endswith('.wav"')
    assert calls[-1][:-1] == ("EN", 4, 1, text)
    assert not calls[-1][-1].exists()
    pool = app.app.state.speech.pool
    response = client.post(
        "/convert/tts",
        json={"text": text, "language": "EN", "speed": "0.5", "speaker_id": "EN-BR"},
    )
    assert response.status_code == 200
    assert calls[-1][:-1] == ("EN", 1, 0.5, text)
    assert app.app.state.speech.pool is pool
    assert text not in capsys.readouterr().out


def test_openapi_preserves_client_method_and_describes_wav(api):
    client, _ = api
    operation = client.get("/openapi.json").json()["paths"]["/convert/tts"]["post"]
    assert operation["operationId"] == "create_upload_file_convert_tts_post"
    content = operation["responses"]["200"]["content"]
    assert set(content) == {"audio/mpeg", "audio/wav"}
    assert all(item["schema"]["format"] == "binary" for item in content.values())


@pytest.mark.parametrize("language", ["ES", "FR", "ZH", "JP", "KR"])
@pytest.mark.parametrize("explicit", [True, False])
def test_non_english_with_english_environment(api, language, explicit):
    client, calls = api
    body = {"text": "sample", "language": language}
    if explicit:
        body["speaker_id"] = language
    response = client.post("/convert/tts", json=body, headers={"Accept": "audio/wav"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert calls[-1][:2] == (language, VOICES[language][language])


def test_switch_languages_and_honor_configured_voice(api, monkeypatch):
    client, calls = api
    monkeypatch.setattr(app, "DEFAULT_SPEAKER_ID", "EN_INDIA")
    for language in ["EN", "es", "EN"]:
        response = client.post(
            "/convert/tts", json={"text": "Test", "language": language}
        )
        assert response.status_code == 200
    assert [c[:2] for c in calls] == [("EN", 2), ("ES", 0), ("EN", 2)]


@pytest.mark.parametrize(
    "invalid",
    [
        {"text": "  "},
        {"speed": 0},
        {"speed": -1},
        {"speed": "NaN"},
        {"speed": "inf"},
        {"language": "XX"},
        {"language": "ES", "speaker_id": "EN-US"},
    ],
)
def test_invalid_input(api, invalid):
    client, calls = api
    response = client.post("/convert/tts", json={"text": "Test", **invalid})
    assert response.status_code == 422
    assert not calls


def test_synthesis_failure_cleans_up(api):
    client, calls = api
    with pytest.raises(RuntimeError, match="Failed"):
        client.post("/convert/tts", json={"text": "simulate failure"})
    assert not calls[-1][-1].exists()


@pytest.mark.parametrize(
    "environment,expected",
    [
        ({}, "1.0 EN EN-Default"),
        (
            {"DEFAULT_SPEED": "", "DEFAULT_LANGUAGE": " ", "DEFAULT_SPEAKER_ID": ""},
            "1.0 EN EN-Default",
        ),
        (
            {
                "DEFAULT_SPEED": "0.75",
                "DEFAULT_LANGUAGE": "FR",
                "DEFAULT_SPEAKER_ID": "FR",
            },
            "0.75 FR FR",
        ),
    ],
)
def test_environment(environment, expected):
    env = {k: v for k, v in os.environ.items() if not k.startswith("DEFAULT_")}
    output = subprocess.check_output(
        [
            sys.executable,
            "-c",
            'import app; b = app.TextModel(text="Hi"); print(b.speed, b.language, app.DEFAULT_SPEAKER_ID)',
        ],
        env={**env, "PYTHON_DOTENV_DISABLED": "1", **environment},
        text=True,
    )
    assert output.strip() == expected


def test_idle_shutdown(api, monkeypatch):
    client, _ = api
    worker = app.app.state.speech
    monkeypatch.setattr(worker, "timeout", 0)
    client.post("/convert/tts", json={"text": "Hello"})
    timer = worker.timer
    if timer:
        timer.join(timeout=3)
    with worker.lock:
        assert worker.pool is None
    monkeypatch.setattr(worker, "timeout", -1)
    client.post("/convert/tts", json={"text": "Hello"})
    assert worker.timer is None
    assert worker.pool is not None


def test_stale_idle_callback_cannot_close_a_new_worker(api, monkeypatch):
    client, _ = api
    worker = app.app.state.speech
    client.post("/convert/tts", json={"text": "Hello"})
    old_pool, old_timer = worker.pool, worker.timer
    client.post("/convert/tts", json={"text": "Hola", "language": "ES"})
    new_pool = worker.pool
    assert new_pool is not old_pool
    assert old_timer.finished.is_set()
    # Simulate an expired callback that was waiting for the inference lock.
    with monkeypatch.context() as patch:
        patch.setattr(app.threading, "current_thread", lambda: old_timer)
        worker._expire()
    assert worker.pool is new_pool


def test_worker_restarts_after_process_failure(api, monkeypatch):
    client, calls = api
    worker = app.app.state.speech
    client.post("/convert/tts", json={"text": "First"})
    old_pool = worker.pool

    def fail(*args):
        raise app.BrokenProcessPool("Worker exited")

    monkeypatch.setattr(old_pool, "submit", fail)
    with pytest.raises(app.BrokenProcessPool):
        client.post("/convert/tts", json={"text": "Second"})
    assert worker.pool is None
    assert worker.timer is None
    assert client.post("/convert/tts", json={"text": "Third"}).status_code == 200
    assert [call[3] for call in calls] == ["First", "Third"]


@pytest.mark.parametrize("speaker, expected", VOICES["EN"].items())
def test_existing_english_speaker_ids(api, speaker, expected):
    client, calls = api
    response = client.post(
        "/convert/tts", json={"text": "Hello", "speaker_id": speaker, "speed": 1.5}
    )
    assert response.status_code == 200
    assert calls[-1][:3] == ("EN", expected, 1.5)


def test_invalid_voice_lists_compatible_speakers(api):
    client, _ = api
    response = client.post(
        "/convert/tts",
        json={"text": "Bonjour", "language": "FR", "speaker_id": "EN-US"},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Valid speakers for FR: FR"
