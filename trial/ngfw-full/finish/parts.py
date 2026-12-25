"""資料に共通の部品。寸法はインチ、字の大きさはポイントで渡す。

スライドの組み立て:
  s = page(prs, d, "要点を改行する位置の直前の文")   題、要点、脚注、ページ番号まで置く。中身は TOP から BOTTOM、L から R に置く
  cover(prs, d) / summary(prs, d)                    章扉 / 章のまとめ

中身の部品(5つの型での使い分け):
  row_note(...)       左の見出しの列(LABEL)と右の文。前提の説明、注意。左の見出しの列は、table() の1列目とそろう
  table(...)          2案の対比、並列の列挙。編集できる表。1列目を行の見出しにし、共通の行で比べる
  box(...)            箱。kind で plain(灰) / main(青緑の薄い地) / strong(青緑) / warn(橙の薄い地) / line(枠だけ) を選ぶ
  arrow(...)          2点を結ぶ矢印。手順、前後の対比。elbow() は枝分かれ
  text(...)           枠のない文

文の書き方: 段落のリストで渡す。段落は、文字列か、P(文, 大きさ, 太さ, 色, ...)。文の中の「\\v」は段落の中の改行。
「（7.3 版）」のような版の注記は、自動で小さい灰色になる。
"""
import copy
import re
from dataclasses import dataclass

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor  # noqa: F401  ほかの章のコードから使う
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

FONT = "Yu Gothic"              # 游ゴシックの英語の名前。日本語版の PowerPoint でも、同じ字体になる

# ---- 色。テーマの色として持つため、PowerPoint の配色の変更で一度に変わる
INK, WHITE, GRAY, PALE = T.TEXT_1, T.BACKGROUND_1, T.TEXT_2, T.BACKGROUND_2
TEAL, ORANGE, TEAL_PALE, ORANGE_PALE, RULE = T.ACCENT_1, T.ACCENT_2, T.ACCENT_3, T.ACCENT_4, T.ACCENT_5
SCHEME = {"dk1": "16243D", "lt1": "FFFFFF", "dk2": "5A6577", "lt2": "F1F3F6", "accent1": "0B7A80", "accent2": "B8500A",
          "accent3": "E3F1F1", "accent4": "FCEFE3", "accent5": "C3CAD4", "accent6": "5A6577", "hlink": "0B7A80", "folHlink": "5A6577"}

# ---- 寸法
W, H = 13.333, 7.5
L, R = 0.7, 12.633              # 左右の余白の内側
WIDTH = R - L
TOP, BOTTOM = 2.1, 6.55         # 中身の領域
LABEL = 2.5                     # 左の見出しの列の幅
BODY, HEAD, POINT, NOTE, FOOT = 18, 15, 24, 14, 9.5

LEFT, CENTER = PP_ALIGN.LEFT, PP_ALIGN.CENTER
UP, MID, DOWN = MSO_ANCHOR.TOP, MSO_ANCHOR.MIDDLE, MSO_ANCHOR.BOTTOM

EDITION = re.compile(r"(（[\d.]+ 版(?:の文書)?）)")


@dataclass
class P:
    """1つの段落。"""
    text: str
    size: float = BODY
    bold: bool = False
    color: object = INK
    align: object = None
    before: float = 0           # 段落の前の空き(pt)
    bullet: bool = False
    note: float = None          # 版の注記の大きさ。None なら本文より小さくする


def head(text, color=TEAL, size=HEAD, **k):
    """中身の見出し。"""
    return P(text, size, True, color, **k)


# ---------------------------------------------------------------- 土台

def _place(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = (Inches(v) for v in (x, y, w, h))


def _frame(tf, anchor=UP, pad=(0, 0, 0, 0)):
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (Inches(v) for v in pad)


def start():
    """16:9 の空のプレゼンテーション。テーマの字体と色、2つのレイアウト(章扉、本文)を整える。"""
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    master = prs.slide_master
    part = next(r.target_part for r in master.part.rels.values() if r.reltype.endswith("/theme"))
    root = etree.fromstring(part.blob)
    for name, value in SCHEME.items():
        e = root.find(f".//{qn('a:clrScheme')}/{qn('a:' + name)}")
        for c in list(e):
            e.remove(c)
        etree.SubElement(e, qn("a:srgbClr")).set("val", value)
    for f in ("a:majorFont", "a:minorFont"):
        e = root.find(f".//{qn(f)}")
        for c in list(e):
            if c.tag in (qn("a:latin"), qn("a:ea")) or c.get("script") == "Jpan":
                c.set("typeface", FONT)
    part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    for layout in list(prs.slide_layouts)[2:]:
        prs.slide_layouts.remove(layout)
    opening, body = prs.slide_layouts
    opening.name, body.name = "章扉", "本文"
    # (題の位置, 2つ目の枠の位置, 題の大きさ, 題の色, 2つ目の大きさ)
    plans = [(master, (L, .42, 10, .4), (L, .9, WIDTH, 1.0), 16, TEAL, POINT),
             (opening, (L, 2.3, WIDTH, 1.0), (L, 5.0, WIDTH, 1.0), 40, INK, POINT),
             (body, (L, .42, 10, .4), (L, .9, WIDTH, 1.0), 16, TEAL, POINT)]
    for page_, title, second, size, color, size2 in plans:
        for sh in list(page_.placeholders):
            kind = str(sh.placeholder_format.type)
            if "DATE" in kind or "FOOTER" in kind:
                sh._element.getparent().remove(sh._element)
            elif "SLIDE_NUMBER" in kind:
                _place(sh, R - .8, 6.86, .8, .3)
                _frame(sh.text_frame, DOWN)
            else:
                is_title = "TITLE" in kind and "SUBTITLE" not in kind
                _place(sh, *(title if is_title else second))
                _frame(sh.text_frame, MID if is_title else UP)
                body_pr = sh.text_frame._txBody.bodyPr
                for c in list(body_pr):
                    body_pr.remove(c)                   # 字を自動で縮めない
                _levels(sh.text_frame._txBody, size if is_title else size2, True, color if is_title else INK)
    return prs


def _levels(body, size, bold, color):
    """枠の1段目の書式を、レイアウトの側に持たせる。"""
    lst = body.find(qn("a:lstStyle"))
    for c in list(lst):
        lst.remove(c)
    name = {TEAL: "accent1", INK: "tx1"}[color]
    lst.append(etree.fromstring(
        f'<a:lvl1pPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" marL="0" indent="0" algn="l">'
        f'<a:lnSpc><a:spcPct val="110000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/>'
        f'<a:defRPr sz="{int(size * 100)}" b="{int(bold)}"><a:solidFill><a:schemeClr val="{name}"/></a:solidFill>'
        f'<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:defRPr></a:lvl1pPr>'))


def _font(run, size=None, bold=None, color=None):
    f = run.font
    f.name = FONT
    r = run._r.get_or_add_rPr()
    r.set("lang", "ja-JP")
    r.set("altLang", "en-US")
    ea = r.find(qn("a:ea"))
    if ea is None:
        ea = etree.Element(qn("a:ea"))
        r.find(qn("a:latin")).addnext(ea)
    ea.set("typeface", FONT)
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.theme_color = color


def _runs(par, text, size=None, bold=None, color=None, note=None):
    """文を、改行(\\v)と版の注記で分けて書く。"""
    for i, line in enumerate(text.split("\v")):
        if i:
            par.add_line_break()
        for piece in EDITION.split(line) if size else [line]:
            if not piece:
                continue
            run = par.add_run()
            run.text = piece
            if size and EDITION.fullmatch(piece):
                _font(run, note or max(12, min(14, size - 4)), False, WHITE if color == WHITE else GRAY)
            else:
                _font(run, size, bold, color)


def fill(tf, paras, align=LEFT, spacing=1.15):
    """文字の枠に、段落を書く。"""
    paras = [paras] if isinstance(paras, (str, P)) else paras
    for i, p in enumerate(paras):
        p = p if isinstance(p, P) else P(p)
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = p.align or align
        par.line_spacing = spacing
        par.space_before = Pt(p.before)
        ppr = par._p.get_or_add_pPr()
        if p.bullet:
            step = int(Pt(p.size * 1.1))
            ppr.set("marL", str(step))
            ppr.set("indent", str(-step))
            etree.SubElement(ppr, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(ppr, qn("a:buChar")).set("char", "•")
        _runs(par, p.text, p.size, p.bold, p.color, p.note)


def broken(text, *after):
    """after の文のそれぞれの直後で、行を改める。文字は変えない。見つからない文は、原稿が変わった印なので止める。"""
    for a in after:
        if a not in text:
            raise ValueError(f"改行の位置「{a}」が、文にない")
        text = text.replace(a, a + "\v", 1)
    return text


# ---------------------------------------------------------------- スライドの枠

def _number(slide):
    src = next(p for p in slide.slide_layout.placeholders if "SLIDE_NUMBER" in str(p.placeholder_format.type))
    e = copy.deepcopy(src._element)
    slide.shapes._spTree.append(e)
    e.nvSpPr.cNvPr.set("id", str(max(int(x.get("id")) for x in slide.shapes._spTree.iter(qn("p:cNvPr"))) + 1))
    e.nvSpPr.cNvPr.set("name", "ページ番号")
    body = e.find(qn("p:txBody"))
    for p in body.findall(qn("a:p")):
        body.remove(p)
    body.append(etree.fromstring(
        '<a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:pPr algn="r"/><a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum">'
        f'<a:rPr lang="ja-JP" sz="1000"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill><a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/></a:rPr>'
        '<a:t>‹#›</a:t></a:fld></a:p>'))


def _slide(prs, layout, title, second):
    s = prs.slides.add_slide(prs.slide_layouts[layout])
    boxes = list(s.placeholders)
    for sh, value, name in ((boxes[0], title, "題"), (boxes[1], second, "要点")):
        sh.name = name
        _runs(sh.text_frame.paragraphs[0], value)
    _number(s)
    return s


def _foot(value, width):
    """脚注を、出典の切れ目で改める。文書の名前や日付の途中では切らない。"""
    limit, out, used = width * 72 * .95, "", 0
    for part in re.findall(r"[^、(]*(?:\([^)]*\))?、?", value):
        size = sum(FOOT if ord(c) > 0x2000 else FOOT * .5 for c in part)
        if out and used + size > limit:
            out, used = out + "\v", 0
        out, used = out + part, used + size
    return out


def page(prs, d, *breaks):
    """本編と付録の枠。breaks は、要点の行を改める位置の直前の文。"""
    s = _slide(prs, 1, d["title"], broken(d["point"], *breaks))
    if d["foot"]:
        text(s, L, 6.66, WIDTH - 1.0, .5, P(_foot(d["foot"], WIDTH - 1.0), FOOT, color=GRAY), anchor=DOWN, spacing=1.05, name="脚注")
    return s


def cover(prs, d):
    """章扉。上に札と章の題、線の下にこの章の問い。"""
    label, question = d["lines"][0]
    s = _slide(prs, 0, d["title"], question)
    text(s, L, 1.75, 6, .5, P(d["label"], 22, True, TEAL), anchor=MID, name="札")
    line(s, L, 4.0, R, 4.0, RULE, 1)
    text(s, L, 4.4, 6, .4, P(label, 16, True, TEAL), anchor=MID, name="見出し")
    return s


def summary(prs, d, *breaks, cuts=()):
    """章のまとめ。中身の文を、全幅の段に分けて積む。cuts は、中身の文ごとの、行を改める位置の直前の文。"""
    s = _slide(prs, 1, d["title"], broken(d["point"], *breaks))
    s.placeholders[0].left, s.placeholders[0].width = Inches(L + 2.0), Inches(8)
    s.placeholders[0].top, s.placeholders[0].height = Inches(.42), Inches(.4)
    text(s, L, .42, 1.95, .4, P(d["label"], 16, True, INK), anchor=MID, name="札")
    items = [t for _, t in d["lines"]]
    gap = .2
    h = (BOTTOM - TOP - gap * (len(items) - 1)) / len(items)
    for i, t in enumerate(items):
        cut = cuts[i] if i < len(cuts) else ()
        box(s, L, TOP + i * (h + gap), WIDTH, h, P(broken(t, *cut), 22 if len(items) < 3 else 18 if len(items) < 4 else 17), "main", align=LEFT, spacing=1.4 if len(items) < 4 else 1.15, pad=.45)
    if d["foot"]:
        text(s, L, 6.66, WIDTH - 1.0, .5, P(d["foot"], FOOT, color=GRAY), anchor=DOWN, name="脚注")
    return s


# ---------------------------------------------------------------- 図の部品

KINDS = {"plain": (PALE, None), "main": (TEAL_PALE, None), "strong": (TEAL, None), "warn": (ORANGE_PALE, None), "line": (None, RULE), "focus": (None, TEAL)}


def text(slide, x, y, w, h, paras, align=LEFT, anchor=UP, spacing=1.15, name=None):
    sh = slide.shapes.add_textbox(*(Inches(v) for v in (x, y, w, h)))
    _frame(sh.text_frame, anchor)
    fill(sh.text_frame, paras, align, spacing)
    if name:
        sh.name = name
    return sh


def box(slide, x, y, w, h, paras, kind="plain", align=CENTER, anchor=MID, spacing=1.15, pad=.2, shape=MSO_SHAPE.RECTANGLE):
    sh = slide.shapes.add_shape(shape, *(Inches(v) for v in (x, y, w, h)))
    style = sh._element.find(qn("p:style"))
    if style is not None:
        sh._element.remove(style)                       # テーマの影と枠を引き継がない
    ground, edge = KINDS[kind]
    if ground is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.theme_color = ground
    if edge is None:
        sh.line.fill.background()
    else:
        sh.line.color.theme_color = edge
        sh.line.width = Pt(1.25)
    _frame(sh.text_frame, anchor, (pad, .08, pad, .08))
    fill(sh.text_frame, paras, align, spacing)
    return sh


def line(slide, x1, y1, x2, y2, color=RULE, width=1, tip=False, kind=MSO_CONNECTOR.STRAIGHT):
    c = slide.shapes.add_connector(kind, *(Inches(v) for v in (x1, y1, x2, y2)))
    style = c._element.find(qn("p:style"))
    if style is not None:
        c._element.remove(style)
    c.line.color.theme_color = color
    c.line.width = Pt(width)
    if tip:
        e = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
        e.set("type", "triangle")
        e.set("w", "med")
        e.set("len", "med")
    return c


def arrow(slide, x1, y1, x2, y2, color=TEAL, width=2.5):
    return line(slide, x1, y1, x2, y2, color, width, tip=True)


def elbow(slide, x1, y1, x2, y2, color=TEAL, width=2):
    """折れ線の矢印。枝分かれで、1つの箱から複数の箱へ引く。"""
    return line(slide, x1, y1, x2, y2, color, width, tip=True, kind=MSO_CONNECTOR.ELBOW)


def row_note(slide, y, h, label, paras, warn=False, label_w=LABEL, inset=.15):
    """左の見出しの列と、右の文。注意(warn)だけ、橙の地を敷く。表とそろえないときは、inset を 0 にし、label_w を詰める。"""
    if warn:
        box(slide, L, y, WIDTH, h, "", "warn")
    text(slide, L + inset, y, label_w - .1 - inset, h, head(label, ORANGE if warn else TEAL), anchor=MID)
    text(slide, L + label_w + inset, y, WIDTH - label_w - 2 * inset, h, paras, anchor=MID)


def _edge(cell, side, color, width):
    pr = cell._tc.get_or_add_tcPr()
    e = etree.Element(qn(f"a:{side}"))
    if color is None:
        e.set("w", "0")
        etree.SubElement(e, qn("a:noFill"))
    else:
        e.set("w", str(int(Pt(width))))
        etree.SubElement(etree.SubElement(e, qn("a:solidFill")), qn("a:schemeClr")).set("val", color)
    # 線の要素は、塗りの要素より前に、左、右、上、下の順で並べる
    pr.insert(["lnL", "lnR", "lnT", "lnB"].index(side), e)


def table(slide, y, widths, rows, heights, x=L, header=True, first=True, pick=None, size=BODY, spacing=1.15):
    """編集できる表。rows は行のリスト。セルは、文字列、P、そのリスト。
    header: 1行目を列の見出しにする。first: 1列目を行の見出しにする。pick: 青緑で際立たせる列の番号。"""
    frame = slide.shapes.add_table(len(rows), len(widths), *(Inches(v) for v in (x, y, sum(widths), sum(heights))))
    t = frame.table
    pr = t._tbl.tblPr
    for k in list(pr.attrib):
        del pr.attrib[k]
    if header:
        pr.set("firstRow", "1")
    if first:
        pr.set("firstCol", "1")
    pr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"      # スタイルなし、罫線なし
    for i, w in enumerate(widths):
        t.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        t.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell, top, side = t.cell(r, c), header and r == 0, first and c == 0
            cell.vertical_anchor = MID
            cell.margin_left = cell.margin_right = Inches(.15)
            cell.margin_top = cell.margin_bottom = Inches(.06)
            strong = top and value and (pick is None or c == pick)
            if isinstance(value, str):
                value = (P(value, 16, True, WHITE if strong else INK) if top else head(value) if side else P(value, size))
            fill(cell.text_frame, value, spacing=spacing)
            ground = (TEAL if strong else RULE if row[c] else None) if top else TEAL_PALE if c == pick else None
            if ground is None:
                cell.fill.background()
            else:
                cell.fill.solid()
                cell.fill.fore_color.theme_color = ground
            gap = "bg1" if top and row[c] else None                    # 列の見出しの間に、白い切れ目を入れる
            _edge(cell, "lnL", gap, 3)
            _edge(cell, "lnR", gap, 3)
            _edge(cell, "lnT", None if top else "accent5", 1)
            _edge(cell, "lnB", "accent5", 1)
    return frame


__all__ = [n for n in dir() if not n.startswith("_") and n not in ("copy", "re", "etree", "dataclass")]
