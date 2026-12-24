#!/usr/bin/env python3
"""題と要点だけを、根拠の事実に当てる検査の材料を作る。手順は docs/stages/07-slide-spec.md の「題と要点だけを事実に当てる」。

使い方:
  python3 tools/points_brief.py <資料のディレクトリ> --chapter ch2 [--out <ファイル>]

- 章のスライドごとに、題、要点、出どころと、根拠の事実だけを並べる。中身の文とノートは入れない。
  中身に条件が書いてあると、要点の広すぎる言い方を見逃すためである。
- 題か要点に出る語の定義を、あわせて入れる。--out の既定は <資料のディレクトリ>/work/points/<章のID>.yaml である。
"""
import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chapter_brief  # noqa: E402
import check as C  # noqa: E402

FACT_KEYS = ("id", "statement", "quote", "qualifiers")


def build(root, chapter):
    doc = chapter_brief.build(root, chapter)
    deck = C.Deck(root)
    facts = {f["id"]: {k: f[k] for k in FACT_KEYS if f.get(k)} for f in doc["facts"]}
    rows, seen = [], set()
    for s in doc["slides"]:
        used = dict.fromkeys(C.as_list((s.get("proof") or {}).get("facts")) + C.as_list(s.get("evidence")))
        rows.append({"id": s["id"], "題": s.get("title"), "要点": C.story_point(deck, s)[0], "出どころ": s.get("provenance"),
                     "事実": [dict(facts[i]) for i in used if i in facts]})
        seen.add(f"{s.get('title')} {rows[-1]['要点']}")
    text = "\n".join(sorted(seen))
    terms = [{"語": t["term"], "定義": t["definition"]} for t in doc["terms"] if t.get("definition") and t["term"] in text]
    return {"slides": rows, "terms": terms}


def main():
    ap = argparse.ArgumentParser(description="題と要点だけを事実に当てる検査の材料を作る")
    ap.add_argument("deck")
    ap.add_argument("--chapter", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    out = a.out or Path(a.deck) / "work" / "points" / f"{a.chapter}.yaml"
    doc = build(a.deck, a.chapter)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# 題と要点と、根拠の事実(tools/points_brief.py が作った。直さない)\n"
                   + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    print(f"{out} に書いた(スライド {len(doc['slides'])}枚)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
