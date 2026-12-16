# Install

The published image runs on Linux AMD64. Allow several GB of disk space for the image and downloaded models. The first request needs internet access and can take a few minutes.

## Docker Hub

```sh
docker pull timhagel/melotts-api-server
docker run --name melotts-server -p 127.0.0.1:8888:8080 \
  -e DEFAULT_SPEED=1 -e DEFAULT_LANGUAGE=EN -e DEFAULT_SPEAKER_ID=EN-Default \
  timhagel/melotts-api-server
```

The server listens on port `8080` inside the container. These examples bind port `8888` to the local machine. The API has no authentication. Use a private network or an authenticated proxy with request limits for remote access.

To keep using the June 2024 release, pin `timhagel/melotts-api-server:v1.0.2`. Keep all three environment variables and supply a matching [speaker ID](./api.md#languages-and-speakers) when changing languages on that release.

## Try an upgrade alongside v1.0.2

Keep the existing server and its cache running. From the checkout, start a second container on port `8889` with a separate model cache.

```sh
docker build -t melotts-candidate .
docker run -d --rm --name melotts-candidate -p 127.0.0.1:8889:8080 \
  -v melotts-candidate-cache:/home/melo/.cache \
  -e DEFAULT_SPEED=1 -e DEFAULT_LANGUAGE=EN -e DEFAULT_SPEAKER_ID=EN-Default \
  melotts-candidate
```

Use your deployment's environment values and replay a typical request against `http://127.0.0.1:8889/convert/tts`. For GPU deployments, add `--gpus=all` before the image name and check that the host supports CUDA 12.6. The new image runs as UID `10001` and stores models under `/home/melo/.cache`. A fresh volume avoids changing permissions on the old cache.

The endpoint, request fields and default `audio/mpeg` response header are unchanged. The new server selects a compatible voice when you omit `speaker_id`. Unsupported language and speaker combinations return HTTP 422. The next request after a language change or idle unload takes longer while the model reloads.

Stop the trial with `docker stop melotts-candidate`. The separate cache remains available for another run.

## Docker Compose

```yaml
services:
  melotts:
    image: timhagel/melotts-api-server
    ports:
      - "127.0.0.1:8888:8080"
    environment:
      DEFAULT_SPEED: "1"
      DEFAULT_LANGUAGE: EN
      DEFAULT_SPEAKER_ID: EN-Default
```

Save this as `compose.yaml` and run `docker compose up -d`. To run the checkout instead, replace the `image` line with `build: .` in the repository root.

## Build from source

```sh
git clone https://github.com/timhagel/MeloTTS-Docker-API-Server.git
cd MeloTTS-Docker-API-Server
docker build -t melotts-local .
docker run --name melotts-local -p 127.0.0.1:8888:8080 melotts-local
```

The default build includes CUDA and also runs on CPU. To skip CUDA libraries on a CPU host, use `docker build --build-arg TORCH_BACKEND=cpu -t melotts-local .`.

## NVIDIA GPUs

On a host with the NVIDIA Container Toolkit, add `--gpus=all` before the image name.

```sh
docker run --gpus=all -p 127.0.0.1:8888:8080 \
  -e DEFAULT_SPEED=1 -e DEFAULT_LANGUAGE=EN -e DEFAULT_SPEAKER_ID=EN-Default \
  timhagel/melotts-api-server
```

Source builds use CUDA 12.6. Check driver compatibility before upgrading a GPU host from the older CUDA 11 image.

## Configuration

These defaults apply to builds from this checkout. Pass environment variables with `-e` or `--env-file` at runtime.

| Variable | Default | Meaning |
| --- | --- | --- |
| `DEFAULT_SPEED` | `1` | Positive playback speed. |
| `DEFAULT_LANGUAGE` | `EN` | Language for requests that omit `language`. |
| `DEFAULT_SPEAKER_ID` | `EN-Default` | Preferred speaker when the selected model has that voice. |
| `MODEL_IDLE_TIMEOUT` | `900` | Seconds to keep the current language loaded after a request. Use `-1` to keep it loaded or `0` to unload after each request. |

The server processes one conversion at a time. Changing languages replaces the current worker, even with a timeout of `-1`. Stopping the worker also releases models that MeloTTS caches internally.

## Model storage

For source builds, add `-v melotts-cache:/home/melo/.cache` before the image name to reuse downloads across containers. For a bind mount, make the directory writable by UID `10001`. The published `v1.0.2` image uses `/root/.cache`. If you reuse its volume, check ownership before switching the mount path.

## Troubleshooting

- **Startup fails with a speed error.** Supply `-e DEFAULT_SPEED=1`. On `v1.0.2`, also set the language and speaker.
- **First request times out.** Check `docker logs melotts-server` for model download errors and allow more time on the client.
- **A voice fails.** Check the [language and speaker pair](./api.md#languages-and-speakers). The source build returns HTTP 422 for an unsupported combination.
- **Check the server.** Run `curl --fail http://localhost:8888/health` on a source build. This checks HTTP availability without loading a model. To verify speech synthesis, send a [conversion request](./api.md).
