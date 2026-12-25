"""第9章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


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
    k.put(k.timeline("新しいルールの適用（Deploy）", [("適用前に確立した接続", .08, .92, "plain", "元のルールのまま"), ("適用後に始まる接続", .5, .92, "strong", "新しいルール")]), k.grid(0, 4), k.notes(4, 7), gap=.15)


def s4(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 4), k.notes([7, 4, 5, 6], warn=7))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.flow(1, 5, ratio=[3, 4.4, 3]), k.notes(5))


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
    k.put(k.grid(0, 5, widths=[4.9, None]), k.notes([8, 5, 6, 7]))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 1, 3), k.notes([2, 4], label_w=3.4))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch9-cover": ("06cb9507", cover_),
    "ch9-s1": ("bc64d5fa", s1),
    "ch9-s2": ("c845274a", s2),
    "ch9-s3": ("e98b6e0c", s3),
    "ch9-s4": ("0822c012", s4),
    "ch9-s5": ("449fb0e7", s5),
    "ch9-s6": ("31bee7d3", s6),
    "ch9-s7": ("baf3eab2", s7),
    "ch9-s8": ("81e940d7", s8),
    "ch9-s9": ("855936b7", s9),
    "ch9-s10": ("166fc1b8", s10),
    "ch9-summary": ("efa9b574", summary_),
}
