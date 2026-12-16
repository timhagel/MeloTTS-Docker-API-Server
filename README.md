<h1 align="center">MeloTTS Docker API Server</h1>

<p align="center">Turn text into speech in six languages with one HTTP request.</p>

<p align="center">
  <a href="https://hub.docker.com/r/timhagel/melotts-api-server"><img src="https://img.shields.io/docker/pulls/timhagel/melotts-api-server" alt="Docker Hub pulls" /></a>
</p>

<p align="center">
  <a href="./docs/install.md">Install</a> ·
  <a href="./docs/api.md">API</a> ·
  <a href="./docs/api.md#languages-and-speakers">Languages and speakers</a>
</p>

> [!NOTE]
> Docker Hub's <code>v1.0.2</code> requires all three environment variables below. Build from source for automatic speaker selection and the new defaults.

The server runs [MeloTTS](https://github.com/myshell-ai/MeloTTS) on your machine. Send it text and save the response as a WAV file. The first request downloads the models it needs.

## What you get

- **Six languages.** English, Spanish, French, Chinese, Japanese and Korean.
- **Five English voices.** Choose an accent and adjust playback speed per request.
- **CPU and GPU support.** Use the same image on a CPU or pass `--gpus=all` to use an NVIDIA GPU.
- **Interactive API docs.** Try a request at [localhost:8888/docs](http://localhost:8888/docs).

## Install

Start the server with [Docker](https://docs.docker.com/get-started/get-docker/).

```sh
docker run --name melotts-server -p 127.0.0.1:8888:8080 \
  -e DEFAULT_SPEED=1 -e DEFAULT_LANGUAGE=EN -e DEFAULT_SPEAKER_ID=EN-Default \
  timhagel/melotts-api-server
```

In another terminal, use the default English voice to save a greeting as `example.wav`.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello, how are you?"}' \
  --output example.wav
```

[Install](./docs/install.md) covers Docker Compose, GPU support, model storage and building from source.

## Documentation

- [Install and configure the server](./docs/install.md)
- [Test an upgrade alongside v1.0.2](./docs/install.md#try-an-upgrade-alongside-v102)
- [Convert text to speech](./docs/api.md)
- [Languages and speakers](./docs/api.md#languages-and-speakers)
- [Run the tests](./docs/development.md)

## License

This API server is available under the [MIT License](./LICENSE). It uses [MeloTTS](https://github.com/myshell-ai/MeloTTS) by [MyShell](https://github.com/myshell-ai).
