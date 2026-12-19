#!/usr/bin/env python3
"""通しの試行の記録(metrics.yaml)に、作り方の変更を当てたときの金額を見積もる。試行を行わずに、打ち手を比べるための道具。

使い方:
  python3 tools/trial/project.py <metrics.yaml> <案.yaml> [--model opus] [--yen 150] [--by stage|role]

- 案(scenarios/*.yaml)の steps を順に当て、1段ごとに「試行と同じ枚数」と「目標の枚数」の金額を出す。
  最後に、全てを当てた後の内訳を --by ごとに出す。
- 1行の金額は cost.py と同じ計算による(内訳のない行は見積もり)。
- 枚数を変えたときの伸び方は、案の scale で工程ごとに決める。
    fixed   枚数によらない
    sqrt    枚数の比の平方根に比例
    linear  枚数の比に比例
  linear は、呼び出しを章などに分けて回数が増え、1回の文脈の大きさは変わらない、という前提である。
  1回の文脈に資料の全体を入れる作り方のまま枚数を増やすと、これより高くなる。
- 変更(steps の1件)は、次のどれか1つを持つ。対象は match(role、stage、task の正規表現。省けば全て)で絞る。
    drop: true                 対象の呼び出しを除く
    model: sonnet              対象のモデルを変える
    turns: 0.5                 対象の道具の使用回数(tool_uses)に掛ける
    context: 0.5               対象の最後の文脈の大きさ(tokens)に掛ける
    add: {stage, role, task, tokens, tool_uses, model, count, scale}   呼び出しを足す(count 回。scale を省けば工程の伸び方)
- 見積もりであり、効果を確かめたものではない。確かめは通しの試行の記録で行う。
"""
import argparse
import collections
import copy
import math
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cost  # noqa: E402

SCALES = ("fixed", "sqrt", "linear")


def matches(c, m):
    if not m:
        return True
    if "role" in m:
        roles = m["role"] if isinstance(m["role"], list) else [m["role"]]
        if c.get("role") not in roles:
            return False
    if "stage" in m:
        stages = m["stage"] if isinstance(m["stage"], list) else [m["stage"]]
        if c.get("stage") not in stages:
            return False
    if "task" in m and not re.search(m["task"], str(c.get("task") or "")):
        return False
    return True


def apply(calls, step, default_model):
    keys = [k for k in ("drop", "model", "turns", "context", "add") if k in step]
    if len(keys) != 1:
        raise SystemExit(f"変更は drop、model、turns、context、add のどれか1つを持つ: {step}")
    k = keys[0]
    m = step.get("match")
    if k == "add":
        a = dict(step["add"])
        n = int(a.pop("count", 1))
        for f in ("stage", "role", "tokens"):
            if f not in a:
                raise SystemExit(f"add に {f} がない: {step}")
        a.setdefault("tool_uses", 0)
        a.setdefault("model", default_model)
        a.setdefault("task", "added")
        return calls + [dict(a) for _ in range(n)], n
    hit = [c for c in calls if matches(c, m)]
    if k == "drop":
        return [c for c in calls if not matches(c, m)], len(hit)
    out = []
    for c in calls:
        if matches(c, m):
            c = dict(c)
            if k == "model":
                c["model"] = step["model"]
            elif k == "turns":
                c["tool_uses"] = (c.get("tool_uses") or 0) * float(step["turns"])
            elif k == "context":
                c["tokens"] = (c.get("tokens") or 0) * float(step["context"])
            c.pop("usage", None)  # 内訳は変更の前の値なので使わない
        out.append(c)
    return out, len(hit)


def factor(kind, ratio):
    if kind not in SCALES:
        raise SystemExit(f"伸び方は {', '.join(SCALES)} のどれか: {kind}")
    return {"fixed": 1.0, "sqrt": math.sqrt(ratio), "linear": ratio}[kind]


def totals(calls, p, sc, default_model, by="stage"):
    ratio = sc["slides"] / sc["base_slides"]
    scale = {int(k): v for k, v in (sc.get("scale") or {}).items()}
    groups = collections.OrderedDict()
    for c in calls:
        model = c.get("model") or default_model
        if not model:
            raise SystemExit(f"model のない行がある({c.get('task')})。--model で指定する")
        usd, _, _ = cost.call_cost(c, model, p)
        kind = c.get("scale") or scale.get(c.get("stage"), sc.get("default_scale", "linear"))
        g = groups.setdefault(str(c.get(by)), [0, 0.0, 0.0])
        g[0] += 1
        g[1] += usd
        g[2] += usd * factor(kind, ratio)
    return groups


def main():
    ap = argparse.ArgumentParser(description="作り方の変更を当てたときの金額を見積もる")
    ap.add_argument("metrics")
    ap.add_argument("scenario")
    ap.add_argument("--model", help="model のない行に使うモデル")
    ap.add_argument("--yen", type=float)
    ap.add_argument("--by", choices=("stage", "role"), default="stage")
    ap.add_argument("--pricing", default=str(HERE / "pricing.yaml"))
    a = ap.parse_args()
    p = yaml.safe_load(open(a.pricing, encoding="utf-8"))
    yen = a.yen or p.get("yen_per_usd", 150)
    sc = yaml.safe_load(open(a.scenario, encoding="utf-8"))
    calls = copy.deepcopy((yaml.safe_load(open(a.metrics, encoding="utf-8")) or {}).get("calls") or [])
    n0, n1 = sc["base_slides"], sc["slides"]

    def row(label, hit, cs):
        g = totals(cs, p, sc, a.model)
        u0 = sum(v[1] for v in g.values())
        u1 = sum(v[2] for v in g.values())
        print(f"| {label} | {hit} | {len(cs)} | {u0 * yen:,.0f} | {u1 * yen:,.0f} |")
        return u1

    print(f"案: {sc.get('name', a.scenario)}。単価 {p['checked']} 時点、1米ドル {yen:g}円。見積もりであり、効果は未確認。")
    print(f"| 変更 | 対象の行 | 呼び出し | {n0}枚(円) | {n1}枚(円) |")
    print("|---|---|---|---|---|")
    row("記録のまま", "-", calls)
    for step in sc.get("steps") or []:
        calls, hit = apply(calls, step, a.model)
        row(step.get("label") or str({k: v for k, v in step.items() if k != "label"}), hit, calls)
    print()
    print(f"全ての変更を当てた後の内訳({a.by})")
    print(f"| {a.by} | 呼び出し | {n0}枚(円) | {n1}枚(円) |")
    print("|---|---|---|---|")
    g = totals(calls, p, sc, a.model, a.by)
    for k, v in g.items():
        print(f"| {k} | {v[0]} | {v[1] * yen:,.0f} | {v[2] * yen:,.0f} |")
    target = sc.get("target_yen")
    if target:
        u1 = sum(v[2] for v in g.values()) * yen
        print(f"\n目標 {target[0]:,}〜{target[1]:,}円 に対し、{n1}枚の見積もりは {u1:,.0f}円。")


if __name__ == "__main__":
    main()
