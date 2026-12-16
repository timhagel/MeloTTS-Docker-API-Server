# Development

## Run the API tests

Use Python 3.11 in a virtual environment. The fast tests substitute the speech model and exercise the HTTP routes, speaker selection, response cleanup and idle timeout without downloading weights.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -c requirements.txt fastapi pydantic python-dotenv uvicorn -r requirements-test.txt
python -m pytest -q
```

## Verify speech synthesis

```sh
docker build --build-arg TORCH_BACKEND=cpu -t melotts-test .
docker run -d --rm --name melotts-test -p 127.0.0.1:8888:8080 \
  -v melotts-cache:/home/melo/.cache melotts-test
curl --fail --retry 10 --retry-all-errors --retry-delay 2 --max-time 5 http://127.0.0.1:8888/health
python tests/smoke.py http://127.0.0.1:8888
docker stop melotts-test
```

The smoke test downloads models and checks for nonempty WAV audio in all six languages. It also runs when you start the Test workflow manually. Pull requests run the API tests, a dependency audit and an image startup check.

Before publishing, repeat the smoke test with the default build on an NVIDIA host. Verify that GPU memory drops after the idle timeout. Publish a GitHub prerelease to test a versioned image without moving the Docker Hub `latest` tag.

## Refresh the runtime dependencies

The Dockerfile downloads a checksum-verified MeloTTS source archive. The server uses its Hugging Face inference path. The image defers the unused S3 import so it can omit the training downloader and its older file locking dependency.

Keep the default build compatible with Pascal GPUs such as the GTX 1080 Ti. Check [PyTorch's CUDA support plans](https://github.com/pytorch/pytorch/issues/190385) before upgrading past PyTorch 2.14. [TorchAudio 2.11 supports later PyTorch versions](https://pypi.org/project/torchaudio/2.11.1/), so the two version numbers can differ.

After editing [requirements.in](../requirements.in), resolve the Linux dependencies with [uv](https://docs.astral.sh/uv/).

```sh
uv pip compile requirements.in --python-version 3.11 \
  --python-platform x86_64-unknown-linux-gnu --torch-backend cpu \
  --no-annotate --no-header -o requirements.txt
sed -i.bak 's/+cpu$//' requirements.txt
```

Remove the temporary backup after reviewing the result. Removing the local `+cpu` suffix lets the Docker build choose the matching CUDA or CPU wheels. CUDA libraries are resolved by the PyTorch wheels. Rebuild both variants and run the tests after changing the pins.

## Check dependency advisories

The Test workflow resolves the CUDA dependencies separately so the audit includes the NVIDIA libraries. To reproduce it locally, run these commands from the repository root with Python 3.11 and Bash.

```bash
(
  set -eo pipefail
  audit_file=$(mktemp)
  trap 'rm -f "$audit_file"' EXIT
  uv pip compile requirements.txt --python-version 3.11 \
    --python-platform x86_64-unknown-linux-gnu --torch-backend cu126 \
    --no-annotate --no-header | sed 's/+cu126$//' > "$audit_file"
  uvx pip-audit -r "$audit_file" --no-deps --disable-pip
)
```

The audit checks the public package versions. Removing the CUDA suffix allows PyPI to match PyTorch and TorchAudio to their advisories. This check does not scan the base image, model downloads or upstream MeloTTS source.

## NVIDIA smoke test

Use Docker with Linux containers and one quiet NVIDIA GPU. On hosts with multiple cards, replace `--gpus=all` with `--gpus device=0` to expose a single card. From PowerShell in the repo root, run

```powershell
docker build -t melotts-gpu-test .
docker run --rm --gpus=all --mount "type=bind,source=$($PWD.Path)/tests,target=/tests,readonly" -v melotts-cache:/home/melo/.cache melotts-gpu-test python /tests/gpu.py
```

This check starts the API inside the container, generates an English WAV and uses `nvidia-smi` to measure free GPU memory before synthesis, with the model loaded and after a ten-second idle timeout. It allows 128 MiB of variation at idle. Other GPU workloads can affect those measurements.
