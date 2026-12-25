"""第7章の組み立て。work/gen/layout.txt から書いた。"""
from figs import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    k = K(prs, d)
    k.put(k.scope((0, 1), (2, 3), (4, 5), (6, 7), (8, 9)), k.notes(10))


def s2(prs, d):
    k = K(prs, d)
    k.put(k.flow(0, 5, ratio=[2.4, 3.2, 3.8, 2.4]), k.notes(5))


def s3(prs, d):
    k = K(prs, d)
    k.put(k.grid(0, 6, pick=2), k.notes(6))


def s4(prs, d):
    k = K(prs, d)
    k.put(k.steps(0, 3))


def s5(prs, d):
    k = K(prs, d)
    k.put(k.title("監査ログ（変更の記録）で確認できる項目"), k.cards(0, 3, names=False), k.notes([3, 4], warn=3))


def s6(prs, d):
    k = K(prs, d)
    k.map("プレフィルタ")
    k.put(k.notes(0), k.decide((1, "いいえ", 4, "はい"), (2, "いいえ", "Fastpath を使わない", "はい"), end=3), k.notes(5))


def s7(prs, d):
    k = K(prs, d)
    k.map("プレフィルタ")
    k.put(k.pipeline(block=(), detail=False), k.notes(0), k.flow(1, 4, last="warn"), k.notes(4), gap=.12)


def s8(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.notes(0), k.grid(1, 9))


def s9(prs, d):
    k = K(prs, d)
    k.map("アクセス制御")
    k.put(k.steps(0, 4), k.notes([4, 5]))


def s10(prs, d):
    k = K(prs, d)
    k.map("プレフィルタ")
    k.put(k.steps([0, 2, 3, 4, 5, 6], label_w=3.4), k.notes([1, 7], label_w=3.4))


def s11(prs, d):
    k = K(prs, d)
    k.put(k.panels([0, 1], [2, 3]), k.notes(4))


def s12(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.notes(0), k.layers(1, 2, 3, 4), k.notes(5))


def s13(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.steps(0, 3, last="main"), k.notes(3))


def s14(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.steps(0, 5), k.notes(5, 8))


def s15(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.flow(0, 3, last="warn"))


def s16(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.notes(0), k.panels([1, 2], [3], kinds=["main", "plain"]), k.notes([4, 5]))


def s17(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.notes(0), k.grid(1, 7))


def s18(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.dots([("設定なし", range(1, 8), None), ("しきい値", (1,), None), ("抑制", (), None)], row=.4), k.grid(0, 6))


def s19(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.fan("侵入ルールへの設定", ["侵入ポリシー"] * 3, [0, 1]), k.notes(2))


def s20(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.notes(0), k.panels([1, 2], kinds=["warn"]), k.notes(3))


def s21(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.panels([0, 1], [2, 3, 4], kinds=["main", "plain"]))


def s22(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.dots([("Limit", (1, 2, 3), 0), ("Threshold", (3, 6), 1), ("Both", (3,), 2)], title="例: 指定の件数を3件とした場合"), k.notes(3, 7), gap=.15)


def s23(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.steps(0, 2, last="main"), k.notes(2, 8, label_w=3.4, key=lambda i: ["設定: ", "設定: ", "設定: ", "解除: ", "解除: ", ""][i - 2] + k.name(i)))


def s24(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.steps(0, 5), k.notes(5, 8, label_w=3.4), gap=.1)


def s25(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.panels([0, 1], [2, 3, 4]))


def s26(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.grid(0, 4, pick=2), k.notes([4, 5], warn=5))


def s27(prs, d):
    k = K(prs, d)
    k.map("侵入検査")
    k.put(k.flow(0, 3, last="warn"), k.notes([3, 4]))


def summary_(prs, d):
    shut(prs, d)


SLIDES = {
    "ch7-cover": ("a1125f22", cover_),
    "ch7-s1": ("cbe63967", s1),
    "ch7-s2": ("e9dc2ed1", s2),
    "ch7-s3": ("ebcf0ea3", s3),
    "ch7-s4": ("cc3df56a", s4),
    "ch7-s5": ("f0fafa61", s5),
    "ch7-s6": ("2053516e", s6),
    "ch7-s7": ("c583015d", s7),
    "ch7-s8": ("ed730ce6", s8),
    "ch7-s9": ("cc274d02", s9),
    "ch7-s10": ("c48e35be", s10),
    "ch7-s11": ("e127b948", s11),
    "ch7-s12": ("2fce435f", s12),
    "ch7-s13": ("3dc0a133", s13),
    "ch7-s14": ("d0400600", s14),
    "ch7-s15": ("39bb0ee7", s15),
    "ch7-s16": ("c41649d9", s16),
    "ch7-s17": ("fd72972f", s17),
    "ch7-s18": ("9b56a331", s18),
    "ch7-s19": ("4237f06f", s19),
    "ch7-s20": ("381a1283", s20),
    "ch7-s21": ("9ba0ee60", s21),
    "ch7-s22": ("b941d715", s22),
    "ch7-s23": ("fcd3f504", s23),
    "ch7-s24": ("7aa6f1dd", s24),
    "ch7-s25": ("929fb3fb", s25),
    "ch7-s26": ("c7df125e", s26),
    "ch7-s27": ("0727c7e8", s27),
    "ch7-summary": ("f44aae3e", summary_),
}
