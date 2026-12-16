<h1 align="center">MeloTTS Docker API Server</h1>

<p align="center">Turn text into speech in six languages with one HTTP request.</p>

<p align="center">
  <a href="https://hub.docker.com/r/timhagel/melotts-api-server"><img src="https://img.shields.io/docker/pulls/timhagel/melotts-api-server" alt="Docker Hub pulls" /></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="./docs/install.md">Advanced setup</a> ·
  <a href="./docs/api.md">API</a> ·
  <a href="./docs/api.md#languages-and-speakers">Languages and speakers</a>
</p>

## Quick Start

Run [MeloTTS](https://github.com/myshell-ai/MeloTTS) locally with [Docker](https://docs.docker.com/get-started/get-docker/).

```sh
docker run --name melotts-server -p 127.0.0.1:8888:8080 timhagel/melotts-api-server:latest
```

In another terminal, save an English greeting as `example.wav`. The first request can take a few minutes while the models download.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello, how are you?"}' \
  --output example.wav
```

> [!NOTE]
> The Quick Start stores models inside the container. See [Advanced setup](./docs/install.md) to keep downloads across container replacements, use Docker Compose or enable an NVIDIA GPU.

## What you get

- **Six languages.** Choose English, Spanish, French, Chinese, Japanese or Korean. Omit `speaker_id` and the server picks a compatible voice.
- **Five English voices.** Choose an accent and adjust playback speed per request.
- **CPU and GPU support.** Use the same image on a CPU or an NVIDIA GPU.
- **Automatic memory release.** The server unloads the model after 15 minutes of inactivity. [Configure the timeout](./docs/install.md#configuration) with `MODEL_IDLE_TIMEOUT`.
- **Interactive API docs.** Try a request at [localhost:8888/docs](http://localhost:8888/docs).

## Documentation

- [Upgrade from v1.0.2](./docs/install.md#try-an-upgrade-alongside-v102)
- [Convert text to speech](./docs/api.md)
- [Languages and speakers](./docs/api.md#languages-and-speakers)
- [Run the tests](./docs/development.md)

## License

This API server is available under the [MIT License](./LICENSE). It uses [MeloTTS](https://github.com/myshell-ai/MeloTTS) by [MyShell](https://github.com/myshell-ai).
