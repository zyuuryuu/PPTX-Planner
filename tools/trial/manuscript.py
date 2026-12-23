#!/usr/bin/env python3
"""試作: 図の型のデータの代わりに、文だけの原稿を書く工程7。作業票と、機械の検査と、裁定の作業票を作る。AI は使わない。

使い方:
  python3 tools/trial/manuscript.py brief  <資料のディレクトリ> --chapter ch5 --out <ファイル>       執筆の作業票(分けて書く)
  python3 tools/trial/manuscript.py check  <資料のディレクトリ> --chapter ch5                         原稿の検査(描画と型の検査を除く)
  python3 tools/trial/manuscript.py packet <資料のディレクトリ> --chapter ch5 --out <ファイル> <検査の記録>...   裁定の作業票(分けて書く)
  python3 tools/trial/manuscript.py points <資料のディレクトリ> --chapter ch5 --out <置き場>         題と要点だけを事実に当てる作業の材料(points.yaml、terms.yaml)

原稿は 07-slides/<章>.yaml に、今のスライド仕様と同じ項目で書く。body だけが違う。
  body: {type: text, data: [{label: 選ぶ書き方, text: 半角の数字}]}
書き方の指示は tools/trial/manuscript/write.md、題と要点を事実に当てる手順は tools/trial/manuscript/points.md。仕上げに渡す原稿は received.py の handoff で作る。
"""
import argparse
import copy
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import chapter_brief  # noqa: E402
import chapter_check  # noqa: E402
import ruling_packet  # noqa: E402

DRAWN = ("(K07-03)", "(K07-07)", "(K07-34)")          # 型と強調の検査。原稿には型がない
STYLE_DRAWN = ("common", "point_position")            # 色、文字の大きさ、置き場。仕上げが決める
_examine = chapter_check.examine


def examine(root, chapter):
    """描画と型の検査を除いた chapter_check.examine。"""
    own, up, warn, other = _examine(root, chapter)
    keep = [x for x in own if "(描画)" not in x and not x.startswith("描けない") and not any(c in x.split(":")[0] for c in DRAWN)]
    return keep, [x for x in up if "(描画)" not in x], warn, other


def brief(root, chapter):
    """章の作業票から、型の表と見本、色と配置の決まりを除く。"""
    doc = chapter_brief.build(root, chapter)
    del doc["patterns"]
    doc["style"] = {k: v for k, v in (doc["style"] or {}).items() if k not in STYLE_DRAWN}
    return chapter_brief.dump(doc)


def points(root, chapter, out):
    """題と要点を、根拠の事実と並べて書き出す。中身の文は渡さない(補えると読まれるのを防ぐ)。"""
    doc = chapter_brief.build(root, chapter)
    section = {s["id"]: s.get("point") for s in doc["chapter"]["sections"]}
    facts = {f["id"]: {k: f.get(k) for k in ("id", "statement", "quote", "qualifiers")} for f in doc["facts"]}
    rows = []
    for s in doc["slides"]:
        used = dict.fromkeys([*((s.get("proof") or {}).get("facts") or []), *(s.get("evidence") or [])])
        point = s.get("point") or (doc["chapter"]["point"] if s.get("point_from") == "chapter" else section.get(s.get("section"))) or doc["chapter"]["point"]
        rows.append({"id": s["id"], "題": s.get("title"), "要点": point, "出どころ": s.get("provenance"), "事実": [copy.deepcopy(facts[i]) for i in used if i in facts]})
    terms = [{k: t[k] for k in ("term", "definition")} for t in doc["terms"] if t.get("definition")]
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("points.yaml", rows), ("terms.yaml", terms)):
        (out / name).write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="文だけの原稿を書く工程7の試作")
    ap.add_argument("mode", choices=("brief", "check", "packet", "points"))
    ap.add_argument("deck")
    ap.add_argument("records", nargs="*")
    ap.add_argument("--chapter", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.mode == "check":
        own, up, warn, _ = examine(Path(a.deck).resolve(), a.chapter)
        for title, lines in (("執筆が直す", own), ("上流に戻す", up), ("警告", warn)):
            print(f"## {title} {len(lines)}件")
            for x in lines:
                print(f"- {x}")
        return 1 if own else 0
    if not a.out:
        ap.error("--out が要る")
    if a.mode == "points":
        points(a.deck, a.chapter, a.out)
        print(f"{a.out} に書いた")
        return 0
    if a.mode == "brief":
        text = brief(a.deck, a.chapter)
    else:
        chapter_check.examine = examine
        found = [f for p in a.records for f in ruling_packet.findings_of(Path(p))]
        text = ruling_packet.chapter_packet(Path(a.deck), a.chapter, found)
    print("、".join(map(str, chapter_brief.write_split(a.out, text))) + " に書いた")
    return 0


if __name__ == "__main__":
    sys.exit(main())
