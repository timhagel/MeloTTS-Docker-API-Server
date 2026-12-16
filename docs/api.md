# Convert text to speech

Send JSON to `POST /convert/tts`. Only `text` is required. The response is a WAV attachment.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Put input here"}' \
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
  -d '{"text":"Put input here","speed":"0.5","language":"EN","speaker_id":"EN-BR"}' \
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

Each non-English model has one voice. On `v1.0.2`, send both fields when switching languages, for example `{"text":"Bonjour !","language":"FR","speaker_id":"FR"}`.

In the source build, omit `speaker_id` to use your configured voice when the model supports it. Otherwise the server picks the selected language's default voice. With an English server default, this request speaks Japanese.

```sh
curl --fail http://localhost:8888/convert/tts \
  -H 'Content-Type: application/json' \
  -H 'Accept: audio/wav' \
  -d '{"text":"こんにちは。","language":"JP"}' \
  --output greeting.wav
```

## Responses

- **200** returns WAV audio. The default content type remains `audio/mpeg` for existing clients. Send `Accept: audio/wav` to request the WAV content type on a source build.
- **422** indicates invalid input. For an incompatible speaker, the source build lists the valid voices in `detail`.

The [interactive documentation](http://localhost:8888/docs) is available while the server is running.
