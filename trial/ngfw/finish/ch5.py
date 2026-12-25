"""第5章「調整の後の確認と見直し」の6枚。"""
from parts import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    s = page(prs, d, "イベントの件数や")
    row_note(s, TOP, .6, "比べる場面", P("大きな検査の変更", 20, True), label_w=1.6, inset=0)
    # 両端に変更の前と後、間に、両方で見る項目
    side, gap, y0 = 2.6, .6, 3.4
    x, w = L + side + gap, WIDTH - 2 * (side + gap)
    text(s, x, 2.9, w, .4, head("変更の前と後の両方で見る項目"), align=CENTER, anchor=MID)
    box(s, L, y0, side, BOTTOM - y0, P("前", 32, True), "plain")
    box(s, R - side, y0, side, BOTTOM - y0, P("後", 32, True), "main")
    items = ["イベントの件数", "アプリケーションの状態", "スループット", "Snort の資源の使用"]
    step = (BOTTOM - y0 + .15) / len(items)
    h = step - .15
    for i, t in enumerate(items):
        y = y0 + i * step
        line(s, L + side, y + h / 2, x, y + h / 2, TEAL, 2)
        line(s, x + w, y + h / 2, R - side, y + h / 2, TEAL, 2)
        box(s, x, y, w, h, P(t, 20, True), "focus")


def s2(prs, d):
    s = page(prs, d, "既定に戻し、")
    w = (WIDTH - LABEL) / 2
    table(s, TOP, [LABEL, w, w], [
        ["", "Revert to default", "ロールバック"],
        ["戻るもの", [P("ルールの動作", 20, True), P("システムの既定の動作に戻す", before=4)],
         [P("設定", 20, True), P("前の版に戻す", before=4),
          P("戻せるのは、現在の版より前の\v直近10版まで（7.7 版の文書）", 16, before=4)]],
    ], [.6, 1.6], pick=None)
    box(s, L, 4.5, WIDTH, .95, "", "warn")
    text(s, L + .15, 4.5, LABEL + w - .3, .95, head("ロールバックの影響", ORANGE), anchor=MID)
    text(s, L + LABEL + w + .1, 4.5, w - .15, .95, P("既存の接続が全て切れ、\vルーティングテーブルが\v初期化される（7.7 版の文書）", 15, True), anchor=MID)
    text(s, L + .15, 5.6, 4.2, .95, head("前もって用意するもの"), anchor=MID)
    text(s, L + 4.4, 5.6, WIDTH - 4.5, .95, "確かめたポリシーのバックアップと、\v文書にしたロールバックの手順（10.1 版の文書）", anchor=MID)


def s3(prs, d):
    s = page(prs, d, "復号の除外は、")
    lw = 3.6
    table(s, TOP, [lw, WIDTH - lw], [
        ["手動で有効にしたルール", [P("今も要るかを定期的に見直す（7.3 版）", 18, True),
                         P("独自に変えた設定は、ルールの更新で上書きされない（7.6 版）", 16, before=4)]],
        ["例外の登録と復号の除外", [P("定期的に見直し、要らなくなった登録を消す（10.1 版）", 18, True),
                         P("例外の登録の例:\vDo Not Block の登録、EVE の例外、URL の例外", 16, before=4)]],
        ["侵入、マルウェア、EVE、\vポートスキャンなどのイベント", P("誤検知と遮断の漏れの両方について見直す（10.1 版）", 18, True)],
    ], [1.4, 1.7, 1.3], header=False)


def s4(prs, d):
    s = page(prs, d, "アラートを出すルールは、")
    y, h, w = 2.6, 2.6, 5.0
    text(s, L, TOP, w, .4, head("報告するルール", size=16), anchor=MID)
    text(s, R - w, TOP, w, .4, head("報告先", size=16), anchor=MID)
    box(s, L, y, w, h, P("害のない通信で\vアラートを出すルール", 26, True), "plain")
    box(s, R - w, y, w, h, P("Cisco の\v技術サポート", 26, True), "main")
    arrow(s, L + w + .2, y + h / 2, R - w - .2, y + h / 2, width=5)
    text(s, L + w, y + h / 2 - .6, WIDTH - 2 * w, .4, head("報告", size=18), align=CENTER, anchor=MID)
    table(s, 5.6, [LABEL, WIDTH - LABEL], [["根拠の文書", P("2014年の技術文書", 18)]], [.85], header=False)


def summary_(prs, d):
    summary(prs, d, "前後を比べ、", cuts=[("前後を比べ、",), ("定期的に見直し、",)])


SLIDES = {
    "ch5-cover": ("b16abe1d", cover_),
    "ch5-s1": ("1eb6575c", s1),
    "ch5-s2": ("078cbd05", s2),
    "ch5-s3": ("93f273c9", s3),
    "ch5-s4": ("d59f9d94", s4),
    "ch5-summary": ("8bdabe65", summary_),
}
