"""第6章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.grid4(0, 4))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4), k.notes(4, 6))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 3, last="main"))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.grid(1, 5, widths=[3.2, None]), k.notes(5, 7))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.tree(3, 0, 1, 2, names=False), k.notes(4))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes(4, 7))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 7, widths=[3.2, None, 2.0]), k.notes(7))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3), k.notes(3, 7))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.links([0, 1], [2, 3]), k.notes([4, 5]))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.panels([2, 3], [4], kinds=["main", "plain"]), k.notes(5))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, col=1, widths=[4.4, None, None]), k.notes([4, 5]))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.title("侵入のルールごとに分かる情報"), k.cards(2, 6, names=False))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3), k.notes(3, 7))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.title("侵入イベントと照らす情報"), k.cards(2, 6, names=False), k.notes([6, 7]))


def s15(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, col=0, widths=[4.4, None], head="確かめること", corner="原因の候補"), k.notes([6, 7]))


def s16(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes(3, 6))


def s17(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 8))


def s18(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes(4, 7))


def s19(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes(3, 6))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch6-cover": ("7e71ac8d", cover_),
    "ch6-s1": ("674138e6", s1),
    "ch6-s2": ("12ab23e1", s2),
    "ch6-s3": ("ea6a8dfd", s3),
    "ch6-s4": ("85628e34", s4),
    "ch6-s5": ("6621e41a", s5),
    "ch6-s6": ("725c144a", s6),
    "ch6-s7": ("8fa5b505", s7),
    "ch6-s8": ("4968505f", s8),
    "ch6-s9": ("1676868b", s9),
    "ch6-s10": ("65ff5869", s10),
    "ch6-s11": ("30165136", s11),
    "ch6-s12": ("bdcece3a", s12),
    "ch6-s13": ("672f2044", s13),
    "ch6-s14": ("33115551", s14),
    "ch6-s15": ("20d7b436", s15),
    "ch6-s16": ("353c89cf", s16),
    "ch6-s17": ("e3387b09", s17),
    "ch6-s18": ("732790c8", s18),
    "ch6-s19": ("9668e6b1", s19),
    "ch6-summary": ("eef0b695", summary_),
}
