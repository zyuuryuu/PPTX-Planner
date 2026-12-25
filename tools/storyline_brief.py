#!/usr/bin/env python3
"""工程4(ストーリーライン)の作業票を作る。骨組みを決める呼び出しと、章ごとに中身を書く呼び出しに渡す。

使い方:
  python3 tools/storyline_brief.py <資料のディレクトリ> --skeleton [--out <ファイル>]
  python3 tools/storyline_brief.py <資料のディレクトリ> --chapter ch2 --from-skeleton <骨組みのファイル> [--out <ファイル> [--split]]
  python3 tools/storyline_brief.py <資料のディレクトリ> --join      章の成果物をつなぐ
  python3 tools/storyline_brief.py <資料のディレクトリ> --table     全てのスライドの題と要点を、1つの表 work/storyline/table.txt に書く
  python3 tools/storyline_brief.py <資料のディレクトリ> --apply-table   直した表の題と要点を、04-storyline.yaml に写す

置き場は <資料のディレクトリ>/work/storyline/ である(骨組み skeleton.yaml、章の成果物 <章のID>.yaml)。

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
  states       その章の前提と到達点(骨組みの呼び出しが 04-chapter-states.yaml に書いたもの)
  brief / deck_type / limits   --skeleton と同じ

--split      --out のファイルを、項目の切れ目で 2万字までに分け、brief-ch2-1.yaml、brief-ch2-2.yaml のように番号を付けて書く。
             どのファイルも、1行目に「何番目/いくつ」を書く。前に作った、番号の付いた作業票は消す。
             ファイルを読む道具が1回で読める量(約2.5万トークン)を超えないようにするためである。

--join(章の成果物をつなぐ。決まりは docs/stages/04-storyline.md の「12. 章の成果物をつなぐ」)
  章構成の章の順に(付録など章構成にない章は、骨組みの順で後ろに)、work/storyline/<章のID>.yaml の slides をつなぎ、04-storyline.yaml に書く。
  章の成果物のスライドの id と順が、骨組みのその章のスライドと違えば、何も書かずに止める。
  骨組みの promises の果たす先(fulfilled_by)を、promises.yaml の同じ約束の行に写す(行だけを書き換え、注釈を残す)。
  章の成果物の new_terms と issues を一覧にして出す(直しの呼び出しが使う)。
"""
import re
import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
from chapter_brief import load, write_split, DROP_FACT, PROMISE_KEYS  # noqa: E402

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

    states = next((x for x in C.dicts(load(root, C.STATES)) if x.get("chapter") == chapter), None)
    return {
        "chapter_id": chapter,
        "states": states,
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


WORK = Path("work") / "storyline"


def set_fulfilled(text, pid, value):
    """promises.yaml の文字列で、約束 pid の fulfilled_by の行だけを書き換える。"""
    lines, inside, done = text.split("\n"), False, False
    for i, line in enumerate(lines):
        m = re.match(r"^\s*- id:\s*(\S+)\s*$", line)
        if m:
            inside = m.group(1) == pid
            continue
        if inside and re.match(r"^\s+fulfilled_by:", line):
            indent = line[:len(line) - len(line.lstrip())]
            lines[i] = f"{indent}fulfilled_by: [{', '.join(value)}]"
            done = True
            break
    return "\n".join(lines), done


def join(root):
    root = Path(root)
    sk_path = root / WORK / "skeleton.yaml"
    if not sk_path.is_file():
        raise SystemExit(f"骨組みがない: {sk_path}")
    sk = yaml.safe_load(sk_path.read_text(encoding="utf-8")) or {}
    order = [c.get("id") for c in C.dicts((load(root, C.CHAPTERS) or {}).get("chapters"))]
    order += [c for c in dict.fromkeys(s.get("chapter") for s in C.dicts(sk.get("slides"))) if c not in order]   # 付録など
    slides, terms, issues, errors = [], [], [], []
    for ch in order:
        want = [s.get("id") for s in C.dicts(sk.get("slides")) if s.get("chapter") == ch]
        if not want:
            continue
        p = root / WORK / f"{ch}.yaml"
        if not p.is_file():
            errors.append(f"{ch}: 章の成果物がない({p})")
            continue
        doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        got = C.dicts(doc.get("slides"))
        if [s.get("id") for s in got] != want:
            errors.append(f"{ch}: スライドの id と順が骨組みと違う(骨組み {want}、章 {[s.get('id') for s in got]})")
        slides += got
        terms += [dict(t, chapter=ch) for t in C.dicts(doc.get("new_terms"))]
        issues += [{"chapter": ch, "issue": i} for i in C.as_list(doc.get("issues"))]
    if errors:
        raise SystemExit("つながなかった:\n" + "\n".join(errors))
    (root / C.STORY).write_text("# ストーリーライン(tools/storyline_brief.py --join が章の成果物をつないだ。直すときは章の成果物か、つないだ後のこのファイル)\n"
                                + yaml.safe_dump(slides, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    moved, missing = 0, []
    pp = root / "promises.yaml"
    if pp.is_file():
        text = pp.read_text(encoding="utf-8")
        for pr in C.dicts(sk.get("promises")):
            value = [str(x) for x in C.as_list(pr.get("fulfilled_by"))]
            if not value:
                continue
            text, ok = set_fulfilled(text, pr.get("id"), value)
            moved += ok
            if not ok:
                missing.append(pr.get("id"))
        pp.write_text(text, encoding="utf-8")
    print(f"{C.STORY} に {len(slides)}枚を書いた。約束の果たす先を {moved}件写した")
    if missing:
        print("promises.yaml に見つからない約束: " + "、".join(map(str, missing)))
    print(yaml.safe_dump({"new_terms": terms, "issues": issues}, allow_unicode=True, sort_keys=False, width=1000))


TABLE = "table.txt"
FIXED = "="           # 表で直せない要点の印


def table(root):
    """資料の全ての題と要点を、章の順に1行ずつ並べた表。"""
    d = C.Deck(root)
    out = ["# スライドのID | 題 | 要点。題と要点だけを直す。行を足さず、消さず、並べ替えない",
           f"# 「{FIXED} 」で始まる要点は、節か章の要点を引いている。直すときは 03-chapters.yaml を直す"]
    heads = {c.get("id"): c for c in d.chapters}
    chapter = section = None
    for s in d.story:
        if s.get("chapter") != chapter:
            chapter, section, ch = s.get("chapter"), None, heads.get(s.get("chapter")) or {}
            out += ["", f"## {chapter} {ch.get('title') or ''}: {ch.get('point') or ''}"]
        if s.get("section") != section:
            section = s.get("section")
            sec = d.sections.get(section, (None, {}))[1]
            out.append(f"### {section} {sec.get('title') or ''}: {sec.get('point') or ''}")
        point = C.story_point(d, s)[0] or ""
        out.append(f"{s.get('id')} | {s.get('title')} | {FIXED + ' ' if not s.get('point') else ''}{point}".rstrip())
    return "\n".join(out) + "\n"


def apply_table(root):
    """直した表の題と要点を写す。変わったスライドのIDを返す。ほかの項目は変えない。"""
    path, d = Path(root) / WORK / TABLE, C.Deck(root)
    rows = [[c.strip() for c in x.split("|")] for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    bad = [r[0] for r in rows if len(r) != 3]
    if bad:
        raise SystemExit("ID、題、要点の3つに分けられない行: " + "、".join(bad))
    if [r[0] for r in rows] != [s.get("id") for s in d.story]:
        raise SystemExit("表のスライドのIDか順が、04-storyline.yaml と違う")
    now = dict(tuple(c.strip() for c in x.split("|", 1)) for x in table(root).splitlines() if x.strip() and not x.startswith("#"))
    changed = []
    for s, (sid, title, point) in zip(d.story, rows):
        if now[sid] == f"{title} | {point}".rstrip():
            continue
        if not s.get("point"):
            if now[sid].split("|", 1)[1].strip() != point:
                raise SystemExit(f"{sid}: 要点を、ここでは直せない。節か章の要点は 03-chapters.yaml で直す")
        elif not point:
            raise SystemExit(f"{sid}: 要点が空である")
        else:
            s["point"] = point
        s["title"] = title
        changed.append(sid)
    if changed:
        path = Path(root) / C.STORY
        head = re.match(r"(?:#[^\n]*\n)*", path.read_text(encoding="utf-8")).group(0)
        path.write_text(head + yaml.safe_dump(d.load(C.STORY), allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return changed


def main():
    ap = argparse.ArgumentParser(description="工程4(ストーリーライン)の作業票を作る")
    ap.add_argument("deck")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--skeleton", action="store_true", help="全体の骨組みを決める呼び出しの作業票")
    g.add_argument("--chapter", help="章ごとに中身を書く呼び出しの作業票")
    g.add_argument("--join", action="store_true", help="章の成果物をつなぐ")
    g.add_argument("--table", action="store_true", help="全ての題と要点を1つの表に書く")
    g.add_argument("--apply-table", action="store_true", help="直した表の題と要点を写す")
    ap.add_argument("--from-skeleton", help="--chapter で使う骨組みのファイル")
    ap.add_argument("--out")
    ap.add_argument("--split", action="store_true", help="--out のファイルを、1回で読める大きさに分けて書く")
    a = ap.parse_args()
    if a.chapter and not a.from_skeleton:
        ap.error("--chapter には --from-skeleton が要る")
    if a.split and not a.out:
        ap.error("--split には --out が要る")
    if a.table:
        path = Path(a.deck) / WORK / TABLE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(table(a.deck), encoding="utf-8")
        print(f"{path} に書いた")
        return
    if a.apply_table:
        print("題か要点を写したスライド: " + ("、".join(apply_table(a.deck)) or "なし"))
        return
    if a.join:
        join(a.deck)
        return
    doc = build_skeleton(a.deck) if a.skeleton else build_chapter(a.deck, a.chapter, a.from_skeleton)
    text = "# 工程4の作業票(tools/storyline_brief.py が作った。直さない)\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)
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
