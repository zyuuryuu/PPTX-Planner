#!/usr/bin/env python3
"""言い方の求め(「等」を「など」にそろえる、など)を、資料の全ての成果物にまとめて当てる道具。AI を起こさない。

使い方:
  python3 tools/wording.py <資料のディレクトリ> --replace 前の語=後の語 ...           当たる行を出す(書かない)
  python3 tools/wording.py <資料のディレクトリ> --replace 前の語=後の語 ... --apply   当てて、届け出の命令を出す

- 直すのは、最上位の *.yaml、06-samples/、07-slides/ の成果物である。限定の文字列は上流から下流へ写すため、一部の章だけを直すと食い違う。
- 次は直さず、残した行として出す。
    出典の写し   事実の quote と source、スライドの引用と例文(verbatim)
    人の言葉     約束の said と what
    禁じる語     must_not と banned、その理由
- 記録(decisions.md、requests/、checks/、runs/、work/、preview/)と、ブリーフ(00-brief.md)は読まない。
- 意味を変える置き換えには使わない。docs/rework.md の「字句だけの直し」。
終了コード: 当たる行があれば 0、1つもなければ 1、引数の誤りは 2。
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402

KEEP = ("quote", "source", "source_file", "said", "what", "from", "must_not", "must_not_none", "look_for_none",
        "withdrawn", "banned", "file", "url")
KEEP_RE = re.compile(r"^(\s*(?:- +)*)(?:" + "|".join(KEEP) + r"):(?:\s|$)")


def protected_lines(text):
    """直さない項目の行の番号(0から)。項目の値が次の行に続くときは、字下げの深い行と、同じ深さの並びも含める。"""
    out, col = set(), None
    for i, line in enumerate(text.split("\n")):
        m = KEEP_RE.match(line)
        if m:
            col = len(m.group(1))
        elif col is not None:
            indent = len(line) - len(line.lstrip())
            if line.strip() and not (indent > col or (indent == col and line.lstrip().startswith("- ") and not re.match(r"- +\w+:", line.lstrip()))):
                col = None
        if col is not None:
            out.add(i)
    return out


def verbatim_strings(text):
    """スライド仕様の、引用と例文の文字列。"""
    try:
        specs = C.dicts(C.load_yaml(text))
    except C.yaml.YAMLError:
        return None
    return [v for s in specs for p, v in C.spec_strings(s, with_verbatim=True) if C.is_verbatim(s, p)]


def swap(line, pairs):
    for p in pairs:
        line = line.replace(p["old"], p["new"])
    return line


def apply(name, text, pairs):
    """(置き換えた文面, 直した行, 残した行)。行は (番号, 直す前の行)。"""
    lines, keep = text.split("\n"), protected_lines(text)
    slides = name.startswith((C.SLIDES, C.SAMPLES))
    quoted = verbatim_strings(text) if slides else None
    done, left = [], []
    for i, line in enumerate(list(lines)):
        new = swap(line, pairs)
        if new == line:
            continue
        if i not in keep and quoted:
            trial = "\n".join(lines[:i] + [new] + lines[i + 1:])
            if verbatim_strings(trial) != quoted:
                keep.add(i)
        if i in keep:
            left.append((i + 1, line))
        else:
            lines[i] = new
            done.append((i + 1, line))
    return "\n".join(lines), done, left


def artifact_files(root):
    names = [p.name for p in sorted(root.glob("*.yaml")) if p.name != C.STATUS]
    for d in (C.SAMPLES, C.SLIDES):
        names += [f"{d}{p.name}" for p in sorted((root / d).glob("*.yaml"))]
    return names


def main(argv=None):
    ap = argparse.ArgumentParser(description="言い方の求めを、資料の全ての成果物にまとめて当てる")
    ap.add_argument("deck", help="資料のディレクトリ")
    ap.add_argument("--replace", action="append", required=True, metavar="前の語=後の語", help="置き換え。いくつでも")
    ap.add_argument("--apply", action="store_true", help="成果物に書く。省くと、当たる行を出すだけ")
    a = ap.parse_args(argv)
    root = Path(a.deck)
    if not root.is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    pairs = []
    for item in a.replace:
        old, sep, new = item.partition("=")
        if not sep or not old or old == new:
            ap.error(f"--replace {item} が「前の語=後の語」の形でない")
        pairs.append({"old": old, "new": new})
    changed, kept = [], 0
    for name in artifact_files(root):
        text = (root / name).read_text(encoding="utf-8")
        new, done, left = apply(name, text, pairs)
        for n, line in done:
            print(f"{'直した' if a.apply else '直す'} {name}:{n}: {C.short(line.strip(), 80)}")
        for n, line in left:
            print(f"残す {name}:{n}: {C.short(line.strip(), 80)}")
        kept += len(left)
        if done:
            changed.append((name, len(done)))
            if a.apply:
                (root / name).write_text(new, encoding="utf-8")
    print(f"{len(changed)}つの成果物の {sum(n for _, n in changed)}行を{'直した' if a.apply else '直す'}。出典の写しなどの {kept}行は残す")
    if changed:
        names = " ".join(n for n, _ in changed)
        args = " ".join(f"--replace '{r}'" for r in a.replace)
        head = "コミットしてから、次を実行する" if a.apply else "--apply で当て、コミットしてから、次を実行する"
        print(f"{head}(機械の検査も回し直す):\n  python3 tools/status.py record-wording {a.deck} {names} --base <直す前の版> {args}")
    return 0 if changed else 1


if __name__ == "__main__":
    sys.exit(main())
