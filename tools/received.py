#!/usr/bin/env python3
"""仕上がった資料(.pptx)を読み、元の主張、数値、限定、用語とのずれを挙げる。AI は使わない。

使い方:
  python3 tools/received.py handoff <資料のディレクトリ> --out <置き場> [--chapter ch5]
      渡す原稿(handoff.md)と、照合の元(handoff.yaml)を書く
  python3 tools/received.py check <仕上がった.pptx> --base <handoff.yaml> [--json] [--queue <書き出すファイル>]
      ずれを挙げる。--queue は、要点が言い換えられたスライドだけを、元の文と並べて書き出す(AI の検査に渡す分)
  python3 tools/received.py read <仕上がった.pptx>                       読み取った文を出す

文だけの原稿から仕上げる工程では、tools/finish.py と check.py(K07-50、K07-53、K08-14)が、この照合を使う。
設計と測定の結果は docs/records/received-deck.md。
"""
import argparse
import collections
import json
import math
import re
import sys
import unicodedata
from fractions import Fraction
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---------------------------------------------------------------- 文の正規化と、語の取り出し

KANJI = "一-龥々〆ヶ"
WORD_RE = re.compile(rf"[{KANJI}]+|[ァ-ヴー]{{2,}}|[A-Za-z][A-Za-z&+.-]*[A-Za-z]|[A-Za-z]")
SENT_RE = re.compile(r"(?<=[。！？!?])|\n")


def norm(s):
    s = re.sub(r"[①-⑳○◯×✕✓]", "", str(s or ""))           # 項目の番号と、丸やばつの印は読まない
    s = re.sub(r"\s+", "", unicodedata.normalize("NFKC", s))
    return s.replace("すべて", "全て").replace("ひとつ", "一つ")


def sents(s):
    """文に分ける。括弧の中の句点では分けない。"""
    out, depth, cur = [], 0, ""
    for ch in str(s or ""):
        depth += (ch in "(（「『") - (ch in ")）」』")
        if ch == "\n" or (ch in "。！？!?" and depth <= 0):
            out.append(cur)
            cur, depth = "", 0
        else:
            cur += ch
    return [x.strip() for x in out + [cur] if x.strip()]


def clauses(s):
    """文と、読点で分けた句(手がかりが2つ以上のもの)。"""
    return [s] + [c for c in s.split("、") if c != s and len(feats(c)) >= 2]


def loose(s):
    """並べ方の字の違い(「全角と半角」「全角・半角」)を除いた形。"""
    return re.sub(r"[と・や、]", "", s)


def stem(t):
    """用語の、文の中で形が変わらない部分。動詞(「上げる」)は、終わりの1字を除く。"""
    return t[:-1] if re.search(rf"[{KANJI}][ぁ-ん]*[うくすつぬむるぐぶ]$", t) else t


def feats(s):
    """内容を表す手がかり。漢字の並びは2字ずつ、1字だけの漢字、カタカナ語、英字の語。"""
    out = set()
    for w in WORD_RE.findall(norm(s)):
        if re.match(rf"[{KANJI}]", w) and len(w) > 2:
            out |= {w[i:i + 2] for i in range(len(w) - 1)}
        else:
            out.add(w.lower())
    return out


# ---------------------------------------------------------------- 数値

KNUM = {c: i for i, c in enumerate("〇一二三四五六七八九")}
COUNTERS = "桁つ人件割倍か個枚回点項種段日月年週時分秒社台語字章節所国条"
NUM_RE = re.compile(r"(約|およそ|平均)?(\d[\d,]*(?:\.\d+)?)([兆億万千]?)([%A-Za-zぁ-ん一-龥]?)")


def numbers(s):
    """文の中の数値を (値, 単位の頭の字, 境, 書かれた形, 位置) で返す。漢数字は、数える語が続くときだけ読む。"""
    s = norm(s)
    s = re.sub(rf"([〇一二三四五六七八九]+)(?=[{COUNTERS}])", lambda m: "".join(str(KNUM[c]) for c in m.group(1)), s)
    s = re.sub(r"(?<=\d)[かヶカヵ箇](?=[月所国年条])", "", s)
    out = []
    for m in NUM_RE.finditer(s):
        v = Fraction(m.group(2).replace(",", ""))
        for c, k in (("兆", 10**12), ("億", 10**8), ("万", 10**4), ("千", 1000)):
            if m.group(3) == c:
                v *= k
        unit = m.group(4) if re.match(rf"[%{COUNTERS}円社]", m.group(4) or "") else ""
        near = re.match(r"(?:[ぁ-ん一-龥]{0,1})(以上|以下|未満|超|ごと|以内)", s[m.end():])
        out.append((v, unit, near.group(1) if near else "", m.group(0), m.start(), s))
    return out


# ---------------------------------------------------------------- 限定、言い切り、否定、因果

HEDGES = {
    "場合がある": (r"場合[がもに]?ある|場合もあ|場合があ|こと[がも]あ|こともあ|可能性|おそれ|推定|かもしれ|うる|思われ",),
    "原則": (r"原則(?!と異|の書き方|でも)|基本",),
    "限る": (r"限[りっるて](?!ませ|まし)|だけ(?!でなく)|のみ|場合に|ときに?だけ|条件",),
    "多い": (r"通常|多[いくか]|一般的|普通|傾向|ときどき",),
    "案": (r"案[とでの:]|案】|案\)|\(案|^案$|提案",),
    "自己申告": (r"自己申告|回答|と答え",),
    "とは限らない": (r"限ら|限りま",),
    "範囲の印象": (r"見てきた範囲|印象|数えていな|数えていま",),
}
BY_SLIDE = {"案", "自己申告", "範囲の印象"}                    # スライドのどこか(題の札など)で示せば足りる限定
HEDGES = {k: re.compile(v[0]) for k, v in HEDGES.items()}
STRONG_RE = re.compile(r"必ず(?!しも)|常に|いつも|絶対|例外なく|一切|だけです|だけである|だけだ|のみです|のみである|しかな|しかあ|あらゆる|当然|確実に|明らかに|最も|最大|唯一")
CAUSE_RE = re.compile(r"(?:ため|ので|から|により|によって|おかげで|せいで)(?=、)")
ANTONYMS = [("前", "後"), ("開き", "閉じ"), ("上げ", "閉じ"), ("上", "下"), ("増", "減"), ("高い", "低い"), ("多い", "少ない"), ("左", "右"),
            ("内側", "外側"), ("賛成", "反対"), ("可能", "不可能"), ("縦書き", "横書き"), ("許可", "禁止"), ("最大", "最小"), ("長い", "短い"), ("早", "遅")]


def negations(s):
    """動詞ごとの、打ち消しの有無。{語幹の漢字: {True, False}}。「ても構わない」は打ち消しと数えない。"""
    s = norm(s)
    s = re.sub(r"ても(?:構いません|構わない|かまいません|かまわない|差し支えありません|差し支えない|問題ありません)", "てもよい", s)
    s = s.replace("ありません", "ない")
    s = re.sub(r"[るうくすつぬむ]必要(?:は|が)?ない", "なくてよい", s)
    s = re.sub(r"て(?:はいけません|はいけない|はならない|はなりません)", "ない", s)
    out = collections.defaultdict(set)
    for m in re.finditer(rf"([{KANJI}])([ぁ-ん]{{0,7}})", s):
        tail = m.group(2)
        if not tail:
            continue
        out[m.group(1)].add(bool(re.match(r"(?![がはもをに])[ぁ-ん]{0,3}?(?:ない|ませ|ず(?!つ)|なかっ|なく|なけれ)", tail)))
    return out


# ---------------------------------------------------------------- .pptx を読む

def read_pptx(path):
    """スライドごとの {title, lines, notes, unread}。文字のある所(枠、群、表、グラフ、SmartArt)を全て読む。"""
    from pptx import Presentation
    from pptx.oxml.ns import qn
    from pptx.util import Emu
    prs, out = Presentation(path), []

    def para(p):
        return "".join((x.text or "") for x in p.iter(qn("a:t"))).strip()

    def walk(shapes, rows, unread):
        for sh in shapes:
            if sh.shape_type == 6:
                walk(sh.shapes, rows, unread)
                continue
            at = (sh.top if sh.top is not None else Emu(0), sh.left if sh.left is not None else Emu(0))
            size = max([int(e.get("sz")) for e in sh._element.iter(qn("a:rPr"), qn("a:defRPr")) if e.get("sz")] or [0])
            kind = str(sh.placeholder_format.type) if sh.is_placeholder else ""
            if "SLIDE_NUMBER" in kind or "DATE" in kind:
                continue
            lines = []
            if getattr(sh, "has_table", False) and sh.has_table:
                for r in sh.table.rows:
                    lines.append(" / ".join(c.text.replace("\n", "") for c in r.cells if c.text.strip()))
            elif getattr(sh, "has_chart", False) and sh.has_chart:
                for plot in sh.chart.plots:
                    cats = [str(c) for c in plot.categories]
                    for se in plot.series:
                        lines += [f"{c}: {v:g}" if v is not None else c for c, v in zip(cats, se.values)]
            elif sh.has_text_frame:
                lines = [para(p) for p in sh.text_frame._txBody.iter(qn("a:p"))]
            elif sh._element.tag == qn("p:graphicFrame"):
                for rel in sh.part.rels.values():
                    if rel.reltype.endswith("/diagramData"):
                        from lxml import etree
                        root = etree.fromstring(rel.target_part.blob)
                        lines += [para(p) for p in root.iter(qn("a:p"))]
            elif sh.shape_type == 13:
                unread.append(sh.name)
            lines = [x for x in lines if x.strip()]
            if lines:
                rows.append((at, "TITLE" in kind and "SUBTITLE" not in kind, size, lines))

    for s in prs.slides:
        rows, unread = [], []
        walk(s.shapes, rows, unread)
        rows.sort(key=lambda r: r[0])
        t = next((r for r in rows if r[1]), None)
        if t is None and rows:                                  # 題の枠がなければ、いちばん大きい字の、上にある文を題とみなす
            t = max(rows, key=lambda r: (r[2], -r[0][0]))
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide and s.notes_slide.notes_text_frame else ""
        out.append({"title": " ".join(t[3]) if t else "", "lines": [x for r in rows if r is not t for x in r[3]], "notes": notes, "unread": unread})
    return out


# ---------------------------------------------------------------- 渡す原稿と、照合の元

def spec_strings(ctx, x):
    if isinstance(x, dict):
        if "fact" in x:
            _, shown, unit = ctx.value(x, "data")
            return [shown + unit]
        return [y for k, v in x.items() if k not in ("type", "highlight", "color", "colors", "kind", "id", "from", "to", "asset", "crop", "scenario")
                for y in spec_strings(ctx, v)]
    if isinstance(x, list):
        return [y for v in x for y in spec_strings(ctx, v)]
    if x is None or isinstance(x, bool):
        return []
    if re.fullmatch(r"F\d+", str(x)):
        _, shown, unit = ctx.value(x, "data")
        return [shown + unit]
    return [ctx.text(x)]


RELATIONS = {"list": "独立した項目の並び", "contrast-options": "2つの案の対比", "contrast-before-after": "前と後の対比", "structure": "上位と下位",
             "causality": "原因と結果のつながり", "item-comparison": "項目ごとの比較", "branching-flow": "条件による分かれ道", "sequence": "順序"}


def labelled(ctx, body):
    """文だけの原稿(body.type: text)の中身を、(見出し, 文) の組にする。ほかの型では None。"""
    if (body or {}).get("type") != "text":
        return None
    return [[ctx.text(x["label"]) if x.get("label") else "", ctx.text(x["text"])] for x in body.get("data") or []]


def base_of(root, chapter=None, deck=None):
    """照合の元。スライドごとの、要点、中身、限定、出典、根拠の事実と、資料の語彙。"""
    import render as R
    deck = deck or R.Deck(Path(root), "full")
    slides = []
    proof = {p["id"]: p for p in yaml.safe_load((Path(root) / "05-proof.yaml").read_text(encoding="utf-8")) or []} if (Path(root) / "05-proof.yaml").is_file() else {}
    for name in sorted((Path(root) / "07-slides").glob("*.yaml")):
        if chapter and name.stem != chapter:
            continue
        for s in yaml.safe_load(name.read_text(encoding="utf-8")) or []:
            ctx = R.Ctx(deck, s["id"], s)
            old = "headline" in s                                # 2026-12-17 より前の書式(題と要点を分けない)
            v = {} if old else deck.view(s["id"])
            facts = [deck.facts[f] for f in s.get("sources") or [] if f in deck.facts]
            slides.append({
                "id": s["id"], "title": s.get("title") or "", "point": s.get("headline") if old else v.get("point"),
                "body": [x for x in ([ctx.text(s["takeaway"])] if s.get("takeaway") else []) + spec_strings(ctx, s.get("body"))
                         + ([ctx.text(s["text"])] if s.get("text") else []) if x and not re.fullmatch(r"[A-Z]+-[\w-]+", x)],
                "lines": labelled(ctx, s.get("body")), "relation": RELATIONS.get((proof.get(s["id"]) or {}).get("relation")),
                "notes": ctx.text(s["notes"]) if s.get("notes") else "",
                "qualifiers": [str(q) for q in s.get("qualifiers") or []],
                "provenance": s.get("provenance"), "source": deck.source_names([f["id"] for f in facts]),
                "facts": [{"id": f["id"], "text": " ".join(str(x) for x in [f.get("statement"), f.get("quote"), f.get("value"), f.get("unit")] if x is not None)}
                          for f in facts]})
    terms = [{"id": t.get("id"), "term": t.get("term"), "not": (t.get("not") or []) + (t.get("excludes") or [])} for t in deck.c.terms or []]
    doc = yaml.safe_load((Path(root) / "terms.yaml").read_text(encoding="utf-8")) or {}
    chapters = [str(x) for c in deck.c.chapters or [] for x in
                [c.get("title"), c.get("question"), c.get("point"), c.get("headline")] + [y for s in c.get("sections") or [] for y in (s.get("title"), s.get("point"))] if x]
    return {"slides": slides, "terms": terms, "banned": [b.get("term") for b in doc.get("banned") or []], "frame": chapters}


def handoff(root, out, chapter=None):
    base, out = base_of(root, chapter), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "handoff.yaml").write_text(yaml.safe_dump(base, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    (out / "handoff.md").write_text(handoff_md(base), encoding="utf-8")
    return base


PROVENANCE = {"proposal": "案", "practice": "今の運用"}
RULES = """# 渡す原稿

この原稿から、発表用のスライドを作ってください。見た目、図、配置は自由に決めて構いません。文は、次の決まりを守ってください。

1. 「要点」の文は、一字も変えずに、スライドの画面に載せる。
2. 「中身」の文は、短くしたり、図や表にしたりしてよい。ただし、数値、単位、「以上」「約」「場合がある」「原則として」「〜に限り」は変えず、落とさない。
3. 「語」に挙げた語は、別の語に言い換えない。
4. 原稿にない事実、数値、理由、例を足さない。
5. 「出どころ」と「出典」は、スライドの下に小さく載せる。
6. 1枚を2枚に分けても、2枚を1枚にまとめてもよい。
7. 各スライドのノート(発表者用のメモ)の1行目に、元になった番号を [ch1-s1] の形で書く。続けて、「ノート」と「限定」の文を、変えずに写す。
8. 文字は、画像にせず、編集できる文字のまま置く。
9. 「関係」がある場合は、中身どうしの関係を示す。図や配置を選ぶ手がかりにし、この語は画面に載せない。
"""


def handoff_md(base):
    out = [RULES, "語: " + "、".join(t["term"] for t in base["terms"] if t["term"]), ""]
    for s in base["slides"]:
        out += [f"## [{s['id']}] {s['title'] or s['point']}", "", f"- 要点: {s['point']}"]
        if s.get("lines") is None:
            out += [f"- 中身: {x}" for x in s["body"]]
        else:                                                     # 文だけの原稿。同じ見出しの中身をまとめる
            out += [f"- 関係: {s['relation']}"] if s["relation"] else []
            seen = None
            for label, text in s["lines"]:
                if label and label != seen:
                    out.append(f"- 中身の見出し: {label}")
                out.append(f"  - {text}" if label else f"- 中身: {text}")
                seen = label
            pairs = {x for line in s["lines"] for x in line}
            out += [f"- 中身: {x}" for x in s["body"] if x not in pairs]
        out += [f"- 出どころ: {PROVENANCE[s['provenance']]}"] if s["provenance"] in PROVENANCE else []
        out += [f"- 出典: {'、'.join(s['source'])}"] if s["source"] else []
        out += [f"- ノート: {s['notes']}"] if s["notes"] else []
        quals = [q for q in s["qualifiers"] if norm(q) not in norm(s["point"])]
        out += ([f"- 限定: {'、'.join(quals)}"] if quals else []) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------- 照合

class Checker:
    # しきい値は、題材1(第8回の試行)の言い換えた版だけで決めた
    MISSING, MATCH, NEW = 0.45, 0.5, 0.55

    def __init__(self, base):
        self.base, self.alerts = base, []
        df = collections.Counter()
        self.E = []
        for s in base["slides"]:
            screen = [x for x in [s["point"], *s["body"]] if x]
            u = [t for x in screen for t in sents(x)]
            quals = [norm(q) for q in s["qualifiers"]]
            e = {"id": s["id"], "point": s["point"] or "", "units": [(t, feats(t)) for t in u], "clauses": [(c, feats(c)) for t in u for c in clauses(t)], "quals": quals, "source": [norm(x) for x in s.get("source") or []],
                 "all": norm("\n".join([s["title"] or ""] + screen + [s["notes"] or ""] + quals + [f["text"] for f in s["facts"]])),
                 "screen": norm("\n".join([s["title"] or ""] + screen))}
            e["feats"] = feats(e["screen"]) | feats(" ".join(quals))
            e["allfeats"] = feats(e["all"])
            e["shown"] = numbers("\n".join([s["title"] or ""] + screen))
            e["nums"] = numbers("\n".join([s["title"] or ""] + screen + [s["notes"] or ""] + [f["text"] for f in s["facts"]]))
            df.update(e["feats"])
            self.E.append(e)
        n = len(self.E)
        self.idf = lambda w: math.log((n + 1) / (df.get(w, 0) + 0.5))
        self.terms = {t["id"]: norm(t["term"]) for t in base["terms"] if t["term"]}
        self.pairs = {tuple(sorted((self.terms[t["id"]], self.terms[o]))) for t in base["terms"] for o in t["not"] if t["id"] in self.terms and o in self.terms}
        self.pairs |= {tuple(p) for p in ANTONYMS}
        # 目次、章扉、出典の行など、元の資料にある決まった文。照合の対象から除く
        self.fixed = {norm(p).rstrip("。") for x in [*base["frame"], *[s["title"] or "" for s in base["slides"]],
                                                   *[y for s in base["slides"] for y in (s.get("source") or [])]] for p in [x, *sents(x)] if p}
        self.quals = {q for e in self.E for q in e["quals"]}
        self.frame = feats(" ".join(base["frame"])) | set().union(*[e["allfeats"] for e in self.E])

    def w(self, fs):
        return sum(max(self.idf(f), 0.1) for f in fs)

    def cover(self, a, b):
        """a の手がかりのうち、b にある重みの割合。"""
        t = self.w(a)
        return self.w(a & b) / t if t else 0

    def alert(self, kind, slide, line, eid, why, stop=True):
        self.alerts.append({"kind": kind, "slide": slide, "line": line, "source": eid, "why": why, "level": "止める" if stop else "警告"})

    def align(self, deck):
        """文ごとに、元のスライドを当てる。スライドの全体での近さを足し、番号の札があればそれに従う。"""
        ids = {e["id"]: i for i, e in enumerate(self.E)}
        self.R = []
        for n, s in enumerate(deck, 1):
            text = [s["title"]] + s["lines"]
            fs = feats("\n".join(text))
            whole = [self.cover(fs, e["feats"]) for e in self.E]
            tag = [ids[t] for t in re.findall(r"\[([\w-]+)\]", s["notes"]) if t in ids]
            rows = []
            for k, x in enumerate(text):
                for t in sents(x):
                    f = feats(t)
                    sc = [self.cover(f, e["feats"]) + 0.6 * whole[i] + (norm(t).rstrip("。") in e["screen"]) for i, e in enumerate(self.E)]
                    cand = tag or range(len(self.E))
                    best = max(cand, key=lambda i: sc[i])
                    rows.append({"no": k, "text": t, "n": norm(t), "f": f, "e": best, "cov": self.cover(f, self.E[best]["feats"])})
            self.R.append({"no": n, "rows": rows, "f": fs, "n": norm("\n".join(text)), "whole": whole, "unread": s["unread"], "notes": s["notes"]})
        for i, e in enumerate(self.E):
            pf = feats(e["point"])
            cov = [self.cover(pf, r["f"]) for r in self.R]
            e["home"] = {r["no"] for r in self.R if any(x["e"] == i and x["no"] and x["cov"] >= 0.4 for x in r["rows"])}
            best = max(range(len(cov)), key=lambda j: cov[j] + 0.3 * self.R[j]["whole"][i]) if cov else None
            if best is not None and cov[best] >= self.MISSING:
                e["home"].add(best + 1)
            e["rows"] = [x for r in self.R if r["no"] in e["home"] for x in r["rows"]]
            e["notes"] = norm("\n".join(r["notes"] for r in self.R if r["no"] in e["home"]))

    def run(self, deck):
        self.align(deck)
        for e in self.E:
            self.expected(e)
        for r in self.R:
            for x in r["rows"]:
                self.received(r, x)
            if r["unread"]:
                self.alert("読めない画像", r["no"], None, None, f"画像が{len(r['unread'])}個ある。画像の中の文字は読んでいない", False)
        seen, out = set(), []
        for a in self.alerts:
            k = (a["kind"], a["slide"], a["line"], a["source"], a["why"])
            if k not in seen:
                seen.add(k)
                out.append(a)
        return out

    # ---- 元の側から見る: 抜け、限定の抜け、用語の抜け
    def expected(self, e):
        point = norm(e["point"])
        if not point:
            return None
        text = "\n".join(x["n"] for x in e["rows"])
        slide = min(e["home"]) if e["home"] else None
        e["literal"] = bool(point) and point.rstrip("。") in text
        pf = feats(e["point"])
        rows = [x for x in e["rows"] if x["no"] and self.cover(x["f"], pf) >= 0.4]      # 要点を述べているとみなす文。題は、言い切りにならないことが多いので数えない
        got = set().union(*[x["f"] for x in rows]) if rows else set()
        c = e["said"] = self.cover(pf, got)
        if not e["home"] or (c < self.MISSING and not e["literal"]):       # 題の枠に要点を文字のまま載せた場合は、抜けでない
            return self.alert("要点の抜け", slide, None, e["id"], f"要点「{e['point']}」に当たる文がない(手がかりの一致 {c:.0%})")
        whole = set().union(*[x["f"] for x in e["rows"]])
        gone = [q for q in e["quals"] if q not in e["notes"] and len(feats(q)) >= 2 and self.cover(feats(q), whole) < 0.35]
        if gone:
            self.alert("限定の抜け", slide, None, e["id"], f"限定「{'」「'.join(gone)}」に当たる語が、画面にもノートにもない", False)
        gone = [x for x in e["source"] if any(p not in text and p not in e["notes"] for p in map(norm, sents(x)))]
        if gone:
            self.alert("出典の抜け", slide, None, e["id"], f"出典「{'」「'.join(gone)}」がない", False)
        if e["literal"]:
            return self.pieces(e, slide)
        lost = [p for p in re.split(r"[、。]", e["point"]) if len(feats(p)) >= 2 and self.cover(feats(p), got) < 0.35]
        if lost:
            self.alert("要点の一部の抜け", slide, None, e["id"], f"要点のうち「{'」「'.join(lost)}」に当たる文がない", False)
        # 限定: 限定の印を含む文に当たる文が、同じ種類の印を持つか
        for u, uf in e["units"]:
            for kind, rx in HEDGES.items():
                if not rx.search(norm(u)):
                    continue
                c = next((c for c in clauses(u)[1:] if rx.search(norm(c))), u)      # 印のある句。印の語は比べない
                cf = feats(rx.sub(" ", norm(c))) or uf
                near = [x for x in e["rows"] if x["no"] and self.cover(cf, x["f"]) >= self.MATCH and self.cover(x["f"], uf) >= 0.4]
                if near and not any(rx.search(x["n"]) for x in (e["rows"] if kind in BY_SLIDE else near)):
                    self.alert("限定の抜け", slide, near[0]["no"], e["id"], f"「{u}」の「{kind}」に当たる語が、対応する文「{near[0]['text']}」にない")
        have = {q[0] for x in e["rows"] for q in numbers(x["text"])}
        nums = [q[3] for q in numbers(e["point"]) if q[0] not in have]
        if nums:
            self.alert("数値の抜け", slide, None, e["id"], f"要点の数値「{'」「'.join(nums)}」が、対応するスライドにない", False)
        fresh = [f for x in rows for f in x["f"] if f not in self.frame]
        text = "\n".join(x["n"] for x in e["rows"] if x["no"])
        for t in self.terms.values():
            if stem(t) in point and loose(stem(t)) not in loose(text):
                self.alert("用語の抜け", slide, None, e["id"], f"要点の語「{t}」が、対応するスライドにない。言い換えていないか"
                           + (f"(元にない語: {'、'.join(sorted(set(fresh))[:5])})" if fresh else ""), bool(fresh))
        return None

    def boiler(self, n):
        """目次、章扉、出典、限定の行か。決まった文と、番号や札を除いて、何も残らなければ、そうみなす。"""
        rest = n
        for q in sorted(self.fixed | self.quals, key=len, reverse=True):
            rest = rest.replace(q, "")
        rest = re.sub(r"\([\d、,]+ページ\)|出典[::]?|限定[::]?|出どころ[::]?(?:案(?:\(こちらで決めたこと\))?|今の運用)?|第\d+章(?:のまとめ)?|この章で(?:答える問い|分かること)|目次|^[\d.]+", "", rest)
        return not feats(rest) and not re.search(r"\d", rest)

    def pieces(self, e, slide):
        """要点を文字のまま載せたスライドで、原稿の中身の文を、図や表の短い文の断片で埋める。
        1つの断片は1回だけ使う。埋まらない語句は、落ちたか、書き換えられている。"""
        bare = lambda t: re.sub(r"[、。:「」()・…/]", "", norm(t))
        pool = [bare(line) for r in self.R if r["no"] in e["home"] for line in [" ".join(x["text"] for x in r["rows"] if x["no"] == 0),
                *[x["text"] for x in r["rows"] if x["no"]]]]
        shown = "\n".join(pool)                                # 見出しの繰り返しは、画面に1回あればよい
        point = bare(e["point"])
        k = next((i for i, x in enumerate(pool) if point in x), None)
        if k is not None:
            pool[k] = pool[k].replace(point, "|", 1)
        else:                                                  # 要点が2行に分かれている
            pool = [re.sub(r"^$", "|", x) if x not in point else "|" for x in pool]
        lost = []
        for u, _ in sorted(((bare(t), f) for t, f in e["units"] if t != e["point"]), key=lambda x: -len(x[0])):
            left = u
            for n in range(len(u), 1, -1):
                i = 0
                while i + n <= len(left):
                    piece = left[i:i + n]
                    j = next((j for j, x in enumerate(pool) if piece in x), None) if "|" not in piece else None
                    if j is None:
                        i += 1
                        continue
                    pool[j] = pool[j].replace(piece, "|", 1)
                    left = left[:i] + "|" + left[i + n:]
            soft = lambda x: any(HEDGES[k].search(x) for k in ("場合がある", "限る", "多い")) or "ない" in x or re.search(r"\d", x)
            lost += [x for x in left.split("|") if soft(x) or (x not in shown and (len(x) >= 4 or len(re.findall(rf"[{KANJI}]", x)) >= 2))]
        if lost:
            self.alert("中身の語句の抜け", slide, None, e["id"], f"原稿の中身のうち「{'」「'.join(lost)}」が、画面にない", False)

    # ---- 仕上がった側から見る: 数値、言い切り、逆の語、打ち消し、付け足し、因果
    def received(self, r, x):
        e, t = self.E[x["e"]], x["text"]
        put = lambda kind, why, stop=True: self.alert(kind, r["no"], x["no"], e["id"], f"「{t}」: {why}", stop)
        if self.boiler(x["n"]) or x["n"].rstrip("。") in e["all"]:
            return
        near = sorted(e["units"], key=lambda u: -(self.cover(x["f"], u[1]) + self.cover(u[1], x["f"])))
        best = near[0] if near else ("", set())
        part = max(e["clauses"], key=lambda u: self.cover(x["f"], u[1]) + self.cover(u[1], x["f"]), default=best)      # いちばん近い文か句
        sim = max(self.cover(x["f"], part[1]), self.cover(part[1], x["f"]))
        homes = [h for h in self.E if r["no"] in h["home"]] or [e]
        # 数値
        known = [q for h in homes for q in h["nums"]] + [q for q in e["nums"]]
        for v, unit, bound, shown, pos, whole in numbers(t):
            fit = lambda qs: [q for q in qs if q[0] == v and (q[1] == unit or not q[1])]
            same = fit([q for h in homes for q in h["shown"]] + e["shown"]) or fit(known)
            if re.match(r"^\d+[.)、]", whole[pos:]) and pos == 0:
                continue                                   # 行の頭の番号
            if not same:
                put("数値", f"「{shown}」が、元のスライドとその根拠にない")
            elif bound and not any(q[2] == bound for q in same):
                put("数値", f"「{shown}{bound}」の「{bound}」が、元と違う(元: {'、'.join(sorted({q[3] + q[2] for q in same}))})")
            elif not bound and all(q[2] for q in same) and x["no"]:
                put("数値", f"「{shown}」の「{same[0][2]}」がない")
        self.swapped(x, best, put)
        if not x["no"]:
            return                                         # 題は、数値だけを見る
        # 言い切り
        for m in STRONG_RE.finditer(x["n"]):
            word = m.group()[:2]
            if word in ("だけ", "のみ", "しか"):               # 限る語は、近い文にあるかを見る
                found = any(re.search(r"だけ|のみ|しか|限", norm(u)) for u, _ in near[:2])
            else:
                found = any(word in h["all"] for h in homes)
            if not found:
                put("言い切り", f"「{m.group()}」が、元のスライドとその根拠にない")
        # 逆の語
        if sim >= self.MATCH:
            for p in self.pairs:
                for a, o in (p, p[::-1]):
                    for u in {best[0], part[0]}:
                        b = norm(u)
                        if len(a) == 1:                    # 「閉じ括弧の前」のように、前の語と組で見る
                            ph = re.findall(rf"([{KANJI}ァ-ヴぁ-んー]{{2}}の){o}", x["n"])
                            bad = [q + o for q in ph if q + a in b and q + o not in b]
                        else:
                            bad = [o] if o in x["n"] and a in b and o not in b and a not in x["n"] else []
                        if bad:
                            put("逆の語", f"「{bad[0]}」は、元の文「{u}」の「{a}」と逆である")
                            break
            nr, nb = negations(t), negations(part[0])
            for v in nr.keys() & nb.keys():
                if len(nr[v]) == len(nb[v]) == 1 and nr[v] != nb[v]:
                    put("打ち消し", f"「{v}」の打ち消しの有無が、元の文「{part[0]}」と違う")
        # 付け足しと因果
        allowed = set().union(*[h["allfeats"] for h in homes]) | e["allfeats"]
        fresh = 1 - self.cover(x["f"], allowed)
        if len(x["f"]) >= 3 and fresh > self.NEW:
            put("付け足し", f"元のスライドとその根拠にない語が多い({fresh:.0%})")
        for m in CAUSE_RE.finditer(x["n"]):
            before = re.split(r"[、。]", x["n"][:m.start()])[-1]
            if feats(before) and self.cover(feats(before), allowed) < 0.6:
                put("因果", f"理由「{before}」が、元のスライドとその根拠にない")

    def swapped(self, x, best, put):
        """同じ文の中の数値の入れ替わり。数値のすぐ前の語が、元の文では別の数値に付いている。"""
        def spots(s):
            """数値ごとの、同じ文の中で前後にある語。"""
            return [(v, unit, feats(re.sub(r"[\d,.%]", " ", re.split(r"以上|以下|、(?=[^、]*$)", whole[max(0, pos - 22):pos])[-1])), shown)
                    for v, unit, _, shown, pos, whole in numbers(s)]
        mine, base = spots(x["text"]), [q for u in {best[0], *[u for u, f in self.E[x["e"]]["units"] if self.cover(x["f"], f) >= 0.4]} for q in spots(u)]
        for v, unit, f, shown in mine:
            same = [q for q in base if q[1] == unit and unit and f and self.cover(f, q[2]) >= 0.6 and self.cover(q[2], f) >= 0.6]
            if same and all(q[0] != v for q in same) and any(q[0] == v for q in self.E[x["e"]]["shown"]):
                put("数値", f"「{shown}」は、元の文では「{same[0][3]}」である。別の数値と入れ替わっていないか")


def check(base, deck):
    return Checker(base).run(deck)


def queue(c, alerts):
    """AI の検査に渡す分。要点が文字のままでないスライドの、元の文と根拠、対応する文、機械の指摘。"""
    out = []
    for e, s in zip(c.E, c.base["slides"]):
        if e["point"] and e["home"] and not e.get("literal"):
            out.append({"id": e["id"], "point": e["point"], "body": s["body"], "qualifiers": s["qualifiers"], "facts": [f["text"] for f in s["facts"]],
                        "received": [{"slide": r["no"], "lines": [x["text"] for x in r["rows"]]} for r in c.R if r["no"] in e["home"]],
                        "machine": [a["why"] for a in alerts if a["source"] == e["id"]]})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("handoff")
    h.add_argument("deck")
    h.add_argument("--out", required=True)
    h.add_argument("--chapter")
    c = sub.add_parser("check")
    c.add_argument("pptx")
    c.add_argument("--base", required=True)
    c.add_argument("--json", action="store_true")
    c.add_argument("--queue")
    r = sub.add_parser("read")
    r.add_argument("pptx")
    a = ap.parse_args()
    if a.cmd == "handoff":
        base = handoff(a.deck, a.out, a.chapter)
        print(f"渡す原稿: {a.out}/handoff.md、照合の元: {a.out}/handoff.yaml({len(base['slides'])}枚)")
    elif a.cmd == "read":
        print(yaml.safe_dump(read_pptx(a.pptx), allow_unicode=True, sort_keys=False, width=1000))
    else:
        ck = Checker(yaml.safe_load(Path(a.base).read_text(encoding="utf-8")))
        got = ck.run(read_pptx(a.pptx))
        rest = queue(ck, got)
        if a.queue:
            Path(a.queue).write_text(yaml.safe_dump(rest, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
        if a.json:
            print(json.dumps(got, ensure_ascii=False, indent=1))
        else:
            for x in got:
                print(f"{x['level']} {x['slide'] or '-'}枚目 {x['kind']}({x['source'] or '-'}) {x['why']}")
            pts = [e for e in ck.E if e["point"]]
            print(f"要点 {len(pts)}件: 文字のまま {sum(bool(e.get('literal')) for e in pts)}、言い換え {len(rest)}、抜け {sum(x['kind'] == '要点の抜け' for x in got)}")
            print(f"止める {sum(x['level'] == '止める' for x in got)}件、警告 {sum(x['level'] == '警告' for x in got)}件")
        return 1 if any(x["level"] == "止める" for x in got) else 0


if __name__ == "__main__":
    sys.exit(main())
