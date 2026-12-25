"""第6章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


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
    k.put(k.notes([0, 1]), k.title("侵入ルールごとに分かる情報"), k.cards(2, 6, names=False))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3), k.notes(3, 7))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.title("侵入イベントと照合する情報"), k.cards(2, 6, names=False), k.notes([6, 7]))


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
    "ch6-cover": ("825090b2", cover_),
    "ch6-s1": ("024fa107", s1),
    "ch6-s2": ("3f7e7028", s2),
    "ch6-s3": ("cf8dbaaa", s3),
    "ch6-s4": ("e0a47111", s4),
    "ch6-s5": ("cc20fe04", s5),
    "ch6-s6": ("7710b724", s6),
    "ch6-s7": ("5c63dafe", s7),
    "ch6-s8": ("814b99b0", s8),
    "ch6-s9": ("9e7a74f0", s9),
    "ch6-s10": ("95765847", s10),
    "ch6-s11": ("e61a26e8", s11),
    "ch6-s12": ("816c64ac", s12),
    "ch6-s13": ("87334f8d", s13),
    "ch6-s14": ("09a08e37", s14),
    "ch6-s15": ("4f538054", s15),
    "ch6-s16": ("ff81c531", s16),
    "ch6-s17": ("29645e11", s17),
    "ch6-s18": ("5eadf480", s18),
    "ch6-s19": ("3d9a0d5f", s19),
    "ch6-summary": ("9806957c", summary_),
}
