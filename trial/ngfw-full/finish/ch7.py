"""第7章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 10, col=1, widths=[4.0, None, None]), k.notes(10))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 5, ratio=[2.4, 2.8, 4, 2.4]), k.notes(5))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, pick=2), k.notes(6))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.title("監査ログ（変更の記録）で分かること"), k.cards(0, 3, names=False), k.notes([3, 4], warn=3))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.decide((1, "いいえ", 4, "はい"), (2, "いいえ", "Fastpath を使わない", "はい"), end=3), k.notes(5))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.flow(1, 4, last="warn"), k.notes(4))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.grid(1, 9))


def s9(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 4), k.notes([4, 5]))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.steps([0, 2, 3, 4, 5, 6], label_w=3.4), k.notes([1, 7], label_w=3.4))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes(4))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 5, full=True), k.notes(5))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3, last="main"), k.notes(3))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5), k.notes(5, 8))


def s15(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3, last="warn"))


def s16(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.panels([1, 2], [3], kinds=["main", "plain"]), k.notes([4, 5]))


def s17(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.grid(1, 7))


def s18(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6))


def s19(prs, d):
    k = K(prs, d)
    k.put(k.notes(0, 3))


def s20(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.panels([1, 2], kinds=["warn"]), k.notes(3))


def s21(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3, 4], kinds=["main", "plain"]))


def s22(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 3, widths=[1.8, None]), k.notes(3, 7))


def s23(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 2, last="main"), k.notes(2, 8, label_w=3.4, key=lambda i: ["設定: ", "設定: ", "設定: ", "解除: ", "解除: ", ""][i - 2] + k.name(i)))


def s24(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 5), k.notes(5, 8, label_w=3.4), gap=.1)


def s25(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3, 4]))


def s26(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4, pick=2), k.notes([4, 5], warn=5))


def s27(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3, last="warn"), k.notes([3, 4]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch7-cover": ("ebca277f", cover_),
    "ch7-s1": ("fb038dfc", s1),
    "ch7-s2": ("d7d55935", s2),
    "ch7-s3": ("93fae3cc", s3),
    "ch7-s4": ("b0ddf25a", s4),
    "ch7-s5": ("4b96711b", s5),
    "ch7-s6": ("42ebb061", s6),
    "ch7-s7": ("5206fb4c", s7),
    "ch7-s8": ("7c03a615", s8),
    "ch7-s9": ("18356208", s9),
    "ch7-s10": ("ff09cbbb", s10),
    "ch7-s11": ("f0ef3085", s11),
    "ch7-s12": ("95596fa7", s12),
    "ch7-s13": ("6009f612", s13),
    "ch7-s14": ("d0bfcfe9", s14),
    "ch7-s15": ("049ec0cb", s15),
    "ch7-s16": ("59360c2b", s16),
    "ch7-s17": ("022782be", s17),
    "ch7-s18": ("9ffb9a3f", s18),
    "ch7-s19": ("385710ab", s19),
    "ch7-s20": ("be296731", s20),
    "ch7-s21": ("692e06f6", s21),
    "ch7-s22": ("423a78db", s22),
    "ch7-s23": ("8f5fe96b", s23),
    "ch7-s24": ("fb1137c6", s24),
    "ch7-s25": ("678e53a9", s25),
    "ch7-s26": ("9f849c0b", s26),
    "ch7-s27": ("fb957501", s27),
    "ch7-summary": ("6541f5fb", summary_),
}
