"""CSV -> words.json, run by hand on Windows whenever data/words_source_v1.csv changes.

Computes english_normalized at build time (never at runtime) and assigns each
word a stable id keyed on (spanish, english), persisted in tools/word_ids.json.
Adding a word mid-file must never renumber an existing word -- every stored
progress record on the phone points at an id, and a shifted id silently
corrupts that history.
"""

import csv
import json
import os

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TOOLS_DIR)
SOURCE_CSV = os.path.join(ROOT_DIR, "data", "words_source_v1.csv")
COLLISIONS_TXT = os.path.join(ROOT_DIR, "data", "collisions_v1.txt")
WORDS_JSON = os.path.join(ROOT_DIR, "words.json")
ID_MAP_JSON = os.path.join(TOOLS_DIR, "word_ids.json")

STRIP_PREFIXES = ("to ", "a ", "an ", "the ")


def normalize_english(english: str) -> str:
    e = english.strip().lower()
    for prefix in STRIP_PREFIXES:
        if e.startswith(prefix):
            return e[len(prefix):]
    return e


def load_id_map() -> dict:
    if os.path.exists(ID_MAP_JSON):
        with open(ID_MAP_JSON, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_id_map(id_map: dict) -> None:
    with open(ID_MAP_JSON, "w", encoding="utf-8") as f:
        json.dump(id_map, f, ensure_ascii=False, indent=2, sort_keys=True)


def id_key(spanish: str, english: str) -> str:
    return f"{spanish}::{english}"


def write_collision_report(rows: list) -> None:
    def groups_by(field):
        seen = {}
        for r in rows:
            seen.setdefault(r[field], []).append(r["spanish"])
        return {k: v for k, v in seen.items() if len(v) > 1}

    by_normalized = groups_by("english_normalized")
    by_spanish = {}
    for r in rows:
        by_spanish.setdefault(r["spanish"], []).append(r["english"])
    by_spanish = {k: v for k, v in by_spanish.items() if len(v) > 1}

    lines = []
    lines.append(f"Collision report for {os.path.basename(SOURCE_CSV)}")
    lines.append("")
    lines.append(f"== Duplicate english_normalized ({len(by_normalized)} groups) ==")
    for norm, spanish_words in sorted(by_normalized.items()):
        lines.append(f'  "{norm}": {", ".join(spanish_words)}')
    lines.append("")
    lines.append(f"== Duplicate spanish ({len(by_spanish)} groups) ==")
    for spanish, glosses in sorted(by_spanish.items()):
        lines.append(f'  "{spanish}": {", ".join(glosses)}')
    lines.append("")

    with open(COLLISIONS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"collisions: {len(by_normalized)} english_normalized groups, {len(by_spanish)} spanish groups")


def main() -> None:
    with open(SOURCE_CSV, encoding="utf-8") as f:
        source_rows = list(csv.DictReader(f))

    rows = []
    for r in source_rows:
        rows.append({
            "spanish": r["spanish"].strip(),
            "english": r["english"].strip(),
            "english_normalized": normalize_english(r["english"]),
            "part_of_speech": r["part_of_speech"].strip(),
            "gender": r["gender"].strip() or None,
            "frequency_rank": int(r["frequency_rank"]),
            "notes": r["notes"].strip() or None,
        })

    write_collision_report(rows)

    id_map = load_id_map()
    next_id = max(id_map.values(), default=0) + 1
    words = []
    for r in rows:
        key = id_key(r["spanish"], r["english"])
        if key not in id_map:
            id_map[key] = next_id
            next_id += 1
        words.append({
            "id": id_map[key],
            "spanish": r["spanish"],
            "english": r["english"],
            "english_normalized": r["english_normalized"],
            "part_of_speech": r["part_of_speech"],
            "gender": r["gender"],
            "frequency_rank": r["frequency_rank"],
            "notes": r["notes"],
            "active": True,
        })
    save_id_map(id_map)

    words.sort(key=lambda w: w["frequency_rank"])

    output = {
        "schema_version": 1,
        "generated_from": "words_source_v1.csv",
        "words": words,
    }
    with open(WORDS_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"wrote {len(words)} words to {os.path.relpath(WORDS_JSON, ROOT_DIR)}")


if __name__ == "__main__":
    main()
