"""第2章の組み立て。work/gen/layout.txt から書いた。"""
from blocks import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 2, 3), k.notes(1, 4, 5, 6, warn=5))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.tree(0, [1, 2], 3, 4, ratio=[5, 4, 4], kinds=["warn", "main", "main"]), k.notes(5))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 1, 3, last="main"), k.notes([2, 4]))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.grid(1, 5, col=0, pick=2), k.notes([0, 5]))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.side(k.decide((0, "いいえ", "次のルールに照らす", "はい"), (1, "はい", 1, "いいえ"), end=2), k.grid(3, 8, widths=[1.75, None]), ratio=.52), sizes=(17, 16, 15, 14))


def s6(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 4), k.notes([4, 5]))


def s7(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, col=0), k.notes(6))


def s8(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.decide((1, "はい", "一致したルールの動作へ進む", "いいえ"), end=2), k.title("既定の動作の選択肢"), k.cards(3, 6), k.notes(6), gap=.2)


def s9(prs, d):
    k = K(prs, d)
    k.put(k.notes(0), k.steps(1, 4, last="main", label_w=3.2))


def s10(prs, d):
    k = K(prs, d)
    k.put(k.rows(0, 4, widths=[4.2, None]), k.notes([4, 5]))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes([3, 4], warn=4))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 5, last="main", ratio=[4, 3.6, 5, 3.6]), k.notes(5, 7))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes(3, 7))


def s14(prs, d):
    k = K(prs, d)
    k.put(k.decide((1, "いいえ", 2, "はい"), (3, "はい", 3, "いいえ"), end=4), k.notes([0, 5, 6, 7]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch2-cover": ("270b130f", cover_),
    "ch2-s1": ("6b3b6bae", s1),
    "ch2-s2": ("46ede898", s2),
    "ch2-s3": ("80394405", s3),
    "ch2-s4": ("e4fbffdc", s4),
    "ch2-s5": ("3ee74fcd", s5),
    "ch2-s6": ("e528bdf3", s6),
    "ch2-s7": ("39fd671b", s7),
    "ch2-s8": ("752c31fc", s8),
    "ch2-s9": ("5875901d", s9),
    "ch2-s10": ("ac28c4c5", s10),
    "ch2-s11": ("e1c0ac27", s11),
    "ch2-s12": ("c789be22", s12),
    "ch2-s13": ("dcebdade", s13),
    "ch2-s14": ("f2023736", s14),
    "ch2-summary": ("8d741d83", summary_),
}
