# Spanish Trainer — Ideas Backlog

Running backlog of feature ideas, improvements, and things noticed but not yet built.
Append-only — nothing here gets removed, only marked done when it ships in a version.

## Roadmap (seeded from spec v1.0.0, single-file/offline PWA)

**v1.1.0 — Spaced repetition.** Turn `consecutive_correct` and the attempt log into a real SM-2 or Leitner schedule so words resurface at expanding intervals. The progress shape already holds everything this needs; it's a scheduling function plus a change to 3A.

**v1.2.0 — Progress and streaks.** Words mastered, daily streak, accuracy trend, a heatmap of which frequency bands are solid.

**v1.3.0 — Audio.** Pronunciation on tile tap via the Web Speech API, which is built into Safari and needs no files. Listening is where most self-taught Spanish falls down.

**v1.4.0 — Vocabulary expansion.** 500 → 1,000 → 2,000 words. Pure data work; the app doesn't change.

**v2.0.0 — Memory training.** Mind-mapping and visual-mnemonic ideas, made concrete: a semantic-cluster mode drilling by association web (kitchen, travel, emotions) instead of by frequency, plus an image or keyword-link mnemonic field on each word. MAJOR bump because it changes what a "round" is.

**v3.0.0 — The database, if you still want it.** Add the archived FastAPI/Postgres backend behind the same UI, with the client syncing its local store when online. `words.json` and the progress object were shaped to make this a port, not a rewrite. Do this when you want cross-device sync or real queries over your learning history — not before.

**Later:** sentence-level cloze, conjugation drills, adjectives and adverbs beyond the noun/verb core.

## Notes surfaced during the v1.0.0 data build (Change Set 1)

- The source frequency list (OpenSubtitles-derived, CC-BY-SA-3.0, via `doozan/spanish_data`) contains a handful of high-frequency interjections, honorifics, and set-phrase fragments that don't fit the noun/verb frame cleanly: `adiós`, `don`, `señorito`, `a través (de)`, `por supuesto`, plus a few automated-tagger mistakes (`te`, `mi`, `mía` tagged as nouns) and a handful of vulgar/coarse entries (`puta`, `joder`, `mierda`, `culo`, `carajo`) that are genuinely frequent in subtitle dialogue but not worth teaching as core vocabulary. All were excluded from the 500. A future version could add an "interjections & set phrases" category to pick some of these back up deliberately (`adiós`, `por supuesto`, `de nada`, etc.) rather than as accidental noun/verb entries.
- `loco`, `malo`, and `viejo` were kept as nouns (substantivized adjectives: "the crazy one," "the bad guy," "the old man") rather than dropped, since that's a legitimate and common nominal use in Spanish — flagging in case that reads as scope creep on a strict noun/verb reading of the spec.

## Notes surfaced during Change Set 5 (PWA / offline)

- `icons/icon-192.png` and `icons/icon-512.png` are placeholders (dark tile, green outline, "Ñ") generated to unblock the manifest/PWA build — not real branding. Swap them for a real logo whenever Matt wants one; nothing else in the app depends on their exact appearance.
- Settings (Export/Import/storage warning) is currently only reachable from the session-summary screen (via "X to exit" or finishing 10 rounds), not from the header during an active board, to keep the header pixel-faithful to the reference screenshot (X, progress bar, round counter only). Revisit if that turns out to be inconvenient in practice.
