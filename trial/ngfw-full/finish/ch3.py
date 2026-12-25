"""第3章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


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
    k.put(k.grid(0, 6, col=0))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.banner(0), k.cards(1, 6, key=k.kind, ratio=[3.6, 2.8, 4.2, 2.4, 4]), k.notes([6, 7], label_w=2.3), gap=.15)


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
    "ch3-cover": ("316ec57a", cover_),
    "ch3-s1": ("8757f06a", s1),
    "ch3-s2": ("2b7ac7fc", s2),
    "ch3-s3": ("c66e3a13", s3),
    "ch3-s4": ("632e6d28", s4),
    "ch3-s5": ("8677ead5", s5),
    "ch3-s6": ("5bdcc7f3", s6),
    "ch3-s7": ("852ffed9", s7),
    "ch3-s8": ("fd930445", s8),
    "ch3-s9": ("d6f10782", s9),
    "ch3-s10": ("9a7a2cf4", s10),
    "ch3-summary": ("711f878e", summary_),
}
