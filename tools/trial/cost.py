#!/usr/bin/env python3
"""通しの試行の metrics.yaml を、金額(米ドルと円)に直す。

使い方:
  python3 tools/trial/cost.py <metrics.yaml> [--model claude-opus-5-5] [--yen 150] [--by stage|role|task]

- 単価は tools/trial/pricing.yaml による。
- 内訳(usage)のある呼び出しは、内訳どおりに計算する(確かな値)。
- 内訳のない呼び出しは、見積もる。子のセッションが返す合計(tokens)は、最後の文脈の大きさに近く、課金の合計ではない。
  そこで、API の呼び出しを tool_uses + 1 回とし、文脈が始めの大きさ(base_context)から最後(tokens)まで一様に増えたとして、
  読んだ量 = 回数 × (始め + 最後) / 2 とする。最後の文脈の分を一度書き込み(キャッシュの書き込み)、残りをキャッシュの読み出し、
  最後の文脈の output_share を出力とする。値は pricing.yaml の estimate。
  あわせて、記録の合計をそのまま通常の入力の単価で数えた値(記録どおり)を出す。
- model のない行(第5回までの記録)は、--model のモデルとみなす。
"""
import argparse
import collections
from pathlib import Path

import yaml

FIELDS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")
HERE = Path(__file__).resolve().parent


def price(p, model):
    """モデルの単価(米ドル / 100万トークン)。別名も引く。"""
    m = p["aliases"].get(model, model)
    if m not in p["models"]:
        raise SystemExit(f"単価のないモデル: {model}。--model で指定するか、pricing.yaml に足す")
    return p["models"][m]


def guess(est, tok, uses):
    """内訳のない呼び出しの課金の内訳を見積もる。前提はこのファイルの先頭の説明と pricing.yaml の estimate。"""
    turns = (uses or 0) + 1
    base = min(est["base_context"], tok)
    read = turns * (base + tok) / 2
    out = tok * est["output_share"]
    return {"input": 0, "output": out, "cache_write_5m": tok, "cache_write_1h": 0, "cache_read": max(read - tok, 0)}


def call_cost(c, model, p):
    """呼び出し1行の (米ドル, 課金のトークン, 内訳どおりか)。"""
    r = price(p, model)
    u = c.get("usage") or {}
    exact = all(u.get(f) is not None for f in FIELDS)
    parts = {f: u[f] for f in FIELDS} if exact else guess(p["estimate"], c.get("tokens") or 0, c.get("tool_uses"))
    return sum(parts[f] * r[f] for f in FIELDS) / 1e6, sum(parts[f] for f in FIELDS), exact


def main():
    ap = argparse.ArgumentParser(description="試行の記録を金額に直す")
    ap.add_argument("metrics")
    ap.add_argument("--model", help="model のない行に使うモデル")
    ap.add_argument("--yen", type=float, help="1米ドルあたりの円")
    ap.add_argument("--by", choices=("stage", "role", "task"), default="stage")
    ap.add_argument("--pricing", default=str(HERE / "pricing.yaml"))
    a = ap.parse_args()
    p = yaml.safe_load(open(a.pricing, encoding="utf-8"))
    yen = a.yen or p.get("yen_per_usd", 150)
    calls = (yaml.safe_load(open(a.metrics, encoding="utf-8")) or {}).get("calls") or []

    est = p["estimate"]

    groups = collections.OrderedDict()
    sums = collections.Counter()
    for c in calls:
        model = c.get("model") or a.model
        if not model:
            raise SystemExit(f"model のない行がある({c.get('task')})。--model で指定する")
        tok = c.get("tokens") or 0
        usd, billed, exact = call_cost(c, model, p)
        flat = tok * price(p, model)["input"] / 1e6
        g = groups.setdefault(str(c.get(a.by)), collections.Counter())
        for k, v in (("calls", 1), ("tokens", tok), ("billed", billed), ("usd", usd), ("flat", flat), ("exact", usd if exact else 0)):
            g[k] += v
            sums[k] += v
    print(f"単価: {p['source']}({p['checked']} に確かめた)。1米ドル {yen:g}円。"
          f"内訳のない呼び出しは見積もり(始めの文脈 {est['base_context']:,}、出力の割合 {est['output_share']:.0%})")
    print(f"| {a.by} | 呼び出し | 記録のトークン(万) | 課金の見積もり(万) | 見積もり(ドル) | 見積もり(円) | 記録どおり入力の単価(ドル) |")
    print("|---|---|---|---|---|---|---|")
    for k, g in list(groups.items()) + [("計", sums)]:
        print(f"| {k} | {g['calls']} | {g['tokens'] / 1e4:,.0f} | {g['billed'] / 1e4:,.0f} | {g['usd']:,.2f} | {g['usd'] * yen:,.0f} | {g['flat']:,.2f} |")
    print(f"うち内訳どおりに計算した分: {sums['exact']:,.2f}ドル")


if __name__ == "__main__":
    main()
