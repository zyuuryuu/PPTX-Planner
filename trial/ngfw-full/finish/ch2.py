"""第2章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.pipeline(), k.notes(0, 7, label_w=3.3, warn=5), gap=.05)


def s2(prs, d):
    k = K(prs, d)
    k.map("プレフィルタ")
    k.put(k.tree(0, [1, 2], 3, 4, ratio=[5, 4, 4], kinds=["warn", "main", "main"]), k.notes(5))


def s3(prs, d):
    k = K(prs, d)
    k.map("Security Intelligence")
    k.put(k.steps(0, 1, 3, last="main"), k.notes([2, 4]))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.grid(1, 5, col=0, pick=2), k.notes([0, 5]))


def s5(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.side(k.decide((0, "いいえ", "次のルールと照合", "はい"), (1, "はい", 1, "いいえ"), end=2), k.grid(3, 8, widths=[1.75, None]), ratio=.52), sizes=(17, 16, 15, 14))


def s6(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.grid(0, 4), k.notes([4, 5]))


def s7(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.grid(0, 6, col=0), k.notes(6))


def s8(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.notes(0), k.decide((1, "はい", "一致したルールの動作へ進む", "いいえ"), end=2), k.title("既定動作の選択肢"), k.cards(3, 6), k.notes(6), gap=.2)


def s9(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.notes(0), k.steps(1, 4, last="main", label_w=3.2))


def s10(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.rows(0, 4, widths=[4.2, None]), k.notes([4, 5]))


def s11(prs, d):
    k = K(prs, d)
    k.map("ファイル検査")
    k.put(k.flow(0, 3), k.notes([3, 4], warn=4))


def s12(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 5, last="main", ratio=[4, 3.6, 5, 3.6]), k.notes(5, 7))


def s13(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 3), k.notes(3, 7))


def s14(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.decide((1, "いいえ", 2, "はい"), (3, "はい", 3, "いいえ"), end=4), k.notes([0, 5, 6, 7]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch2-cover": ("a523d429", cover_),
    "ch2-s1": ("505edbca", s1),
    "ch2-s2": ("77d8c33a", s2),
    "ch2-s3": ("22294c8c", s3),
    "ch2-s4": ("13d594ad", s4),
    "ch2-s5": ("7e782ba7", s5),
    "ch2-s6": ("133fa175", s6),
    "ch2-s7": ("c2635e30", s7),
    "ch2-s8": ("4e56504d", s8),
    "ch2-s9": ("783ab8d9", s9),
    "ch2-s10": ("89b54135", s10),
    "ch2-s11": ("46104f1e", s11),
    "ch2-s12": ("4d57a1b6", s12),
    "ch2-s13": ("2fa3b45c", s13),
    "ch2-s14": ("dc4571ef", s14),
    "ch2-summary": ("8d250792", summary_),
}
