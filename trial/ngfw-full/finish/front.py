"""章に入らないスライド。表紙、要約、目次、出典の一覧。"""
import parts
from blocks import units, wrap
from parts import *

# 7.7 版の管理ガイドの章。出典の名前に版がない、ほかの章は、設定ガイドの章
ADMIN = {
    "Backup/Restore", "Connection Events", "Connection Logging", "Context Explorer", "Event Search", "External Alerting", "File/Malware Events", "Health", "Host Profiles", "Import/Export", "Intrusion Events",
    "Licenses", "Lookups", "Management Center Overview", "System Configuration", "Troubleshooting", "Unified Events", "Workflows",
}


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
    s = parts._slide(prs, 0, broken(d["title"], "誤検知を減らす"), "")
    gone = list(s.placeholders)[1]._element
    gone.getparent().remove(gone)
    _place(s.placeholders[0], 1.0, 1.9)
    line(s, L, 3.35, R, 3.35, TEAL, 2.5)
    for i, (label, what) in enumerate(d["lines"]):
        y = 3.6 + i * .6
        text(s, L, y, 1.6, .55, head(label), anchor=MID)
        text(s, L + 1.6, y, WIDTH - 1.6, .55, P(what, 17), anchor=MID)
    return s


def summary_(prs, d):
    s = page(prs, d, "誤検知は、原因を確かめ、影響の範囲がいちばん狭い方法で直し、変更の前後を比べる。")
    for run in list(s.placeholders)[1].text_frame.paragraphs[0].runs:
        run.font.size = Pt(20)                          # 2文の要約を、2行に収める
    rows = []
    for label, what in d["lines"]:
        rows.append([P(label, 13, True, TEAL), P("\v".join(wrap(what, 12, WIDTH - 4.1)), 12)])
    table(s, TOP, [3.9, WIDTH - 3.9], rows, [(BOTTOM - TOP) / len(rows)] * len(rows), header=False)
    return s


def toc(prs, d):
    s = _plain(prs, d)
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
        table(s, 1.4, [each], rows, [4.9 * z / sum(size) for z in size], x=L + n * (each + gap), header=False, first=False)
    text(s, L, 6.35, WIDTH, .4, P(rest[-1], 16, True, TEAL), anchor=MID)
    return s


def sources(prs, d):
    s = _plain(prs, d)
    rows = []
    for _, what in d["lines"]:
        name = what[:-1].rsplit("(", 1)[0]
        guide = "" if "(" in name else "管理ガイド" if name in ADMIN else "設定ガイド"
        cell = "\v".join(wrap(what, 12, WIDTH - 1.7))
        rows.append([P(cell, 12), P(guide, 12)])
    lines = [1.5 + c.text.count("\v") for c, _ in rows]
    room = min(4.75, sum(lines) * .3)
    table(s, 1.35, [WIDTH - 1.4, 1.4], rows, [room * n / sum(lines) for n in lines], header=False, first=False)
    text(s, L, 6.25, WIDTH, .6, P("設定ガイド: Management Center Device Configuration Guide 7.7。管理ガイド: Management Center Administration Guide 7.7。\vどちらも cisco.com の文書で、ここでは章の名前を示す（2026-12 閲覧）。", 12, color=GRAY), anchor=MID)
    return s


SLIDES = {
    "cover": ("a8f6be04", cover_),
    "summary": ("0d9bc6c6", summary_),
    "toc": ("263be0af", toc),
    "sources-1": ("9054d519", sources),
    "sources-2": ("d65e557d", sources),
    "sources-3": ("62364d39", sources),
    "sources-4": ("0826d8bd", sources),
    "sources-5": ("3cc5a22e", sources),
    "sources-6": ("0c846e26", sources),
}
