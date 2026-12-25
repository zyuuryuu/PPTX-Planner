"""章に入らないスライドと、章扉、まとめの、決まった組み立て。finish/layout.txt に書かないスライドに使う。

資料に合わせて変えるときは、finish/ に <名前>.py を作り、SLIDES に関数を書く。そちらが先に使われる。
"""
import parts
from blocks import paras, shut, units, wrap
from parts import *


def _at(sh, top, height):
    sh.left, sh.top, sh.width, sh.height = Inches(L), Inches(top), Inches(WIDTH), Inches(height)


def _drop_second(s):
    gone = list(s.placeholders)[1]._element
    gone.getparent().remove(gone)


def plain(prs, d):
    """題だけの枠。要点がないため、2つ目の枠を消す。"""
    s = parts._slide(prs, 1, d["title"], d["point"])
    if not d["point"]:
        sh = s.placeholders[0]
        _at(sh, .55, .7)
        for r in sh.text_frame.paragraphs[0].runs:
            r.font.size, r.font.color.theme_color = Pt(POINT), INK
        _drop_second(s)
    return s


def opening(prs, d):
    """表紙。資料の題と、読み手、前提などの行。"""
    s = parts._slide(prs, 0, "\v".join(wrap(d["title"], 40, WIDTH)), "")
    _drop_second(s)
    _at(s.placeholders[0], 1.0, 1.9)
    line(s, L, 3.35, R, 3.35, TEAL, 2.5)
    step = min(.6, 3.2 / max(1, len(d["lines"])))
    for i, (label, what) in enumerate(d["lines"]):
        y = 3.6 + i * step
        text(s, L, y, 1.6, step - .05, head(label), anchor=MID)
        text(s, L + 1.6, y, WIDTH - 1.6, step - .05, paras(what, 17 if step > .5 else 14, WIDTH - 1.6), anchor=MID)
    return s


def digest(prs, d):
    """要約。上に要約の文、下に章ごとの要点。"""
    size = next(z for z in (POINT, 22, 20, 18, 16) if len(wrap(d["point"], z, WIDTH)) < 3 or z == 16)
    first = wrap(d["point"], size, WIDTH)[0]
    s = page(prs, d, *([first + (" " if first + " " in d["point"] else "")] if first != d["point"] else []))
    for run in list(s.placeholders)[1].text_frame.paragraphs[0].runs:
        run.font.size = Pt(size)
    n = len(d["lines"])
    z = 16 if n < 6 else 14 if n < 9 else 12
    rows = [[P("\v".join(wrap(label, z + 1, 3.6)), z + 1, True, TEAL), paras(what, z, WIDTH - 4.1)] for label, what in d["lines"]]
    table(s, TOP, [3.9, WIDTH - 3.9], rows, [(BOTTOM - TOP) / n] * n, header=False)
    return s


def toc(prs, d):
    s = plain(prs, d)
    chapters, rest = {}, []
    for label, what in d["lines"]:
        chapters.setdefault(label, []).append(what) if label else rest.append(what)
    each, gap = (WIDTH - .4) / 2, .4
    names = list(chapters)
    half = (len(names) + 1) // 2
    for n, part in enumerate((names[:half], names[half:])):
        rows, size = [], []
        for label in part:
            packed = [""]
            for sec in chapters[label]:
                if packed[-1] and units(packed[-1] + "　" + sec) * 13 / 72 > each - .3:
                    packed.append("")
                packed[-1] += ("　" if packed[-1] else "") + sec
            rows.append([[P(label, 16, True, TEAL), P("\v".join(packed), 13, before=3)]])
            size.append(1.6 + len(packed))
        if rows:
            table(s, 1.4, [each], rows, [min(1.2, 4.9 * z / sum(size)) for z in size], x=L + n * (each + gap), header=False, first=False)
    text(s, L, 6.35, WIDTH, .4, P("　".join(rest), 16, True, TEAL), anchor=MID)
    return s


def listing(prs, d):
    """出典の一覧、出どころの印の説明、付録の扉。1件を1行に並べる。"""
    s = plain(prs, d)
    rows = [[paras((label + ": " if label else "") + what, 12, WIDTH - .3)] for label, what in d["lines"]]
    if rows:
        lines = [1.5 + r[0][0].text.count("\v") for r in rows]
        room = min(5.0, sum(lines) * .3)
        table(s, 1.35, [WIDTH], rows, [room * n / sum(lines) for n in lines], header=False, first=False)
    return s


def default(kind):
    """決まった組み立ての関数。本編と付録は、組み立てを書くため、None を返す。"""
    if kind in ("本編", "付録"):
        return None
    return {"表紙": opening, "要約": digest, "目次": toc, "章扉": cover, "節のまとめ": shut, "章のまとめ": shut}.get(kind, listing)
