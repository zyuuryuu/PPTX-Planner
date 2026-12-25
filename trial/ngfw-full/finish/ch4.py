"""第4章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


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
    k.put(k.moments([("遮断した接続", 0), ("Monitor に一致した接続", 1)]), k.grid(0, 6))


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
    k.put(k.grid(0, 4, col=0, widths=[3.6, None]), k.notes([7], label_w=3.6), k.title("Would have dropped が表示される場合"), k.notes(4, 7, label_w=3.6), gap=.04)


def s13(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes([4, 5]))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, pick=2), k.notes(4, 7))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch4-cover": ("ad4f322b", cover_),
    "ch4-s1": ("9671e17f", s1),
    "ch4-s2": ("f7863fb2", s2),
    "ch4-s3": ("58e17c6f", s3),
    "ch4-s4": ("716ffd21", s4),
    "ch4-s5": ("2f0b5899", s5),
    "ch4-s6": ("b80fd9ea", s6),
    "ch4-s7": ("75280770", s7),
    "ch4-s8": ("ecf987fb", s8),
    "ch4-s9": ("6cdbf87b", s9),
    "ch4-s10": ("2ddf5e9b", s10),
    "ch4-s11": ("a2cb6319", s11),
    "ch4-s12": ("29a226e9", s12),
    "ch4-s13": ("b8ed5b59", s13),
    "ch4-s14": ("77fd7563", s14),
    "ch4-summary": ("4e0c2861", summary_),
}
