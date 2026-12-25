"""第10章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.flow(1, 4, last="warn"), k.notes([4, 5, 6, 7]))


def s2(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.steps(2, 3, 5), k.notes([1, 4]))


def s3(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.grid(1, 7, pick=1), k.notes([7, 8, 9, 10]))


def s4(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.notes(0), k.steps(1, 5, last="main"), k.notes(5, 8))


def s5(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.flow(1, 4, last="warn"), k.notes(4, 7, warn=4))


def s6(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.steps(1, 6), k.notes(6))


def s7(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.grid(1, 9, pick=1), k.notes(9, 13), gap=.15)


def s8(prs, d):
    k = K(prs, d)
    k.badge(0, "架空の例")
    k.put(k.notes(0), k.steps([1, 2, 3, 4, 6], last="main"), k.notes([5, 7]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch10-cover": ("b51e4ac0", cover_),
    "ch10-s1": ("8dcf6af6", s1),
    "ch10-s2": ("186567a3", s2),
    "ch10-s3": ("b5f9daa0", s3),
    "ch10-s4": ("8588e1f9", s4),
    "ch10-s5": ("ec3d3d49", s5),
    "ch10-s6": ("bc9effa9", s6),
    "ch10-s7": ("955908a0", s7),
    "ch10-s8": ("2ba70896", s8),
    "ch10-summary": ("a386e213", summary_),
}
