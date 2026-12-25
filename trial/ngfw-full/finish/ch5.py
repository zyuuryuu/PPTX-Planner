"""第5章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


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
    k.put(k.notes(0, 3), k.title("両方のポリシーで選ぶ組合せ"), k.cards(3, 7, names=False), k.notes(7))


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
    k.put(k.side(k.zones("変更しない（原則）", True, [0, 1, 2], "main"), k.zones("変更を検討する（例外）", False, [3, 4], "plain")))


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
    k.put(k.wiring(), k.grid(0, 4), k.notes([4, 5]), gap=.15)


def s17(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3), k.title("別の操作との違い"), k.notes(3, 5))


def s18(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch5-cover": ("138929ee", cover_),
    "ch5-s1": ("b3f48bf9", s1),
    "ch5-s2": ("5f816c6d", s2),
    "ch5-s3": ("0192c24b", s3),
    "ch5-s4": ("fdae867e", s4),
    "ch5-s5": ("aae56ddd", s5),
    "ch5-s6": ("d75e649b", s6),
    "ch5-s7": ("74866aa4", s7),
    "ch5-s8": ("40d519f7", s8),
    "ch5-s9": ("c4022491", s9),
    "ch5-s10": ("92d51769", s10),
    "ch5-s11": ("dfdd6ee0", s11),
    "ch5-s12": ("da0d11db", s12),
    "ch5-s13": ("7c4755ed", s13),
    "ch5-s14": ("e4c04306", s14),
    "ch5-s15": ("2cd148b5", s15),
    "ch5-s16": ("4b874f31", s16),
    "ch5-s17": ("6446e15c", s17),
    "ch5-s18": ("08fe311c", s18),
    "ch5-summary": ("35827367", summary_),
}
