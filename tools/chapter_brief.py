#!/usr/bin/env python3
"""章の作業票を作る。執筆の子セッションに渡す、章ごとの1つのファイル。決まりは docs/organization.md の「章の作業票」。

使い方:
  python3 tools/chapter_brief.py <資料のディレクトリ> --chapter ch2 [--out <ファイル> [--split]]

上流の成果物から、その章に要る部分だけを機械的に抜き出す。要約はしない。成果物は書き換えない。
  brief        ブリーフ(00-brief.md)の全文
  chapter      章と節の題、問い、要点、限定(章と節の not_copied は除く。スライドの執筆に使わないため)
  qualifiers_at  限定を描く場所(footnote は脚注、notes はノート)。資料の型の定義の annotation とブリーフの伝え方で決まる
  slides       その章のスライドの、ストーリーラインの項目と立証の設計(proof)
  neighbors    前後の章の、スライドの題と要点
  facts        その章のスライドが使う事実(ストーリーラインの evidence と立証の設計の facts)
  model        立証の設計の view が指す、仕組みの定義の要素、つながり、場面
  states       その章の前提と到達点
  patterns     表現の対応表の全体と、その章が使う型の見本のファイル名(見本は 06-samples/ を読む)
  style        資料の表現規約の全体
               文だけの原稿を書く資料(production: manuscript)では、patterns がなく、style からも見た目の決まりを除く
  terms        語彙表。その章の文と事実に出る語と、前提と到達点の語は全ての項目、ほかの語は語と使わない語だけ
  promises     約束のうち、果たす先にその章のスライドがあるもの、または資料の全体に当てるもの(must_not_in: deck)。
               中身、探す語、書かない語、位置だけを写し、果たす先はその章のスライドに限る

  sample       目次と一緒にオーナーが承認した見本(04-sample.yaml)。その章に、見本のスライドか、同じ考え方か形を使うスライドがあるとき
見本の承認がないまま、執筆を始めようとすると止まる。

--split      --out のファイルに加えて、型の見本の中身(sample_specs)まで入れた作業票を、1回で読める大きさに分け、番号を付けて書く。
             小さなスキル(docs/environments/claude-code.md)が読む。見本のファイルを開く往復を省くためである。
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

DROP_FACT = ("stance", "answers")      # 執筆に使わない事実の項目
STYLE_DRAWN = ("common", "point_position")   # 見た目の決まり。文だけの原稿を書く執筆には渡さない
PROMISE_KEYS = ("id", "what", "look_for", "look_for_none", "must_not", "must_not_in", "position")   # 執筆に要る約束の項目


def load(root, name):
    p = Path(root) / name
    if not p.is_file():
        return None
    return yaml.safe_load(p.read_text(encoding="utf-8"))


PART_CHARS = 20000   # ファイルを読む道具が1回で読める量(約2.5万トークン)より、少し短くする


def split(text):
    """文を、字下げのない行の前で分ける。1つの項目が長すぎるときは、切らずに止める。"""
    pieces, size = [[]], 0
    for item in re.split(r"\n(?=\S)", text.rstrip("\n")):
        item += "\n"
        if len(item) > PART_CHARS:
            sys.exit(f"作業票に、{PART_CHARS:,}字を超える項目がある: {item[:40]}")
        if size + len(item) > PART_CHARS:
            pieces.append([])
            size = 0
        pieces[-1].append(item)
        size += len(item)
    return ["".join(p) for p in pieces]


def write_split(out, text):
    """分けた作業票を、番号を付けて書く。書いたファイルの一覧を返す。"""
    pieces = split(text)
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in out.parent.glob(f"{out.stem}-[0-9]*{out.suffix}"):
        old.unlink()
    made = []
    for number, piece in enumerate(pieces, 1):
        path = out.with_name(f"{out.stem}-{number}{out.suffix}")
        path.write_text(f"# 作業票 {number}/{len(pieces)}\n{piece}", encoding="utf-8")
        made.append(path)
    return made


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
    style = load(root, C.STYLE)
    manuscript = C.Deck(root).production == "manuscript"
    if manuscript:       # 型も見た目も決めずに書くため、型の対応表と、色や置き場の決まりを渡さない
        style = {k: v for k, v in style.items() if k not in STYLE_DRAWN}
    out = {
        "chapter_id": chapter,
        "note": "tools/chapter_brief.py が上流の成果物から抜き出した。直さない。上流を直すときは元の成果物を直して作り直す",
        "brief": brief,
        "chapter": ch,
        "qualifiers_at": C.Deck(root).annotation("qualifiers") or "footnote",
        "slides": mine,
        "neighbors": neighbors,
        "facts": facts,
        "model": model_out or None,
        "states": states,
        "patterns": {"table": patterns, "samples": samples},
        "style": style,
        "terms": terms,
        "promises": promises,
    }
    shown, slide = C.sample_slide(C.Deck(root))
    if slide and sids & {shown["slide"], *map(str, C.as_list(shown.get("used_in")))}:
        out["sample"] = {**{k: shown.get(k) for k in ("slide", "novel", "used_in", "body")}, "title": slide.get("title"),
                         "answer": (shown.get("approved") or {}).get("answer")}
    if manuscript:
        del out["patterns"]
        told = load(root, C.HANDOVER) or {}
        out["notes_to_writer"] = [*C.as_list(told.get("all")), *C.as_list(told.get(chapter))]
    return out


def dump(doc):
    return "# 章の作業票(tools/chapter_brief.py が作った。直さない)\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)


def sample_specs(root, doc):
    """その章が使う型の見本の中身。書式の手本に要る、型のデータだけを写す。"""
    out = []
    for name in (doc.get("patterns") or {}).get("samples") or []:
        for s in C.dicts(load(root, name)):
            out.append({k: s[k] for k in ("id", "body", "text", "sources", "notes", "verbatim") if k in s})
    return out


def main():
    ap = argparse.ArgumentParser(description="章の作業票を作る")
    ap.add_argument("deck")
    ap.add_argument("--chapter", required=True)
    ap.add_argument("--out")
    ap.add_argument("--split", action="store_true", help="見本の中身まで入れた作業票を、1回で読める大きさに分けて、あわせて書く")
    a = ap.parse_args()
    if a.split and not a.out:
        ap.error("--split には --out が要る")
    stop = C.sample_unapproved(C.Deck(a.deck))
    if stop:
        raise SystemExit(f"執筆に進めない: {stop}(docs/stages/04-storyline.md の「16. 承認する」)")
    doc = build(a.deck, a.chapter)
    text = dump(doc)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{a.out} に書いた({len(text):,}字。スライド {len(doc['slides'])}枚、事実 {len(doc['facts'])}件、"
              f"約束 {len(doc['promises'])}件、型の見本 {len((doc.get('patterns') or {}).get('samples') or [])}件)")
        if a.split:
            for path in write_split(Path(a.out), dump({**doc, "sample_specs": sample_specs(a.deck, doc)} if doc.get("patterns") else doc)):
                print(f"{path} に書いた")
    else:
        print(text)


if __name__ == "__main__":
    main()
