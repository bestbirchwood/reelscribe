# Design system

Applies to the ReelScribe web UI (`app/index.html`, `app/app.css`, `app/app.js`).

## Colors

Dark only, two accents: lagoon for controls, cinnabar for warnings.

| Role | Token | Value | Use |
|---|---|---|---|
| Background | `--bg` | `#111317` | page |
| Field | `--feld` | `#181B21` | inputs, dialogs |
| Line | `--linie` | `#2A2E37` | dividers, borders |
| Text | `--text` | `#ECEAE6` | body, headings |
| Muted | `--leise` | `#A9A6A0` | secondary info, timestamps |
| Accent | `--lagoon` | `#3DB8B5` | main button, selected filter, focus |
| Warning | `--cinnabar` | `#EE6A45` | errors, failed processing |

Text on background ≥ 4.5:1. No cream or beige.

## Type

- System fonts: `-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif`. Nothing loaded from other servers.
- Body 16 px, line height 1.6. H1 28 px, H2 19 to 20 px, written normally.

## Layout

- Content up to 900 px wide, 24 px side padding
- Reels as rows with a bottom line (`.eintrag`), not as cards
- Filters as plain buttons, the selected one in lagoon

## Components

| Component | Rule |
|---|---|
| Button | at least 44 px high, text instead of icons, radius 6 px; main action filled lagoon |
| Field | at least 44 px high, always with a visible label |
| Checkbox | inside a 44 px label (`.haken`) |
| Dialog | `--feld` background, 1 px line, radius 8 px |
| Status | as words (“queued”, “failed”), never pulsing dots |

## Usability (UX laws)

| Law | Rule here |
|---|---|
| Hick | one main action per view (“Check now”), rare options in settings |
| Fitts | large, close targets; main button in the header |
| Jakob | search on top, filters below, list as expected |
| Miller | at most 5 to 7 things at once; long texts collapsed |
| Doherty | react within 400 ms; long work says in words that it is running |
| Proximity | author, date and status grouped in the row head |
| Similarity | all reels look the same, all warnings use cinnabar |
| Visual hierarchy | the author and the matching text come first |
| Progressive disclosure | transcript and on-screen text behind `details` |
| Recognition over recall | status filters as buttons, collections from a list |
| Von Restorff | only the main button is filled |
| Goal gradient | show progress of the queue in the status line |
| Tesler | sensible defaults; only the cookie is required |
| Postel | tolerant with pasted links (spaces, tracking parameters), strict and uniform in output |

## Never

Arrows on buttons, `·` between words, eyebrows, emojis or decorative icons, glows and gradients, pills above headings, numbered sections without real order, scroll fade-ins, invented numbers, two-word sentences.

## Known deviations

Some secondary texts (row head, hints, status line) use 14 to 15 px. They should move to 16 px in the next design pass.

## Before handing over

1. Look at 390 px and 1280 px
2. Measure click targets and font sizes
3. Use it with the keyboard only: every focus visible
4. Go through the UX laws above
