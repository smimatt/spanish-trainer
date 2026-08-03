# Spanish Trainer

Offline tap-to-match Spanish vocabulary trainer. Single-file PWA — no server, no
database. Two columns of tiles (English / Spanish), tap matching pairs. Built
to drill the 500 most frequent Spanish nouns and verbs into long-term memory.

## Run locally

The app fetches `words.json` at startup, so opening `index.html` directly via
`file://` won't work in most browsers (`fetch` is blocked for local files).
Serve it over HTTP instead:

```
python -m http.server 8000
```

then open `http://localhost:8000/index.html`.

## Rebuild the vocabulary

Edit `data/words_source_v1.csv` (columns: `spanish, english, part_of_speech,
gender, frequency_rank, notes`), then run:

```
cd tools
python build_words.py
```

This regenerates `words.json` and `data/collisions_v1.txt`. Word ids are
stable across rebuilds via `tools/word_ids.json` — never delete that file;
doing so would silently disconnect every stored progress record from its word.

## Deploy (GitHub Pages)

1. Push this repo to GitHub.
2. Repo **Settings → Pages → Deploy from a branch** → `main`, root (`/`).
3. The app is live at `https://<username>.github.io/<repo-name>/`.

## Install on iPhone

1. Open the GitHub Pages URL in **Safari** — only Safari can add a site to
   the home screen on iOS; Chrome can't.
2. **Share → Add to Home Screen.**
3. Launch from the home screen icon. It should open standalone (no address
   bar, no browser chrome). If you see browser chrome, `display: standalone`
   in `manifest.json` didn't take.
4. Turn on airplane mode, force-quit, and relaunch from the home screen to
   confirm it works fully offline.

## Back up your progress

Progress lives only in this device's browser storage — there is no server
and no sync. Use **Export Progress** in Settings regularly; that export is
your only backup. **Import Progress** merges an exported file into current
progress rather than overwriting it, so importing an old backup can't erase
newer progress.
