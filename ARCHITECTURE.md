# Architecture

How ReelScribe is built. Keep it short and update it with every larger change.

## Overview

Once a day (and on demand) ReelScribe reads the saved collections you added by link, using your Instagram session cookie. New reels go into a queue. Inside the processing window it downloads each video, transcribes the speech, reads the on-screen text, stores the text in SQLite and deletes the video.

```
Instagram (session cookie, private web API)
        │  daily, collection feed + saved-posts fallback
        ▼
app/reelscribe.py ──► data/reelscribe.db (SQLite)
   │  yt-dlp → ffmpeg → whisper.cpp (speech)
   │           ffmpeg → Tesseract (on-screen text)
   │
   ├──► Web UI (app/index.html, app.js, app.css), port 8080
   ├──► REST API /api/v1/… (bearer token)
   ├──► MCP: stdio (--mcp) and Streamable HTTP (POST /mcp)
   └──► Push via ntfy when the login expires
```

## Building blocks

| Part | Where | Job |
|---|---|---|
| Scheduler | `scheduler()`, `run()`, `in_window()`, `may_start()` | daily check, processing window, load check |
| Instagram | `ig_get()`, `fetch_page()`, `parse_item()`, `collection_from_link()` | read collections, detect login/HTML errors |
| Download | `download_video()`, `cdn_download()` | fetch the video, size limit, delete afterwards |
| Speech | `ensure_model()`, `whisper()`, `transcribe()`, `clean_transcript()` | model download with checksum, VAD, language detection |
| On-screen text | `frames_from_video()`, `image_versions()`, `ocr_image()`, `merge_lines()` | adaptive frames, two image versions, line merging by confidence |
| Storage | `db()`, `db_init()`, `meta()` | tables `reels`, `collections`, `reel_collection`, `meta` |
| Web and API | `Handler`, `query_reels()`, `summary()`, `update_reel()` | UI, REST, login, rate limits |
| MCP | `mcp_handle()`, `mcp_call()`, `mcp_stdio()` | tools `search_reels`, `list_reels`, `get_reel`, `list_collections`, `update_reel` |
| Texts | `MSG`, `m()`, `tr()` | English and German |
| Tests | `tests/test_reelscribe.py`, `tests/ocr_benchmark.py` | fake Instagram, real ffmpeg and Tesseract |

## Data

- **Stored:** reel code, author, caption, transcript, on-screen text, your note and status, collection membership.
- **Not stored:** videos, frames and audio (deleted right after reading), the cookie (only in `.env`).
- **Backup:** `data/` with your normal backup; `.env` stays on the device.

## External interfaces

| Target | Purpose | Access |
|---|---|---|
| instagram.com | saved collections, video URLs | session cookie |
| huggingface.co | whisper models on first use | none, checksum verified |
| ntfy (optional) | push when the login expires | topic URL |

## Operations

- **Image:** `ghcr.io/bestbirchwood/reelscribe:1`, amd64 and arm64, built by GitHub Actions on native runners
- **Start / update:** `docker compose up -d`, `docker compose pull && docker compose up -d`
- **CLI:** `--run`, `--add-collection`, `--check`, `--benchmark`, `--mcp`
- **Logs:** `docker logs -f reelscribe`

## Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12 | Standard library only for the Python service | runs anywhere, nothing to break on updates |
| 2026-12 | Collections are added by link | the collections-list endpoint returns 404 for many accounts |
| 2026-12 | Fall back to saved posts filtered by collection id | the collection feed sometimes answers with HTML |
| 2026-12 | Tesseract on a gray and a bright-mask image, PSM 3 | finds yellow and light text on busy backgrounds (23/23 lines in the benchmark) |
| 2026-12 | arm64 built without `GGML_CPU_ALL_VARIANTS` | the variants build fails with the Debian bookworm compiler |
| 2026-12 | Without a password the UI answers only on localhost and allowed hosts | safe default for a tool that holds an account cookie |
