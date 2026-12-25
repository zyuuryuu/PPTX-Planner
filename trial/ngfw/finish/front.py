"""章に入らないスライド。表紙、要約、目次、出典の一覧。"""
import parts
from parts import *


def _place(sh, top, height):
    sh.left, sh.top, sh.width, sh.height = Inches(L), Inches(top), Inches(WIDTH), Inches(height)


def _plain(prs, d):
    """題だけの枠。要点がないため、2つ目の枠を消す。"""
    s = parts._slide(prs, 1, d["title"], d["point"])
    if not d["point"]:
        sh = s.placeholders[0]
        _place(sh, .55, .7)
        for r in sh.text_frame.paragraphs[0].runs:
            r.font.size, r.font.color.theme_color = Pt(POINT), INK
        gone = list(s.placeholders)[1]._element
        gone.getparent().remove(gone)
    return s


def cover_(prs, d):
    s = parts._slide(prs, 0, broken(d["title"], "Cisco Secure Firewall の"), "")
    gone = list(s.placeholders)[1]._element
    gone.getparent().remove(gone)
    _place(s.placeholders[0], 1.0, 1.9)
    line(s, L, 3.35, R, 3.35, TEAL, 2.5)
    for i, (label, what) in enumerate(d["lines"]):
        y = 3.65 + i * .7
        text(s, L, y, 1.6, .6, head(label), anchor=MID)
        text(s, L + 1.6, y, WIDTH - 1.6, .6, P(what, 17), anchor=MID)
    return s


def _halved(value, limit=33):
    """1行に収まらない文を、収まる範囲で最後の読点の直後で改める。"""
    cut = value.rfind("、", 0, limit)
    return value if len(value) <= limit or cut < 0 else value[:cut + 1] + "\v" + value[cut + 1:]


def summary_(prs, d):
    s = page(prs, d, "いちばん狭い方法で直し、変更の前後を比べる。")
    for run in list(s.placeholders)[1].text_frame.paragraphs[0].runs:
        run.font.size = Pt(20)                          # 2文の要約を、2行に収める
    rows = []
    for label, what in d["lines"]:
        rows.append([P(label, 15, True, TEAL), P(_halved(what), 16)])
    table(s, TOP, [4.6, WIDTH - 4.6], rows, [(BOTTOM - TOP) / len(rows)] * len(rows), header=False)
    return s


def toc(prs, d):
    s = _plain(prs, d)
    chapters, rest = {}, []
    for label, what in d["lines"]:
        chapters.setdefault(label, []).append(what) if label else rest.append(what)
    rows = []
    for label, secs in chapters.items():
        rows.append([P(label, 18, True), [P("　　".join(secs[i:i + 2]), 15) for i in range(0, len(secs), 2)]])
    rows.append([P(rest[-1], 18, True), ""])
    table(s, 1.5, [5.6, WIDTH - 5.6], rows, [.86] * len(chapters) + [.65], header=False)
    return s


def sources(prs, d):
    s = _plain(prs, d)
    rows = [[P(what, 14)] for _, what in d["lines"]]
    table(s, 1.5, [WIDTH], rows, [min(.55, 5.0 / len(rows))] * len(rows), header=False, first=False)
    return s


SLIDES = {
    "cover": ("d36af101", cover_),
    "summary": ("5c4f61d8", summary_),
    "toc": ("1dd6f85b", toc),
    "sources-1": ("a2d867ee", sources),
    "sources-2": ("33205718", sources),
}
