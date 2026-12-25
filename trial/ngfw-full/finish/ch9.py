"""第9章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 6))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 2), k.panels([3], [4], by=0, kinds=["warn", "main"]), k.notes([2, 5, 6, 7]))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4), k.notes(4, 7))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 4), k.notes(4, 7))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.flow(1, 5), k.notes(5))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 1]), k.title("ロールバックで起きる影響", ORANGE), k.cards(2, 4, names=False, kinds="warn"), k.notes(4, 7))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3, last="main"), k.notes(3, 5, warn=3))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.cards(1, 3, kinds=["main", "plain"]), k.notes([3, 4]))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 5, widths=[4.6, None]), k.notes(5, 8))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 1, 3), k.notes([2, 4]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch9-cover": ("7e526e39", cover_),
    "ch9-s1": ("164aa0c6", s1),
    "ch9-s2": ("fca6c370", s2),
    "ch9-s3": ("445afc8b", s3),
    "ch9-s4": ("9f557782", s4),
    "ch9-s5": ("02915c8c", s5),
    "ch9-s6": ("4612b2e0", s6),
    "ch9-s7": ("d7bcd9c0", s7),
    "ch9-s8": ("6607665e", s8),
    "ch9-s9": ("3574e5d0", s9),
    "ch9-s10": ("5a05ec70", s10),
    "ch9-summary": ("a16a8749", summary_),
}
