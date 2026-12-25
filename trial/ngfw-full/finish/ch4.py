"""第4章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.list(0, 5, label_w=3.4))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.tree(0, [1, 2], kinds=["main", "plain"]), k.notes(3))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 3, widths=[7.0, None]), k.notes([3, 4], warn=3))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 8, widths=[2.6, None, None]))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 6, last="main"))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 7, last="main"))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.list(2, 6))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 5))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.list(0, 5, label_w=3.9, chips=["C8352B", "E08A1E", "E8C62A", "3B73B9", "9AA3B0"]), k.notes(5, 8, label_w=3.9))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 6))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, col=0, widths=[3.6, None]), k.notes([7], label_w=3.6), k.title("Would have dropped が出る場合"), k.notes(4, 7, label_w=3.6), gap=.04)


def s13(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes([4, 5]))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, pick=2), k.notes(4, 7))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch4-cover": ("c297b750", cover_),
    "ch4-s1": ("0aca3348", s1),
    "ch4-s2": ("0fbb27fd", s2),
    "ch4-s3": ("ca72f950", s3),
    "ch4-s4": ("67418885", s4),
    "ch4-s5": ("c0013707", s5),
    "ch4-s6": ("8b7be4ac", s6),
    "ch4-s7": ("77990832", s7),
    "ch4-s8": ("8c430f52", s8),
    "ch4-s9": ("7af0d780", s9),
    "ch4-s10": ("aa41739d", s10),
    "ch4-s11": ("7ef35d24", s11),
    "ch4-s12": ("d10c84b6", s12),
    "ch4-s13": ("f4ca7dee", s13),
    "ch4-s14": ("82ef79b8", s14),
    "ch4-summary": ("033ccd8c", summary_),
}
