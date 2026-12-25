"""第3章「侵入防御の調整の選び方」の9枚。"""
from pptx.enum.shapes import MSO_SHAPE_TYPE

from parts import *


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    s = page(prs, d, "以後の全ての検査を外し、")
    lw = 2.1
    w = (WIDTH - lw) / 2
    table(s, TOP, [lw, w, w], [
        ["", P("Fastpath", 20, True, WHITE), P("Trust", 20, True, WHITE)],
        ["設定する場所", P("プレフィルタ", 22), P("アクセス制御", 22)],
        ["外れるもの", P("以後の全ての検査と処理", 24, True), P("侵入の検査と\vネットワーク検出だけ", 24, True)],
    ], [.7, 1.2, 1.85])
    row_note(s, 6.05, .5, "対象の版", P("7.7 版", 15, color=GRAY, align=CENTER), label_w=lw)      # 2つの列に共通


def s2(prs, d):
    s = page(prs, d, "Fastpath は、信頼でき、")
    gap = .95
    w = (WIDTH - 2 * gap) / 3
    x = [L + i * (w + gap) for i in range(3)]
    y, h, ly = 2.5, 1.45, 5.1
    for i, (label, what, kind) in enumerate([
            ("はじめの条件", P("信頼できる通信か", 20, True), "focus"),
            ("もう一方の条件", P("セキュリティ機能の\v効果がない通信か", 20, True), "focus"),
            ("両方が「はい」の場合", P("Fastpath を設定する", 20, True, WHITE), "strong")]):
        text(s, x[i], TOP, w, .35, head(label), anchor=MID)
        box(s, x[i], y, w, h, what, kind, pad=.1)
        if i:
            arrow(s, x[i] - gap + .05, y + h / 2, x[i] - .05, y + h / 2)
            text(s, x[i] - gap, y + h / 2 - .42, gap - .1, .35, P("はい", 15, True, TEAL), CENTER, MID)
    for i in (0, 1):
        cx = x[i] + w / 2
        arrow(s, cx, y + h + .04, cx, ly - .04, GRAY)
        text(s, cx + .15, y + h, 1.0, ly - y - h, P("いいえ", 15, True, GRAY), anchor=MID)
    box(s, L, ly, 2 * w + gap, BOTTOM - ly, [
        head("どちらかが「いいえ」の場合", GRAY), P("公式の文書が示す Fastpath の対象に当たらない", 20, before=6)], "plain")
    text(s, x[2], y + h + .2, w, .8, [head("設定できる通信の例"), P("スキャナの通信", 18, before=3)], anchor=UP)
    text(s, x[2], ly, w, .8, [head("対象の版"), P("7.7 版", 15, color=GRAY, before=3)], anchor=UP)


def s3(prs, d):
    s = page(prs, d, "Alert は侵入イベントを残し、")
    a, b = 3.0, 3.0
    table(s, TOP, [a, b, WIDTH - a - b], [
        [P("ルールの動作", 16, True, WHITE), "侵入イベント", "通信の扱い"],
        [P("Alert", 22, True), P("残す", 24, True, TEAL), P("パケットも接続も落とさない", 20)],
        [P("Disable", 22, True), P("残さない", 22), P("そのルールで通信を照合しない", 20)],
        [[P("Pass", 22, True), P("（自作のルールだけ）", 15)], P("残さない", 22),
         P("以後の Snort のルールで評価せずに、\vパケットを通す", 20)],
    ], [.6, 1.25, 1.25, 1.35])


def s4(prs, d):
    s = page(prs, d, "しきい値と抑制は侵入イベントを減らす設定で、")
    lw = 1.3
    w = (WIDTH - lw) / 2
    old = P("（2014年の文書）", 14, color=GRAY)
    table(s, TOP, [lw, w, w], [
        ["", "しきい値", "抑制"],
        ["働き", [P("侵入イベントの件数を減らす", 20, True), old], [P("侵入イベントが出なくなる", 20, True), old]],
        ["参考と\v注意",
         [head("参考: Snort 3 の固定の全体のしきい値", GRAY, 14),
          P("ルールと宛先の IP アドレスの組ごとに、\v60秒に1件まで。値は変えられない\v（7.2 版の時点）。", 16, before=3)],
         [head("抑制の注意", ORANGE, 14),
          P("通信を落とすルールは働き続ける。\v侵入イベントを出さないまま、通信を\v落とす場合がある（2014年の文書）。", 16, before=3)]],
    ], [.5, 1.0, 1.6])
    y, h = 5.45, 1.1
    box(s, L, y, WIDTH, h, "", "warn")
    text(s, L + .15, y, 3.6, h, head("ルールごとの\vしきい値と抑制の注意", ORANGE), anchor=MID)
    text(s, L + 3.75, y, WIDTH - 3.9, h, [P("ルールごとの設定で、全てのポリシーに効く", 20, True),
                                         P("（Snort 3、7.2 版の時点）", 14, color=GRAY, before=2)], anchor=MID)


def section_(prs, d):
    s = summary(prs, d, "Disable は検知を、", cuts=[
        ("以後の全ての検査を外し、",), ("Fastpath は、信頼でき、",),
        ("Alert は侵入イベントを残し、",), ("侵入イベントを減らす設定で、",)])
    s.placeholders[0].left = Inches(L + 1.45)       # 札が短いため、題との間を詰める
    for sh in s.shapes:                             # 4段に積むため、行の間を詰めて、箱の上下に空きを作る
        if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
            sh.text_frame.paragraphs[0].line_spacing = 1.15


def s5(prs, d):
    s = page(prs, d, "ルールを適切なアプリケーションか")
    box(s, L, TOP, WIDTH, 1.1, P("いちばん狭い変更を選ぶ", 28, True, WHITE), "strong")
    table(s, 3.4, [LABEL, WIDTH - LABEL], [
        ["狭い変更の例", P("ルールを、適切なアプリケーションか\vネットワークに限る", 22)],
        ["アクセス制御で\v範囲を分ける仕組み", P("Allow か Interactive Block のルールごとに、\v一つの侵入ポリシーを割り当てられる（7.7 版）", 18)],
        ["調整の目的", P("検知の範囲を弱めずに、誤検知を減らす", 22)],
    ], [1.1, 1.1, .9], header=False)


def s6(prs, d):
    s = page(prs, d, "検査なしで通す場合の設定を、")
    lw = 1.6
    w = (WIDTH - lw) / 2
    table(s, TOP, [lw, w, w], [
        ["", [P("2014年の技術文書", 16, True, WHITE), P("（2014-07-10）", 14, False, WHITE)],
         [P("新しい文書", 16, True, WHITE), P("（10.1 版）", 14, False, WHITE, note=14)]],
        ["勧める場面", "信頼する通信を検査なしで通す場合", "調整で変更を選ぶ場合"],
        ["勧める設定、\v変更", P("侵入ポリシーを付けない\vTrust か Allow", 20, True),
         [P("いちばん狭い変更", 20, True), P("例は、適切なアプリケーションか\vネットワークにルールを限ること", 16, before=3)]],
    ], [.75, .8, 1.4])
    y, h = 5.15, .9
    box(s, L, y, WIDTH, h, "", "plain")
    text(s, L + .15, y, 2.6, h, head("「検査なし」の範囲"), anchor=MID)
    text(s, L + 2.75, y, WIDTH - 2.9, h, [
        P("2014年の文書の言い方。", 15),
        P("7.7 版の文書では、Trust で外れるのは侵入の検査とネットワーク検出だけ。", 15, before=2)], anchor=MID)
    text(s, L + .15, 6.08, 2.6, .5, head("この資料が\v基本とする勧め", size=14), anchor=MID)
    text(s, L + 2.75, 6.08, WIDTH - 2.9, .5, P("新しい文書の、いちばん狭い変更", 18, True), anchor=MID)


def summary_(prs, d):
    summary(prs, d, "方法ごとの影響を比べ、", cuts=[("Disable は検知を、",), ("検査なしで通す場合の設定を、",)])


SLIDES = {
    "ch3-cover": ("03214c75", cover_),
    "ch3-s1": ("73da8cef", s1),
    "ch3-s2": ("bd166c73", s2),
    "ch3-s3": ("e7f9322f", s3),
    "ch3-s4": ("23373365", s4),
    "ch3-1-summary": ("c81d2023", section_),
    "ch3-s5": ("a7abefe6", s5),
    "ch3-s6": ("0226c70d", s6),
    "ch3-summary": ("3df5de13", summary_),
}
