"""この資料だけの図。事実・予測・判断・提案の印、確率の帯、棒、月の目盛り、通信の機器の考え方の図。"""
from blocks import EM as EM_
from blocks import Block, paras, tall, wrap
from figures import *
from figures import LEFT, dashed, dot, label
from parts import *

MARKS = {   # 印の形は、色が分からなくても見分けられるように、4つとも変える
    "事実": ("strong", MSO_SHAPE.RECTANGLE, GRAY, WHITE),
    "予測": ("strong", MSO_SHAPE.ROUNDED_RECTANGLE, ORANGE, WHITE),
    "判断": ("focus", MSO_SHAPE.HEXAGON, None, TEAL),
    "提案": ("strong", MSO_SHAPE.PENTAGON, TEAL, WHITE),
}
CHIP = .82


def mark(s, x, y, name, w=CHIP, h=.32):
    kind, shape, ground, ink = MARKS[name]
    sh = box(s, x, y, w, h, P(name, 13, True, ink), kind, pad=.02, shape=shape)
    if ground is not None:
        sh.fill.fore_color.theme_color = ground
    if name == "予測":
        sh.adjustments[0] = .5
    return sh


class K(K):
    def mark(self, name):
        """スライド全体が1種類のときの、右上の印。"""
        mark(self.s, R - 1.0, .45, name, 1.0, .36)

    def reason(self, *rows, heads=None, label_w=1.75, hot=("予測",)):
        """印の付いた行。rows は (印, 見出し, [1列目の番号], [2列目の番号], ...)。見出しが None なら、中身の名前を使う。"""
        n = max(len(r) - 2 for r in rows)
        a = CHIP + .25 + label_w

        def cells(r):
            return [[self.items[i][1] for i in c] for c in r[2:]] + [[]] * (n - len(r) + 2)

        def name(r):
            return self.name(r[2][0]) if r[1] is None else r[1]

        def col(w):
            return (w - a) / n

        def hs(w, z):
            return [max([tall(name(r), min(z, 15), label_w - .1) if name(r) else 0, .34, *[tall(c, z, col(w) - .3) for c in cells(r) if c]]) + .16 * self.pad for r in rows]

        def draw(x, y, w, h, z):
            if heads:
                for c, t in enumerate(heads):
                    text(self.s, x + a + c * col(w) + .1, y, col(w) - .2, .34, P(t, 15, True, TEAL), anchor=MID)
                y, h = y + .38, h - .38
            each = hs(w, z)
            k = h / sum(each)
            for r, e in zip(rows, each):
                e *= k
                if r[0] in hot:
                    box(self.s, x, y + .02, w, e - .04, "", "warn")
                else:
                    line(self.s, x, y, x + w, y, RULE, 1)
                mark(self.s, x + .08, y + e / 2 - .16, r[0])
                if name(r):
                    text(self.s, x + CHIP + .22, y, label_w, e, P("\v".join(wrap(name(r), min(z, 15), label_w - .1)), min(z, 15), True, INK), anchor=MID)
                for c, t in enumerate(cells(r)):
                    if t:
                        text(self.s, x + a + c * col(w) + .1, y, col(w) - .2, e, paras(t, z, col(w) - .3), anchor=MID)
                y += e
        return Block(lambda w, z: sum(hs(w, z)) + (.38 if heads else 0), draw, 1.5)

    def _axis(self, x, y, w, h):
        for p in (0, 25, 50, 75, 100):
            c = line(self.s, x + w * p / 100, y, x + w * p / 100, y + h, RULE, 1)
            label(self.s, x + w * p / 100 - .4, y - .27, .8, .25, f"{p}%", 11, GRAY, False)

    def forecast(self, ids, bands, heads):
        """予測の一覧。ids は (予測, 確度, 確信度, スライド) の番号の組。bands は、帯の (下, 上)。"""
        def draw(x, y, w, h, z):
            z = min(z, 14)
            ws = [.35, 4.2, 2.05, 1.7, .75, w - 9.05]
            xs = [x + sum(ws[:n]) for n in range(6)]
            for n, t in zip((1, 2, 4, 5), heads):
                text(self.s, xs[n], y, ws[n], .3, P(t, 12, True, TEAL), anchor=MID)
            top = y + .5
            # 行の高さを、文の行の数に合わせる
            es = [max(tall(self.items[i][1], 12, ws[m] - .1) for m, i in ((1, p), (5, r))) + .1 for p, q, c, r in ids]
            es = [v * (h - .5) / sum(es) for v in es]
            self._axis(xs[3], top, 1.5, h - .5)
            for n, ((p, q, c, r), (lo, hi)) in enumerate(zip(ids, bands)):
                y0, e = top + sum(es[:n]), es[n]
                line(self.s, x, y0, x + w, y0, RULE, 1)
                bar = box(self.s, xs[3] + 1.5 * lo / 100, y0 + e / 2 - .09, 1.5 * (hi - lo) / 100, .18, "", "strong")
                bar.fill.fore_color.theme_color = ORANGE if lo >= 50 else GRAY
                text(self.s, xs[0], y0, ws[0], e, P(self.kind(p), 14, True, TEAL), anchor=MID)
                for m, i, bold in ((1, p, False), (2, q, True), (4, c, False), (5, r, False)):
                    text(self.s, xs[m], y0, ws[m] - .05, e, paras(self.items[i][1], 12, ws[m] - .1, bold), anchor=MID)
        return self.fixed(.5 + .45 * len(ids), draw, 1.0)

    def strip(self, *cells):
        """年ごとの、公表の有無。cells は (年, 番号, 有るか)。"""
        def draw(x, y, w, h, z):
            e = w / len(cells)
            for n, (year, i, on) in enumerate(cells):
                label(self.s, x + n * e, y, e, .32, year, 14, INK)
                box(self.s, x + n * e + .05, y + .36, e - .1, h - .36, P(self.items[i][1], 16, True, WHITE if on else INK), "strong" if on else "plain", pad=.03)
        return self.fixed(.95, draw, 1.2)

    def scale(self, *rows):
        """確度の語と、確率の幅。rows は (番号, 下, 上)。"""
        def draw(x, y, w, h, z):
            a, b = 2.3, 4.6
            top, e = y + .3, (h - .3) / len(rows)
            self._axis(x + a, top, b, h - .3)
            for n, (i, lo, hi) in enumerate(rows):
                y0 = top + n * e
                text(self.s, x, y0, a - .2, e, P(self.kind(i), 16, True, TEAL), anchor=MID)
                box(self.s, x + a + b * lo / 100, y0 + e * .22, b * (hi - lo) / 100, e * .56, "", "strong").fill.fore_color.theme_color = ORANGE if lo >= 50 else GRAY
                text(self.s, x + a + b + .3, y0, w - a - b - .3, e, paras(self.items[i][1], 15, w - a - b - .4), anchor=MID)
        return self.fixed(.3 + .52 * len(rows), draw, 1.4)

    def bars(self, *rows, unit=.75, key=None, ref=None):
        """長さを比べる棒。rows は (値の番号, 値, 一部の値か None, 一部を説明する番号か None)。棒の長さは 0 から始める。ref は (値, 名前) で、境目の線を引く。"""
        most = max(r[1] for r in rows)
        key = key or self.kind

        def draw(x, y, w, h, z):
            a, b = 3.0, w - 3.0 - 3.3
            e = h / len(rows)
            line(self.s, x + a, y, x + a, y + h, GRAY, 1.25)
            for n, (i, v, part, note) in enumerate(rows):
                y0 = y + n * e
                text(self.s, x, y0, a - .2, e, P("\v".join(wrap(key(i), 15, a - .3)), 15, True, TEAL), anchor=MID)
                last = n == len(rows) - 1
                sh = box(self.s, x + a, y0 + e * .2, b * v / most, e * .6, "", "strong")
                sh.fill.fore_color.theme_color = TEAL if v == most else GRAY
                if part:
                    p = box(self.s, x + a + b * (v - part) / most, y0 + e * .2, b * part / most, e * .6, paras(self.items[note][1], 14, b * part / most - .3), "warn", pad=.1)
                    p.line.color.theme_color, p.line.width = TEAL, Pt(1.25)
                if ref and n == 0:
                    c = x + a + b * ref[0] / most
                    dashed(line(self.s, c, y - .05, c, y + h, ORANGE, 2))
                    label(self.s, c - .8, y - .33, 1.6, .28, ref[1], 13, ORANGE)
                t = self.items[i][1]
                left = x + a + b * max(v, ref[0] if ref and v < ref[0] else 0) / most + .15      # 境目の線に、文字を重ねない
                room = x + w - left
                text(self.s, left, y0, room, e, paras(t, 22 if len(t) < 12 else 16, room - .1, True), anchor=MID)
        return self.fixed(unit * len(rows), draw, 1.7)

    def calendar(self, first, months, *rows, text_w=5.7, a=2.35, one=False):
        """月の目盛りと、予定。rows は (番号, 始まりの月, 終わりの月, 色)。月は first からの数で、終わりが None なら1つの時点。"""
        def t_of(i, z, w):
            return tall(self.items[i][1], z, w)

        def hs(w, z):
            z = min(z, 15)
            return [max(t_of(i, z, text_w - .2), (tall(self.name(i), 13, a - .2) if self.kind(i) == self.name(i) else (1 if one else 2) * 13 * EM_)) + .12 * self.pad for i, *_ in rows]

        def draw(x, y, w, h, z):
            z = min(z, 15)
            x0, b = x + a, w - a - text_w - .25
            m = b / months
            for n in range(months):
                k = (first + n - 1) % 12 + 1
                if n % 3 == 0:
                    label(self.s, x0 + n * m - .1, y, .5, .28, f"{k}月", 11, GRAY, False)
            y, h = y + .3, h - .3
            for n in range(0, months + 1, 3):
                line(self.s, x0 + n * m, y, x0 + n * m, y + h, RULE, 1)
            each = hs(w, z)
            k = h / sum(each)
            for (i, p, q, kd), e in zip(rows, each):
                e *= k
                line(self.s, x, y, x + w, y, RULE, 1)
                if self.kind(i) == self.name(i):
                    text(self.s, x, y, a - .1, e, P("\v".join(wrap(self.name(i), 13, a - .2)), 13, True, TEAL), anchor=MID)
                elif one:
                    text(self.s, x, y, 1.15, e, P(self.kind(i), 12, True, TEAL), anchor=MID)
                    text(self.s, x + 1.15, y, a - 1.2, e, P("\v".join(wrap(self.name(i), 12, a - 1.2)), 12, True), anchor=MID)
                else:
                    text(self.s, x, y, a - .1, e, [P(self.kind(i), 12, True, TEAL), P("\v".join(wrap(self.name(i), 12, a - .2)), 12, True)], anchor=MID)
                if q is None:
                    dot(self.s, x0 + p * m, y + e / 2, .11, True, ORANGE)
                elif isinstance(q, list):
                    for v in q:
                        dot(self.s, x0 + v * m, y + e / 2, .11, True, ORANGE)
                else:
                    box(self.s, x0 + p * m, y + e / 2 - .1, (q - p) * m, .2, "", kd)
                text(self.s, x + w - text_w, y, text_w, e, paras(self.items[i][1], z, text_w - .1), anchor=MID)
                y += e
        return Block(lambda w, z: sum(hs(w, z)) + .3, draw, 1.4)

    def nets(self):
        """通信の機器の考え方。左は乗っ取った機器のつながり、右は通信事業者のルーター。左と右は、別の勧告のため結ばない。"""
        def draw(x, y, w, h, z):
            s, half = self.s, (w - .3) / 2
            box(s, x, y, half, h, "", "line")
            pts = [(.12, .3), (.3, .72), (.42, .25), (.58, .68), (.72, .28), (.88, .65)]
            at = [(x + half * p, y + h * q) for p, q in pts]
            for p, q in ((0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 5), (4, 5)):
                line(s, *at[p], *at[q], ORANGE, 1.5)
            for p in at:
                dot(s, *p, .13, True, ORANGE)
            x1 = x + half + .3
            box(s, x1, y, half * .7, h, "", "line")
            for n, t in enumerate(("基幹ルーター", "境界ルーター")):
                box(s, x1 + .2 + n * 1.95, y + h * .28, 1.6, h * .44, P(t, 14, True, WHITE), "strong", pad=.03)
            line(s, x1 + 1.8, y + h / 2, x1 + 2.15, y + h / 2, GRAY, 1.5)
            box(s, x1 + half * .8, y + h * .28, half * .2, h * .44, P("他の網", 14, True), "plain", pad=.03)
            dashed(arrow(s, x1 + 3.75, y + h / 2, x1 + half * .8 - .03, y + h / 2, ORANGE, 2))
        return self.fixed(1.25, draw, 1.2)
