"""中身の組み立て。文の量から、字の大きさと高さを決め、中身の領域(TOP から BOTTOM)に収める。
図の部品は figures.py にある。

使い方:
  k = K(prs, d)                          題、要点、脚注の枠を作る
  k.put(k.grid(0, 8), k.notes(8))        上から順に積む。番号は、原稿の中身の番号(0 から)

中身の番号は、a, b と書くと a から b の前まで、[1, 3] と書くとその番号だけを指す。
見出しが「A / B」の中身は、A を種類、B を項目として扱う。手順の「手順 / X」は、X だけを見せる。
  grid    表。種類と項目の組。col=0 なら種類を列、col=1 なら項目を列にする
  rows    1つの中身を1行にした表。左が見出し、右が文
  steps   縦の手順。左に見出し、右に箱
  flow    横の手順か、つながり。箱を矢印で結ぶ
  cards   横に並ぶ箱。矢印なし
  tree    上の1つから、下の箱へ分かれる
  change  前と後。2つの箱を矢印で結ぶ
  decide  問いの箱から、「はい」「いいえ」で分かれる
  panels  横に並ぶ囲み。1つの囲みに、項目の名前と文の組を入れる
  links   原因と結果の組を、1行ずつ
  title   途中に置く小見出し
  notes   説明。左に見出し、右に文。warn の番号だけ、橙の地にする
  side    2つを左右に並べる
  badge   右上の札。seen は、文のまま載せずに図の形で示した中身の届け出。使っていない中身があると、道具が止める
"""
import re

from parts import *
from parts import _runs  # noqa: F401

EM = 1.42 / 72              # 1行の高さ(字の大きさに掛ける)。Yu Gothic の行の高さに余裕を見る
SIZES = (20, 19, 18, 17, 16, 15, 14)


def units(t):
    return sum(1 if ord(c) > 0x2E7F or c in "→「」、。" else .56 for c in t)


TAILS = "マップ|ポリシー|ルール|グループ|イベント|レベル|プロファイル|モード|ファイル|検出|検査|分析|結果"          # 長い語を切るときの、語の後半
KATA, KAN, LAT = "[ァ-ヶー]", "[一-龥々〇]", "[!-~]"


def _cuts(t):
    """行を改めてよい位置と、その良さ(大きいほどよい)。語の途中は入れない。"""
    out, depth = {}, 0
    for i in range(1, len(t)):
        a, b = t[i - 1], t[i]
        depth += (a in "（「") - (a in "）」")
        if b in "、。）」 :：ー・ぁぃぅぇぉっゃゅょァィゥェォッャュョん%" or a in "（「":
            continue
        c = t[i - 2] if a == " " and i > 1 else a                  # 空白の前の字で見る
        v = None
        if c in "、。:：":
            v = 3
        elif c in "）」" and b not in "のをにはがでと":
            v = 2
        elif b in "（「":
            v = 1.6
        elif c in "はがをにでともや" and not re.match("[ぁ-ん]", b) and t[i:i + 2] != "方の" and (i < 3 or t[i - 3:i - 1] != "ため"):
            v = 2
        elif c == "の" and not re.match("[ぁ-ん]", b):
            v = 1.2
        elif c == ">":
            v = 1
        elif re.match("[ぁ-ん]", c) and t[i] != "方" and re.match(f"{KAN}|{KATA}|{LAT}", b):
            v = 1
        elif a == " ":
            v = .5 if re.match(LAT, c) and re.match(LAT, b) else 0
        elif (re.match(KATA, a) and re.match(KAN, b)) or (re.match(KAN, a) and re.match(KATA, b)):
            v = .3
        elif re.match(TAILS, t[i:]) and t[i - 2:i] != "プロ" and re.match(f"{KATA}|{KAN}", a):
            v = .2
        if v is not None:
            out[i] = v - (1 if depth else 0)
    return out


def wrap(t, size, w):
    """文を、語の途中で切らずに、幅 w の行に分ける。行の数を最小にし、その中で、切れ目がよく、長さのそろう分け方を選ぶ。"""
    limit = max(4, w * 72 * .93 / size)
    if units(t) <= limit:
        return [t]
    cuts = {0: 3, **_cuts(t), len(t): 3}
    pos = sorted(cuts)
    best = {0: (0, 0, None)}
    for j in pos[1:]:
        for i in pos:
            if i >= j:
                break
            if i not in best:
                continue
            u = units(t[i:j].strip())
            over = max(0, u - limit)
            c = best[i][1] + (1 - min(u, limit) / limit) ** 2 * (.7 if j == len(t) else 1) + (3 - cuts[j]) * .09 + over * 20 + (2 if u < 2 else 0)
            n = best[i][0] + 1
            if j not in best or (n * 3 + c) < (best[j][0] * 3 + best[j][1]):
                best[j] = (n, c, i)
    out, j = [], len(t)
    while j:
        i = best[j][2]
        out.append(t[i:j].strip())
        j = i
    out = out[::-1]
    # それでも収まらない語は、字で切る
    final = []
    for x in out:
        while units(x) > limit * 1.04:
            k = next(k for k in range(1, len(x) + 1) if units(x[:k]) > limit)
            final.append(x[:k - 1])
            x = x[k - 1:]
        final.append(x)
    return final


def paras(texts, size, w, bold=False, color=INK, bullet=False, before=3):
    """1つ以上の文を、段落にする。2つ以上のときは、箇条書きにする。"""
    texts = [texts] if isinstance(texts, str) else texts
    b = bullet or len(texts) > 1
    return [P("\v".join(wrap(t, size, w - (size * 1.1 / 72 if b else 0))), size, bold, color, bullet=b, before=before if i else 0) for i, t in enumerate(texts)]


def tall(texts, size, w, before=3):
    ps = paras(texts, size, w)
    return sum(p.text.count("\v") + 1 for p in ps) * size * EM + (len(ps) - 1) * before / 72


class Items(list):
    """原稿の中身。使った番号を覚える。使っていない中身は、画面に出ないため、道具が止める。"""

    def __init__(self, rows):
        super().__init__(rows)
        self.used = set()

    def __getitem__(self, i):
        if isinstance(i, int):
            self.used.add(i % len(self) if self else i)
        return super().__getitem__(i)


class Block:
    grow = 1.6

    def __init__(self, need, draw, grow=None):
        self.need, self.draw = need, draw
        if grow:
            self.grow = grow


class K:
    def __init__(self, prs, d, *breaks, half=None):
        self.d, self.items, self.pad = d, Items(d["lines"]), 1
        d["items"] = self.items
        lines = wrap(d["point"], POINT, WIDTH)
        cuts = []
        if breaks:
            cuts = breaks
        elif len(lines) > 1:
            cuts = [lines[0] + (" " if lines[0] + " " in d["point"] else "")]
        try:
            self.s = page(prs, d, *cuts)
        except ValueError:
            self.s = page(prs, d)

    # ---- 原稿から取る
    def idx(self, *a):
        if len(a) == 2 and all(isinstance(x, int) for x in a):
            return list(range(*a))
        out = []
        for x in a:
            out += x if isinstance(x, (list, range)) else [x]
        return out

    def name(self, i):
        return self.items[i][0].split(" / ")[-1]

    def seen(self, *a):
        """文のまま載せず、図の形で示した中身を届け出る。画面のどこで分かるかを、組み立てる者が確かめてから書く。"""
        self.items.used.update(self.idx(*a))

    def kind(self, i):
        return self.items[i][0].split(" / ")[0]

    def pairs(self, *a, label=None):
        """同じ見出しの中身を、1つにまとめる。"""
        out = []
        for i in self.idx(*a):
            if isinstance(i, tuple):
                out.append((i[0], [self.items[j][1] for j in self.idx(*i[1:])]))
                continue
            n, t = (label or self.name)(i), self.items[i][1]
            if out and out[-1][0] == n:
                out[-1][1].append(t)
            else:
                out.append((n, [t]))
        return out

    # ---- 積む
    def put(self, *blocks, top=TOP, bottom=BOTTOM, gap=.25, sizes=SIZES):
        full = gap
        for size, self.pad in [(z, 1) for z in sizes] + [(14, .55), (13, .55), (12, .5)]:      # 収まらないときは、余白も詰める
            gap = full * self.pad
            room = bottom - top - gap * (len(blocks) - 1)
            need = [b.need(WIDTH, size) for b in blocks]
            if sum(need) <= room:
                break
        else:
            self.d.setdefault("problems", []).append(f"中身が、いちばん小さい字でも収まらない(高さ {sum(need):.2f} インチ、置ける高さ {room:.2f} インチ)")
        slack = max(0, room - sum(need))
        extra = [min(n * (b.grow - 1), slack * n / sum(need)) for n, b in zip(need, blocks)]
        left = slack - sum(extra)
        y, pad = top, min(.3, left / max(1, len(blocks)))
        for b, n, e in zip(blocks, need, extra):
            b.draw(L, y, WIDTH, n + e, size)
            y += n + e + gap + pad
        return self.s

    # ---- 部品
    def side(self, a, b, ratio=.5, gap=.4):
        def ws(w):
            return (w - gap) * ratio, (w - gap) * (1 - ratio)

        def draw(x, y, w, h, size):
            p, q = ws(w)
            a.draw(x, y, p, h, size)
            b.draw(x + p + gap, y, q, h, size)
        return Block(lambda w, z: max(a.need(ws(w)[0], z), b.need(ws(w)[1], z)), draw)

    def title(self, value, color=TEAL):
        return Block(lambda w, z: .32, lambda x, y, w, h, z: text(self.s, x, y, w, .32, head(value, color), anchor=MID), 1.01)

    def notes(self, *a, warn=(), label_w=LABEL, rule=True, key=None, chips=None):
        key = key or self.name
        rows = self.pairs(*a, label=key)
        warn = [key(i) for i in ([warn] if isinstance(warn, int) else warn)]

        def hs(w, z):
            z = min(z, 18)
            return [max(tall(t, z, w - label_w - .3), tall(n, min(15, z + 1), label_w - .4)) + .14 * self.pad for n, t in rows]

        def draw(x, y, w, h, z):
            z = min(z, 18)
            each = hs(w, z)
            k = h / sum(each)
            for (n, t), e in zip(rows, each):
                e *= k
                hot = n in warn
                if hot:
                    box(self.s, x, y + .03, w, e - .06, "", "warn")
                elif rule:
                    line(self.s, x, y, x + w, y, RULE, 1)
                if chips:
                    chip = box(self.s, x + .05, y + e / 2 - .13, .26, .26, "", "plain")
                    chip.fill.fore_color.rgb = RGBColor.from_string(chips[rows.index((n, t))])
                text(self.s, x + (.45 if chips else .15), y, label_w - (.55 if chips else .25), e, P("\v".join(wrap(n, min(15, z + 1), label_w - .4)), min(15, z + 1), True, ORANGE if hot else TEAL), anchor=MID)
                text(self.s, x + label_w + .15, y, w - label_w - .2, e, paras(t, z, w - label_w - .3), anchor=MID)
                y += e
        return Block(lambda w, z: sum(hs(w, z)), draw, 1.5)

    def list(self, *a, **o):
        """見出しが「A / B」の中身のうち、A だけを見せる説明。"""
        return self.notes(*a, key=self.kind, **o)

    def badge(self, i, value=None):
        """右上の札。架空の例などの、スライド全体の位置づけを示す。"""
        t = self.items[i][1]
        box(self.s, R - 2.6, .4, 2.6, .42, P(value or t, 14, True, ORANGE), "warn", pad=.05)

    def banner(self, i):
        """読み解く対象の文を、そのまま大きく見せる。"""
        t = self.items[i][1]
        return Block(lambda w, z: .95, lambda x, y, w, h, z: box(self.s, x, y, w, h, [P(self.name(i), 14, True, TEAL), P(t, 20, True, before=2)], "plain"), 1.2)

    def links(self, *groups):
        """原因と結果の組を、1行ずつ並べる。1つの組は [原因, 結果] の番号。"""
        gap, side = .25, 2.0

        def hs(w, z):
            b = (w - side - .9) / 2 - .5
            return [max(tall(self.items[i][1], z, b) for i in g) + 14 * EM + .3 for g in groups]

        def draw(x, y, w, h, z):
            each = hs(w, z)
            k, b = (h - gap * (len(groups) - 1)) / sum(each), (w - side - .9) / 2
            for g, e in zip(groups, each):
                e *= k
                text(self.s, x, y, side - .1, e, head(self.kind(g[0]), size=16), anchor=MID)
                for n, i in enumerate(g):
                    x0 = x + side + n * (b + .9)
                    box(self.s, x0, y, b, e, [P(self.name(i), 14, True, TEAL if n == 0 else ORANGE), *paras(self.items[i][1], z, b - .5)], ("main", "warn")[n], align=LEFT, pad=.25)
                arrow(self.s, x + side + b + .1, y + e / 2, x + side + b + .8, y + e / 2, width=4)
                y += e + gap
        return Block(lambda w, z: sum(hs(w, z)) + gap * (len(groups) - 1), draw)

    def grid4(self, *a):
        """2列の箱。4つほどの、同じ重みの項目。"""
        ix = self.idx(*a)
        pairs = [self.cards(ix[i:i + 2]) for i in range(0, len(ix), 2)]
        gap = .3

        def draw(x, y, w, h, z):
            e = (h - gap * (len(pairs) - 1)) / len(pairs)
            for p in pairs:
                p.draw(x, y, w, e, z)
                y += e + gap
        return Block(lambda w, z: max(p.need(w, z) for p in pairs) * len(pairs) + gap * (len(pairs) - 1), draw, 2.2)

    def matrix(self, rows, widths=None, pick=None, header=True, first=True):
        """文字の表。セルは文字列か、文字列のリスト。"""
        n = max(len(r) for r in rows)

        def ws(w):
            if widths:
                fixed = sum(x for x in widths if x)
                free = [x for x in widths if not x]
                return [x or (w - fixed) / len(free) for x in widths]
            return [LABEL] + [(w - LABEL) / (n - 1)] * (n - 1) if first else [w / n] * n

        def cell(v, r, c, w, z):
            if header and r == 0:
                return paras(v, 16, w - .3, True, WHITE if pick in (None, c) else INK) if v else ""
            if first and c == 0:
                return paras(v, min(15, z + 1), w - .3, True, TEAL)
            return paras(v, z, w - .3) if v else ""

        def hs(w, z):
            out = []
            for r, row in enumerate(rows):
                top = 0
                for c, v in enumerate(row):
                    if v:
                        y = 16 if header and r == 0 else min(15, z + 1) if first and c == 0 else z
                        top = max(top, tall(v, y, ws(w)[c] - .3))
                out.append(top + (.16 if header and r == 0 else .26 * self.pad))
            return out

        def draw(x, y, w, h, z):
            each = hs(w, z)
            body = sum(each[1:]) if header else sum(each)
            k = (h - (each[0] if header else 0)) / body
            each = [e if header and i == 0 else e * k for i, e in enumerate(each)]
            table(self.s, y, ws(w), [[cell(v, r, c, ws(w)[c], z) for c, v in enumerate(row)] for r, row in enumerate(rows)],
                  each, x=x, header=header, first=first, pick=pick)
        return Block(lambda w, z: sum(hs(w, z)), draw)

    def grid(self, *a, col=1, pick=None, widths=None, corner="", head=None):
        """見出しが「A / B」の中身を表にする。col=1 なら B を列、col=0 なら A を列にする。"""
        heads, sides, cells = [], [], {}
        for i in self.idx(*a):
            p = self.items[i][0].split(" / ")
            c, r = (p[-1], p[0]) if col else (head or p[0], p[-1])
            if c not in heads:
                heads.append(c)
            if r not in sides:
                sides.append(r)
            cells.setdefault((r, c), []).append(self.items[i][1])
        rows = [[corner, *heads]] + [[r, *[cells.get((r, c), "") for c in heads]] for r in sides]
        return self.matrix(rows, widths, pick)

    def rows(self, *a, head=None, widths=None):
        """1つの中身を1行にした表。"""
        body = [[n, t] for n, t in self.pairs(*a)]
        return self.matrix(([list(head)] if head else []) + body, widths or [3.2, None], header=bool(head))

    def gap(self):
        return .22 if self.pad == 1 else .15

    def steps(self, *a, label_w=LABEL, last="strong", kinds=None, full=False):
        rows = self.pairs(*a, label=(lambda i: self.items[i][0].replace(" / ", "\n")) if full else None)

        def hs(w, z):
            return [max(tall(t, z, w - label_w - .5) + .2 * self.pad, sum(tall(m, min(15, z + 1), label_w - .6) for m in n.split("\n"))) for n, t in rows]

        def draw(x, y, w, h, z):
            each, gap = hs(w, z), self.gap()
            k = (h - self.gap() * (len(rows) - 1)) / sum(each)
            for i, ((n, t), e) in enumerate(zip(rows, each)):
                e *= k
                kd = kinds[i] if kinds else last if i == len(rows) - 1 else "main"
                text(self.s, x, y, .45, e, P(str(i + 1), 22, True, TEAL), anchor=MID)
                text(self.s, x + .42, y, label_w - .5, e, P("\v".join(x for m in n.split("\n") for x in wrap(m, min(15, z + 1), label_w - .6)), min(15, z + 1), True, TEAL), anchor=MID)
                box(self.s, x + label_w, y, w - label_w, e, paras(t, z, w - label_w - .5, color=WHITE if kd == "strong" else INK), kd, align=LEFT, pad=.22)
                if i:
                    mid = x + label_w + .6
                    arrow(self.s, mid, y - gap + .01, mid, y - .01, width=2)
                y += e + gap
        return Block(lambda w, z: sum(hs(w, z)) + self.gap() * (len(rows) - 1), draw)

    def _row(self, rows, tips, kinds, gap, align, ratio=None):
        n = len(rows)

        def ws(w):
            free = w - gap * (n - 1)
            return [free * r / sum(ratio) for r in ratio] if ratio else [free / n] * n

        def top(w):
            return max(tall(a, 15, b) for (a, _), b in zip(rows, ws(w)) if a) + .08 if any(a for a, _ in rows) else 0

        def draw(x, y, w, h, z):
            t0 = top(w)
            for i, ((a, t), b) in enumerate(zip(rows, ws(w))):
                kd = kinds[i] if isinstance(kinds, (list, tuple)) else kinds
                if a:
                    text(self.s, x, y, b, t0 - .05, P("\v".join(wrap(a, 15, b)), HEAD, True, TEAL), anchor=DOWN)
                body = paras(t, z, b - .44, color=WHITE if kd == "strong" else INK)
                box(self.s, x, y + t0, b, h - t0, body, kd, align=LEFT if len(t) > 1 or body[0].text.count("\v") > 1 or align == LEFT else CENTER, pad=.2)
                if tips and i:
                    m = y + t0 + (h - t0) / 2
                    arrow(self.s, x - gap + .05, m, x - .05, m, width=3)
                x += b + gap
        return Block(lambda w, z: top(w) + max(tall(t, z, b - .44) for (_, t), b in zip(rows, ws(w))) + .3 * self.pad, draw, 1.9)

    def flow(self, *a, kinds=None, ratio=None, last="strong"):
        rows = self.pairs(*a)
        return self._row(rows, True, kinds or ["main"] * (len(rows) - 1) + [last], .5, CENTER, ratio)

    def cards(self, *a, kinds="main", ratio=None, names=True, key=None):
        rows = self.pairs(*a, label=key)
        if not names:
            rows = [("", [t]) for _, ts in rows for t in ts]
        return self._row(rows, False, kinds, .3, CENTER, ratio)

    def change(self, before, after, kinds=("plain", "main")):
        """前と後。before と after は、番号のリスト。箱の上に種類、箱の中に項目と文を置く。"""
        sides = [before, after]

        def body(ix, w, z, color=INK):
            out = []
            for n, i in enumerate(ix):
                nm = self.name(i)
                out.append(P(nm, 14, True, GRAY if ix is before else TEAL, before=8 if n else 0))
                out += [P(p.text, z + (2 if not n else 0), not n, color) for p in paras(self.items[i][1], z + (2 if not n else 0), w)]
            return out

        def need(w, z):
            b = (w - 1.0) / 2 - .5
            return .4 + max(sum(15 * EM + .11 + tall(self.items[i][1], z + 2, b) for i in ix) for ix in sides) + .3

        def draw(x, y, w, h, z):
            b = (w - 1.0) / 2
            for n, ix in enumerate(sides):
                x0 = x + n * (b + 1.0)
                text(self.s, x0, y, b, .36, head(self.kind(ix[0]), GRAY if n == 0 else TEAL, 16), anchor=MID)
                box(self.s, x0, y + .4, b, h - .4, body(ix, b - .5, z), kinds[n], align=LEFT, pad=.25)
            m = y + .4 + (h - .4) / 2
            arrow(self.s, x + b + .15, m, x + b + .85, m, width=5)
        return Block(need, draw, 1.8)

    def panels(self, *groups, kinds=None, by=0):
        """横に並ぶ囲み。1つの囲みに、同じ種類の中身を、項目の名前と文の組で入れる。"""
        gap = .35

        def need(w, z):
            b = (w - gap * (len(groups) - 1)) / len(groups) - .5
            return .4 + max(sum(14 * EM + .1 + tall(self.items[i][1], z, b) for i in g) for g in groups) + .24 * self.pad

        def draw(x, y, w, h, z):
            b = (w - gap * (len(groups) - 1)) / len(groups)
            for n, g in enumerate(groups):
                body = []
                for m, i in enumerate(g):
                    body.append(P(self.kind(i) if by else self.name(i), 14, True, TEAL, before=8 if m else 0))
                    body += paras(self.items[i][1], z, b - .5)
                text(self.s, x, y, b, .36, head(self.name(g[0]) if by else self.kind(g[0]), INK, 16), anchor=MID)
                box(self.s, x, y + .4, b, h - .4, body, (kinds or ["main"] * len(groups))[n], align=LEFT, pad=.25)
                x += b + gap
        return Block(need, draw)

    def tree(self, root, *a, ratio=None, kinds="main", names=True):
        """上の1つから、下の箱へ分かれる。root は番号か、文字列。"""
        rows = self.pairs(*a)
        if not names:
            rows = [("", [t]) for _, ts in rows for t in ts]
        label, top = ("", root) if isinstance(root, str) else (self.name(root), self.items[root][1])
        low = self._row(rows, False, kinds, .3, CENTER, ratio)

        def hh(w, z):
            return tall(top, z, w * .72) + (15 * EM if label else 0) + .22

        def draw(x, y, w, h, z):
            t = hh(w, z)
            tw = w * .8
            box(self.s, x + (w - tw) / 2, y, tw, t, ([P(re.sub(r"^問い.?: ", "", label), HEAD, True, WHITE)] if label else []) + paras(top, z, tw - .4, not label, WHITE), "strong")
            n = len(rows)
            free = w - .3 * (n - 1)
            b = [free * r / sum(ratio) for r in ratio] if ratio else [free / n] * n
            y1, y2, cx = y + t, y + t + .42, x + w / 2
            line(self.s, cx, y1, cx, y1 + .2, TEAL, 2)
            mids, x0 = [], x
            for v in b:
                mids.append(x0 + v / 2)
                x0 += v + .3
            if n > 1:
                line(self.s, mids[0], y1 + .2, mids[-1], y1 + .2, TEAL, 2)
            for m in mids:
                line(self.s, m, y1 + .2, m, y2, TEAL, 2)
            low.draw(x, y2 + .03, w, h - t - .45, z)
        return Block(lambda w, z: hh(w, z) + .45 + low.need(w, z), draw)

    def decide(self, *qs, end=None, qw=.44):
        """問いの列。1件は (問い, 右に出る答え, 右の文, 下に出る答え)。文は番号か文字列。end は最後に下へ出た先の文。"""
        def val(v, label=False):
            if isinstance(v, str):
                return v
            return self.kind(v) if label and ":" in self.kind(v) else self.items[v][1]
        qs = [(val(q, True), a, val(t), b) for q, a, t, b in qs]
        qs = [(re.sub(r"^問い[一二三]?: ?", "", q), a, t, b) for q, a, t, b in qs]
        cut = lambda v: re.sub(r'^「(はい|いいえ)」なら、', '', v)          # 矢印の札と同じ語は、箱の中で繰り返さない
        qs = [(q, a, cut(t), b) for q, a, t, b in qs]
        end = cut(val(end)) if end is not None else None
        gap, side = .5, 1.0

        def hs(w, z):
            q, r = w * qw, w * (1 - qw) - side
            out = [max(tall(a, z, q - .5), tall(t, z, r - .5)) + .3 for a, _, t, _ in qs]
            return out + ([tall(end, z, w - .5) + .24] if end else [])

        def draw(x, y, w, h, z):
            each = hs(w, z)
            k = (h - gap * (len(each) - 1)) / sum(each)
            q, r = w * qw, w * (1 - qw) - side
            for i, (a, yes, t, no) in enumerate(qs):
                e = each[i] * k
                box(self.s, x, y, q, e, paras(a, z, q - .5, True), "focus", pad=.22)
                arrow(self.s, x + q + .05, y + e / 2, x + q + side - .05, y + e / 2)
                text(self.s, x + q, y + e / 2 - .42, side - .1, .36, P(yes, 15, True, TEAL), CENTER, DOWN)
                box(self.s, x + q + side, y, r, e, paras(t, z, r - .5), "main", align=LEFT, pad=.22)
                if i < len(each) - 1:
                    m = x + q / 2
                    arrow(self.s, m, y + e + .04, m, y + e + gap - .04)
                    text(self.s, m + .15, y + e, 1.2, gap, P(no, 15, True, TEAL), anchor=MID)
                y += e + gap
            if end:
                box(self.s, x, y, w, each[-1] * k, paras(end, z, w - .5), "plain", align=LEFT, pad=.22)
        return Block(lambda w, z: sum(hs(w, z)) + gap * (len(qs) - (0 if end else 1)), draw)


def shut(prs, d):
    """章のまとめ。要点と中身の改行を、文の量から決める。"""
    lines = wrap(d["point"], POINT, WIDTH)
    items = [t for _, t in d["lines"]]
    z = 22 if len(items) < 3 else 18 if len(items) < 4 else 17
    return summary(prs, d, *([lines[0] + (" " if lines[0] + " " in d["point"] else "")] if len(lines) > 1 else []), cuts=[[x for x in wrap(t, z, WIDTH - 1.1)[:-1]] for t in items])


__all__ = ["K", "cover", "shut", "ORANGE", "GRAY"]
