#!/usr/bin/env python3
"""目視の確認を、安い方法から順に試す道具。画像を AI に見せるのは最後の手段にする。

段階(安い順):
  1 構造   画面の文字を位置つきで読む(Playwright の DOM)。画像を見ない
  2 比較   前回の正しい画像とのピクセルの差。差がなければここで終わる
  3 OCR    構造が取れない画像は Tesseract で文字に起こす。差のある部分だけでもよい
  4 画像   差のある部分だけを切り出し、縮めて、AI に見せる

命令:
  run      1〜4 を順に試し、要約と、AI が見るべき切り出しの画像を出す。記録を JSONL に足す
  shot     Web の画面を PNG に撮り、同じ画面の文字も出す(run --url の下ごしらえ)
  dom      段階1だけ
  diff     段階2だけ
  ocr      段階3だけ
  crop     切り出しと縮小だけ
  tokens   画像と文字のトークン数の見積もり
  report   記録(JSONL)の集計
  selftest 自己確認

依存: Python 3、Pillow。dom は Node.js と Playwright、ocr は tesseract(言語 jpn、eng)。
トークン数は見積もりである。画像は Claude の資料の式(28px 四方で1トークン、上限で縮小)、
文字は ASCII 4字で1、それ以外1字で1とする(日本語を多めに数え、節約を小さく見せる側)。
"""
import argparse
import datetime
import difflib
import json
import math
import os
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
# 画像の上限: Claude 4.7 以降(高解像度)は長辺 2576px と 4784 トークン、標準は長辺 1568px と 1568 トークン。
# 出典: https://platform.claude.com/docs/en/build-with-claude/vision (2026-12-19 確認)
TIERS = {"high": (2576, 4784), "standard": (1568, 1568)}


# ---------------------------------------------------------------- 見積もり
def fit_size(w, h, tier="high"):
    long_max, tok_max = TIERS[tier]
    s = min(1.0, long_max / max(w, h))
    w2, h2 = w * s, h * s
    while math.ceil(w2 / 28) * math.ceil(h2 / 28) > tok_max:
        s *= 0.98
        w2, h2 = w * s, h * s
    return max(1, int(w2)), max(1, int(h2))


def image_tokens(w, h, tier="high"):
    w2, h2 = fit_size(w, h, tier)
    return math.ceil(w2 / 28) * math.ceil(h2 / 28)


def text_tokens(s):
    ascii_n = sum(1 for c in s if ord(c) < 128)
    return math.ceil(ascii_n / 4) + (len(s) - ascii_n)


def file_image_tokens(path, tier="high"):
    with Image.open(path) as im:
        return image_tokens(*im.size, tier=tier)


# ---------------------------------------------------------------- 段階1 構造
def dom_text(target, mode="text", width=1280, height=720, out=None, full=False):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node が見つからない")
    extra = [str(out), "full" if full else ""] if mode == "shot" else []
    r = subprocess.run([node, str(HERE / "dom.js"), str(target), mode, str(width), str(height)] + extra,
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "dom.js が失敗した")
    return r.stdout.rstrip("\n")


# ---------------------------------------------------------------- 段階2 比較
def diff_regions(new, base, threshold=24, cell=16, pad=8, min_pixels=4):
    """差のある範囲の矩形 [x, y, w, h] の一覧と、差のある画素の割合を返す。大きさが違えば全体。"""
    a = Image.open(new).convert("RGB")
    b = Image.open(base).convert("RGB")
    if a.size != b.size:
        return [[0, 0, a.size[0], a.size[1]]], 1.0, "size"
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > threshold else 0)
    bbox = d.getbbox()
    if not bbox:
        return [], 0.0, "same"
    W, H = d.size
    gw, gh = math.ceil(W / cell), math.ceil(H / cell)
    hist_total = 0
    marked = set()
    for gy in range(gh):
        for gx in range(gw):
            box = (gx * cell, gy * cell, min(W, (gx + 1) * cell), min(H, (gy + 1) * cell))
            n = d.crop(box).histogram()[255]
            hist_total += n
            if n >= min_pixels:
                marked.add((gx, gy))
    if not marked:
        return [], hist_total / (W * H), "noise"
    # 隣り合う升をまとめる(8近傍)
    regions, left = [], set(marked)
    while left:
        stack = [left.pop()]
        xs, ys = [], []
        while stack:
            gx, gy = stack.pop()
            xs.append(gx)
            ys.append(gy)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (gx + dx, gy + dy)
                    if q in left:
                        left.remove(q)
                        stack.append(q)
        x0 = max(0, min(xs) * cell - pad)
        y0 = max(0, min(ys) * cell - pad)
        x1 = min(W, (max(xs) + 1) * cell + pad)
        y1 = min(H, (max(ys) + 1) * cell + pad)
        regions.append([x0, y0, x1 - x0, y1 - y0])
    regions = merge_boxes(regions)
    regions.sort(key=lambda r: (r[1], r[0]))
    return regions, hist_total / (W * H), "diff"


def merge_boxes(boxes):
    boxes = [list(b) for b in boxes]
    changed = True
    while changed:
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] <= b[0] + b[2] and b[0] <= a[0] + a[2] and a[1] <= b[1] + b[3] and b[1] <= a[1] + a[3]:
                    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
                    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
                    boxes[i] = [x0, y0, x1 - x0, y1 - y0]
                    del boxes[j]
                    changed = True
                    break
            if changed:
                break
    return boxes


# ---------------------------------------------------------------- 段階3 OCR
def is_cjk(c):
    return unicodedata.east_asian_width(c) in ("W", "F")


def ocr(path, box=None, lang="jpn+eng", psm=3, scale=None):
    """行ごとに (x, y, w, h, 確信度, 文字) を返す。座標は元の画像の座標。"""
    if not shutil.which("tesseract"):
        raise RuntimeError("tesseract が見つからない")
    im = Image.open(path).convert("RGB")
    ox, oy = 0, 0
    if box:
        x, y, w, h = box
        im = im.crop((x, y, x + w, y + h))
        ox, oy = x, y
    if scale is None:
        scale = 2 if max(im.size) < 1600 else 1
    if scale != 1:
        im = im.resize((im.size[0] * scale, im.size[1] * scale), Image.LANCZOS)
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"vcheck-ocr-{os.getpid()}.png"
    im.convert("L").save(tmp)
    try:
        r = subprocess.run(["tesseract", str(tmp), "stdout", "-l", lang, "--psm", str(psm), "tsv"],
                           capture_output=True, text=True, timeout=300)
    finally:
        tmp.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    lines = {}
    for row in r.stdout.splitlines()[1:]:
        f = row.split("\t")
        if len(f) < 12 or f[0] != "5" or not f[11].strip():
            continue
        key = (int(f[2]), int(f[3]), int(f[4]))
        x, y, w, h, conf = (int(f[6]), int(f[7]), int(f[8]), int(f[9]), float(f[10]))
        lines.setdefault(key, []).append((x, y, w, h, conf, f[11]))
    out = []
    for words in lines.values():
        x0 = min(w[0] for w in words)
        y0 = min(w[1] for w in words)
        x1 = max(w[0] + w[2] for w in words)
        y1 = max(w[1] + w[3] for w in words)
        text = ""
        for _, _, _, _, _, t in words:
            # 日本語どうしの間に Tesseract が入れる空白を除く
            if text and not (is_cjk(text[-1]) or is_cjk(t[0])):
                text += " "
            text += t
        conf = sum(w[4] for w in words) / len(words)
        out.append((ox + x0 // scale, oy + y0 // scale, (x1 - x0) // scale, (y1 - y0) // scale, round(conf), text))
    out.sort(key=lambda r: (r[1], r[0]))
    return out


# ---------------------------------------------------------------- 段階4 切り出し
def crop(path, box, out, pad=12, max_long=768):
    im = Image.open(path).convert("RGB")
    x, y, w, h = box
    W, H = im.size
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
    c = im.crop((x0, y0, x1, y1))
    s = min(1.0, max_long / max(c.size))
    if s < 1.0:
        c = c.resize((max(1, int(c.size[0] * s)), max(1, int(c.size[1] * s))), Image.LANCZOS)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    c.save(out)
    return {"path": str(out), "box": [x0, y0, x1 - x0, y1 - y0], "size": list(c.size), "tokens": image_tokens(*c.size)}


# ---------------------------------------------------------------- 照合
def norm(s):
    return "".join(unicodedata.normalize("NFKC", s).split())


def find_text(expect, text):
    """期待する文字が text にあるか。完全一致でなければ、同じ長さの窓での最大の一致率を返す。"""
    e, t = norm(expect), norm(text)
    if not e:
        return True, 1.0
    if e in t:
        return True, 1.0
    best = 0.0
    n = len(e)
    for i in range(0, max(1, len(t) - n + 1)):
        r = difflib.SequenceMatcher(None, e, t[i:i + n]).ratio()
        if r > best:
            best = r
    return best >= 0.8, round(best, 2)


# ---------------------------------------------------------------- run
def run_one(image, base=None, html=None, expects=(), crops_dir=None, use_ocr="auto",
            lang="jpn+eng", max_long=768, width=None, height=None, tier="high"):
    rep = {"target": str(image), "steps": [], "view": [], "verdict": None, "missing": []}
    with Image.open(image) as im:
        W, H = im.size
    rep["full_image_tokens"] = image_tokens(W, H, tier)
    text = None
    found = {}

    if html:
        t = dom_text(html, "text", width or W, height or H)
        text = t
        rep["dom_text"] = t
        rep["steps"].append({"level": 1, "name": "dom", "tokens": text_tokens(t), "lines": t.count("\n") + 1 if t else 0})

    regions, kind = None, None
    if base and Path(base).exists():
        regions, ratio, kind = diff_regions(image, base)
        rep["steps"].append({"level": 2, "name": "diff", "tokens": 0, "kind": kind,
                             "regions": regions, "changed_ratio": round(ratio, 5)})

    if text is not None and regions and kind == "diff":
        # 差の範囲を、重なる文字の塊の外枠まで広げる。読めない切れ端を見せないため
        boxes = []
        for l in text.splitlines():
            f = l.split(" ", 4)
            if len(f) == 5 and all(v.lstrip("-").isdigit() for v in f[:4]):
                boxes.append(([int(v) for v in f[:4]], f[4]))
        hit_text = []
        grown = []
        for r in regions:
            g = list(r)
            for b, t in boxes:
                if b[0] < r[0] + r[2] and r[0] < b[0] + b[2] and b[1] < r[1] + r[3] and r[1] < b[1] + b[3]:
                    g = merge_boxes([g, b])[0] if len(merge_boxes([g, b])) == 1 else [min(g[0], b[0]), min(g[1], b[1]),
                        max(g[0] + g[2], b[0] + b[2]) - min(g[0], b[0]), max(g[1] + g[3], b[1] + b[3]) - min(g[1], b[1])]
                    if t not in hit_text:
                        hit_text.append(t)
            grown.append(g)
        regions = merge_boxes(grown)
        rep["changed_text"] = hit_text

    need_ocr = use_ocr == "yes" or (use_ocr == "auto" and text is None and (expects or kind in ("diff", "size") or not base))
    if need_ocr:
        # 期待する文字は画面全体で探すため、全体を読む。期待がなければ、差のある部分だけ読む
        whole = bool(expects) or not (regions and kind == "diff")
        lines = ocr(image, None, lang) if whole else [l for b in regions for l in ocr(image, b, lang)]
        if not whole or kind == "diff":
            inside = lambda l: any(b[0] <= l[0] + l[2] / 2 <= b[0] + b[2] and b[1] <= l[1] + l[3] / 2 <= b[1] + b[3] for b in regions or [])
            rep["changed_text"] = [l[5] for l in lines if inside(l)]
        t = "\n".join(f"{x} {y} {w} {h} {c} {s}" for x, y, w, h, c, s in lines)
        text = t if text is None else text
        rep["steps"].append({"level": 3, "name": "ocr", "tokens": text_tokens(t), "lines": len(lines),
                             "scope": "whole" if whole else "regions"})
        rep["ocr_text"] = t

    for e in expects:
        ok, score = find_text(e, text or "")
        found[e] = score
        if not ok:
            rep["missing"].append(e)
    rep["expects"] = found

    # 段階4: 差のある部分だけを見せる。比較の相手がなく、期待する文字も確かめられないときは全体を縮めて見せる
    view_boxes = []
    if kind in ("diff", "size"):
        view_boxes = regions
    elif kind is None and not expects and text is None:
        view_boxes = [[0, 0, W, H]]
    if crops_dir and view_boxes:
        stem = Path(image).stem
        for i, b in enumerate(view_boxes, 1):
            rep["view"].append(crop(image, b, Path(crops_dir) / f"{stem}-{i}.png", max_long=max_long))
        rep["steps"].append({"level": 4, "name": "view", "tokens": sum(v["tokens"] for v in rep["view"]),
                             "images": len(rep["view"])})

    if rep["missing"]:
        rep["verdict"] = "missing-text"
    elif kind == "same" or kind == "noise":
        rep["verdict"] = "unchanged"
    elif rep["view"]:
        rep["verdict"] = "look"
    else:
        rep["verdict"] = "ok"
    return rep


def summarize(rep, show_text=False):
    out = [f"[{rep['verdict']}] {rep['target']}"]
    for s in rep["steps"]:
        extra = ""
        if s["name"] == "diff":
            extra = f" {s['kind']} {len(s['regions'])}か所 変化率{s['changed_ratio']}"
            if s["regions"]:
                extra += " " + " ".join(",".join(map(str, r)) for r in s["regions"][:6])
        elif s["name"] in ("dom", "ocr"):
            extra = f" {s['lines']}行" + (f" {s['scope']}" if "scope" in s else "")
        elif s["name"] == "view":
            extra = f" {s['images']}枚"
        out.append(f"  段階{s['level']} {s['name']}{extra}")
    for e, sc in rep.get("expects", {}).items():
        out.append(f"  {'ある' if e not in rep['missing'] else 'ない'} {sc} 「{e}」")
    if rep.get("changed_text"):
        out.append("  差の中の文字: " + " / ".join(rep["changed_text"][:8]))
    for v in rep["view"]:
        out.append(f"  見る {v['path']} 元の範囲{','.join(map(str, v['box']))}")
    if show_text:
        t = rep.get("dom_text") or rep.get("ocr_text")
        if t:
            out.append("  ---")
            out += ["  " + l for l in t.splitlines()]
    return "\n".join(out)


def pair(path_dir, stem, exts):
    if not path_dir:
        return None
    for ext in exts:
        p = Path(path_dir) / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def cmd_run(a):
    if a.url:
        # Web の画面: 撮った PNG を対象にし、同じ URL を構造として読む
        a.image = a.image or str(Path(a.crops or ".") / "_vcheck" / "shot.png")
        Path(a.image).parent.mkdir(parents=True, exist_ok=True)
        w, h = a.size.split("x")
        dom_text(a.url, "shot", w, h, a.image, a.full)
        a.html = a.url
    if not a.image:
        print("PNG か --url を指定する", file=sys.stderr)
        return 2
    imgs = sorted(Path(a.image).glob("*.png")) if Path(a.image).is_dir() else [Path(a.image)]
    crops_dir = a.crops or (Path(a.image) if Path(a.image).is_dir() else Path(a.image).parent) / "_vcheck"
    reports, printed = [], []
    many = len(imgs) > 1
    for img in imgs:
        base = pair(a.base, img.stem, [".png"]) if a.base and Path(a.base).is_dir() else a.base
        html = pair(a.html, img.stem, [".html", ".htm"]) if a.html and Path(a.html).is_dir() and not str(a.html).startswith("http") else a.html
        # 複数のときは、期待する文字を全体のどこかで探す。1枚ずつの欠けにはしない
        rep = run_one(img, base, html, [] if many else (a.expect or []), crops_dir, a.ocr, a.lang, a.max_long, tier=a.tier)
        reports.append(rep)
        if a.quiet and rep["verdict"] in ("unchanged", "ok"):
            continue
        printed.append(summarize(rep, a.show_text))
    if many and a.expect:
        for e in a.expect:
            hits = [Path(r["target"]).name for r in reports if find_text(e, r.get("dom_text") or r.get("ocr_text") or "")[0]]
            printed.append(f"{'ある' if hits else 'ない'} 「{e}」 " + " ".join(hits[:10]))
            if not hits:
                reports[0]["missing"].append(e)
                reports[0]["verdict"] = "missing-text"
    n_un = sum(r["verdict"] in ("unchanged", "ok") for r in reports)
    tail = f"計 {len(reports)}件: 変化なしか合格 {n_un}、見る {sum(r['verdict']=='look' for r in reports)}、文字の欠け {sum(r['verdict']=='missing-text' for r in reports)}"
    printed.append(tail)
    body = "\n".join(printed)
    print(body)
    out_tokens = text_tokens(body)
    view_tokens = sum(v["tokens"] for r in reports for v in r["view"])
    full = sum(r["full_image_tokens"] for r in reports)
    rec = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "label": a.label or "", "targets": len(reports), "full_image_tokens": full,
           "report_tokens": out_tokens, "view_tokens": view_tokens, "ladder_tokens": out_tokens + view_tokens,
           "verdicts": {v: sum(r["verdict"] == v for r in reports) for v in ("unchanged", "ok", "look", "missing-text")},
           "levels": sorted({s["level"] for r in reports for s in r["steps"]})}
    rec["saved_ratio"] = round(1 - rec["ladder_tokens"] / full, 3) if full else None
    if a.log:
        Path(a.log).parent.mkdir(parents=True, exist_ok=True)
        with open(a.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"トークン(見積もり): この方法 {rec['ladder_tokens']}(要約 {out_tokens} + 画像 {view_tokens})、全画像を見る場合 {full}")
    return 1 if any(r["verdict"] in ("look", "missing-text") for r in reports) else 0


def cmd_report(a):
    rows = [json.loads(l) for l in open(a.log, encoding="utf-8") if l.strip()]
    if not rows:
        print("記録なし")
        return 0
    lad = sum(r["ladder_tokens"] for r in rows)
    full = sum(r["full_image_tokens"] for r in rows)
    for r in rows:
        print(f"{r['time']} {r['label'] or '-'} 対象{r['targets']} この方法{r['ladder_tokens']} 全画像{r['full_image_tokens']} 節約{r['saved_ratio']}")
    print(f"合計 {len(rows)}回: この方法 {lad}、全画像 {full}、節約 {round(1 - lad / full, 3) if full else '-'}")
    return 0


# ---------------------------------------------------------------- selftest
def cmd_selftest(_a):
    from PIL import ImageDraw, ImageFont
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="vcheck-selftest-"))
    font = None
    for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            font = ImageFont.truetype(p, 40)
            break
    font = font or ImageFont.load_default()
    def draw(path, words):
        im = Image.new("RGB", (1280, 720), "white")
        g = ImageDraw.Draw(im)
        for i, w in enumerate(words):
            g.text((80, 80 + i * 120), w, fill="black", font=font)
        im.save(path)
    draw(d / "a.png", ["Monthly report", "Total 1,234"])
    draw(d / "b.png", ["Monthly report", "Total 1,234"])
    draw(d / "c.png", ["Monthly report", "Total 9,876"])
    fails = []
    def check(name, cond):
        print(("ok   " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)
    r, _, k = diff_regions(d / "b.png", d / "a.png")
    check("同じ画像は差なし", k == "same" and not r)
    r, _, k = diff_regions(d / "c.png", d / "a.png")
    check("1か所の差を1つの範囲で返す", k == "diff" and len(r) == 1 and r[0][1] > 150)
    check("画像のトークンの式 1280x720=1196", image_tokens(1280, 720) == 46 * 26)
    check("上限を超える画像は縮める", image_tokens(4000, 3000) <= 4784)
    v = crop(d / "c.png", r[0], d / "crop.png", max_long=400)
    check("切り出しは全体より安い", v["tokens"] < image_tokens(1280, 720) / 4)
    check("照合: 空白と全角半角を無視", find_text("Total 1,234", "Ｔｏｔａｌ1,234")[0])
    check("照合: 違う数字は不一致", not find_text("Total 1,234", "Total 9,876 Monthly")[0])
    if shutil.which("tesseract"):
        t = " ".join(l[5] for l in ocr(d / "c.png", lang="eng"))
        check("OCR で英字を読める", find_text("Monthly report", t)[0] and "9,876" in t.replace(" ", ""))
        rep = run_one(d / "c.png", d / "a.png", None, ["Monthly report"], d / "crops")
        check("run: 期待は全体で探し、差の部分だけ切り出す", rep["verdict"] == "look" and len(rep["view"]) == 1 and rep.get("changed_text"))
        rep = run_one(d / "c.png", d / "a.png", None, ["Weekly summary"], d / "crops")
        check("run: ない文字を欠けとして返す", rep["verdict"] == "missing-text")
        rep = run_one(d / "b.png", d / "a.png", None, [], d / "crops")
        check("run: 差がなければ止まる", rep["verdict"] == "unchanged" and not rep["view"])
    else:
        print("skip OCR(tesseract がない)")
    if shutil.which("node"):
        page = d / "ui.html"
        page.write_text('<!doctype html><meta charset="utf-8"><body><h1>Expense</h1><input value="1200"><button>Submit</button></body>', encoding="utf-8")
        try:
            t = dom_text(page, "shot", 400, 200, d / "ui.png")
            check("shot: 撮影と、入力欄の値を含む文字", (d / "ui.png").exists() and "[input] 1200" in t and "Submit" in t)
            a = dom_text(page, "aria", 400, 200)
            check("dom --mode aria: ボタンの役割", 'button "Submit"' in a)
        except RuntimeError as e:
            print(f"skip shot(Playwright が使えない: {e})")
    else:
        print("skip shot(node がない)")
    shutil.rmtree(d, ignore_errors=True)
    print(f"{'合格' if not fails else '不合格 ' + str(len(fails)) + '件'}")
    return 1 if fails else 0


def main():
    p = argparse.ArgumentParser(description="目視の確認を安い方法から順に試す")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="段階1〜4を順に試す")
    r.add_argument("image", nargs="?", help="確かめる PNG か、PNG のディレクトリ(--url のときは撮った画像の置き場)")
    r.add_argument("--url", help="Web の画面の URL か HTML。撮ってから確かめる")
    r.add_argument("--size", default="1280x720", help="--url の画面の大きさ")
    r.add_argument("--full", action="store_true", help="--url でページ全体を撮る")
    r.add_argument("--base", help="前回の正しい PNG か、そのディレクトリ(同じ名前で対にする)")
    r.add_argument("--html", help="同じ画面の HTML か URL か、HTML のディレクトリ")
    r.add_argument("--expect", action="append", help="画面にあるはずの文字(何度でも)")
    r.add_argument("--ocr", choices=["auto", "yes", "no"], default="auto")
    r.add_argument("--lang", default="jpn+eng")
    r.add_argument("--crops", help="切り出しの画像の置き場(既定は対象の隣の _vcheck/)")
    r.add_argument("--max-long", type=int, default=768, help="切り出しの長辺の上限 px")
    r.add_argument("--tier", choices=list(TIERS), default="high")
    r.add_argument("--log", help="記録を足す JSONL")
    r.add_argument("--label", help="記録に付ける名前")
    r.add_argument("--quiet", action="store_true", help="変化なしと合格は表示しない")
    r.add_argument("--show-text", action="store_true", help="読んだ文字も表示する")
    r.set_defaults(fn=cmd_run)

    s = sub.add_parser("shot", help="Web の画面を PNG に撮る")
    s.add_argument("url")
    s.add_argument("--out", required=True)
    s.add_argument("--size", default="1280x720")
    s.add_argument("--full", action="store_true")
    s.add_argument("--print-text", action="store_true", help="画面の文字も出す")
    def _shot(a):
        t = dom_text(a.url, "shot", *a.size.split("x"), a.out, a.full)
        print(t if a.print_text else a.out)
        return 0
    s.set_defaults(fn=_shot)

    s = sub.add_parser("dom", help="段階1: 画面の文字を位置つきで読む")
    s.add_argument("target")
    s.add_argument("--mode", choices=["text", "aria"], default="text")
    s.add_argument("--size", default="1280x720")
    s.set_defaults(fn=lambda a: print(dom_text(a.target, a.mode, *a.size.split("x"))) or 0)

    s = sub.add_parser("diff", help="段階2: 前回の画像との差")
    s.add_argument("new")
    s.add_argument("base")
    s.add_argument("--threshold", type=int, default=24)
    def _diff(a):
        regions, ratio, kind = diff_regions(a.new, a.base, a.threshold)
        print(json.dumps({"kind": kind, "changed_ratio": round(ratio, 5), "regions": regions}))
        return 0 if kind in ("same", "noise") else 1
    s.set_defaults(fn=_diff)

    s = sub.add_parser("ocr", help="段階3: 画像を文字に起こす")
    s.add_argument("image")
    s.add_argument("--box", help="x,y,w,h")
    s.add_argument("--lang", default="jpn+eng")
    s.add_argument("--psm", type=int, default=3)
    def _ocr(a):
        box = [int(v) for v in a.box.split(",")] if a.box else None
        for x, y, w, h, c, t in ocr(a.image, box, a.lang, a.psm):
            print(x, y, w, h, c, t)
        return 0
    s.set_defaults(fn=_ocr)

    s = sub.add_parser("crop", help="段階4: 切り出して縮める")
    s.add_argument("image")
    s.add_argument("--box", required=True, help="x,y,w,h")
    s.add_argument("--out", required=True)
    s.add_argument("--max-long", type=int, default=768)
    s.add_argument("--pad", type=int, default=12)
    s.set_defaults(fn=lambda a: print(json.dumps(crop(a.image, [int(v) for v in a.box.split(",")], a.out, a.pad, a.max_long))) or 0)

    s = sub.add_parser("tokens", help="トークン数の見積もり")
    s.add_argument("files", nargs="+")
    s.add_argument("--tier", choices=list(TIERS), default="high")
    def _tok(a):
        for f in a.files:
            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
                print(file_image_tokens(f, a.tier), f)
            else:
                print(text_tokens(Path(f).read_text(encoding="utf-8", errors="replace")), f)
        return 0
    s.set_defaults(fn=_tok)

    s = sub.add_parser("report", help="記録の集計")
    s.add_argument("log")
    s.set_defaults(fn=cmd_report)

    s = sub.add_parser("selftest", help="自己確認")
    s.set_defaults(fn=cmd_selftest)

    a = p.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
