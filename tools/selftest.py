#!/usr/bin/env python3
"""道具の自己確認。見本(tools/fixtures/mini)と、見本を壊す差分(tools/fixtures/breaks.yaml)で確かめる。

使い方:
  python3 tools/selftest.py                        全てを確かめる
  python3 tools/selftest.py --break K04-03 <出力先>  検査1件を不合格にする、壊した版を作る
  python3 tools/selftest.py --list                 壊し方の一覧を出す

確かめること:
  1. 見本が、工程0から7の実装済みの検査の全てに通る。警告も、書式の誤りもない。記録の書式も通る。
  2. 検査ごとに、壊した版が、その検査のIDで不合格(警告の検査は警告)になる。
  3. 書式と参照の確かめ、記録の書式の確かめが、壊した版で誤りを出す。
  4. 実装した検査と、未実装の理由の表が、台帳と合う。壊した版がない検査を一覧で出す。
  5. 状態の記録の命令(tools/status.py)が、決まりの通りに書き、拒む。
  6. 描画の道具(tools/render.py、tools/build.py)が見本を診断なしで描き、描画の結果を読む検査が、壊した版で不合格になる。
  7. 章のブランチの検査(K07-10)が、一時のGitのリポジトリに作った章のブランチで、合格と不合格になる。
     約束の期限と取り下げの検査(KX-30)が、一時のGitのリポジトリに残した約束の一覧の版で、合格と不合格になる。
  8. 執筆の確かめ(chapter_check.py)、字句の置き換え(wording.py)、記録の書き方の揺れの読み方が、決まりの通りに動く。
  9. 語彙表のない資料で、工程1の検査が書式の誤りを出さない。作業票の道具の --input が、決まりの通りに写し、拒む。
終了コード: 確かめに落ちたものがあれば1。
描画の確かめには、Node.js と Playwright の Chromium が要る(tools/patterns-data.md)。見本の検査は、一時の置き場に描いた結果で行う。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

import check as C
import status as S
import wording as W

HERE = Path(__file__).resolve().parent
MINI = HERE / "fixtures" / "mini"
BREAKS = HERE / "fixtures" / "breaks.yaml"
# 描画の結果を読む検査の壊し方。描く手順が要るため、breaks.yaml ではなく test_render の中に置く。
RENDER_CASES = {
    "K06-06": "型の対応表に、描画の実装が描けない型(histogram)を置く",
    "K06-11": "資料の表現規約で、色相の上限を1にし、円グラフの2つの項目に別の色相を割り当てる",
    "K06-15": "見本を描いた実物で、中身の下に描いた要点を題の直下の要点に変え、1枚に要点の文をもう1度書き足す",
    "K07-40": "描いた後の描画上の診断から、1枚の色の項目(文字と背景の色の差、隣り合う色の差、色相の数)を消す",
    "K07-41": "題が1行に収まらない、要点が2行を超える、先のない参照がある、を第1章に入れて描く",
    "K08-04": "付録のスライド仕様を消して描き、付録を仮置きか骨組みで描かせる",
}


def tool(name, *args):
    p = subprocess.run([sys.executable, str(HERE / name), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


_BUILD = {}


def render(deck, out=None, *args):
    """全スライドと型の見本を描く。出力先(既定は deck/build)を返す。"""
    out = Path(out) if out else Path(deck) / "build"
    code, text, err = tool("render.py", deck, "--no-png", "--out", out, *args)
    code2, text2, err2 = tool("render.py", deck, "--samples", "--no-png", "--out", out / "samples")
    return out, code, code2, text + err + text2 + err2


def fixture_build():
    """見本を描いた結果の置き場。見本のディレクトリには書かず、一時の置き場に1回だけ描く。"""
    if "dir" not in _BUILD:
        _BUILD["tmp"] = Path(tempfile.mkdtemp(prefix="selftest-build-"))
        _BUILD["dir"], _BUILD["code"], _BUILD["code_samples"], _BUILD["log"] = render(MINI, _BUILD["tmp"] / "build", "--pdf")
    return _BUILD["dir"]


def check(deck, *args):
    if Path(deck) == MINI:
        args = (*args, "--build", fixture_build())
    code, out, err = tool("check.py", deck, "--json", *args)
    try:
        return code, json.loads(out)
    except ValueError:
        raise SystemExit(f"check.py の出力を読めない: {args}\n{out}\n{err}")


def apply_edits(deck, edits):
    for e in edits:
        path = Path(deck) / e["file"]
        if e.get("delete"):
            path.unlink()
        elif "write" in e:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(e["write"], encoding="utf-8")
        else:
            text = path.read_text(encoding="utf-8")
            if text.count(e["old"]) != 1:
                raise SystemExit(f"壊し方が見本に合わない。{e['file']} に、次の文面がちょうど1か所ない:\n{e['old']}")
            path.write_text(text.replace(e["old"], e["new"]), encoding="utf-8")


def broken_copy(edits, dest=None):
    dest = Path(dest) if dest else Path(tempfile.mkdtemp(prefix="selftest-")) / "deck"
    shutil.copytree(MINI, dest)
    apply_edits(dest, edits)
    return dest


def load_breaks():
    return yaml.safe_load(BREAKS.read_text(encoding="utf-8"))


class Tally:
    def __init__(self):
        self.ok, self.ng = 0, []

    def expect(self, cond, name, detail=""):
        if cond:
            self.ok += 1
        else:
            self.ng.append(name)
            print(f"× {name}" + (f": {detail}" if detail else ""))


def test_fixture(t):
    for stage in range(0, 8):
        code, out = check(MINI, "--stage", stage)
        bad = sorted({r["check"] for r in out["results"] if r["verdict"] != "pass"})
        t.expect(code == 0 and not bad and not out["format_errors"], f"見本が工程{stage}の検査に通る",
                 f"終了コード {code}、通らない検査 {bad}、書式の誤り {out['format_errors']}")
    code, out, _ = tool("check.py", "--records", MINI)
    t.expect(code == 0, "見本の検査の記録と実行の記録が、書式の確かめに通る", out.strip())


def test_cases(t, breaks):
    def broken(case):
        deck = broken_copy(case["edits"])
        try:
            return check(deck, "--id", case["check"], *(["--stage", case["stage"]] if "stage" in case else []))
        finally:
            shutil.rmtree(deck.parent)

    # 壊した版は互いに関わらないため、並べて検査する。結果は、壊し方の一覧の順に確かめる
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
        results = list(pool.map(broken, breaks["cases"]))
    for case, (code, out) in zip(breaks["cases"], results):
        cid = case["check"]
        rows = [r for r in out["results"] if r["check"] == cid and r["verdict"] == "fail"
                and ("item" not in case or r["item"] == case["item"])]
        want = "warning" if C.is_warning(cid) else "fail"
        ok = bool(rows) and all(r["level"] == want for r in rows) and (want == "warning" or code == 1)
        t.expect(ok, f"{cid} が壊した版で{'警告' if want == 'warning' else '不合格'}になる({case['how']})",
                 f"終了コード {code}、行 {[(r['item'], r['level']) for r in out['results'] if r['check'] == cid][:5]}")


def test_format(t, breaks):
    for case in breaks["format"]:
        deck = broken_copy(case["edits"])
        code, out = check(deck, "--stage", case["stage"])
        hit = [e for e in out["format_errors"] if case["expect"] in e["error"]]
        t.expect(code == 1 and bool(hit), f"書式の確かめが誤りを出す({case['name']})", f"{out['format_errors'][:3]}")
        shutil.rmtree(deck.parent)
    for case in breaks["records"]:
        deck = broken_copy(case["edits"])
        code, out, _ = tool("check.py", "--records", deck)
        t.expect(code == 1 and case["expect"] in out, f"記録の書式の確かめが誤りを出す({case['name']})", out.strip()[:200])
        shutil.rmtree(deck.parent)


def test_tables(t, breaks, rendered=()):
    """rendered は、test_render が壊した版で確かめた検査のID。"""
    table, orphan = C.coverage()
    t.expect(not orphan, "実装した検査と未実装の理由の表が、台帳と合う", f"{orphan}")
    covered = {c["check"] for c in breaks["cases"]} | set(rendered)
    unknown = sorted(covered - set(C.CHECKS))
    t.expect(not unknown, "壊し方が、実装した検査だけを指す", f"{unknown}")
    return [c for c in C.CHECKS if c not in covered]


def diag(build, sub=None):
    path = (build / sub if sub else build) / "diagnostics.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc, {s["id"]: s for s in doc["slides"]}


def failed(deck, cid, *args):
    code, out = check(deck, "--id", cid, *args)
    return [r for r in out["results"] if r["check"] == cid and r["verdict"] == "fail"]


def test_render(t):
    """描画の道具と、描画の結果を読む検査(K06-06、K06-11、K06-15、K07-40、K07-41、K08-04)。壊した版で確かめた検査のIDを返す。"""
    covered = set()

    def broken(cid, rows, cond):
        covered.add(cid)
        t.expect(bool(rows) and all(r["level"] == "fail" for r in rows) and cond,
                 f"{cid} が壊した版で不合格になる({RENDER_CASES[cid]})", f"{[(r['item'], r['reason']) for r in rows][:4]}")

    build = fixture_build()
    t.expect(_BUILD["code"] == 0 and _BUILD["code_samples"] == 0, "見本を、描画上の診断(エラー)なしで描く", _BUILD["log"][-600:])
    doc, slides = diag(build)
    kinds = {}
    for e in doc["slides"]:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    want = {"目次": 1, "章扉": 2, "本編": 9, "節のまとめ": 1, "章のまとめ": 2, "付録の扉": 1, "付録": 3, "出典の一覧": 1}
    t.expect(kinds == want, "自動で作るスライドが、正本の決まりの通りに入る", f"{kinds}")
    t.expect(all(len(e["title"]) == 1 for e in doc["slides"]) and all(len(e["point"]) <= 1 for e in doc["slides"]),
             "全てのスライドで、題が1か所、要点が1か所以下である")
    t.expect(slides["ch1-s6"]["point"] == ["応答率は、午前が48%で、午後の74%より低い"] and slides["ch1-s2"]["point"] == [],
             "節の要点を引くスライドに節の要点を描き、要点のないスライドに要点を描かない", f"{slides['ch1-s6']['point']}、{slides['ch1-s2']['point']}")
    text = (build / "deck.html").read_text(encoding="utf-8")
    body = __import__("re").sub(r"<[^>]+>", " ", text.split("<body>", 1)[1])
    t.expect("ch1-s2" not in body and "F016" not in body and "{" not in body and "応答率の数え方」に示す" in body,
             "読み手向けの出力に内部のIDを出さず、参照を題に置き換える")
    t.expect((build / "deck.pdf").is_file() and (build / "deck.pdf").stat().st_size > 10000 and "iframe" not in text,
             "全スライドを、1つの HTML と1つの PDF に出す")
    try:
        from pypdf import PdfReader
        pages = len(PdfReader(str(build / "deck.pdf")).pages)
        t.expect(pages == doc["count"], "PDF のページの数が、スライドの数と合う", f"{pages}ページ、{doc['count']}枚")
    except ImportError:
        pass
    for cid in ("K06-06", "K06-11", "K06-15", "K07-40", "K07-41", "K08-04"):
        t.expect(not failed(MINI, cid), f"{cid} が見本の描画の結果で合格になる")
    for level, n in (("toc", 3), ("skeleton", 20), ("placeholder", 20)):
        out = _BUILD["tmp"] / level
        code, text, err = tool("build.py", MINI, "--level", level, "--no-png", "--out", out)
        d = json.loads((out / "diagnostics.json").read_text(encoding="utf-8")) if (out / "diagnostics.json").is_file() else {}
        t.expect(code == 0 and d.get("count") == n, f"確認用の資料({level})を、診断なしで {n}枚描く", (text + err)[-300:])
    # 描いていない資料と、描いた後に成果物が変わった資料は、不合格にする
    deck = broken_copy([])
    rows = failed(deck, "K07-41")
    t.expect(rows and "描画の結果がない" in rows[0]["reason"], "描画の結果がないと、K07-41 が不合格になる")
    _, c1, c2, log = render(deck)
    t.expect(c1 == 0 and c2 == 0 and not failed(deck, "K07-41") and not failed(deck, "K06-11"), "描いた後は、K07-41 と K06-11 が合格になる", log[-300:])
    # 描画上の診断に、色の差と色相の数の項目がない
    path = deck / "build" / "diagnostics.json"
    saved = path.read_text(encoding="utf-8")
    d = json.loads(saved)
    for e in d["slides"]:
        if e["id"] == "ch1-s4":
            del e["colors"]
    path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    rows = failed(deck, "K07-40")
    broken("K07-40", rows, [r["item"] for r in rows] == ["ch1-s4"]
           and all(m in rows[0]["reason"] for m in ("text-contrast", "adjacent-contrast", "hue-count")))
    path.write_text(saved, encoding="utf-8")
    t.expect(not failed(deck, "K07-40"), "描画上の診断に色の項目があれば、K07-40 が合格になる")
    # 見本を描いた実物で、要点を決めた位置と違う位置に描き、要点の文を2回出す
    spath = deck / "build" / "samples" / "deck.html"
    ssaved = spath.read_text(encoding="utf-8")
    moved = ssaved.replace('<div class="point below" data-role="point">', '<div class="point" data-role="point">')
    point = "問い合わせの件数は、2024年度の月平均3,000件から2025年度の4,200件に増えた"
    at = moved.index('<div class="slide" data-sid="ch2-s1"')
    moved = moved[:at] + moved[at:].replace('data-role="title">', f'data-role="title">{point}', 1)
    spath.write_text(moved, encoding="utf-8")
    rows = failed(deck, "K06-15")
    broken("K06-15", rows, {r["item"] for r in rows} == {"ch1-s3", "ch1-s4", "ch1-s6", "ch2-s1"}
           and "決めた位置(below-body)でない" in next(r["reason"] for r in rows if r["item"] == "ch1-s4"))
    spath.write_text(ssaved, encoding="utf-8")
    t.expect(not failed(deck, "K06-15"), "見本の要点が決めた位置に1回だけあれば、K06-15 が合格になる")
    apply_edits(deck, [{"file": "07-slides/ch2.yaml", "old": "highlight: after", "new": "highlight: before"}])
    rows = failed(deck, "K07-41")
    t.expect(rows and "古い" in rows[0]["reason"], "描いた後にスライド仕様が変わると、K07-41 が不合格になる")
    # 題が1行に収まらない、要点が2行を超える、強調が2か所以上、を診断に出す
    apply_edits(deck, [
        {"file": "04-storyline.yaml", "old": "title: 年度ごとの応答率\n", "new": "title: 2024年度と2025年度の窓口の代表番号への着信に対する年度ごとの応答率の変化の一覧\n"},
        {"file": "04-storyline.yaml", "old": "point: 応答できなかった社員のかけ直しが、着信をさらに増やしている",
         "new": "point: " + "応答できなかった社員のかけ直しが、着信をさらに増やしている。" * 5},
        {"file": "07-slides/ch1.yaml", "old": "- {label: 応答した着信, value: F001}", "new": "- {label: 応答した着信, value: F001, highlight: true}"},
        {"file": "07-slides/ch1.yaml", "old": "数え方は「{ch1-s2}」に示す", "new": "数え方は ch1-s2 と「{ch9-s9}」に示す"},
    ])
    _, c1, c2, log = render(deck)
    doc, slides = diag(deck / "build")
    kind_of = lambda sid: {x["kind"] for x in slides[sid]["diagnostics"]}
    t.expect(c1 == 1 and "title-lines" in kind_of("ch1-s1"), "題が1行に収まらないと、診断に出る", f"{kind_of('ch1-s1')}")
    t.expect("point-lines" in kind_of("ch1-s3"), "要点が2行を超えると、診断に出る", f"{kind_of('ch1-s3')}")
    t.expect("emphasis" in kind_of("ch1-s4"), "強調が2か所以上あると、診断に出る", f"{kind_of('ch1-s4')}")
    t.expect({"internal-id", "unrendered"} <= kind_of("ch1-s3"), "内部のIDと、先のない参照が、診断に出る", f"{kind_of('ch1-s3')}")
    rows = failed(deck, "K07-41", "--chapter", "ch1")
    broken("K07-41", rows, {r["item"] for r in rows} >= {"ch1-s1", "ch1-s3"} and all(r["reason"] == "描画上の診断がある" for r in rows)
           and "title-lines" in next(r["quote"] for r in rows if r["item"] == "ch1-s1"))
    t.expect(not failed(deck, "K07-41", "--chapter", "ch2"), "K07-41 が、診断のある章だけで不合格になる")
    t.expect(bool(failed(deck, "K08-04")) and bool(failed(deck, "K06-11")), "K08-04 と K06-11 が、診断のある資料で不合格になる")
    shutil.rmtree(deck.parent)
    # 描けない型と、スライド仕様のないスライド
    deck = broken_copy([{"file": "06-patterns.yaml", "old": "pattern: bar-chart", "new": "pattern: histogram"},
                        {"file": "07-slides/appendix.yaml", "delete": True}])
    render(deck)
    rows = failed(deck, "K06-06")
    broken("K06-06", rows, [r["item"] for r in rows] == ["histogram"] and "描けない型" in rows[0]["reason"])
    rows = failed(deck, "K08-04")
    broken("K08-04", rows, {"ap-s1", "ap-s2"} <= {r["item"] for r in rows}
           and all("スライド仕様から描いていない" in r["reason"] for r in rows if r["item"] in ("ap-s1", "ap-s2")))
    shutil.rmtree(deck.parent)
    # 見本の色相の数が、上限を越える
    deck = broken_copy([{"file": "style.yaml", "old": "point_position:\n",
                         "new": "common:\n  max_hues_per_slide: 1\n  colors: {応答した着信: '#1E3A8A', 応答できなかった着信: '#FDE68A'}\npoint_position:\n"}])
    render(deck)
    rows = failed(deck, "K06-11")
    broken("K06-11", rows, [r["item"] for r in rows] == ["ch1-s4"] and "hue-count" in rows[0]["quote"])
    shutil.rmtree(deck.parent)
    return covered


def test_versus(t):
    """2案の対比(versus)の描き方。見本の前後の対比のスライドを、2案の対比に書き換えて描く。"""
    old = """    type: before-after
    data:
      before: {label: 前の年度, value: F009}
      after: {label: 今の年度, value: F008}
    highlight: after
"""
    good = """    type: versus
    data:
      left: {label: 選ばない書き方, items: [左の一, 左の二]}
      right: {label: 選ぶ書き方, items: [右の一, 右の二, 右の三], note: 右の補足}
    highlight: right
"""
    deck = broken_copy([{"file": "07-slides/ch2.yaml", "old": old, "new": good}])
    base = (deck / "07-slides" / "ch2.yaml").read_text(encoding="utf-8")

    def draw(body):
        (deck / "07-slides" / "ch2.yaml").write_text(base.replace(good, body), encoding="utf-8")
        tool("render.py", deck, "--no-png", "--only", "ch2-s1")
        _, slides = diag(deck / "build")
        text = (deck / "build" / "deck.html").read_text(encoding="utf-8")
        return slides["ch2-s1"]["diagnostics"], text[text.index('data-sid="ch2-s1"'):].split("</svg>", 1)[0]

    diags, svg = draw(good)
    t.expect(not diags, "versus を、描画上の診断なしで描く", f"{diags}")
    boxes = {m[1]: m[0] for m in re.findall(r'<rect ([^>]*?data-name="(left|right)"[^>]*)/>', svg)}
    val = lambda key, a: float(re.search(rf'(?:^| ){a}="([\d.]+)"', boxes[key]).group(1))
    t.expect(set(boxes) == {"left", "right"} and all(val("left", a) == val("right", a) for a in ("y", "width", "height"))
             and val("left", "x") + val("left", "width") < val("right", "x"), "versus の左右の枠を、同じ大きさで、同じ高さに並べる", f"{boxes}")
    t.expect("<polyline" not in svg, "versus に、順序を伝える矢印を描かない")
    ys = {w: re.search(rf'y="([\d.]+)"[^>]*>{w}<', svg) for w in ("左の一", "右の一", "左の二", "右の二", "右の三", "右の補足")}
    t.expect(all(ys.values()) and ys["左の一"][1] == ys["右の一"][1] and ys["左の二"][1] == ys["右の二"][1]
             and float(ys["右の補足"][1]) > float(ys["右の三"][1]), "versus の同じ番号の項目を同じ高さに揃え、補足を項目の下に描く", f"{ys}")
    t.expect(val("right", "stroke-width") > val("left", "stroke-width"), "versus の強調を、指定した側にだけ付ける")
    # 中身の欠けと、書き方の誤り、あふれは、描けたことにしない
    for what, body, kind in (
            ("右がない", good.replace("      right: {label: 選ぶ書き方, items: [右の一, 右の二, 右の三], note: 右の補足}\n", ""), "unrendered"),
            ("items がない", good.replace("items: [左の一, 左の二]", "items: []"), "unrendered"),
            ("label がない", good.replace("label: 選ばない書き方, ", ""), "unrendered"),
            ("highlight が left と right のどちらでもない", good.replace("highlight: right", "highlight: after"), "unrendered"),
            ("項目が多すぎる", good.replace("右の三]", "右の三" + ", 右の項目" * 9 + "]"), "overflow")):
        diags, _ = draw(body)
        t.expect(kind in {d["kind"] for d in diags if d["severity"] == "error"}, f"versus で{what}と、診断に出る", f"{diags}")
    shutil.rmtree(deck.parent)


def test_pptx(t):
    """PPTX の出力(render_pptx.py)。描ける型は文字の欠けなしで書き、描けない型、あふれ、文字の欠けを見逃さない。"""
    try:
        import render_pptx as X
    except SystemExit as e:
        t.expect(False, "python-pptx で PPTX を書ける", str(e))
        return
    from pptx import Presentation
    import yaml
    deck = broken_copy([])
    chapter = deck / "07-slides" / "ch2.yaml"
    specs = yaml.safe_load(chapter.read_text(encoding="utf-8"))
    out = deck.parent / "out.pptx"

    def draw(body):
        first = dict(specs[0], body=body)
        chapter.write_text(yaml.safe_dump([first] + specs[1:], allow_unicode=True), encoding="utf-8")
        pages = X.build(deck, out, only=["ch2-s1"])
        return pages, [d["kind"] for d in pages[0].ctx.diags if d["severity"] == "error"]

    bodies = {
        "statement": {"caveat": "補足の文", "highlight": "point"},
        "plain-list": {"items": ["一つ目", {"text": "二つ目", "sub": ["中の項目"]}], "highlight": "items[1]"},
        "table": {"columns": ["項目", "書き方"], "rows": [["一", "左の書き方"], ["二", "右の書き方"]], "highlight": "rows[1]"},
        "step-flow": {"steps": [{"name": "始める"}, {"name": "終える", "description": ["説明の一", "説明の二"]}]},
        "cause-chain": {"chain": ["原因の文", "結果の文"], "example": "例の文"},
        "before-after": {"before": {"label": "前", "text": "前の文"}, "after": {"label": "後", "text": "後の文"}, "highlight": "after"},
        "versus": {"left": {"label": "左", "items": ["左の一", "左の二"]}, "right": {"label": "右", "items": ["右の一"], "note": "右の補足"}},
        "flowchart": {"scenario": "S-expense-apply", "labels": {"R-attach": {"condition": "領収書は\nある?", "label": "添付する"}, "R-submit": {"label": "申請する"}}},
        "pie-chart": {"data": [{"label": "応答した着信", "value": "F001"}, {"label": "応答できなかった着信", "value": "F015"}], "highlight": "応答できなかった着信"},
        "tree": {"root": "根", "children": [{"name": "枝", "children": ["葉の一", "葉の二"]}]},
        "er-diagram": {"elements": ["E-applicant", "E-ui-receipt", "E-ui-submit"], "relations": ["R-attach", "R-next", "R-back"], "highlight": "R-next",
                       "annotations": {"E-applicant": "要素の注記"}},
        "architecture-diagram": {"elements": ["E-applicant", "E-form", "E-ui-receipt", "E-ui-submit"], "highlight": "E-form",
                                 "relations": ["R-attach", "R-in-1", "R-in-2", "R-next"], "details": {"E-applicant": ["一覧の一", "一覧の二"]}},
    }
    model = deck / "01-model.yaml"      # 戻る線(曲線)と、中に部品を持つ要素を足す
    doc = yaml.safe_load(model.read_text(encoding="utf-8"))
    doc["elements"].append({"id": "E-form", "kind": "component", "name": "申請の画面", "evidence": ["F021"]})
    doc["relations"] += [{"id": i, "kind": k, "from": a, "to": b, "label": label, "mode": "unknown", "evidence": ["F021"]} for i, k, a, b, label in (
        ("R-next", "send", "E-ui-receipt", "E-ui-submit", "次へ進む"), ("R-back", "send", "E-ui-submit", "E-applicant", "結果を知らせる"),
        ("R-in-1", "contain", "E-form", "E-ui-receipt", ""), ("R-in-2", "contain", "E-form", "E-ui-submit", ""))]
    model.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    # graphviz がない環境では、何が足りないかを示して止まり、ファイルを書かない
    graphs, path = ("er-diagram", "architecture-diagram"), os.environ["PATH"]
    X.R.font_width("あ", 20)      # 字体は、PATH を空にする前に探しておく
    for typ in graphs:
        os.environ["PATH"] = str(deck.parent)
        try:
            draw({"type": typ, **bodies[typ]})
            said = "止まらなかった"
        except SystemExit as e:
            said = str(e)
        finally:
            os.environ["PATH"] = path
        t.expect("graphviz" in said and "がない" in said and not out.exists(), f"graphviz がないと、PPTX の {typ} は、足りないものを示して止まる", said)
    t.expect(set(bodies) == set(X.PATTERNS), "PPTX で描ける型の全てを確かめる", f"{X.PATTERNS}")
    for typ, body in bodies.items():
        if typ in graphs and not shutil.which("dot"):
            print(f"確かめていない: PPTX の {typ}(graphviz がない)")
            continue
        pages, errors = draw({"type": typ, **body})
        t.expect(not errors, f"PPTX に {typ} を、文字の欠けもあふれもなしで書く", f"{pages[0].ctx.diags}")
        kinds = {s.shape_type for s in Presentation(out).slides[0].shapes}
        t.expect(not any("PICTURE" in str(k) for k in kinds), f"PPTX の {typ} に、画像を使わない", f"{kinds}")
        if typ in graphs:
            from lxml import etree
            xml = etree.tostring(Presentation(out).slides[0]._element, encoding="unicode")
            want, how = ("cubicBezTo", "曲がる線を、曲線の図形で描く") if typ == "er-diagram" else ("stCxn", "辺の中央に付くまっすぐな線を、図形につなぐ")
            t.expect(want in xml, f"PPTX の {typ} は、{how}", xml[-300:])
    _, errors = draw({"type": "plain-list", "items": [f"{n}番目の項目" for n in range(20)]})
    t.expect("overflow" in errors, "PPTX で、収まらない箇条書きを診断に出す", f"{errors}")
    _, errors = draw({"type": "bar-chart", "data": []})
    t.expect("unrendered" in errors, "PPTX で、描けない型を診断に出す", f"{errors}")
    # 確認用の描画では収まり、PowerPoint の字体の幅では収まらない版。描画上の診断に出て、K07-41 が不合格になる
    items = [{"text": "あいうえおかきくけこさしすせそ", "sub": ["ひらがなのつづくながいぶんをならべて、はばのちがいをたしかめるための、いちぎょうのれいのぶんである。"]} for _ in range(5)]
    chapter.write_text(yaml.safe_dump([dict(specs[0], body={"type": "plain-list", "items": items}, text=None)] + specs[1:], allow_unicode=True), encoding="utf-8")
    render(deck)
    msgs = [d["message"] for s in json.loads((deck / "build" / "diagnostics.json").read_text(encoding="utf-8"))["slides"] if s["id"] == "ch2-s1"
            for d in s["diagnostics"] if d["severity"] == "error"]
    t.expect(msgs and all(m.startswith("PowerPoint の字体の幅では") for m in msgs), "確認用の描画では収まるあふれを、PowerPoint の字体の幅で見つける", f"{msgs}")
    t.expect("ch2-s1" in {r["item"] for r in failed(deck, "K07-41", "--chapter", "ch2")}, "PowerPoint の字体の幅でのあふれで、K07-41 が不合格になる")
    # 書いた後に文字が欠けた版
    pages, _ = draw({"type": "tree", **bodies["tree"]})
    prs = Presentation(out)
    shape = next(s for s in prs.slides[0].shapes if s.has_text_frame and s.text_frame.text == "葉の一")
    shape._element.getparent().remove(shape._element)
    prs.save(out)
    pages[0].ctx.diags.clear()
    old = X.R.use_ruler(X.ruler)
    X.verify(out, pages, X.R.Deck(deck, "full"))
    X.R.use_ruler(old)
    t.expect("text-parity" in {d["kind"] for d in pages[0].ctx.diags}, "PPTX で、確認用の描画にある文字の欠けを診断に出す", f"{pages[0].ctx.diags}")
    shutil.rmtree(deck.parent)


def test_built_text(t):
    """ビルドした実物(deck.html)の文を読む検査(K08-05、K08-06)。壊した版を確かめた検査のIDを返す。"""
    import re
    for cid in ("K08-05", "K08-06"):
        t.expect(not failed(MINI, cid), f"{cid} が見本の描画の結果で合格になる", f"{failed(MINI, cid)[:3]}")
    deck = broken_copy([])
    for cid in ("K08-05", "K08-06"):
        rows = failed(deck, cid)
        t.expect(rows and "描画の結果がない" in rows[0]["reason"], f"描画の結果がないと、{cid} が不合格になる", f"{rows[:1]}")
    render(deck)
    page = deck / "build" / "deck.html"
    text = page.read_text(encoding="utf-8")
    cut = re.sub(r'<section id="s\d+"><div class="cap">[^<]*</div><div class="frame"><div class="slide" data-sid="ch1-1-summary">.*?</section>', "", text, flags=re.S)
    cut = cut.replace('data-role="title">着信の内訳<', 'data-role="title">着信の内訳の一覧<', 1)
    cut = cut.replace('data-role="point">応答率は、午前が48%で、午後の74%より低い<', 'data-role="point">応答率は、午前が低い<', 1)
    page.write_text(cut, encoding="utf-8")
    rows = failed(deck, "K08-05")
    got = {r["item"]: r["reason"] for r in rows}
    t.expect(len(cut) < len(text) and "節のまとめ(ch1)" in got and "題が" in got.get("ch1-s4", "") and "要点が" in got.get("ch1-s6", "")
             and None in got, "K08-05 が、ビルドした実物のスライドの欠け、題と要点の違いで不合格になる", f"{got}")
    page.write_text(text, encoding="utf-8")
    t.expect(not failed(deck, "K08-05"), "描き直した実物に戻すと、K08-05 が合格になる")
    apply_edits(deck, [{"file": "04-storyline.yaml", "old": "title: 着信の内訳\n", "new": "title: 着信の内訳の一覧\n"}])
    rows = failed(deck, "K08-05")
    t.expect(rows and "古い" in rows[0]["reason"], "描いた後にストーリーラインが変わると、K08-05 が不合格になる", f"{rows[:1]}")
    shutil.rmtree(deck.parent)
    # 語を、定義するスライドより前で使う
    deck = broken_copy([{"file": "terms.yaml", "old": "term: 着信\n    kind: noun\n    definition: 窓口の代表番号にかかった電話の1回\n    defined_in: ch1-s2",
                         "new": "term: 着信\n    kind: noun\n    definition: 窓口の代表番号にかかった電話の1回\n    defined_in: ch1-s3"}])
    render(deck)
    rows = failed(deck, "K08-06")
    t.expect([r["item"] for r in rows] == ["T-incoming-call"] and "ch1-s2 で使われている" in rows[0]["reason"],
             "K08-06 が、defined_in のスライドより前で使った語で不合格になる", f"{[(r['item'], r['reason']) for r in rows]}")
    shutil.rmtree(deck.parent)
    return ["K08-05", "K08-06"]


def test_annotations(t):
    """注釈の印と説明の位置を読む検査(K07-18)。壊した版を確かめた検査のIDを返す。"""
    cid = "K07-18"
    t.expect(not failed(MINI, cid), f"{cid} が見本の描画の結果で合格になる", f"{failed(MINI, cid)[:3]}")
    deck = broken_copy([])
    rows = failed(deck, cid)
    t.expect(rows and "描画の結果がない" in rows[0]["reason"], f"描画の結果がないと、{cid} が不合格になる", f"{rows[:1]}")
    render(deck)
    path = deck / "build" / "diagnostics.json"
    saved = path.read_text(encoding="utf-8")
    d = json.loads(saved)
    anns = next(e for e in d["slides"] if e["id"] == "ap-s3").get("annotations") or []
    t.expect(len(anns) == 2 and all({"target", "mark", "caption"} <= set(a) for a in anns),
             "注釈つきの画像の、対象、印、説明の位置を診断に書く", f"{anns}")
    # 描いた後の診断で、1つ目の印を、指す対象の左上の角に重ねる
    tx, ty = anns[0]["target"][:2]
    anns[0]["mark"] = [tx - 10, ty - 10, 34, 34]
    path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    rows = failed(deck, cid)
    t.expect([r["item"] for r in rows] == ["ap-s3"] and all(r["level"] == "fail" for r in rows) and "の印が、指す対象に" in rows[0]["reason"],
             f"{cid} が壊した版で不合格になる(描いた後の診断で、印を指す対象に重ねる)", f"{[(r['item'], r['reason']) for r in rows]}")
    del next(e for e in d["slides"] if e["id"] == "ap-s3")["annotations"]
    path.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    rows = failed(deck, cid)
    t.expect(rows and "位置が、描画上の診断にない" in rows[0]["reason"], f"印と説明の位置が診断にないと、{cid} が不合格になる", f"{rows[:1]}")
    path.write_text(saved, encoding="utf-8")
    t.expect(not failed(deck, cid), f"描いた診断に戻すと、{cid} が合格になる")
    shutil.rmtree(deck.parent)
    return [cid]


def test_banned_copy(t):
    """使わない語(KX-18)は、根拠の事実の限定を文字列のまま写した部分を見ない。"""
    q = "入電の記録がある日"
    deck = broken_copy([{"file": "01-sources.yaml", "old": "応答率は62%\"\n  qualifiers: [2025年度, 代表番号への着信]", "new": f"応答率は62%\"\n  qualifiers: [2025年度, 代表番号への着信, {q}]"},
                        {"file": "04-storyline.yaml", "old": "point: 応答率は、2024年度の81%から19ポイント下がった", "new": f"point: 応答率は、2024年度の81%から19ポイント下がった。{q}に限る"}])
    _, out = check(deck, "--id", "KX-18", "--stage", 4)
    bad = [r for r in out.get("results", []) if r["verdict"] == "fail"] if isinstance(out, dict) else out
    t.expect(not bad, "KX-18 は、根拠の事実の限定を文字列のまま写した部分の使わない語を見ない", str(bad)[:300])
    deck = broken_copy([{"file": "04-storyline.yaml", "old": "point: 応答率は、2024年度の81%から19ポイント下がった", "new": f"point: 応答率は、2024年度の81%から19ポイント下がった。{q}に限る"}])
    _, out = check(deck, "--id", "KX-18", "--stage", 4)
    bad = [r for r in out.get("results", []) if r["verdict"] == "fail"] if isinstance(out, dict) else out
    t.expect(bool(bad), "事実の限定にない使わない語は、KX-18 が止める", str(out)[:300])


def test_claim_why(t):
    """理由の言い換え(KX-32)は、工程2で、理由の対象の語の自分の定義を、語を含まなくても見る。"""
    deck = broken_copy([{"file": "terms.yaml", "old": "definition: 代表番号への着信のうち、担当者が応答した着信の割合",
                         "new": "definition: 担当者が足りないため下がりやすい、代表番号への着信のうち、担当者が応答した着信の割合"}])
    _, out = check(deck, "--id", "KX-32", "--stage", 2)
    rows = [r for r in out.get("results", []) if str(r.get("item")).startswith("T-answer-rate")] if isinstance(out, dict) else out
    t.expect(rows and rows[0]["verdict"] != "pass", "KX-32 は、理由の対象の語の定義が別の理由を述べると警告する", str(out)[:300])


def test_promise_history(t):
    """約束の期限と取り下げ(KX-30)。一時のリポジトリに約束の一覧の版を残して確かめる。確かめた検査のIDを返す。"""
    repo = Path(tempfile.mkdtemp(prefix="selftest-git-")) / "repo"
    deck = repo / "deck"
    shutil.copytree(MINI, deck)
    path = deck / "promises.yaml"
    base = path.read_text(encoding="utf-8")

    def git(*args):
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    def rows():
        code, out, err = tool("check.py", deck, "--json", "--id", "KX-30", "--stage", "7")
        try:
            return {r["item"]: r for r in json.loads(out)["results"] if r["check"] == "KX-30"}
        except ValueError:
            return {None: {"verdict": "fail", "reason": (out + err)[-200:]}}

    got = rows()
    t.expect(set(got) == {None} and got[None]["verdict"] == "pass" and "Git" in (got[None].get("quote") or ""),
             "Gitのリポジトリの外では、KX-30 が判定しない", f"{got}")
    git("-c", "init.defaultBranch=main", "init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    t.expect(all(r["verdict"] == "pass" for r in rows().values()), "載せたときのままの約束で、KX-30 が合格になる", f"{rows()}")
    path.write_text(base.replace("due: 4\n    fulfilled_by: [ch2-s3]\n    look_for: [経費", "due: 6\n    fulfilled_by: [ch2-s3]\n    look_for: [経費", 1),
                    encoding="utf-8")
    got = rows().get("PM-01") or {}
    t.expect(got.get("verdict") == "fail" and "due_moved" in (got.get("reason") or ""),
             "期限を記録なしで後ろへずらすと、KX-30 が不合格になる", f"{got}")
    path.write_text(path.read_text(encoding="utf-8").replace("    position: last\n",
                    "    position: last\n    due_moved:\n      - {to: 6, record: D001}\n", 1), encoding="utf-8")
    got = rows().get("PM-01") or {}
    t.expect(got.get("verdict") == "pass", "ずらした先と記録(decisions.md の判断)を due_moved に書くと、KX-30 が合格になる", f"{got}")
    path.write_text(path.read_text(encoding="utf-8").replace("record: D001", "record: D999"), encoding="utf-8")
    got = rows().get("PM-01") or {}
    t.expect(got.get("verdict") == "fail" and "記録" in (got.get("reason") or ""),
             "due_moved の記録が資料にないと、KX-30 が不合格になる", f"{got}")
    path.write_text(base[:base.index("  - id: PM-02")], encoding="utf-8")
    got = rows().get("PM-02") or {}
    t.expect(got.get("verdict") == "fail" and "withdrawn" in (got.get("reason") or ""),
             "コミットした約束を一覧から消すと、KX-30 が不合格になる", f"{got}")
    shutil.rmtree(repo.parent)
    return ["KX-30"]


def test_branch(t):
    """章のブランチの変更(K07-10)。一時のリポジトリに見本を置き、章のブランチを作って確かめる。確かめた検査のIDを返す。"""
    repo = Path(tempfile.mkdtemp(prefix="selftest-git-")) / "repo"
    deck = repo / "deck"
    shutil.copytree(MINI, deck)

    def git(*args):
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)

    def rows(*args):
        code, out, err = tool("check.py", deck, "--json", "--id", "K07-10", *args)
        try:
            return code, [r for r in json.loads(out)["results"] if r["check"] == "K07-10"]
        except ValueError:
            return code, [{"verdict": "fail", "item": None, "reason": (out + err)[-200:]}]

    def append(path, text):
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)

    git("-c", "init.defaultBranch=main", "init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("checkout", "-q", "-b", "chapter-ch1")
    append(deck / "07-slides" / "ch1.yaml", "# 章のブランチの変更\n")
    git("commit", "-q", "-am", "ch1")
    handoff = repo / "restricted" / "write-chapter-slides-ch1" / "results" / "07-slides"
    handoff.mkdir(parents=True)
    (handoff / "ch1.yaml").write_text("[]\n", encoding="utf-8")
    code, got = rows("--chapter", "ch1", "--base", "main")
    items = {r["item"]: r["verdict"] for r in got}
    t.expect(code == 0 and items == {"deck/07-slides/ch1.yaml": "pass", "restricted/write-chapter-slides-ch1/results/07-slides/ch1.yaml": "pass"},
             "K07-10 が、章のスライド仕様と、その章の執筆の写しと結果の置き場だけを変えた章のブランチで合格になる", f"終了コード {code}、{got}")
    code, got = rows("--chapter", "ch1")
    t.expect(code == 1 and got and got[0]["verdict"] == "fail" and "--base" in got[0]["reason"],
             "比べる元の版(--base)がないと、K07-10 が不合格になる", f"{got[:1]}")
    code, got = rows()
    t.expect(code == 0 and [r["quote"] for r in got] == ["対象がない"], "章を指定しない実行では、K07-10 の対象がない", f"{got}")
    code, _, _ = tool("check.py", deck, "--id", "K07-10", "--base", "main")
    t.expect(code == 2, "--base に --chapter がないと、引数の誤りになる")

    git("checkout", "-q", "-b", "chapter-ch1-bad")
    append(deck / "04-storyline.yaml", "# 担当外の変更\n")
    git("commit", "-q", "-am", "bad")
    append(deck / "07-slides" / "ch2.yaml", "# コミットしていない、担当外の変更\n")
    (repo / "notes.txt").write_text("資料のディレクトリの外\n", encoding="utf-8")
    (deck / "checks" / "check-chapter-machine--ch1--9.yaml").write_text("{}\n", encoding="utf-8")
    code, got = rows("--chapter", "ch1", "--base", "main")
    bad = {r["item"] for r in got if r["verdict"] == "fail"}
    t.expect(code == 1 and bad == {"deck/04-storyline.yaml", "deck/07-slides/ch2.yaml", "notes.txt",
                                   "deck/checks/check-chapter-machine--ch1--9.yaml"}
             and all("ch1 のスライド仕様" in r["reason"] for r in got if r["verdict"] == "fail")
             and {r["item"] for r in got if r["verdict"] == "pass"} >= {"deck/07-slides/ch1.yaml"},
             "K07-10 が、担当外のファイル(コミットしたもの、していないもの、資料の外、検査の記録)を変えた章のブランチで不合格になる",
             f"終了コード {code}、{[(r['item'], r['verdict']) for r in got]}")
    shutil.rmtree(repo.parent)

    plain = broken_copy([])
    code, out, _ = tool("check.py", plain, "--json", "--id", "K07-10", "--chapter", "ch1", "--base", "main")
    got = [r for r in json.loads(out)["results"] if r["check"] == "K07-10"] if out.strip().startswith("{") else []
    t.expect(code == 1 and got and "Git" in (got[0]["reason"] or ""), "Gitのリポジトリの外では、K07-10 が不合格になる", f"{got[:1]}")
    shutil.rmtree(plain.parent)
    return ["K07-10"]


def test_status(t):
    deck = broken_copy([])
    for path in (deck / "checks").glob("*"):
        path.unlink()
    render(deck)
    for stage in range(0, 8):
        code, out, err = tool("check.py", deck, "--stage", stage, "--write")
        t.expect(code == 0, f"工程{stage}の検査の記録を書く", (out + err)[-300:])
    code, out, _ = tool("check.py", "--records", deck)
    t.expect(code == 0, "道具が書いた検査の記録が、書式の確かめに通る", out.strip()[-300:])
    status = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))
    states = {n: e["state"] for n, e in status["artifacts"].items()}
    t.expect(states and all(s == "checked" for s in states.values()), "検査に通った成果物が checked になる", f"{states}")
    t.expect(set(states) >= {"00-brief.md", "02-claims.yaml", "04-storyline.yaml", "07-slides/ch1.yaml"},
             "状態の記録に、検査した成果物が載る", f"{sorted(states)}")
    code, out, _ = tool("status.py", "record-approval", deck, "02-claims.yaml", "--by", "user", "--on", "2026-11-24")
    entry = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))["artifacts"]["02-claims.yaml"]
    t.expect(code == 0 and entry["state"] == "approved" and entry["approved_by"] == "user"
             and str(entry["approved_on"]) == "2026-11-24" and "commit" in entry, "承認を記録する", f"{entry}")
    code, _, _ = tool("status.py", "record-approval", deck, "99-nothing.yaml", "--by", "user")
    t.expect(code == 1, "状態の記録にない成果物の承認を拒む")
    old = deck.parent / "old"
    shutil.copytree(deck, old)
    apply_edits(deck, [{"file": "01-sources.yaml", "old": "value: 62\n", "new": "value: 63\n"}])
    code, out, _ = tool("status.py", "invalidate", deck, "--old", old)
    status = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))
    states = {n: e["state"] for n, e in status["artifacts"].items()}
    want = {"01-sources.yaml", "02-answers.yaml", "02-claims.yaml", "05-proof.yaml", "07-slides/ch1.yaml"}
    t.expect(all(states.get(n) == "invalid" for n in want), "事実の値が変わると、それを根拠にする成果物が invalid になる", f"{states}")
    t.expect(states.get("03-chapters.yaml") == "checked", "変わった事実を使わない成果物は、そのままである", f"{states.get('03-chapters.yaml')}")
    t.expect(status["slides"].get("ch1-s4", {}).get("state") == "invalid" and "ch2-s1" not in status["slides"],
             "事実を使うスライドだけが invalid になる", f"{status['slides']}")
    code, out = check(deck, "--id", "K08-03")
    t.expect(code == 1, "無効の成果物があると、K08-03 が不合格になる")
    code, _, _ = tool("status.py", "record-approval", deck, "02-answers.yaml", "--by", "user")
    t.expect(code == 1, "checked でない成果物の承認を拒む")
    code, out, _ = tool("status.py", "record-check", deck)
    status = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))
    t.expect(code == 1 and status["artifacts"]["02-answers.yaml"]["state"] == "invalid",
             "無効になる前の検査の記録では、invalid を解かない", out.strip()[-300:])
    code, out, err = tool("check.py", deck, "--stage", 1, "--write")
    status = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))
    entry = status["artifacts"]["01-sources.yaml"]
    t.expect(code == 1 and entry["state"] == "draft" and entry["rounds"] == 2 and "checks/check-sources-machine--all--2.yaml" in entry["checks"],
             "不合格のある成果物は checked にせず、draft にする", f"{entry}")
    code, out, _ = tool("status.py", "show", deck)
    t.expect(code == 0 and "01-sources.yaml | draft" in out, "状態の記録を表で出す")
    rec = yaml.safe_load((deck / "checks" / "check-sources-machine--all--2.yaml").read_text(encoding="utf-8"))
    failed = sorted({r["check"] for r in rec["results"] if r.get("verdict") == "fail"})
    lines = "".join(f"  - {{check: {c}, artifact: 01-sources.yaml, item: null, by: user}}\n" for c in failed)
    with open(deck / "style.yaml", "a", encoding="utf-8") as f:
        f.write("accepted:\n" + lines)
    code, out, _ = tool("status.py", "record-check", deck)
    entry = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))["artifacts"]["01-sources.yaml"]
    t.expect(entry["state"] == "draft", "理由のない受け入れは、受け入れとして扱わない", f"{entry}")
    (deck / "style.yaml").write_text((deck / "style.yaml").read_text(encoding="utf-8").replace(", by: user}", ", by: user, reason: 見本の受け入れ}"), encoding="utf-8")
    code, out, _ = tool("status.py", "record-check", deck)
    entry = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))["artifacts"]["01-sources.yaml"]
    t.expect(failed and entry["state"] == "checked" and "受け入れた不合格" in out,
             "資料の表現規約の accepted にある不合格は、合否の判定から外す", f"{failed} {entry} {out.strip()[-200:]}")
    for task, want in (("compare-restored-points", 3), ("inspect-final-images", 0), ("inspect-proof", 0)):
        code, out, _ = tool("check.py", deck, "--needed", task)
        t.expect(code == want, f"--needed が、{task} を{'省く' if want == 3 else '要る'}とする", out.strip())
    (deck / "work" / "answers" / "restore-point-from-proof.yaml").unlink()
    _, out_stage, _ = tool("check.py", deck, "--stage", "5")
    code_task, _, _ = tool("check.py", deck, "--task", "narrow-restored-points")
    code_need, _, _ = tool("check.py", deck, "--needed", "compare-restored-points")
    t.expect("K05-16 不合格" not in out_stage and code_task == 1 and code_need == 0,
             "復元の答えがまだない間は、工程5の --stage で K05-16 を不合格にせず、作業 narrow-restored-points では不合格にする",
             f"{out_stage.strip()[-200:]} task={code_task} needed={code_need}")
    shutil.rmtree(deck.parent)


def test_carry_over(t):
    """直した後の再検査で、前の版の記録のうち、変わっていない項目の行を引き継ぐ。docs/rework.md の「前の回の合格の引き継ぎ」。"""
    repo = Path(tempfile.mkdtemp(prefix="selftest-"))
    deck = broken_copy([], repo / "deck")
    for path in (deck / "checks").glob("*"):
        path.unlink()

    def git(*args):
        p = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                           capture_output=True, text=True)
        return p.stdout.strip()

    def commit(message):
        git("add", "-A")
        git("commit", "-q", "-m", message)
        return git("rev-parse", "--short", "HEAD")

    def record(name, commit_, rnd, rows, model=True):
        doc = {"task": name.split("--")[0], "target": "07-slides/ch1.yaml", "commit": commit_, "round": rnd}
        if model:
            doc["model"] = "claude-sonnet-5-5"
        doc["results"] = rows
        (deck / "checks" / name).write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")

    def state():
        code, out, _ = tool("status.py", "record-check", deck)
        entry = yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8"))["artifacts"].get("07-slides/ch1.yaml", {})
        return code, out, entry

    def row(item, verdict="pass", check="K07-09"):
        out = {"check": check, "item": item, "verdict": verdict, "quote": "引用"}
        if verdict == "fail":
            out["reason"] = "理由"
        return out

    git("init", "-q")
    c1 = commit("1")
    record("inspect-chapter--ch1--1.yaml", c1, 1, [row("ch1-s1"), row("ch1-s2", "fail"), row("ch1-s3")])
    apply_edits(deck, [{"file": "07-slides/ch1.yaml", "old": "title: 応答率の数え方", "new": "title: 応答率の数え方の定義"}])
    c2 = commit("2")
    record("inspect-chapter--ch1--2.yaml", c2, 2, [row("ch1-s2")])
    code, out, entry = state()
    t.expect(code == 0 and entry.get("state") == "checked" and entry.get("commit") == c2
             and entry.get("carried_over") == [{"record": "checks/inspect-chapter--ch1--1.yaml", "rows": 2}],
             "直した項目だけを再検査すると、前の回の変わっていない項目の合格を引き継いで checked にする", f"{entry} {out.strip()[-300:]}")
    record("inspect-chapter--ch1--1.yaml", c1, 1, [row("ch1-s1"), row("ch1-s2", "fail"), row("ch1-s3"),
                                                    {"check": "K07-25", "verdict": "pass", "quote": "全体"}])
    code, out, entry = state()
    t.expect(code == 0 and entry.get("state") == "checked" and "引き継がなかったもの: checks/inspect-chapter--ch1--1.yaml 1行" in out,
             "前の回の item のない行は、成果物が変わっていれば引き継がず、その数を知らせる", f"{entry} {out.strip()[-300:]}")
    record("inspect-chapter--ch1--1.yaml", c1, 1, [row("ch1-s1"), row("ch1-s2", "fail"), row("ch1-s3")])
    apply_edits(deck, [{"file": "07-slides/ch1.yaml", "old": "title: 年度ごとの応答率", "new": "title: 年度ごとの応答率の推移"}])
    c3 = commit("3")
    record("inspect-chapter--ch1--3.yaml", c3, 3, [row("ch1-s2")])
    record("check-chapter-machine--ch1--1.yaml", c2, 1, [row("ch1-s1", "pass", "K07-02"), row("ch1-s3", "pass", "K07-02"),
                                                          row("ch1-s1 と ch1-s3", "pass", "K07-05")], model=False)
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft" and "K07-02/ch1-s1" in out and "K07-02/ch1-s3" not in out
             and "K07-05/ch1-s1 と ch1-s3" in out,
             "別の作業の記録の版が古く、その行の項目が変わっていれば、引き継がず draft にする。組の item は全ての項目を見る",
             f"{entry} {out.strip()[-300:]}")
    (deck / "checks" / "check-chapter-machine--ch1--1.yaml").unlink()
    record("inspect-chapter--ch1--3.yaml", c3, 3, [row("ch1-s2"), row("ch1-s1", "fail")])
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft" and "K07-09" in out and "引き継げない" not in out,
             "最後の回の不合格は、前の回の合格より優先する", f"{entry} {out.strip()[-300:]}")
    style_text = (deck / "style.yaml").read_text(encoding="utf-8")
    (deck / "style.yaml").write_text(style_text + "accepted:\n  - {check: K07-09, artifact: 07-slides/ch1.yaml, item: ch1-s1, by: user, "
                                     "reason: 依頼者が違いを見て残すと決めた, decision: D001}\n", encoding="utf-8")
    code, out, entry = state()
    t.expect(code == 0 and entry.get("state") == "checked" and "受け入れた不合格として扱う(K07-09)" in out,
             "検査セッションの不合格も、資料の表現規約の accepted にあれば合否の判定から外す", f"{entry} {out.strip()[-300:]}")
    (deck / "style.yaml").write_text(style_text, encoding="utf-8")
    for p in (deck / "checks").glob("inspect-*"):
        p.unlink()
    record("check-chapter-machine--ch1--1.yaml", c1, 1, [row("ch1-s6", "fail", "K07-02")], model=False)
    record("check-chapter-machine--ch1--2.yaml", c3, 2, [row("ch1-s1", "pass", "K07-02")], model=False)
    code, out, entry = state()
    t.expect(code == 0 and entry.get("state") == "checked" and "carried_over" not in entry,
             "機械の記録は、最後の回だけを使い、前の回の行を引き継がない", f"{entry} {out.strip()[-300:]}")

    # 字句だけの直し(docs/rework.md の「字句だけの直し」)
    for p in (deck / "checks").glob("*"):
        p.unlink()
    record("inspect-chapter--ch1--1.yaml", c3, 1, [{"check": "K07-25", "verdict": "pass", "quote": "全体"}, row("ch1-s1")])
    text = (deck / "07-slides/ch1.yaml").read_text(encoding="utf-8")
    (deck / "07-slides/ch1.yaml").write_text(text.replace("着信", "入電"), encoding="utf-8")
    c4 = commit("4")
    record("check-chapter-machine--ch1--1.yaml", c4, 1, [row("ch1-s1", "pass", "K07-02")], model=False)
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft" and "K07-25" in out,
             "字句を直しただけでも、届け出がなければ item のない行を引き継がず draft にする", f"{entry} {out.strip()[-300:]}")
    code, out, _ = tool("status.py", "record-wording", deck, "07-slides/ch1.yaml", "--base", c3, "--replace", "着信=電話")
    t.expect(code == 1 and "置き換え以外の変更がある" in out, "置き換えで説明できない直しは、字句の直しとして届け出られない", out.strip()[-300:])
    code, out, _ = tool("status.py", "record-wording", deck, "07-slides/ch1.yaml", "--base", c3, "--replace", "着信=入電")
    code2, out2, entry = state()
    t.expect(code == 0 and code2 == 0 and entry.get("state") == "checked" and entry.get("commit") == c4
             and entry.get("carried_over") == [{"record": "checks/inspect-chapter--ch1--1.yaml", "rows": 2}]
             and "着信→入電" in out2,
             "字句の直しを届け出ると、検査セッションの行を直した後の版に引き継いで checked にする", f"{out.strip()} {entry} {out2.strip()[-300:]}")
    record("check-chapter-machine--ch1--1.yaml", c3, 1, [row("ch1-s1", "pass", "K07-02")], model=False)
    record("inspect-chapter--ch1--1.yaml", c4, 1, [{"check": "K07-25", "verdict": "pass", "quote": "全体"}])
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft" and "K07-02/ch1-s1" in out,
             "機械の記録の行は、字句の直しの届け出があっても引き継がない。回し直す", f"{entry} {out.strip()[-300:]}")

    def wordings():
        return yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8")).get("wording") or []

    n = len(wordings())
    for name, old in (("07-slides/ch1.yaml", "入電"), ("04-storyline.yaml", "着信")):
        text = (deck / name).read_text(encoding="utf-8")
        (deck / name).write_text(text.replace(old, "受電"), encoding="utf-8")
    text = (deck / "05-proof.yaml").read_text(encoding="utf-8")
    (deck / "05-proof.yaml").write_text(text.replace("着信", "受電").replace("応答率", "応答の率", 1), encoding="utf-8")
    c5 = commit("5")
    code, out, _ = tool("status.py", "record-wording", deck, "07-slides/ch1.yaml", "04-storyline.yaml", "05-proof.yaml",
                        "--base", c4, "--replace", "入電=受電", "--replace", "着信=受電")
    t.expect(code == 1 and "05-proof.yaml: " in out and "置き換え以外の変更がある" in out and len(wordings()) == n,
             "複数の成果物の届け出で、1つでも置き換えで説明できなければ、どれも記録しない", out.strip()[-300:])
    code, out, _ = tool("status.py", "record-wording", deck, "07-slides/ch1.yaml", "04-storyline.yaml",
                        "--base", c4, "--replace", "入電=受電", "--replace", "着信=受電")
    got = {w["target"]: [p["old"] for p in w["replace"]] for w in wordings()[n:]}
    t.expect(code == 0 and got == {"07-slides/ch1.yaml": ["入電"], "04-storyline.yaml": ["着信"]},
             "複数の成果物を1回で届け出られる。成果物ごとに、直す前の版にある語の置き換えだけを記録する", f"{out.strip()[-300:]} {got}")

    # 直しの届け出(docs/rework.md の「直しの届け出」)。検査セッションは成果物ごとに1回で、起こし直さない
    for p in (deck / "checks").glob("*"):
        p.unlink()
    record("inspect-chapter--ch1--1.yaml", c5, 1, [row("ch1-s2", "fail"), row("ch1-s3")])
    code, out, _ = tool("status.py", "record-fix", deck, "inspect-chapter--ch1--1.yaml", "--row", "K07-09/ch1-s2", "--note", "題を直した")
    t.expect(code == 1 and "直していない" in out, "指す部分が記録の版から変わっていなければ、直しを届け出られない", out.strip()[-300:])
    apply_edits(deck, [{"file": "07-slides/ch1.yaml", "old": "title: 応答率の数え方の定義", "new": "title: 応答率を数える決まり"}])
    c6 = commit("6")
    record("check-chapter-machine--ch1--1.yaml", c6, 1, [row("ch1-s1", "pass", "K07-02")], model=False)
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft", "直しを届け出るまでは、検査セッションの不合格で draft のまま", f"{entry} {out.strip()[-300:]}")
    code, out, _ = tool("status.py", "record-fix", deck, "inspect-chapter--ch1--1.yaml", "--row", "K07-09/ch1-s9", "--note", "x")
    t.expect(code == 1 and "この行がない" in out, "記録にない行は届け出られない", out.strip()[-300:])
    code, out, _ = tool("status.py", "record-fix", deck, "inspect-chapter--ch1--1.yaml", "--row", "K07-09/ch1-s2", "--note", "題を直した")
    code2, out2, entry = state()
    t.expect(code == 0 and code2 == 0 and entry.get("state") == "checked" and entry.get("commit") == c6,
             "直しを届け出ると、検査セッションを起こし直さずに、その行を合格として引き継いで checked にする", f"{out.strip()} {entry} {out2.strip()[-300:]}")
    apply_edits(deck, [{"file": "07-slides/ch1.yaml", "old": "title: 応答率を数える決まり", "new": "title: 応答率を数える方法"}])
    c7 = commit("7")
    record("check-chapter-machine--ch1--1.yaml", c7, 1, [row("ch1-s1", "pass", "K07-02")], model=False)
    code, out, entry = state()
    t.expect(code == 1 and entry.get("state") == "draft", "届け出の後にまた変えた部分は、届け出し直すまで draft にする", f"{entry} {out.strip()[-300:]}")
    brief = {"task": "inspect-brief", "target": "00-brief.md", "commit": c7, "round": 1, "model": "claude-sonnet-5-5",
             "results": [{"check": "K00-03", "verdict": "pass", "quote": "引用"}]}
    (deck / "checks" / "inspect-brief--all--1.yaml").write_text(yaml.safe_dump(brief, allow_unicode=True), encoding="utf-8")
    text = (deck / "00-brief.md").read_text(encoding="utf-8")
    (deck / "00-brief.md").write_text(text + "\n## 受け入れの点\n\n受け入れの点を、次に挙げる。\n\n- 確定: 最後の一覧で見直せる\n", encoding="utf-8")
    commit("8")
    code, out, _ = tool("status.py", "record-fix", deck, "inspect-brief--all--1.yaml", "--row", "K00-03", "--note", "項目を足した")
    t.expect(code == 0 and "直しを記録した" in out, "Markdown のブリーフの直しも届け出られる", out.strip()[-300:])
    pair = {"task": "inspect-claims", "target": ["02-answers.yaml", "02-claims.yaml"], "commit": commit("9"), "round": 1,
            "model": "claude-sonnet-5-5", "results": [{"check": "K02-03", "item": "Q1.1", "verdict": "fail", "quote": "引用", "reason": "理由"},
                                                      {"check": "K02-03", "item": "Q1.2", "verdict": "pass", "quote": "引用"}]}
    (deck / "checks" / "inspect-claims--all--1.yaml").write_text(yaml.safe_dump(pair, allow_unicode=True), encoding="utf-8")
    apply_edits(deck, [{"file": "02-answers.yaml", "old": "2025年度の62%に下がった", "new": "2025年度の62%に下がった。下げ幅は19ポイント"}])
    commit("10")
    code, out, _ = tool("status.py", "record-fix", deck, "inspect-claims--all--1.yaml", "--row", "K02-03/Q1.1", "--note", "答えを直した")
    got = [f.get("target") for f in (yaml.safe_load((deck / "status.yaml").read_text(encoding="utf-8")) or {}).get("fixed", [])
           if f.get("record") == "checks/inspect-claims--all--1.yaml"]
    t.expect(code == 0 and got == ["02-answers.yaml"],
             "対象が2つの検査の記録でも届け出られる。問いごとの答えの行は question で探し、行の指す部分がある成果物にだけ記録する", f"{out.strip()[-300:]} {got}")
    shutil.rmtree(repo)


def test_overlay(t):
    """執筆のセッションが、写しと結果の置き場の結果を資料に重ねて、機械の検査と描画を回す。資料のディレクトリには書かない。"""
    deck = broken_copy([])
    place = deck.parent / "restricted" / "write-chapter-slides"
    (place / "results" / "07-slides").mkdir(parents=True)
    spec = (deck / "07-slides" / "ch1.yaml").read_text(encoding="utf-8")
    long = "応答率の数え方を、ここで丁寧に詳しく説明するための長い題"
    (place / "results" / "07-slides" / "ch1.yaml").write_text(spec.replace("title: 応答率の数え方\n", f"title: {long}\n"), encoding="utf-8")
    (place / "results" / "checks").mkdir()
    (place / "results" / "checks" / "x--all--1.yaml").write_text("{}\n", encoding="utf-8")
    before = {p: p.read_bytes() for p in deck.rglob("*") if p.is_file()}
    code, out, err = tool("render.py", deck, "--overlay", place / "results", "--no-png")
    t.expect(code == 0 and (place / "build" / "diagnostics.json").is_file(), "--overlay で、結果を重ねて描き、結果の置き場と並ぶ build に出す",
             (out + err)[-300:])
    code, out, err = tool("check.py", deck, "--stage", 7, "--chapter", "ch1", "--overlay", place / "results")
    t.expect(code == 1 and f"ch1-s2 title: 「{long}」" in out and "KX-13 不合格" in out,
             "--overlay で、重ねた結果の不合格を出す", out[-300:])
    t.expect("重ねたファイル: 07-slides/ch1.yaml" in out and "checks/x--all--1.yaml" in out and "K07-10 不合格" not in out
             and not any(line.startswith("  × ") and "07-slides/ch1.yaml" not in line for line in out.splitlines()),
             "--overlay は、重ねたファイルの行だけを出し、記録の置き場と章のブランチの検査を持ち込まない", out[:400])
    code, _, _ = tool("check.py", deck, "--stage", 7, "--overlay", place / "results", "--write")
    t.expect(code == 2, "--overlay では、検査の記録を書かない")
    after = {p: p.read_bytes() for p in deck.rglob("*") if p.is_file()}
    t.expect(after == before, "--overlay は、資料のディレクトリに何も書かない",
             f"{sorted(set(map(str, after)) ^ set(map(str, before)))[:5]}")
    shutil.rmtree(deck.parent)


def test_false_alarms(t):
    """試行で見つかった誤検出が、もう出ないこと。第3回の試行の記録 trial/run3/findings.md による。"""
    cases = [
        ("K07-05", "否定する事実を、中身の数値ではなく、説明に載せた引用(verbatim の fact)で示す",
         [{"file": "07-slides/ch2.yaml", "old": "      value: F013\n", "new": "      value: F003\n"},
          {"file": "07-slides/ch2.yaml", "old": "  sources: [F013]\n",
           "new": "  sources: [F013]\n  text: 出典の文\n  verbatim:\n    - {path: text, kind: quote, fact: F013}\n"}]),
        ("KX-16", "記号そのもの(「,」「.」)を挙げて説明する",
         [{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である",
           "new": "text: 前年度の応答率は{F002}である。区切りに「,」や「.」は使わない"}]),
        ("KX-33", "言い方の求めに、機械で探せない理由を書く",
         [{"file": "promises.yaml", "old": "said: F013 は第2章で示す", "new": "said: 言い方をそろえる\n    must_not_none: 語が決まらない"}]),
        ("K07-45", "引用の中の「以下「〇〇」という。」を、この資料の略語の定義とみなさない",
         [{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である\n",
           "new": "text: 窓口の番号(以下「甲番号」という。)\n  verbatim:\n    - {path: text, kind: example}\n"}]),
        ("K07-11", "章の番号(「第3章」)を書く",
         [{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である",
           "new": "text: 前年度の応答率は{F002}である。理由は第3章で扱う"}]),
        ("K07-11", "値のない事実の文字の通りに、時期を書く",
         [{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である", "new": "text: 前年度の応答率は{F002}である。システムは2025年4月に入れ替えた"},
          {"file": "07-slides/ch1.yaml", "old": "  sources: [F002, F003]", "new": "  sources: [F002, F003, F012]"}]),
    ]
    for cid, how, edits in cases:
        deck = broken_copy(edits)
        code, out = check(deck, "--id", cid, "--stage", 7)
        rows = [r for r in out.get("results", []) if r["check"] == cid] if isinstance(out, dict) else []
        t.expect(rows and all(r["verdict"] == "pass" for r in rows), f"{cid} が誤検出しない: {how}",
                 str([r for r in rows if r["verdict"] == "fail"])[:300])
        shutil.rmtree(deck.parent)
    deck = broken_copy([{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である", "new": "text: 前年度の応答率は{F002}である。システムは2025年5月に入れ替えた"},
                        {"file": "07-slides/ch1.yaml", "old": "  sources: [F002, F003]", "new": "  sources: [F002, F003, F012]"}])
    code, _ = check(deck, "--id", "K07-11", "--stage", 7)
    t.expect(code == 1, "K07-11 は、値のない事実の文字と違う時期(4月を5月)を止める")
    shutil.rmtree(deck.parent)
    deck = broken_copy([{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である", "new": "text: 前年度の応答率は81%である"}])
    with open(deck / "style.yaml", "a", encoding="utf-8") as f:
        f.write("accepted:\n  - {check: K07-11, artifact: 07-slides/ch1.yaml, item: ch1-s1, by: user, reason: 見本の受け入れ}\n")
    code, out, _ = tool("check.py", deck, "--id", "K07-11")
    t.expect(code == 0 and "K07-11 受け入れ済み" in out and "受け入れ済み 1件" in out,
             "check.py は、資料の表現規約の accepted にある不合格を「受け入れ済み」と出し、終了コードの不合格に数えない", out[-300:])
    shutil.rmtree(deck.parent)


def test_classes(t):
    """分類の照合(docs/terms.md の「分類」)のうち、壊した版で確かめにくいもの。"""
    deck = C.Deck(MINI)
    idx = C.class_index(deck)
    tree = {"root": "ほかの要因", "children": [{"name": "人", "children": ["担当者の人数"]}]}
    bad = {"root": "主な原因", "children": [{"name": "人", "children": ["担当者の人数は8人のまま"]}]}
    table = {"columns": ["主な原因", "ほかの要因"], "rows": [["問い合わせの増加", "担当者の人数"]]}
    swapped = {"columns": ["ほかの要因", "主な原因"], "rows": [["問い合わせの増加", "担当者の人数"]]}
    t.expect(not C.members_under(deck, idx, tree), "要素を、自分の分類の見出しの下に置くのはよい")
    t.expect(len(C.members_under(deck, idx, bad)) == 1, "要素を、排他の分類の見出しの下に置くと止める(木)",
             str(C.members_under(deck, idx, bad)))
    t.expect(not C.members_under(deck, idx, table) and len(C.members_under(deck, idx, swapped)) == 1,
             "表では、列の名前を見出しとして照合する", str(C.members_under(deck, idx, swapped)))
    t.expect(not C.class_clash(deck, idx, "主な原因とほかの要因を分ける", ["F013"]),
             "両方の分類を並べる文は、照合しない")
    t.expect(C.class_clash(deck, idx, "主な原因", ["F013"]), "見出しの分類と、事実の分類が排他なら止める")


def test_promises(t):
    """約束の一覧(docs/organization.md の「依頼者との約束」)は、期限の工程から見る。"""
    deck = broken_copy([{"file": "promises.yaml", "old": "    due: 4\n    fulfilled_by: [ch2-s3]\n", "new": "    due: 7\n"}])
    codes = {}
    for stage in (4, 7):
        _, out = check(deck, "--id", "KX-24", "--stage", stage)
        codes[stage] = [r["verdict"] for r in out.get("results", []) if r.get("item") == "PM-01"] if isinstance(out, dict) else out
    t.expect(codes[4] == ["pass"] and codes[7] == ["fail"], "約束は、期限の工程より前には不合格にせず、期限の工程で果たす先を求める", str(codes))
    split = "fulfilled_by: [ch2-s3, ch1-s1]\n    look_for: {ch2-s3: [経費精算システム], ch1-s1: [応答率]}"
    for new, want, what in [(split, "pass", "果たす先ごとに語を分けると、それぞれの果たす先だけで語を探す"),
                            (split.replace(", ch1-s1: [応答率]", ""), "fail", "語を分けたのに、語を書いていない果たす先があると止める"),
                            ("fulfilled_by: []\n    look_for: [経費精算システム, 応答率]", "pass",
                             "果たす先がまだない約束(期限の前)の語の並びを、空とみなさない")]:
        deck = broken_copy([{"file": "promises.yaml", "old": "fulfilled_by: [ch2-s3]\n    look_for: [経費精算システム, 応答率]", "new": new}])
        _, out = check(deck, "--id", "KX-26", "--stage", 4)
        got = [r["verdict"] for r in out.get("results", []) if r.get("item") == "PM-01"] if isinstance(out, dict) else out
        t.expect(got == [want], "KX-26: " + what, str(out)[:300] if got != [want] else "")
    answer = {"file": "requests/A1-1.md", "write": "# 依頼者の答え\n探索の範囲は、これでよいです。\n"}
    for extra, want, what in [([], "fail", "行き先のない依頼者の答えを止める"),
                              ([{"file": "promises.yaml", "old": "not_promised:\n", "new": "not_promised:\n  - {answer: requests/A1-1.md, reason: 探索の範囲の承認だけ}\n"}],
                               "pass", "約束にしない答えは、理由を付けて not_promised に書けば通す")]:
        deck = broken_copy([answer, *extra])
        _, out = check(deck, "--id", "KX-31")
        got = [r["verdict"] for r in out.get("results", []) if r.get("item") == "requests/A1-1.md"] if isinstance(out, dict) else out
        t.expect(got == [want], "KX-31: " + what, str(out)[:300] if got != [want] else "")
    shutil.rmtree(deck.parent)


def test_k05_16(t):
    """K05-16 の機械の絞り込み: 主語の欠け、1語の書き足し、数え上げの数、否定の語の誤検出を一致とし、それ以外を比べる組に残す。"""
    cases = {
        "ch1-s1": ("2024年度の81%から19ポイント下がった", True, "文頭の主語の語(応答率)が欠けても一致とする"),
        "ch1-s4": ("2025年度は、窓口への着信の38%に応答できなかった", True, "語彙表の語の書き足しが1語なら一致とする"),
        "ch1-s6": ("午前の応答率は48%で、2つの時間帯のうち午後の74%より低い", True, "9以下の「つ」の数え上げは数値の食い違いとしない"),
        "ch2-s1": ("問い合わせの件数は、月平均3,000件から4,200件に増えた。見出しか表で示す", True, "「見出しか」の「しか」を限定の語としない"),
        "ch1-s3": ("応答できなかった社員のかけ直しが、窓口の担当者への着信を増やしている", False, "語彙表の語の書き足しが2語なら比べる組に残す"),
        "ch2-s2": ("増えた1,200件のうち900件は、操作についての問い合わせである", False, "元の語(主語でないもの)が欠けたら比べる組に残す"),
        "ap-s2": ("社員の数は2%増えた", False, "限定の語(しか、ない)が消えたら比べる組に残す"),
    }
    deck = broken_copy([])
    path = deck / "work" / "answers" / "restore-point-from-proof.yaml"
    path.write_text(yaml.safe_dump([{"target": k, "answer": v[0]} for k, v in cases.items()], allow_unicode=True), encoding="utf-8")
    _, out = check(deck, "--task", "narrow-restored-points")
    rows = [r for r in out["results"] if r["check"] == "K05-16" and r.get("item")]
    left = {r["item"].split()[0] for r in rows if "比べる" in r["item"]}
    for sid, (_, matched, name) in cases.items():
        t.expect((sid not in left) == matched, f"K05-16: {name}", f"{sid} 比べる組: {sorted(left)}")
    shutil.rmtree(deck.parent)


def test_empty_terms(t):
    """工程1以前では、語彙表がなくても書式の誤りにしない。語の登録は工程2から4で行う(docs/terms.md)。"""
    deck = broken_copy([{"file": "terms.yaml", "delete": True}])
    for args in (("--stage", 1), ("--task", "check-sources-machine")):
        _, out = check(deck, *args)
        rows = [r for r in out.get("results", []) if r["check"] == "K01-11"] if isinstance(out, dict) else []
        t.expect(isinstance(out, dict) and not out.get("format_errors") and rows
                 and all("成果物がない" not in (r.get("reason") or "") for r in rows),
                 f"語彙表のない資料で、{' '.join(map(str, args))} が書式の誤りを出さず、空の語彙表とみなす", str(out)[:300])
    _, out = check(deck, "--stage", 2)
    rows = [r for r in out.get("results", []) if r["check"] == "KX-18"] if isinstance(out, dict) else []
    t.expect(rows and all("成果物がない" in (r.get("reason") or "") for r in rows),
             "工程2の検査では、語彙表がないことを、これまでどおり「成果物がない」とする", str(rows)[:300])
    shutil.rmtree(deck.parent)


def test_brief(t):
    """--brief は、不合格の検査を全て出し、1件の検査の行を上限までに抑え、元の出力より短い。"""
    edits = [{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である", "new": "text: 前年度の応答率は81%である"}]
    deck = broken_copy(edits)
    args = ("--stage", 7, "--build", fixture_build())
    _, full, _ = tool("check.py", deck, *args)
    code, brief, _ = tool("check.py", deck, *args, "--brief")
    failed_full = set(re.findall(r"^(K[0-9X]+-[0-9]+) 不合格", full, re.M))
    failed_brief = set(re.findall(r"^(K[0-9X]+-[0-9]+) 不合格", brief, re.M))
    t.expect(code == 1 and failed_full and failed_full == failed_brief,
             "--brief は、元の出力と同じ検査を不合格と出し、終了コードも同じ", f"{sorted(failed_full)} {sorted(failed_brief)}")
    t.expect(len(brief) < len(full) and " 合格 " not in brief.split("\n")[0],
             "--brief は、合格の検査の行を出さず、元の出力より短い", brief[:300])
    shutil.rmtree(deck.parent)


def test_seclude(t):
    """入力を限る作業の間だけ元のファイルを外す道具(tools/seclude.py): 外し、戻し、結果だけを取り込む。"""
    repo = Path(tempfile.mkdtemp())
    for name in (".git", ".claude", "restricted/old"):
        (repo / name).mkdir(parents=True)
    (repo / "restricted" / "old" / "a.txt").write_text("前の作業\n", encoding="utf-8")
    shutil.copytree(HERE, repo / "tools", ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    shutil.copytree(MINI, repo / "deck")
    (repo / "docs").mkdir()
    shutil.copy(HERE.parent / "docs" / "deck-types.md", repo / "docs")     # 作業票が、限定を描く場所を型の定義から決める
    before = {str(p.relative_to(repo)): p.read_bytes() for p in repo.rglob("*") if p.is_file() and "__pycache__" not in p.parts}

    def run(*args):
        r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=repo)
        return r.returncode, r.stdout, r.stderr

    code, out, err = run("tools/seclude.py", "open", "deck", "--chapter", "ch1")
    outside = [p for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts and not p.match("restricted/*/views/brief-*.yaml")]
    line = next((x for x in out.split("\n") if x.startswith("/deck-slides-chapter ")), "")
    close = next((x for x in out.split("\n") if x.startswith("python3 ")), "").split()[1:]
    t.expect(code == 0 and not outside and line and close, "seclude.py open は、作業の場所に作業票だけを残し、起動の行と戻す命令を出す", f"{outside[:5]} {(out + err)[-300:]}")
    if not (line and close):
        return
    place = repo / line.split()[1]
    (place / "results" / "07-slides" / "ch1.yaml").write_text("- id: ch1-s1\n", encoding="utf-8")
    (place / "results" / "07-slides" / "ch2.yaml").write_text("- id: ch2-s1\n", encoding="utf-8")
    code, out, err = run(*close)
    draft = "deck/work/chapter-draft/ch1/07-slides/ch1.yaml"
    after = {str(p.relative_to(repo)): p.read_bytes() for p in repo.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    t.expect(code == 0 and after.pop(draft, b"") == b"- id: ch1-s1\n" and after == before and "取り込まなかった: results/07-slides/ch2.yaml" in out,
             "seclude.py close は、元の中身を全て戻し、その章の結果だけを取り込む", (out + err)[-300:])
    (repo / "deck/work/chapter-draft/ch1/check.txt").write_text("直す\n", encoding="utf-8")
    code, out, err = run("tools/seclude.py", "open", "deck", "--chapter", "ch1", "--fix")
    t.expect(code == 0 and "/views/check.txt" in out and len(list(repo.glob("restricted/*/results/07-slides/ch1.yaml"))) == 1,
             "seclude.py open --fix は、前の下書きと検査の結果を渡す", (out + err)[-300:])
    (repo / "deck").mkdir()
    close = next((x for x in out.split("\n") if x.startswith("python3 ")), "").split()[1:]
    code, out, err = run(*close)
    t.expect(code != 0 and "同じ名前がある: deck" in err, "seclude.py close は、戻す先に同じ名前があれば、上書きせずに止める", (out + err)[-300:])
    shutil.rmtree(repo)


def test_ruling_packet(t):
    """裁定の抜粋が、指摘と、指摘の指すスライド、その出典の事実を含む。"""
    code, out, err = tool("ruling_packet.py", MINI, "runs")
    t.expect("## 執筆への直しにできないもの" in out and "K07-02" in out and out.count("- 強調が要る") == 0,
             "ruling_packet.py は、執筆への直しにできない項目を示し、図でない型には、強調が要ると書かない", out[-300:])
    t.expect(code == 0 and "指摘 1件" in out and "### ch1-s1" in out and "- F002:" in out and "応答率" in out,
             "ruling_packet.py は、実行の記録の指摘と、指すスライドと出典の事実を抜き出す", (out + err)[-300:])
    folder = Path(tempfile.mkdtemp())
    code, out, err = tool("ruling_packet.py", MINI, "runs", "--chapter", "ch1", "--out", folder / "brief-ch1.md", "--split")
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("brief-ch1-*.md")))
    heads = ("## 指摘 1件", "## 描画と機械の検査", "## 章と節の題、要点、限定", "## スライド仕様", "## 型の収容量\n\n###", "## スライドの問いと立証の設計", "## 事実", "## 関わる設計の判断")
    t.expect(code == 0 and text.startswith("# 作業票 1/") and all(h in text for h in heads) and "- id: ch1-s1" in text
             and "id: F002" in text and "stance" not in text,
             "ruling_packet.py --chapter は、章を裁定する作業票に、指摘、機械の検査、仕様、事実、判断を入れる", (text + err)[-300:])
    code, out, err = tool("ruling_packet.py", MINI, "runs", "--split")
    t.expect(code == 2 and "--chapter" in err, "ruling_packet.py --split は、章と書く先がなければ止まる", err[-200:])
    shutil.rmtree(folder)
    code, out, err = tool("work_order.py", "rule-on-chapter-defects", "--chapter", "ch1", "--target", "deck")
    t.expect(code == 0 and out.startswith("/deck-ruling-chapter deck ch1") and "(`make-ruling-brief`)" in out,
             "裁定の作業票は、起動の行と、作業票を作る作業だけを出す", (out + err)[:300])


def test_relative_mentions(t):
    """位置で指す言及(K07-44)の語が、「最後のスライド」には当たらない。"""
    t.expect(C.RELATIVE_RE.search("後のスライドで示す") and C.RELATIVE_RE.search("次の章") and not C.RELATIVE_RE.search("この資料の最後のスライドである"),
             "K07-44 は「後のスライド」を止め、「最後のスライド」を止めない", "")


def test_rework_packet(t):
    """工程4と5の直しの作業票、指示の反映、届け出(tools/rework_packet.py)。"""
    folder = Path(tempfile.mkdtemp())
    deck = folder / "deck"
    shutil.copytree(MINI, deck)

    def git(*args):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], capture_output=True, check=True)
    git("init", "-q")
    (deck / "requests").mkdir(exist_ok=True)
    (deck / "requests" / "Q5-1.md").write_text("問1 承認しますか。\n", encoding="utf-8")
    (deck / "requests" / "A5-1.md").write_text("承認します。ch1-s1 の「応答率」の見せ方だけ直してください。\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    code, out, err = tool("rework_packet.py", deck, "5-answer", "--make")
    work = deck / "work" / "rework"
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(work.glob("brief-5-answer-*.md")))
    heads = ("## 依頼者の答え(A5-1.md)", "「応答率」: ", "- id: ch1-s1", "## 事実", "id: F002", "## 上限", "## 依頼者との約束")
    t.expect(code == 0 and text.startswith("# 作業票 1/") and all(h in text for h in heads),
             "rework_packet.py --make は、答えと、答えが指すスライド、事実、約束を作業票に入れる", str([h for h in heads if h not in text]) + err[-300:])
    proof = (deck / "05-proof.yaml").read_text(encoding="utf-8")
    plan = work / "5-answer.yaml"
    plan.write_text("edits:\n- {file: 05-proof.yaml, id: ch1-s1, set: {focus: 新しい点}}\n- {file: 05-proof.yaml, id: ch9-s9, set: {focus: 点}}\n"
                    "- {file: 01-sources.yaml, id: F002, set: {value: 1}}\n", encoding="utf-8")
    code, out, err = tool("rework_packet.py", deck, "5-answer", "--apply")
    t.expect(code == 1 and "この ID の項目がない" in out and "01-sources.yaml は、この回では直せない" in out
             and (deck / "05-proof.yaml").read_text(encoding="utf-8") == proof,
             "rework_packet.py --apply は、当てられない指示があれば、何も書き換えない", (out + err)[-400:])
    plan.write_text("edits:\n- file: 05-proof.yaml\n  id: ch1-s1\n  replace: [{old: 下がった幅を、1つの数値で示す, new: 下がった幅を示す}]\n  set: {axis: 年度}\n"
                    "promises:\n- {what: 応答率の見せ方を直す, said: 直してください, due: 5, fulfilled_by: [ch1-s1], look_for: [応答率]}\n"
                    "decision: {title: 見せ方を直す, 状況: 答え, 決めたこと: 直す, 却下した案: なし, 受け入れた影響: なし}\n", encoding="utf-8")
    code, out, err = tool("rework_packet.py", deck, "5-answer", "--apply")
    after = C.load_yaml((deck / "05-proof.yaml").read_text(encoding="utf-8"))
    was = C.load_yaml(proof)
    same = [a for a, b in zip(after, was) if a != b]
    promises = (deck / "promises.yaml").read_text(encoding="utf-8")
    t.expect(len(same) == 1 and same[0]["show"] == "応答率が前の年度から下がった幅を示す" and same[0]["axis"] == "年度"
             and "from: requests/A5-1.md" in promises and promises.startswith("# 依頼者との約束") and "見せ方を直す" in (deck / "decisions.md").read_text(encoding="utf-8"),
             "rework_packet.py --apply は、指した項目だけを直し、約束と判断を書き足す", (out + err)[-400:])
    git("add", "-A")
    git("commit", "-q", "-m", "fix")
    code, out, err = tool("rework_packet.py", deck, "5-answer", "--record")
    t.expect("check-proof-machine: 終了コード" in out and list((deck / "checks").glob("check-proof-machine--all--*.yaml")),
             "rework_packet.py --record は、コミットの後に機械の検査を記録する", (out + err)[-400:])
    shutil.rmtree(folder)
    code, out, err = tool("work_order.py", "write-rework", "--target", "deck")
    t.expect(code == 0 and out.startswith("/deck-rework deck"), "直しの作業票は、起動の行を出す", (out + err)[:300])


def test_ruling_edits(t):
    """裁定が決めた文を、スライド仕様と見本に当てる(tools/ruling_edits.py)。"""
    folder = Path(tempfile.mkdtemp())
    deck = folder / "deck"
    shutil.copytree(MINI, deck)

    def git(*args):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], capture_output=True, check=True)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    path = deck / "07-slides" / "ch1.yaml"
    was = path.read_text(encoding="utf-8")
    ruling = deck / "work" / "answers" / "rule-on-chapter-ch1.md"
    ruling.parent.mkdir(parents=True, exist_ok=True)
    head, tail = "# ch1 の指摘の裁定\n\n## 1. 機械で当てる\n\n```yaml\n", "```\n\n## 2. 執筆へ\n\nなし\n\n## 3. 上流の直し\n\nなし\n\n## 4. 却下\n\nなし\n"
    good = ("- {slide: ch1-s3, for: [1], at: 'body.data.chain[1]', set: 社員がかけ直す}\n"
            "- {slide: ch1-s2, for: [2], at: 'body.items[1]', old: かかった電話を数える, new: かかった電話を指す}\n")
    ruling.write_text(head + good
                      + "- {slide: ch1-s4, for: [3], at: text, old: 着信, new: 電話}\n"
                      "- {slide: ch1-s4, for: [3], at: body.highlight, set: 応答した着信}\n"
                      "- {slide: ch1-s1, for: [4], at: point, set: 新しい要点}\n"
                      "- {slide: ch1-s5, for: [5], at: body.data.items, set: 1つの文}\n" + tail, encoding="utf-8")
    code, out, err = tool("ruling_edits.py", deck, "--chapter", "ch1", "--apply")
    now = {s["id"]: s for s in C.load_yaml(path.read_text(encoding="utf-8"))}
    before = {s["id"]: s for s in C.load_yaml(was)}
    changed = [k for k in now if now[k] != before[k]]
    t.expect(code == 0 and "6件のうち 2件を当てた" in out and sorted(changed) == ["ch1-s2", "ch1-s3"]
             and now["ch1-s3"]["body"]["data"]["chain"][1] == "社員がかけ直す" and now["ch1-s2"]["body"]["data"]["items"][1].endswith("電話を指す"),
             "ruling_edits.py --apply は、一意に決まる指示だけを当て、同じ指摘の指示はまとめて見送る", (out + err)[-600:])
    t.expect("point は、ここでは直せない" in out and "か所ある" in out and "同じ指摘のほかの指示" in out and "形(文、並び、項目の組)" in out,
             "ruling_edits.py --apply は、当てなかった理由を示す", (out + err)[-600:])
    same = [s for p in (deck / "06-samples").glob("*.yaml") for s in C.dicts(C.load_yaml(p.read_text(encoding="utf-8"))) if s.get("id") == "ch1-s3"]
    t.expect(same and same[0]["body"] == now["ch1-s3"]["body"], "ruling_edits.py --apply は、同じスライドの見本も直す", (out + err)[-300:])
    code, out, err = tool("ruling_edits.py", deck, "--chapter", "ch1", "--apply")
    t.expect(code != 0 and "もう当ててある" in out + err, "ruling_edits.py --apply は、同じ裁定を2度当てない", (out + err)[-300:])
    code, out, err = tool("ruling_edits.py", deck, "--chapter", "ch1", "--finish")
    check = deck / "work" / "chapter-draft" / "ch1" / "check.txt"
    t.expect(code == 1 and check.is_file() and all(x in check.read_text(encoding="utf-8") for x in ("## 執筆が直す", "ch1-s4 の text", "新しい要点")),
             "ruling_edits.py --finish は、当てなかった指示を執筆に回す", (out + err)[-400:])
    t.expect("根拠より広い言い切りの疑い" in out and "「多くは」(F017)" in out,
             "ruling_edits.py --finish は、文を縮めて限定(多くは)を落とした直しを知らせる", (out + err)[-600:])

    for x in ("07-slides", "06-samples"):
        shutil.rmtree(deck / x)
        shutil.copytree(MINI / x, deck / x)
    ruling.write_text(head + good.split("\n")[0].replace("社員がかけ直す", "社員がすぐに、かけ直す") + "\n" + tail, encoding="utf-8")
    code, _, _ = tool("ruling_edits.py", deck, "--chapter", "ch1", "--apply")
    story = deck / "04-storyline.yaml"
    story.write_text(story.read_text(encoding="utf-8").replace("title: 着信の内訳", "title: 着信の内訳と応答"), encoding="utf-8")
    code2, out, err = tool("ruling_edits.py", deck, "--chapter", "ch1", "--finish")
    now = {s["id"]: s for s in C.load_yaml(path.read_text(encoding="utf-8"))}
    t.expect(code == code2 == 0 and now["ch1-s4"]["title"] == "着信の内訳と応答" and not check.exists() and "執筆は起こさない" in out,
             "ruling_edits.py --finish は、上流から写す項目をそろえ、残りがなければ執筆を求めない", (out + err)[-600:])
    ruling.write_text(head + "- {slide: ch1-s3, at: [\n" + tail, encoding="utf-8")
    code, out, err = tool("ruling_edits.py", deck, "--chapter", "ch1", "--apply")
    t.expect(code == 2 and "YAML として読めない" in err, "ruling_edits.py は、読めない指示を誤りとして止める", (out + err)[-300:])


def test_section_point_fix(t):
    """節の要点を引くスライドは、章構成の要点が変わったことも、直しとして見る。"""
    import status as S
    story = [{"id": "ch1-s2", "section": "ch1-1", "point_from": "section"}]
    def tree(point):
        docs = {C.STORY: story, C.CHAPTERS: {"chapters": [{"id": "ch1", "point": point, "sections": [{"id": "ch1-1", "point_from": "chapter"}]}]}}
        return lambda name: docs.get(name)
    a, b = (S.located_in(None, C.STORY, "ch1-s2", tree(p)) for p in ("前", "後"))
    t.expect(a and b and a != b and S.located_in(None, C.STORY, "ch1-1", tree("前")), "節の要点の直しと、節を指す行を、届け出の対象にする", f"{a} {b}")


def test_accept_packet(t):
    """章の受け入れの作業票が、条件の照合、通読、裁定、スライド、依頼者の答えを含む。"""
    folder = Path(tempfile.mkdtemp())
    answer = folder / "A.md"
    answer.write_text("呼び方をそろえてください。\n", encoding="utf-8")
    code, out, err = tool("accept_packet.py", MINI, "--chapter", "ch1", "--answers", answer, "--out", folder / "brief.md")
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("brief-*.md")))
    heads = ("# ch1", "- 保留のスライド: なし", "## 通読", "裁定の記録がない", "- id: ch1-s1", "出典欄", "呼び方をそろえて")
    t.expect(code == 0 and text.startswith("# 作業票 1/") and all(h in text for h in heads),
             "accept_packet.py は、受け入れの判断に要るものを1つの作業票に入れる", str([h for h in heads if h not in text]) + err[-300:])
    code, out, err = tool("work_order.py", "accept-chapter", "--target", "deck")
    t.expect(code == 0 and out.startswith("/deck-accept-chapters deck\n") and "(`make-accept-brief`)" in out,
             "受け入れの起動の行は、章のIDを付けない", (out + err)[:300])
    shutil.rmtree(folder)


def test_chapter_render_diag(t):
    """直した後の機械の確かめ(check-chapter-machine)が、描画上の診断も止める(通しの試行 第6回)。"""
    import yaml as _y
    tasks = _y.safe_load((HERE.parent / "docs" / "tasks.yaml").read_text(encoding="utf-8"))["tasks"]
    task = next(x for x in tasks if x["id"] == "check-chapter-machine")
    t.expect({"K07-40", "K07-41"} <= set(task["checks"]) and task["command"].startswith("python3 tools/render.py"),
             "check-chapter-machine は、先に章を描き、描画上の診断の検査(K07-40、K07-41)を含む", task["command"])


def test_chapter_check(t):
    """執筆の確かめ(docs/organization.md): 章を描いて検査し、直す人ごとに分ける。資料には書かない。"""
    code, out, err = tool("chapter_check.py", MINI, "--chapter", "ch1")
    t.expect(code == 0 and "執筆が直す不合格はない" in out and "上流に戻す" not in out and not (MINI / "build").exists(),
             "chapter_check.py は、合格の章に指摘を出さず、資料のディレクトリに書かない", (out + err)[-300:])
    long_text = "前年度の応答率は{F002}である。" + "社員がかけ直すため、着信はさらに増える。" * 40
    deck = broken_copy([{"file": "07-slides/ch1.yaml", "old": "text: 前年度の応答率は{F002}である", "new": f"text: {long_text}"}])
    before = sorted(str(p) for p in deck.rglob("*"))
    code, out, err = tool("chapter_check.py", deck, "--chapter", "ch1")
    own = out.split("## 上流に戻す")[0]
    t.expect(code == 1 and "## 執筆が直す" in own and re.search(r"ch1-s1 \[[^\]]*\] .*(収まらない|はみ出す|越える)", own)
             and sorted(str(p) for p in deck.rglob("*")) == before,
             "chapter_check.py は、はみ出しを執筆が直すものに出し、終了コードを1にする", (out + err)[-400:])
    shutil.rmtree(deck.parent)
    title = "年度ごとの応答率と着信の件数と、かけ直しの件数の移り変わりを並べて比べた結果の全体"
    deck = broken_copy([{"file": f, "old": "title: 年度ごとの応答率\n", "new": f"title: {title}\n"} for f in ("04-storyline.yaml", "07-slides/ch1.yaml")])
    code, out, err = tool("chapter_check.py", deck, "--chapter", "ch1")
    up = out.partition("## 上流に戻す")[2]
    t.expect("ch1-s1 [title]" in up and "ch1-s1 [title]" not in out.partition("## 上流に戻す")[0],
             "chapter_check.py は、題のあふれを、上流に戻すものに分ける", (out + err)[-400:])
    shutil.rmtree(deck.parent)


def test_wording(t):
    """言い方の求めを、出典の写しを残して、全ての成果物に当てる。残した直しも、字句の直しとして届け出られる。"""
    pairs = [{"old": "着信", "new": "入電"}]
    text = ("- id: F1\n  statement: 着信が増えた\n  quote: >-\n    着信が\n    増えた\n  qualifiers: [着信の数]\n"
            "- id: F2\n  banned:\n  - 着信\n  statement: 着信\n")
    new, done, left = W.apply("01-sources.yaml", text, pairs)
    t.expect([n for n, _ in done] == [2, 6, 10] and [n for n, _ in left] == [4, 9] and "    着信が" in new,
             "wording.py は、出典の写しと禁じる語を、続きの行まで残す", f"{done} {left}")
    spec = "- id: ch1-s1\n  text: 着信が増えた\n  notes: 着信\n  verbatim:\n  - {path: text, kind: quote, fact: F1}\n"
    new, done, left = W.apply("07-slides/ch1.yaml", spec, pairs)
    t.expect([n for n, _ in done] == [3] and [n for n, _ in left] == [2], "wording.py は、スライドの引用と例文を残す", f"{done} {left}")
    deck = broken_copy([])
    first = {p: p.read_text(encoding="utf-8") for p in deck.rglob("*.yaml")}
    code, out, _ = tool("wording.py", deck, "--replace", "着信=入電")
    t.expect(code == 0 and "record-wording" in out and all(p.read_text(encoding="utf-8") == x for p, x in first.items()),
             "wording.py は、--apply がなければ書かない", out[-200:])
    code, _, _ = tool("wording.py", deck, "--replace", "着信=入電", "--apply")
    slides = "".join(p.read_text(encoding="utf-8") for p in sorted((deck / "07-slides").glob("*.yaml")))
    t.expect(code == 0 and "入電" in slides and "着信" not in slides, "wording.py は、全ての章に当てる", slides[:200])
    shutil.rmtree(deck.parent)


def test_record_items(t):
    """検査の記録の書き方の揺れ: 章のIDの対象、スライドのIDに書き足した item、語のID、引用符のない版。"""
    t.expect(C.target_files(["ch1", "appendix", "02-claims.yaml"]) == ["07-slides/ch1.yaml", "07-slides/appendix.yaml", "02-claims.yaml"],
             "対象が章のIDなら、その章のスライド仕様とみなす")
    doc = [{"id": "ch1-s1", "text": "甲", "notes": "乙"}, {"id": "ch1-s10", "text": "丙"}]
    got = {i: S.item_parts(doc, i) for i in ("ch1-s1#主体", "ch1-s1.text", "ch1-s1 notes", "ch1-s1 語、別の語", "ch1-s2#主体")}
    t.expect(got["ch1-s1#主体"] == [[doc[0]]] and got["ch1-s1.text"] == [[{"text": "甲"}]] and got["ch1-s1 notes"] == [[{"notes": "乙"}]]
             and got["ch1-s1 語、別の語"] == [[doc[0]]] and got["ch1-s2#主体"] is None,
             "スライドのIDに書き足した item は、その項目かスライドの全体を指す", str(got))
    trees = {C.TERMS: {"terms": [{"id": "T-a", "defined_in": "ch1-s1"}]}, "07-slides/ch1.yaml": doc}
    t.expect(S.located_in(None, "07-slides/ch1.yaml", "T-a", trees.get) == [[trees[C.TERMS]["terms"][0]], [doc[0]]],
             "語のIDの item は、語の項目と、その語を説明するスライドを指す")
    path = Path(tempfile.mkdtemp(prefix="selftest-")) / "r.yaml"
    seen = []
    for commit in ("3778935", "0123456", "12e4567", "'3778935'", "null"):
        path.write_text(f"task: x\ncommit: {commit}\n", encoding="utf-8")
        seen.append(S.read_record(path)["commit"])
    shutil.rmtree(path.parent)
    t.expect(seen == ["3778935", "0123456", "12e4567", "3778935", None], "引用符のない版を、文字列で読む", str(seen))
    t.expect(not S.concerns("KX-24", "07-slides/ch1.yaml") and S.concerns("KX-24", C.PROMISES) and not S.concerns("K07-41", C.STYLE),
             "約束の検査は約束の一覧に、描画の検査はスライド仕様に関わるものとする")


def test_chapter_brief(t):
    """章の作業票が、その章のスライドと事実だけを持ち、章と節の not_copied を写さない。"""
    code, out, err = tool("chapter_brief.py", MINI, "--chapter", "ch1")
    doc = yaml.safe_load(out) if code == 0 else {}
    sids = [s.get("id") for s in doc.get("slides") or []]
    story = yaml.safe_load((MINI / "04-storyline.yaml").read_text(encoding="utf-8"))
    want = [s["id"] for s in story if s.get("chapter") == "ch1"]
    facts = {f.get("id") for f in doc.get("facts") or []}
    t.expect(code == 0 and sids == want and "F002" in facts and all(s.get("proof") for s in doc["slides"])
             and "not_copied" not in doc["chapter"] and all("not_copied" not in x for x in doc["chapter"]["sections"]),
             "chapter_brief.py は、その章のスライドに立証の設計を添え、使う事実を抜き出し、章と節の not_copied を写さない",
             (out + err)[-300:])
    t.expect(doc.get("qualifiers_at") == "footnote", "chapter_brief.py は、限定を描く場所を書く", str(doc.get("qualifiers_at")))
    code, out, err = tool("chapter_brief.py", MINI, "--chapter", "ch9")
    t.expect(code != 0 and "ch9" in (out + err), "chapter_brief.py は、章構成にない章を拒む", (out + err)[-200:])


def test_annotation_place(t):
    """限定の置き場。ノートは口頭で説明する資料に限り、ほかの伝え方では脚注にする。"""
    import check as C
    import render
    for how, want in (("口頭で説明する", "notes"), ("配布して読ませる", "footnote")):
        deck = broken_copy([])
        brief = deck / "00-brief.md"
        text = brief.read_text(encoding="utf-8")
        assert "調査報告(research-report)" in text and "配布して読ませる" in text
        brief.write_text(text.replace("調査報告(research-report)", "研修資料(training)").replace("配布して読ませる", how), encoding="utf-8")
        d = render.Deck(deck)
        sid = next(s["id"] for s in d.storyline if s.get("qualifiers"))
        foot, _, notes = render.annotations(d, None, {**d.view(sid), "provenance": None}, [])
        code, out, err = tool("chapter_brief.py", deck, "--chapter", "ch1")
        at = (yaml.safe_load(out) if code == 0 else {}).get("qualifiers_at")
        t.expect(C.Deck(deck).annotation("qualifiers") == want and at == want
                 and [k for k, _ in (notes if want == "notes" else foot)] == ["限定"] and not (foot if want == "notes" else notes),
                 f"研修資料の限定は、伝え方が「{how}」なら {want} に置く", f"{at} {foot} {notes} {err[-200:]}")


def test_storyline_brief(t):
    """工程4の作業票: 骨組み用は限定の中身を持たず、章用はその章の骨組みと答えと事実だけを持つ。"""
    code, out, err = tool("storyline_brief.py", MINI, "--skeleton")
    doc = yaml.safe_load(out) if code == 0 else {}
    chs = doc.get("chapters") or []
    t.expect(code == 0 and chs and all("qualifiers" not in c and "qualifiers_count" in c for c in chs)
             and all("qualifiers" not in a for a in doc.get("answers") or []),
             "storyline_brief.py --skeleton は、章と答えの限定を件数だけにする", (out + err)[-300:])
    story = yaml.safe_load((MINI / "04-storyline.yaml").read_text(encoding="utf-8"))
    sk = Path(tempfile.mkdtemp(prefix="selftest-sb-")) / "skeleton.yaml"
    sk.write_text(yaml.safe_dump({"rules": ["決まり"], "slides": story}, allow_unicode=True), encoding="utf-8")
    code, out, err = tool("storyline_brief.py", MINI, "--chapter", "ch1", "--from-skeleton", sk)
    doc = yaml.safe_load(out) if code == 0 else {}
    mine = [s.get("id") for s in (doc.get("skeleton") or {}).get("slides") or []]
    t.expect(code == 0 and mine == [s["id"] for s in story if s.get("chapter") == "ch1"]
             and doc["skeleton"]["rules"] == ["決まり"] and all(o.get("chapter") != "ch1" for o in doc["skeleton"]["other_chapters"]),
             "storyline_brief.py --chapter は、その章の骨組みのスライドと全体の決まりを渡し、ほかの章は題と問いだけにする", (out + err)[-300:])
    code, out, err = tool("storyline_brief.py", MINI, "--chapter", "ch1")
    t.expect(code != 0, "storyline_brief.py --chapter は、骨組みのファイルがなければ拒む", (out + err)[-200:])
    deck = Path(tempfile.mkdtemp(prefix="selftest-join-")) / "deck"
    shutil.copytree(MINI, deck)
    work = deck / "work" / "storyline"
    work.mkdir(parents=True, exist_ok=True)
    chs = list(dict.fromkeys(s["chapter"] for s in story))
    (work / "skeleton.yaml").write_text(yaml.safe_dump({"slides": [{"id": s["id"], "chapter": s["chapter"]} for s in story]},
                                                       allow_unicode=True), encoding="utf-8")
    for c in chs:
        (work / f"{c}.yaml").write_text(yaml.safe_dump({"slides": [s for s in story if s["chapter"] == c], "new_terms": [{"term": "語", "definition": "定義"}]},
                                                       allow_unicode=True), encoding="utf-8")
    (deck / "04-storyline.yaml").write_text("[]\n", encoding="utf-8")
    code, out, err = tool("storyline_brief.py", deck, "--join")
    joined = yaml.safe_load((deck / "04-storyline.yaml").read_text(encoding="utf-8"))
    t.expect(code == 0 and joined == story and "new_terms" in out, "storyline_brief.py --join は、章の成果物を章の順につなぎ、new_terms を出す", (out + err)[-300:])
    (work / f"{chs[0]}.yaml").write_text(yaml.safe_dump({"slides": [s for s in story if s["chapter"] == chs[0]][::-1] + [{"id": "x"}]},
                                                       allow_unicode=True), encoding="utf-8")
    code, out, err = tool("storyline_brief.py", deck, "--join")
    t.expect(code != 0 and yaml.safe_load((deck / "04-storyline.yaml").read_text(encoding="utf-8")) == story,
             "storyline_brief.py --join は、章のスライドが骨組みと違えば、何も書かずに止める", (out + err)[-300:])


def test_proof_brief(t):
    """工程5の作業票と、章の立証の設計をつなぐ道具。"""
    code, out, err = tool("proof_brief.py", MINI, "--skeleton")
    doc = yaml.safe_load(out) if code == 0 else {}
    story = yaml.safe_load((MINI / "04-storyline.yaml").read_text(encoding="utf-8"))
    t.expect(code == 0 and [s.get("id") for s in doc.get("slides") or []] == [s["id"] for s in story] and doc.get("relations"),
             "proof_brief.py --skeleton は、全てのスライドと主張の種類の語彙を渡す", (out + err)[-300:])
    cited = {i for s in story for i in (s.get("evidence") or [])}
    t.expect(code == 0 and {f["id"] for f in doc.get("facts") or []} == cited,
             "proof_brief.py --skeleton は、スライドの根拠に挙がる事実だけを渡す", str(doc.get("facts"))[:300])
    proof = yaml.safe_load((MINI / "05-proof.yaml").read_text(encoding="utf-8"))
    deck = Path(tempfile.mkdtemp(prefix="selftest-proof-")) / "deck"
    shutil.copytree(MINI, deck)
    work = deck / "work" / "proof"
    work.mkdir(parents=True, exist_ok=True)
    ch = {s["id"]: s["chapter"] for s in story}
    (work / "skeleton.yaml").write_text(yaml.safe_dump({"rules": ["決まり"], "slides": [{"id": p["id"], "relation": p.get("relation")} for p in proof]},
                                                       allow_unicode=True), encoding="utf-8")
    for c in dict.fromkeys(ch.values()):
        (work / f"{c}.yaml").write_text(yaml.safe_dump({"slides": [p for p in proof if ch.get(p["id"]) == c]}, allow_unicode=True), encoding="utf-8")
    code, out, err = tool("proof_brief.py", deck, "--chapter", story[0]["chapter"])
    doc = yaml.safe_load(out) if code == 0 else {}
    t.expect(code == 0 and doc["skeleton"]["rules"] == ["決まり"] and all(s["chapter"] == story[0]["chapter"] for s in doc["slides"]),
             "proof_brief.py --chapter は、骨組みの決まりと、その章のスライドだけを渡す", (out + err)[-300:])
    (deck / "05-proof.yaml").write_text("[]\n", encoding="utf-8")
    code, out, err = tool("proof_brief.py", deck, "--join")
    t.expect(code == 0 and yaml.safe_load((deck / "05-proof.yaml").read_text(encoding="utf-8")) == proof,
             "proof_brief.py --join は、章の成果物をストーリーラインの順につなぐ", (out + err)[-300:])


def test_role_model(t):
    """役ごとのモデルが、検査の作業票に出る。"""
    code, out, err = tool("work_order.py", "inspect-chapter", "--chapter", "ch1")
    t.expect(code == 0 and "モデル: `claude-sonnet-5-5`" in out, "work_order.py は、工程表の roles の model を作業票に出す", (out + err)[:300])


def test_direct_skill(t):
    """作業1件の小さなスキル(工程表の direct)。起動の行、分けた作業票、もとの文面の変化を止めること。"""
    code, out, err = tool("work_order.py", "write-storyline-chapter", "--chapter", "ch2", "--target", "deck")
    t.expect(code == 0 and out.startswith("/deck-storyline-chapter deck ch2\n") and "`make-storyline-chapter-brief`" in out,
             "work_order.py は、direct のある作業で、小さなスキルの起動の行を出す", (out + err)[:300])
    code, out, err = tool("work_order.py", "write-storyline-chapter", "--chapter", "ch2", "--session")
    t.expect(code == 0 and out.startswith("/deck-design-4\n"), "--session では、子セッションへの作業票を出す", (out + err)[:300])

    # 文の決まりは writing.md の1か所に置き、文を書く小さなスキルに、そのまま入る
    skills = HERE.parent / ".claude" / "skills"
    section = (HERE.parent / "docs" / "writing.md").read_text(encoding="utf-8").split("\n## 文の決まり\n", 1)[1].split("\n## ", 1)[0]
    rules = [x for x in section.split("\n") if x.startswith("- ") or x.startswith("| ")]
    for name in ("deck-storyline-chapter", "deck-slides-chapter", "deck-manuscript-chapter", "deck-ruling-chapter", "deck-rework"):
        body = (skills / name / "SKILL.md").read_text(encoding="utf-8")
        t.expect(len(rules) > 10 and all(x in body for x in rules) and "を写す。\n" not in body, f"{name} に、文の決まりが入っている")
        # 書く AI は指示の言い回しをまねるため、指示の文も直訳調の辞書に掛ける。「」と `` の中と、例の表は除く
        plain = "\n".join(x for x in body.split("```")[0].split("\n") if not x.startswith("|"))
        plain = re.sub(r"「[^「」]*」|`[^`]*`", "", plain)
        found, error = C.textlint_messages([C.Text("SKILL.md", name, "body", "text", x) for x in plain.split("\n") if x.strip()])
        hits = [m for rows in (found or {}).values() for cid, m in rows if cid == "KX-08"]
        t.expect(not error and not hits, f"{name} の指示が、直訳調の辞書に当たらない", str(error or hits)[:300])

    sys.path.insert(0, str(HERE))
    import chapter_brief
    text = "".join(f"- id: F{n}\n  statement: {'あ' * 90}\n" for n in range(400))
    out_dir = Path(tempfile.mkdtemp(prefix="selftest-split-"))
    (out_dir / "brief-ch1-9.yaml").write_text("古い作業票", encoding="utf-8")
    made = chapter_brief.write_split(out_dir / "brief-ch1.yaml", text)
    bodies = [p.read_text(encoding="utf-8").split("\n", 1) for p in made]
    t.expect(len(made) > 1 and "".join(b for _, b in bodies) == text and all(len(b) <= chapter_brief.PART_CHARS for _, b in bodies)
             and [h for h, _ in bodies] == [f"# 作業票 {n}/{len(made)}" for n in range(1, len(made) + 1)]
             and len(list(out_dir.iterdir())) == len(made),
             "storyline_brief.py --split は、欠けも重なりもなく項目の切れ目で分け、古い番号のファイルを残さない", str([len(b) for _, b in bodies]))
    for name in ("proof_brief.py", "chapter_brief.py"):
        code, out, err = tool(name, MINI, "--chapter", "ch1", "--split")
        t.expect(code == 2 and "--out" in err, f"{name} --split は、--out がなければ止める", (out + err)[-200:])
    out = out_dir / "chapter" / "ch1.yaml"
    code, text_out, err = tool("chapter_brief.py", MINI, "--chapter", "ch1", "--out", out, "--split")
    parts = sorted(out.parent.glob("ch1-*.yaml"))
    joined = yaml.safe_load("".join(p.read_text(encoding="utf-8") for p in parts)) if parts else {}
    whole = yaml.safe_load(out.read_text(encoding="utf-8")) if out.is_file() else None
    t.expect(code == 0 and "sample_specs" in joined and {k: v for k, v in joined.items() if k != "sample_specs"} == whole,
             "chapter_brief.py --split は、元の作業票と同じ中身に、見本の中身を足して分ける", (text_out + err)[-300:])
    try:
        chapter_brief.split("- id: F1\n  statement: " + "あ" * chapter_brief.PART_CHARS)
        stopped = False
    except SystemExit:
        stopped = True
    t.expect(stopped, "1回で読めない長さの項目は、黙って切らずに止める")

    root = Path(tempfile.mkdtemp(prefix="selftest-direct-"))
    shutil.copytree(HERE.parent / "docs", root / "docs")
    shutil.copytree(HERE.parent / ".claude", root / ".claude")
    code, out, err = tool("build_skills.py", "--check", "--root", root)
    t.expect(code == 0, "build_skills.py --check は、小さなスキルと専用のエージェントも正本と比べる", (out + err)[:300])
    agent = root / ".claude" / "agents" / "deck-author.md"
    agent.write_text(agent.read_text(encoding="utf-8") + "手で足した行\n", encoding="utf-8")
    code, out, err = tool("build_skills.py", "--check", "--root", root)
    t.expect(code == 1 and ".claude/agents/deck-author.md" in out, "専用のエージェントを手で直すと、--check が止める", (out + err)[:300])
    plan = root / "docs" / "tasks.yaml"
    kept = plan.read_text(encoding="utf-8")
    lines = [x for x in kept.split("\n") if not x.startswith("    secluded: ")]
    plan.write_text("\n".join(lines), encoding="utf-8")
    code, out, err = tool("build_skills.py", "--check", "--root", root)
    t.expect(code != 0 and "secluded: true を書く" in out + err, "入力を限る作業の小さなスキルは、元のファイルを外す指定がなければ止める", (out + err)[:300])
    plan.write_text(kept, encoding="utf-8")
    doc = root / "docs" / "stages" / "04-storyline.md"
    doc.write_text(doc.read_text(encoding="utf-8").replace("2つの主張をつながない。題は、", "2つの主張をつながない。題は必ず、", 1), encoding="utf-8")
    code, out, err = tool("build_skills.py", "--root", root)
    t.expect(code == 1 and "basis を" in out, "要点のもとの手順が変わると、見直すまで小さなスキルを作らない", (out + err)[:300])


def test_work_order(t):
    """work_order.py --input が、ファイル名の決まらない入力を写しの置き場に複製する(docs/organization.md の「限った入力の写し」)。"""
    base = Path(tempfile.mkdtemp(prefix="selftest-wo-"))
    (base / "repo" / ".git").mkdir(parents=True)
    (base / "repo" / "deck").mkdir()
    (base / "src" / "ext").mkdir(parents=True)
    (base / "src" / "request.md").write_text("調査依頼\n", encoding="utf-8")
    (base / "src" / "ext" / "a.txt").write_text("外部の資料\n", encoding="utf-8")
    views = base / "repo" / "restricted" / "collect-facts" / "views"
    given = ("--input", f"調査依頼={base / 'src' / 'request.md'}", "--input", f"「外部の資料」={base / 'src' / 'ext'}")
    code, out, err = tool("work_order.py", "collect-facts", "--make-views", base / "repo" / "deck", *given)
    t.expect(code == 0 and (views / "request.md").is_file() and (views / "ext" / "a.txt").is_file()
             and "`restricted/collect-facts/views/request.md`(写し。「調査依頼」の `request.md`" in out
             and "`restricted/collect-facts/views/ext/`(写し。「外部の資料」の `ext`" in out,
             "--input で、ファイル名の決まらない入力を写しの置き場に複製し、作業票の入力に写しのパスを書く", (out + err)[-400:])
    t.expect("元を指定していない入力: 「ユーザーが提出した資料」" in err and "「調査依頼」" not in err.split("元を指定していない入力")[1].split("\n")[0],
             "元を指定していない名前の決まらない入力を、起こす側の手順に挙げる", err[:400])
    code, out, err = tool("work_order.py", "collect-facts", "--make-views", base / "repo" / "deck", *given)
    t.expect(code == 0 and (views / "request.md").is_file() and (views / "ext" / "a.txt").is_file(),
             "写しを作り直しても、--input の複製は残る")
    for bad, why in ((("--input", f"仮説={base / 'src' / 'request.md'}"), "作業にない名前"),
                     (("--input", f"調査依頼={base / 'src' / 'none.md'}"), "ない元"),
                     (("--input", "調査依頼"), "「名前=パス」の形でない指定"),
                     (("--input", f"調査依頼={base / 'src' / 'request.md'}", "--input", f"外部の資料={base / 'src' / 'request.md'}"),
                      "写しの名前が重なる指定")):
        code, _, _ = tool("work_order.py", "collect-facts", "--make-views", base / "repo" / "deck", *bad)
        t.expect(code == 2, f"--input の誤りを拒む: {why}")
    code, _, _ = tool("work_order.py", "collect-facts", "--input", f"調査依頼={base / 'src' / 'request.md'}")
    t.expect(code == 2, "--input は --make-views なしでは拒む")
    deck = base / "repo" / "deck"
    (deck / "07-slides").mkdir()
    (deck / "01-sources.yaml").write_text("- id: F-1\n  statement: 事実\n", encoding="utf-8")
    (deck / "07-slides" / "ch2.yaml").write_text(
        "- id: ch2-s1\n  title: 題\n  point: 要点\n  notes: 話す言葉\n  sources: [F-1]\n", encoding="utf-8")
    code, out, err = tool("work_order.py", "inspect-chapter", "--chapter", "ch2", "--make-views", deck)
    view = base / "repo" / "restricted" / "inspect-chapter-ch2" / "views" / "07-slides" / "ch2.yaml"
    text = view.read_text(encoding="utf-8") if view.is_file() else ""
    t.expect(code == 0 and "要点" in text and "話す言葉" not in text and "F-1" not in text
             and "「スライドの文」だけ" in out and "\n- `07-slides/`\n" in out,
             "入力を限らない作業でも、スライドの文の写しを作り、まるごとの入力は別の行に残す", (out + err)[-400:])
    shutil.rmtree(base)


def manuscript_copy():
    """見本を、文だけの原稿から仕上げる資料に直した写し。型の対応表と見本は持たない。仕上げのコードは、文をそのまま並べる。"""
    deck = broken_copy([{"file": "style.yaml", "old": "production: patterns", "new": "production: manuscript"}])
    (deck / "06-patterns.yaml").unlink()
    shutil.rmtree(deck / "06-samples")
    shutil.rmtree(deck / "build", ignore_errors=True)

    def lines(v, label=None):
        if isinstance(v, dict):
            head = v.get("label") if isinstance(v.get("label"), str) else None
            return [x for k, y in v.items() if k != "label" or not head for x in lines(y, head or label)]
        if isinstance(v, list):
            return [x for y in v for x in lines(y, label)]
        text = f"{{{v}}}" if re.fullmatch(r"F\d{3}", str(v)) else str(v)
        return [{**({"label": label} if label else {}), "text": text}]

    for path in sorted((deck / "07-slides").glob("*.yaml")):
        specs = yaml.safe_load(path.read_text(encoding="utf-8"))
        for s in specs:
            body = s.get("body") or {}
            data = body.get("data") if "data" in body else body.get("captions")
            s["body"] = {"type": "text", "data": lines(data)}
            s.pop("verbatim", None)
        path.write_text(yaml.safe_dump(specs, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return deck


FINISH_PARTS = '''from pptx import Presentation
from pptx.util import Inches

prs = Presentation()


def start():
    return prs


def page(prs, d):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = d["title"]
    lines = [d["label"], d["point"], *d["body"], d["foot"]]
    s.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5)).text_frame.text = "\\n".join(x for x in lines if x)
'''


def test_manuscript(t):
    """文だけの原稿から仕上げる資料(style.yaml の production: manuscript): 検査の選び分け、仕上げ(tools/finish.py)、照合。"""
    import finish
    import seclude
    covered = set()
    deck = manuscript_copy()

    def write_code(change=None):
        """全てのスライドのコードを、今の原稿の版で書く。change は、スライドのIDから関数の本文への置き換え。"""
        rows = finish.entries(deck)
        out = ["from parts import page", ""]
        for i, e in enumerate(rows):
            out += [f"def s{i}(prs, d):", "    " + (change or {}).get(e["id"], "page(prs, d)"), ""]
        out.append("SLIDES = {" + ", ".join(f"{e['id']!r}: ({e['rev']!r}, s{i})" for i, e in enumerate(rows)) + "}")
        (deck / "finish").mkdir(exist_ok=True)
        (deck / "finish" / "parts.py").write_text(FINISH_PARTS, encoding="utf-8")
        (deck / "finish" / "all.py").write_text("\n".join(out) + "\n", encoding="utf-8")
        return tool("finish.py", "build", deck)

    def verdicts(*args):
        code, out = check(deck, *args)
        return {r["check"]: r["verdict"] for r in out["results"] if r["verdict"] != "pass"}, out

    def broken(cid, why, *words):
        covered.add(cid)
        rows = [r for r in verdicts("--id", cid)[1]["results"] if r["verdict"] != "pass"]
        t.expect(bool(rows) and all(w in str(rows) for w in words), f"{cid} が壊した版で通らない({why})", f"{rows[:3]}")

    # 検査の選び分け
    render(deck)
    bad, out = verdicts("--stage", 6)
    t.expect(not bad and not out["format_errors"], "文だけの原稿の資料が、型の対応表と見本がなくても、工程6の検査に通る", f"{bad} {out['format_errors']}")
    broken("K07-50", "まだ仕上げていない", "仕上がった資料がない")
    code, text, err = write_code()
    bad, out = verdicts("--stage", 7)
    t.expect(code == 0 and "まだないスライド: なし" in text and not bad and not out["format_errors"],
             "文だけの原稿の資料が、仕上げた後に、工程7の検査に通る", f"{(text + err)[-300:]} {bad} {out['format_errors']}")
    bad, _ = verdicts("--stage", 8)
    t.expect("K08-14" not in bad, "全てのスライドを仕上げた資料が、K08-14 に通る", f"{bad}")
    got = {r["check"] for r in verdicts("--stage", 7)[1]["results"]}
    t.expect(not got & {"K07-03", "K07-07", "K07-41"} and {"K07-02", "K07-14", "K07-48"} <= got, "文だけの原稿の資料では、型と描画の検査を行わず、上流との一致の検査を行う", f"{sorted(got)}")
    code, _, err = tool("check.py", deck, "--task", "build-samples")
    t.expect(code != 0 and "作り方" in err, "型のデータの資料だけの作業を、文だけの原稿の資料で行おうとすると、止まる", err[-200:])

    # 仕上げの原稿と、抜き出した文字
    code, text, _ = tool("finish.py", "brief", deck, "--chapter", "ch1", "--front")
    md = (deck / "work" / "finish" / "ch1-front.md").read_text(encoding="utf-8") if code == 0 else ""
    t.expect(all(x in md for x in ("## ch1-s1(", "## ch1-cover(", "## toc(", "- 要点: 応答率は、2024年度の81%から19ポイント下がった")) and "## ch2-s1(" not in md,
             "finish.py brief は、挙げた章と、章に入らないスライドだけの原稿を書く", md[:300])
    tool("finish.py", "text", deck)
    shown = (deck / "build" / "deck.txt").read_text(encoding="utf-8")
    t.expect("応答率は、2024年度の81%から19ポイント下がった" in shown and "ch1-s1" not in shown and "(ノート)" not in shown,
             "finish.py text は、画面の文字だけを抜き出し、内部のIDは資料に出ない", shown[:200])

    # 表紙と要約は、front.yaml がある資料だけに置く
    plain = finish.entries(deck)
    (deck / "front.yaml").write_text("title: 応答率の報告\nlines:\n  - {label: 読み手, text: 担当者}\n", encoding="utf-8")
    rows = finish.entries(deck)
    t.expect([e["id"] for e in rows[:3]] == ["cover", "summary", "toc"] and [e["no"] for e in rows] == list(range(1, len(plain) + 3))
             and rows[1]["point"] == C.yaml.safe_load((deck / "02-claims.yaml").read_text(encoding="utf-8"))["summary"],
             "front.yaml がある資料は、表紙と要約が先頭に入り、ページ番号が続く", f"{[(e['no'], e['id']) for e in rows[:4]]}")
    (deck / "front.yaml").unlink()

    # 壊した版
    spec = deck / "07-slides" / "ch1.yaml"
    kept = spec.read_text(encoding="utf-8")
    spec.write_text(kept.replace("text: 着信がさらに増える", "text: 左の枠のとおり、着信がさらに増える"), encoding="utf-8")
    broken("K07-48", "中身で、画面の置き場所を指す", "ch1-s3")
    broken("K07-50", "仕上げた後に、原稿を変えた", "ch1-s3", "版")
    code, text, _ = tool("finish.py", "brief", deck, "--changed")
    t.expect("1枚を書いた" in text and "finish/all.py の ch1-s3" in text, "finish.py brief --changed は、原稿が変わったスライドだけを出す", text)
    spec.write_text(kept, encoding="utf-8")
    write_code({"ch1-s1": 'page(prs, {**d, "point": d["point"].replace("19", "18")})'})
    broken("K07-50", "要点の数値を書き換える", "ch1-s1")
    write_code({"ch1-s3": 'page(prs, {**d, "body": d["body"][:1]})'})
    broken("K07-53", "中身の文を落とす", "ch1-s3")
    write_code({"toc": 'page(prs, {**d, "body": d["body"][:-1]})'})
    broken("K08-14", "目次の1行を落とす", "toc")
    code, _, err = write_code({"ch1-s1": "page(prs, d); page(prs, d)"})
    t.expect(code != 0 and "2枚足した" in err, "finish.py build は、1件で2枚を足すコードを止める", err[-200:])
    write_code()
    with open(deck / "build" / "deck.pptx", "ab") as f:
        f.write(b" ")
    broken("K07-50", "仕上がった資料を、手で変える", "道具が書いた後に変わっている")
    style = deck / "style.yaml"
    style.write_text(style.read_text(encoding="utf-8").replace("production: manuscript", "production: slides"), encoding="utf-8")
    broken("K06-23", "作り方が、決めた2つのどちらでもない", "slides")

    # 章の作業票と、執筆のスキル
    code, text, _ = tool("points_brief.py", MINI, "--chapter", "ch1", "--out", deck / "points.yaml")
    rows = yaml.safe_load((deck / "points.yaml").read_text(encoding="utf-8"))["slides"] if code == 0 else []
    t.expect(rows and all(set(x) == {"id", "題", "要点", "出どころ", "事実"} for x in rows) and rows[0]["事実"],
             "points_brief.py は、題と要点と事実だけを渡す", f"{rows[:1]}")
    t.expect(seclude.TASKS["manuscript"][1] == "deck-manuscript-chapter" and (HERE.parent / ".claude/skills/deck-manuscript-chapter/SKILL.md").is_file(),
             "文だけの原稿の資料の執筆のスキルがある")
    shutil.rmtree(deck.parent)
    return covered


def test_kit(t):
    """1枚を1行で組む仕上げ(finish/layout.txt と tools/finish_kit/)。"""
    import finish
    deck = manuscript_copy()
    rows = [e for e in finish.entries(deck) if e["kind"] in ("本編", "付録")]
    layout = deck / "finish" / "layout.txt"
    layout.parent.mkdir()

    def write(skip=None):
        layout.write_text("".join(f"{e['id']} k.put(k.notes({[i for i in range(len(e['lines'])) if (e['id'], i) != skip]}))\n" for e in rows), encoding="utf-8")

    write()
    code, _, err = tool("finish.py", "build", deck)
    t.expect(code != 0 and "印がない" in err, "finish.py build は、印のない組み立てを止める", err[-200:])
    tool("finish.py", "seal", deck)
    code, out, err = tool("finish.py", "build", deck)
    shown, problem = finish.compare(deck)
    bad = {k: [x for x in v if x[0] == "止める"] for k, v in shown.items() if any(x[0] == "止める" for x in v)}
    t.expect(code == 0 and "まだないスライド: なし" in out and not problem and not bad, "組み立ての一覧だけで、表紙や目次も含めて全てのスライドができ、原稿と合う", f"{(out + err)[-300:]} {problem} {bad}")
    was = finish.version(deck)
    spec = deck / "07-slides" / "ch1.yaml"
    kept = spec.read_text(encoding="utf-8")
    spec.write_text(kept.replace("着信がさらに増える", "着信がまた増える"), encoding="utf-8")
    code, _, err = tool("finish.py", "build", deck)
    t.expect(code == 0 and finish.version(deck) != was, "文だけの直しは、組み立てを変えずに作り直せて、資料の版が変わる", err[-200:])
    docs = yaml.safe_load(kept)
    docs[0]["body"]["data"].append({"label": "足した見出し", "text": "足した文"})
    spec.write_text(yaml.safe_dump(docs, allow_unicode=True), encoding="utf-8")
    code, _, err = tool("finish.py", "build", deck)
    t.expect(code != 0 and docs[0]["id"] in err and "変わった" in err, "中身の件数が変わると、build が止まる", err[-200:])
    spec.write_text(kept, encoding="utf-8")
    many = next(e for e in rows if len(e["lines"]) > 1)
    write(skip=(many["id"], len(many["lines"]) - 1))
    tool("finish.py", "seal", deck)
    tool("finish.py", "build", deck)
    found, _ = finish.compare(deck)
    t.expect(any("使っていない" in why for _, _, why in found[many["id"]]), "使っていない中身を、照合が止める", f"{found[many['id']]}")
    shutil.rmtree(deck.parent)


def test_sample(t):
    """目次と一緒に見せる見本(tools/sample.py)と、承認がないまま執筆に進むと止まること。"""
    deck = broken_copy([])
    sample, answer = deck / C.SAMPLE, "requests/A4-1.md"
    brief = ("chapter_brief.py", deck, "--chapter", "ch1")
    _, text, _ = tool(*brief)
    told = yaml.safe_load(text).get("sample") or {}
    t.expect(told.get("slide") == "ch1-s3" and told.get("body") and "sample:" not in tool("chapter_brief.py", deck, "--chapter", "ch2")[1],
             "承認された見本は、同じ考え方を使う章の作業票にだけ入る", str(told)[:200])
    shutil.rmtree(deck / "07-slides")
    t.expect(tool(*brief)[0] == 0, "見本の承認があれば、執筆の作業票を作れる")
    kept = sample.read_text(encoding="utf-8")
    sample.write_text(kept.replace("すぐにかけ直す", "後でかけ直す"), encoding="utf-8")
    code, _, err = tool(*brief)
    t.expect(code != 0 and "承認の後に" in err, "承認の後に見本の中身を変えると、執筆の作業票を作れない", err[-200:])
    code, _, err = tool("sample.py", deck, "--approve", "requests/A4-9.md")
    t.expect(code != 0 and "答えの記録" in err, "答えの記録がない承認は、書けない", err[-200:])
    tool("sample.py", deck, "--approve", answer)
    t.expect(tool(*brief)[0] == 0 and sample.read_text(encoding="utf-8").count("approved:") == 1, "承認を記録し直すと、執筆の作業票を作れる")
    sample.write_text(re.sub(r"(?m)^approved:.*\n", "", kept), encoding="utf-8")
    code, _, err = tool(*brief)
    t.expect(code != 0 and "承認がない" in err, "見本の承認がないと、執筆の作業票を作れない", err[-200:])
    sample.unlink()
    code, _, err = tool(*brief)
    t.expect(code != 0 and "見本" in err, "見本がないと、執筆の作業票を作れない", err[-200:])
    shutil.rmtree(deck.parent)


def test_findings(t):
    """指摘の採否の記録(tools/findings.py)と、合格基準の採点(tools/acceptance.py)。壊した版で確かめた検査のIDを返す。"""
    import findings
    import storyline_brief
    deck = broken_copy([])
    run = lambda *a: subprocess.run(["git", "-C", str(deck), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True).stdout.strip()

    def rows(cid):
        return [r for r in check(deck, "--id", cid)[1]["results"] if r["verdict"] == "fail"]

    record, ruled, covered = deck / "runs" / "main-reader--1.yaml", deck / "rulings.yaml", set()
    (deck / "checks" / "inspect-sources--all--1.yaml").unlink()
    ruled.unlink()
    record.write_text(record.read_text(encoding="utf-8").replace("commit: 0000000", "commit: unknown"), encoding="utf-8")
    run("init", "-q")
    run("add", "--all", "--", ".", ":!runs")
    run("commit", "-qm", "1")
    t.expect(rows("K08-16") and rows("K08-15") and rows("K08-11"), "版のない記録と、採否のない指摘が不合格になる(K08-11、K08-15、K08-16)")
    covered |= {"K08-11", "K08-15", "K08-16"}
    tool("findings.py", deck, "stamp")
    t.expect(f"commit: {run('rev-parse', '--short=10', 'HEAD')}" in record.read_text(encoding="utf-8") and not rows("K08-16"), "findings.py stamp は、まだコミットしていない記録に、今の版を書く")
    run("add", "--all")
    run("commit", "-qm", "2")

    # 章の裁定を写す
    answers = deck / "work" / "answers" / "rule-on-chapter-ch1.md"
    (deck / "work" / "rulings").mkdir()
    code, _, err = tool("ruling_packet.py", deck, "runs", "--chapter", "ch1", "--out", deck / "work" / "rulings" / "brief-ch1.md")
    answers.write_text("# ch1 の指摘の裁定\n\n## 2. 執筆へ\n\n| スライド | 指摘 | 直す中身 |\n|---|---|---|\n| ch1-s1 | 1、K07-25 | 語を言い換える |\n", encoding="utf-8")
    code, out, err = tool("findings.py", deck, "sync")
    got = findings.rulings(deck)
    t.expect(code == 0 and len(got) == 1 and got[0]["decision"] == "fix" and "語を言い換える" in got[0]["reason"], "findings.py sync は、章の裁定の採否と理由を写す", f"{got} {err[-200:]}")
    t.expect("変わっていない" in str(rows("K08-15")), "直すと決めたスライドが変わっていなければ、K08-15 が不合格になる", f"{rows('K08-15')}")
    spec = deck / "07-slides" / "ch1.yaml"
    spec.write_text(re.sub(r"(- id: ch1-s1\n(?:.*\n)*?  title: )", r"\1直した", spec.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    t.expect(not rows("K08-15") and not rows("K08-11"), "スライドが変われば、K08-15 と K08-11 に通る", f"{rows('K08-15')} {rows('K08-11')}")

    def rule(**kw):
        ruled.write_text(yaml.safe_dump([{**got[0], **kw}], allow_unicode=True), encoding="utf-8")

    rule(decision="accept")
    t.expect("severity" in str(rows("K08-11")), "重大度を書かずに残した指摘は、K08-11 が挙げる", f"{rows('K08-11')}")
    rule(decision="accept", severity="高")
    t.expect("残っている" in str(rows("K08-11")), "重大度が高の指摘を残すと、K08-11 が不合格になる", f"{rows('K08-11')}")
    rule(decision="accept", severity="低", reason="前の行で分かる")
    t.expect(rows("K08-13"), "残した指摘が検査の報告になければ、K08-13 が不合格になる")
    covered.add("K08-13")
    code, out, err = tool("acceptance.py", deck, "--write")
    t.expect(code == 1 and "runs/main-reader--1#1" in out and not rows("K08-13") and "| 2 | 手順のスライドを見て、迷わず操作できる | 合格 |" in out
             and "未確認" in out, "acceptance.py は、6項目の結果と残した指摘を報告に書き、確かめていない項目を未確認とする", (out + err)[-400:])
    t.expect(len(rows("K09-17")) >= 1, "未確認の基準が残れば、K09-17 が不合格になる")
    covered.add("K09-17")

    # 題と要点の1つの表
    path = deck / "work" / "storyline" / "table.txt"
    before = yaml.safe_load((deck / "04-storyline.yaml").read_text(encoding="utf-8"))
    tool("storyline_brief.py", deck, "--table")
    text = path.read_text(encoding="utf-8")
    t.expect(storyline_brief.apply_table(deck) == [], "直していない題と要点の表は、何も変えない")
    path.write_text(text.replace(f"ch1-s2 | {before[0]['title']}", "ch1-s2 | 直した題"), encoding="utf-8")
    code, out, err = tool("storyline_brief.py", deck, "--apply-table")
    after = yaml.safe_load((deck / "04-storyline.yaml").read_text(encoding="utf-8"))
    t.expect(after[0]["title"] == "直した題" and after[1:] == before[1:] and {**after[0], "title": before[0]["title"]} == before[0], "直した題だけを、ストーリーラインに写す", (out + err)[-200:])
    path.write_text("\n".join(x for x in text.splitlines() if not x.startswith("ch1-s1 |")), encoding="utf-8")
    code, _, err = tool("storyline_brief.py", deck, "--apply-table")
    t.expect(code != 0 and "違う" in err, "スライドを消した表は、写さずに止まる", err[-200:])
    shutil.rmtree(deck.parent)
    return covered


def main(argv=None):
    ap = argparse.ArgumentParser(description="道具の自己確認。")
    ap.add_argument("--break", dest="brk", nargs=2, metavar=("検査のID", "出力先"), help="壊した版を作る")
    ap.add_argument("--list", action="store_true", help="壊し方の一覧を出す")
    args = ap.parse_args(argv)
    breaks = load_breaks()
    if args.list:
        for c in breaks["cases"]:
            print(f"{c['check']} {c['how']}")
        for cid, how in RENDER_CASES.items():
            print(f"{cid} {how}(描画が要る。selftest.py の中で確かめる)")
        return 0
    if args.brk:
        cid, dest = args.brk
        cases = [c for c in breaks["cases"] if c["check"] == cid]
        if not cases:
            print(f"{cid} の壊し方がない。" + ("描画が要る壊し方は、selftest.py の test_render にある。" if cid in RENDER_CASES else ""), file=sys.stderr)
            return 2
        if Path(dest).exists():
            print(f"{dest} が既にある。", file=sys.stderr)
            return 2
        broken_copy(cases[0]["edits"], dest)
        print(f"{dest} に、{cid} が不合格になる版を作った({cases[0]['how']})")
        return 0

    t = Tally()
    test_fixture(t)
    test_cases(t, breaks)
    test_format(t, breaks)
    test_sample(t)
    rendered = set(test_render(t)) | set(test_built_text(t)) | set(test_annotations(t)) | set(test_branch(t)) | set(test_promise_history(t)) | set(test_manuscript(t)) | set(test_findings(t))
    uncovered = test_tables(t, breaks, rendered)
    test_status(t)
    test_kit(t)
    test_carry_over(t)
    test_overlay(t)
    test_false_alarms(t)
    test_classes(t)
    test_promises(t)
    test_banned_copy(t)
    test_claim_why(t)
    test_empty_terms(t)
    test_k05_16(t)
    test_brief(t)
    test_seclude(t)
    test_ruling_packet(t)
    test_relative_mentions(t)
    test_accept_packet(t)
    test_rework_packet(t)
    test_ruling_edits(t)
    test_section_point_fix(t)
    test_chapter_check(t)
    test_wording(t)
    test_record_items(t)
    test_chapter_brief(t)
    test_annotation_place(t)
    test_storyline_brief(t)
    test_proof_brief(t)
    test_role_model(t)
    test_versus(t)
    test_pptx(t)
    test_chapter_render_diag(t)
    test_direct_skill(t)
    test_work_order(t)
    if "tmp" in _BUILD:
        shutil.rmtree(_BUILD["tmp"])
    print(f"確かめ {t.ok + len(t.ng)}件のうち、通ったもの {t.ok}件、落ちたもの {len(t.ng)}件")
    print(f"実装した検査 {len(C.CHECKS)}件のうち、壊した版があるもの {len(C.CHECKS) - len(uncovered)}件")
    print("壊した版がない検査: " + ("、".join(uncovered) if uncovered else "なし"))
    return 1 if t.ng else 0


if __name__ == "__main__":
    sys.exit(main())
