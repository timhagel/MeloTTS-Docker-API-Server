"""Use the server defaults even if the developer has a local .env file."""

import os

os.environ["PYTHON_DOTENV_DISABLED"] = "1"
for name in (
    "DEFAULT_LANGUAGE",
    "DEFAULT_SPEAKER_ID",
    "DEFAULT_SPEED",
    "MODEL_IDLE_TIMEOUT",
):
    os.environ.pop(name, None)
