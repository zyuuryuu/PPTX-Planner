"""第8章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.handshake(), k.flow(1, 4, 5), k.notes([2, 3, 6]), gap=.15)


def s2(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 6), k.notes(6))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.title("EVE が遮断する条件（全てを満たす場合）"), k.cards(0, 3, names=False), k.title("脅威信頼度"), k.gauge([(0, 3), (50, 4), (99, 5), (100, 6)], 99), k.notes(7))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.steps([0, 1, 2, 3, 5], last="main"), k.notes(4))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3, last="main"), k.notes(3))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.cards(1, 3, kinds=["main", "plain"]), k.steps(3, 6))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.wedge("感度 High", "感度 Medium", "感度 Low", "誤検知", "見逃し"), k.grid(0, 6, col=0), k.notes(6))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, col=0))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4, last="main"), k.notes([4, 5]))


def s11(prs, d):
    k = K(prs, d)
    k.map("Security Intelligence")
    k.put(k.notes(0), k.cards(1, 4), k.steps(4, 7, last="main"))


def s12(prs, d):
    k = K(prs, d)
    k.map("Security Intelligence")
    k.put(k.notes(0), k.steps([1, 2, 3, 4, 6, 7, 8]), k.notes(5))


def s13(prs, d):
    k = K(prs, d)
    k.map("Security Intelligence")
    k.put(k.steps(0, 4, last="main"), k.notes(4))


def s14(prs, d):
    k = K(prs, d)
    k.map("Security Intelligence")
    k.put(k.steps(0, 4, last="main"), k.notes(4))


def s15(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.notes(0), k.grid(1, 5, widths=[3.0, None, None]))


def s16(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.steps(0, [1, 2], 4), k.notes([3, 5, 6]))


def s17(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3))


def s18(prs, d):
    k = K(prs, d)
    k.map("ファイル検査")
    k.put(k.grid(0, 8, widths=[2.9, None, 3.4]), k.notes(8))


def s19(prs, d):
    k = K(prs, d)
    k.map("ファイル検査")
    k.put(k.notes(0), k.panels([1, 2, 3], [4], kinds=["main", "plain"]))


def s20(prs, d):
    k = K(prs, d)
    k.map("ファイル検査")
    k.put(k.notes(0), k.steps(1, 5, label_w=3.0))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch8-cover": ("2418bd8b", cover_),
    "ch8-s1": ("4a1defe7", s1),
    "ch8-s2": ("7782e99b", s2),
    "ch8-s3": ("539f6dd2", s3),
    "ch8-s4": ("91d72bde", s4),
    "ch8-s5": ("4c86bde9", s5),
    "ch8-s6": ("5c8204e7", s6),
    "ch8-s7": ("8ce47682", s7),
    "ch8-s8": ("18f297c2", s8),
    "ch8-s9": ("0ef6fcd9", s9),
    "ch8-s10": ("69a820ec", s10),
    "ch8-s11": ("85fb33ac", s11),
    "ch8-s12": ("31200862", s12),
    "ch8-s13": ("ef3c12c2", s13),
    "ch8-s14": ("07bf7efc", s14),
    "ch8-s15": ("fce680b9", s15),
    "ch8-s16": ("754661d4", s16),
    "ch8-s17": ("e96a181a", s17),
    "ch8-s18": ("209ee454", s18),
    "ch8-s19": ("a5936a99", s19),
    "ch8-s20": ("78782db6", s20),
    "ch8-summary": ("d5ccf5ff", summary_),
}
