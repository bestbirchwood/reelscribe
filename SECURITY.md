# Security

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting (Security → Report a vulnerability) instead of a public issue.

## What to know before you run it

- The Instagram session cookie in `.env` gives full access to your account. Keep the file private (`chmod 600 .env`).
- The web interface listens only on `127.0.0.1` by default. Set `RS_PASSWORD` before you open it to your home network, and never forward the port to the internet.
- Automated access is against Instagram's terms of use and can lead to account restrictions.

## Launch checklist

25 points, checked for version 1.1.2. Evidence refers to `app/reelscribe.py`, `docker-compose.yml` and the tests in `tests/test_reelscribe.py` (125 checks).

### Open or accepted points first

| # | Point | Status | Evidence |
|---|---|---|---|
| 21 | Sensitive data protected | ✗ partly | The session cookie lives unencrypted in `.env` / the container environment. Protection relies on file permissions. It is never logged (test “The cookie never appears in the log”) and never returned (test “Status never contains the cookie”). The temporary cookie file for yt-dlp has mode 600 and is deleted after use (tests). Videos are deleted right after reading (test “No videos, frames or WAVs left behind”). |
| 23 | HTTPS everywhere | ✗ accepted | The web interface speaks HTTP. It is meant for `localhost` or a home network. Behind an HTTPS reverse proxy the session cookie is marked `Secure` (test). All requests to Instagram and Hugging Face use HTTPS. |
| 25 | Dependencies monitored | ✓ partly | Dependabot checks GitHub Actions, the Docker base image and yt-dlp (`requirements.txt`) every week and raises alerts for known vulnerabilities (`.github/dependabot.yml`). whisper.cpp and tessdata_best are pinned in the `Dockerfile` and must be updated by hand; models are verified by checksum (`MODELS`). GitHub Actions are referenced by version tag, not by commit SHA. |

### All points

| # | Point | Status | Evidence |
|---|---|---|---|
| 1 | No secrets in the frontend | ✓ | `/api/status` only reports whether a cookie is set (test). |
| 2 | No secrets in Git | ✓ | `.env` and `data/` are in `.gitignore`; only `.env.example` without values is committed. |
| 3 | Database access from the client | – | SQLite is only used server-side. |
| 4 | Authentication enforced server-side | ✓ | Agent API and `/mcp` need a bearer token of at least 24 characters, compared in constant time; without `RS_API_TOKEN` they are switched off (tests “No token → 401”, “Wrong token → 401”, “Without RS_API_TOKEN the agent API is off”). MCP over stdio is only reachable for whoever can run `docker exec` on the host. Web UI: | With `RS_PASSWORD`, every `/api/*` route except login and health needs a valid session (tests “With password: data only after login”, “Changes need login”, “Made-up session → 401”). Without a password the service only answers on localhost and allowed hosts (test “Unknown host → 421”). |
| 5 | No IDOR | – | Single user, no foreign records. |
| 6 | Admin areas protected | – | No admin area. |
| 7 | No mass assignment | ✓ | Each endpoint accepts a fixed set of fields (tests “Extra field → 400”). |
| 8 | Passwords stored safely | ✓ | The password is only held in the environment and compared in constant time (`hmac.compare_digest`); minimum length 10 is enforced at start. |
| 9 | Sessions and cookies | ✓ | Random 256-bit token, `HttpOnly`, `SameSite=Strict`, 30 days, `Secure` behind HTTPS, logout ends the session (tests). |
| 10 | Brute-force protection | ✓ | 5 failed logins per IP and 30 overall per 15 minutes, then locked (test). |
| 11 | Bot protection | ✓ | 120 agent requests per minute and IP (test), 60 changes per minute and IP, “Check now” every 5 minutes, collection check once per minute (tests). |
| 12 | Server-side input validation | ✓ | Allow-lists for status and fields, note ≤ 2000 characters, body ≤ 4 KB, links only `instagram.com/NAME/saved/NAME/DIGITS` ≤ 300 characters, tick only true/false, at most 20 collections (tests). |
| 13 | No injection | ✓ | SQL only with placeholders; external programs only with argument lists, never through a shell; reel codes, collection ids and OCR languages are checked by regular expressions (tests). |
| 14 | No XSS | ✓ | The interface sets all text with `textContent`. Browser test with the caption `<img src=x onerror=alert(1)>`: no element created, no dialog, no errors. |
| 15 | Uploads restricted | – | No uploads. |
| 16–18 | Prices, payments, vouchers | – | Not applicable. |
| 19 | Prompt injection | ✓ partly | ReelScribe hands third-party text (transcripts, on-screen text, captions) to agents through MCP and `/api/v1`. Every response and every tool description marks it as untrusted data. The API is read-only by default; the only write tool, `update_reel`, can change status and note and nothing else, and only with `RS_API_WRITE=true` (tests “MCP tools (read-only by default)”, “MCP update_reel unavailable while read-only”). What an agent does with the text is up to the agent; the README warns not to give it more permissions than needed. |
| 20 | Expensive work limited | ✓ | One run at a time, `RS_PER_RUN` reels per run, processing window, `nice 19`, waits while the system load is high, memory limit 2 GB in `docker-compose.yml` (tests). |
| 21 | Sensitive data | ✗ | see above |
| 22 | Responses contain only what is needed | ✓ | No cookie, no stack traces in responses (only in the container log). |
| 23 | HTTPS | ✗ | see above |
| 24 | Security headers | ✓ | Agent requests with a foreign `Origin` are rejected, as the MCP specification requires (test). CSP, `frame-ancestors 'none'`, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, no CORS (test). Host header allow-list against DNS rebinding (test). |
| 25 | Dependencies and operations | ✓ partly | see above. Health check in the image, push message when the login expires (test). |

Further hardening: video and image URLs are only fetched from `*.cdninstagram.com` and `*.fbcdn.net` (SSRF test). Videos are limited to 150 MB, images to 20 MB, models to 3 GB with SHA1 check (test “Wrong checksum”). The container runs as user 1000 with a read-only file system, all capabilities dropped and `no-new-privileges`.
