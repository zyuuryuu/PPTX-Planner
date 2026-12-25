#!/usr/bin/env python3
"""検査セッションの不合格と、読み手の役の指摘を集め、1件ごとの採否の記録(rulings.yaml)を作る。AI は使わない。

使い方:
  python3 tools/findings.py <資料のディレクトリ> sync      記録(checks/、runs/)の全ての指摘に、採否の行を用意する
  python3 tools/findings.py <資料のディレクトリ> list      採否と理由がまだない指摘を、全文で出す(--all で全て)
  python3 tools/findings.py <資料のディレクトリ> stamp     版(commit)が unknown か空の、まだコミットしていない記録に、今の版を書く

- 指摘の番号は「記録のファイル#何件目」である(runs/main-reader--1#3)。指摘の全文は記録にだけ置き、写さない。記録は後から直さない。
- 採否は、fix(直す)、reject(却下)、accept(受け入れて残す)、carry(原稿の本文で述べる)のどれかである。書式は docs/rework.md の「指摘の採否の記録」。
- sync は、次に書いてある採否を写す。既にある行は変えない。
    章の裁定(work/answers/rule-on-chapter-<章のID>.md)  指摘の番号は、作業票の一覧(work/rulings/index-<章のID>.yaml)で引く
    直しの届け出(status.yaml の fixed)                    fix
    受け入れた不合格(style.yaml の accepted)              accept
- 残りは decision が空の行になる。設計セッションが、裁定で埋める。
- 「直す」と決めた指摘のスライドが、指摘を受けた版から変わっていなければ、check.py(K08-15)が不合格にする。
"""
import argparse
import functools
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C  # noqa: E402
import status as S  # noqa: E402

RULINGS = C.RULINGS
DECISIONS = {"fix": "直す", "reject": "却下", "accept": "受け入れて残す", "carry": "原稿の本文で述べる"}
SEVERITIES = ("高", "中", "低")
HEAD = "# 指摘の採否の記録。書式は docs/rework.md の「指摘の採否の記録」。指摘の全文は、finding が指す記録にある\n"
COMMIT = re.compile(r"[0-9a-f]{7,40}")
FINISHED = "build/deck.pptx"


def records(root):
    """AI の検査の記録と、通読の記録。[(名前(拡張子なし), 中身)]。機械の検査の記録と、読めない記録は除く。"""
    out = []
    for kind in ("checks", "runs"):
        base = Path(root) / kind
        for path in sorted(base.glob("*.yaml")) if base.is_dir() else []:
            try:
                doc = S.read_record(path)
            except yaml.YAMLError:
                continue
            if isinstance(doc, dict) and (kind == "runs" or doc.get("model")):
                out.append((f"{kind}/{path.stem}", doc))
    return out


def findings(root):
    """全ての指摘。番号は、記録の中の並びで付ける。"""
    out = []
    for name, doc in records(root):
        if name.startswith("runs/"):
            rows = [(f.get("slide"), f.get("kind"), f.get("note")) for f in C.dicts(doc.get("findings"))]
        else:
            rows = [(r.get("item"), r.get("check"), "。".join(str(x).rstrip("。") for x in (r.get("quote"), r.get("reason")) if x))
                    if r.get("verdict") == "fail" else None for r in C.dicts(doc.get("results"))]
        for n, row in enumerate(rows, 1):
            if row:
                out.append({"finding": f"{name}#{n}", "slide": row[0], "kind": row[1], "note": str(row[2] or ""),
                            "commit": doc.get("commit"), "target": str(doc.get("target") or "")})
    return out


def rulings(root):
    path = Path(root) / RULINGS
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    return C.dicts(doc)


def settled(row):
    """採否と理由がそろった行か。"""
    return bool(row) and row.get("decision") in DECISIONS and bool(C.text_of(row.get("reason")).strip())


# ---------------------------------------------------------------- ほかの記録からの写し

def numbers(cell):
    """裁定の表の「指摘」の欄にある、指摘の番号。検査のID(K07-25)の中の数字は拾わない。"""
    return [int(x) for x in re.findall(r"(?<![\w-])\d+(?![\w-])", str(cell))]


SECTIONS = {"1": ("fix", "機械で当てる"), "2": ("fix", "執筆へ"), "3": ("fix", "上流の直し"), "4": ("reject", None)}


def chapter_rulings(root):
    """章の裁定の文書から、{指摘の番号: (採否, 理由)}。"""
    out = {}
    for path in sorted((Path(root) / "work" / "answers").glob("rule-on-chapter-*.md")):
        index = Path(root) / "work" / "rulings" / f"index-{path.stem[len('rule-on-chapter-'):]}.yaml"
        if not index.is_file():
            continue
        ids = yaml.safe_load(index.read_text(encoding="utf-8")) or []
        for part in re.split(r"(?m)^## ", path.read_text(encoding="utf-8"))[1:]:
            decision, how = SECTIONS.get(part[:1], (None, None))
            if decision is None:
                continue
            rows = []
            if part[0] == "1":
                block = re.search(r"```yaml\n(.*?)```", part, re.S)
                rows = [(x.get("for"), f"{x.get('slide')} の {x.get('at')} を直した") for x in C.dicts(yaml.safe_load(block.group(1)))] if block else []
            else:
                for line in part.splitlines():
                    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
                    if line.startswith("|") and len(cells) >= 3 and cells[1] != "指摘" and not re.fullmatch(r"[-: ]*", cells[1]):
                        rows.append((cells[1], cells[2]))
            for cell, why in rows:
                for n in numbers(cell):
                    if 1 <= n <= len(ids):
                        out.setdefault(ids[n - 1], (decision, f"{how}: {why}" if how else why))
    return out


def reported(root):
    """直しの届け出と、受け入れた不合格。[(採否, 記録の名前か None, 検査, item, 理由)]。"""
    out = []
    for f in C.dicts(S.load_status(root).get("fixed")):
        out.append(("fix", re.sub(r"\.yaml$", "", str(f.get("record"))), f.get("check"), f.get("item"), C.text_of(f.get("note"))))
    style = C.Deck(root).style or {}
    out += [("accept", None, a.get("check"), a.get("item"), C.text_of(a.get("reason"))) for a in C.dicts(style.get("accepted"))]
    return out


def sync(root):
    """採否の行を用意して書く。(写した件数, 空の件数) を返す。"""
    rows, found, copied = rulings(root), findings(root), 0
    have, ruled, told = {r.get("finding"): r for r in rows}, chapter_rulings(root), reported(root)
    for f in found:
        row = have.get(f["finding"])
        if row is None:
            row = {"finding": f["finding"], "slide": f["slide"], "decision": None, "severity": None, "reason": None}
            rows.append(row)
        if settled(row):
            continue
        hit = ruled.get(f["finding"])
        if hit is None:
            name = f["finding"].split("#")[0]
            hit = next(((d, why) for d, rec, cid, item, why in told if cid == f["kind"] and rec in (None, name) and item in (None, f["slide"]) and why.strip()), None)
        if hit:
            row["decision"], row["reason"] = hit
            copied += 1
    order = {f["finding"]: n for n, f in enumerate(found)}
    rows.sort(key=lambda r: order.get(r.get("finding"), len(order)))
    (Path(root) / RULINGS).write_text(HEAD + yaml.safe_dump(rows, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return copied, sum(not settled(r) for r in rows)


# ---------------------------------------------------------------- 直す前の版

def in_history(root, commit):
    """版が、今の作業の場所の履歴にあるか。Git の外の資料では None。"""
    inside = S.git(root, "rev-parse", "--is-inside-work-tree")
    if inside is None or inside.returncode != 0:
        return None
    return S.git(root, "merge-base", "--is-ancestor", str(commit), "HEAD").returncode == 0


@functools.lru_cache(maxsize=None)
def specs_at(root, commit):
    """その版の、スライドのID -> (題と要点、中身) 。読めなければ None。"""
    names = S.git(root, "ls-tree", "--name-only", commit, "07-slides/")
    if names is None or names.returncode != 0:
        return None
    out = {}
    for name in ["04-storyline.yaml", *names.stdout.split()]:
        shown = S.git(root, "show", f"{commit}:./{name}")
        try:
            doc = yaml.safe_load(shown.stdout) if shown.returncode == 0 else []
        except yaml.YAMLError:
            return None
        for s in C.dicts(doc):
            out.setdefault(s.get("id"), {})[name] = s
    return out


@functools.lru_cache(maxsize=None)
def specs_now(root):
    d, out = C.Deck(root), {}
    for name, rows in [("04-storyline.yaml", d.story), *d.load_dir(C.SLIDES).items()]:
        for s in rows:
            out.setdefault(s.get("id"), {})[name] = s
    return out


def untouched(root, commit, sid, finish=False):
    """指摘を受けた版から、スライドが変わっていないか。確かめられなければ None。finish は、仕上げのコードの直しも変化とみなす。"""
    root = str(Path(root).resolve())
    if not commit or not COMMIT.fullmatch(str(commit)):
        return None
    now, was = specs_now(root), specs_at(root, str(commit))
    if was is None or sid not in now:
        return None
    if was.get(sid) != now[sid]:
        return False
    return S.unchanged_since(root, commit, "finish") if finish else True


# ---------------------------------------------------------------- 残っている指摘

def state_of(root):
    """指摘ごとの状態。[{指摘の項目, row(採否の行か None), problem(直っていない理由か None)}]。"""
    have, out = {r.get("finding"): r for r in rulings(root)}, []
    for f in findings(root):
        row, problem = have.get(f["finding"]), None
        if not settled(row):
            problem = "採否か理由がない"
        elif row["decision"] == "fix" and untouched(root, f["commit"], f["slide"], FINISHED in f["target"]):
            problem = f"直すと決めたのに、指摘を受けた版({f['commit']})からスライドが変わっていない"
        out.append({**f, "row": row, "problem": problem})
    return out


def is_open(x):
    """資料に残っている指摘か。直したものと、却下したものは残っていない。"""
    return bool(x["problem"]) or x["row"]["decision"] in ("accept", "carry")


def stamp(root):
    """版のない記録に、今の版を書く。コミット済みの記録は、どの版を読んだかが分からないため直さない。書いた記録を返す。"""
    head, done = S.git(root, "rev-parse", "--short=10", "HEAD"), []
    if head is None or head.returncode != 0:
        raise SystemExit("Git の版がない")
    for name, doc in records(root):
        path = Path(root) / f"{name}.yaml"
        if COMMIT.fullmatch(str(doc.get("commit") or "")) or not S.git(root, "status", "--porcelain", "--", f"{name}.yaml").stdout.strip():
            continue
        text = path.read_text(encoding="utf-8")
        line = f"commit: {head.stdout.strip()}"
        text = re.sub(r"(?m)^commit:.*$", line, text, count=1) if re.search(r"(?m)^commit:", text) else f"{line}\n{text}"
        path.write_text(text, encoding="utf-8")
        done.append(name)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description="指摘を集め、1件ごとの採否の記録を作る")
    ap.add_argument("deck")
    ap.add_argument("mode", choices=("sync", "list", "stamp"))
    ap.add_argument("--all", action="store_true", help="list で、採否のある指摘も出す")
    a = ap.parse_args(argv)
    if not Path(a.deck).is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    if a.mode == "sync":
        copied, empty = sync(a.deck)
        print(f"{Path(a.deck) / RULINGS} に書いた。写した採否 {copied}件、採否か理由がないもの {empty}件")
    elif a.mode == "stamp":
        print("版を書いた記録: " + ("、".join(stamp(a.deck)) or "なし"))
    else:
        rows = state_of(a.deck)
        for x in rows:
            if a.all or x["problem"]:
                row = x["row"] or {}
                said = "/".join(str(v) for v in (DECISIONS.get(row.get("decision")), row.get("severity"), row.get("reason")) if v)
                print(f"- {x['finding']} {x['slide'] or '全体'} {x['kind']}: {x['note']}" + (f"\n  採否: {said}" if said else "") + (f"\n  残り: {x['problem']}" if x["problem"] else ""))
        print(f"指摘 {len(rows)}件、残り {sum(bool(x['problem']) for x in rows)}件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
