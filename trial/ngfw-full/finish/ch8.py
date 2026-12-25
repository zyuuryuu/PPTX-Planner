"""第8章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.flow(1, 4, 5), k.notes([2, 3, 6]))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 6), k.notes(6))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.title("EVE が遮断する条件（全てを満たす場合）"), k.cards(0, 3, names=False), k.title("脅威の信頼度"), k.notes(3, 7), k.notes(7))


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
    k.put(k.grid(0, 6, col=0), k.notes(6))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, col=0))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4, last="main"), k.notes([4, 5]))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.cards(1, 4), k.steps(4, 7, last="main"))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps([1, 2, 3, 4, 6, 7, 8]), k.notes(5))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4, last="main"), k.notes(4))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4, last="main"), k.notes(4))


def s15(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.grid(1, 5, widths=[3.0, None, None]))


def s16(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, [1, 2], 4), k.notes([3, 5, 6]))


def s17(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3))


def s18(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 8, widths=[2.9, None, 3.4]), k.notes(8))


def s19(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.panels([1, 2, 3], [4], kinds=["main", "plain"]))


def s20(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 5, label_w=3.0))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch8-cover": ("d6bcf97a", cover_),
    "ch8-s1": ("0aa82709", s1),
    "ch8-s2": ("784eec74", s2),
    "ch8-s3": ("adbed7db", s3),
    "ch8-s4": ("fa87986e", s4),
    "ch8-s5": ("687f7b19", s5),
    "ch8-s6": ("f94bef8d", s6),
    "ch8-s7": ("b9176357", s7),
    "ch8-s8": ("2bd068e2", s8),
    "ch8-s9": ("e9d08ed5", s9),
    "ch8-s10": ("0cc1fabc", s10),
    "ch8-s11": ("3ce61006", s11),
    "ch8-s12": ("d7634ed9", s12),
    "ch8-s13": ("3c1c9a47", s13),
    "ch8-s14": ("eb8522f8", s14),
    "ch8-s15": ("c0c1c9e5", s15),
    "ch8-s16": ("1e516e27", s16),
    "ch8-s17": ("e10e8b62", s17),
    "ch8-s18": ("7e60c07b", s18),
    "ch8-s19": ("743bfabd", s19),
    "ch8-s20": ("9429eb8f", s20),
    "ch8-summary": ("2eafdf15", summary_),
}
