#!/usr/bin/env python3
"""裁定に使う抜粋を1つにまとめて出す。設計セッションが指摘を裁くとき、成果物を1つずつ開く手間(道具の呼び出し)を減らすための道具。

使い方:
  python3 tools/ruling_packet.py <資料のディレクトリ> <記録>... [--out <ファイル>]

- 記録は、実行の記録(runs/*.yaml)か検査の記録(checks/*.yaml)。ディレクトリを渡すと、中の最後の回の記録を全て読む。
- 実行の記録からは findings を、検査の記録からは不合格(verdict: fail)の行を、指摘として集める。
- 指摘が指すスライド(slide、item)と、指摘の文に出るスライドのID・事実のID・語彙表の語を拾い、次を抜き出す。
    スライド  題、要点、限定、中身の文、本文のデータ、ノート、出典
    事実      述べていること、値、限定
    語        定義、使わない語
- 執筆への直しにできない所(上流で決まる項目、外せない強調)を、スライドごとに示す。裁定と機械の検査がぶつかると、直した章が不合格になり、裁定からやり直しになる。
- 抜粋は、長い文を切る。全文が要るときだけ、成果物を開く。
- 成果物は書き換えない。
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

CUT = 160          # 1つの文を何字で切るか
CUT_BODY = 400     # 本文のデータを何字で切るか
FACT_ID = re.compile(r"\bF\d{3,}\b")


def cut(text, n=CUT):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n] + "…"


def latest(paths):
    """ディレクトリは、記録ごとの最後の回のファイルに展開する。"""
    out = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            groups = {}
            for f in sorted(p.glob("*.yaml")):
                m = re.fullmatch(r"(.+)--(\d+)\.yaml", f.name)
                key, rnd = (m.group(1), int(m.group(2))) if m else (f.stem, 0)
                if rnd >= groups.get(key, (-1, None))[0]:
                    groups[key] = (rnd, f)
            out += [f for _, f in sorted(groups.values(), key=lambda x: str(x[1]))]
        elif p.is_file():
            out.append(p)
        else:
            raise SystemExit(f"{p} がない")
    return out


def findings_of(path):
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = []
    if "findings" in doc or "scenario" in doc:
        for f in C.dicts(doc.get("findings")):
            out.append({"from": path.name, "slide": f.get("slide"), "kind": f.get("kind"), "note": f.get("note") or ""})
    else:
        for r in C.dicts(doc.get("results")):
            if r.get("verdict") == "fail":
                out.append({"from": path.name, "slide": r.get("item"), "kind": r.get("check"),
                            "note": " ".join(str(x) for x in (r.get("quote"), r.get("reason")) if x)})
    return out


def main():
    ap = argparse.ArgumentParser(description="裁定に使う抜粋を1つにまとめて出す")
    ap.add_argument("deck")
    ap.add_argument("records", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    deck = C.Deck(a.deck)
    paths = latest([p if Path(p).is_absolute() or Path(p).exists() else Path(a.deck) / p for p in a.records])
    found = [f for p in paths for f in findings_of(p)]

    slides = {s.get("id"): (name, s) for name, s in deck.slide_specs(chapter=None)}
    facts = {f.get("id"): f for f in C.dicts(deck.load(C.SOURCES))}
    terms = [t for t in C.dicts((deck.load(C.TERMS) or {}).get("terms")) if t.get("term")]

    want_slides, want_facts, want_terms = [], [], []

    def add(lst, x):
        if x not in lst:
            lst.append(x)

    for f in found:
        text = f"{f['slide'] or ''} {f['note']}"
        hits = sorted(((m.start(), sid) for sid in slides if sid
                       for m in [re.search(re.escape(str(sid)) + r"(?![0-9A-Za-z])", text)] if m))
        for _, sid in hits:
            add(want_slides, sid)
        for fid in FACT_ID.findall(f["note"]):
            if fid in facts:
                add(want_facts, fid)
        for t in terms:
            if t["term"] in f["note"] or any(b in f["note"] for b in C.as_list(t.get("banned"))):
                add(want_terms, t["id"])
    for sid in want_slides:
        for fid in C.as_list(slides[sid][1].get("sources")):
            if fid in facts:
                add(want_facts, fid)

    out = [f"# 裁定の抜粋(指摘 {len(found)}件、記録 {len(paths)}件)", "",
           "抜粋で決められないときだけ、成果物を開く。長い文は切ってある。", "", "## 指摘", ""]
    for i, f in enumerate(found, 1):
        out.append(f"{i}. [{f['from']}] {f['slide'] or '全体'} {f['kind'] or ''}: {cut(f['note'], 300)}")
    out += ["", "## 執筆への直しにできないもの", "",
            "- 題、要点、限定、写さない限定、出どころ、型は、上流の成果物で決まる。章だけを直すと、K07-02 か K07-03 で不合格になる。変えるなら「上流の直し」にする。",
            "- 「強調が要る」と付いたスライドの強調は、外せない(K07-07)。合わないときは、置き場を決める。"]
    out += ["", "## スライド", ""]
    for sid in want_slides:
        name, s = slides[sid]
        out.append(f"### {sid}({name})")
        for key, label in (("title", "題"), ("point", "要点"), ("qualifiers", "限定"), ("text", "中身の文")):
            if s.get(key):
                v = "、".join(map(str, s[key])) if isinstance(s[key], list) else s[key]
                out.append(f"- {label}: {cut(v)}")
        body = s.get("body") or {}
        if isinstance(body, dict) and body.get("data") is not None:
            data = yaml.safe_dump(body.get("data"), allow_unicode=True, default_flow_style=True, width=10000).strip()
            out.append(f"- 本文({body.get('type')}): {cut(data, CUT_BODY)}")
        if isinstance(body, dict) and body.get("type") and C.is_figure(deck, body["type"]):
            out.append(f"- 強調が要る。今の置き場: {cut(body.get('highlight') or 'なし')}")
        if s.get("notes"):
            out.append(f"- ノート: {cut(s['notes'])}")
        if s.get("sources"):
            out.append(f"- 出典: {'、'.join(map(str, C.as_list(s['sources'])))}")
        out.append("")
    if want_facts:
        out += ["## 事実", ""]
        for fid in want_facts:
            f = facts[fid]
            val = f" 値 {f.get('value')}{f.get('unit') or ''}" if f.get("value") is not None else ""
            q = f" 限定: {cut('、'.join(map(str, C.as_list(f.get('qualifiers')))))}" if f.get("qualifiers") else ""
            out.append(f"- {fid}: {cut(f.get('statement') or f.get('quote') or '')}{val}{q}")
        out.append("")
    if want_terms:
        out += ["## 語", ""]
        by_id = {t["id"]: t for t in terms}
        for tid in want_terms:
            t = by_id[tid]
            banned = f" 使わない語: {'、'.join(map(str, C.as_list(t.get('banned'))))}" if t.get("banned") else ""
            out.append(f"- {t['term']}({tid}): {cut(t.get('definition') or '')}{banned}")
        out.append("")
    text = "\n".join(out)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{a.out} に書いた(指摘 {len(found)}件、スライド {len(want_slides)}枚、事実 {len(want_facts)}件、語 {len(want_terms)}件)")
    else:
        print(text)


if __name__ == "__main__":
    main()
