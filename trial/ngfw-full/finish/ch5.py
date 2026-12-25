"""第5章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 8, widths=[3.6, None, 5.0]), k.notes(8))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, col=0, pick=1), k.notes(4))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 3), k.title("両方のポリシーで選ぶ組"), k.cards(3, 7, names=False), k.notes(7))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3, last="main"))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.flow([0, 1], 2, 3, ratio=[5, 5, 3]), k.notes(4))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.change([0, 1], [2, 3]), k.notes([4, 5]))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1, 2], [3, 4], kinds=["main", "plain"]))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 5), k.notes(5))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 6))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 2, widths=[3.4, None, None]), k.steps(2, 6))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.tree(2, [0, 1], names=False), k.notes(3, 6))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 2, last="main"), k.cards(2, 5))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 6, last="main"))


def s15(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.decide((1, "いいえ", 2, "はい"), end=3), k.notes(4, 6, warn=4))


def s16(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4), k.notes([4, 5]))


def s17(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3), k.title("別の操作との違い"), k.notes(3, 5))


def s18(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch5-cover": ("2bad5faa", cover_),
    "ch5-s1": ("62fa2a7e", s1),
    "ch5-s2": ("d52fc8b8", s2),
    "ch5-s3": ("8c521965", s3),
    "ch5-s4": ("7b028d45", s4),
    "ch5-s5": ("17e402e5", s5),
    "ch5-s6": ("65094309", s6),
    "ch5-s7": ("13abc208", s7),
    "ch5-s8": ("901628a9", s8),
    "ch5-s9": ("a43f7aba", s9),
    "ch5-s10": ("bbb734ab", s10),
    "ch5-s11": ("b5a5e5be", s11),
    "ch5-s12": ("b1fa0914", s12),
    "ch5-s13": ("228cec7f", s13),
    "ch5-s14": ("e830d4e7", s14),
    "ch5-s15": ("c71682fa", s15),
    "ch5-s16": ("ed2db29c", s16),
    "ch5-s17": ("272e54a7", s17),
    "ch5-s18": ("8abeb2d9", s18),
    "ch5-summary": ("9e8767c8", summary_),
}
