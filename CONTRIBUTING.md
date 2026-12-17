# Contributing

Thanks for helping. A few rules keep ReelScribe small and safe:

1. **No new Python dependencies.** The server uses only the standard library, so it runs anywhere.
2. **Every change comes with a test** in `tests/test_reelscribe.py`. Run `python3 tests/test_reelscribe.py` before you open a pull request.
3. **Texts in both languages.** New messages go into `MSG` in `app/reelscribe.py` and into both dictionaries in `app/app.js`.
4. **Nothing leaves the user's machine** except requests to Instagram and the one-time model download.
5. **Never log or return the Instagram cookie.**

Instagram changes its internal endpoints from time to time. If ReelScribe stops working, please open an issue with the output of `docker exec reelscribe python3 reelscribe.py --check`. It contains status codes and counts only.
