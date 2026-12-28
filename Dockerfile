# ReelScribe – one image for x86-64 (PC, Mac with Intel, NAS) and arm64 (Raspberry Pi 4/5, Apple Silicon)
# On x86-64 whisper.cpp is built with all CPU variants; the fastest one for your processor is picked at runtime.
# Speech models are not part of the image – they are downloaded on first start (checksum verified).

FROM debian:bookworm-slim AS build
ARG WHISPER_VERSION=v1.9.6
ARG TESSDATA_VERSION=4.1.0
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch ${WHISPER_VERSION} https://github.com/ggml-org/whisper.cpp /src
WORKDIR /src
# x86-64: all CPU variants (SSE4.2 … AVX-512), the fastest is picked at runtime.
# arm64: one build for ARMv8.0 with NEON – runs on Raspberry Pi 4 (Cortex-A72) and newer. The ARM variant
# set needs a newer compiler than Debian bookworm ships, so it is not used here.
ARG TARGETARCH
RUN if [ "$TARGETARCH" = "amd64" ]; then \
        VARIANTS="-DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON"; \
    else \
        VARIANTS=""; \
    fi \
    && cmake -B build -DBUILD_SHARED_LIBS=ON $VARIANTS -DGGML_NATIVE=OFF \
        -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_SERVER=OFF \
    && cmake --build build -j"$(nproc)" \
    && mkdir -p /opt/whisper && cp -a build/bin/whisper-cli build/bin/*.so* /opt/whisper/
# Voice activity detection model (ships with whisper.cpp at this tag)
RUN mkdir -p /opt/reelscribe && cp models/for-tests-silero-v6.2.0-ggml.bin /opt/reelscribe/ggml-silero-v6.2.0.bin \
    && echo "2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987  /opt/reelscribe/ggml-silero-v6.2.0.bin" | sha256sum -c -
# More accurate OCR models for English + German (tessdata_best)
RUN git clone -q --filter=blob:none --no-checkout --depth 1 --branch ${TESSDATA_VERSION} https://github.com/tesseract-ocr/tessdata_best /tdb \
    && cd /tdb && git sparse-checkout set --no-cone deu.traineddata eng.traineddata && git checkout -q ${TESSDATA_VERSION} \
    && mkdir -p /opt/tessdata && mv deu.traineddata eng.traineddata /opt/tessdata/ && cd /opt/tessdata \
    && printf '%s\n' \
       "8407331d6aa0229dc927685c01a7938fc5a641d1a9524f74838cdac599f0d06e  deu.traineddata" \
       "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba  eng.traineddata" | sha256sum -c -

FROM python:3.13-slim
LABEL org.opencontainers.image.title="ReelScribe" \
      org.opencontainers.image.description="Your saved Instagram reels as searchable text – transcribed and OCR'd locally" \
      org.opencontainers.image.licenses="MIT"
# yt-dlp is pinned in requirements.txt so Dependabot can propose new versions.
COPY requirements.txt /tmp/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg tesseract-ocr libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt
COPY --from=build /opt/whisper /opt/whisper
COPY --from=build /opt/reelscribe /opt/reelscribe
COPY --from=build /opt/tessdata /opt/tessdata
COPY app /app
RUN ln -s /opt/whisper/whisper-cli /usr/local/bin/whisper-cli \
    && mkdir -p /data && chown 1000:1000 /data
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LD_LIBRARY_PATH=/opt/whisper \
    TESSDATA_PREFIX=/opt/tessdata RS_DATA=/data RS_PORT=8080
USER 1000:1000
WORKDIR /app
VOLUME ["/data"]
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/health', timeout=4)" || exit 1
CMD ["python3", "-u", "reelscribe.py", "--server"]
