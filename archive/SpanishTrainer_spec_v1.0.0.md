# Spanish Trainer — Build Spec v1.0.0

**Base file:** none — new project
**Output:** `spanish-trainer/` project folder (see Change Set 0)
**Version bump:** MAJOR — initial release, `v1.0.0`
**Phase:** 1 of 3 (see Roadmap at end)
**Applies after:** nothing — this is the first build

---

## 0. Read This First

This spec builds **one screen and one game loop**. Nothing else.

The screen is a tap-to-match vocabulary drill, modeled on Duolingo's "Tap the matching pairs" exercise: two columns of tiles, English on the left, Spanish on the right, in scrambled order. The player taps one tile from each column. Correct pairs clear. Wrong pairs flash red and reset. When the board is empty, it refills with new words.

The point of the app is vocabulary volume — getting the ~1,000 most common Spanish nouns and verbs into long-term memory. Everything else (spaced repetition, mind mapping, visual mnemonics, audio) is deliberately out of scope for v1.0.0 and lives in the Roadmap section.

**Critical invariant — do not break this:**
> A round must never contain two words that could legitimately pair with the same tile. If the board holds both `salir` and `irse`, both glossed "to leave," the player can make a correct pairing that the app scores as wrong. That single bug destroys trust in the whole app faster than any other. The dedupe rules in Change Set 3B are not optional polish; they are the correctness core of the round builder.

---

## 1. Stack — and why

| Layer | Choice | Why this one |
|---|---|---|
| Database | **PostgreSQL on Railway** | Railway provisions Postgres in one click and injects `DATABASE_URL` automatically. Real relational DB from day one, so the attempt-history tables that spaced repetition will need in Phase 2 already exist. |
| Backend | **Python + FastAPI** | Small, readable, and the auto-generated docs at `/docs` let you poke every endpoint in a browser without writing a test client. Deploys to Railway with a one-line start command. |
| Frontend | **Plain HTML + CSS + vanilla JavaScript**, served by FastAPI | No build step, no `npm`, no framework to learn. One `index.html` you can open and read. Works in the phone browser, which is where this will actually get used. |
| Hosting | **Railway** — one service, one Postgres plugin | Already where you are. |

**Deliberately not used in v1.0.0:** React, any bundler, any ORM migration framework, any auth provider. Each of those is a real tool with a real reason to exist, and each one is a thing to debug that isn't the game loop.

**Windows note:** everything here runs on Windows natively. No Mac required, no native app. It's a web app that works in mobile Safari and Chrome, so it's usable on the phone without an App Store account.

---

## 2. Folder Structure

Confirm this structure before writing any code.

```
spanish-trainer/
├── README.md                        # setup + run instructions
├── SpanishTrainer_changes.md        # dated version log — append only
├── SpanishTrainer_ideas.md          # running backlog — append only
├── archive/                         # superseded versions live here forever
├── requirements.txt
├── Procfile                         # Railway start command
├── .env.example                     # DATABASE_URL placeholder, never commit .env
├── .gitignore
├── backend/
│   ├── main.py                      # FastAPI app, routes, static file serving
│   ├── db.py                        # connection pool, schema init
│   ├── round_builder.py             # word selection + the anti-ambiguity guard
│   └── seed.py                      # one-shot loader for the word list
├── data/
│   └── words_seed_v1.csv            # the vocabulary
└── frontend/
    ├── index.html
    ├── app.js
    └── styles.css
```

---

## Change Set 0 — Project Scaffolding

**0A.** Create the folder structure above, including the empty `archive/` folder.

**0B.** Create `SpanishTrainer_changes.md` with the first entry:

```markdown
# Spanish Trainer — Change Log

## v1.0.0 — [date]
Initial release. Tap-to-match vocabulary drill.
- Postgres schema: words, users, sessions, attempts, user_word_stats
- FastAPI backend with round builder and attempt logging
- Vanilla JS frontend, dark theme, 5-pair matching board
- Seeded with the 500 most frequent Spanish nouns and verbs
```

**0C.** Create `SpanishTrainer_ideas.md` seeded with the Roadmap items from the end of this spec. Anything that surfaces mid-build and is not in this spec gets appended here — not built.

**0D.** Create `.gitignore` covering `.env`, `__pycache__/`, `*.pyc`, `.venv/`.

---

## Change Set 1 — Database Schema

Write the schema in `backend/db.py` as idempotent `CREATE TABLE IF NOT EXISTS` statements, executed on app startup. No migration framework in v1.0.0.

**1A. `words`** — the vocabulary master table.

| Column | Type | Notes |
|---|---|---|
| `id` | SERIAL PK | |
| `spanish` | TEXT NOT NULL | the word as displayed, e.g. `nadar` |
| `english` | TEXT NOT NULL | primary gloss, e.g. `to swim` |
| `english_normalized` | TEXT NOT NULL | lowercased, articles and "to " stripped — the collision key |
| `part_of_speech` | TEXT NOT NULL | `noun` \| `verb` |
| `gender` | TEXT NULL | `m` \| `f` \| NULL — nouns only |
| `frequency_rank` | INTEGER NOT NULL | 1 = most common. Drives difficulty. |
| `notes` | TEXT NULL | e.g. "false friend: does not mean 'embarrassed'" |
| `active` | BOOLEAN DEFAULT TRUE | lets you retire a bad entry without deleting history |
| `created_at` | TIMESTAMPTZ DEFAULT NOW() | |

Index on `frequency_rank` and on `english_normalized`.

**1B. `users`** — single user for now, but the column exists everywhere so multi-user later is not a rewrite.

`id` SERIAL PK, `email` TEXT UNIQUE, `display_name` TEXT, `created_at` TIMESTAMPTZ.
Seed exactly one row: `id=1`, your email. v1.0.0 has no login; the frontend hardcodes `user_id=1`.

**1C. `sessions`** — one row per time you open the app and play.

`id` SERIAL PK, `user_id` FK, `started_at` TIMESTAMPTZ DEFAULT NOW(), `ended_at` TIMESTAMPTZ NULL, `rounds_completed` INTEGER DEFAULT 0.

**1D. `attempts`** — one row per tap-pair the player commits. This is the raw event log, and it is what Phase 2's spaced repetition will be built from. Never aggregate it away.

`id` SERIAL PK, `session_id` FK, `user_id` FK, `word_id` FK, `correct` BOOLEAN NOT NULL, `response_ms` INTEGER NULL, `created_at` TIMESTAMPTZ DEFAULT NOW().

**1E. `user_word_stats`** — rolling per-word summary, updated on every attempt.

`user_id` + `word_id` composite PK, `times_seen` INT, `times_correct` INT, `times_wrong` INT, `last_seen_at` TIMESTAMPTZ, `consecutive_correct` INT.

`consecutive_correct` is the field Phase 2 turns into an interval. In v1.0.0 it only feeds the review-mix rule in 3A.

---

## Change Set 2 — Seed Data

**2A.** Build `data/words_seed_v1.csv` with columns: `spanish,english,english_normalized,part_of_speech,gender,frequency_rank,notes`.

Content: the **500 most frequent Spanish nouns and verbs**, ranked. Source the ranking from a published frequency list (Davies' *A Frequency Dictionary of Spanish*, or an open corpus-derived list such as the OpenSubtitles or CREA frequency data). Do not invent the ranking order — the ranking is the entire value of the list, and a made-up order teaches the wrong 500 words.

Rules for building the CSV:

- Verbs stored as infinitives, glossed with "to " — `nadar` → `to swim`.
- Nouns stored bare with `gender` filled — `piscina` / `f` / `pool`. Do not put "la" in the `spanish` field; it makes the tile text inconsistent with the verbs.
- **One gloss per row.** If a Spanish word has several common meanings, pick the most frequent one and put the others in `notes`. Multiple glosses in one field make the tile unreadable.
- `english_normalized` = `english` lowercased, with a leading `to `, `a `, `an `, or `the ` stripped. This is generated at seed time, not at query time.

**2B.** Before loading, run a **collision report** over the CSV: group by `english_normalized` and print every group with more than one row; do the same grouped by `spanish`. Expect real hits here — *to leave* (`salir`, `dejar`, `irse`), *to know* (`saber`, `conocer`), *to be* (`ser`, `estar`), *time* (`tiempo`, `vez`), *people* (`gente`, `personas`). **Do not delete these rows.** They are legitimate vocabulary and the player needs them. They are the exact input the guard in 3B exists to handle. Print the report, save it as `data/collisions_v1.txt`, and move on.

**2C.** Write `backend/seed.py` to load the CSV into `words`, idempotent on `(spanish, english)` so re-running it doesn't duplicate. Run it once against the Railway Postgres after first deploy.

---

## Change Set 3 — Round Builder (`backend/round_builder.py`)

This is the module that decides which 5 pairs appear on the board. It is the only genuinely tricky code in v1.0.0.

**3A. Selection rule.** Given `user_id` and `size=5`:

1. Pull the **review pool**: active words where `user_word_stats.times_wrong > 0` and `consecutive_correct < 2`, ordered by `last_seen_at` ascending. Take up to 2.
2. Pull the **new pool**: active words with no `user_word_stats` row for this user, ordered by `frequency_rank` ascending. Take enough to fill to `size`.
3. If the new pool is exhausted, backfill from words with the lowest `consecutive_correct`, then oldest `last_seen_at`.

So a typical board is 3 new words and 2 you've previously missed. Frequency rank ordering means you learn the highest-value words first, which is the whole reason `frequency_rank` is a required column.

**3B. The ambiguity guard — build this before the UI, and unit-test it.**

Select candidates one at a time into the round. **Reject** a candidate if either is already true of a word in the round:

- its `english_normalized` matches, or
- its `spanish` matches.

On rejection, skip it and pull the next candidate. If the pools run dry before reaching `size`, return a smaller round rather than shipping an ambiguous one — a 4-pair board is fine, a board that punishes a correct answer is not.

**Why this matters, concretely:** without the guard, a board containing `salir` and `dejar` shows one tile reading *to leave*. The player taps *to leave* + `dejar`. That is a correct answer in Spanish. The app flashes red. The player now distrusts every red flash the app produces, and the app's core feedback signal is worthless. Test this case explicitly.

**3C. Shuffle.** Shuffle the English column and the Spanish column **independently**, then verify no tile sits at the same index as its own pair. If any does, reshuffle. Aligned rows let the player pattern-match on position instead of meaning.

**3D. Response shape.**

```json
{
  "round_id": "uuid-v4",
  "pairs": [{"word_id": 42, "spanish": "nadar", "english": "to swim"}],
  "english_order": [42, 17, 8, 91, 33],
  "spanish_order": [8, 91, 42, 33, 17]
}
```

The client holds the full answer key. That is a deliberate v1.0.0 tradeoff: it makes the board instant with zero round-trips, and the only thing cheatable is your own vocabulary practice. Revisit if this ever becomes multi-user with scores.

---

## Change Set 4 — API (`backend/main.py`)

| Method | Route | Does |
|---|---|---|
| GET | `/api/health` | returns `{"ok": true, "word_count": N}` — first thing to hit after deploy |
| POST | `/api/session` | opens a session, returns `session_id` |
| GET | `/api/round?user_id=1&size=5` | returns a round per 3D |
| POST | `/api/attempt` | body: `session_id`, `word_id`, `correct`, `response_ms`. Inserts into `attempts` and upserts `user_word_stats` in one transaction. |
| POST | `/api/session/{id}/end` | stamps `ended_at`, sets `rounds_completed` |
| GET | `/` | serves `frontend/index.html` |

Every endpoint returns JSON errors with a real HTTP status. No silent failures — if the round builder can't build a round, say so.

---

## Change Set 5 — Frontend

**5A. Layout** (`index.html`, `styles.css`) — match the reference screenshot:

- Dark background (`#131f24` body, `#1c2b32` tiles), rounded tiles with a 2px border, generous vertical spacing.
- Header: an X to exit, a segmented progress bar, and a round counter.
- Title: **Tap the matching pairs**
- Two columns, 5 rows, full-width tiles. Tile text centered, ~18px, high contrast.
- Mobile-first: this gets used on a phone. Tiles must be at least 44px tall for thumb taps.

**5B. Tile states** — five, and they must be visually distinct:

| State | Look |
|---|---|
| default | dark fill, grey border |
| selected | blue border + subtle blue fill |
| correct | green border + green fill, then fades out over ~300ms and locks empty |
| wrong | red border + red fill, ~600ms, then returns to default |
| cleared | invisible but holding its space, so the board doesn't jump |

That last one matters more than it sounds. If cleared tiles collapse, the remaining tiles slide under the player's finger mid-tap.

**5C. Interaction loop** (`app.js`):

1. Tap a tile → it becomes `selected`. Tapping it again deselects.
2. Tapping a second tile **in the same column** moves the selection to the new tile — it does not attempt a match.
3. Tapping a tile in the **opposite column** commits an attempt:
   - **Match** → both go `correct`, then `cleared`. `POST /api/attempt` with `correct: true`.
   - **No match** → both go `wrong`, then both return to `default` and deselect. `POST /api/attempt` with `correct: false`. The pair stays on the board and must still be solved.
4. Measure `response_ms` from first tap to commit and send it. You will want that data later and it is free to collect now.
5. When all pairs are `cleared` → brief pause, then `GET /api/round` and repaint with new words.

**Interpretation flag:** your description said the board "reloads with new words if you do it incorrectly." Two readings are possible — refill immediately on any mistake, or keep the pair on the board until solved and only refill on a cleared board. **This spec implements the second**, because a wrong answer you're forced to correct is the moment the word actually sticks; swapping in fresh words on a miss lets you skip the hardest ones. If you want the first behavior, that's a one-line change in step 3 and a MINOR bump — say so and it flips.

**5D. Progress bar.** Fills by rounds completed toward a session goal of 10. On completion, show a plain summary: rounds done, words seen, accuracy. No confetti in v1.0.0.

**5E. Error handling.** If any fetch fails, show an inline banner — "Couldn't load words. Retry." — and a retry button. Never leave a blank board with no explanation.

---

## Change Set 6 — Railway Deployment

**6A.** `requirements.txt`: `fastapi`, `uvicorn[standard]`, `psycopg[binary]`, `python-dotenv`.

**6B.** `Procfile`: `web: uvicorn backend.main:app --host 0.0.0.0 --port $PORT`

Railway supplies `$PORT`. Hardcoding 8000 is the single most common reason a Railway deploy builds fine and then serves nothing.

**6C.** Add the Postgres plugin in Railway. It injects `DATABASE_URL` — read it from the environment, never commit it. `.env.example` documents the variable name only.

**6D.** After first deploy: hit `/api/health`, confirm `word_count` is 0, run the seed, hit it again, confirm 500.

---

## 7. Summary Table

| File | Change |
|---|---|
| `SpanishTrainer_changes.md` | NEW — v1.0.0 entry |
| `SpanishTrainer_ideas.md` | NEW — seeded from Roadmap |
| `.gitignore`, `.env.example` | NEW |
| `requirements.txt`, `Procfile` | NEW — Railway config |
| `backend/db.py` | NEW — 5 tables, idempotent init |
| `backend/round_builder.py` | NEW — selection + ambiguity guard + shuffle |
| `backend/seed.py` | NEW — CSV loader + collision report |
| `backend/main.py` | NEW — 6 routes, static serving |
| `data/words_seed_v1.csv` | NEW — 500 ranked nouns and verbs |
| `data/collisions_v1.txt` | NEW — output of 2B, kept for reference |
| `frontend/index.html` | NEW — board markup |
| `frontend/styles.css` | NEW — dark theme, 5 tile states |
| `frontend/app.js` | NEW — interaction loop, API calls |
| `README.md` | NEW — local run + deploy steps |

---

## 8. Post-Build Verification Checklist

Do not call v1.0.0 done until every line passes.

**Data**
- [ ] `/api/health` reports `word_count: 500`
- [ ] Every row has a non-null `english_normalized`; every noun has a gender; every verb gloss starts with "to "
- [ ] `data/collisions_v1.txt` exists and is non-empty

**Round builder — the part most likely to be wrong**
- [ ] 20 consecutive rounds contain zero duplicate `english_normalized` values
- [ ] 20 consecutive rounds contain zero duplicate `spanish` values
- [ ] Force-test: temporarily restrict the pool to `salir`, `dejar`, `irse`, `saber`, `conocer`, `ser`, `estar` and confirm the builder returns a short round rather than an ambiguous one
- [ ] No tile ever appears at the same row index as its pair
- [ ] First-ever round for a fresh user pulls the lowest `frequency_rank` words

**Game loop**
- [ ] Correct pair → green → clears, and the layout does not shift
- [ ] Wrong pair → red → both reset, and the pair is still solvable
- [ ] Tapping two tiles in the same column moves the selection instead of scoring a miss
- [ ] Clearing all 5 loads a new round with words not in the previous round
- [ ] A missed word reappears within the next 3 rounds

**Data capture**
- [ ] Every tap-commit writes exactly one `attempts` row — no duplicates on double-tap
- [ ] `user_word_stats.times_seen` equals the `attempts` count for that word
- [ ] `response_ms` is populated and plausible (>200, <60000)

**Deploy**
- [ ] Loads on the phone browser; tiles are thumb-sized and text doesn't wrap awkwardly
- [ ] Survives a Railway redeploy with data intact
- [ ] Killing the network mid-round shows the error banner, not a blank screen

---

## 9. Roadmap — seed `SpanishTrainer_ideas.md` with these

**v1.1.0 — Spaced repetition.** Turn `consecutive_correct` and `attempts` into a real SM-2 or Leitner schedule so words resurface at expanding intervals. The tables already hold everything this needs; it's a scheduling function plus a change to 3A.

**v1.2.0 — Progress and streaks.** Words-mastered count, daily streak, accuracy trend, a heatmap of which frequency bands are solid.

**v1.3.0 — Audio.** TTS pronunciation on tile tap. Listening is where most self-taught Spanish falls down.

**v2.0.0 — Memory training.** Your mind-mapping and visual-mnemonic ideas. Concretely: a semantic-cluster mode that drills words by association web (kitchen, travel, emotions) rather than by frequency, plus an image-mnemonic field on `words` so a picture or a keyword-link story attaches to each entry. This is a MAJOR bump because it changes what a "round" is.

**Later:** sentence-level cloze, conjugation drills, adjectives and adverbs beyond the noun/verb core, multi-user, native app wrapper.

---

## 10. Build Sequence

Build and test in this order. Do not move to the next until the current one is verified.

1. Change Set 0 + 1 — scaffolding and schema. Verify tables exist.
2. Change Set 2 — seed data. Verify 500 rows and the collision report.
3. Change Set 3 — round builder, **with unit tests for the ambiguity guard**, tested from the Python shell before any UI exists.
4. Change Set 4 — API. Verify every route in FastAPI's `/docs`.
5. Change Set 5 — frontend. This is the first point at which you should see a playable board.
6. Change Set 6 — Railway deploy.

Step 3 before step 5 is the important ordering. The round builder is the part that can be subtly wrong in a way the UI will happily hide.
