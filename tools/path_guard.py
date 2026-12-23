#!/usr/bin/env python3
"""入力を限る作業の番人。専用のエージェントが、渡した写しの外のファイルに触れるのを止め、触れた跡を残す。

使い方:
  python3 tools/path_guard.py                       フックから呼ぶ。標準入力に、道具の呼び出しの JSON を受け取る
  python3 tools/path_guard.py --accept <作業の置き場>   結果を受け入れてよいかを確かめる(終了コード 0 なら受け入れてよい)
  python3 tools/path_guard.py --reset <作業の置き場>    起動の前に、前の回の跡を消す。直しの起動でも行う

作業の置き場は restricted/<作業のid>-<章のID>/ である(docs/organization.md の「限った入力の写し」)。
  views/     読んでよい写し
  results/   読み書きしてよい結果
  guard/     番人の跡。エージェントは触れない

止め方:
- 道具の前(PreToolUse)に呼ばれ、views/ と results/ の外を指していれば、終了コード 2 で止める。シンボリックリンクはたどった先で見る。
- 1つの呼び出しが触れてよい置き場は、最初に触れた1つだけである。ほかの章の写しは読めない。
- 使えるのは Read、Write、Edit だけである。ほかの道具は止める。
- 読めない入力や思わぬ誤りも、終了コード 2 で止める。

番人が動かなかったときの備え:
- 道具の後(PostToolUse)に、書いたファイルの指紋を guard/log.jsonl に残す。
- --accept は、results/ の全てのファイルの指紋が跡と一致するときだけ通す。フックが動かなければ跡がなく、通らない。
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "restricted"
READS, WRITES = ("Read",), ("Write", "Edit")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def place(path, base):
    """パスを (作業の置き場, views か results) に分ける。外なら None。"""
    try:
        parts = path.relative_to(base).parts
    except ValueError:
        return None
    if len(parts) >= 3 and parts[1] in ("views", "results"):
        return base / parts[0], parts[1]
    return None


def bound_to(agent, base):
    """この呼び出しが、先に触れた置き場。"""
    for log in sorted(base.glob("*/guard/log.jsonl")):
        if any(r["agent"] == agent and r["ok"] for r in rows(log)):
            return log.parent.parent
    return None


def rows(log):
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def note(folder, **row):
    log = folder / "guard" / "log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def judge(call, base):
    """止める理由を返す。通すときは空。跡も残す。"""
    agent, tool = call.get("agent_id"), call.get("tool_name")
    raw = (call.get("tool_input") or {}).get("file_path")
    if not agent:
        return "呼び出しの ID がない"
    held = bound_to(agent, base)
    reason, at = "", None
    if tool not in READS + WRITES:
        reason = f"道具 {tool} は使えない"
    elif not raw:
        reason = "ファイルの指定がない"
    else:
        path = Path(raw)
        path = (path if path.is_absolute() else Path(call.get("cwd") or ROOT) / path).resolve()
        at = place(path, base)
        if at is None:
            reason = f"{raw} は、渡した写しの外にある"
        elif held and at[0] != held:
            reason = f"{raw} は、ほかの作業の置き場にある"
        elif tool in WRITES and at[1] != "results":
            reason = f"{raw} には書けない。書いてよいのは results/ だけである"
    folder = held or (at and at[0])
    if folder:
        row = {"agent": agent, "event": call.get("hook_event_name"), "tool": tool, "path": str(raw), "ok": not reason}
        if not reason and call.get("hook_event_name") == "PostToolUse" and tool in WRITES:
            row.update(file=str(path.relative_to(folder)), sha256=digest(path))
        note(folder, **row)
    return reason


def accept(folder):
    """受け入れられない理由の一覧を返す。"""
    folder = Path(folder).resolve()
    log = rows(folder / "guard" / "log.jsonl")
    if not log:
        return ["番人の跡がない。フックが動いていないため、結果を使わない"]
    out = []
    if len({r["agent"] for r in log if r["ok"]}) != 1:
        out.append("2つ以上の呼び出しの跡がある。--reset をしてから起動し直す")
    if not any(r["event"] == "PreToolUse" and r["ok"] for r in log):
        out.append("道具の前の確かめの跡がない")
    last = {r["file"]: r["sha256"] for r in log if r.get("sha256")}
    files = [p for p in sorted((folder / "results").rglob("*")) if p.is_file()]
    if not files:
        out.append("results/ にファイルがない")
    for p in files:
        if last.get(str(p.relative_to(folder))) != digest(p):
            out.append(f"{p.relative_to(folder)} の中身が、番人の跡と一致しない")
    return out


def main():
    """引数がなければ、フックとして判定する。"""
    ap = argparse.ArgumentParser(description="入力を限る作業の番人")
    ap.add_argument("--accept")
    ap.add_argument("--reset")
    a = ap.parse_args()
    if a.reset:
        (Path(a.reset) / "guard" / "log.jsonl").unlink(missing_ok=True)
        return 0
    if a.accept:
        problems = accept(a.accept)
        for p in problems:
            print(f"受け入れない: {p}")
        if not problems:
            stopped = sum(not r["ok"] for r in rows(Path(a.accept) / "guard" / "log.jsonl"))
            print(f"受け入れてよい(止めた回数 {stopped})")
        return 1 if problems else 0
    try:
        reason = judge(json.load(sys.stdin), BASE)
    except Exception as error:  # 番人が誤ったまま通すより、止める
        reason = f"番人の誤り: {error}"
    if reason:
        print(f"止めた: {reason}。渡した材料だけで進め、足りない点は報告する。", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
