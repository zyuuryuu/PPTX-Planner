#!/usr/bin/env python3
"""章のスライド仕様を描いて検査し、直す人ごとに分けて短く出す。執筆が、書いた1回の中で確かめて直すための道具。

使い方:
  python3 tools/chapter_check.py <資料のディレクトリ> --chapter <章のID>
  python3 tools/chapter_check.py <資料のディレクトリ> --chapter <章のID> --overlay <結果の置き場>

- 一時の置き場に章を描き、工程表の check-chapter-machine の検査を当てる。資料のディレクトリには何も書かない。
  ほかの章の執筆と並べて動かしてよい。検査の記録は、受け入れる側が check.py --write で書く。
- 指摘を、次の2つに分ける。
    執筆が直す      その章のスライド仕様の中身で直せるもの
    上流に戻す      題、要点、脚注(限定と出典)、型の描画、まとめのスライド。上流の成果物で決まり、執筆では直せない
  はみ出しは執筆が直す。「収まらないときの順序」で直しても残るときだけ、残りの量を添えて上流に戻す。
- ほかの成果物の指摘は、執筆に見せず、件数だけを出す。章のブランチの変更(K07-10)は見ない。
終了コード: 執筆が直す不合格があれば 1、なければ 0(上流に戻すものだけが残っても 0)。
"""
import argparse
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
import overlay  # noqa: E402
import render  # noqa: E402

TASK = "check-chapter-machine"
SKIP = {"K07-10", "K07-41"}         # K07-41 は、描画上の診断から直接出す
UPSTREAM_KINDS = {"title-lines", "point-lines", "footnote-lines"}
UPSTREAM_FIELD = re.compile(r"^\S+ (?:title|point|qualifiers(?:\[\d+\])?|provenance)$")
SHOWN_WARNINGS = {"footnote-lines"}


def draw(root, chapter):
    """章を一時の置き場に描く。(置き場, 描けない理由) を返す。"""
    out = Path(tempfile.mkdtemp(prefix="chapter-check-"))
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            render.main([str(root), "--chapter", chapter, "--no-png", "--out", str(out)])
    except SystemExit as e:
        if isinstance(e.code, str):
            return out, e.code
    return out, None


def drawn_findings(build, specs):
    """描画上の診断を (直す人, 行) にする。まとめと章扉は、スライド仕様を持たないため上流に戻す。"""
    path = build / C.DIAGNOSTICS
    doc = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    out = []
    for s in C.dicts(doc.get("slides")):
        for d in C.dicts(s.get("diagnostics")):
            kind = d.get("kind")
            if kind not in C.DIAG_KINDS_BUILD | SHOWN_WARNINGS:
                continue
            up = kind in UPSTREAM_KINDS or s["id"] not in specs or (kind == "unrendered" and d.get("target") == "body.type")
            out.append(("up" if up else "own", f"{s['id']} [{d.get('target') or kind}] {d.get('message')}(K07-41)"))
    return out


def examine(root, chapter):
    """(執筆が直す行, 上流に戻す行, 警告の行, ほかの成果物の指摘の数) を返す。"""
    build, why = draw(root, chapter)
    name = f"{C.SLIDES}{chapter}.yaml"
    try:
        C.BUILD_DIR = str(build)
        rows, errors, _ = C.run(str(root), task=TASK, chapter=chapter)
        specs = {s.get("id") for _, s in C.Deck(root, chapter).slide_specs()}
        own, up, warn = [], [], []
        if why:
            own.append(f"描けない: {why}")
        for who, line in drawn_findings(build, specs):
            (up if who == "up" else own).append(line)
    finally:
        C.BUILD_DIR = None
        shutil.rmtree(build, ignore_errors=True)
    own += [f"書式 {w}: {m}" for a, w, m in errors if a == name]
    other = sum(1 for a, _, _ in errors if a != name)
    for r in rows:
        level = C.level(r)
        if r["check"] in SKIP or level in ("pass", "accepted"):
            continue
        if r["artifact"] != name:
            other += level == "fail"
            continue
        line = f"{r['item'] or '全体'}({r['check']}): {C.short(r['reason'], 160)} 「{C.short(r['quote'], 80)}」"
        if level == "warning":
            warn.append(line)
        else:
            (up if UPSTREAM_FIELD.match(str(r["item"])) else own).append(line)
    return own, up, warn, other


def main(argv=None):
    ap = argparse.ArgumentParser(description="章のスライド仕様を描いて検査し、直す人ごとに分けて短く出す")
    ap.add_argument("deck", help="資料のディレクトリ")
    ap.add_argument("--chapter", required=True, help="章のID。付録は appendix")
    ap.add_argument("--overlay", metavar="結果の置き場", help="入力を限る作業の結果(restricted/<作業のid>/results)を、資料の一時の写しに重ねて確かめる")
    a = ap.parse_args(argv)
    if not Path(a.deck).is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    tmp = None
    if a.overlay:
        tmp, _, _ = overlay.make(a.deck, a.overlay)
    root = tmp or Path(a.deck).resolve()
    try:
        if not (root / C.SLIDES / f"{a.chapter}.yaml").is_file():
            ap.error(f"{C.SLIDES}{a.chapter}.yaml がない")
        own, up, warn, other = examine(root, a.chapter)
    finally:
        if tmp:
            overlay.remove(tmp)
    for title, lines in (("執筆が直す", own), ("上流に戻す(執筆では直さず、完了の報告に写す)", up), ("警告(直さなくてよい)", warn)):
        if lines:
            print(f"## {title} {len(lines)}件")
            for x in lines:
                print(f"- {x}")
    if other:
        print(f"ほかの成果物の指摘 {other}件は、執筆の担当でないため出さない。起こした者が check.py で見る")
    print(f"{a.chapter}: " + (f"執筆が直す不合格が {len(own)}件ある" if own else "執筆が直す不合格はない"))
    return 1 if own else 0


if __name__ == "__main__":
    sys.exit(main())
