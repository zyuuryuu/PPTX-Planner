#!/usr/bin/env python3
"""設計の判断の記録(decisions.md)の索引を出す。記録は工程が進むと長くなる(通しの試行 第6回で約14万字)。
全文を毎回読むと費用がかさむため、索引を先に読み、要る判断だけを開く。

使い方:
  python3 tools/decisions_index.py <資料のディレクトリ>                 索引(番号、題、決めたことの頭、決めた人と日付)
  python3 tools/decisions_index.py <資料のディレクトリ> --id D012 D030  その判断の全文
  python3 tools/decisions_index.py <資料のディレクトリ> --grep 語 ...    語を含む判断の全文

- 判断は「## D<番号> 題」の見出しで分ける。
- 成果物は書き換えない。
"""
import argparse
import re
import sys
from pathlib import Path

HEAD = re.compile(r"^## (D\d+)\s*(.*)$")
CUT = 80   # 決めたことの頭を何字で切るか


def entries(text):
    """(番号, 題, 本文の行) の並び。最初の見出しより前は除く。"""
    out, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = [m.group(1), m.group(2).strip(), []]
            out.append(cur)
        elif cur is not None:
            cur[2].append(line)
    return out


def field(lines, name):
    for line in lines:
        s = line.strip()
        if s.startswith(f"- {name}:"):
            return s.split(":", 1)[1].strip()
    return ""


def cut(s, n=CUT):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + "…"


def main(argv=None):
    ap = argparse.ArgumentParser(description="設計の判断の記録の索引を出す")
    ap.add_argument("deck", help="資料のディレクトリ")
    ap.add_argument("--id", nargs="+", default=[], help="全文を出す判断の番号")
    ap.add_argument("--grep", nargs="+", default=[], help="この語を含む判断の全文を出す")
    a = ap.parse_args(argv)
    path = Path(a.deck) / "decisions.md"
    if not path.is_file():
        print(f"{path} がない", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8")
    es = entries(text)
    if a.id or a.grep:
        want = {x.upper() for x in a.id}
        hit = [e for e in es if e[0] in want or any(w in e[1] or w in "\n".join(e[2]) for w in a.grep)]
        missing = want - {e[0] for e in es}
        for num, title, lines in hit:
            print(f"## {num} {title}\n" + "\n".join(lines).strip() + "\n")
        if missing:
            print("ない判断: " + "、".join(sorted(missing)), file=sys.stderr)
        if not hit:
            print("当たる判断がない", file=sys.stderr)
            return 1
        return 0
    print(f"# 設計の判断の記録の索引({len(es)}件、全体 {len(text):,}字)")
    print("全文は --id <番号> で開く。語で探すときは --grep <語>。")
    print()
    for num, title, lines in es:
        decided = field(lines, "決めたこと")
        who = field(lines, "決めた人と日付")
        size = len("\n".join(lines))
        print(f"- {num} {title}({size:,}字)" + (f": {cut(decided)}" if decided else "") + (f" [{who}]" if who else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
