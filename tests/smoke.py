"""Exercise the running server with real voices. Requires model downloads."""

import io
import json
import sys
import wave
from urllib.request import Request, urlopen

base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
examples = [
    {"text": "안녕하세요, 반갑습니다.", "language": "KR"},
    {"text": "Put input here"},
    {"text": "Put input here", "speed": "0.5", "language": "EN", "speaker_id": "EN-BR"},
    {"text": "Hola, ¿cómo estás?", "language": "ES"},
    {"text": "Bonjour, comment allez-vous ?", "language": "FR"},
    {"text": "你好，今天天气很好。", "language": "ZH"},
    {"text": "こんにちは、元気ですか。", "language": "JP"},
]

for body in examples:
    voice = body.get("speaker_id", body.get("language", "default"))
    print(f"Testing {voice}", flush=True)
    request = Request(
        f"{base_url}/convert/tts",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with (
        urlopen(request, timeout=900) as response,
        wave.open(io.BytesIO(response.read())) as wav,
    ):
        assert response.headers.get_content_type() == "audio/mpeg"
        assert wav.getnframes() > 0
        print(voice, wav.getnframes(), "frames", wav.getframerate(), "Hz", flush=True)
