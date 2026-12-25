"""第1章「調整の前に整える土台」の7枚。"""
from parts import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    s = page(prs, d, "公式の文書が推奨する ")
    row_note(s, TOP, .85, "基本ポリシー", "付属のポリシーで、保護の強さと接続のしやすさの釣り合いが\vそれぞれ違う（7.3 版）")
    w = (WIDTH - LABEL) / 2
    table(s, 3.15, [LABEL, w, w], [
        ["", "Balanced Security and Connectivity", "Maximum Detection"],
        ["推奨の範囲", P("推奨される基本ポリシー（10.1 版）", 20, True), P("検知の範囲の試験と、\vパッシブの構成でだけ推奨（10.1 版）", 17)],
    ], [.6, 1.5], pick=1)
    row_note(s, 5.5, 1.0, "選ぶときの注意", "有効なルールの多い基本ポリシーほど、導入後に誤検知を減らす調整が\v多く要る見込み（7.3 版）", warn=True)


def s2(prs, d):
    s = page(prs, d, "既定の any から、")
    row_note(s, TOP, .7, "変数", "ルールが検査する IP アドレスやポートなどを指すもの（7.3 版）", label_w=.9, inset=0)
    y, h, w = 3.5, 3.05, 5.2
    text(s, L, 3.0, w, .4, head("HOME_NET の変更の前の値", GRAY, 16), anchor=MID)
    text(s, R - w, 3.0, w, .4, head("HOME_NET の変更の後の値", TEAL, 16), anchor=MID)
    box(s, L, y, w, h, [P("any", 40, True), P("既定値", 18), P("誤検知を増やす場合がある（7.3 版）", 18, True, ORANGE, before=14)], "plain")
    box(s, R - w, y, w, h, [P("ファイアウォールが\v守るネットワーク", 26, True), P("（10.1 版）", 18, before=6)], "main")
    arrow(s, L + w + .2, y + h / 2, R - w - .2, y + h / 2, width=5)


def s3(prs, d):
    s = page(prs, d, "公式の文書により、")
    lw = 1.3
    w = (WIDTH - lw) / 2
    table(s, TOP, [lw, w, w], [
        ["", [P("10.1 版の文書", 16, True, WHITE), P("Threat Protection Best Practices", 14, False, WHITE)],
         [P("7.3 版の文書", 16, True, WHITE), P("Intrusion Policy", 14, False, WHITE)]],
        ["案内", P("避ける", 22, True), P("条件付きで検討する", 22, True)],
        ["内容", "HOME_NET のほかの変数は、\v値を変えないことを推奨", "内部の機器で誤検知が多すぎる場合は、\vEXTERNAL_NET から HOME_NET を\v除くことを検討"],
    ], [.75, .7, 1.4])
    y, h = 5.1, .85
    box(s, L, y, WIDTH, h, "", "plain")
    text(s, L + .15, y, 4.0, h, [head("any のままにしたとき"), P("（7.3 版の文書）", 14)], anchor=MID)
    text(s, L + 4.3, y, 7.4, h, [P("検知漏れはもっとも起こりにくい。", 17), P("誤検知は増える見込み。", 17, True, ORANGE, before=2)], anchor=MID)
    text(s, L + .15, 6.05, 4.0, .5, head("この資料が基本とする案内"), anchor=MID)
    text(s, L + 4.3, 6.05, 7.4, .5, P("新しい 10.1 版の文書", 18, True), anchor=MID)


def s4(prs, d):
    s = page(prs, d, "代表的なホストの情報を")
    # 左に手順の流れ、右に、その手順で確かめることと、推奨ルールの働き
    lw, x, w = 1.75, L + 1.75, 4.15
    rx = x + w + .35
    steps = [(TOP, 1.95, "最初に行うこと", "ネットワーク検出で、\v代表的なホストの情報を\v集める（10.1 版）", "main"),
             (4.31, .8, "次に行うこと", P("推奨ルールを実行する", 18, True, WHITE), "strong"),
             (5.37, .5, "次に見直すもの", "推奨ルールが示す変更の案（10.1 版）", "main"),
             (6.13, .5, "最後に行うこと", "変更を適用する", "main")]
    for i, (y, h, label, what, kind) in enumerate(steps):
        text(s, L, y, lw - .1, h, head(label, size=14), anchor=MID)
        box(s, x, y, w, h, P(what, 16) if isinstance(what, str) else what, kind, pad=.1)
        if i:
            arrow(s, x + w / 2, steps[i - 1][0] + steps[i - 1][1] + .02, x + w / 2, y - .02)
    text(s, rx, TOP, R - rx, 1.95, [
        head("最初に確かめること"),
        P("ネットワーク検出のルールが、ホストを検出する設定か\v（既定のルールはアプリケーションだけを検出）", 14, bullet=True, before=2),
        P("境界の機器だけの構成ではないか\v（内部の通信が十分に見えず、\v正確なホストの情報を得られないおそれがある、7.3 版）", 14, bullet=True, before=4),
    ], anchor=MID)
    text(s, rx, 4.31, R - rx, .8, [head("推奨ルールの働き"), P("ホストの情報から、環境に当てはまるルールを決める", 14, before=2)], anchor=MID)
    line(s, rx - .17, TOP, rx - .17, TOP + 1.95, RULE, 1.25)
    line(s, rx - .17, 4.31, rx - .17, 5.11, RULE, 1.25)


def s5(prs, d):
    s = page(prs, d, "検知モードで Block のルールを")
    gap = .55
    w = (WIDTH - 2 * gap) / 3
    steps = [("最初に行うこと", "侵入ポリシーの編集画面の\vMode で、検知モードを選ぶ", "main"),
             ("次に行うこと", "出たアラートから、誤検知の\v多いルールを見つける", "main"),
             ("最後に行うこと", P("防御モードを選ぶ", BODY, True, WHITE), "strong")]
    for i, (label, what, kind) in enumerate(steps):
        x = L + i * (w + gap)
        text(s, x, TOP, w, .4, head(label), anchor=MID)
        box(s, x, 2.55, w, 1.3, P(what, 16) if isinstance(what, str) else what, kind, pad=.1)
        if i:
            arrow(s, x - gap + .05, 3.2, x - .05, 3.2, width=3)
    table(s, 4.3, [LABEL, WIDTH - LABEL], [
        ["検知モードの働き", P("Block のルールに一致しても、アラートだけを出し、接続は残す", 20)],
        ["防御モードの働き", P("Block のルールに一致すると、アラートを出し、接続を落とす", 20)],
    ], [1.1, 1.1], header=False)


def summary_(prs, d):
    summary(prs, d, "ホストの情報を整え、", cuts=[("ネットワークを設定し、",), ("推奨ルールを使い、",)])


SLIDES = {
    "ch1-cover": ("d1e92e47", cover_),
    "ch1-s1": ("9958b63c", s1),
    "ch1-s2": ("6744f0e9", s2),
    "ch1-s3": ("8bccb6fe", s3),
    "ch1-s4": ("9e57bc8e", s4),
    "ch1-s5": ("a301245e", s5),
    "ch1-summary": ("63c3e197", summary_),
}
