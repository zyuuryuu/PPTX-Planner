#!/usr/bin/env python3
"""章の作業票を作る。執筆の子セッションに渡す、章ごとの1つのファイル。決まりは docs/organization.md の「章の作業票」。

使い方:
  python3 tools/chapter_brief.py <資料のディレクトリ> --chapter ch2 [--out <ファイル>]

上流の成果物から、その章に要る部分だけを機械的に抜き出す。要約はしない。成果物は書き換えない。
  brief        ブリーフ(00-brief.md)の全文
  chapter      章と節の題、問い、要点、限定(章と節の not_copied は除く。スライドの執筆に使わないため)
  slides       その章のスライドの、ストーリーラインの項目と立証の設計(proof)
  neighbors    前後の章の、スライドの題と要点
  facts        その章のスライドが使う事実(ストーリーラインの evidence と立証の設計の facts)
  model        立証の設計の view が指す、仕組みの定義の要素、つながり、場面
  states       その章の前提と到達点
  patterns     表現の対応表の全体と、その章が使う型の見本のファイル名(見本は 06-samples/ を読む)
  style        資料の表現規約の全体
  terms        語彙表。その章の文と事実に出る語と、前提と到達点の語は全ての項目、ほかの語は語と使わない語だけ
  promises     約束のうち、果たす先にその章のスライドがあるもの、または資料の全体に当てるもの(must_not_in: deck)。
               中身、探す語、書かない語、位置だけを写し、果たす先はその章のスライドに限る
"""
import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

DROP_FACT = ("stance", "answers")      # 執筆に使わない事実の項目
PROMISE_KEYS = ("id", "what", "look_for", "look_for_none", "must_not", "must_not_in", "position")   # 執筆に要る約束の項目


def load(root, name):
    p = Path(root) / name
    if not p.is_file():
        return None
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def ids_in(x, out):
    """入れ子の値から、文字列を全て集める(view の参照を拾うため)。"""
    if isinstance(x, dict):
        for v in x.values():
            ids_in(v, out)
    elif isinstance(x, list):
        for v in x:
            ids_in(v, out)
    elif isinstance(x, str):
        out.add(x)
    return out


def build(root, chapter):
    root = Path(root)
    chapters = C.dicts((load(root, C.CHAPTERS) or {}).get("chapters"))
    order = [c.get("id") for c in chapters]
    if chapter not in order:
        raise SystemExit(f"章 {chapter} が章構成にない({'、'.join(map(str, order))})")
    ch = dict(next(c for c in chapters if c.get("id") == chapter))
    ch.pop("not_copied", None)
    ch["sections"] = [{k: v for k, v in s.items() if k != "not_copied"} for s in C.dicts(ch.get("sections"))]

    story = C.dicts(load(root, C.STORY))
    proof = {p.get("id"): p for p in C.dicts(load(root, C.PROOF))}
    mine = [dict(s) for s in story if s.get("chapter") == chapter]
    for s in mine:
        if s.get("id") in proof:
            s["proof"] = {k: v for k, v in proof[s["id"]].items() if k != "id"}
    sids = {s.get("id") for s in mine}

    i = order.index(chapter)
    neighbors = []
    for j in (i - 1, i + 1):
        if 0 <= j < len(order):
            neighbors.append({"chapter": order[j], "slides": [{"id": s.get("id"), "title": s.get("title"), "point": s.get("point")}
                                                              for s in story if s.get("chapter") == order[j]]})

    want = []
    for s in mine:
        for fid in C.as_list(s.get("evidence")) + C.as_list((s.get("proof") or {}).get("facts")):
            if fid not in want:
                want.append(fid)
    facts = []
    for f in C.dicts(load(root, C.SOURCES)):
        if f.get("id") in want:
            facts.append({k: v for k, v in f.items() if k not in DROP_FACT})

    model_out = {}
    model = load(root, C.MODEL) or {}
    refs = set()
    for s in mine:
        ids_in((s.get("proof") or {}).get("view"), refs)
    if refs and isinstance(model, dict):
        for key in ("elements", "relations", "scenarios"):
            hit = [x for x in C.dicts(model.get(key)) if x.get("id") in refs]
            if hit:
                model_out[key] = hit

    states = next((x for x in C.dicts(load(root, C.STATES)) if x.get("chapter") == chapter), None)

    patterns = C.dicts(load(root, C.PATTERNS))
    used = []
    for s in mine:
        p = s.get("proof") or {}
        for row in patterns:
            if row.get("relation") == p.get("relation") and row.get("base", "none") == p.get("base", "none"):
                if row.get("pattern") not in used:
                    used.append(row.get("pattern"))
    samples = [f"06-samples/{u}.yaml" for u in used if (root / "06-samples" / f"{u}.yaml").is_file()]

    texts = yaml.safe_dump({"slides": mine, "facts": facts, "chapter": ch}, allow_unicode=True)
    st_terms = set()
    for side in ("entry", "exit"):
        st_terms |= set(map(str, C.as_list(((states or {}).get(side) or {}).get("terms"))))
    terms_doc = load(root, C.TERMS) or {}
    terms = []
    for t in C.dicts(terms_doc.get("terms")):
        if t.get("term") and (t["term"] in texts or t["term"] in st_terms):
            terms.append(t)
        elif t.get("term"):
            terms.append({k: t[k] for k in ("id", "term", "banned") if k in t})

    promises = []
    for p in C.dicts((load(root, "promises.yaml") or {}).get("promises")):
        mine_by = [x for x in map(str, C.as_list(p.get("fulfilled_by"))) if x in sids]
        if mine_by or p.get("must_not_in") == "deck":
            q = {k: p[k] for k in PROMISE_KEYS if p.get(k) not in (None, [], "")}
            if mine_by:
                q["fulfilled_by"] = mine_by
            if isinstance(q.get("look_for"), dict):
                q["look_for"] = {k: v for k, v in q["look_for"].items() if k in sids} or None
            promises.append({k: v for k, v in q.items() if v is not None})

    brief = (root / C.BRIEF).read_text(encoding="utf-8") if (root / C.BRIEF).is_file() else None
    return {
        "chapter_id": chapter,
        "note": "tools/chapter_brief.py が上流の成果物から抜き出した。直さない。上流を直すときは元の成果物を直して作り直す",
        "brief": brief,
        "chapter": ch,
        "slides": mine,
        "neighbors": neighbors,
        "facts": facts,
        "model": model_out or None,
        "states": states,
        "patterns": {"table": patterns, "samples": samples},
        "style": load(root, C.STYLE),
        "terms": terms,
        "promises": promises,
    }


def main():
    ap = argparse.ArgumentParser(description="章の作業票を作る")
    ap.add_argument("deck")
    ap.add_argument("--chapter", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    doc = build(a.deck, a.chapter)
    text = "# 章の作業票(tools/chapter_brief.py が作った。直さない)\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{a.out} に書いた({len(text):,}字。スライド {len(doc['slides'])}枚、事実 {len(doc['facts'])}件、"
              f"約束 {len(doc['promises'])}件、型の見本 {len(doc['patterns']['samples'])}件)")
    else:
        print(text)


if __name__ == "__main__":
    main()
