#!/usr/bin/env python3
"""工程4(ストーリーライン)の作業票を作る。骨組みを決める呼び出しと、章ごとに中身を書く呼び出しに渡す。

使い方:
  python3 tools/storyline_brief.py <資料のディレクトリ> --skeleton [--out <ファイル>]
  python3 tools/storyline_brief.py <資料のディレクトリ> --chapter ch2 --from-skeleton <骨組みのファイル> [--out <ファイル>]

上流の成果物から、その呼び出しに要る部分だけを機械的に抜き出す。要約はしない。成果物は書き換えない。

--skeleton(全体の骨組みを決める呼び出し。限定の中身は渡さない)
  brief        ブリーフの全文
  deck_type    資料の型の定義のうち、ストーリーラインに関わる項目(required_slides、annotation、goals など)
  limits       資料の表現規約の limits
  chapters     章と節の id、題、問い、要点、配分(slides と理由)、主張、節の from。限定は件数だけ
  omitted / objections / contradictions   章構成の同じ項目
  answers      問いごとの答えの問い、答え、from、evidence。限定は件数だけ
  claims       主張の id と文と反論
  facts        事実の id と statement(限定は件数だけ)
  promises     約束のうち、期限(due)が4以下のもの。中身、探す語、書かない語、果たす先
  terms        語彙表の語と使わない語

--chapter(章ごとに中身を書く呼び出し)
  skeleton     骨組みのファイルのうち、その章のスライドと、全体の決まり(rules)。前後の章のスライドは題と問いだけ
  chapter      その章と節(限定と not_copied を含む)
  answers      その章の節と骨組みのスライドが from で指す答えと、その下の答え(限定を含む)
  facts        その答えとスライドが根拠にする事実(stance と answers を除く)
  terms        語彙表。その章の文に出る語は全ての項目、ほかの語は語と使わない語だけ
  promises     約束のうち、果たす先にその章の節かスライドがあるもの、または資料の全体に当てるもの
  brief / deck_type / limits   --skeleton と同じ
"""
import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
from chapter_brief import load, DROP_FACT, PROMISE_KEYS  # noqa: E402

DECK_TYPE_KEYS = ("id", "name", "annotation", "required_slides", "goals", "slide_roles", "forms", "limits")


def deck_type(root):
    d = C.Deck(root).deck_type or {}
    return {k: v for k, v in d.items() if k in DECK_TYPE_KEYS} or None


def common(root):
    brief = (root / C.BRIEF).read_text(encoding="utf-8") if (root / C.BRIEF).is_file() else None
    return {"brief": brief, "deck_type": deck_type(root), "limits": (load(root, C.STYLE) or {}).get("limits")}


def answers_of(root):
    return {a.get("question"): a for a in C.dicts(load(root, "02-answers.yaml"))}


def build_skeleton(root):
    root = Path(root)
    chap_doc = load(root, C.CHAPTERS) or {}
    chapters = []
    for c in C.dicts(chap_doc.get("chapters")):
        x = {k: c.get(k) for k in ("id", "kind", "title", "question", "point", "slides", "slides_reason", "claims") if c.get(k) is not None}
        x["qualifiers_count"] = len(C.as_list(c.get("qualifiers")))
        x["sections"] = [{k: s.get(k) for k in ("id", "title", "point", "from") if s.get(k) is not None}
                         | {"qualifiers_count": len(C.as_list(s.get("qualifiers")))} for s in C.dicts(c.get("sections"))]
        chapters.append(x)
    answers = [{k: a.get(k) for k in ("question", "answer", "from", "evidence") if a.get(k) is not None}
               | {"qualifiers_count": len(C.as_list(a.get("qualifiers")))} for a in answers_of(root).values()]
    claims_doc = load(root, "02-claims.yaml") or {}
    claims = [{k: c.get(k) for k in ("id", "text", "objections") if c.get(k) is not None} for c in C.dicts(claims_doc.get("claims"))]
    facts = [{"id": f.get("id"), "statement": f.get("statement"), "qualifiers_count": len(C.as_list(f.get("qualifiers")))}
             for f in C.dicts(load(root, C.SOURCES))]
    promises = []
    for p in C.dicts((load(root, "promises.yaml") or {}).get("promises")):
        try:
            due = int(p.get("due"))
        except (TypeError, ValueError):
            due = None
        if due is not None and due <= 4:
            promises.append({k: p[k] for k in PROMISE_KEYS + ("due", "fulfilled_by") if p.get(k) not in (None, [], "")})
    terms_doc = load(root, C.TERMS) or {}
    terms = [{k: t[k] for k in ("id", "term", "banned") if k in t} for t in C.dicts(terms_doc.get("terms"))]
    return {
        "note": "tools/storyline_brief.py --skeleton が上流の成果物から抜き出した。直さない",
        **common(root),
        "chapters": chapters,
        "omitted": chap_doc.get("omitted"),
        "objections": chap_doc.get("objections"),
        "contradictions": chap_doc.get("contradictions"),
        "answers": answers,
        "claims": claims,
        "facts": facts,
        "promises": promises,
        "terms": terms,
        "banned": terms_doc.get("banned"),
    }


def build_chapter(root, chapter, skeleton_path):
    root = Path(root)
    chapters = C.dicts((load(root, C.CHAPTERS) or {}).get("chapters"))
    order = [c.get("id") for c in chapters]
    if chapter not in order:
        raise SystemExit(f"章 {chapter} が章構成にない({'、'.join(map(str, order))})")
    ch = next(c for c in chapters if c.get("id") == chapter)
    sk = yaml.safe_load(Path(skeleton_path).read_text(encoding="utf-8")) or {}
    slides = [s for s in C.dicts(sk.get("slides")) if s.get("chapter") == chapter]
    others = [{k: s.get(k) for k in ("id", "chapter", "title", "question") if s.get(k) is not None}
              for s in C.dicts(sk.get("slides")) if s.get("chapter") != chapter]
    ids = {chapter} | {s.get("id") for s in C.dicts(ch.get("sections"))} | {s.get("id") for s in slides}

    amap = answers_of(root)
    want = []
    for x in C.dicts(ch.get("sections")) + slides:
        for q in map(str, C.as_list(x.get("from"))):
            if q not in want:
                want.append(q)
    for q in list(want):            # 下の答え(Q1.1 なら Q1.1.1 など)
        for k in amap:
            if str(k).startswith(q + ".") and k not in want:
                want.append(k)
    answers = [amap[q] for q in want if q in amap]

    fids = []
    for a in answers:
        for f in map(str, C.as_list(a.get("evidence"))):
            if f not in fids:
                fids.append(f)
    for s in slides:
        for f in map(str, C.as_list(s.get("evidence"))):
            if f not in fids:
                fids.append(f)
    facts = [{k: v for k, v in f.items() if k not in DROP_FACT + ("quote", "source_file", "locator")}
             for f in C.dicts(load(root, C.SOURCES)) if f.get("id") in fids]

    texts = yaml.safe_dump({"c": ch, "s": slides, "a": answers}, allow_unicode=True)
    terms_doc = load(root, C.TERMS) or {}
    terms = []
    for t in C.dicts(terms_doc.get("terms")):
        if t.get("term") and t["term"] in texts:
            terms.append(t)
        elif t.get("term"):
            terms.append({k: t[k] for k in ("id", "term", "banned") if k in t})

    promises = []
    for p in C.dicts((load(root, "promises.yaml") or {}).get("promises")):
        by = [x for x in map(str, C.as_list(p.get("fulfilled_by"))) if x in ids]
        if by or p.get("must_not_in") == "deck":
            q = {k: p[k] for k in PROMISE_KEYS + ("due",) if p.get(k) not in (None, [], "")}
            if by:
                q["fulfilled_by"] = by
            promises.append(q)

    return {
        "chapter_id": chapter,
        "note": "tools/storyline_brief.py --chapter が上流の成果物と骨組みから抜き出した。直さない",
        **common(root),
        "skeleton": {"rules": sk.get("rules"), "slides": slides, "other_chapters": others},
        "chapter": ch,
        "answers": answers,
        "facts": facts,
        "terms": terms,
        "banned": terms_doc.get("banned"),
        "promises": promises,
    }


def main():
    ap = argparse.ArgumentParser(description="工程4(ストーリーライン)の作業票を作る")
    ap.add_argument("deck")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--skeleton", action="store_true", help="全体の骨組みを決める呼び出しの作業票")
    g.add_argument("--chapter", help="章ごとに中身を書く呼び出しの作業票")
    ap.add_argument("--from-skeleton", help="--chapter で使う骨組みのファイル")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.chapter and not a.from_skeleton:
        ap.error("--chapter には --from-skeleton が要る")
    doc = build_skeleton(a.deck) if a.skeleton else build_chapter(a.deck, a.chapter, a.from_skeleton)
    text = "# 工程4の作業票(tools/storyline_brief.py が作った。直さない)\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{a.out} に書いた({len(text):,}字)")
    else:
        print(text)


if __name__ == "__main__":
    main()
