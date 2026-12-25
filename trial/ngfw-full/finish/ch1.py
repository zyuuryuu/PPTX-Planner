"""第1章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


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
    k.put(k.roles([0, 2, 4], [1, 3, 5], "設定と指示", "イベント"), k.notes(6, 8))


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
    k.put(k.notes(0, 2), k.nest("アクセス制御ポリシー", [[2, 3], [4, 5], [6, 7]], [("Allow などのルール", 2), ("詳細設定", 1)]))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.fan("アクセス制御ポリシー", ["Threat Defense 機器"] * 3, [2, 3]), k.notes(0, 2))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.steps(1, 4), k.notes(0, 4, 5))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 5, widths=[6.5, None]), k.notes(5))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch1-cover": ("c1afa131", cover_),
    "ch1-s1": ("24b90a14", s1),
    "ch1-s2": ("732ffb3b", s2),
    "ch1-s3": ("b9a69a69", s3),
    "ch1-s4": ("c260cd8d", s4),
    "ch1-s5": ("7bb89c09", s5),
    "ch1-s6": ("c75a4855", s6),
    "ch1-s7": ("19314e7e", s7),
    "ch1-s8": ("b3307ad4", s8),
    "ch1-s9": ("4f98db77", s9),
    "ch1-s10": ("b3bacb8d", s10),
    "ch1-summary": ("6c2af8b1", summary_),
}
