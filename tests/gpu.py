"""Run inside the default image with --gpus=all on an otherwise idle GPU."""

import io
import os
import subprocess
import sys
import time
import wave
from urllib.error import URLError
from urllib.request import Request, urlopen

import torch

URL = "http://127.0.0.1:8080"
IDLE_SECONDS = 10


def free_mib():
    # Under WSL 2, torch.cuda.mem_get_info can miss the worker's allocations.
    readings = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
        text=True,
        timeout=10,
    ).splitlines()
    if len(readings) != 1:
        raise RuntimeError("Expose one NVIDIA GPU to the test with --gpus device=0")
    return int(readings[0])


def check(server):
    for _ in range(60):
        if server.poll() is not None:
            raise RuntimeError("The server stopped during startup")
        try:
            with urlopen(URL + "/health", timeout=3):
                break
        except URLError:
            time.sleep(1)
    else:
        raise TimeoutError("Server did not become healthy")

    before = free_mib()
    request = Request(
        URL + "/convert/tts",
        data=b'{"text":"Hello from MeloTTS."}',
        headers={"Content-Type": "application/json"},
    )
    with (
        urlopen(request, timeout=900) as response,
        wave.open(io.BytesIO(response.read())) as wav,
    ):
        if not wav.getnframes():
            raise RuntimeError("Empty WAV")
        print("WAV frames", wav.getnframes(), flush=True)

    warm = free_mib()
    print("Free MiB before synthesis and with model loaded", before, warm, flush=True)
    if warm >= before:
        raise RuntimeError("No increase in GPU memory usage during synthesis")

    time.sleep(IDLE_SECONDS)
    for _ in range(30):
        after = free_mib()
        # Allow some fluctuation from the desktop on a shared display GPU.
        if after > warm and after >= before - 128:
            print("Free MiB after idle unload", after)
            return
        time.sleep(1)
    raise RuntimeError(f"GPU memory did not return near baseline ({after} MiB free)")


if __name__ == "__main__":
    if not torch.cuda.is_available():
        sys.exit(
            "CUDA unavailable. Check the driver, Docker GPU access and image variant."
        )
    print("Testing", torch.cuda.get_device_name(0), flush=True)
    process = subprocess.Popen(
        [sys.executable, "app.py"],
        env={**os.environ, "MODEL_IDLE_TIMEOUT": str(IDLE_SECONDS)},
    )
    try:
        check(process)
    finally:
        process.terminate()
        process.wait(timeout=30)
