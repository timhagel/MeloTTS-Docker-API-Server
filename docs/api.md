# Convert text to speech

Send JSON to `POST /convert/tts`. With the default settings in `v1.1.0`, only `text` is required. The response is a WAV attachment.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello, how are you?"}' \
  --output example.wav
```

## Request fields

| Field | Values |
| --- | --- |
| `text` | Text to read aloud. Use the language you select. |
| `speed` | A positive, finite number. Both `0.5` and `"0.5"` work. |
| `language` | A language code from the table below. |
| `speaker_id` | A voice belonging to that language. |

This example uses a British English voice at half speed.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello, how are you?","speed":"0.5","language":"EN","speaker_id":"EN-BR"}' \
  --output example.wav
```

## Languages and speakers

| Language | Code | Speaker IDs |
| --- | --- | --- |
| English | `EN` | `EN-Default`, `EN-US` (American), `EN-BR` (British), `EN_INDIA` (Indian), `EN-AU` (Australian) |
| Spanish | `ES` | `ES` |
| French | `FR` | `FR` |
| Chinese | `ZH` | `ZH` |
| Japanese | `JP` | `JP` |
| Korean | `KR` | `KR` |

Each non-English model has one voice. In `v1.1.0`, omit `speaker_id` to use your configured voice when the model supports it. Otherwise the server picks the selected language's default voice. This request uses the Japanese voice even if the server defaults to English.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -H 'Accept: audio/wav' \
  -d '{"text":"こんにちは。","language":"JP"}' \
  --output greeting.wav
```

On `v1.0.2`, send both fields when switching languages, for example `{"text":"Bonjour !","language":"FR","speaker_id":"FR"}`.

## Responses

- **200** returns WAV audio. The default content type remains `audio/mpeg` for existing clients. In `v1.1.0`, send `Accept: audio/wav` to request the WAV content type.
- **422** indicates invalid input. For an incompatible speaker, `v1.1.0` lists the valid voices in `detail`.

The [interactive documentation](http://localhost:8888/docs) is available while the server is running.
