"""第1章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 8, widths=[1.7, 3.3, 3.3, None, 1.0], pick=2), k.notes(8))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.tree(0, [1, 2], names=False), k.notes(3))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6), k.notes(6, 8))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.tree(0, 1, 2, 5, ratio=[3, 5, 3]), k.notes(3, 5))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.grid(1, 5, pick=2), k.notes(0))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.notes([0, 5]), k.panels([1, 2], [3, 4]), k.notes(6))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 2), k.grid(2, 8))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.cards(2, 4), k.notes(0, 2))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.steps(1, 4), k.notes(0, 4, 5))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 5, widths=[6.5, None]), k.notes(5))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch1-cover": ("ff5a9a10", cover_),
    "ch1-s1": ("80211f45", s1),
    "ch1-s2": ("115d2491", s2),
    "ch1-s3": ("e68ab511", s3),
    "ch1-s4": ("e32a08ed", s4),
    "ch1-s5": ("069f0db7", s5),
    "ch1-s6": ("9f13b15c", s6),
    "ch1-s7": ("06f3acb3", s7),
    "ch1-s8": ("2c03f9cf", s8),
    "ch1-s9": ("95a95652", s9),
    "ch1-s10": ("136cc014", s10),
    "ch1-summary": ("75e2848f", summary_),
}
