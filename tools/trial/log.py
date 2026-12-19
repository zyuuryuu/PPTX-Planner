#!/usr/bin/env python3
"""通しの試行の呼び出しを、metrics.yaml に1行足す。

使い方:
  python3 tools/trial/log.py <metrics.yaml> --stage 3 --task design-chapters --role designer \
      --model claude-opus-5-5 --tokens 81234 --tool-uses 12 --seconds 95 [--note 文] \
      [--input N --output N --cache-write-5m N --cache-write-1h N --cache-read N]

- --model は呼び出しに使ったモデル。子のセッションにモデルを指定しなければ、親のモデルを書く。
- --tokens は呼び出しの結果が返す合計(子のセッションの subagent_tokens)。
- 内訳(--input ほか)は、取れたときだけ書く。書かなければ null になり、cost.py が仮の割合で見積もる。
"""
import argparse
import datetime
import os

import yaml

FIELDS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")


def main():
    ap = argparse.ArgumentParser(description="通しの試行の呼び出しを1行足す")
    ap.add_argument("metrics")
    ap.add_argument("--stage", type=int, required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--role", required=True)
    ap.add_argument("--kind", default="agent")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tokens", type=int, required=True)
    ap.add_argument("--tool-uses", type=int, default=0)
    ap.add_argument("--seconds", type=int, default=0)
    ap.add_argument("--note")
    for f in FIELDS:
        ap.add_argument("--" + f.replace("_", "-"), type=int, dest=f)
    a = ap.parse_args()
    d = yaml.safe_load(open(a.metrics, encoding="utf-8")) if os.path.exists(a.metrics) else None
    d = d or {"calls": []}
    usage = {f: getattr(a, f) for f in FIELDS}
    if all(v is not None for v in usage.values()) and sum(usage.values()) != a.tokens:
        ap.error(f"内訳の和 {sum(usage.values())} が、合計 {a.tokens} と合わない")
    d["calls"].append({"stage": a.stage, "task": a.task, "role": a.role, "kind": a.kind, "model": a.model,
                       "tokens": a.tokens, "usage": usage if any(v is not None for v in usage.values()) else None,
                       "tool_uses": a.tool_uses, "seconds": a.seconds, "note": a.note,
                       "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")})
    with open(a.metrics, "w", encoding="utf-8") as f:
        yaml.safe_dump(d, f, allow_unicode=True, sort_keys=False, width=200)
    print(len(d["calls"]), "calls,", sum(c.get("tokens") or 0 for c in d["calls"]), "tokens")


if __name__ == "__main__":
    main()
