"""図の部品。言葉だけでは分かりにくい所を、PowerPoint の図形で描く。

画面の画像は、build/shots/ に shots.yaml と画像があるときだけ、該当のスライドに置く。Cisco の著作物なので、
公開リポジトリには入れない。ないときは、画像なしの配置で作る。

使い方は blocks.py と同じ。k.put(k.pipeline(), k.notes(0, 7)) のように、ほかの部品と積む。
図の中の語は、原稿の見出しか、公式文書の名前だけを使う。例として描いた件数には「例」と書く。
"""
from pathlib import Path

import yaml
from lxml import etree
from pptx.oxml.ns import qn

import blocks
from blocks import K as _K
from blocks import Block, paras, tall, wrap
from parts import *

STAGES = ["プレフィルタ", "Security Intelligence", "アクセス制御", "ファイル検査", "侵入検査"]
DASH = "dash"
SHOTS = Path(__file__).resolve().parents[1] / "build" / "shots"
SHOT = yaml.safe_load((SHOTS / "shots.yaml").read_text()) if (SHOTS / "shots.yaml").exists() else {}


def dot(s, x, y, r, on=True, color=None):
    sh = box(s, x - r, y - r, 2 * r, 2 * r, "", "strong" if on else "line", shape=MSO_SHAPE.OVAL)
    if on and color:
        sh.fill.fore_color.theme_color = color
    return sh


def dashed(c):
    """線を破線にする。"""
    ln = c.line._get_or_add_ln()
    e = etree.Element(qn("a:prstDash"))
    e.set("val", DASH)
    tail = ln.find(qn("a:tailEnd"))
    tail.addprevious(e) if tail is not None else ln.append(e)
    return c


def label(s, x, y, w, h, t, size=13, color=INK, bold=True, align=CENTER, anchor=MID):
    return text(s, x, y, w, h, [P(v, size, bold, color) for v in t.split("\n")], align, anchor, 1.05)


class K(_K):
    def fixed(self, h, draw, grow=1.25):
        """高さが、文の量で変わらない図。"""
        return Block(lambda w, z: h, draw, grow)

    def put(self, *a, top=TOP, bottom=BOTTOM, **kw):
        """画面の画像があれば、右か上に置き、残りに中身を積む。"""
        shot = SHOT.get(self.d["id"])
        if not shot:
            return super().put(*a, top=top, bottom=bottom, **kw)
        pic = self.s.shapes.add_picture(str(SHOTS / f"{self.d['id']}.png"), 0, 0)
        ratio, size, cap = pic.height / pic.width, shot["size"], .66
        if shot["place"] == "top":
            h = size - .3
            w = min(WIDTH, h / ratio)
            h, x, y, cw, cap = w * ratio, L, top, WIDTH, .26
            top += size + .1
        else:
            w = size
            h = w * ratio
            if h > bottom - top - cap:
                h = bottom - top - cap
                w = h / ratio
            x, y, cw = R - w, top, w
        pic.left, pic.top, pic.width, pic.height = (Inches(v) for v in (x, y, w, h))
        pic.line.color.theme_color, pic.line.width = GRAY, 9525
        pic.name = "画面の画像"
        pic._element.nvPicPr.cNvPr.set("descr", f"Cisco「{shot['doc']}」の画面例")
        t = (" " if shot["place"] == "top" else "\n").join(["画面例(版によって異なる)", f"© Cisco「{shot['doc']}」", shot["url"]])
        label(self.s, x, y + h + .04, cw, cap - .04, t, 8, GRAY, False, LEFT, TOP_)
        if shot["place"] == "top":
            return super().put(*a, top=top, bottom=bottom, **kw)
        full, blocks.WIDTH = blocks.WIDTH, WIDTH - w - .35
        try:
            return super().put(*a, top=top, bottom=bottom, **kw)
        finally:
            blocks.WIDTH = full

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

    # ---- 検査の流れ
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

    # ---- 役割と構成
    def roles(self, left, right, go, back):
        """2つの製品の役割と、間を行き来するもの。"""
        mid = 2.2

        def need(w, z):
            b = (w - mid) / 2 - .5
            return .5 + max(sum(14 * EM_ + .1 + tall(self.items[i][1], z, b) for i in g) for g in (left, right)) + .2

        def draw(x, y, w, h, z):
            b = (w - mid) / 2
            for n, g in enumerate((left, right)):
                x0 = x + n * (b + mid)
                box(self.s, x0, y, b, .46, P(self.name(g[0]), 15, True, WHITE), "strong")
                body = []
                for m, i in enumerate(g):
                    body.append(P(self.kind(i), 14, True, TEAL, before=8 if m else 0))
                    body += paras(self.items[i][1], z, b - .5)
                box(self.s, x0, y + .46, b, h - .46, body, "main", align=LEFT, pad=.25)
            x1, m = x + b, y + h / 2
            label(self.s, x1, m - 1.0, mid, .34, go, 14, TEAL)
            arrow(self.s, x1 + .12, m - .55, x1 + mid - .12, m - .55, width=5)
            arrow(self.s, x1 + mid - .12, m + .35, x1 + .12, m + .35, ORANGE, 5)
            label(self.s, x1, m + .5, mid, .34, back, 14, ORANGE)
        return Block(need, draw, 1.5)

    def nest(self, title, groups, holders):
        """入れ子の箱。title の中に、holders(指定する場所)ごとの箱を置く。groups は (役割, 指定する場所) の番号。"""
        def need(w, z):
            b = (w - .4 - .25 * (len(groups) - 1)) / len(groups) - .4
            return 1.2 + max(sum(14 * EM_ + .08 + tall(self.items[i][1], z, b) for i in g) for g in groups) + .3

        def draw(x, y, w, h, z):
            box(self.s, x, y, w, h, "", "line")
            label(self.s, x + .2, y + .06, w - .4, .4, title, 16, TEAL, align=LEFT)
            n = len(groups)
            b = (w - .4 - .25 * (n - 1)) / n
            at = 0
            for t, k in holders:
                x0 = x + .2 + at * (b + .25)
                box(self.s, x0, y + .5, k * b + (k - 1) * .25, .4, P(t, 14, True), "plain", pad=.05)
                at += k
            for i, g in enumerate(groups):
                x0 = x + .2 + i * (b + .25)
                body = [P(self.kind(g[0]), 15, True, INK)]
                for q in g:
                    body.append(P(self.name(q), 13, True, TEAL, before=5))
                    body += paras(self.items[q][1], z, b - .4)
                box(self.s, x0, y + 1.0, b, h - 1.2, body, "main", align=LEFT, pad=.2)
        return Block(need, draw, 1.5)

    def fan(self, one, many, texts=(), over=()):
        """1つの設定が、複数の先に及ぶ図。"""
        def need(w, z):
            return max(1.9, sum(tall(self.items[i][1], z, w * .4) + 14 * EM_ + .12 for i in texts))

        def draw(x, y, w, h, z):
            s, half = self.s, w * .56 if texts else w
            m = y + h / 2
            box(s, x, m - .5, 2.6, 1.0, P("\v".join(wrap(one, 16, 2.3)), 16, True, WHITE), "strong")
            n = len(many)
            e = (h - .2 * (n - 1)) / n
            for i, t in enumerate(many):
                y0 = y + i * (e + .2)
                arrow(s, x + 2.65, m, x + half - 2.75, y0 + e / 2)
                box(s, x + half - 2.7, y0, 2.6, e, P(t, 15, True, TEAL), "main")
            body = []
            for i in texts:
                body.append(P(self.name(i), 14, True, TEAL, before=8 if body else 0))
                body += paras(self.items[i][1], z, w - half - .3)
            if texts:
                text(s, x + half + .25, y, w - half - .25, h, body, anchor=MID)
        return Block(need, draw, 1.3)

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

    # ---- ルール
    def anatomy(self, *parts):
        """ヘッダの語ごとに、意味を引き出し線で示す。parts は番号。"""
        cut = [self.kind(i) for i in parts]

        def draw(x, y, w, h, z):
            s = self.s
            box(s, x, y, w, .85, "", "plain")
            size = 21
            each = [max(.7, sum(1 if ord(c) > 255 else .62 for c in t) * size / 72 + .15) for t in cut]
            gap = (w - .4 - sum(each)) / (len(cut) - 1)
            n, x0, free = len(parts), x + .2, .2
            b = (w - free * (n - 1)) / n
            for i, (q, t, e) in enumerate(zip(parts, cut, each)):
                box(s, x0, y + .14, e, .57, P(t, size, True, TEAL), "main", pad=.02)
                c, m = x0 + e / 2, x + i * (b + free) + b / 2
                line(s, c, y + .71, c, y + 1.02, TEAL, 1.5)
                line(s, c, y + 1.02, m, y + 1.02, TEAL, 1.5)
                arrow(s, m, y + 1.02, m, y + 1.32, width=1.5)
                box(s, x + i * (b + free), y + 1.35, b, h - 1.35, paras(self.items[q][1], 17, b - .3), "line", pad=.12)
                x0 += e + gap
        return self.fixed(2.35, draw, 1.2)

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

    def layers(self, *ids):
        """上書きの重なり。後の階層ほど、上に置く。"""
        def draw(x, y, w, h, z):
            n, side = len(ids), 1.5
            e = (h - .1 * (n - 1)) / n
            arrow(self.s, x + .55, y + h, x + .55, y + .05, ORANGE, 6)
            label(self.s, x + .7, y, .75, h, "優\n先\nさ\nれ\nる", 15, ORANGE)
            for k, i in enumerate(reversed(ids)):
                y0, inset = y + k * (e + .1), (n - 1 - k) * 0
                a = side + inset
                top = k == 0
                box(self.s, x + a, y0, 3.6, e, [P(self.kind(i), 13, False, WHITE if top else GRAY), P(self.name(i), 17, True, WHITE if top else TEAL)], "strong" if top else "main")
                box(self.s, x + a + 3.65, y0, w - a - 3.65, e, paras(self.items[i][1], z, w - a - 4.1), "plain", align=LEFT, pad=.22)
        return Block(lambda w, z: sum(max(.72, tall(self.items[i][1], z, w - 5.6) + .2) for i in ids) + .1 * (len(ids) - 1), draw, 1.4)

    # ---- 件数と時間
    def dots(self, rows, title="例: 同じ侵入ルールへの一致が続く場合", key="記録するイベント", total=7, span="指定の時間内", row=.62):
        """一致した通信を並べ、記録するものを塗る。rows は (名前, 記録する番目, 説明の番号か None)。"""
        def hs(w, z):
            return [max(row, tall(self.items[i][1], z, w - 7.6) + .16 if i is not None else 0) for _, _, i in rows]

        def draw(x, y, w, h, z):
            s, a, step = self.s, 1.9, .62
            x0, right = x + a + .35, x + a + .7 + step * (total - 1)
            label(s, x, y, 5.6, .32, title, 13, GRAY, False, LEFT)
            dot(s, x + 7.3, y + .16, .09)
            label(s, x + 7.45, y, 2.2, .32, key, 13, INK, False, LEFT)
            dot(s, x + 9.8, y + .16, .09, False)
            label(s, x + 9.95, y, 2, .32, "記録しない", 13, INK, False, LEFT)
            each = hs(w, z)
            k = (h - .8) / sum(each)
            y1 = y + .42
            for (t, on, i), e in zip(rows, each):
                e *= k
                m = y1 + e / 2
                line(s, x, y1, x + w, y1)
                label(s, x, y1, a, e, t, 17, TEAL, align=LEFT)
                line(s, x0 - .3, m, right, m, RULE, 1.5)
                for n in range(total):
                    dot(s, x0 + n * step, m, .13, n + 1 in on)
                if i is not None:
                    text(s, right + .35, y1, x + w - right - .4, e, paras(self.items[i][1], z, x + w - right - .45), anchor=MID)
                y1 += e
            arrow(s, x0 - .3, y1 + .1, right, y1 + .1, GRAY, 1.5)
            label(s, x0 - .3, y1 + .13, right - x0 + .3, .28, span, 12, GRAY, False)
        return Block(lambda w, z: sum(hs(w, z)) + .85, draw, 1.3)

    def timeline(self, event, lanes, before="前", after="後"):
        """適用の時点と、接続の長さ。lanes は (名前, 始まり, 終わり, 色の種類, 棒の中の文)。位置は 0 から 1。"""
        def draw(x, y, w, h, z):
            s, a = self.s, 2.6
            x0, wide, cut = x + a, w - a, .42
            c = x0 + wide * cut
            e = (h - .75) / len(lanes)
            for n, (t, p, q, kd, note) in enumerate(lanes):
                y0 = y + .45 + n * e
                label(s, x, y0, a - .1, e, "\n".join(wrap(t, 15, a - .3)), 15, TEAL, align=LEFT)
                box(s, x0 + wide * p, y0 + e * .16, wide * (q - p), e * .68, P(note, 15, True, WHITE if kd == "strong" else INK), kd, align=LEFT)
            line(s, c, y + .38, c, y + h - .3, ORANGE, 2.5)
            label(s, c - 2.5, y, 5, .36, event, 15, ORANGE)
            arrow(s, x0, y + h - .2, x0 + wide, y + h - .2, GRAY, 1.5)
            label(s, x0 + wide - 1.2, y + h - .52, 1.2, .3, "時間", 12, GRAY, False, RIGHT)
        return self.fixed(.75 + .46 * len(lanes), draw, 1.3)

    def moments(self, lanes, start="接続の開始", end="接続の終了"):
        """接続のどの時点で記録するか。lanes は (名前, 0 か 1)。"""
        def draw(x, y, w, h, z):
            s, a = self.s, 3.4
            x0, x1, e = x + a + .7, x + w - .9, (h - .4) / len(lanes)
            for p, t in ((x0, start), (x1, end)):
                label(s, p - .9, y, 1.8, .34, t, 14, GRAY)
            for n, (t, at) in enumerate(lanes):
                m = y + .4 + n * e + e / 2
                label(s, x, m - e / 2, a, e, "\n".join(wrap(t, 15, a - .2)), 15, TEAL, align=LEFT)
                line(s, x0, m, x1, m, RULE, 6) if at else dashed(line(s, x0, m, x1, m, RULE, 2))
                p = x1 if at else x0
                box(s, p - .45, m - .2, .9, .4, P("記録", 14, True, WHITE), "strong", pad=.02)
        return self.fixed(.4 + .62 * len(lanes), draw, 1.2)

    # ---- 値の目盛り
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

    def wedge(self, left, mid, right, up, down):
        """左から右へ減るもの(up)と、増えるもの(down)。"""
        def draw(x, y, w, h, z):
            s, a = self.s, 2.6
            x0, wide = x + a, w - a
            for t, p in ((left, 0), (mid, .5), (right, 1)):
                b = 1.6
                box(s, x0 + (wide - b) * p, y, b, .38, P(t, 15, True, WHITE), "strong", pad=.03)
            e = (h - .5) / 2
            for n, (t, kd, flip) in enumerate(((up, ORANGE, False), (down, GRAY, True))):
                y0 = y + .5 + n * e
                label(s, x, y0, a - .1, e, t, 15, TEAL, align=LEFT)
                sh = box(s, x0, y0 + .1, wide, e - .18, "", "warn" if n == 0 else "plain", shape=MSO_SHAPE.RIGHT_TRIANGLE)
                sh.fill.solid()
                sh.fill.fore_color.theme_color = kd
                if flip:
                    sh._element.spPr.find(qn("a:xfrm")).set("flipH", "1")
        return self.fixed(1.5, draw, 1.1)

    # ---- 通信の向き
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

    def lanes(self, rows, heads):
        """通信ごとの処理。rows は (通信の名前, [番号...], 色)。heads は列の名前。"""
        def hs(w, z):
            b = (w - 1.9 - .4 * len(heads)) / len(heads) - .3
            return [max(tall(self.items[i][1], z, b) for i in ids) + .35 for _, ids, _ in rows]

        def draw(x, y, w, h, z):
            s, n = self.s, len(heads)
            b = (w - 1.9 - .4 * n) / n
            for i, t in enumerate(heads):
                x0 = x + 1.9 + .4 + i * (b + .4)
                text(s, x0, y, b, .55, P("\v".join(wrap(t, 13, b)), 13, True, TEAL), CENTER, DOWN, 1.05)
            each = hs(w, z)
            k = (h - .65 - .22 * (len(rows) - 1)) / sum(each)
            y0 = y + .65
            for (t, ids, kd), e in zip(rows, each):
                e *= k
                box(s, x, y0, 1.9, e, P(t, 16, True, WHITE if kd == "strong" else INK), kd)
                for i, q in enumerate(ids):
                    x0 = x + 2.3 + i * (b + .4)
                    arrow(s, x0 - .37, y0 + e / 2, x0 - .03, y0 + e / 2)
                    box(s, x0, y0, b, e, paras(self.items[q][1], z, b - .3), "main" if kd == "strong" else "plain", pad=.12)
                y0 += e + .22
        return Block(lambda w, z: sum(hs(w, z)) + .65 + .22 * (len(rows) - 1), draw, 1.7)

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


EM_ = blocks.EM
RIGHT = PP_ALIGN.RIGHT
TOP_ = MSO_ANCHOR.TOP
from blocks import cover, shut  # noqa: E402

__all__ = ["K", "cover", "shut", "ORANGE", "GRAY"]
