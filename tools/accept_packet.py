#!/usr/bin/env python3
"""章の受け入れの作業票を作る。小さなスキル(docs/environments/claude-code.md)が、これだけを読んで、章ごとに受け入れるかを決める。

使い方:
  python3 tools/accept_packet.py <資料のディレクトリ> --chapter ch1 [--chapter ch2 ...] --out <ファイル> [--answers <ファイル>...]

章ごとに、次を入れる。要約はしない。成果物は書き換えない。
  条件の照合     保留のスライド、機械の検査の不合格と警告、語の到達点の不足。機械が今の版で確かめ直したもの
  通読          重大度が高の指摘と、出口の状態で残った疑問
  裁定          work/answers/rule-on-chapter-<章>.md の全文
  章と節         題、要点、限定。まとめのスライドの脚注は、ここから作られる
  スライド       スライド仕様の、読み手に見える項目と出典の名前
資料の全体のものとして、依頼者への問いと答え(--answers。工程7の間のもの。問いのファイルと答えのファイルの両方)を入れる。
作業票は、1回で読める大きさに分けて番号を付ける。

機械の条件を満たし、裁定も答えもない章でも、受け入れはこの道具では決めない。
"""
import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chapter_brief  # noqa: E402
import chapter_check  # noqa: E402
import check as C  # noqa: E402

SHOWN = ("id", "status", "title", "point", "point_from", "qualifiers", "text", "body", "verbatim", "notes")   # 受け入れに要る項目


def dump(x):
    return yaml.safe_dump(x, allow_unicode=True, sort_keys=False, width=1000, default_flow_style=None).rstrip("\n")


def last_run(root, chapter):
    """章の通読の、最後の回の記録。なければ None。"""
    found = []
    for p in (Path(root) / "runs").glob(f"main-reader-{chapter}--*.yaml"):
        number = p.stem.rpartition("--")[2]
        if number.isdigit():
            found.append((int(number), p))
    return max(found)[1] if found else None


def reader_part(root, chapter):
    """通読の、重大度が高の指摘と、出口の状態の照合。"""
    path = last_run(root, chapter)
    if not path:
        return ["- 通読の記録がない"]
    run = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = [f"- 記録: runs/{path.name}"]
    for f in C.dicts(run.get("findings")):
        if str(f.get("severity") or "").startswith("高") or not f.get("severity"):
            out.append(f"- {'重大度が高' if f.get('severity') else '重大度の記載なし'}: {f.get('slide')} {f.get('kind')}: {f.get('note')}")
    steps = C.dicts(run.get("steps"))
    carried = {str(t) for s in steps for t in C.as_list(s.get("carried"))}
    carried |= {str(t) for t in C.as_list((run.get("entry") or {}).get("terms"))}
    target = next((x.get("exit") or {} for x in C.dicts(chapter_brief.load(root, C.STATES)) if x.get("chapter") == chapter), None)
    if target is None:
        return out + ["- 到達点の定めがない"]
    missing = [t for t in map(str, C.as_list(target.get("terms"))) if t not in carried]
    out.append(f"- 到達点の語のうち、通読で持ち越された語にないもの: {'、'.join(missing) or 'なし'}(文字の照合だけ)")
    out.append(f"- 到達点で残ってよい問い: {' / '.join(map(str, C.as_list(target.get('open_questions')))) or 'なし'}")
    stuck = [f"{s.get('slide')}: {s['stuck']}" for s in steps if s.get("stuck")]
    out += [f"- 詰まった所: {x}" for x in stuck]
    return out


def chapter_part(root, chapter, sources):
    specs = [s for _, s in C.Deck(root, chapter).slide_specs()]
    own, up, warn, _ = chapter_check.examine(root, chapter)
    held = [str(s.get("id")) for s in specs if s.get("status") != "done"]
    out = [f"# {chapter}", "", "## 条件の照合", "", f"- 保留のスライド: {'、'.join(held) or 'なし'}"]
    for title, lines in (("不合格(執筆が直す)", own), ("不合格(上流)", up), ("警告", warn)):
        out += [f"- {title}: {x}" for x in lines]
    if not (own or up):
        out.append("- 機械の検査の不合格: なし")
    out += ["", "## 通読", "", *reader_part(root, chapter), "", "## 裁定", ""]
    ruling = Path(root) / "work" / "answers" / f"rule-on-chapter-{chapter}.md"
    out += [ruling.read_text(encoding="utf-8").rstrip("\n").replace("\n#", "\n###").replace("# ", "### ", 1)] if ruling.is_file() else ["裁定の記録がない"]
    out += ["", "## 章と節の題、要点、限定", "", dump(chapter_brief.build(root, chapter)["chapter"]), "", "## スライド", ""]
    for s in specs:
        shown = {k: s[k] for k in SHOWN if s.get(k) not in (None, [], "")}
        shown["出典欄"] = sorted({str(sources.get(i)) for i in C.as_list(s.get("sources")) if sources.get(i)})
        out.append(dump([shown]))
    return out + [""]


def main(argv=None):
    ap = argparse.ArgumentParser(description="章の受け入れの作業票を作る")
    ap.add_argument("deck")
    ap.add_argument("--chapter", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--answers", action="append", default=[], help="工程7の間の、依頼者への問いと答えのファイル")
    a = ap.parse_args(argv)
    sources = {f.get("id"): f.get("source") for f in C.dicts(chapter_brief.load(a.deck, C.SOURCES))}
    out = ["# 依頼者への問いと答え", ""]
    for name in a.answers:
        out += [Path(name).read_text(encoding="utf-8").rstrip("\n"), ""]
    if not a.answers:
        out += ["なし", ""]
    for chapter in a.chapter:
        out += chapter_part(a.deck, chapter, sources)
    for path in chapter_brief.write_split(Path(a.out), "\n".join(out)):
        print(f"{path} に書いた")
    return 0


if __name__ == "__main__":
    sys.exit(main())
