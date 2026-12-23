#!/usr/bin/env python3
"""工程5(立証設計)の作業票を作り、章ごとの成果物をつなぐ。決まりは docs/stages/05-proof.md。

使い方:
  python3 tools/proof_brief.py <資料のディレクトリ> --skeleton [--out <ファイル>]
  python3 tools/proof_brief.py <資料のディレクトリ> --chapter ch2 [--out <ファイル> [--split]]
  python3 tools/proof_brief.py <資料のディレクトリ> --join

置き場は <資料のディレクトリ>/work/proof/ である(骨組み skeleton.yaml、章の成果物 <章のID>.yaml)。
上流の成果物から、その呼び出しに要る部分だけを機械的に抜き出す。要約はしない。成果物は書き換えない(--join を除く)。

--skeleton(主張の種類と、章をまたぐ決まりを決める呼び出し)
  slides       全てのスライドの id、章、節、問い、題、要点(節の要点を引くスライドは節の要点)、役割、根拠の事実の id
  relations    主張の種類の語彙(docs/vocabulary.md の表)
  facts        スライドの根拠に挙がる事実の id と statement
  model        仕組みの定義の要素、つながり、場面の id と名前
  limits / rules   資料の表現規約の limits と規則

--chapter(章ごとに見せ方を書く呼び出し。骨組みが要る)
  skeleton     骨組みのうち、全体の決まり(rules)と、その章のスライドの主張の種類
  slides       その章のスライドの、ストーリーラインの項目の全て
  facts        その章のスライドの根拠の事実(stance と answers を除く)
  model        仕組みの定義の全体(要素、つながり、場面)
  implications 含意の語彙(docs/visual-grammar.md の表)
  limits       資料の表現規約の limits

--split      --out のファイルを、1回で読める大きさに分け、番号を付けて書く(tools/storyline_brief.py の --split と同じ)

--join(章の成果物をつなぐ)
  ストーリーラインの順に、work/proof/<章のID>.yaml の slides をつなぎ、05-proof.yaml に書く。
  章の成果物のスライドが、骨組みのその章のスライドと違えば、何も書かずに止める。
  主張の種類(relation)が骨組みと違うスライドを挙げる(止めない。直しの呼び出しが見る)。
"""
import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
from chapter_brief import load, write_split, DROP_FACT  # noqa: E402

WORK = Path("work") / "proof"
STORY_KEYS = ("id", "chapter", "section", "question", "title", "point", "point_from", "role", "evidence", "provenance")


def section_points(root):
    out = {}
    for c in C.dicts((load(root, C.CHAPTERS) or {}).get("chapters")):
        for s in C.dicts(c.get("sections")):
            out[s.get("id")] = s.get("point")
    return out


def model_index(model):
    if not isinstance(model, dict):
        return None
    out = {}
    for key in ("elements", "relations", "scenarios"):
        rows = [{k: x[k] for k in ("id", "name", "from", "to", "label") if k in x} for x in C.dicts(model.get(key))]
        if rows:
            out[key] = rows
    return out or None


def build_skeleton(root):
    root = Path(root)
    sec = section_points(root)
    slides = []
    for s in C.dicts(load(root, C.STORY)):
        x = {k: s.get(k) for k in STORY_KEYS if s.get(k) is not None}
        if s.get("point_from") == "section":
            x["section_point"] = sec.get(s.get("section"))
        slides.append(x)
    used = {i for s in slides for i in C.as_list(s.get("evidence"))}
    style = load(root, C.STYLE) or {}
    return {
        "note": "tools/proof_brief.py --skeleton が上流の成果物から抜き出した。直さない",
        "slides": slides,
        "relations": C.md_table("vocabulary.md", "主張の種類の語彙"),
        "facts": [{"id": f.get("id"), "statement": f.get("statement")} for f in C.dicts(load(root, C.SOURCES))
                  if f.get("id") in used],
        "model": model_index(load(root, C.MODEL)),
        "limits": style.get("limits"),
        "rules": [{k: r.get(k) for k in ("id", "rule")} for r in C.dicts(style.get("rules"))],
    }


def build_chapter(root, chapter):
    root = Path(root)
    sk_path = root / WORK / "skeleton.yaml"
    if not sk_path.is_file():
        raise SystemExit(f"骨組みがない: {sk_path}")
    sk = yaml.safe_load(sk_path.read_text(encoding="utf-8")) or {}
    story = [s for s in C.dicts(load(root, C.STORY)) if s.get("chapter") == chapter]
    if not story:
        raise SystemExit(f"章 {chapter} のスライドがストーリーラインにない")
    sec = section_points(root)
    for s in story:
        if s.get("point_from") == "section":
            s["section_point"] = sec.get(s.get("section"))
    ids = {s.get("id") for s in story}
    fids = []
    for s in story:
        for f in map(str, C.as_list(s.get("evidence"))):
            if f not in fids:
                fids.append(f)
    facts = [{k: v for k, v in f.items() if k not in DROP_FACT + ("quote", "source_file", "locator")}
             for f in C.dicts(load(root, C.SOURCES)) if f.get("id") in fids]
    return {
        "chapter_id": chapter,
        "note": "tools/proof_brief.py --chapter が上流の成果物と骨組みから抜き出した。直さない",
        "skeleton": {"rules": sk.get("rules"), "slides": [s for s in C.dicts(sk.get("slides")) if s.get("id") in ids]},
        "slides": story,
        "facts": facts,
        "model": load(root, C.MODEL),
        "implications": C.md_table("visual-grammar.md", "含意の語彙"),
        "limits": (load(root, C.STYLE) or {}).get("limits"),
    }


def join(root):
    root = Path(root)
    sk_path = root / WORK / "skeleton.yaml"
    if not sk_path.is_file():
        raise SystemExit(f"骨組みがない: {sk_path}")
    sk = {s.get("id"): s for s in C.dicts((yaml.safe_load(sk_path.read_text(encoding="utf-8")) or {}).get("slides"))}
    story = C.dicts(load(root, C.STORY))
    chapters = list(dict.fromkeys(s.get("chapter") for s in story))
    out, errors, changed = [], [], []
    for ch in chapters:
        want = [s.get("id") for s in story if s.get("chapter") == ch]
        p = root / WORK / f"{ch}.yaml"
        if not p.is_file():
            errors.append(f"{ch}: 章の成果物がない({p})")
            continue
        got = C.dicts((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("slides"))
        if [s.get("id") for s in got] != want:
            errors.append(f"{ch}: スライドの id と順がストーリーラインと違う(ストーリーライン {want}、章 {[s.get('id') for s in got]})")
        for s in got:
            if s.get("id") in sk and sk[s["id"]].get("relation") != s.get("relation"):
                changed.append(f"{s.get('id')}: 骨組み {sk[s['id']].get('relation')}、章 {s.get('relation')}")
        out += got
    if errors:
        raise SystemExit("つながなかった:\n" + "\n".join(errors))
    (root / C.PROOF).write_text("# 立証の設計(tools/proof_brief.py --join が章の成果物をつないだ)\n"
                                + yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    print(f"{C.PROOF} に {len(out)}枚を書いた")
    if changed:
        print("主張の種類が骨組みと違うスライド:\n" + "\n".join(changed))


def main():
    ap = argparse.ArgumentParser(description="工程5(立証設計)の作業票を作り、章ごとの成果物をつなぐ")
    ap.add_argument("deck")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--skeleton", action="store_true", help="主張の種類と全体の決まりを決める呼び出しの作業票")
    g.add_argument("--chapter", help="章ごとに見せ方を書く呼び出しの作業票")
    g.add_argument("--join", action="store_true", help="章の成果物をつなぐ")
    ap.add_argument("--out")
    ap.add_argument("--split", action="store_true", help="--out のファイルを、1回で読める大きさに分けて書く")
    a = ap.parse_args()
    if a.split and not a.out:
        ap.error("--split には --out が要る")
    if a.join:
        join(a.deck)
        return
    doc = build_skeleton(a.deck) if a.skeleton else build_chapter(a.deck, a.chapter)
    text = "# 工程5の作業票(tools/proof_brief.py が作った。直さない)\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)
    if a.split:
        for path in write_split(Path(a.out), text):
            print(f"{path} に書いた")
    elif a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{a.out} に書いた({len(text):,}字)")
    else:
        print(text)


if __name__ == "__main__":
    main()
