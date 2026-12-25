#!/usr/bin/env python3
"""資料を、6項目の合格基準(docs/stages/00-brief.md の「合格基準」)で採点し、検査の報告 09-report.md を書く。AI は使わない。

使い方:
  python3 tools/acceptance.py <資料のディレクトリ>            採点の結果を出す
  python3 tools/acceptance.py <資料のディレクトリ> --write    09-report.md も書く

- 結果は、合格、不合格、未確認のどれかである。全体は、全てが合格のときだけ合格とする。不合格があれば不合格、なければ未確認とする。
- 測るのは、機械の検査の結果、読み手の役の記録(runs/)、指摘の採否(rulings.yaml)、人の確認(acceptance.yaml)だけである。ここで新しい AI の確認は起こさない。
- 読み手の役が読んだ後に変わったスライドは、読んでいないものとして扱う。人の確認は、確かめた版と今の資料の版が同じときだけ数える。
- 合否に入れないものは「参考」に出す。
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C  # noqa: E402
import findings as F  # noqa: E402
import finish  # noqa: E402

REPORT = "09-report.md"
FEEDBACK = "feedback.yaml"
OK, NG, UNKNOWN = "合格", "不合格", "未確認"
MIN_PT = 9                    # 画面の文字の大きさの下限。資料の表現規約の limits.min_font_pt があれば、その値
EDGE = 12700                  # 枠が画面の外に出てもよい幅(1ポイント)
READER = "main-reader"
STOPPED = ("undefined-term", "too-technical")
UNREADABLE = ("unreadable-sentence",)
ACRONYM = re.compile(r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]+(?![A-Za-z0-9])")
DATED = re.compile(r"\d+\.\d+|(?:19|20)\d\d|令和|平成|第?\d+版")
STEP = re.compile(r"手順|操作")
PLACE = re.compile(r" > |を開|画面|メニュー|タブ|ボタン")
CREDIT = re.compile(r"出典|引用|提供|©|\(c\)", re.I)
PEOPLE = {"powerpoint": "PowerPoint で開いて、文字のはみ出しと配置のずれがないことを確かめた",
          "image-rights": "図と画像を、この配る範囲で使ってよいことを確かめた"}


class Grade:
    """採点の途中の状態。1項目は {name, rows: [(見たもの, 結果, 詳しいこと)], notes: [参考]}。"""

    def __init__(self, root):
        self.root = Path(root)
        self.d = C.Deck(root)
        self.items = []
        self.manuscript = self.d.production == "manuscript"
        self.found = F.state_of(root)
        self.conf = yaml.safe_load((self.root / C.ACCEPT).read_text(encoding="utf-8")) or {} if (self.root / C.ACCEPT).is_file() else {}
        self.rows = {}

    def item(self, name):
        self.items.append({"name": name, "rows": [], "notes": []})

    def add(self, what, state, detail):
        self.items[-1]["rows"].append((what, state, detail))

    def note(self, text):
        self.items[-1]["notes"].append(text)

    def judge(self, what, bad, good):
        """不合格の一覧から、合否の行を足す。"""
        self.add(what, NG if bad else OK, f"{len(bad)}件: " + "、".join(map(str, bad[:8])) + (" ほか" if len(bad) > 8 else "") if bad else good)

    def ledger(self, what, *cids):
        """機械の検査の結果をそのまま使う。受け入れ済みの不合格は、参考に出す。"""
        rows = [r for c in cids for r in self.results(c)]
        if not rows:
            return self.add(what, UNKNOWN, f"検査({'、'.join(cids)})の対象がない")
        bad = [f"{r['item'] or '全体'}({r['check']})" for r in rows if C.level(r) == "fail"]
        kept = [r for r in rows if r["verdict"] == "fail" and C.level(r) not in ("fail", "warning")]
        if kept:
            self.note(f"{what}: 受け入れ済みの不合格 {len(kept)}件")
        self.judge(what, bad, f"{len(rows)}件を確かめ、不合格 0件")

    def results(self, cid):
        if cid not in self.rows:
            self.run([cid])
        return self.rows[cid]

    def run(self, cids):
        """検査をまとめて実行する。文と語の検査(KX)は、題と要点(工程4)と、スライドの文(工程7)に当てる。"""
        picked = [(c, s) for c in cids for s in ((4, 7) if c.startswith("KX") else C.stages_of(C.ledger()[c])[:1])]
        rows = C.mark_accepted(self.root, C.run_checks(self.d, picked))
        self.rows.update({c: [r for r in rows if r["check"] == c] for c in cids})

    def person(self, item):
        """人の確認。今の資料の版で確かめたものだけを数える。"""
        now = finish.version(self.root) if self.manuscript else None
        rows = [x for x in C.dicts(self.conf.get("confirmed")) if x.get("item") == item]
        fresh = [x for x in rows if now is None or str(x.get("version")) == now]
        if not fresh:
            why = f"前に確かめた版({rows[-1].get('version')})から資料が変わった" if rows else f"{C.ACCEPT} に記録がない"
            return self.add(PEOPLE[item], UNKNOWN, why)
        x = fresh[-1]
        self.add(PEOPLE[item], OK if x.get("result") == "ok" else NG, f"{x.get('on')}、{x.get('by')}" + (f"、{x['note']}" if x.get("note") else ""))

    # -- 読み手の役の記録

    def reading(self):
        """主な読み手の通読の、スライドごとの最後の行。(スライドのID -> 行, 読んだ後に変わったか読んでいないID)。"""
        last = {}
        for name, doc in F.records(self.root):
            m = re.fullmatch(rf"runs/{READER}--(\d+)", name)
            if m:
                for s in C.dicts(doc.get("steps")):
                    if int(m.group(1)) >= last.get(s.get("slide"), (0,))[0]:
                        last[s.get("slide")] = (int(m.group(1)), doc.get("commit"), s)
        ids = [s.get("id") for s in self.d.story]
        stale = [i for i in ids if i not in last or not F.untouched(self.root, last[i][1], i)]
        return {k: v[2] for k, v in last.items()}, stale

    def reader(self, what, kinds, stale):
        """読み手の役の指摘。重大度が高のものと、採否のないものが残っていれば不合格とする。"""
        mine = [x for x in self.found if x["kind"] in kinds]
        bad = [f"{x['slide']}({x['problem'] or '重大度が高のまま残した'})" for x in mine
               if x["problem"] or (F.is_open(x) and x["row"].get("severity") not in ("中", "低"))]
        kept = [x for x in mine if F.is_open(x) and not x["problem"]]
        if kept:
            self.note(f"{what}: 理由をつけて残したもの {len(kept)}件(" + "、".join(f"{x['slide']}" for x in kept[:8]) + ")")
        if bad:
            self.judge(what, bad, "")
        elif stale:
            self.add(what, UNKNOWN, f"今の版で読んでいないスライドが {len(stale)}枚ある(" + "、".join(stale[:5]) + ")")
        else:
            self.add(what, OK, f"指摘 {len(mine)}件は、全て採否が決まり、残した重いものはない")


# ---------------------------------------------------------------- 6項目

def finished(g):
    """仕上がった資料のスライド。文だけの原稿の資料だけ。"""
    return finish.built(g.root)[0] if g.manuscript else []


def spec_texts(g):
    for name, s in g.d.slide_specs():
        story = g.d.story_by_id.get(s.get("id"), {})
        body = [v for _, v in C.body_strings(s.get("body"), g.d.all_ids()) if isinstance(v, str)]
        yield s, [C.text_of(story.get("title")), C.text_of(C.story_point(g.d, story)[0]), C.text_of(s.get("text")), *body]


def beginner(g, stale):
    g.item("はじめての読み手が、用語と略語で止まらずに読める")
    g.ledger("説明するスライドより前で、その語を使っていない", "K08-06")
    known = {a for t in g.d.terms for v in t.values() for a in ACRONYM.findall(yaml.safe_dump(v, allow_unicode=True))}
    known |= {a for x in C.as_list((g.d.load(C.TERMS) or {}).get("allowed")) for a in ACRONYM.findall(str(x))}
    seen = {}
    for s, texts in spec_texts(g):
        for t in texts:
            for a in ACRONYM.findall(C.strip_refs(t)):
                if a not in known:
                    seen.setdefault(a, s.get("id"))
    g.judge("略語が、全て語彙表にある", [f"{a}({sid})" for a, sid in seen.items()], "語彙表にない略語 0件")
    g.reader("読み手の役が、用語と説明の難しさで止まらない", STOPPED, stale)


def procedures(g, steps, stale):
    g.item("手順のスライドを見て、迷わず操作できる")
    rows = [(s.get("id"), texts) for s, texts in spec_texts(g)
            if s.get("body") and any(STEP.match(str(x.get("label") or "")) for x in C.dicts((s.get("body") or {}).get("data")))]
    if not rows:
        return g.add("手順のスライド", OK, "手順のスライドがない")
    bad = [i for i, _ in rows if steps.get(i, {}).get("can_do") is False]
    unread = [i for i, _ in rows if i in stale or not isinstance(steps.get(i, {}).get("can_do"), bool)]
    if bad:
        g.judge("読み手の役が、書いてあることだけで操作できる(can_do)", bad, "")
    elif unread:
        g.add("読み手の役が、書いてあることだけで操作できる(can_do)", UNKNOWN, f"手順 {len(rows)}枚のうち {len(unread)}枚に、今の版の判定がない")
    else:
        g.add("読み手の役が、書いてあることだけで操作できる(can_do)", OK, f"手順 {len(rows)}枚の全て")
    no_place = [i for i, texts in rows if not any(PLACE.search(x) for x in texts)]
    if no_place:
        g.note(f"画面のどこで操作するかの語が見つからない手順のスライド {len(no_place)}枚(" + "、".join(no_place[:10]) + ")。機械では要否を決められないため、合否に入れない")


def evidence(g):
    g.item("数値と主張が、全て出典と合い、出典の版と日付が分かる")
    g.ledger("数値が、全て素材台帳の事実と合う", "K07-11")
    g.ledger("事実の限定が、画面か、理由つきの記録に残る", "K07-14")
    used = {f for _, s in g.d.slide_specs() for f in C.as_list(s.get("sources"))}
    facts = [f for f in C.dicts(g.d.load(C.SOURCES)) if f.get("id") in used and f.get("kind") in ("fact", "opinion", "image")]
    bad = [f["id"] for f in facts if not C.text_of(f.get("source")).strip() or not DATED.search(f"{f.get('source')} {f.get('as_of')}")]
    g.judge("使った出典の全てに、版か日付がある", bad, f"外部の出典による事実 {len(facts)}件の全て")


def wording(g, stale):
    g.item("公用文の決まりに従う、普通の日本語である")
    cids = [c for c in C.machine_ids() if c.startswith("KX-") and c in C.CHECKS and C.applies(C.ledger()[c], g.d.production)]
    g.run(cids)
    g.ledger("文と語の機械の検査に、不合格がない", *[c for c in cids if not C.is_warning(c)])
    g.reader("読み手の役が、意味の取れない文で止まらない", UNREADABLE, stale)
    warn = sum(r["verdict"] == "fail" for c in cids if C.is_warning(c) for r in g.results(c))
    g.note(f"文と語の警告 {warn}件")


def layout(g):
    g.item("PowerPoint で開いて、文字のはみ出しと配置の崩れがない")
    if not g.manuscript:
        g.ledger("描画上の診断がない", "K08-04")
        return g.person("powerpoint")
    g.ledger("組み立てに、入らない文字と、使っていない中身がない", "K08-14")
    path = g.root / "build" / finish.PPTX
    if path.is_file():
        limit = g.d.limit("min_font_pt") or MIN_PT
        out, small, least = shapes(path, [s["id"] for s in finished(g)], limit)
        g.judge("部品が、全て画面の中に収まる", out, "画面の外に出た部品 0件")
        g.judge(f"文字の大きさが {limit}ポイント以上である", small, f"最も小さい文字は {least:g}ポイント")
    looked, open_, commits = set(), [], []
    for name, doc in F.records(g.root):
        for n, r in enumerate(C.dicts(doc.get("results")), 1):
            if r.get("check") == "K07-51":
                looked.add(r.get("item"))
                commits.append(doc.get("commit"))
    open_ = [f"{x['slide']}({x['problem'] or '残した'})" for x in g.found if x["kind"] == "K07-51" and F.is_open(x)]
    ids = [s["id"] for s in finished(g)]
    rest = [i for i in ids if i not in looked]
    if open_:
        g.judge("画像の検査の指摘が、残っていない", open_, "")
    elif rest or not ids:
        g.add("画像の検査の指摘が、残っていない", UNKNOWN, f"検査の記録がないスライドが {len(rest)}枚ある")
    else:
        g.add("画像の検査の指摘が、残っていない", OK, f"{len(ids)}枚の全てに記録がある")
    g.person("powerpoint")


def shapes(path, ids, limit):
    """(画面の外に出た部品, 小さい文字のあるスライド, 最も小さい文字)。"""
    from pptx import Presentation
    from pptx.oxml.ns import qn
    prs, out, small, least = Presentation(path), [], [], 999
    for sid, s in zip(ids, prs.slides):
        for sh in s.shapes:
            if None not in (sh.left, sh.top, sh.width, sh.height) and (
                    sh.left < -EDGE or sh.top < -EDGE or sh.left + sh.width > prs.slide_width + EDGE or sh.top + sh.height > prs.slide_height + EDGE):
                out.append(f"{sid}({sh.name})")
        sizes = [int(e.get("sz")) / 100 for r in s._element.iter(qn("a:r")) if C.text_of("".join(t.text or "" for t in r.iter(qn("a:t")))).strip()
                 for e in r.iter(qn("a:rPr")) if e.get("sz")]
        least = min([least, *sizes])
        if sizes and min(sizes) < limit:
            small.append(f"{sid}({min(sizes):g}ポイント)")
    return out, small, least


def pictures(g):
    g.item("図と画像を、配る範囲で使ってよい")
    path, wide = g.root / "build" / finish.PPTX, g.conf.get("distribution")
    shown, bad = [], []
    if path.is_file():
        from pptx import Presentation
        texts = finished(g)
        for i, s in enumerate(Presentation(path).slides):
            if any(sh.shape_type == 13 for sh in s.shapes):
                sid = texts[i]["id"] if i < len(texts) else f"{i + 1}枚目"
                shown.append(sid)
                if not any(CREDIT.search(sh.text_frame.text) for sh in s.shapes if sh.has_text_frame):
                    bad.append(sid)
        g.judge("画像のあるスライドに、出典の表示がある", bad, f"画像のあるスライド {len(shown)}枚の全て")
        words = [str(w) for w in C.as_list(g.conf.get("confidential"))]
        leak = [f"{s['id']}(「{w}」)" for s in texts for w in words if any(w in t for _, t in s["parts"])]
        if words:
            g.judge("外に出せない語が、画面にない", leak, f"{len(words)}語を探し、0件")
        elif "confidential" in g.conf:
            g.add("外に出せない語が、画面にない", OK, "探す語はないと決めている")
        else:
            g.add("外に出せない語が、画面にない", UNKNOWN, f"{C.ACCEPT} に confidential がない")
    else:
        g.add("画像のあるスライドに、出典の表示がある", UNKNOWN, "仕上がった資料がない")
    if wide not in ("internal", "external"):
        g.add("配る範囲が決まっている", UNKNOWN, f"{C.ACCEPT} の distribution がない")
    elif shown or not path.is_file():
        g.person("image-rights")
    g.note({"internal": "配る範囲: 社内", "external": "配る範囲: 社外"}.get(wide, "配る範囲: 未定"))


def grade(root):
    g = Grade(root)
    steps, stale = g.reading()
    beginner(g, stale)
    procedures(g, steps, stale)
    evidence(g)
    wording(g, stale)
    layout(g)
    pictures(g)
    return g


def state(item):
    got = [r[1] for r in item["rows"]]
    return NG if NG in got else UNKNOWN if UNKNOWN in got or not got else OK


def overall(items):
    got = [state(x) for x in items]
    return NG if NG in got else UNKNOWN if UNKNOWN in got else OK


# ---------------------------------------------------------------- 報告

def report(root):
    """検査の報告の文と、全体の結果。"""
    g = grade(root)
    out = ["# 検査の報告", "", "<!-- 道具 tools/acceptance.py が作った。直接は直さない -->", "", "## 合格基準", "", f"全体: **{overall(g.items)}**", "",
           "| 番号 | 基準 | 結果 |", "|---|---|---|"]
    out += [f"| {i} | {x['name']} | {state(x)} |" for i, x in enumerate(g.items, 1)]
    for i, x in enumerate(g.items, 1):
        out += ["", f"### {i}. {x['name']}", "", "| 見たもの | 結果 | 詳しいこと |", "|---|---|---|"]
        out += ["| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |" for r in x["rows"]]
        out += ["", *[f"- 参考: {n}" for n in x["notes"]]] if x["notes"] else []
    kept = [x for x in g.found if F.is_open(x) or x["row"].get("severity") == "低"]
    out += ["", "## 残した指摘と、重大度が低の指摘", ""]
    out += [f"- `{x['finding']}` {x['slide'] or '全体'}: {' '.join(x['note'].split())}(" + ("、".join(
        str(v) for v in (F.DECISIONS.get((x["row"] or {}).get("decision")), (x["row"] or {}).get("severity"), (x["row"] or {}).get("reason")) if v) or "採否なし") + ")" for x in kept] or ["なし"]
    said = C.dicts(yaml.safe_load((g.root / FEEDBACK).read_text(encoding="utf-8"))) if (g.root / FEEDBACK).is_file() else []
    out += ["", "## 完成の後に受けた指摘", "", f"{len(said)}件。合否には入れない。同じ指摘が次の資料で出なければ、品質を再現できたとみる。", ""]
    out += [f"- {x.get('said')}(防ぐ仕組み: {x.get('prevented_by') or 'まだない'})" for x in said]
    return "\n".join(out).rstrip("\n") + "\n", overall(g.items)


def main(argv=None):
    ap = argparse.ArgumentParser(description="6項目の合格基準で採点し、検査の報告を書く")
    ap.add_argument("deck")
    ap.add_argument("--write", action="store_true", help=f"{REPORT} を書く")
    a = ap.parse_args(argv)
    if not Path(a.deck).is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    text, result = report(a.deck)
    if a.write:
        (Path(a.deck) / REPORT).write_text(text, encoding="utf-8")
    print(text)
    return 0 if result == OK else 1


if __name__ == "__main__":
    sys.exit(main())
