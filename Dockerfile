# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.10.12 /uv /usr/local/bin/uv
WORKDIR /build
# Use the upstream inference code and data, without installing the UI/training stack.
ADD --checksum=sha256:ceb9a1a636522fee6489c8496ef5b6b9b3b8c1e8441f402eea00d8a17fbe52b8 \
    https://codeload.github.com/myshell-ai/MeloTTS/tar.gz/209145371cff8fc3bd60d7be902ea69cbdb7965a melo.tar.gz
RUN tar xzf melo.tar.gz --strip-components=1 && mv LICENSE melo/LICENSE
# Only the unused S3/training paths need cached-path, which pins filelock <4.
# Defer that import so Hugging Face inference can use the patched library.
RUN sed -i 's/^from cached_path import cached_path$/def cached_path(url):\n    from cached_path import cached_path as download\n    return download(url)/' melo/download_utils.py
COPY requirements.txt .
# Keep GPU auto-detection in the default build. CPU-only images opt in.
ARG TORCH_BACKEND=cu126
RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv /opt/venv && uv pip install --python /opt/venv/bin/python \
    --torch-backend "${TORCH_BACKEND}" --link-mode=copy -r requirements.txt
RUN /opt/venv/bin/python -m nltk.downloader -d /opt/nltk_data -q -e \
    cmudict averaged_perceptron_tagger averaged_perceptron_tagger_eng

FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libsndfile1 libgomp1 \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 melo
ENV PATH="/opt/venv/bin:${PATH}" NLTK_DATA=/opt/nltk_data PYTHONDONTWRITEBYTECODE=1
WORKDIR /
ENV PYTHONPATH=/MeloTTS
COPY --from=build /opt /opt
# The downloader writes owner-only archives. The runtime user reads these on startup.
RUN chmod -R a+rX /opt/nltk_data
COPY --from=build /build/melo /MeloTTS/melo
COPY app.py LICENSE ./
USER melo
RUN mkdir -p /home/melo/.cache
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://localhost:8080/health')"]
CMD ["python", "app.py"]
