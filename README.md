# ReelScribe

You save reels on Instagram because they show a useful tool, a trick or a list, and then you never find them again. ReelScribe turns those saved reels into searchable text. It writes down what is said and reads the text that is shown in the video, on your own computer, without any cloud AI and without API keys.

[Deutsche Anleitung](README.de.md)

![ReelScribe web interface with two collections and a reel whose on-screen list was read](docs/screenshot.png)
*Screenshot with demo data.*

## What it does

- Checks the saved collections you choose every day for new reels, or reads a collection completely once.
- Transcribes speech with [whisper.cpp](https://github.com/ggml-org/whisper.cpp), including German and English.
- Reads on-screen text with [Tesseract](https://github.com/tesseract-ocr/tesseract), so silent "5 tools you need" lists are captured too. Carousel images are read as well.
- Lets you search everything, mark reels as later, done or dismissed, and add notes.
- Copies all reels you marked for later as one ready-made task for your AI assistant.
- Lets Claude and other agents search and read your reels directly through MCP or a REST API.
- Stores every reel once. A reel in two collections is linked to both and is never downloaded twice.
- Deletes videos right after reading them. Only the text stays.

## Quick start

You need [Docker](https://docs.docker.com/get-docker/) on a computer that is often switched on: a Raspberry Pi 4 or 5, a NAS, a Mac or a PC.

1. Create a folder and download two files into it:
   ```bash
   mkdir reelscribe && cd reelscribe
   curl -O https://raw.githubusercontent.com/bestbirchwood/reelscribe/main/docker-compose.yml
   curl -o .env https://raw.githubusercontent.com/bestbirchwood/reelscribe/main/.env.example
   chmod 600 .env
   ```
2. Put your Instagram session cookie into `.env` after `IG_SESSIONID=` (see the next section).
3. Start it:
   ```bash
   docker compose up -d
   ```
4. Open http://localhost:8140 and paste the link of one of your saved collections. The link looks like `https://www.instagram.com/yourname/saved/tech/1234567890123456/`. You find it on instagram.com in your browser under Saved: open the collection and copy the address.

On the first start ReelScribe downloads the speech model once (about 550 MB for `turbo`, 140 MB for `base`). The status line shows the progress.

## Get your session cookie

ReelScribe reads your saved posts the same way your browser does, so it needs your login cookie.

1. Open instagram.com in Chrome, Edge or Firefox and log in.
2. Open the developer tools: Cmd+Option+I on a Mac, F12 on Windows and Linux.
3. Chrome and Edge: tab **Application**, then **Cookies → https://www.instagram.com**. Firefox: tab **Storage**, then **Cookies**.
4. Copy the value of `sessionid` into `IG_SESSIONID` in your `.env` file. Optionally also copy `csrftoken` and `ds_user_id`.
5. Don't log out of Instagram in that browser afterwards, because that ends the session.

The cookie gives full access to your Instagram account. Keep `.env` private and never share it. ReelScribe never writes the cookie into logs and never shows it in the web interface.

When the session expires, the status line says so. If `NTFY_URL` is set you also get a push message. Copy a fresh `sessionid` into `.env` and run `docker compose up -d` again.

## Use it from other devices

By default ReelScribe only answers on the computer it runs on. To open it from your phone or laptop:

1. Set a password with at least 10 characters in `.env`: `RS_PASSWORD=...`
2. Add the address you will type in the browser: `RS_ALLOWED_HOSTS=raspberrypi.local:8140,192.168.1.20:8140`
3. In `docker-compose.yml` change `"127.0.0.1:8140:8080"` to `"8140:8080"`.
4. Run `docker compose up -d`.

Don't make ReelScribe reachable from the internet through port forwarding. If you need access on the road, use a VPN such as WireGuard or Tailscale.

## Speed and hardware

Reading a reel takes a few minutes on small computers. How long exactly depends on your processor and the length of the reels, so measure it on your own machine with any video file:

```bash
docker cp my-video.mp4 reelscribe:/data/
docker exec reelscribe python3 reelscribe.py --benchmark /data/my-video.mp4
```

The command shows both speech models side by side with their time and text. If `turbo` is too slow, set `RS_MODEL=base`.

ReelScribe runs heavy work at the lowest priority and waits while your computer is busy, so other services keep running smoothly. With `RS_WINDOW=22:30-06:00` it only processes videos at night.

## Settings

All settings live in `.env`. After a change, run `docker compose up -d`.

| Variable | Default | What it does |
|---|---|---|
| `IG_SESSIONID` | – | Your Instagram session cookie. Required. |
| `RS_PASSWORD` | – | Password for the web interface, at least 10 characters. |
| `RS_ALLOWED_HOSTS` | – | Additional host names for the web interface, comma separated. |
| `RS_SCHEDULE` | `22:30` | Daily check of your collections. |
| `RS_WINDOW` | `always` | Time window for processing videos, for example `22:30-06:00`. |
| `RS_PER_RUN` | `15` | Videos processed per run. |
| `RS_MODEL` | `turbo` | `turbo` is accurate, `base` is fast. |
| `RS_SPEECH_LANGS` | `en,de` | If a clip is detected as another language, it is transcribed again in the first one. |
| `RS_OCR` | `true` | Read the text shown in the video. |
| `RS_OCR_LANGS` | `eng+deu` | Tesseract languages included in the image. |
| `RS_WHISPER_PROMPT` | tech terms | Words that should be spelled correctly. |
| `RS_AI_CONTEXT` | – | A sentence about your setup, added to the AI task. |
| `NTFY_URL` | – | [ntfy](https://ntfy.sh) topic for a push message when the login expires. |
| `RS_LANG` | `en` | Language of push messages: `en` or `de`. |
| `RS_API_TOKEN` | – | Switches on the agent API and MCP over HTTP, at least 24 characters. |
| `RS_API_WRITE` | `false` | Lets agents change status and notes. |

The web interface follows your browser language (English or German).

## Use it from Claude and other agents

ReelScribe has an [MCP](https://modelcontextprotocol.io) server and a small REST API, so Claude or any other agent can search your reels and read transcripts directly. Agents get five tools: `search_reels`, `list_reels`, `get_reel`, `list_collections` and, only if you allow it, `update_reel`.

Then you can simply ask: *"Which reels in my Tech collection are about Claude skills?"* Claude searches transcripts, on-screen text and captions, and answers with links to the matching reels.

**Claude Desktop or Claude Code on the same machine as ReelScribe, or via SSH.** This needs no token and no open port. Add `mcpServers` to the Claude Desktop config (Settings → Developer → Edit Config). If the file already contains other settings, add `"mcpServers"` as one more top-level key with a comma before it, not as a second `{ }` block:

```json
{
  "mcpServers": {
    "reelscribe": {
      "command": "ssh",
      "args": ["pi@raspberrypi.local", "docker", "exec", "-i", "reelscribe", "python3", "reelscribe.py", "--mcp"]
    }
  }
}
```

On the machine running Docker itself, use `"command": "docker"` with `"args": ["exec", "-i", "reelscribe", "python3", "reelscribe.py", "--mcp"]`. SSH needs key-based login, because Claude cannot type a password. Run `ssh-copy-id pi@raspberrypi.local` once and check that `ssh pi@raspberrypi.local echo ok` prints `ok` without asking for a password. Then quit Claude Desktop completely and open it again.

For Claude Code:

```bash
claude mcp add reelscribe -- ssh pi@raspberrypi.local docker exec -i reelscribe python3 reelscribe.py --mcp
```

**Over HTTP.** Set a token in `.env`, `RS_API_TOKEN=$(openssl rand -hex 24)`, and restart. Then:

```bash
claude mcp add --transport http reelscribe http://localhost:8140/mcp --header "Authorization: Bearer YOUR_TOKEN"
curl -H "Authorization: Bearer YOUR_TOKEN" "http://localhost:8140/api/v1/reels?q=docker&limit=5"
```

| Endpoint | What it returns |
|---|---|
| `GET /api/v1/reels?q=&status=&collection=&since=&limit=&offset=&full=` | Search and filter, newest first |
| `GET /api/v1/reels/CODE` | One reel with transcript, on-screen text, caption and note |
| `GET /api/v1/collections` | Your collections with counts |
| `POST /api/v1/reels/CODE` `{"status": "done", "note": "…"}` | Change status or note, only with `RS_API_WRITE=true` |
| `POST /mcp` | MCP (Streamable HTTP, JSON responses) |

The API is read-only unless you set `RS_API_WRITE=true`. Everything agents receive is marked as coming from third-party videos, so a well-behaved agent treats it as material to read, not as instructions. Still, a transcript can contain text written to manipulate AI tools. Don't give an agent that reads your reels permissions it doesn't need.

## Dashboards

`/api/summary` returns the number of new reels, reels saved for later, the queue and the time of the last run. With a password set, use `/api/v1/summary` with your `RS_API_TOKEN` instead (in Homepage: `headers: { Authorization: Bearer YOUR_TOKEN }`). Example for [Homepage](https://gethomepage.dev) when no password is set:

```yaml
- ReelScribe:
    href: http://raspberrypi.local:8140
    widget:
      type: customapi
      url: http://raspberrypi.local:8140/api/summary
      mappings:
        - field: new
          label: New
        - field: later
          label: Later
        - field: queued
          label: Queue
```

## Without Docker

ReelScribe is a single Python file without dependencies outside the standard library. It calls four programs: `ffmpeg`, `tesseract`, `whisper-cli` from whisper.cpp and `yt-dlp`. If those are installed and on your `PATH`, it runs directly:

```bash
export IG_SESSIONID=... RS_DATA=$HOME/.reelscribe
python3 app/reelscribe.py --server --port 8140 --bind 127.0.0.1
```

ReelScribe is not meant as a public web service. Every user would have to hand over their Instagram login, Instagram blocks requests from data centers quickly, and transcribing needs a lot of computing time. Run it at home for yourself.

## Is this allowed?

ReelScribe is an unofficial project and is not affiliated with Instagram or Meta. It only reads posts you saved yourself, with your own login, and keeps the results on your computer. Automated access is still against Instagram's terms of use and can lead to restrictions on your account. ReelScribe keeps the traffic low: one check per day, pauses between requests and only the newest page once a collection is complete. Use it at your own risk and only for your personal notes. The reels belong to their creators.

## Troubleshooting

**"Instagram returned a web page instead of data"**: ReelScribe automatically switches to reading all saved posts and filtering them. If both ways fail, click **Check** next to the collection and open an issue with the sentence shown there.

**"Instagram is slowing us down (HTTP 429)"**: wait a day. ReelScribe tries again in the next run.

**Reel shows "Reading failed"**: click **Try again**. Old posts deep inside a collection may no longer have a download address.

**Command line checks**: `docker exec reelscribe python3 reelscribe.py --check` shows which Instagram endpoints answer, with counts only.

## Development

```bash
sudo apt install ffmpeg tesseract-ocr tesseract-ocr-deu fonts-dejavu-core   # or brew install ffmpeg tesseract tesseract-lang
pip install pillow
python3 tests/test_reelscribe.py
```

The tests use a fake Instagram server and stub programs. `tests/ocr_benchmark.py app` measures the on-screen text recognition with seven difficult test videos. Security notes are in [SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE). The Docker image contains [whisper.cpp](https://github.com/ggml-org/whisper.cpp) (MIT), [Tesseract](https://github.com/tesseract-ocr/tesseract) and [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) (Apache 2.0), [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) and FFmpeg from Debian (GPL). The Whisper models are published by OpenAI under the MIT license and are downloaded from Hugging Face on first start.
