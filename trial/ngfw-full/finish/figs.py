"""この資料だけの図。検査の段階、機器のつなぎ方、侵入ルールなど、題材の中身を描く。共通の部品は tools/finish_kit/figures.py にある。"""
from figures import *
from figures import K as _K
from figures import EM_, LEFT, RIGHT, Block, dashed, dot, label, paras, tall, wrap  # noqa: F401
from parts import *

STAGES = ["プレフィルタ", "Security Intelligence", "アクセス制御", "ファイル検査", "侵入検査"]


class K(_K):
    def map(self, *now):
        """右上の案内。検査の段階のうち、このスライドが扱うものを塗る。"""
        t = self.s.placeholders[0]
        t.left, t.top, t.width, t.height = (Inches(v) for v in (L, .42, 5.2, .4))
        ws = [.95, 1.75, .95, .95, .75]
        x = R - sum(ws) - .16
        label(self.s, x - .95, .46, .9, .32, "検査の段階", 11, GRAY, False, RIGHT)
        for n, (t, w) in enumerate(zip(STAGES, ws)):
            on = t in now
            box(self.s, x, .46, w, .32, P(t, 10.5, on, WHITE if on else GRAY), "strong" if on else "plain", pad=.02)
            x += w + .04

    def dots(self, rows, title="例: 同じ侵入ルールへの一致が続く場合", **kw):
        return super().dots(rows, title, "記録するイベント", "記録しない", "指定の時間内", **kw)

    def moments(self, lanes):
        return super().moments(lanes, "接続の開始", "接続の終了", "記録")

    def pipeline(self, block=(0, 1, 2), detail=True):
        """通信が段階を順に通る図。上に Fastpath の近道、下に遮断を描く。"""
        def draw(x, y, w, h, z):
            s, m = self.s, y + 1.15
            bh, end = .95, 1.15
            box(s, x, m - .3, end, .6, P("通信", 15, True), "line")
            box(s, x + w - end, m - .3, end, .6, P("宛先", 15, True), "line")
            gap = .42
            a = x + end + gap
            each = (w - 2 * end - 4 * gap)
            ws = [each * .24, each * .29, each * .47]
            for n, b in enumerate(ws):
                arrow(s, a - gap + .04, m, a - .04, m)
                if n < 2:
                    box(s, a, m - bh / 2, b, bh, P(STAGES[n], 15, True, WHITE), "strong")
                else:
                    box(s, a, m - bh / 2, b, bh, "", "main")
                    label(s, a, m - bh / 2 + .03, b, .32, STAGES[2], 15, TEAL)
                    c = (b - .8) / 2
                    box(s, a + .2, m - .1, c, .46, P(STAGES[3], 13, True, WHITE), "strong", pad=.03)
                    box(s, a + .6 + c, m - .1, c, .46, P(STAGES[4], 13, True, WHITE), "strong", pad=.03)
                    arrow(s, a + .2 + c + .03, m + .13, a + .6 + c - .03, m + .13, width=2)
                if n in block:
                    d = a + b / 2
                    arrow(s, d, m + bh / 2 + .02, d, m + bh / 2 + .36, ORANGE, 2)
                    label(s, d + .08, m + bh / 2 + .05, 1.4, .34, "遮断", 13, ORANGE, align=LEFT)
                if n == 0:
                    first = a + b / 2
                a += b + gap
            arrow(s, a - gap + .04, m, a - .04, m)
            t = m - bh / 2 - .42
            line(s, first, m - bh / 2, first, t, ORANGE, 2.5)
            line(s, first, t, x + w - end / 2, t, ORANGE, 2.5)
            arrow(s, x + w - end / 2, t, x + w - end / 2, m - .33, ORANGE, 2.5)
            label(s, first + .1, t - .34, 6.5, .32, "Fastpath: 後続の検査を全て省略", 13, ORANGE, align=LEFT)
        return self.fixed(1.94 if block else 1.72, draw, 1.01)

    def scope(self, *ids):
        """調整方法ごとの、処理される段階。ids は、方法ごとの (減らす対象, 影響範囲) の番号。"""
        head_ = ["Security\vIntelligence", "アクセス制御", "侵入検査", "侵入イベント"]
        state = ["××××", "○○××", "○○△○", "○○△△", "○○○△"]
        mark = {"○": ("適用", "main"), "△": ("一部", "warn"), "×": ("なし", "plain")}
        ws = [2.75, 1.12, 1.12, 1.0, 1.12]

        def cols(w):
            free = w - sum(ws)
            return ws + [free * .5, free * .5]

        def hs(w, z):
            z = min(z, 13)
            c = cols(w)
            return [max(tall(self.items[i][1], z, c[5] - .2), tall(self.items[j][1], z, c[6] - .2), tall(self.kind(i), 14, ws[0] - .15), .38) + .08 for i, j in ids]

        def draw(x, y, w, h, z):
            z, c, top = min(z, 13), cols(w), .5
            each = hs(w, z)
            k = (h - top) / sum(each)
            xs = [x + sum(c[:n]) for n in range(7)]
            for n, t in enumerate(["", *head_, self.name(ids[0][0]), self.name(ids[0][1])]):
                if t:
                    text(self.s, xs[n] + (.1 if n > 4 else 0), y, c[n] - .1, top - .05, P(t, 12 if n < 5 else 14, True, INK if n < 5 else TEAL), CENTER if n < 5 else LEFT, MID, 1.0)
            y += top
            for (i, j), st, e in zip(ids, state, each):
                e *= k
                line(self.s, x, y, x + w, y)
                text(self.s, x, y, ws[0] - .1, e, P("\v".join(wrap(self.kind(i), 14, ws[0] - .15)), 14, True, TEAL), anchor=MID)
                for n, v in enumerate(st, 1):
                    t, kd = mark[v]
                    box(self.s, xs[n] + .03, y + .07, c[n] - .06, e - .14, P(t, 13, v != "×", GRAY if v == "×" else ORANGE if v == "△" else TEAL), kd, pad=.02)
                for n, q in ((5, i), (6, j)):
                    text(self.s, xs[n] + .1, y, c[n] - .15, e, paras(self.items[q][1], z, c[n] - .2), anchor=MID)
                y += e
        return Block(lambda w, z: sum(hs(w, z)) + .5, draw, 1.4)

    def wiring(self):
        """機器のつなぎ方。インライン、passive、inline tap の3つ。"""
        def draw(x, y, w, h, z):
            s, gap = self.s, .35
            b = (w - 2 * gap) / 3
            for n, t in enumerate(("インライン", "passive", "inline tap")):
                x0, m = x + n * (b + gap), y + .8
                label(s, x0, y, b, .32, t, 15, TEAL, align=LEFT)
                box(s, x0, m - .25, .8, .5, P("送信元", 12), "line", pad=.02)
                box(s, x0 + b - .8, m - .25, .8, .5, P("宛先", 12), "line", pad=.02)
                c = x0 + b / 2
                if n == 0:
                    box(s, c - .55, m - .3, 1.1, .6, P("機器", 15, True, WHITE), "strong")
                    arrow(s, x0 + .83, m, c - .58, m)
                    arrow(s, c + .58, m, x0 + b - .83, m)
                    label(s, x0, m + .45, b, .5, "通信が機器を通過する", 13)
                else:
                    arrow(s, x0 + .83, m, x0 + b - .83, m)
                    if n == 1:
                        box(s, c - .5, m - .2, 1.0, .4, P("スイッチ", 12), "plain", pad=.02)
                    else:
                        dot(s, c, m, .07)
                    dashed(arrow(s, c, m + (.2 if n == 1 else .08), c, m + .52, ORANGE, 2))
                    box(s, c - .55, m + .55, 1.1, .5, P("機器", 15, True, WHITE), "strong")
                    label(s, c + .1, m + .22, 1.6, .28, "通信の複製", 12, ORANGE, align=LEFT)
        return self.fixed(1.86, draw, 1.05)

    def rule(self, header, body, head_ids, body_ids):
        """ルールの全体。ヘッダと本体を並べ、範囲の下に役割を置く。"""
        def need(w, z):
            return 1.55 + max(sum(tall(self.items[i][1], z, w / 2 - .7) + 14 * EM_ + .1 for i in g) for g in (head_ids, body_ids)) + .2

        def draw(x, y, w, h, z):
            s, a = self.s, w * .56
            box(s, x, y, w, .95, "", "plain")
            box(s, x + .15, y + .15, a - .3, .65, P(self.items[header][1], 16, True, TEAL), "main", pad=.05)
            label(s, x + a - .17, y + .15, .3, .65, "(", 24)
            box(s, x + a + .13, y + .15, w - a - .6, .65, P(self.items[body][1], 16, True, ORANGE), "warn", pad=.05)
            label(s, x + w - .45, y + .15, .3, .65, ")", 24)
            for x0, x1, g, t, c in ((x + .15, x + a - .15, head_ids, self.kind(header), TEAL), (x + a + .13, x + w - .47, body_ids, self.kind(body), ORANGE)):
                line(s, x0, y + 1.08, x1, y + 1.08, c, 3)
                label(s, x0, y + 1.14, x1 - x0, .36, t, 17, c)
                out = []
                for i in g:
                    out.append(P(self.name(i), 14, True, c, before=8 if out else 0))
                    out += paras(self.items[i][1], z, x1 - x0 - .3)
                text(s, x0 + .1, y + 1.6, x1 - x0 - .1, h - 1.6, out)
        return Block(need, draw, 1.3)

    def gauge(self, marks, hot, notes=None):
        """0% から 100% の目盛り。marks は (値, 番号)、hot は塗る範囲の始まり。99% と 100% は、近いため離して描く。"""
        place = {0: 0, 50: .42, 99: .84, 100: 1}

        def need(w, z):
            z = min(z, 15)
            return 1.0 + max(tall(self.items[i][1], z, 3.0 if v in (50, 99) else 1.9) for v, i in marks)

        def draw(x, y, w, h, z):
            s, z, y0 = self.s, min(z, 15), y + .42
            box(s, x, y0, w, .22, "", "plain").line.fill.background()
            box(s, x + w * place[hot], y0, w * (1 - place[hot]), .22, "", "strong").fill.fore_color.theme_color = ORANGE
            edges = [(x, 2.1), (x + 2.35, 3.9), (x + 6.45, 3.7), (x + w - 1.6, 1.6)]
            for (v, i), (x1, b) in zip(marks, edges):
                p = x + w * place[v]
                line(s, p, y0 - .06, p, y0 + .3, INK, 2)
                label(s, min(max(p - .5, x - .25), x + w - .75), y, 1.0, .34, f"{v}%", 16, ORANGE if v >= hot else TEAL)
                text(s, x1, y0 + .38, b, h - .8, paras(self.items[i][1], z, b), CENTER if v == 50 else LEFT)
        return Block(need, draw, 1.05)

    def zones(self, title, rows, ids, kind):
        """外部と内部の間の通信のうち、検査の対象になるもの。rows は (内部から内部が対象か)。"""
        def need(w, z):
            return 1.95 + sum(14 * EM_ + .08 + tall(self.items[i][1], z, w - .5) for i in ids) + .2

        def draw(x, y, w, h, z):
            s = self.s
            label(s, x, y, w, .36, title, 16, INK, align=LEFT)
            y0 = y + .42
            box(s, x, y0, w, h - .42, "", kind)
            box(s, x + .2, y0 + .35, 1.05, .75, P("外部", 15, True), "line").fill.solid()
            box(s, x + 2.2, y0 + .15, w - 2.4, 1.3, "", "focus")
            label(s, x + 2.3, y0 + .17, w - 2.6, .28, "HOME_NET", 12, TEAL)
            p = (w - 2.4 - 1.3) / 2
            b1 = box(s, x + 2.33, y0 + .5, p, .6, P("端末", 14, True, WHITE), "strong", pad=.03)
            box(s, x + w - .33 - p, y0 + .5, p, .6, P("サーバ", 14, True, WHITE), "strong", pad=.03)
            arrow(s, x + 1.3, y0 + .8, x + 2.17, y0 + .8, width=3)
            label(s, x + 1.2, y0 + .4, 1.0, .3, "対象", 13, TEAL)
            a1, a2 = x + 2.38 + p, x + w - .38 - p
            c = arrow(s, a1, y0 + .8, a2, y0 + .8, TEAL if rows else ORANGE, 3)
            if not rows:
                dashed(c)
            label(s, a1 - .2, y0 + 1.1, a2 - a1 + .4, .3, "対象" if rows else "対象外", 13, TEAL if rows else ORANGE)
            out = []
            for i in ids:
                out.append(P(self.name(i), 14, True, TEAL, before=7 if out else 0))
                out += paras(self.items[i][1], z, w - .5)
            text(s, x + .25, y0 + 1.55, w - .4, h - 2.05, out)
        return Block(need, draw, 1.4)

    def handshake(self):
        """暗号化通信の開始と、EVE が見る部分。"""
        def draw(x, y, w, h, z):
            s = self.s
            m1, m2 = y + .35, y + 1.05
            box(s, x, y, 1.9, 1.35, P("クライアント", 15, True), "line")
            box(s, x + w - 1.9, y, 1.9, 1.35, P("サーバ", 15, True), "line")
            arrow(s, x + 1.95, m1, x + w - 1.95, m1, TEAL, 4)
            box(s, x + 3.6, m1 - .22, 3.4, .44, P("Client Hello（平文）", 15, True, WHITE), "strong", pad=.03)
            label(s, x + 7.15, m1 - .37, 2.4, .32, "EVE が分析する部分", 13, ORANGE, align=LEFT)
            arrow(s, x + 1.95, m2, x + w - 1.95, m2, GRAY, 4)
            box(s, x + 3.6, m2 - .22, 3.4, .44, P("暗号化された通信", 15, True, GRAY), "plain", pad=.03)
        return self.fixed(1.4, draw, 1.05)


__all__ = ["K", "cover", "shut", "ORANGE", "GRAY"]
