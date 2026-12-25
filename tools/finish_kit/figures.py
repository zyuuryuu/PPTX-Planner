"""図の部品。言葉だけでは分かりにくい所を、PowerPoint の図形で描く。

使い方は blocks.py と同じ。k.put(k.fan("設定", ["部署A", "部署B"], [0]), k.notes(1)) のように、ほかの部品と積む。
図に足す短い語は、原稿の見出しか、資料の表現規約の figure_labels に載せた語に限る。例として描いた量には「例」と書く。
その題材だけの図は、資料の finish/figs.py に、この K を継いだクラスを作って足す。

  map       右上の案内。全体の段階のうち、今の話がどこかを示す
  roles     2つのものの役割と、間を行き来するもの
  nest      入れ子の箱。何がどこに属するか
  fan       1つの設定や原因が、複数の先に及ぶ
  anatomy   1行の文や式を、語ごとに引き出し線で説明する
  layers    上書きの重なり
  lanes     種類ごとの流れを、段に並べて比べる
  dots      続けて起きるもののうち、当たるものを塗る
  timeline  出来事の前後
  moments   始まりと終わりの、どちらで起きるか
  wedge     左から右へ、減るものと増えるもの

画面の画像は、資料の build/shots/ に shots.yaml と画像(<スライドのID>.png)があるときだけ置く。1件は
{doc: 文書の名前, url: 場所, place: right か top, size: 幅か高さ(インチ), owner: 権利を持つ者} とする。owner は、最上位に1つ書けば全てに当てる。
出典は画像の下に付く。
他者の著作物は、公開リポジトリに入れない。ないときは、画像なしの配置で作る。
"""
from pathlib import Path

import yaml
from lxml import etree
from pptx.oxml.ns import qn

import blocks
from blocks import EM as EM_
from blocks import K as _K
from blocks import Block, cover, paras, shut, tall, units, wrap
from parts import *

DASH = "dash"
RIGHT, TOP_ = PP_ALIGN.RIGHT, MSO_ANCHOR.TOP


def shots_of(d):
    """画面の画像の置き場と、その一覧。"""
    folder = Path(d.get("dir") or ".") / "build" / "shots"
    index = folder / "shots.yaml"
    return folder, (yaml.safe_load(index.read_text(encoding="utf-8")) or {}) if index.is_file() else {}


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
        folder, shots = shots_of(self.d)
        shot = shots.get(self.d["id"])
        if not shot:
            return super().put(*a, top=top, bottom=bottom, **kw)
        pic = self.s.shapes.add_picture(str(folder / f"{self.d['id']}.png"), 0, 0)
        owner = shot.get("owner") or shots.get("owner")
        if not owner:
            raise ValueError("shots.yaml に、画像の権利を持つ者(owner)がない")
        ratio, size = pic.height / pic.width, shot["size"]
        credit = [shot.get("note", "画面例(版によって異なる)"), f"© {owner}「{shot['doc']}」", shot["url"]]
        if shot["place"] == "top":
            h = size - .3
            w = min(WIDTH, h / ratio)
            h, x, y, cw, cap = w * ratio, L, top, WIDTH, .26
            top += size + .1
        else:
            w = size
            for _ in range(3):          # 画像を狭めると説明の行が増えるため、行の数を見積もり直す
                cap = .1 + .165 * sum(-(-units(x) * 9 / 72 // (w - .1)) for x in credit)
                w = min(w, (bottom - top - cap) / ratio)
            h = w * ratio
            x, y, cw = R - w, top, w
        pic.left, pic.top, pic.width, pic.height = (Inches(v) for v in (x, y, w, h))
        pic.line.color.theme_color, pic.line.width = GRAY, 9525
        pic.name = "画面の画像"
        pic._element.nvPicPr.cNvPr.set("descr", f"{owner}「{shot['doc']}」の画面例")
        t = (" " if shot["place"] == "top" else "\n").join(credit)
        label(self.s, x, y + h + .04, cw, cap - .04, t, 9, GRAY, False, LEFT, TOP_)
        if shot["place"] == "top":
            return super().put(*a, top=top, bottom=bottom, **kw)
        full, blocks.WIDTH = blocks.WIDTH, WIDTH - w - .35
        try:
            return super().put(*a, top=top, bottom=bottom, **kw)
        finally:
            blocks.WIDTH = full

    def map(self, stages, *now, title="", width=5.2):
        """右上の案内。全体の段階(stages)のうち、このスライドが扱うもの(now)を塗る。段階の幅は字の数から決める。"""
        t = self.s.placeholders[0]
        t.left, t.top, t.width, t.height = (Inches(v) for v in (L, .42, width, .4))
        ws = [max(.75, units(v) * 10.5 / 72 + .2) for v in stages]
        x = R - sum(ws) - .04 * (len(ws) - 1)
        if title:
            label(self.s, x - .95, .46, .9, .32, title, 11, GRAY, False, RIGHT)
        for v, w in zip(stages, ws):
            on = v in now
            box(self.s, x, .46, w, .32, P(v, 10.5, on, WHITE if on else GRAY), "strong" if on else "plain", pad=.02)
            x += w + .04

    def roles(self, left, right, go, back):
        """2つのものの役割と、間を行き来するもの。"""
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

    def anatomy(self, *parts):
        """1行の文や式の、語ごとに、意味を引き出し線で示す。parts は番号。"""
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

    def layers(self, *ids, order="優先される"):
        """上書きの重なり。後の階層ほど、上に置く。"""
        def draw(x, y, w, h, z):
            n, side = len(ids), 1.5
            e = (h - .1 * (n - 1)) / n
            arrow(self.s, x + .55, y + h, x + .55, y + .05, ORANGE, 6)
            label(self.s, x + .7, y, .75, h, "\n".join(order), 15, ORANGE)
            for k, i in enumerate(reversed(ids)):
                y0, inset = y + k * (e + .1), (n - 1 - k) * 0
                a = side + inset
                top = k == 0
                box(self.s, x + a, y0, 3.6, e, [P(self.kind(i), 13, False, WHITE if top else GRAY), P(self.name(i), 17, True, WHITE if top else TEAL)], "strong" if top else "main")
                box(self.s, x + a + 3.65, y0, w - a - 3.65, e, paras(self.items[i][1], z, w - a - 4.1), "plain", align=LEFT, pad=.22)
        return Block(lambda w, z: sum(max(.72, tall(self.items[i][1], z, w - 5.6) + .2) for i in ids) + .1 * (len(ids) - 1), draw, 1.4)

    def dots(self, rows, title, key, off, span, total=7, row=.62):
        """続けて起きるもののうち、当たるものを塗る。rows は (名前, 塗る番目, 説明の番号か None)。title は例の説明、key と off は塗るもの、塗らないものの名前、span は横の長さの意味。"""
        def hs(w, z):
            return [max(row, tall(self.items[i][1], z, w - 7.6) + .16 if i is not None else 0) for _, _, i in rows]

        def draw(x, y, w, h, z):
            s, a, step = self.s, 1.9, .62
            x0, right = x + a + .35, x + a + .7 + step * (total - 1)
            label(s, x, y, 5.6, .32, title, 13, GRAY, False, LEFT)
            dot(s, x + 7.3, y + .16, .09)
            label(s, x + 7.45, y, 2.2, .32, key, 13, INK, False, LEFT)
            dot(s, x + 9.8, y + .16, .09, False)
            label(s, x + 9.95, y, 2, .32, off, 13, INK, False, LEFT)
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

    def timeline(self, event, lanes):
        """1つの出来事と、その前後に続くもの。lanes は (名前, 始まり, 終わり, 色の種類, 棒の中の文)。位置は 0 から 1。"""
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

    def moments(self, lanes, start, end, mark):
        """始まりと終わりの、どちらの時点で起きるか。mark は印の語。lanes は (名前, 0 か 1)。"""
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
                box(s, p - .45, m - .2, .9, .4, P(mark, 14, True, WHITE), "strong", pad=.02)
        return self.fixed(.4 + .62 * len(lanes), draw, 1.2)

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


__all__ = ["K", "cover", "shut", "ORANGE", "GRAY"]
