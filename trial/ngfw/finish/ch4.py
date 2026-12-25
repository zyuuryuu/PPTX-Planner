"""第4章「侵入防御のほかの誤検知の減らし方」の12枚。"""
from parts import *


def big(t, size=20, color=INK, **k):
    return P(t, size, True, color, **k)


def flow(s, y, h, steps, gap=.55):
    """左から右への手順。steps は (見出し, 文, 箱の種類)。見出しは箱の上に置く。"""
    w = (WIDTH - gap * (len(steps) - 1)) / len(steps)
    for i, (label, what, kind) in enumerate(steps):
        x = L + i * (w + gap)
        text(s, x, y, w, .4, head(label), anchor=MID)
        box(s, x, y + .45, w, h - .45, what, kind, pad=.1)
        if i:
            arrow(s, x - gap + .05, y + .45 + (h - .45) / 2, x - .05, y + .45 + (h - .45) / 2, width=3)


def cover_(prs, d):
    cover(prs, d)


def s1(prs, d):
    s = page(prs, d, "監視モードで始め、")
    row_note(s, TOP, .8, "EVE（Encrypted Visibility\vEngine）の働き", "暗号化された通信を復号せずに分析し、\vアプリケーションや疑わしい接続を見分ける", label_w=3.6)
    flow(s, 3.1, 2.2, [
        ("最初", big("監視モードで始める"), "main"),
        ("次に見直す項目", [P("プロセス名", 20), P("脅威の信頼度", 20, before=4), P("誤検知", 20, before=4)], "main"),
        ("見直した後", big("保護モードに移す", color=WHITE), "strong")])
    y, h = 5.6, .95
    box(s, L, y, WIDTH, h, "", "plain")
    text(s, L + .15, y, 3.6, h, head("遮断のしきい値が\vVery High のとき"), anchor=MID)
    text(s, L + 3.8, y, WIDTH - 3.95, h, "悪意があると検知し、\v脅威の信頼度が 99% 以上の通信を遮断する", anchor=MID)


def s2(prs, d):
    s = page(prs, d)
    gap = .4
    w = (WIDTH - gap) / 2
    for i, (label, what) in enumerate((("例外の範囲", "狭く保つ"), ("例外の理由", "書く"))):
        box(s, L + i * (w + gap), 1.75, w, 1.35, [head(label, size=16), big(what, 26, before=4)], "main")
    lw = 2.9
    table(s, 3.4, [lw, WIDTH - lw], [
        ["誤って遮断した\v通信の加え方", "Unified Events の Reason 列で Encrypted Visibility Block を開く。\vAdd EVE exception rule を選ぶ（10.1 版）。"],
        ["例外リストを使える版", "Threat Defense 7.6.0 版以降"],
        ["例外リストが効く先", "Management Center 10.x では、\vEVE を使う全てのアクセス制御ポリシーに共通"],
    ], [1.15, .85, 1.15], header=False)


def s3(prs, d):
    s = page(prs, d, "感度 Medium で始め、")
    y, h, gap = 2.6, 2.35, .7
    w = (WIDTH - 2 * gap) / 3
    x2, x3 = L + w + gap, L + 2 * (w + gap)
    half = (h - .25) / 2
    for x, label in ((L, "最初"), (x2, "次に確かめること"), (x3, "両方が済んだ後")):
        text(s, x, TOP, w, .4, head(label), anchor=MID)
    box(s, L, y, w, h, [big("検出モードと\v既定の感度 Medium で\v始める")], "main", pad=.1)
    for i, what in enumerate(("イベントの件数が\v正確になったか", "誤検知に対処したか")):
        by = y + i * (half + .25)
        box(s, x2, by, w, half, P(what, 18), "main", pad=.1)
        arrow(s, L + w + .08, by + half / 2, x2 - .08, by + half / 2, width=3)
        arrow(s, x2 + w + .08, by + half / 2, x3 - .08, by + half / 2, width=3)
    box(s, x3, y, w, h, big("防御モードへ移す", color=WHITE), "strong", pad=.1)
    y, h = 5.3, 1.25
    box(s, L, y, WIDTH, h, "", "warn")
    text(s, L + .15, y, 3.0, h, head("防御モードの前に\v決めること", ORANGE), anchor=MID)
    text(s, L + 3.3, y, WIDTH - 3.45, h, [
        P("遮断の期間（既定の3600秒を推奨）", bullet=True), P("手動で遮断を解く手順", bullet=True, before=4)], anchor=MID)


def s4(prs, d):
    s = page(prs, d, "下げると抑えられるが、")
    w, gap = 5.4, WIDTH - 10.8
    rx = R - w
    y, h = 2.6, BOTTOM - 2.6
    half = (h - .2) / 2
    text(s, L, TOP, w, .4, head("感度 Medium", GRAY, 18), anchor=MID)
    text(s, rx, TOP, w, .4, head("感度 Low", TEAL, 18), anchor=MID)
    box(s, L, y, w, h, [head("誤検知", GRAY, 16), big("とても活発なホストで\v起こる場合がある", 22, before=6),
                        P("例は、NAT の機器やプロキシ。", 18, before=12)], "plain")
    box(s, rx, y, w, half, [head("誤検知", size=16), big("抑えられる", 24, before=6)], "main")
    box(s, rx, y + half + .2, w, half, [head("見逃し", ORANGE, 16), P("遅いスキャンなど、", 18, before=4),
                                        big("一部のポートスキャンを\v見逃す場合がある", 20)], "warn")
    arrow(s, L + w + .15, y + h / 2, rx - .15, y + h / 2, width=5)


def s5(prs, d):
    s = page(prs, d, "通信が想定される、")
    w = WIDTH / 2
    table(s, TOP, [w, w], [
        [P("Ignore Scanner", 18, True, WHITE), P("Ignore Target", 18, True)],
        [[head("加えるもの"), big("確認済みの信頼できる送信元だけ", 20, before=4), P("例は、認められたスキャナ、DNS サーバ、\vWeb プロキシ。", 18, before=6)],
         [head("加えるもの"), P("ポートスキャンの検出を抑える\vホストかネットワーク", 20, before=4)]],
        [[head("使う場面"), P("スキャンに似た通信が想定される場合", 20, before=4)],
         [head("使い方", ORANGE), P("検出を抑えるため、控えめに使う", 20, before=4)]],
    ], [.65, 2.15, 1.65], first=False, pick=0)


def s6(prs, d):
    s = page(prs, d, "独自のフィードは、")
    lw = 2.9
    table(s, TOP, [lw, WIDTH - lw], [
        ["Security Intelligence\vの働き", "悪意があると分かっている IP アドレス、URL、ドメインの接続を、\v深い検査の前に遮断するか監視する"],
        ["対象", big("新しいか信頼度の低い独自のフィード", 18)],
    ], [1.05, .75], header=False)
    flow(s, 4.2, BOTTOM - 4.2, [("最初", big("監視だけの設定で\v始める"), "main"), ("次", big("一致を見直す"), "main"),
                                ("見直した後", big("遮断にする", color=WHITE), "strong")])


def s7(prs, d):
    s = page(prs, d, "確認済みの例外だけを ")
    w, gap = 5.4, .75
    rx, rw = L + w + gap, WIDTH - w - gap
    y1, h, y2, end = 2.5, 1.0, 4.2, 5.2
    text(s, L, TOP, w, .4, head("最初"), anchor=MID)
    box(s, L, y1, w, h, P("誤って遮断した通信が、\v確認済みの例外かを確かめる", 18), "main", pad=.1)
    text(s, L, y2 - .4, 1.0, .4, head("次"), anchor=MID)
    box(s, L, y2, w, h, P("確認済みの例外だけを\vDo Not Block に加える", 18, True, WHITE), "strong", pad=.1)
    arrow(s, L + w / 2, y1 + h + .05, L + w / 2, y2 - .05, width=3)
    text(s, rx, TOP, rw, .4, head("加えた結果"), anchor=MID)
    box(s, rx, y1, rw, end - y1, [big("Block のリストによる\v遮断が免除される", 22), P("自動で信頼も Fastpath もしない。", 18, before=14)], "focus")
    arrow(s, L + w + .08, y2 + h / 2, rx - .08, y2 + h / 2, width=3)
    row_note(s, 5.5, 1.05, "残る遮断", "アクセス制御で評価され、\vほかのセキュリティ機能に遮断される場合がある", warn=True)


def s8(prs, d):
    s = page(prs, d, "URL は遮断し、")
    w = WIDTH / 2
    table(s, TOP, [w, w], [
        [P("Untrusted", 18, True, WHITE), P("Questionable", 18, True)],
        [[head("遮断の扱い"), big("遮断することが勧められている", 22, before=4)],
         [head("遮断の扱い"), big("厳しい方針の組織だけで遮断する", 22, before=4)]],
        [[head("意味"), P("特に悪い、悪意のある、または\v望ましくない動作を示す評価", 20, before=4)],
         [head("遮断を限る理由", ORANGE), P("遮断すると誤検知を増やす場合がある", 20, before=4)]],
    ], [.65, 1.8, 2.0], first=False, pick=0)


def s9(prs, d):
    s = page(prs, d, "一般のルールより上に置き、")
    lw = 1.6
    w = (WIDTH - lw) / 2
    hs = [.6, 1.35, 2.5]
    t = table(s, TOP, [lw, w, w], [
        ["", P("例外のルール", 18, True, WHITE), P("異議の申し立て", 18, True, WHITE)],
        ["使う場面", P("URL の手動の指定で\v例外を作るとき", 20), P("Talos が付けた分類や評価に\v同意できないとき", 20)],
        ["行う操作", big("例外のルールを、該当する\v一般のルールより上に置く", 20), big("分類や評価への\v異議を申し立てる", 20)],
    ], hs).table
    y = TOP + hs[0] + hs[1]
    for c in (1, 2):                                    # 左のセルの下に、ルールの上下の図を置く
        t.cell(2, c).vertical_anchor = UP
        t.cell(2, c).margin_top = Inches(.2)
    box(s, L + lw + .15, y + 1.1, w - .5, .55, P("例外のルール", 16, True, WHITE), "strong", pad=.1)
    box(s, L + lw + .15, y + 1.72, w - .5, .55, P("該当する一般のルール", 16), "plain", pad=.1)


def s10(prs, d):
    s = page(prs, d, "害のないファイルは、")
    row_note(s, TOP, .6, "対象", "判定が誤りだと分かっている、害のないファイル", label_w=.9, inset=0)
    y, w = 3.4, 3.8
    h = BOTTOM - y
    mx, mw = L + w + .15, WIDTH - 2 * w - .3
    text(s, L, 2.95, w, .4, head("上書きの前", GRAY, 16), anchor=MID)
    text(s, R - w, 2.95, w, .4, head("上書きの後", TEAL, 16), anchor=MID)
    box(s, L, y, w, h, big("AMP クラウドの\v誤った判定が\v付いている", 22), "plain")
    box(s, R - w, y, w, h, big("クリーンの判定\vとして扱う", 24), "main")
    mid = y + h / 2
    text(s, mx, y, mw, h / 2 - .2, [head("行う操作", size=16), big("ファイルの SHA-256 の値を\vクリーンリストに加える", 18, before=4)], align=CENTER, anchor=DOWN)
    arrow(s, mx + .05, mid, mx + mw - .05, mid, width=5)


def summary_(prs, d):
    summary(prs, d, "監視か検出だけで始め、", cuts=[("保護モードに移し、",), ("見逃しに注意し、",), ("監視だけで始め、",), ("遮断を基本とし、",)])


SLIDES = {
    "ch4-cover": ("42c8f8a4", cover_),
    "ch4-s1": ("8f52a369", s1),
    "ch4-s2": ("7a0ed1c1", s2),
    "ch4-s3": ("6c255f7f", s3),
    "ch4-s4": ("a68bc495", s4),
    "ch4-s5": ("c0410afa", s5),
    "ch4-s6": ("57fb6da7", s6),
    "ch4-s7": ("01c26c28", s7),
    "ch4-s8": ("589ba94d", s8),
    "ch4-s9": ("8cea45a0", s9),
    "ch4-s10": ("d7325c69", s10),
    "ch4-summary": ("c2217300", summary_),
}
