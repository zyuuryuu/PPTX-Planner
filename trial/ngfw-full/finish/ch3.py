"""第3章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4), k.notes(4))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, pick=2), k.notes(6))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes([3, 4], warn=4))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.panels([1, 3], [2, 4], by=1, kinds=["main", "warn"]), k.notes([5, 6]))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.rule(0, 3, [1, 2], [4, 5]))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.anatomy(1, 2, 3, 4, 5), k.notes(6, 8))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.panels([0], [1, 2]), k.notes(3))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 6]), k.side(k.grid(1, 4, widths=[.9, None]), k.grid([4, 5], col=0, widths=[2.6, None]), ratio=.42))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.grid(1, 6, widths=[1.6, None]), k.notes([0, 6]))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 4), k.panels([4, 5], [6, 7]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch3-cover": ("0767392f", cover_),
    "ch3-s1": ("403b8a30", s1),
    "ch3-s2": ("60f44ea4", s2),
    "ch3-s3": ("93e36cc8", s3),
    "ch3-s4": ("36263249", s4),
    "ch3-s5": ("f31d6746", s5),
    "ch3-s6": ("54e67a47", s6),
    "ch3-s7": ("c2079c9a", s7),
    "ch3-s8": ("a0f5b8e4", s8),
    "ch3-s9": ("bedb8e3f", s9),
    "ch3-s10": ("72a9d55f", s10),
    "ch3-summary": ("0ba156bc", summary_),
}
