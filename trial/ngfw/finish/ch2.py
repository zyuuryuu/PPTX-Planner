"""第2章「侵入イベントの誤検知の確かめ方」の7枚。"""
from parts import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    s = page(prs, d, "ネットワーク検出のデータ、")
    text(s, L + .15, TOP, LABEL - .25, 1.0, head("影響レベルの\v元になる情報"), anchor=MID)
    gap = .2
    w = (WIDTH - LABEL - 2 * gap) / 3
    for i, t in enumerate(["侵入のデータ", "ネットワーク検出の\vデータ", "脆弱性の情報"]):
        box(s, L + LABEL + i * (w + gap), TOP, w, 1.0, P(t, 18, True), "main", pad=.1)
    w = (WIDTH - LABEL) / 2
    table(s, 3.45, [LABEL, w, w], [
        ["", "Vulnerable になる条件の例", "Currently Not Vulnerable になる条件"],
        ["送信元か宛先の\vホスト", "ネットワークマップにある", "ネットワークマップにある"],
        [head("かつ、\v満たす条件"), "脆弱性が\vそのホストに対応付いている",
         [P("TCP や UDP では、\vポートが開いていない"), P("ICMP などでは、ホストが\vそのプロトコルを使っていない", before=6)]],
    ], [.6, .85, 1.6])


def s2(prs, d):
    s = page(prs, d, "ホストの情報が足りないと、")
    w, gap = 6.4, .9
    rx = L + w + gap
    text(s, L, TOP, w, .4, head("ホストの情報の不備"), anchor=MID)
    text(s, rx, TOP, R - rx, .4, head("影響レベル"), anchor=MID)
    rows = [(2.55, 1.15, [P("NetFlow のデータから加えたホスト"), P("OS の情報がない", 20, True, before=4)],
             P("影響レベルを\vVulnerable にできない", 20, True)),
            (3.85, 1.45, [P("送信元か宛先の、\v監視の対象のネットワークにあるホスト"), P("ネットワークマップにない", 20, True, before=4)],
             P("Unknown Target", 20, True))]
    for y, h, cause, result in rows:
        box(s, L, y, w, h, cause, "plain")
        box(s, rx, y, R - rx, h, result, "main")
        arrow(s, L + w + .1, y + h / 2, rx - .1, y + h / 2, width=4)
    table(s, 5.5, [w + gap, WIDTH - w - gap],
          [["受動的な検出でホストの情報が不正確なとき", P("機器の置き場所を見直す", 20, True)]], [1.05], header=False)


def s3(prs, d):
    s = page(prs, d, "機器を除き、")
    w, gap, h = 4.7, 1.6, 1.95
    rx, mid = L + w + gap, (TOP + BOTTOM) / 2
    text(s, L, mid - 1.65, w, .4, head("確かめる問い"), anchor=MID)
    box(s, L, mid - 1.2, w, 2.4, [
        P("イベントを検知した機器で、\vパケットの転送を\v無効にしているか", 20, True),
        P("（設定名は Transfer Packets）", 14, before=6)], "focus")
    outs = [(TOP, "いいえ", [P("パケットの情報が、\vパケットビューで見られる", 22, True),
                          P("イベントを起こしたルールに関わるパケットの情報", 14, before=6)], "main", TEAL),
            (BOTTOM - h, "はい", P("パケットビューに\vパケットの情報が入らない", 22, True), "warn", ORANGE)]
    for y, label, what, kind, color in reversed(outs):          # 共通の線は、後に引く青緑にする
        box(s, rx, y, R - rx, h, what, kind)
        elbow(s, L + w, mid, rx - .05, y + h / 2, color, 2.5)
        text(s, rx - .8, y + h / 2 - .45, .75, .4, head(label, color, 16), align=CENTER, anchor=MID)


def s4(prs, d):
    s = page(prs, d, "攻撃のほか、")
    w, gap = 4.6, 1.2
    rx, y0 = L + w + gap, TOP + .5
    text(s, rx, TOP, R - rx, .4, head("公式の文書が挙げる原因の候補"), anchor=MID)
    items = ["攻撃", "脆弱なサービス", "想定どおりのアプリケーションの動作", "スキャナ", "プロトコルの検出の問題", "変数の誤り"]
    step = (BOTTOM - y0 + .13) / len(items)
    h = step - .13
    mid = (y0 + BOTTOM) / 2
    trunk = L + w + gap / 2
    line(s, L + w, mid, trunk, mid, TEAL, 2)
    line(s, trunk, y0 + h / 2, trunk, BOTTOM - h / 2, TEAL, 2)
    for i, t in enumerate(items):
        y = y0 + i * step
        pick = t in ("想定どおりのアプリケーションの動作", "変数の誤り")
        line(s, trunk, y + h / 2, rx, y + h / 2, TEAL, 2)
        box(s, rx, y, R - rx, h, P(t, 18, pick), "main" if pick else "plain", align=LEFT, pad=.3)
    box(s, L, mid - 1.1, w, 2.2, [P("件数の多い侵入イベント", 22, True, WHITE),
                                  P("原因が候補のどれに当たるかを\v判断する", 18, color=WHITE, before=10)], "strong")


def s5(prs, d):
    s = page(prs, d, "理由だけで、")
    table(s, TOP, [LABEL, WIDTH - LABEL], [
        ["先に確かめること", P("ルールが反応する理由", 24, True)],
        ["確かめる画面", P("Unified Event Viewer の詳細", 20)],
    ], [1.2, 1.1], header=False)
    y, h, gap = 4.7, BOTTOM - 4.7, .2
    text(s, L + .15, y, LABEL - .25, h, head("直しが要るかを\v確かめる項目"), anchor=MID)
    w = (WIDTH - LABEL - 3 * gap) / 4
    for i, t in enumerate(["ポリシーの\v範囲", "変数", "アプリケーション\vの検出", "しきい値"]):
        box(s, L + LABEL + i * (w + gap), y, w, h, P(t, 16, True), "main", pad=.05)


def summary_(prs, d):
    summary(prs, d, "影響レベルだけで決めず、", cuts=[("手がかりにとどめ、",), ("件数の多い侵入イベントは、",)])


SLIDES = {
    "ch2-cover": ("cbb03c88", cover_),
    "ch2-s1": ("9c94060c", s1),
    "ch2-s2": ("33e34442", s2),
    "ch2-s3": ("71162bea", s3),
    "ch2-s4": ("b836ece4", s4),
    "ch2-s5": ("1a5a2c5c", s5),
    "ch2-summary": ("69ae05b6", summary_),
}
