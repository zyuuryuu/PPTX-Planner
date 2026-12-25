#!/usr/bin/env python3
"""文だけの原稿から、PowerPoint の資料を仕上げる。原稿を渡し、仕上げのコードを組み立て、画像にする。
決まりは docs/stages/07-slide-spec.md の「4. 仕上げる」。AI は使わない。コードは、仕上げのセッションが書く。

使い方:
  python3 tools/finish.py brief <資料のディレクトリ> --chapter ch1 [--chapter ch2 ...] [--front]    仕上げの原稿を書く
  python3 tools/finish.py brief <資料のディレクトリ> --changed                                      原稿が変わったスライドだけの、仕上げの原稿を書く
  python3 tools/finish.py build <資料のディレクトリ>                                                finish/ のコードから build/deck.pptx を作る
  python3 tools/finish.py view  <資料のディレクトリ> [--chapter ch1 ...] [--front]                   build/deck.pptx を画像にする
  python3 tools/finish.py text  <資料のディレクトリ> [--notes]                                      build/deck.pptx の文字を抜き出す
  python3 tools/finish.py seal  <資料のディレクトリ>                                                finish/layout.txt の、印のない行に、見出しの並びの印を付ける

brief   work/finish/<名前>.md に、スライドごとの文を書く。--front は、どの章にも入らないスライド(表紙、要約、目次、付録の扉、出典の一覧など)。
        表紙と要約は、資料のディレクトリに front.yaml(title と、label と text を並べた lines)がある資料だけに置く。
        章扉と章のまとめは、その章の原稿に入る。
build   finish/ のコードを読み、スライドを、ストーリーラインの順に1枚ずつ作る。ノートはこの道具が書く。
        作ったスライドのIDと原稿の版を build/finish.json に残す。資料の中には、内部のIDを書かない。
view    build/finish/ に、1枚ごとの画像と、6枚ずつ並べた画像を書く。LibreOffice(soffice)と pdftoppm が要る。
text    build/deck.txt に、画面に出る文字を順に書く。読み手の役が読む。--notes を付けると、ノートも書く。

finish/ の約束:
  layout.txt    組み立ての一覧。1行が1枚で、「スライドのID @印 組み立て」と書く。組み立ては tools/finish_kit/ の部品で書き、
                部品の説明は blocks.py と figures.py の先頭にある。文は原稿から番号で取るため、文だけの直しでは書き換えない。
                印は、中身の見出しの並びから作る。並びが変わると、番号がずれるため、build が止める。組み立てを直し、印を消して seal を行う。
                この一覧がある資料では、章扉、まとめ、表紙、目次などを書かなければ、finish_kit/pages.py の決まった組み立てで作る。
  figs.py       この資料だけの図。figures.py の K を継いだクラス K を持つ。なければ書かない。
  parts.py      色、字体、寸法、題や脚注の枠を変えるときだけ書く。なければ tools/finish_kit/parts.py を使う。start() が、空のプレゼンテーションを返す。
  <名前>.py     SLIDES = {"ch1-s1": ("原稿の版", 関数)}。関数は (prs, d) を受け取り、スライドをちょうど1枚足す。
                d は、そのスライドの原稿である。題、要点、脚注は d から取り、書き写さない。
"""
import argparse
import functools
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
import received  # noqa: E402

CODE, PARTS = "finish", "parts.py"
KIT = HERE / "finish_kit"
KIT_MODULES = ("blocks", "figures", "pages")
LAYOUT, FIGS = "layout.txt", "figs.py"
AUTO = "auto"          # 原稿の版でなく、見出しの並びの印で確かめるスライドの、コードの側の版
PPTX, MANIFEST = "deck.pptx", "finish.json"
FRONT = "front"
FRONT_YAML = "front.yaml"

RULES = """# 仕上げの原稿

この原稿から、発表用のスライドを作る。見た目、図、配置は、文の中身と「関係」を見て決める。文は、次の決まりを守る。

1. 「要点」と「題」は、一字も変えずに、画面に載せる。まとめと目次の文も、変えない。
2. 「中身」の文は、短くしたり、図や表にしたりしてよい。数値、単位、「以上」「約」「場合がある」「原則として」「〜に限り」は変えず、落とさない。
3. 「語」に挙げた語は、別の語に言い換えない。
4. 原稿にない事実、数値、理由、例を足さない。
5. 「脚注」は、スライドの下に小さく、変えずに載せる。
6. 1件を1枚にする。分けたり、まとめたりしない。
7. 文字は、画像にせず、編集できる文字のまま置く。
8. 「関係」は、図や配置を選ぶ手がかりにする。この語は画面に載せない。中身にない関係を、矢印や囲みで示さない。
9. ノートは書かない。道具が書く。
"""


def rev_of(entry):
    keys = ("title", "point", "label", "lines", "body", "relation", "foot")
    return hashlib.sha1(json.dumps({k: entry.get(k) for k in keys}, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:8]


def opening(root, deck):
    """表紙と要約。資料のディレクトリに front.yaml がある資料だけに置く。要約の文は、主張の骨子の summary と、章の要点を写す。"""
    path = root / FRONT_YAML
    if not path.is_file():
        return []
    doc = C.yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not doc.get("title"):
        raise SystemExit(f"{path} に、資料の題(title)がない")
    rows = [{"id": "cover", "kind": "表紙", "title": doc["title"], "lines": [[x.get("label") or "", x["text"]] for x in doc.get("lines") or []]}]
    claims = C.yaml.safe_load((root / "02-claims.yaml").read_text(encoding="utf-8")) or {}
    if claims.get("summary"):
        rows.append({"id": "summary", "kind": "要約", "title": "要約", "point": claims["summary"],
                     "lines": [[f"第{i}章 {c.get('title')}", c.get("point")] for i, c in enumerate(deck.chapters, 1)]})
    for n, e in enumerate(rows, 1):
        e.update(no=n, chapter=None, source=None)
    return rows


def seal(e, src=None):
    """決まった項目をそろえ、原稿の版を付ける。"""
    for k in ("label", "point", "relation", "foot", "notes"):
        e[k] = e.get(k) or ""
    said = {x for pair in e["lines"] or [] for x in pair}                          # 説明の文(text)は、lines に入らない
    e["lines"] = [*(e["lines"] or []), *[["", x] for x in (src or {}).get("body", []) if x not in said]]
    e["body"] = [x for pair in e["lines"] for x in pair if x]
    e["rev"] = rev_of(e)
    return e


def entries(root):
    """作るスライドの並び。1件は、仕上げに渡す文と、その版(rev)。照合に使う中身は source に持つ。"""
    import render as R
    root = Path(root)
    deck = R.Deck(root, "full")
    source = {s["id"]: s for s in received.base_of(root, deck=deck)["slides"]}
    out = [seal(e) for e in opening(root, deck)]
    deck.first_page = len(out) + 1
    order = R.deck_order(deck)
    for n, it in enumerate(order, deck.first_page):
        deck.page_of[it["id"]] = n
    for n, it in enumerate(order, deck.first_page):
        sid, src = it["id"], source.get(it["id"])
        e = {"id": sid, "no": n, "kind": it["kind"], "chapter": it["chapter"], "source": src}
        frag, ctx = it["fn"](n)
        p = frag.parts
        if it["kind"] in ("本編", "付録"):
            if src is None:
                continue                                          # まだ原稿がない
            foot = list(p["foot"]) + ([("出どころ", R.PROVENANCE[p["mark"]][1])] if p["mark"] else [])
            quals = [q for q in src["qualifiers"] if received.norm(q) not in received.norm(src["point"])]
            notes = ([src["notes"]] if src["notes"] else []) + (["限定: " + "、".join(quals)] if quals and deck.ann_q == "notes" else [])
            e.update(title=src["title"], point=src["point"], lines=src["lines"], relation=src["relation"], foot=R.foot_text(foot), notes="\n".join(notes))
        elif it["kind"] == "章扉":
            i = next(i for i, c in enumerate(deck.chapters, 1) if c["id"] == it["chapter"])
            ch = deck.chapters[i - 1]
            e.update(label=f"第{i}章", title=ch.get("title"), lines=[["この章で分かること", ch.get("question")]])
        elif it["kind"] == "目次":
            e.update(title="目次", lines=[[f"{i} {ch.get('title')}", f"{i}.{j} {s.get('title')}"] for i, ch in enumerate(deck.chapters, 1)
                                          for j, s in enumerate(C.dicts(ch.get("sections")), 1)])
            e["lines"] += [["", x] for x, on in (("付録", any(s.get("chapter") == "appendix" for s in deck.storyline)), ("出典の一覧", True)) if on]
        elif it["kind"] == "出どころの印の説明":
            e.update(title="出どころの印", lines=[[mark, mean] for mark, mean in R.PROVENANCE.values()])
        elif it["kind"] == "付録の扉":
            e.update(title="付録", lines=[])
        else:                                                     # まとめと、出典の一覧
            e.update(label=p["kicker"], title=p["title"], point=p["point"], lines=[["", x] for x in ctx.items], foot=R.foot_text(p["foot"]), notes=ctx.notes)
        out.append(seal(e, src))
    return out


def picked(rows, chapters, front):
    return [e for e in rows if e["chapter"] in chapters or (front and e["chapter"] is None)]


def brief_md(root, rows):
    base = received.base_of(root)
    out = [RULES, "語: " + "、".join(t["term"] for t in base["terms"] if t["term"]), ""]
    for e in rows:
        out += [f"## {e['id']}({e['kind']})", "", f"- 版: {e['rev']}"]
        out += [f"- {name}: {e[k]}" for k, name in (("label", "札"), ("title", "題"), ("point", "要点"), ("relation", "関係")) if e[k]]
        seen = None
        for label, text in e["lines"]:
            if label and label != seen:
                out.append(f"- 中身の見出し: {label}")
            out.append(f"  - {text}" if label else f"- 中身: {text}")
            seen = label
        out += ([f"- 脚注: {e['foot']}"] if e["foot"] else []) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------- 仕上げのコード

def load_code(root, rows=None):
    """finish/ のコードを読む。(parts のモジュール, {スライドのID: (版, 関数, ファイル名)}, コードの要約値) を返す。"""
    base = Path(root).resolve() / CODE
    if not (base / PARTS).is_file() and not (base / LAYOUT).is_file():
        raise SystemExit(f"{base / LAYOUT} がない。最初の章の仕上げで、組み立ての一覧を書く")
    files = [base / PARTS if (base / PARTS).is_file() else KIT / PARTS] + sorted(p for p in base.glob("*.py") if p.name not in (PARTS, FIGS))
    slides, parts = {}, None
    paths = [str(base), str(KIT)]
    for name in (*KIT_MODULES, Path(FIGS).stem, "parts"):          # 前に読んだ別の資料の部品を、使い回さない
        sys.modules.pop(name, None)
    sys.path[:0] = paths
    was, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        for path in files:
            name = "parts" if path.name == PARTS else f"finish_{re.sub(r'[^0-9A-Za-z]', '_', path.stem)}"
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            if parts is None:
                parts = module
                continue
            for sid, (rev, fn) in getattr(module, "SLIDES", {}).items():
                if sid in slides:
                    raise SystemExit(f"{sid} が、{slides[sid][2]} と {path.name} の両方にある")
                slides[sid] = (rev, fn, path.name)
        if (base / LAYOUT).is_file():
            rows = rows or entries(root)
            for sid, (mark, fn) in layout_code(base, rows).items():
                if sid in slides:
                    raise SystemExit(f"{sid} が、{slides[sid][2]} と {LAYOUT} の両方にある")
                slides[sid] = (AUTO, fn, LAYOUT)
            pages = importlib.import_module("pages")
            for e in rows:
                fn = pages.default(e["kind"])
                if fn and e["id"] not in slides:
                    slides[e["id"]] = (AUTO, fn, "tools/finish_kit/pages.py")
    finally:
        for x in paths:
            sys.path.remove(x)
        sys.dont_write_bytecode = was
    return parts, slides, code_hash(root)


LINE = re.compile(r"(\S+)(?:\s+@(\w+))?\s+(\S.*)")


def layout_rows(path):
    """組み立ての一覧を読む。[(行の番号, スライドのID, 印か None, 組み立て)]。"""
    out = []
    for n, x in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if not x.strip() or x.startswith("#"):
            continue
        m = LINE.fullmatch(x.strip())
        if not m:
            raise SystemExit(f"{path} の {n + 1}行目を読めない: {x[:60]}")
        out.append((n, *m.groups()))
    twice = sorted({r[1] for r in out if sum(q[1] == r[1] for q in out) > 1})
    if twice:
        raise SystemExit(f"{path} に、同じスライドが2回ある: {'、'.join(twice)}")
    return out


def shape_of(entry):
    """中身のまとまりの印。文や見出しの言い換えでは変わらず、件数と、同じ見出しを持つ範囲が変わると変わる。"""
    heads = [x[0] for x in entry["lines"]]
    return hashlib.sha1(json.dumps([heads.index(h) if h else -1 for h in heads]).encode("utf-8")).hexdigest()[:6]


def layout_code(base, entries_):
    """組み立ての一覧を、スライドのIDから (印, 関数) への対応にする。"""
    figs = importlib.import_module(Path(FIGS).stem if (base / FIGS).is_file() else "figures")
    rows, now, wrong = layout_rows(base / LAYOUT), {e["id"]: e for e in entries_}, []
    for n, sid, mark, _ in rows:
        if sid not in now:
            wrong.append(f"{sid}: 原稿にない")
        elif mark is None:
            wrong.append(f"{sid}: 印がない。組み立てを確かめてから finish.py seal を行う")
        elif mark != shape_of(now[sid]):
            wrong.append(f"{sid}: 中身の件数かまとまりが変わった。番号を直し、印を消して finish.py seal を行う")
    if wrong:
        raise SystemExit(f"{base / LAYOUT} が、今の原稿と合わない\n  " + "\n  ".join(wrong))

    def slide(code):
        steps = [compile(x.strip(), LAYOUT, "eval") for x in code.split(" ;; ")]

        def fn(prs, d):
            k = figs.K(prs, d)
            for x in steps:
                eval(x, {**vars(figs), "k": k})          # 仕上げのコードと同じく、この資料の作り手が書いたものだけを読む
        return fn
    return {sid: (mark, slide(code)) for _, sid, mark, code in rows}


def seal_layout(root):
    """印のない行に、今の原稿の印を付ける。付けたIDを返す。"""
    path = Path(root) / CODE / LAYOUT
    if not path.is_file():
        raise SystemExit(f"{path} がない")
    text, now, done = path.read_text(encoding="utf-8").splitlines(), {e["id"]: e for e in entries(root)}, []
    for n, sid, mark, code in layout_rows(path):
        if mark is None:
            if sid not in now:
                raise SystemExit(f"{sid} が、原稿にない")
            text[n] = f"{sid} @{shape_of(now[sid])} {code}"
            done.append(sid)
    path.write_text("\n".join(text) + "\n", encoding="utf-8")
    return done


def code_hash(root):
    h, base = hashlib.sha1(), Path(root) / CODE
    kit = sorted(KIT.glob("*.py")) if (base / LAYOUT).is_file() or not (base / PARTS).is_file() else []
    for p in kit + sorted([*base.glob("*.py"), *base.glob(LAYOUT)]):
        h.update(p.name.encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def build(root, out=None, only=None):
    """build/deck.pptx を書く。(作ったID, まだないID) を返す。only は、作るスライドのIDを限る。"""
    root = Path(root)
    rows, out = entries(root), Path(out) if out else root / "build"
    parts, code, digest = load_code(root, rows)
    unknown = sorted(set(code) - {e["id"] for e in rows})
    if unknown:
        raise SystemExit(f"原稿にないスライドがコードにある: {'、'.join(unknown)}")
    prs, done = parts.start(), []
    if len(prs.slides):
        raise SystemExit(f"{PARTS} の start() が、空でないプレゼンテーションを返した")
    for e in rows:
        if e["id"] not in code or (only and e["id"] not in only):
            continue
        rev, fn, name = code[e["id"]]
        before, given = len(prs.slides), {**{k: v for k, v in e.items() if k != "source"}, "dir": str(root)}
        try:
            fn(prs, given)
        except Exception as error:
            raise SystemExit(f"{name} の {e['id']} を作れない: {type(error).__name__}: {error}") from error
        if len(prs.slides) != before + 1:
            raise SystemExit(f"{name} の {e['id']} が、スライドを {len(prs.slides) - before}枚足した。1枚にする")
        slide = prs.slides[before]
        if e["notes"] or slide.has_notes_slide:
            slide.notes_slide.notes_text_frame.text = e["notes"]
        problems = list(given.get("problems") or [])
        items = given.get("items")                              # tools/finish_kit の部品で組んだスライドは、使った中身の番号が分かる
        if items is not None:
            lost = [i for i in range(len(items)) if i not in items.used]
            problems += [f"原稿の中身 {i}番「{e['lines'][i][1][:30]}」を使っていない" for i in lost]
        done.append({"id": e["id"], "rev": e["rev"] if rev == AUTO else rev, **({"problems": problems} if problems else {})})
    out.mkdir(parents=True, exist_ok=True)
    prs.save(out / PPTX)
    (out / MANIFEST).write_text(json.dumps({"code": digest, "pptx": hashlib.sha1((out / PPTX).read_bytes()).hexdigest(), "slides": done},
                                           ensure_ascii=False, indent=1), encoding="utf-8")
    ids = [x["id"] for x in done]
    return ids, [e["id"] for e in rows if e["id"] not in ids]


# ---------------------------------------------------------------- 照合

def figure_labels(root):
    """図の札として、原稿の外で使ってよい短い語。資料の表現規約の figure_labels に、1つずつ書いて認めたものだけ。文字のまま一致する行だけを、照合から外す。"""
    path = Path(root) / "style.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    return {received.norm(str(x)) for x in (doc or {}).get("figure_labels") or []}


def compare(root, build_dir=None):
    """仕上がった資料と、今の原稿を比べる。({スライドのID: [(止める か 警告, 種類, 理由)]}, 比べられない理由) を返す。"""
    out = Path(build_dir) if build_dir else Path(root) / "build"
    paths = [out / PPTX, out / MANIFEST]
    stamp = tuple(p.stat().st_mtime_ns if p.is_file() else None for p in paths)
    if None in stamp:
        return {}, "仕上がった資料がない。python3 tools/finish.py build <資料のディレクトリ> で作る"
    return _compare(str(root), str(out), stamp)


@functools.lru_cache(maxsize=4)
def _compare(root, out, stamp):
    out = Path(out)
    doc = json.loads((out / MANIFEST).read_text(encoding="utf-8"))
    if doc.get("pptx") != hashlib.sha1((out / PPTX).read_bytes()).hexdigest():
        return {}, "仕上がった資料が、道具が書いた後に変わっている。直しは finish/ のコードに書き、作り直す"
    if doc.get("code") != code_hash(root):
        return {}, "仕上げのコードが、資料を作った後に変わっている。作り直す"
    deck, now = received.read_pptx(out / PPTX), {e["id"]: e for e in entries(root)}
    ids, found = [x["id"] for x in doc["slides"]], {}
    for x, s in zip(doc["slides"], deck):
        e, rows = now.get(x["id"]), []
        found[x["id"]] = rows
        if e is None:
            rows.append(("止める", "余分", "原稿にないスライドである"))
            continue
        if x["rev"] != e["rev"]:
            rows.append(("止める", "古い", f"原稿の版が {e['rev']} に変わった(コードは {x['rev']})。作り直す"))
        rows += [("止める", "組み立て", p) for p in x.get("problems") or []]
        shown = received.norm("\n".join([s["title"], *s["lines"]]))
        fixed = [("題", e["title"]), ("要点", e["point"]), ("脚注", e["foot"])]
        fixed += [("文", t) for t in ([e["label"], *e["body"]] if e["source"] is None else [])]
        rows += [("止める", f"{name}の書き換え", f"「{t}」が、文字のままない") for name, t in fixed if t and received.norm(t) not in shown]
    # 本編と付録は、中身の文も照合する。スライドと原稿の対応は分かっているため、番号の札として渡す。
    # 脚注は、上で文字のまま照合したため、画面の文から除き、限定と出典があることだけをノートの側で見せる
    base = received.base_of(root)
    base["slides"] = [s for s in base["slides"] if s["id"] in found]
    base["frame"] = [*base["frame"], *[e["foot"] for e in now.values() if e["foot"]]]      # 脚注は、上で文字のまま照合した
    marks = figure_labels(root)
    mine = [(i, {**s, "lines": [x for x in s["lines"] if received.norm(x) != received.norm(now[i]["foot"]) and received.norm(x) not in marks]})
            for i, s in zip(ids, deck) if now.get(i) and now[i]["source"]]
    if mine:
        for a in received.check(base, [{**s, "notes": f"[{i}]\n{s['notes']}\n{now[i]['foot']}"} for i, s in mine]):
            sid = mine[a["slide"] - 1][0] if a["slide"] else a["source"]
            if a["kind"] != "要点の抜け" or not any(kind == "要点の書き換え" for _, kind, _ in found[sid]):
                found[sid].append((a["level"], a["kind"], a["why"]))
    return found, None


def version(root, build_dir=None):
    """仕上がった資料の版。原稿と仕上げのコードが同じなら、作り直しても変わらない。まだなければ None。"""
    path = (Path(build_dir) if build_dir else Path(root) / "build") / MANIFEST
    if not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    return hashlib.sha1(json.dumps([doc["code"], [[x["id"], x["rev"]] for x in doc["slides"]]]).encode("utf-8")).hexdigest()[:8]


def built(root, build_dir=None):
    """仕上がった資料のスライドを、役割ごとの文にする。(スライドの並び, 読めない理由)。1枚は {id, kind, chapter, parts: [(役割, 文)]}。"""
    _, problem = compare(root, build_dir)
    if problem:
        return [], problem
    out = Path(build_dir) if build_dir else Path(root) / "build"
    now, slides = {e["id"]: e for e in entries(root)}, []
    for x, s in zip(json.loads((out / MANIFEST).read_text(encoding="utf-8"))["slides"], received.read_pptx(out / PPTX)):
        e = now.get(x["id"]) or {}
        roles = {received.norm(e.get(k)): role for k, role in (("foot", "footnote"), ("point", "point"), ("title", "title")) if e.get(k)}
        slides.append({"id": x["id"], "kind": e.get("kind"), "chapter": e.get("chapter"),
                       "parts": [("title", s["title"]), *[(roles.get(received.norm(t), "body"), t) for t in s["lines"]]]})
    return slides, None


# ---------------------------------------------------------------- 画像

FONTS = """<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include>
<match target="pattern"><test name="family"><string>Yu Gothic</string></test><edit name="family" mode="assign" binding="strong"><string>IPAGothic</string></edit></match></fontconfig>
"""


def shoot(out, dpi=60):
    """out にある deck.pptx を、1枚ごとの画像にする。画像の並びを返す。"""
    import os
    missing = [x for x in ("soffice", "pdftoppm") if not shutil.which(x)]
    if missing:
        raise SystemExit(f"画像にできない: {'、'.join(missing)} がない")
    dest = Path(out) / "finish"
    if not (out / PPTX).is_file():
        raise SystemExit(f"{out / PPTX} がない。先に build を行う")
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    (dest / "fonts.conf").write_text(FONTS, encoding="utf-8")
    env = {**os.environ, "FONTCONFIG_FILE": str((dest / "fonts.conf").resolve())}
    p = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(dest), str(out / PPTX)], capture_output=True, text=True, env=env)
    pdf = dest / "deck.pdf"
    if not pdf.is_file():
        raise SystemExit("画像にできない: LibreOffice での変換に失敗した\n" + p.stderr[-1000:])
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(pdf), str(dest / "p")], check=True)
    return sorted(dest.glob("p-*.png"))


def built_problems(out):
    """build が見つけた、組み立ての問題。"""
    return [f"{x['id']}: {p}" for x in json.loads((Path(out) / MANIFEST).read_text(encoding="utf-8"))["slides"] for p in x.get("problems") or []]


def view(root, chapters, front):
    from PIL import Image
    out = Path(root) / "build"
    dest, pages = out / "finish", shoot(out)
    ids = [x["id"] for x in json.loads((out / MANIFEST).read_text(encoding="utf-8"))["slides"]]
    if len(pages) != len(ids):
        raise SystemExit(f"画像の数({len(pages)})が、スライドの数({len(ids)})と合わない。build からやり直す")
    want = {e["id"] for e in (picked(entries(root), chapters, front) if chapters or front else entries(root))}
    kept = []
    for sid, page in zip(ids, pages):
        if sid in want:
            kept.append(page.rename(dest / f"{sid}.png"))
        else:
            page.unlink()
    made = []
    for n, k in enumerate(range(0, len(kept), 6), 1):
        shots = [Image.open(x) for x in kept[k:k + 6]]
        w, h = shots[0].size
        sheet = Image.new("RGB", (2 * w + 10, (len(shots) + 1) // 2 * (h + 10) - 10), "black")
        for i, shot in enumerate(shots):
            sheet.paste(shot, (i % 2 * (w + 10), i // 2 * (h + 10)))
        made.append(dest / f"sheet-{n}.png")
        sheet.save(made[-1])
        print(f"{made[-1]}: 左から右、上から下に {'、'.join(x.stem for x in kept[k:k + 6])}")
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="文だけの原稿から、PowerPoint の資料を仕上げる")
    ap.add_argument("mode", choices=("brief", "build", "view", "text", "seal", "version"))
    ap.add_argument("deck")
    ap.add_argument("--chapter", action="append", default=[])
    ap.add_argument("--front", action="store_true", help="どの章にも入らないスライド")
    ap.add_argument("--changed", action="store_true", help="原稿が変わったスライドだけ")
    ap.add_argument("--notes", action="store_true", help="text で、ノートも抜き出す")
    a = ap.parse_args(argv)
    root = Path(a.deck)
    if not root.is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    if C.Deck(root).production != "manuscript":
        raise SystemExit("この資料は、文だけの原稿から仕上げる資料(style.yaml の production: manuscript)でない")
    if a.mode == "build":
        done, rest = build(root)
        print(f"{root / 'build' / PPTX} に {len(done)}枚を書いた。まだないスライド: {'、'.join(rest) or 'なし'}")
        return 0
    if a.mode == "version":
        print(version(root) or "まだ仕上がった資料がない")
        return 0
    if a.mode == "seal":
        print(f"印を付けた: {'、'.join(seal_layout(root)) or 'なし'}")
        return 0
    if a.mode == "text":
        lines = []
        for n, s in enumerate(received.read_pptx(root / "build" / PPTX), 1):
            lines += [f"--- {n}枚目", *([s["title"]] if s["title"] else []), *s["lines"]] + ([f"(ノート) {s['notes']}"] if a.notes and s["notes"] else [])
        (root / "build" / "deck.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{root / 'build' / 'deck.txt'} に書いた")
        return 0
    if a.mode == "view":
        view(root, a.chapter, a.front)
        return 0
    rows = entries(root)
    if a.changed:
        code = load_code(root, rows)[1]
        mine = [e for e in rows if e["id"] in code and code[e["id"]][0] not in (AUTO, e["rev"])]
        name = "changed"
        if not mine:
            print("原稿が変わったスライドはない")
            return 0
    else:
        if not (a.chapter or a.front):
            ap.error("--chapter、--front、--changed のどれかが要る")
        mine, name = picked(rows, a.chapter, a.front), "-".join(a.chapter + ([FRONT] if a.front else []))
        lost = [c for c in a.chapter if not any(e["chapter"] == c and e["source"] for e in mine)]
        if lost:
            raise SystemExit(f"原稿がない章がある: {'、'.join(lost)}")
    out = root / "work" / "finish" / f"{name}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(brief_md(root, mine), encoding="utf-8")
    print(f"{out} に {len(mine)}枚を書いた")
    if a.changed:
        for e in mine:
            print(f"直すコード: {CODE}/{code[e['id']][2]} の {e['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
