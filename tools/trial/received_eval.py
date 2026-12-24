#!/usr/bin/env python3
"""received.py の測定。言い換えた版から .pptx を作り、誤りを1件ずつ入れて、見つけた割合と誤検出を数える。

使い方: python3 tools/trial/received_eval.py <handoff.yaml> <言い換えた版.yaml> [--out <.pptx を残す置き場>] [-v]

- 誤検出: 意味を変えていない版に出た指摘の数。
- 見つけた: 誤りを入れた版で、意味を変えていない版にはなかった指摘が、誤りのあるスライドか、その元のスライドに出た。
"""
import argparse
import collections
import copy
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import received as D  # noqa: E402


def write(slides, path):
    """他の道具の書き方に近づけるため、題の枠を使わず、文字の枠、群、表に分けて置く。"""
    from pptx import Presentation
    from pptx.util import Emu, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    for n, s in enumerate(slides):
        sl = prs.slides.add_slide(prs.slide_layouts[6])

        def box(parent, y, text, size):
            tf = parent.add_textbox(Emu(500000), Emu(y), Emu(11000000), Emu(500000)).text_frame
            half = len(text) // 2                          # 1つの文を、書式の違う2つの部分に分ける
            for part in (text[:half], text[half:]):
                run = tf.paragraphs[0].add_run()
                run.text, run.font.size = part, Pt(size)
        box(sl.shapes, 300000, s["title"], 32)
        parent = sl.shapes.add_group_shape().shapes if n % 3 == 1 else sl.shapes
        for k, x in enumerate(s["lines"]):
            head, sep, rest = x.partition("：")
            if n % 3 == 2 and sep and rest:
                t = sl.shapes.add_table(1, 2, Emu(500000), Emu(1300000 + 600000 * k), Emu(11000000), Emu(500000)).table
                t.cell(0, 0).text, t.cell(0, 1).text = head, rest
            else:
                box(parent, 1300000 + 600000 * k, x, 18)
    prs.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("received")
    ap.add_argument("--out")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    base = yaml.safe_load(Path(a.base).read_text(encoding="utf-8"))
    doc = yaml.safe_load(Path(a.received).read_text(encoding="utf-8"))
    ids = {i for s in doc["slides"] for i in s["src"]}
    base["slides"] = [s for s in base["slides"] if s["id"] in ids]
    for s in base["slides"]:
        s["source"] = []                                    # 言い換えた版は出典の行を持たないため、出典の抜けは数えない
    tmp = Path(a.out or tempfile.mkdtemp())
    tmp.mkdir(parents=True, exist_ok=True)

    def run(slides, name):
        write(slides, tmp / f"{name}.pptx")
        return D.check(base, D.read_pptx(tmp / f"{name}.pptx"))
    key = lambda x: (x["kind"], x["source"], x["why"])
    clean = run(doc["slides"], "clean")
    print(f"意味を変えていない版({len(doc['slides'])}枚): " + (", ".join(f"{k} {n}" for k, n in collections.Counter((x['level'], x['kind']) for x in clean).items()) or "指摘なし"))
    if a.v:
        for x in clean:
            print("   ", x["level"], x["slide"], x["kind"], x["source"], x["why"])
    seen, tally = {key(x) for x in clean}, collections.defaultdict(lambda: [0, 0, 0])
    for e in doc["errors"]:
        sl = copy.deepcopy(doc["slides"])
        n, k = e["at"]
        lines = sl[n - 1]["lines"]
        if "add" in e:
            lines.append(e["add"])
        elif e["new"] is None:
            del lines[k - 1]
        else:
            lines[k - 1] = e["new"]
        new = [x for x in run(sl, e["id"] if a.out else "one") if key(x) not in seen and (x["slide"] == n or x["source"] in sl[n - 1]["src"])]
        stop = any(x["level"] == "止める" for x in new)
        t = tally[e["type"]]
        t[0] += 1
        t[1] += bool(new)
        t[2] += stop
        if a.v or not new:
            print(f"{'○' if stop else '△' if new else '×'} {e['id']} {e['type']}: {e.get('add') or e['new'] or '(消した)'}" + "".join(f"\n      {x['level']} {x['kind']} {x['why']}" for x in new))
    print("型: 件数 / 見つけた / うち止める")
    for k, v in tally.items():
        print(f"  {k}: {v[0]} / {v[1]} / {v[2]}")
    print("  合計: " + " / ".join(str(sum(v[i] for v in tally.values())) for i in range(3)))


if __name__ == "__main__":
    sys.exit(main())
