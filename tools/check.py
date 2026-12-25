#!/usr/bin/env python3
"""機械の検査。検査の台帳(docs/checks.yaml)のIDごとに、成果物を検査する。

使い方:
  python3 tools/check.py <資料のディレクトリ> --stage N        工程Nの機械の検査
  python3 tools/check.py <資料のディレクトリ> --task <作業のid>  工程表の機械の作業の検査
  python3 tools/check.py <資料のディレクトリ> --id K04-03       検査1件
  python3 tools/check.py <資料のディレクトリ>                   工程0から8の全て
  python3 tools/check.py --coverage                            台帳の機械の検査の、実装の状況
  python3 tools/check.py --records <資料のディレクトリ>          検査の記録と実行の記録の書式を確かめる

  --chapter <章のID>  工程7の検査を、その章のスライドに限る。付録は appendix
  --base <版>         章のブランチを分けた元の版(ブランチの名前など)。K07-10 が、ここからの変更を調べる
  --write             結果を検査の記録(checks/)に書き、状態の記録(status.yaml)を更新する
  --json              結果をJSONで出す
  -v                  合格の行も出す

終了コード: 不合格か書式の誤りがあれば1。警告だけなら0。引数の誤りは2。

検査の条件は、台帳の check の文と、defined_in が指す文書の定めだけから実装している。
台帳にない確かめ(YAMLの書式、必須の項目、IDの参照先)は、「書式」として別に出す。
依存: Python 3 の標準ライブラリと PyYAML。
"""
import argparse
import difflib
import hashlib
import html
import itertools
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"

VERDICT_JA = {"pass": "合格", "fail": "不合格", "warning": "警告", "accepted": "受け入れ済み"}


def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def dicts(x):
    return [i for i in as_list(x) if isinstance(i, dict)]


def text_of(x):
    return x if isinstance(x, str) else "" if x is None else str(x)


def load_yaml(text):
    """YAML を読む。C の実装があれば使う。検査の記録は数十万バイトになり、Python の実装では状態の記録に分の単位の時間がかかる。"""
    return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def short(x, n=60):
    s = text_of(x).replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- 正本(docs)から読むもの

def read_doc(name):
    return (DOCS / name).read_text(encoding="utf-8")


def md_table(name, heading):
    """文書の見出しの下にある最初の表を、行ごとの辞書の一覧で返す。"""
    lines = read_doc(name).split("\n")
    rows, header, inside = [], None, False
    for line in lines:
        if re.match(r"^#{1,6} ", line):
            if inside and header:
                break
            inside = line.lstrip("#").strip() == heading
            continue
        if not inside:
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                header = cells
            elif not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(dict(zip(header, cells)))
        elif header:
            break
    return rows


def ticks(cell):
    return re.findall(r"`([^`]+)`", cell)


_cache = {}


def cached(fn):
    def wrapper():
        if fn.__name__ not in _cache:
            _cache[fn.__name__] = fn()
        return _cache[fn.__name__]
    return wrapper


@cached
def ledger():
    data = load_yaml(read_doc("checks.yaml"))
    return {e["id"]: e for e in data["checks"]}


@cached
def tasks():
    data = load_yaml(read_doc("tasks.yaml"))
    return {t["id"]: t for t in data["tasks"]}


def is_machine(entry):
    return "machine" in as_list(entry.get("judge")) and "refers" not in entry


def applies(entry, production):
    """検査の台帳か工程表の1件を、この作り方の資料で行うか。production の項目がなければ、どの作り方でも行う。"""
    return entry.get("production", production) == production


def is_warning(cid):
    return ledger().get(cid, {}).get("level") == "warning"


def stages_of(entry):
    return as_list(entry.get("stage"))


@cached
def relations_vocab():
    return {t for r in md_table("vocabulary.md", "主張の種類の語彙") for t in ticks(r.get("識別子", ""))}


@cached
def implications_vocab():
    return {t for r in md_table("visual-grammar.md", "含意の語彙") for t in ticks(r.get("識別子", ""))}


@cached
def scenario_ids():
    return [t for r in md_table("stages/08-integration.md", "場面と読み方") for t in ticks(r.get("識別子", ""))]


@cached
def finding_kinds():
    return {t for r in md_table("stages/08-integration.md", "通読で見つけるもの") for t in ticks(r.get("識別子", ""))}


@cached
def brief_items():
    return [r["項目"] for r in md_table("stages/00-brief.md", "成果物")]


@cached
def roles_vocab():
    return {t for r in md_table("vocabulary.md", "要点のないスライド") for t in ticks(r.get("識別子", ""))}


@cached
def point_positions():
    return {t for r in md_table("stages/06-patterns.md", "要点の位置") for t in ticks(r.get("識別子", ""))}


@cached
def bundled_deck_types():
    """docs/deck-types.md の「付属する定義」の定義。名前と id で引く。"""
    text = read_doc("deck-types.md")
    part = text.split("## 付属する定義", 1)[-1]
    found = {}
    for m in re.finditer(r"^### (.+?)\n+```yaml\n(.*?)```", part, re.S | re.M):
        d = load_yaml(m.group(2))
        if isinstance(d, dict) and d.get("id"):
            d["name"] = m.group(1).strip()
            found[d["id"]] = d
    return found


@cached
def bundled_patterns():
    """docs/patterns.md の「付属する型の候補」の表。expresses は表にない。"""
    found = {}
    for r in md_table("patterns.md", "付属する型の候補"):
        ids = ticks(r.get("識別子", ""))
        if not ids:
            continue
        found[ids[0]] = {
            "id": ids[0],
            "group": r.get("区分", ""),
            "base": "image" if r.get("土台", "") == "画像" else "none",
            "implies": ticks(r.get("形が伝える含意", "")),
        }
    return found


# ---------------------------------------------------------------- 成果物

BRIEF = "00-brief.md"
STYLE = "style.yaml"
HYPS = "01-hypotheses.yaml"
PLAN = "01-plan.yaml"
SOURCES = "01-sources.yaml"
MODEL = "01-model.yaml"
ANSWERS = "02-answers.yaml"
CLAIMS = "02-claims.yaml"
CHAPTERS = "03-chapters.yaml"
STORY = "04-storyline.yaml"
STATES = "04-chapter-states.yaml"
SCENARIOS = "04-scenarios.yaml"
PROOF = "05-proof.yaml"
PATTERNS = "06-patterns.yaml"
SAMPLES = "06-samples/"
SLIDES = "07-slides/"
TERMS = "terms.yaml"
STATUS = "status.yaml"
DECISIONS = "decisions.md"
PROMISES = "promises.yaml"
ACCEPT = "acceptance.yaml"
RULINGS = "rulings.yaml"
SAMPLE = "04-sample.yaml"
HANDOVER = "07-notes.yaml"
DECK_TYPE_FILE = "definitions/deck-type.yaml"
PATTERN_DEFS_FILE = "definitions/patterns.yaml"
READ_RELATIONS = "work/answers/read-relations-from-sample.yaml"
RESTORED_POINTS = "work/answers/restore-point-from-proof.yaml"

# 描画の結果(tools/render.py の出力)の置き場。None なら <資料のディレクトリ>/build。--build で変える。
BUILD_DIR = None
# 章のブランチの検査(K07-10)。BRANCH_CHAPTER はコマンドに指定した章(--chapter)、BASE_REF は比べる元の版(--base)。
BRANCH_CHAPTER = None
BASE_REF = None
DIAGNOSTICS = "diagnostics.json"
DECK_HTML = "deck.html"
# 描画が読む成果物。描画上の診断が今の成果物のものかを、要約値で確かめる(tools/render.py の inputs_hash と同じ計算)。
RENDER_INPUT_FILES = [BRIEF, STYLE, TERMS, SOURCES, MODEL, CHAPTERS, STORY, PROOF, PATTERNS]
RENDER_INPUT_DIRS = ["definitions", "06-samples", "07-slides"]

# 成果物ごとの、作る工程と最上位の型。
ARTIFACTS = {
    BRIEF: (0, None), STYLE: (0, dict), PROMISES: (0, dict), ACCEPT: (0, dict),
    HYPS: (1, list), PLAN: (1, list), SOURCES: (1, list), MODEL: (1, dict), TERMS: (1, dict),
    ANSWERS: (2, list), CLAIMS: (2, dict),
    CHAPTERS: (3, dict),
    STORY: (4, list), STATES: (4, list), SCENARIOS: (4, list), SAMPLE: (4, dict),
    PROOF: (5, list),
    PATTERNS: (6, list), SAMPLES: (6, None),
    SLIDES: (7, None), HANDOVER: (7, dict), RULINGS: (7, list),
}
# 書くものがある資料だけに置く成果物。なくても、書式の誤りにしない。
OPTIONAL = {MODEL, PROMISES, ACCEPT, SAMPLE, HANDOVER, RULINGS}
# スライドの作り方(資料の表現規約の production)。manuscript は文だけの原稿を書いて仕上げる、patterns は型のデータを書いて道具が描く。
# 項目のない資料は、この項目ができる前(2026-12-24 より前)の資料とみなし、patterns とする。
PRODUCTIONS = ("manuscript", "patterns")
PATTERNS_ONLY = {PATTERNS, SAMPLES}      # 文だけの原稿を書く資料では作らない成果物
# この工程までの検査では、なければ空とみなす成果物。語の登録は工程2から4で行う(docs/terms.md の「設計の時期: 登録する」)。
EMPTY_UNTIL = {TERMS: (1, {})}

FACT_KINDS = {"fact", "derived", "testimony", "image", "inference", "opinion"}
USABLE_KINDS = {"fact", "derived", "testimony", "image"}
RESULTS = {"answered", "partial", "not-found", "disputed"}
STANCES = {"supports", "contradicts", "neutral"}
BRIEF_STATES = {"確定", "推定", "未定"}


OWN_CHAPTER = object()      # slide_specs の既定。検査の範囲の章


class Deck:
    """資料のディレクトリ。成果物を読み、読めなかったものを覚える。"""

    def __init__(self, root, chapter=None):
        self.root = Path(root)
        self.chapter = chapter
        self._data = {}
        self.broken = {}      # 名前 -> 理由

    # -- 読み込み

    def exists(self, name):
        return (self.root / name).exists()

    def load(self, name):
        if name in self._data:
            return self._data[name]
        path, data = self.root / name, None
        kind = ARTIFACTS.get(name, (None, None))[1]
        if path.is_file():
            try:
                data = load_yaml(path.read_text(encoding="utf-8"))
            except yaml.YAMLError as e:
                mark = getattr(e, "problem_mark", None)
                where = f"{mark.line + 1}行{mark.column + 1}列" if mark else ""
                self.broken[name] = f"YAMLとして読めない {where}".strip()
            else:
                if kind and not isinstance(data, kind):
                    self.broken[name] = "最上位が" + ("並び" if kind is list else "項目の集まり") + "でない"
                    data = None
        self._data[name] = data
        return data

    def load_dir(self, name):
        """ディレクトリの中の YAML を、ファイル名 -> スライド仕様の並び で返す。"""
        if name in self._data:
            return self._data[name]
        out = {}
        base = self.root / name
        if base.is_dir():
            for path in sorted(base.glob("*.yaml")):
                rel = name + path.name
                try:
                    data = load_yaml(path.read_text(encoding="utf-8"))
                except yaml.YAMLError:
                    self.broken[rel] = "YAMLとして読めない"
                    continue
                if not isinstance(data, list):
                    self.broken[rel] = "最上位が並びでない"
                    continue
                out[rel] = dicts(data)
        self._data[name] = out
        return out

    def text(self, name):
        path = self.root / name
        return path.read_text(encoding="utf-8") if path.is_file() else None

    # -- 描画の結果

    def inputs_hash(self):
        if "inputs_hash" not in self._data:
            files = [self.root / n for n in RENDER_INPUT_FILES]
            for sub in RENDER_INPUT_DIRS:
                files += sorted((self.root / sub).glob("*.yaml")) if (self.root / sub).is_dir() else []
            h = hashlib.sha1()
            for f in files:
                if f.is_file():
                    h.update(f.relative_to(self.root).as_posix().encode("utf-8") + b"\0" + f.read_bytes() + b"\0")
            self._data["inputs_hash"] = h.hexdigest()
        return self._data["inputs_hash"]

    def diagnostics(self, sub=None):
        """描画上の診断(tools/render.py が書く diagnostics.json)。(全体, スライドのID -> 1件, 表示する置き場, 読めない理由) を返す。"""
        key = "diagnostics/" + (sub or "")
        if key not in self._data:
            base = Path(BUILD_DIR) if BUILD_DIR else self.root / "build"
            path = (base / sub if sub else base) / DIAGNOSTICS
            shown = "build/" + (sub + "/" if sub else "") + DIAGNOSTICS
            doc, problem = None, None
            how = "python3 tools/render.py <資料のディレクトリ>" + (" --samples" if sub == "samples" else "")
            if not path.is_file():
                problem = f"描画の結果がない。先に描く({how})"
            else:
                try:
                    doc = json.loads(path.read_text(encoding="utf-8"))
                except ValueError:
                    doc = None
                if not isinstance(doc, dict) or not isinstance(doc.get("slides"), list):
                    doc, problem = None, f"描画上の診断を読めない。描き直す({how})"
            slides = {e.get("id"): e for e in (doc or {}).get("slides", []) if isinstance(e, dict)}
            self._data[key] = (doc, slides, shown, problem)
        return self._data[key]

    def diagnosed(self, R, sub, sid):
        """スライド1枚の描画上の診断。ない場合と、今の成果物より古い場合は、不合格を書いて None を返す。"""
        doc, slides, shown, problem = self.diagnostics(sub)
        if problem:
            R.ng(sid, shown, problem)
            return None
        e = slides.get(sid)
        if e is None:
            R.ng(sid, shown, "このスライドの描画上の診断がない。描き直す")
            return None
        if e.get("inputs_hash") != self.inputs_hash():
            R.ng(sid, shown, "描画の結果が、今の成果物より古い。描き直す")
            return None
        return e

    def built(self):
        """ビルドした実物(tools/render.py が書く deck.html)のスライド。(スライドの並び, 表示する置き場, 読めない理由) を返す。
        1枚は {id, kind, chapter, parts: [(役割, 文)]}。区分と章は、同じ描画の診断から引く。
        全スライドを描いた結果でない場合と、今の成果物より古い場合は、読めない理由を返す。"""
        if "built" in self._data:
            return self._data["built"]
        if self.production == "manuscript":          # 文だけの原稿の資料では、仕上がった PowerPoint の文を読む
            import finish
            slides, problem = finish.built(self.root, BUILD_DIR)
            self._data["built"] = (slides, "build/" + finish.PPTX, problem)
            return self._data["built"]
        doc, diag, _, problem = self.diagnostics()
        base = Path(BUILD_DIR) if BUILD_DIR else self.root / "build"
        path, shown, slides = base / DECK_HTML, "build/" + DECK_HTML, []
        if problem is None:
            if doc.get("level") != "full":
                problem = f"全スライドを描いた結果でない(level: {doc.get('level')})。全体を描き直す(python3 tools/render.py <資料のディレクトリ>)"
            elif doc.get("inputs_hash") != self.inputs_hash():
                problem = "描画の結果が、今の成果物より古い。描き直す"
            elif not path.is_file():
                problem = "ビルドした実物(deck.html)がない。描き直す(python3 tools/render.py <資料のディレクトリ>)"
        if problem is None:
            p = BuiltSlides()
            p.feed(path.read_text(encoding="utf-8"))
            p.close()
            for s in p.slides:
                e = diag.get(s["id"]) or {}
                slides.append({**s, "kind": e.get("kind"), "chapter": e.get("chapter")})
        self._data["built"] = (slides, shown, problem)
        return self._data["built"]

    # -- ブリーフ

    @property
    def brief(self):
        """項目の名前 -> {state, attrs: [(名前, 値)], body}。書式は tools/README.md に定める。"""
        if "brief" in self._data:
            return self._data["brief"]
        text, items, cur = self.text(BRIEF), {}, None
        if text is not None:
            for line in text.split("\n"):
                if line.startswith("## "):
                    cur = {"state": None, "attrs": [], "body": []}
                    items[line[3:].strip()] = cur
                elif cur is not None:
                    m = re.match(r"^- ([^:：]+)[:：]\s*(.*)$", line)
                    if m:
                        key, value = m.group(1).strip(), m.group(2).strip()
                        if key == "状態":
                            cur["state"] = value
                        else:
                            cur["attrs"].append((key, value))
                    elif line.strip():
                        cur["body"].append(line.strip())
        self._data["brief"] = items if text is not None else None
        return self._data["brief"]

    def brief_attrs(self, item, key):
        b = self.brief or {}
        return [v for k, v in b.get(item, {}).get("attrs", []) if k == key]

    # -- 型の定義

    @property
    def deck_type(self):
        """ブリーフで選んだ資料の型の定義。決められなければ None。"""
        if "deck_type" in self._data:
            return self._data["deck_type"]
        found = None
        local = self.root / DECK_TYPE_FILE
        if local.is_file():
            try:
                d = load_yaml(local.read_text(encoding="utf-8"))
                found = d if isinstance(d, dict) else None
            except yaml.YAMLError:
                found = None
        elif self.brief and "資料の型" in self.brief:
            body = " ".join(self.brief["資料の型"]["body"])
            hits = [d for d in bundled_deck_types().values() if d["id"] in body or d["name"] in body]
            if len(hits) == 1:
                found = hits[0]
        self._data["deck_type"] = found
        return found

    def annotation(self, item):
        """限定(qualifiers)か出どころ(provenance)の置き場。型の定義にない場合は None。
        ノートは、口頭で説明する資料に限る。ほかの伝え方では、読み手がノートを見ないため、脚注にする(docs/deck-types.md)。"""
        ann = (self.deck_type or {}).get("annotation")
        place = ann.get(item) if isinstance(ann, dict) else None
        if place == "notes":
            how = (self.brief or {}).get("伝え方") or {"body": [], "attrs": []}
            if "口頭" not in " ".join(how["body"] + [v for _, v in how["attrs"]]):
                return "footnote"
        return place

    @property
    def pattern_defs(self):
        """型の定義。docs/patterns.md の表に、資料の定義(definitions/patterns.yaml)を重ねる。"""
        if "pattern_defs" in self._data:
            return self._data["pattern_defs"]
        defs = {k: dict(v) for k, v in bundled_patterns().items()}
        local = self.root / PATTERN_DEFS_FILE
        if local.is_file():
            try:
                for d in dicts(load_yaml(local.read_text(encoding="utf-8"))):
                    if d.get("id"):
                        merged = dict(defs.get(d["id"], {}))
                        merged.update(d)
                        defs[d["id"]] = merged
            except yaml.YAMLError:
                self.broken[PATTERN_DEFS_FILE] = "YAMLとして読めない"
        self._data["pattern_defs"] = defs
        return defs

    # -- よく使う引き方

    @property
    def style(self):
        return self.load(STYLE) or {}

    def limit(self, key):
        v = (self.style.get("limits") or {}).get(key) if isinstance(self.style.get("limits"), dict) else None
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    @property
    def facts(self):
        return {f["id"]: f for f in dicts(self.load(SOURCES)) if "id" in f}

    @property
    def plan(self):
        return {q["id"]: q for q in dicts(self.load(PLAN)) if "id" in q}

    def children(self, qid):
        return [q["id"] for q in self.plan.values() if q.get("parent") == qid]

    def leaves(self):
        return [q for q in self.plan.values() if not self.children(q["id"])]

    def depth(self, qid):
        n, seen = 0, set()
        while qid in self.plan and self.plan[qid].get("parent") is not None and qid not in seen:
            seen.add(qid)
            qid = self.plan[qid]["parent"]
            n += 1
        return n

    def descendants(self, qid):
        out, todo = set(), [qid]
        while todo:
            for c in self.children(todo.pop()):
                if c not in out:
                    out.add(c)
                    todo.append(c)
        return out

    @property
    def answers(self):
        return {a["question"]: a for a in dicts(self.load(ANSWERS)) if "question" in a}

    def answer_evidence(self, qid, seen=None):
        """答えの根拠の事実。from でたどった子の答えの根拠を含める。"""
        seen = seen if seen is not None else set()
        if qid in seen or qid not in self.answers:
            return []
        seen.add(qid)
        a = self.answers[qid]
        out = list(as_list(a.get("evidence")))
        for sub in as_list(a.get("from")):
            out += self.answer_evidence(sub, seen)
        return out

    @property
    def claims_doc(self):
        return self.load(CLAIMS) or {}

    @property
    def claims(self):
        return {c["id"]: c for c in dicts(self.claims_doc.get("claims")) if "id" in c}

    @property
    def chapters(self):
        return dicts((self.load(CHAPTERS) or {}).get("chapters"))

    @property
    def sections(self):
        """節のID -> (章, 節)。"""
        return {s["id"]: (ch, s) for ch in self.chapters for s in dicts(ch.get("sections")) if "id" in s}

    @property
    def story(self):
        return dicts(self.load(STORY))

    @property
    def story_by_id(self):
        return {s["id"]: s for s in self.story if "id" in s}

    @property
    def proof(self):
        return {p["id"]: p for p in dicts(self.load(PROOF)) if "id" in p}

    @property
    def model(self):
        return self.load(MODEL) or {}

    def model_ids(self, key):
        return {e["id"]: e for e in dicts(self.model.get(key)) if "id" in e}

    @property
    def terms_doc(self):
        return self.load(TERMS) or {}

    @property
    def terms(self):
        return dicts(self.terms_doc.get("terms"))

    @property
    def production(self):
        """スライドの作り方。"""
        value = self.style.get("production")
        return value if value in PRODUCTIONS else "patterns"

    @property
    def table(self):
        return dicts(self.load(PATTERNS))

    def slide_specs(self, chapter=OWN_CHAPTER):
        """(ファイル名, スライド仕様) の一覧。章を指定すると、その章のスライドに限る。
        指定しなければ、検査の範囲の章(--chapter)に限る。None なら、範囲によらず全ての章を返す。"""
        chapter = self.chapter if chapter is OWN_CHAPTER else chapter
        out = []
        for name, specs in self.load_dir(SLIDES).items():
            for s in specs:
                if chapter is None or self.story_by_id.get(s.get("id"), {}).get("chapter") == chapter:
                    out.append((name, s))
        return out

    def has_point(self, slide):
        return isinstance(slide.get("point"), str) or slide.get("point_from") is not None

    def all_ids(self):
        """資料の中の全てのID。内部のIDの検査と、参照の検査に使う。"""
        ids = set(self.facts) | set(self.plan) | set(self.claims) | set(self.sections) | set(self.story_by_id)
        ids |= {h.get("id") for h in dicts(self.load(HYPS))}
        ids |= {c.get("id") for c in self.chapters}
        ids |= {t.get("id") for t in self.terms}
        for key in ("elements", "relations", "scenarios"):
            ids |= set(self.model_ids(key))
        return {i for i in ids if isinstance(i, str)}


# ---------------------------------------------------------------- 数値

SCALES = {"千": 10 ** 3, "万": 10 ** 4, "億": 10 ** 8, "兆": 10 ** 12}
UNITS = [
    "%", "パーセント", "ポイント", "倍", "円", "ドル", "年度", "年間", "年", "か月", "カ月", "ヶ月", "ヵ月", "月",
    "週間", "週", "日間", "日", "時間", "時台", "時", "分", "秒", "件", "人", "社", "枚", "個", "回", "割", "台",
    "点", "位", "名", "本", "つ", "歳", "種類", "種", "章", "節", "項", "行", "文", "字", "語", "桁", "段", "番",
    "号", "版", "km", "cm", "mm", "kg", "GB", "MB", "px", "pt",
]
NUMBER = re.compile(r"(?<![A-Za-z0-9.,_-])\d[\d,]*(?:\.\d+)?")
NUMBER_AT = re.compile(r"\d[\d,]*(?:\.\d+)?")


def norm_unit(u):
    u = unicodedata.normalize("NFKC", text_of(u)).strip()
    return "%" if u == "パーセント" else u


def split_unit(value, unit):
    """value と unit の組を、桁の語(兆、億、万、千)を掛けた値と、残りの単位にする。"""
    u = norm_unit(unit)
    v = Fraction(str(value))
    if len(u) > 1 and u[0] in SCALES:
        return v * SCALES[u[0]], u[1:]
    return v, u


def quantities(text, units):
    """文の中の数値を、(値, 単位, 元の表記) の一覧で返す。全角と半角、桁区切り、桁の語を正規化する。"""
    s = unicodedata.normalize("NFKC", text_of(text))
    out, pos = [], 0
    while True:
        m = NUMBER.search(s, pos)
        if not m:
            return out
        start, pos, total = m.start(), m.end(), Fraction(0)
        cur = m
        while True:
            n = Fraction(cur.group().replace(",", ""))
            if pos < len(s) and s[pos] in SCALES:
                total += n * SCALES[s[pos]]
                pos += 1
                cur = NUMBER_AT.match(s, pos)
                if cur:
                    pos = cur.end()
                    continue
            else:
                total += n
            break
        unit = next((u for u in units if s.startswith(u, pos)), "")
        pos += len(unit)
        out.append((total, norm_unit(unit), s[start:pos]))


def fmt_q(q):
    return q[2] if len(q) > 2 else f"{q[0]}{q[1]}"


class Numbers:
    """数値の照合。単位の一覧は、決めた一覧に、素材台帳の unit を足して作る。"""

    def __init__(self, deck):
        extra = set()
        for f in deck.facts.values():
            if f.get("unit") is not None:
                u = norm_unit(f["unit"])
                extra.add(u)
                if len(u) > 1 and u[0] in SCALES:
                    extra.add(u[1:])
        self.units = sorted(set(UNITS) | {u for u in extra if u}, key=len, reverse=True)
        self.deck = deck

    def of_text(self, text):
        return quantities(text, self.units)

    def of_fact(self, fact):
        """事実の値。value と unit の組と、statement、quote、qualifiers に書かれた数値。"""
        found = set()
        if isinstance(fact.get("value"), (int, float)) and not isinstance(fact.get("value"), bool):
            found.add(split_unit(fact["value"], fact.get("unit")))
        for part in [fact.get("statement"), fact.get("quote")] + as_list(fact.get("qualifiers")):
            found |= {(v, u) for v, u, _ in self.of_text(part)}
        return found

    def of_facts(self, ids):
        found = set()
        for i in ids:
            if i in self.deck.facts:
                found |= self.of_fact(self.deck.facts[i])
        return found

    def missing(self, text, allowed):
        return [q for q in self.of_text(text) if (q[0], q[1]) not in allowed]


# ---------------------------------------------------------------- 文

KANJI = "一-龥々〆ヶ"
HIRA = "ぁ-ゖ"
ID_PATTERNS = [
    r"[FACHD]\d+", r"Q\d+(?:\.\d+)*", r"[TERS]-[A-Za-z0-9][A-Za-z0-9-]*", r"R\d{2,}",
    r"ch\d+(?:-s?\d+)?", r"ap-s\d+", r"K(?:\d\d|X)-\d\d", r"PM-\d+",
]
ID_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:" + "|".join(ID_PATTERNS) + r")(?![A-Za-z0-9_-])")
REF_RE = re.compile(r"\{([^{}]*)\}")
# 題が名詞で終わらないと言い切れる文末。形態素解析をしないため、これに当たらない題は名詞で終わるとみなす。
NON_NOUN_ENDINGS = [
    "する", "した", "して", "している", "される", "された", "できる", "できた", "なる", "なった", "ある", "あった",
    "いる", "いた", "ない", "である", "であった", "です", "ます", "ました", "でした", "だ", "だった", "について",
    "により", "による", "ため", "か", "を", "が", "は", "に", "へ", "で", "と", "も", "や", "から", "まで", "より",
    "れる", "せる", "える", "った", "えた", "びた", "んだ", "いく", "くる",
]
BAD_POINT_ENDINGS = ["がわかる", "が分かる", "について", "すべき"]
STRICT_KINDS = {"summary", "claim", "title", "point"}


class Text:
    """読み手に見せる文の1件。"""

    def __init__(self, artifact, item, field, kind, value):
        self.artifact, self.item, self.field, self.kind, self.value = artifact, item, field, kind, value

    @property
    def where(self):
        return f"{self.item} {self.field}" if self.item else self.field


def sentences(s):
    return [p for p in re.split(r"[。！？!?\n]", s) if p.strip()]


def body_strings(body, known_ids):
    """スライド仕様の中身から、読み手が目にする文を取り出す。型の名前、要素や素材を指す項目、IDだけの値は除く。"""
    out = []

    def walk(x, path):
        if isinstance(x, str):
            if x not in known_ids:
                out.append((path, x))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{path}.{k}")

    if isinstance(body, dict):
        for key, value in body.items():
            if key not in ("type", "highlight", "asset", "crop", "scenario"):
                walk(value, f"body.{key}")
    return out


def verbatim_entries(slide):
    """スライド仕様の verbatim(資料の書き手の文でない文: 引用と例文)。(項目の位置の正規表現, 1件) の並び。
    位置は body.data.rows[*][1] のように書き、[*] はどの番号にも当たる。位置より下の文も含む。"""
    out = []
    for v in dicts(slide.get("verbatim")):
        path = v.get("path")
        if isinstance(path, str) and path:
            pat = re.escape(path).replace(r"\[\*\]", r"\[\d+\]")
            out.append((re.compile(pat + r"(?:$|[.\[])"), v))
    return out


def is_verbatim(slide, path):
    return any(rx.match(path) for rx, _ in verbatim_entries(slide))


def quote_norm(x):
    """引用の照合のための正規化。全角と半角を揃え、空白と改行を除く。"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", x or ""))


def quote_found(part, whole):
    """part の文が、省略の印(…、...、(略))で区切った断片ごとに、順に whole にあるか。"""
    pieces = [quote_norm(p) for p in re.split(r"…+|\.{3,}|[（(]略[）)]", part)]
    text, pos = quote_norm(whole), 0
    for p in (p for p in pieces if p):
        i = text.find(p, pos)
        if i < 0:
            return False
        pos = i + len(p)
    return True


def stage_texts(deck, stage):
    """工程ごとの、読み手に見せる文。"""
    out = []
    if stage == 1:
        for f in deck.facts.values():
            if isinstance(f.get("statement"), str):
                out.append(Text(SOURCES, f["id"], "statement", "fact", f["statement"]))
            for i, q in enumerate(as_list(f.get("qualifiers"))):
                if isinstance(q, str):
                    out.append(Text(SOURCES, f["id"], f"qualifiers[{i}]", "fact", q))
    elif stage == 2:
        doc = deck.claims_doc
        if isinstance(doc.get("answer"), str):
            out.append(Text(CLAIMS, None, "answer", "claim", doc["answer"]))
        if isinstance(doc.get("summary"), str):
            out.append(Text(CLAIMS, None, "summary", "summary", doc["summary"]))
        for c in deck.claims.values():
            if isinstance(c.get("statement"), str):
                out.append(Text(CLAIMS, c["id"], "statement", "claim", c["statement"]))
    elif stage == 3:
        for ch in deck.chapters:
            for unit in [ch] + dicts(ch.get("sections")):
                for field in ("title", "point"):
                    if isinstance(unit.get(field), str):
                        out.append(Text(CHAPTERS, unit.get("id"), field, field, unit[field]))
    elif stage == 4:
        for s in deck.story:
            for field in ("title", "point"):
                if isinstance(s.get(field), str):
                    out.append(Text(STORY, s.get("id"), field, field, s[field]))
    elif stage == 7:
        known = deck.all_ids()
        for f in deck.facts.values():
            known |= {r.get("id") for r in dicts(f.get("regions"))}
        for name, s in deck.slide_specs():
            for field, kind in (("title", "title"), ("point", "point"), ("text", "text"), ("notes", "notes")):
                if isinstance(s.get(field), str) and not is_verbatim(s, field):
                    out.append(Text(name, s.get("id"), field, kind, s[field]))
            for path, value in body_strings(s.get("body"), known):
                if not is_verbatim(s, path):    # 引用と例文は、資料の書き手の文でないため、文の検査に掛けない
                    out.append(Text(name, s.get("id"), path, "body", value))
    return out


def strip_refs(s):
    return REF_RE.sub("", s)


class Vocabulary:
    """使う語彙の照合。形態素解析をしない。登録した語を文から消し、残った漢字、カタカナ、英字の並びを、登録のない語とする。"""

    def __init__(self, deck):
        doc = deck.terms_doc
        self.terms = [t["term"] for t in deck.terms if isinstance(t.get("term"), str)]
        names = [e["name"] for e in deck.model_ids("elements").values() if isinstance(e.get("name"), str)]
        self.allowed = [a for a in as_list(doc.get("allowed")) if isinstance(a, str)]
        self.banned = [b["term"] for b in dicts(doc.get("banned")) if isinstance(b.get("term"), str)]
        # 根拠の事実の限定。文字列のまま写した部分は、使わない語の照合から外す(docs/terms.md の「厳しさの段階」)
        self.copied = sorted({q for f in deck.facts.values() if isinstance(f, dict)
                              for q in as_list(f.get("qualifiers")) if isinstance(q, str) and len(q) >= 2}, key=len, reverse=True)
        self.words = sorted(set(self.terms + names + self.allowed), key=len, reverse=True)
        stems = set()
        for w in self.words:
            m = re.match(rf"^(.*[^{HIRA}])[{HIRA}]+$", w)
            if m:
                stems.add(m.group(1))
        self.stems = sorted(stems, key=len, reverse=True)
        self.units = Numbers(deck).units

    def mask(self, s, stems=True):
        s = strip_refs(s)
        for w in self.words:
            s = s.replace(w, "\0")
        if stems:
            for w in self.stems:
                s = re.sub(re.escape(w) + rf"(?=[{HIRA}]|$)", "\0", s)
        return s

    def unknown(self, s):
        masked = self.mask(s)
        for _, _, raw in quantities(masked, self.units):
            masked = masked.replace(raw, "\0", 1)
        masked = re.sub(r"\d[\d,.]*", "\0", masked)
        return re.findall(rf"[{KANJI}]+|[ァ-ヴー]+|[A-Za-z][A-Za-z0-9-]*", masked)

    def banned_in(self, s):
        """使わない語を含むか。使わない語を一部に含む、より長い登録の語(「構成図」の中の「構成」)だけを消して探す。
        登録した短い語(「文」)を先に消すと、それを含む使わない語(「1文」「文章」)を見逃すため。"""
        plain = strip_refs(s)
        for q in self.copied:
            plain = plain.replace(q, "\0")
        found = []
        for b in self.banned:
            m = plain
            for w in self.words:
                if b in w and w != b:
                    m = m.replace(w, "\0")
            if b in m:
                found.append(b)
        return found

    def variants(self, s):
        """語彙表の語の、表記の揺れ。長音の有無、全角と半角、漢字の間の送り仮名を正規化して比べる。"""
        found = []
        plain = strip_refs(s)

        def norm(x):
            return unicodedata.normalize("NFKC", x).replace("ー", "")

        for t in self.terms:
            if norm(t) and norm(plain).count(norm(t)) > plain.count(t):
                found.append(t)
                continue
            kanji = [c for c in t if re.match(rf"[{KANJI}]", c)]
            if len(kanji) < 2:
                continue
            first = t.index(kanji[0])
            last = len(t) - t[::-1].index(kanji[-1])
            kernel = t[first:last]
            pattern = f"[{HIRA}]{{0,2}}".join(re.escape(c) for c in kernel if not re.match(rf"[{HIRA}]", c))
            if not re.fullmatch(pattern, kernel):      # 間のひらがなが長い語は、句であり、送り仮名の揺れを見ない
                continue
            if any(m.group() != kernel for m in re.finditer(pattern, plain)):
                found.append(t)
        return found


# ---------------------------------------------------------------- 結果

class Report:
    def __init__(self):
        self.rows = []

    def add(self, cid, artifact, item, verdict, quote, reason=None):
        self.rows.append({"check": cid, "artifact": artifact, "item": item, "verdict": verdict,
                          "quote": short(quote, 120) or "(空)", "reason": reason})

    def of(self, cid, artifact):
        return Bound(self, cid, artifact)


class Bound:
    """検査1件と成果物1つに結んだ、結果の書き手。"""

    def __init__(self, report, cid, artifact):
        self.report, self.cid, self.artifact = report, cid, artifact

    def ok(self, item, quote):
        self.report.add(self.cid, self.artifact, item, "pass", quote)

    def ng(self, item, quote, reason):
        self.report.add(self.cid, self.artifact, item, "fail", quote, reason)

    def judge(self, cond, item, quote, reason):
        (self.ok(item, quote) if cond else self.ng(item, quote, reason))


CHECKS = {}        # 検査のID -> (関数, 読む成果物, 一部だけ実装の説明)
FUNCTIONS = []     # (関数, IDの一覧, 読む成果物)


def check(*ids, needs=(), partial=None):
    def deco(fn):
        FUNCTIONS.append((fn, ids, needs))
        for cid in ids:
            CHECKS[cid] = (fn, needs, (partial or {}).get(cid) if isinstance(partial, dict) else partial)
        return fn
    return deco


# 実装していない機械の検査と、その理由。理由の先頭の語が、分類である。
R_RENDER = "描画の結果が要る"
R_FORMAT = "書式や置き場が未定義"
R_VALUE = "上限や辞書が未確定"
R_MORPH = "形態素解析が要る"
R_AMBIG = "条件が機械で1つに決まらない"
R_EXTERNAL = "GitやIssueの状態が要る"
TODO = {
    "K00-07": (R_FORMAT, "資料の型の定義の limits が null で、個人の表現規約の置き場がない。写したことを確かめられない"),
    "K01-07": (R_FORMAT, "formula の書式がない"),
    "K01-23": (R_FORMAT, "引用元の表記に必要な情報の項目がない"),
    "K02-13": (R_AMBIG, "「主張に明記する」を確かめる項目がない"),
    "K02-14": (R_AMBIG, "条件が合否の形でない。ユーザーに示したことの記録の置き場がない"),
    "K04-17": (R_VALUE, "接続の語の一覧が「など」で終わり、定まらない"),
    "K05-06": (R_AMBIG, "「該当する種類の要素」を決める定めがない"),
    "K06-05": (R_FORMAT, "収容量を超える理由の置き場がない。収容量の値も未確定"),
    "K06-08": (R_FORMAT, "資料に共通の規則を style.yaml に書く項目の名前がない"),
    "K06-09": (R_FORMAT, "色の割り当ての書式と、図に出る対象の引き方がない"),
    "K06-17": (R_FORMAT, "候補とユーザーの判断の記録の置き場がない"),
    "K06-19": (R_FORMAT, "banned に入れるかを決めた記録の置き場がない"),
    "K07-23": (R_VALUE, "型の収容量の値と、項目との対応が未確定"),
    "K07-30": (R_FORMAT, "色の割り当ての書式と、図や表のデータの中の対象の引き方がない"),
    "K07-31": (R_FORMAT, "色の割り当ての書式がない"),
    "K07-32": (R_FORMAT, "グラフの軸の範囲を書く項目がない"),
    "K07-33": (R_FORMAT, "グラフの軸と構成比のデータの書式がない"),
    "K07-35": (R_VALUE, "型の収容量の値が未確定"),
    "K07-36": (R_FORMAT, "アイコンを書く項目がない"),
    "K07-37": (R_VALUE, "型の収容量の値が未確定"),
    "K07-39": (R_VALUE, "言い回しと文型の数え方と、目安の値が未確定"),
    "K07-42": (R_EXTERNAL, "重大度はIssueにある。到達点のうち語のほかの項目を、実行の記録と照合する方法がない"),
    "K08-07": (R_FORMAT, "要約のスライドの仕様のファイル名がない。章のまとめと節のまとめは、ビルドが組み立てる"),
    "K08-08": (R_FORMAT, "要約に添えた根拠の書式がない"),
    "K08-10": (R_AMBIG, "つなぎ目を「通った」と判定する定めがない"),
    "K09-01": (R_RENDER, "最終の出力の診断が要る"),
    "K09-03": (R_RENDER, "最終の出力から抜き出した枚数、題、要点が要る"),
    "K09-04": (R_RENDER, "最終の出力の目次、ページ番号、言及が要る"),
    "K09-05": (R_RENDER, "最終の出力から抜き出した文字が要る"),
    "K09-06": (R_RENDER, "最終の出力の出典の一覧が要る"),
    "K09-07": (R_RENDER, "最終の出力から抜き出した文字が要る"),
    "K09-08": (R_RENDER, "最終の出力のノートが要る"),
    "K09-09": (R_RENDER, "最終の出力の付帯情報が要る。表現規約の書式もない"),
    "K09-10": (R_VALUE, "話す速さの値が未確定。最終の出力のノートが要る"),
    "K09-11": (R_FORMAT, "検査の報告のうち、合格基準、残した指摘、完成の後の指摘のほかの項目を、道具がまだ書かない"),
    "K09-12": (R_FORMAT, "集計の記録 metrics.yaml の書式がない"),
}


# ---------------------------------------------------------------- 工程0

@check("K00-01", needs=[BRIEF])
def k00_01(d, r):
    R = r.of("K00-01", BRIEF)
    for name, item in d.brief.items():
        R.judge(item["state"] in ("確定", "未定"), name, f"状態: {item['state']}", "状態が確定でも未定でもない")


@check("K00-02", needs=[BRIEF])
def k00_02(d, r):
    R = r.of("K00-02", BRIEF)
    for name in ("主な読み手", "目的", "答えるべき問い"):
        state = d.brief.get(name, {}).get("state")
        R.judge(state == "確定", name, f"状態: {state}", "確定でない")


@check("K00-08", needs=[BRIEF], partial="画像を使わない資料でも、確定でなければ不合格とする(条件の1文目による)")
def k00_08(d, r):
    R = r.of("K00-08", BRIEF)
    state = d.brief.get("外に出せない情報", {}).get("state")
    images = [f["id"] for f in d.facts.values() if f.get("kind") == "image"]
    reason = "確定でない" + (f"。画像の素材がある({'、'.join(images)})" if images else "")
    R.judge(state == "確定", "外に出せない情報", f"状態: {state}", reason)


# ---------------------------------------------------------------- 工程1

@check("K01-01", needs=[PLAN])
def k01_01(d, r):
    R = r.of("K01-01", PLAN)
    for q in d.plan.values():
        if d.children(q["id"]):
            R.judge(bool(q.get("axis")), q["id"], f"axis: {q.get('axis')}", "枝分かれに axis がない")
        else:
            lack = [k for k in ("evidence_type", "priority") if not q.get(k)]
            R.judge(not lack, q["id"], f"evidence_type: {q.get('evidence_type')}、priority: {q.get('priority')}",
                    "末端の問いに " + "、".join(lack) + " がない")


@check("K01-02", needs=[PLAN, BRIEF])
def k01_02(d, r):
    R = r.of("K01-02", PLAN)
    if not d.deck_type:
        return R.ng(None, "資料の型", "ブリーフの「資料の型」から、資料の型の定義を1つに決められない")
    seen = {q.get("perspective") for q in d.plan.values()}
    for p in as_list(d.deck_type.get("perspectives")):
        R.judge(p in seen, p, f"perspectives: {p}", "この観点を perspective に持つ問いがない")


@check("K01-06", needs=[SOURCES])
def k01_06(d, r):
    R = r.of("K01-06", SOURCES)
    for f in d.facts.values():
        if f.get("kind") == "fact":
            lack = [k for k in ("source", "locator", "quote") if not f.get(k)]
            R.judge(not lack, f["id"], f.get("quote") or f.get("statement"), "、".join(lack) + " がない")


@check("K01-08", needs=[SOURCES],
       partial="出典の文字のファイル(source_file)を持つ事実だけ、quote が、空白を除いてそのファイルにあるかを見る。"
               "切り取り方が前後の条件、範囲、主体を落としていないかと、source_file のない事実は、検査セッションが見る")
def k01_08(d, r):
    R = r.of("K01-08", SOURCES)
    cache = {}
    for fid, f in d.facts.items():
        src = f.get("source_file")
        if f.get("kind") != "fact" or not src:
            continue
        if src not in cache:
            path = d.root / src
            cache[src] = path.read_text(encoding="utf-8") if path.is_file() else None
        whole = cache[src]
        if whole is None:
            R.ng(fid, f"source_file: {src}", "出典の文字のファイルがない。資料のディレクトリからの位置で書く")
            continue
        quote = text_of(f.get("quote"))
        R.judge(bool(quote) and quote_found(quote, whole), fid, short(quote, 50),
                f"quote が、出典の文字({src})にない(空白を除いて照合した)。ルビや改行の混入でないかを確かめ、quote を出典の文字のとおりに直す")


@check("K01-09", needs=[SOURCES])
def k01_09(d, r):
    R = r.of("K01-09", SOURCES)
    num = Numbers(d)
    for f in d.facts.values():
        if f.get("kind") != "fact" or f.get("value") is None:
            continue
        if isinstance(f["value"], bool) or not isinstance(f["value"], (int, float)):
            R.ng(f["id"], f"value: {f['value']}", "value が数値でない")
            continue
        want = split_unit(f["value"], f.get("unit"))
        got = {(v, u) for v, u, _ in num.of_text(f.get("quote"))}
        R.judge(want in got, f["id"], f.get("quote"),
                f"quote の中に、value と unit({f['value']}{text_of(f.get('unit'))})に合う数値と単位がない")


@check("K01-11", needs=[SOURCES, TERMS])
def k01_11(d, r):
    R = r.of("K01-11", SOURCES)
    known = {t.get("id") for t in d.terms} | {t.get("term") for t in d.terms}
    for f in d.facts.values():
        if f.get("value") is not None:
            m = f.get("metric")
            R.judge(bool(m) and m in known, f["id"], f"metric: {m}",
                    "metric がない" if not m else "metric が語彙表の語でない")


@check("K01-12", needs=[SOURCES, PLAN])
def k01_12(d, r):
    R = r.of("K01-12", SOURCES)
    groups = {}
    for f in d.facts.values():
        if f.get("metric") and f.get("value") is not None:
            key = (f["metric"], text_of(f.get("as_of")), tuple(sorted(map(text_of, as_list(f.get("qualifiers"))))))
            groups.setdefault(key, []).append(f)
    for key, fs in groups.items():
        values = {split_unit(f["value"], f.get("unit")) for f in fs if isinstance(f["value"], (int, float))}
        if len(values) < 2:
            continue
        ids = "、".join(f["id"] for f in fs)
        live = [f for f in fs if not f.get("superseded_by")]
        disputed = all(d.plan.get(q, {}).get("result") == "disputed" for f in live for q in as_list(f.get("answers"))) \
            and all(as_list(f.get("answers")) for f in live)
        settled = len({split_unit(f["value"], f.get("unit")) for f in live}) < 2 or disputed
        R.judge(settled, ids, f"metric: {key[0]}、as_of: {key[1]}",
                "時点と範囲が同じで値が違う。使わない事実に superseded_by がなく、該当する問いの結果も disputed でない")


@check("K01-13", needs=[SOURCES])
def k01_13(d, r):
    R = r.of("K01-13", SOURCES)
    for f in d.facts.values():
        if f.get("kind") == "testimony":
            R.judge(bool(f.get("source")), f["id"], f.get("source") or f.get("statement"), "source がない")


@check("K01-31", needs=[SOURCES])
def k01_31(d, r):
    """証言は、設計セッションが本人に確かめてから verified: true にする(docs/stages/01-exploration.md の「証言の確認」)。"""
    R = r.of("K01-31", SOURCES)
    for f in d.facts.values():
        if f.get("kind") != "testimony":
            continue
        note = f.get("confirmation")
        has = isinstance(note, str) and bool(note.strip())
        if f.get("verified") is True:
            R.judge(has, f["id"], f"verified: true、confirmation: {note}", "本人に確かめた記録(confirmation)がないのに、verified: true である")
        else:
            R.judge(not has, f["id"], f"verified: {f.get('verified')}、confirmation: {short(str(note), 40)}",
                    "確かめた記録(confirmation)があるのに、verified: true でない")


@check("K01-14", needs=[PLAN])
def k01_14(d, r):
    R = r.of("K01-14", PLAN)
    for q in d.leaves():
        R.judge(q.get("result") in RESULTS, q["id"], f"result: {q.get('result')}", "末端の問いに result がない")


@check("K01-16", needs=[SOURCES, HYPS])
def k01_16(d, r):
    R = r.of("K01-16", SOURCES)
    hyps = [h["id"] for h in dicts(d.load(HYPS)) if "id" in h]
    for f in d.facts.values():
        if f.get("kind") == "image":
            continue
        stance = f.get("stance") if isinstance(f.get("stance"), dict) else {}
        lack = [h for h in hyps if stance.get(h) not in STANCES]
        R.judge(not lack, f["id"], f"stance: {stance}", "、".join(lack) + " に対する stance がない")


@check("K01-17", needs=[HYPS], partial="仮説が2つ以上あることを見る。互いに対立するかは見ない")
def k01_17(d, r):
    hyps = dicts(d.load(HYPS))
    r.of("K01-17", HYPS).judge(len(hyps) >= 2, None, f"仮説 {len(hyps)}件", "仮の結論のほかに仮説がない")


@check("K01-18", needs=[PLAN], partial="終了の判断の1つ目の条件だけを見る。2つ目と3つ目は、記録の置き場がないため確かめられず、不合格とする")
def k01_18(d, r):
    R = r.of("K01-18", PLAN)
    high = [q for q in d.leaves() if q.get("priority") == "high"]
    open_ = [q["id"] for q in high if q.get("result") not in ("answered", "disputed")]
    R.judge(not open_, None, f"重要度が high の問い {len(high)}件",
            "重要度が high の問いに、answered でも disputed でもないものがある(" + "、".join(open_) +
            ")。終了の判断の残りの2つの条件は、機械で確かめられない")


@check("K01-19", needs=[SOURCES])
def k01_19(d, r):
    R = r.of("K01-19", SOURCES)
    for f in d.facts.values():
        if f.get("kind") == "image":
            ok = bool(f.get("source")) and (f.get("version") is not None or f.get("captured_at") is not None)
            R.judge(ok, f["id"], f"source: {f.get('source')}、version: {f.get('version')}、captured_at: {f.get('captured_at')}",
                    "source、または version と captured_at の両方がない")


def verified(d, ids):
    return [i for i in as_list(ids) if d.facts.get(i, {}).get("verified") is True]


@check("K01-24", "K01-28", needs=[SOURCES])
def k01_model(d, r):
    R24, R28 = r.of("K01-24", MODEL), r.of("K01-28", MODEL)
    if not d.exists(MODEL):
        R24.ok(None, "仕組みの定義がない")
        R28.ok(None, "仕組みの定義がない")
        return
    rels = d.model_ids("relations")
    for key in ("elements", "relations", "scenarios"):
        for e in d.model_ids(key).values():
            R24.judge(bool(verified(d, e.get("evidence"))), e["id"], f"evidence: {e.get('evidence')}",
                      "verified: true の事実が紐づいていない")
    for e in rels.values():
        if "summarizes" not in e:
            continue
        chain = [rels.get(i) for i in as_list(e["summarizes"])]
        ok = bool(chain) and all(chain)
        if ok:
            ok = chain[0].get("from") == e.get("from") and chain[-1].get("to") == e.get("to") and \
                all(a.get("to") == b.get("from") for a, b in zip(chain, chain[1:]))
        R28.judge(ok, e["id"], f"summarizes: {e['summarizes']}", "元のつながりを順にたどっても、このつながりの両端にならない")


# ---------------------------------------------------------------- 工程2

def unknown_answer(a):
    return text_of(a).strip().rstrip("。") == "分からない"


@check("K02-01", "K02-02", "K02-05", needs=[PLAN, ANSWERS, SOURCES])
def k02_answers(d, r):
    R1, R2, R5 = r.of("K02-01", ANSWERS), r.of("K02-02", ANSWERS), r.of("K02-05", ANSWERS)
    num = Numbers(d)
    for q in d.plan.values():
        a = d.answers.get(q["id"])
        R1.judge(bool(a and a.get("answer")), q["id"], a.get("answer") if a else q.get("question"), "この問いに答えがない")
    for q in d.leaves():
        a = d.answers.get(q["id"])
        if a and not unknown_answer(a.get("answer")):
            R2.judge(bool(verified(d, a.get("evidence"))), q["id"], f"evidence: {a.get('evidence')}",
                     "verified: true の事実が紐づいていない")
    for qid, a in d.answers.items():
        miss = num.missing(a.get("answer"), num.of_facts(d.answer_evidence(qid)))
        R5.judge(not miss, qid, a.get("answer"), "根拠の事実の値にない数値がある: " + "、".join(map(fmt_q, miss)))


# ---------------------------------------------------------------- 限定の引き継ぎ(K02-04、K02-11、K02-22、K03-08、K03-09、K04-19、K07-14)
# 根拠の限定は、文字列のまま、文か qualifiers に写す。写さない限定は not_copied に理由を添えて書く(docs/writing.md の「限定の引き継ぎ」)。
# 上流の項目から引き継ぐ限定は、上流が写したもの(文に文字列のまま含むもの、qualifiers にあるもの)である。
# 上流が not_copied に書いた限定は、そこで検査セッションが理由を見るため、下流には引き継がない。

QUALIFIER_PARTIAL = "根拠の限定のそれぞれが、文か qualifiers に文字列のまま(全角と半角、空白の違いは除く)あるか、not_copied に理由とともにあることと、理由が引く自分の文の語句がその文にあることを見る。" \
                    "写さない理由が正しいか、より強いこと、広いことを述べていないかは、検査セッションが見る"


def qnorm(x):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text_of(x)))


def not_copied_of(unit, key="not_copied"):
    """not_copied の限定と理由。{限定: 理由}。理由のない行は、理由を空にする。"""
    return {text_of(e.get("qualifier")): text_of(e.get("reason")).strip() for e in dicts(unit.get(key))}


OWN_TEXT_RE = re.compile(r"(?:^|[。、）)])\s*(章の|節の|この)?(?:要点|文|答え|主張|要約|題)の$")
SAYS_RE = re.compile(r"(?:の語)?で、?(?:述べ|示し|書い|言っ)")


def outer_quotes(s):
    """一番外側の「」の (始まり, 終わりの次, 中身)。"""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(s):
        if ch == "「":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "」" and depth:
            depth -= 1
            if depth == 0:
                out.append((start, i + 1, s[start + 1:i]))
    return out


def quoted_own_words(reason):
    """写さない理由が「要点の「X」で述べている」の形で引く、自分の文の語句。(章か節の文を指す語, X) の並び。ほかの項目を指す引用は拾わない。"""
    found, i = outer_quotes(reason), 0
    while i < len(found):
        j = i
        while j + 1 < len(found) and re.fullmatch(r"[と、や]?", reason[found[j][1]:found[j + 1][0]]):
            j += 1
        m = OWN_TEXT_RE.search(reason[:found[i][0]])
        if m and SAYS_RE.match(reason[found[j][1]:]):
            for k in range(i, j + 1):
                yield m.group(1) if m.group(1) in ("章の", "節の") else None, found[k][2]
        i = j + 1


def unit_points(d):
    """全ての章と節の要点を続けた文字列。"""
    if "unit_points" not in d._data:
        d._data["unit_points"] = "".join(text_of(u.get("point")) + "\n" for ch in d.chapters for u in [ch] + dicts(ch.get("sections")))
    return d._data["unit_points"]


def qualifier_check(R, item, required, texts, listed, not_copied, d=None):
    """required(限定 -> どこから来たか)を、文(texts)、qualifiers(listed)、not_copied と照合する。写したものの集合を返す。
    写さない理由が引く自分の文の語句が、その文にあるかも見る。文を縮めて語句が消えると、限定を述べる所がなくなるためである。"""
    body = "".join(qnorm(t) for t in texts)
    have = {qnorm(q) for q in listed}
    nc = {qnorm(k): v for k, v in not_copied.items()}
    kept, bad, noted = set(listed), [], []
    for q, origin in required.items():
        n = qnorm(q)
        if n in have or (n and n in body):
            kept.add(q)
        elif n in nc and nc[n]:
            noted.append(q)
        elif n in nc:
            bad.append(f"「{q}」({origin})の not_copied に理由がない")
        else:
            bad.append(f"「{q}」({origin})")
    own = "\n".join(map(text_of, texts))
    gone = [f"「{q}」の理由が引く「{x}」" for q, reason in not_copied.items() for upper, x in quoted_own_words(reason)
            if not quote_found(x, own + ("\n" + unit_points(d) if upper and d else ""))]
    quote = f"根拠の限定 {len(required)}件: 写した {len(required) - len(noted) - len(bad)}件、not_copied {len(noted)}件" + \
            (f"({'、'.join(noted)})" if noted else "")
    problems = (["文にも qualifiers にもなく、not_copied にもない限定がある: " + "、".join(bad)] if bad else []) + \
        (["写さない理由が引く語句が、その文にない: " + "、".join(gone) + "。限定を文か qualifiers に写すか、理由を今の文に合わせる"] if gone else [])
    R.judge(not problems, item, quote, "。".join(problems))
    return kept


def facts_qualifiers(d, ids):
    out = {}
    for f in as_list(ids):
        for q in as_list((d.facts.get(f) or {}).get("qualifiers")):
            if isinstance(q, str) and q.strip():
                out.setdefault(q, f)
    return out


def answer_kept(d):
    """問いごとの答えが写した限定。葉の問いは根拠の事実から、親の問いは子の答えから引き継ぐ。"""
    if "answer_kept" in d._data:
        return d._data["answer_kept"]
    kept, required = {}, {}

    def req(qid, seen=()):
        if qid in required:
            return required[qid]
        a = d.answers.get(qid) or {}
        out = facts_qualifiers(d, a.get("evidence"))
        for c in as_list(a.get("from")):
            if c in seen:
                continue
            for q in keep(c, seen + (qid,)):
                out.setdefault(q, c)
        required[qid] = out
        return out

    def keep(qid, seen=()):
        if qid not in kept:
            a = d.answers.get(qid) or {}
            r = req(qid, seen)
            body = qnorm(a.get("answer"))
            kept[qid] = {q for q in r if qnorm(q) and qnorm(q) in body} | set(map(text_of, as_list(a.get("qualifiers"))))
        return kept[qid]

    for qid in d.answers:
        keep(qid)
    d._data["answer_kept"] = (kept, required)
    return kept, required


@check("K02-04", needs=[ANSWERS, SOURCES], partial=QUALIFIER_PARTIAL)
def k02_04(d, r):
    R = r.of("K02-04", ANSWERS)
    _, required = answer_kept(d)
    for qid, a in d.answers.items():
        if unknown_answer(a.get("answer")):
            continue
        qualifier_check(R, qid, required.get(qid, {}), [a.get("answer")], as_list(a.get("qualifiers")), not_copied_of(a), d)


def claim_kept(d):
    if "claim_kept" not in d._data:
        out = {}
        for cid, c in d.claims.items():
            req = facts_qualifiers(d, c.get("evidence"))
            body = qnorm(c.get("statement"))
            out[cid] = {q for q in req if qnorm(q) and qnorm(q) in body} | set(map(text_of, as_list(c.get("qualifiers"))))
        d._data["claim_kept"] = out
    return d._data["claim_kept"]


@check("K02-11", "K02-22", needs=[CLAIMS, SOURCES],
       partial={"K02-11": QUALIFIER_PARTIAL,
                "K02-22": "主張が写した限定のそれぞれが、summary の文か summary_qualifiers に文字列のままあるか、summary_not_copied に理由とともにあることを見る。"
                          "answer と主張より強いこと、広いことを述べていないか、写さない理由が正しいかは、検査セッションが見る"})
def k02_claims_qualifiers(d, r):
    R11, R22 = r.of("K02-11", CLAIMS), r.of("K02-22", CLAIMS)
    for cid, c in d.claims.items():
        qualifier_check(R11, cid, facts_qualifiers(d, c.get("evidence")), [c.get("statement")],
                        as_list(c.get("qualifiers")), not_copied_of(c), d)
    doc = d.claims_doc
    if isinstance(doc.get("summary"), str):
        req = {}
        for cid, kept in claim_kept(d).items():
            for q in kept:
                req.setdefault(q, cid)
        qualifier_check(R22, "summary", req, [doc["summary"]], as_list(doc.get("summary_qualifiers")),
                        not_copied_of(doc, "summary_not_copied"), d)


@check("K03-08", "K03-09", needs=[CHAPTERS, CLAIMS, ANSWERS, SOURCES],
       partial={"K03-08": "主張が写した限定を、章の要点の文、qualifiers、not_copied と照合する。" + QUALIFIER_PARTIAL.split("。", 1)[1],
                "K03-09": "from の答えが写した限定を、節の要点の文、qualifiers、not_copied と照合する。" + QUALIFIER_PARTIAL.split("。", 1)[1]})
def k03_qualifiers(d, r):
    R8, R9 = r.of("K03-08", CHAPTERS), r.of("K03-09", CHAPTERS)
    ckept = claim_kept(d)
    akept, _ = answer_kept(d)
    for ch in d.chapters:
        if ch.get("kind") == "body" and isinstance(ch.get("point"), str):
            req = {}
            for cid in as_list(ch.get("claims")):
                for q in ckept.get(cid, ()):
                    req.setdefault(q, cid)
            qualifier_check(R8, ch.get("id"), req, [ch.get("point")], as_list(ch.get("qualifiers")), not_copied_of(ch), d)
        for sec in dicts(ch.get("sections")):
            if not isinstance(sec.get("point"), str):
                continue
            req = {}
            for qid in as_list(sec.get("from")):
                for q in akept.get(qid, ()):
                    req.setdefault(q, qid)
            qualifier_check(R9, sec.get("id"), req, [sec.get("point")], as_list(sec.get("qualifiers")), not_copied_of(sec), d)


@check("K02-06", needs=[CLAIMS, PLAN])
def k02_06(d, r):
    R = r.of("K02-06", CLAIMS)
    depths = {c["id"]: d.depth(c.get("question")) for c in d.claims.values() if c.get("question") in d.plan}
    common = max(set(depths.values()), key=list(depths.values()).count) if depths else None
    for c in d.claims.values():
        if c["id"] not in depths:
            R.ng(c["id"], f"question: {c.get('question')}", "主張の question が探索の計画にない")
        else:
            R.judge(depths[c["id"]] == common, c["id"], f"question: {c['question']}(階層 {depths[c['id']]})",
                    f"ほかの主張の問い(階層 {common})と階層が違う")


@check("K02-07", needs=[CLAIMS, STYLE])
def k02_07(d, r):
    R = r.of("K02-07", CLAIMS)
    limit, n = d.limit("max_claims"), len(d.claims)
    if limit is None:
        return R.ng(None, f"主張 {n}件", "資料の表現規約に、主張の数の上限(limits.max_claims)がない")
    R.judge(n <= limit, None, f"主張 {n}件、上限 {limit}", "主張の数が上限を超える")


@check("K02-10", "K02-12", needs=[CLAIMS, SOURCES])
def k02_claims(d, r):
    R10, R12 = r.of("K02-10", CLAIMS), r.of("K02-12", CLAIMS)
    num = Numbers(d)
    for c in d.claims.values():
        R10.judge(bool(verified(d, c.get("evidence"))), c["id"], f"evidence: {c.get('evidence')}",
                  "verified: true の事実が紐づいていない")
        miss = num.missing(c.get("statement"), num.of_facts(as_list(c.get("evidence"))))
        R12.judge(not miss, c["id"], c.get("statement"), "根拠の事実の値にない数値がある: " + "、".join(map(fmt_q, miss)))


@check("K02-17", needs=[CLAIMS, SOURCES])
def k02_17(d, r):
    R = r.of("K02-17", CLAIMS)
    h = d.claims_doc.get("hypothesis")
    if not h:
        return R.ok(None, "hypothesis: null(採った仮説がない)")
    listed = {c.get("fact") for c in dicts(d.claims_doc.get("contradictions"))}
    for f in d.facts.values():
        if isinstance(f.get("stance"), dict) and f["stance"].get(h) == "contradicts":
            R.judge(f["id"] in listed, f["id"], f.get("statement"), f"採った仮説 {h} を否定する事実が contradictions にない")


@check("K02-20", "K02-21", needs=[CLAIMS, SOURCES, STYLE])
def k02_summary(d, r):
    R20, R21 = r.of("K02-20", CLAIMS), r.of("K02-21", CLAIMS)
    s = text_of(d.claims_doc.get("summary"))
    limit = d.limit("summary_max_chars")
    problems = []
    if not s:
        problems.append("summary がない")
    parts = sentences(s)
    if len(parts) > 2:
        problems.append(f"{len(parts)}文ある。結論の1文と、理由の1文までとする")
    if limit is None:
        problems.append("資料の表現規約に、要約の文の1文の字数の上限(limits.summary_max_chars)がない")
    else:
        for i, p in enumerate(parts[:2]):
            if len(p) > limit:
                problems.append(f"{('結論', '理由')[i]}の文が{len(p)}字で、上限の{limit}字を超える")
    R20.judge(not problems, None, s, "。".join(problems))
    num = Numbers(d)
    in_claims, in_facts = set(), set()
    for c in d.claims.values():
        in_claims |= {(v, u) for v, u, _ in num.of_text(c.get("statement"))}
        in_facts |= num.of_facts(as_list(c.get("evidence")))
    miss = [q for q in num.of_text(s) if (q[0], q[1]) not in in_claims or (q[0], q[1]) not in in_facts]
    R21.judge(not miss, None, s, "主張の中の数値、または主張の根拠の事実の値にない数値がある: " + "、".join(map(fmt_q, miss)))


# ---------------------------------------------------------------- 工程3

@check("K03-01", "K03-02", needs=[CHAPTERS, CLAIMS])
def k03_claims(d, r):
    R1, R2 = r.of("K03-01", CHAPTERS), r.of("K03-02", CHAPTERS)
    assigned = {c for ch in d.chapters if ch.get("kind") == "body" for c in as_list(ch.get("claims"))}
    for cid, c in d.claims.items():
        R1.judge(cid in assigned, cid, c.get("statement"), "どの本論の章にも割り当てられていない")
    for ch in d.chapters:
        has = bool(as_list(ch.get("claims")))
        if ch.get("kind") == "body":
            R2.judge(has, ch.get("id"), f"kind: body、claims: {ch.get('claims')}", "本論の章に claims がない")
        else:
            R2.judge(not has, ch.get("id"), f"kind: {ch.get('kind')}、claims: {ch.get('claims')}", "導入または結びの章に claims がある")


@check("K03-03", needs=[CHAPTERS])
def k03_03(d, r):
    R = r.of("K03-03", CHAPTERS)
    for o in dicts(d.load(CHAPTERS).get("omitted")):
        lack = [k for k in ("to", "reason") if not o.get(k)]
        R.judge(not lack, o.get("question"), f"to: {o.get('to')}、reason: {o.get('reason')}", "、".join(lack) + " がない")


@check("K03-04", needs=[CHAPTERS])
def k03_04(d, r):
    R = r.of("K03-04", CHAPTERS)
    for ch in d.chapters:
        secs = dicts(ch.get("sections"))
        lack = [k for k in ("title", "question", "point") if not isinstance(ch.get(k), str) or not ch[k].strip()]
        if not secs:
            lack.append("sections")
        R.judge(not lack, ch.get("id"), ch.get("title"), "章に " + "、".join(lack) + " がない")
        for s in secs:
            if len(secs) == 1:
                ok = s.get("point_from") == "chapter" and not s.get("point") and bool(s.get("title"))
                R.judge(ok, s.get("id"), f"title: {s.get('title')}、point_from: {s.get('point_from')}",
                        "節が1つだけの章の節が、章の要点を引いていない(point_from: chapter)。または題がない")
            else:
                ok = bool(s.get("title")) and isinstance(s.get("point"), str) and bool(s["point"].strip())
                R.judge(ok, s.get("id"), f"title: {s.get('title')}、point: {s.get('point')}", "節に題または要点がない")


@check("K03-05", needs=[CHAPTERS, CLAIMS, PLAN])
def k03_05(d, r):
    R = r.of("K03-05", CHAPTERS)
    for ch in d.chapters:
        if ch.get("kind") != "body":
            continue
        qs = [d.claims[c].get("question") for c in as_list(ch.get("claims")) if c in d.claims]
        under = set().union(*[d.descendants(q) for q in qs]) if qs else set()
        for s in dicts(ch.get("sections")):
            if under:
                frm = as_list(s.get("from"))
                bad = [q for q in frm if q not in under]
                R.judge(bool(frm) and not bad, s.get("id"), f"from: {s.get('from')}",
                        "節に from がない" if not frm else "from の答えが、主張の問いの下にない: " + "、".join(map(str, bad)))
            else:
                R.judge(s.get("point_from") == "chapter", s.get("id"), f"point_from: {s.get('point_from')}",
                        "主張の問いに子の問いがない章の節が、章の要点を引いていない")


@check("K03-06", needs=[CHAPTERS, CLAIMS, ANSWERS])
def k03_06(d, r):
    R = r.of("K03-06", CHAPTERS)
    num = Numbers(d)
    for ch in d.chapters:
        if isinstance(ch.get("point"), str):
            allowed = set()
            for c in as_list(ch.get("claims")):
                allowed |= {(v, u) for v, u, _ in num.of_text(d.claims.get(c, {}).get("statement"))}
            miss = num.missing(ch["point"], allowed)
            R.judge(not miss, ch.get("id"), ch["point"], "割り当てた主張にない数値がある: " + "、".join(map(fmt_q, miss)))
        for s in dicts(ch.get("sections")):
            if isinstance(s.get("point"), str):
                allowed = set()
                for q in as_list(s.get("from")):
                    allowed |= {(v, u) for v, u, _ in num.of_text(d.answers.get(q, {}).get("answer"))}
                miss = num.missing(s["point"], allowed)
                R.judge(not miss, s.get("id"), s["point"], "from の答えにない数値がある: " + "、".join(map(fmt_q, miss)))


@check("K03-10", "K03-12", needs=[CHAPTERS, CLAIMS])
def k03_contra(d, r):
    R10, R12 = r.of("K03-10", CHAPTERS), r.of("K03-12", CHAPTERS)
    doc = d.load(CHAPTERS)
    placed = {c.get("fact") for c in dicts(doc.get("contradictions")) if c.get("chapter")}
    for c in dicts(d.claims_doc.get("contradictions")):
        if c.get("handling") in ("rebut", "qualify"):
            R10.judge(c.get("fact") in placed, c.get("fact"), f"handling: {c.get('handling')}", "触れる章が contradictions にない")
    listed = {(o.get("claim"), o.get("index")) for o in dicts(doc.get("objections"))}
    for cid, c in d.claims.items():
        for i, o in enumerate(dicts(c.get("objections"))):
            R12.judge((cid, i) in listed, f"{cid} objections[{i}]", o.get("objection"), "この反論が章構成の objections にない")


def brief_slide_limit(d):
    for v in d.brief_attrs("制約", "枚数の目安"):
        m = re.search(r"\d+", unicodedata.normalize("NFKC", v))
        if m:
            return int(m.group())
    return None


@check("K03-13", "K03-14", needs=[CHAPTERS, BRIEF])
def k03_slides(d, r):
    R13, R14 = r.of("K03-13", CHAPTERS), r.of("K03-14", CHAPTERS)
    limit = brief_slide_limit(d)
    counts = [ch.get("slides") for ch in d.chapters]
    if limit is None:
        R13.ng(None, "制約", "ブリーフの「制約」に、枚数の目安(- 枚数の目安: 数)がない")
    elif not all(isinstance(n, int) and not isinstance(n, bool) for n in counts):
        R13.ng(None, f"slides: {counts}", "slides が整数でない章がある")
    else:
        R13.judge(sum(counts) <= limit, None, f"枚数の合計 {sum(counts)}、ブリーフの枚数の目安 {limit}", "枚数の合計がブリーフの制約を超える")
    for ch in d.chapters:
        R14.judge(bool(ch.get("slides_reason")), ch.get("id"), ch.get("slides_reason") or ch.get("title"), "slides_reason がない")


@cached
def conclusion_by_stance():
    """工程3の「結論の位置を決める」の表から、読み手の立場 -> order.conclusion の値。
    値は、章構成の書式の注釈(first は結論を先に述べる、last は証拠を積んで結論に至る)と、表の文で対応づける。"""
    out = {}
    for row in md_table("stages/03-chapters.md", "1. 結論の位置を決める"):
        where = row.get("結論の位置", "")
        value = "first" if "先に述べ" in where else "last" if "結論に至る" in where else None
        for stance in re.split(r"[、,]\s*", row.get("読み手の立場", "")):
            if stance.strip() and value:
                out[stance.strip()] = value
    return out


def decision_sections(text):
    """設計の判断の記録を、「## 」の見出しごとに分ける。(見出し, 本文) の一覧。"""
    parts = re.split(r"^## ", text or "", flags=re.M)[1:]
    return [(p.split("\n", 1)[0].strip(), p) for p in parts]


@check("K03-16", needs=[CHAPTERS, BRIEF],
       partial="合わない場合の理由は、設計の判断の記録(decisions.md)の項目のうち、本文に `order.conclusion` を書いたもので見る。"
               "理由の中身は見ない")
def k03_16(d, r):
    R = r.of("K03-16", CHAPTERS)
    order = d.load(CHAPTERS).get("order") if isinstance(d.load(CHAPTERS).get("order"), dict) else {}
    got = order.get("conclusion")
    stances = d.brief_attrs("読み手の立場と懸念", "立場")
    table = conclusion_by_stance()
    if len(stances) != 1:
        return R.ng("order.conclusion", f"立場: {stances}", "ブリーフの「読み手の立場と懸念」に、立場(- 立場: 値)が1つだけ書かれていない")
    want = table.get(stances[0])
    if want is None:
        return R.ng("order.conclusion", f"立場: {stances[0]}", f"立場が工程3の表にない(表の立場: {'、'.join(table)})")
    if got == want:
        return R.ok("order.conclusion", f"立場: {stances[0]}、order.conclusion: {got}")
    why = [h for h, body in decision_sections(d.text(DECISIONS)) if "order.conclusion" in body]
    R.judge(bool(why), "order.conclusion",
            f"立場: {stances[0]}、表の位置: {want}、order.conclusion: {got}" + (f"、{DECISIONS}: {why[0]}" if why else ""),
            f"読み手の立場({stances[0]})から決まる結論の位置は {want} で、合わない理由が設計の判断の記録にない")


# ---------------------------------------------------------------- 工程4

def main_slides(d):
    return [s for s in d.story if s.get("chapter") != "appendix"]


def section_slides(d, sid):
    return [s for s in main_slides(d) if s.get("section") == sid]


@check("K04-01", "K04-03", "K04-13", needs=[STORY])
def k04_shape(d, r):
    R1, R3, R13 = r.of("K04-01", STORY), r.of("K04-03", STORY), r.of("K04-13", STORY)
    for s in d.story:
        sid = s.get("id")
        R1.judge(isinstance(s.get("title"), str) and bool(s["title"].strip()), sid, s.get("title"), "題がない")
        wrote = isinstance(s.get("point"), str) and bool(s["point"].strip())
        pulls = s.get("point_from") == "section"
        role = s.get("role") in roles_vocab()
        forms = [wrote and s.get("point_from") is None and s.get("role") is None,
                 pulls and s.get("point") is None and s.get("role") is None,
                 role and s.get("point") is None and s.get("point_from") is None]
        R3.judge(sum(forms) == 1, sid, f"point: {short(s.get('point'), 30)}、point_from: {s.get('point_from')}、role: {s.get('role')}",
                 "要点を書く、節の要点を引く、要点を持たずに役割を書く、のいずれか1つの形でない")
        if d.has_point(s):
            R13.judge(isinstance(s.get("question"), str) and bool(s["question"].strip()), sid,
                      s.get("question") or s.get("title"), "要点を持つスライドに、問いが1つない")


@check("K04-31", needs=[STORY, BRIEF])
def k04_31(d, r):
    R = r.of("K04-31", STORY)
    for s in d.story:
        role = s.get("role")
        key = {"example": "例", "exercise": "演習"}.get(role)
        if key:
            R.judge(bool(d.brief_attrs("制約", key)), s.get("id"), f"role: {role}",
                    f"役割が {role} だが、ブリーフの制約に「{key}」の行(依頼者が求めた{key})がない")


@check("K04-02", needs=[STORY, BRIEF])
def k04_02(d, r):
    R = r.of("K04-02", STORY)
    if not d.deck_type:
        return R.ng(None, "資料の型", "ブリーフの「資料の型」から、資料の型の定義を1つに決められない")
    ann = d.deck_type.get("annotation") if isinstance(d.deck_type.get("annotation"), dict) else {}
    if ann.get("provenance", "none") == "none":
        return R.ok(None, f"annotation: {ann}(出どころの区別を求めない)")
    for s in d.story:
        p = s.get("provenance")
        if p not in ("cited", "proposal", "practice"):
            R.ng(s.get("id"), f"provenance: {p}", "provenance がない")
        elif p == "cited" and d.has_point(s) and not as_list(s.get("evidence")):
            R.ng(s.get("id"), "provenance: cited", "cited とした、要点を持つスライドに evidence がない")
        else:
            R.ok(s.get("id"), f"provenance: {p}")


@check("K04-04", "K04-05", "K04-06", needs=[STORY, CHAPTERS, STYLE])
def k04_sections(d, r):
    R4, R5, R6 = r.of("K04-04", STORY), r.of("K04-05", STORY), r.of("K04-06", STORY)
    for s in main_slides(d):
        R4.judge(s.get("section") in d.sections, s.get("id"), f"section: {s.get('section')}", "章構成にある節に入っていない")
    max_n, min_n = d.limit("section_max_slides"), d.limit("section_summary_min_slides")
    for sid, (ch, sec) in d.sections.items():
        slides = section_slides(d, sid)
        n = len(slides)
        R4.judge(n >= 1, sid, f"節のスライド {n}枚", "この節にスライドがない")
        if max_n is None:
            R5.ng(sid, f"節の項の数 {n}", "資料の表現規約に、limits.section_max_slides がない")
        else:
            R5.judge(n <= max_n, sid, f"節の項の数 {n}、上限 {max_n}", "節の項の数が上限を超える")
        if not slides:
            continue
        pulling = [s.get("id") for s in slides if s.get("point_from") == "section"]
        last = slides[-1].get("id")
        quote = f"項の数 {n}、境目 {min_n}、節の要点を引くスライド: {pulling or 'なし'}"
        if min_n is None:
            R6.ng(sid, quote, "資料の表現規約に、limits.section_summary_min_slides がない")
        elif n >= min_n:
            R6.judge(not pulling, sid, quote, "項の数が境目の枚数以上の節では、節のまとめが節の要点を載せる。節の要点を引くスライドを置かない")
        else:
            must = any(not d.has_point(s) for s in slides) or n == 1 or len(dicts(ch.get("sections"))) == 1
            if any(p != last for p in pulling) or len(pulling) > 1:
                R6.ng(sid, quote, f"節の要点を引くスライドが、節の最後のスライド({last})でない")
            elif must and pulling != [last]:
                R6.ng(sid, quote, f"節の最後のスライド({last})が、節の要点を引いていない(point_from: section)")
            else:
                R6.ok(sid, quote)


@check("K04-07", needs=[STORY, BRIEF])
def k04_07(d, r):
    R = r.of("K04-07", STORY)
    if not d.deck_type:
        return R.ng(None, "資料の型", "ブリーフの「資料の型」から、資料の型の定義を1つに決められない")
    used = {x for s in d.story for x in as_list(s.get("required"))}
    need = [x.get("id") for x in dicts(d.deck_type.get("required_slides"))]
    if not need:
        return R.ok(None, "required_slides: [](必ず置くスライドがない)")
    for x in need:
        R.judge(x in used, x, f"required_slides: {x}", "required でこれを参照するスライドがない")


def auto_slide_counts(d):
    """自動で作るスライドのうち、章構成とストーリーラインから数えられるもの。"""
    min_n = d.limit("section_summary_min_slides")
    chapters = len(d.chapters)
    ch_sum = sum(1 for ch in d.chapters if len(dicts(ch.get("sections"))) > 1)
    sec_sum = sum(1 for sid in d.sections if min_n is not None and len(section_slides(d, sid)) >= min_n)
    return f"章扉 {chapters}枚、章のまとめ {ch_sum}枚、節のまとめ {sec_sum}枚"


@check("K04-09", needs=[STORY, CHAPTERS],
       partial="自動で作るスライドは、章扉、章のまとめ、節のまとめの枚数だけを出す。表紙、目次、要約などは数えない")
def k04_09(d, r):
    R = r.of("K04-09", STORY)
    auto = auto_slide_counts(d)
    for ch in d.chapters:
        n = len([s for s in d.story if s.get("chapter") == ch.get("id")])
        cap = ch.get("slides")
        if not isinstance(cap, int):
            R.ng(ch.get("id"), f"{n}枚", "章構成に slides がない")
        else:
            R.judge(n <= cap, ch.get("id"), f"{n}枚、配分 {cap}枚。自動で作るスライド: {auto}", "章の枚数が章構成の配分を超える")


@check("K04-10", "K04-11", "K04-12", "K04-14", needs=[STORY, CHAPTERS])
def k04_refs(d, r):
    R10, R11, R12, R14 = (r.of(c, STORY) for c in ("K04-10", "K04-11", "K04-12", "K04-14"))
    doc = d.load(CHAPTERS)
    appendix = [s for s in d.story if s.get("chapter") == "appendix"]
    for s in appendix:
        R10.judge(bool(s.get("appendix_of")), s.get("id"), f"appendix_of: {s.get('appendix_of')}", "appendix_of がない")
    for o in dicts(doc.get("omitted")):
        if o.get("to") == "appendix":
            hit = [s.get("id") for s in appendix if o.get("question") in as_list(s.get("from"))]
            R11.judge(bool(hit), f"omitted {o.get('question')}", f"参照する付録のスライド: {hit or 'なし'}",
                      "付録に回した答えを from で参照する付録のスライドがない")
    for o in dicts(doc.get("objections")):
        key = (o.get("claim"), o.get("index"))
        pool = appendix if o.get("to") == "appendix" else main_slides(d)
        hit = [s.get("id") for s in pool
               if isinstance(s.get("objection"), dict) and (s["objection"].get("claim"), s["objection"].get("index")) == key]
        R11.judge(bool(hit), f"objections {key[0]}[{key[1]}]", f"to: {o.get('to')}、参照するスライド: {hit or 'なし'}",
                  "この反論を objection で参照するスライドが、決めた置き場にない")
    for c in dicts(doc.get("contradictions")):
        hit = [s for s in d.story if s.get("contradiction") == c.get("fact") and s.get("chapter") == c.get("chapter")]
        if not hit:
            R12.ng(c.get("fact"), f"chapter: {c.get('chapter')}", "contradiction でこの事実を参照するスライドが、決めた章にない")
        else:
            bad = [s.get("id") for s in hit if c.get("fact") not in as_list(s.get("evidence"))]
            R12.judge(not bad, c.get("fact"), f"スライド: {[s.get('id') for s in hit]}",
                      "スライドの evidence がこの事実を含まない: " + "、".join(map(str, bad)))
    body = {ch.get("id") for ch in d.chapters if ch.get("kind") == "body"}
    for s in d.story:
        if s.get("chapter") in body and d.has_point(s):
            lack = [k for k in ("from", "evidence") if not as_list(s.get(k))]
            R14.judge(not lack, s.get("id"), f"from: {s.get('from')}、evidence: {s.get('evidence')}", "、".join(lack) + " がない")


@check("K04-16", needs=[STORY, SOURCES])
def k04_16(d, r):
    R = r.of("K04-16", STORY)
    num = Numbers(d)
    for s in d.story:
        if isinstance(s.get("point"), str):
            miss = num.missing(s["point"], num.of_facts(as_list(s.get("evidence"))))
            R.judge(not miss, s.get("id"), s["point"], "evidence の事実の値にない数値がある: " + "、".join(map(fmt_q, miss)))


def story_points(d):
    """ストーリーラインの要点を (スライドのID, 要点の文, 根拠の事実の集合) で返す。節の要点を引くスライドは、引いた要点を使う。"""
    out = []
    for s in d.story:
        p, _ = story_point(d, s)
        if isinstance(p, str) and p.strip():
            out.append((s.get("id"), p, set(as_list(s.get("evidence")))))
    return out


def terms_in(text, words):
    """語彙表の語のうち、文に現れるものを、長い語を優先して返す(「応答率の変化」の中の「応答率」は数えない)。"""
    found, rest = set(), text
    for w in words:
        if w in rest:
            found.add(w)
            rest = rest.replace(w, "\0")
    return found


@check("K04-18", needs=[STORY, CHAPTERS, TERMS],
       partial="機械は、同じ事実(evidence)か、語彙表の同じ語を扱う要点の組を挙げる。挙げた組が矛盾するかは、検査セッションが見る。"
               "挙げなかった組は、検査セッションが見なくてよい。根拠の事実も語彙表の語もない要点は、組を挙げられないため不合格とする")
def k04_18(d, r):
    R = r.of("K04-18", STORY)
    words = sorted({t["term"] for t in d.terms if isinstance(t.get("term"), str)}, key=len, reverse=True)
    points = [(sid, p, facts, terms_in(strip_refs(p), words)) for sid, p, facts in story_points(d)]
    for sid, p, facts, found in points:
        R.judge(bool(facts or found), sid, p, "要点に、根拠の事実(evidence)も語彙表の語もなく、組を挙げられない。言い換えた語を語彙表に登録するか、根拠の事実を書く")
    pairs = 0
    for i, (a, pa, fa, ta) in enumerate(points):
        for b, pb, fb, tb in points[i + 1:]:
            facts, shared = sorted(fa & fb), sorted(ta & tb)
            if facts or shared:
                pairs += 1
                basis = "、".join(([f"事実 {'、'.join(facts)}"] if facts else []) + ([f"語「{'」「'.join(shared)}」"] if shared else []))
                R.ok(f"{a} と {b}", f"共通: {basis}。{a}「{pa}」/ {b}「{pb}」")
    n = len(points)
    R.ok(None, f"要点{n}件の組{n * (n - 1) // 2}組のうち、検査セッションが見る組は{pairs}組")


def story_point(d, s):
    """スライドの要点と、要点に添える限定。節の要点を引くスライドは、節の要点と限定。要点がなければ (None, [])。"""
    if s.get("point_from") == "section":
        ch, sec = d.sections.get(s.get("section"), (None, None))
        if not sec:
            return None, []
        unit = ch if sec.get("point_from") == "chapter" else sec
        return unit.get("point"), as_list(unit.get("qualifiers")) + as_list(s.get("qualifiers"))
    if isinstance(s.get("point"), str) and s["point"].strip():
        return s["point"], as_list(s.get("qualifiers"))
    return None, []


@check("K04-19", needs=[STORY, SOURCES, CHAPTERS], partial=QUALIFIER_PARTIAL + "。要点のないスライドは見ない")
def k04_19(d, r):
    R = r.of("K04-19", STORY)
    for s in d.story:
        point, listed = story_point(d, s)
        if point is None:
            continue
        qualifier_check(R, s.get("id"), facts_qualifiers(d, s.get("evidence")), [point], listed, not_copied_of(s), d)


@check("K04-26", "K04-27", "K04-28", needs=[STATES, CHAPTERS, BRIEF],
       partial={"K04-28": "答えないと決めた記録は、設計の判断の記録(decisions.md)に懸念の文がそのまま書かれていることで見る"})
def k04_states(d, r):
    R26, R27, R28 = (r.of(c, STATES) for c in ("K04-26", "K04-27", "K04-28"))
    by = {s.get("chapter"): s for s in dicts(d.load(STATES))}
    seen = {"terms": set(), "accepted": set(), "open_questions": set()}
    answered, last = set(), None
    for ch in d.chapters:
        st = by.get(ch.get("id"))
        if not st:
            R26.ng(ch.get("id"), ch.get("title"), "この章の前提と到達点がない")
            continue
        entry = st.get("entry") if isinstance(st.get("entry"), dict) else {}
        exit_ = st.get("exit") if isinstance(st.get("exit"), dict) else {}
        lack = []
        for key in ("terms", "accepted"):
            lack += [f"{key}: {x}" for x in as_list(entry.get(key)) if x not in seen[key]]
        lack += [f"open_questions: {x}" for x in as_list(entry.get("open_questions"))
                 if x not in seen["open_questions"] or x in answered]
        R26.judge(not lack, ch.get("id"), f"entry: {entry}", "前の章の出口の状態にないものがある: " + "、".join(lack))
        for key in seen:
            seen[key] |= set(map(text_of, as_list(exit_.get(key)))) if key != "accepted" else set(as_list(exit_.get(key)))
        answered |= set(as_list(exit_.get("answered")))
        last = (ch.get("id"), exit_)
    if last:
        left = as_list(last[1].get("open_questions"))
        R27.judge(not left, last[0], f"open_questions: {left}", "最後の章の出口に、残る疑問がある")
    done = {c for s in by.values() if isinstance(s.get("exit"), dict) for c in as_list(s["exit"].get("concerns_answered"))}
    notes = d.text(DECISIONS) or ""
    for c in d.brief_attrs("読み手の立場と懸念", "懸念"):
        if c in done:
            R28.ok(c, f"concerns_answered: {c}")
        elif c in notes:
            R28.ok(c, f"{DECISIONS}: {c}")
        else:
            R28.ng(c, c, "どの章の concerns_answered にもなく、設計の判断の記録にもこの懸念の記述がない")


@check("K04-29", needs=[SCENARIOS])
def k04_29(d, r):
    R = r.of("K04-29", SCENARIOS)
    by = {s.get("scenario"): s for s in dicts(d.load(SCENARIOS))}
    for sid in scenario_ids():
        s = by.get(sid)
        if not s:
            R.ng(sid, sid, "この場面がない")
        elif s.get("applicable") is False:
            R.judge(bool(s.get("reason")), sid, f"applicable: false、reason: {s.get('reason')}", "該当しない場面に reason がない")
        else:
            R.judge(isinstance(s.get("expected"), str) and bool(s["expected"].strip()), sid, s.get("expected") or sid,
                    "expected がない")


# ---------------------------------------------------------------- 工程5

@check("K05-01", "K05-02", "K05-03", "K05-07", "K05-08", "K05-11", needs=[PROOF, STORY, SOURCES],
       partial={"K05-08": "理由は relation_reason に書くものとして見る(項目の名前は道具が決めた)"})
def k05_each(d, r):
    R1, R2, R3, R7, R8, R11 = (r.of(c, PROOF) for c in ("K05-01", "K05-02", "K05-03", "K05-07", "K05-08", "K05-11"))
    for sid, p in d.proof.items():
        R1.judge(p.get("relation") in relations_vocab(), sid, f"relation: {p.get('relation')}", "主張の種類の語彙にない")
        bad = []
        for f in as_list(p.get("facts")):
            fact = d.facts.get(f)
            if not fact:
                bad.append(f"{f}(素材台帳にない)")
            elif fact.get("verified") is not True:
                bad.append(f"{f}(verified: true でない)")
            elif fact.get("superseded_by"):
                bad.append(f"{f}(superseded_by がある)")
        R2.judge(not bad, sid, f"facts: {p.get('facts')}", "使えない事実がある: " + "、".join(bad))
        slide = d.story_by_id.get(sid, {})
        lack = [e for e in as_list(slide.get("evidence")) if e not in as_list(p.get("facts"))]
        R3.judge(not lack, sid, f"facts: {p.get('facts')}", "ストーリーラインの evidence を含まない: " + "、".join(map(str, lack)))
        empty = [k for k in ("show", "focus") if not text_of(p.get(k)).strip()]
        if slide.get("role") == "exercise" and "focus" in empty:
            empty.remove("focus")
        R7.judge(not empty, sid, f"show: {short(p.get('show'), 30)}、focus: {short(p.get('focus'), 30)}", "、".join(empty) + " が空である")
        flat = p.get("relation") in ("statement", "list")
        if flat:
            R8.judge(bool(text_of(p.get("relation_reason")).strip()), sid, p.get("relation_reason") or f"relation: {p.get('relation')}",
                     "ほかの種類に当てはまらない理由(relation_reason)がない")
        if "holds" not in p or not isinstance(p["holds"], list):
            R11.ng(sid, f"holds: {p.get('holds')}", "holds の項目がない")
        else:
            R11.judge(not (flat and p["holds"]), sid, f"relation: {p.get('relation')}、holds: {p['holds']}",
                      "並列の列挙、言い切りのスライドの holds が空でない")
    for s in d.story:
        if s.get("id") not in d.proof:
            R7.ng(s.get("id"), s.get("title"), "このスライドの立証の設計がない")


@check("K05-05", needs=[PROOF, SOURCES],
       partial="画像の素材(kind: image)を facts に持つスライドと、base が image のスライドが、real を true としていることを見る。"
               "画像を使わずに実在のものを描く図(業務の流れの図など)は、検査セッションが見る")
def k05_05(d, r):
    R = r.of("K05-05", PROOF)
    for sid, p in d.proof.items():
        images = [f for f in as_list(p.get("facts")) if (d.facts.get(f) or {}).get("kind") == "image"]
        if not images and p.get("base") != "image":
            continue
        why = (f"画像の素材 {'、'.join(images)}" if images else "") + ("、" if images and p.get("base") == "image" else "") + \
              ("base: image" if p.get("base") == "image" else "")
        R.judge(p.get("real") is True, sid, f"{why}、real: {p.get('real')}",
                "画像の素材を写すスライドで、real が true でない")


def view_parts(d, view):
    """view が選んだ要素、つながり、場面。場面を選んだ場合は、その steps のつながりを含める。"""
    view = view if isinstance(view, dict) else {}
    elements = set(as_list(view.get("elements")))
    relations = set(as_list(view.get("relations")))
    scenarios = set(as_list(view.get("scenario"))) | set(as_list(view.get("scenarios")))
    for s in scenarios:
        relations |= set(as_list(d.model_ids("scenarios").get(s, {}).get("steps")))
    return elements, relations, scenarios


@check("K05-04", "K05-10", needs=[PROOF])
def k05_view(d, r):
    R4, R10 = r.of("K05-04", PROOF), r.of("K05-10", PROOF)
    els, rels, scs = (d.model_ids(k) for k in ("elements", "relations", "scenarios"))
    shown = set()
    for p in d.proof.values():
        if p.get("relation") in ("architecture", "entity-relation"):
            shown |= view_parts(d, p.get("view"))[0]
    for sid, p in d.proof.items():
        if p.get("real") is True:
            view = p.get("view") if isinstance(p.get("view"), dict) else None
            if not view:
                R4.ng(sid, "real: true", "view がない")
            else:
                bad = [x for x in as_list(view.get("elements")) if x not in els]
                bad += [x for x in as_list(view.get("relations")) if x not in rels]
                bad += [x for x in as_list(view.get("scenario")) + as_list(view.get("scenarios")) if x not in scs]
                R4.judge(not bad, sid, f"view: {view}", "仕組みの定義にない: " + "、".join(map(str, bad)))
        if p.get("relation") in ("interaction", "state-transition"):
            elements, relations, _ = view_parts(d, p.get("view"))
            for rid in relations:
                elements |= {rels.get(rid, {}).get("from"), rels.get(rid, {}).get("to")} - {None}
            lack = sorted(e for e in elements if e not in shown)
            R10.judge(not lack, sid, f"view の要素: {sorted(elements)}",
                      "構成または要素の関係の図に出ない要素がある: " + "、".join(lack))


@check("K05-09", needs=[PROOF])
def k05_09(d, r):
    R = r.of("K05-09", PROOF)
    users = {}
    for sid, p in d.proof.items():
        for f in as_list(p.get("facts")):
            users.setdefault(f, []).append(sid)
    for f, sids in users.items():
        R.judge(len(sids) < 2, f, f"使うスライド: {sids}", "同じ事実を複数のスライドが使う")


# ---------------------------------------------------------------- 工程6

def table_rows(d, relation, base):
    return [t for t in d.table if t.get("relation") == relation and t.get("base", "none") == base]


def decide_pattern(d, proof):
    """立証の設計の1件に、対応表が定める型。量の区分は決められないので、区分によらず型が1つに決まる場合だけ返す。"""
    rows = table_rows(d, proof.get("relation"), proof.get("base") or "none")
    sizes = {t.get("size") for t in rows}
    patterns = {t.get("pattern") for t in rows}
    if not rows:
        return None, "主張の種類と土台の組が、表現の対応表にない"
    if "any" in sizes and len(rows) == 1:
        return rows[0].get("pattern"), None
    if sizes == {"within", "over"} and len(patterns) == 1:
        return patterns.pop(), None
    if sizes == {"within", "over"}:
        return None, "量の区分(within、over)で型が分かれる。量の区分は、収容量の値が未確定のため機械で決められない"
    return None, f"対応表の行が size: {sorted(map(str, sizes))} だけで、量の区分を機械で決められない"


@check("K06-01", "K06-03", "K06-04", needs=[PATTERNS, PROOF],
       partial={"K06-01": "量の区分は決められない。size が any の行か、within と over の両方の行がある組だけを、対応表にあるとする",
                "K06-03": "expresses は、資料の型の定義(definitions/patterns.yaml)にあるものを使う。ない型は不合格とする"})
def k06_table(d, r):
    R1, R3, R4 = r.of("K06-01", PATTERNS), r.of("K06-03", PATTERNS), r.of("K06-04", PATTERNS)
    for sid, p in d.proof.items():
        rel, base = p.get("relation"), p.get("base") or "none"
        sizes = {t.get("size") for t in table_rows(d, rel, base)}
        covered = "any" in sizes or {"within", "over"} <= sizes
        why = "この組の行がない" if not sizes else "行が size: " + "、".join(sorted(map(str, sizes))) + " だけで、量の区分を機械で決められない"
        R1.judge(covered, sid, f"relation: {rel}、base: {base}、対応表の size: {sorted(map(str, sizes)) or 'なし'}", why)
        pattern, problem = decide_pattern(d, p)
        if not pattern:
            R3.ng(sid, f"relation: {rel}、base: {base}", "型を決められない。" + problem)
            continue
        pdef = d.pattern_defs.get(pattern)
        if not pdef:
            R3.ng(sid, f"pattern: {pattern}", "型の定義にない型である")
            continue
        holds = as_list(p.get("holds"))
        implies = [i for i in as_list(pdef.get("implies")) if i != "emphasized"]
        false_ = [i for i in implies if i not in holds]
        quote = f"pattern: {pattern}、implies: {implies}、holds: {holds}"
        if false_:
            R3.ng(sid, quote, "型の implies が holds に含まれない: " + "、".join(false_))
        elif holds and "expresses" not in pdef:
            R3.ng(sid, quote, "型の定義に expresses がなく、主な関係を表せるかを確かめられない")
        elif holds and holds[0] not in as_list(pdef.get("expresses")):
            R3.ng(sid, quote, f"holds の主な関係({holds[0]})が、型の expresses に含まれない")
        else:
            R3.ok(sid, quote)
        if {"grouped", "partition"} & set(as_list(pdef.get("implies"))):
            R4.judge(bool(text_of(p.get("axis")).strip()), sid, f"pattern: {pattern}、axis: {p.get('axis')}",
                     "まとまりや分割を伝える型なのに、立証の設計の axis が空である")


@check("K06-23", needs=[STYLE])
def k06_23(d, r):
    value = d.style.get("production")
    r.of("K06-23", STYLE).judge(value in PRODUCTIONS, "production", f"production: {value}",
                                f"スライドの作り方(production)が決まっていない。{'、'.join(PRODUCTIONS)} のどちらかを書く")


@check("K06-02", needs=[PATTERNS])
def k06_02(d, r):
    R = r.of("K06-02", PATTERNS)
    users = {}
    for t in d.table:
        if t.get("size") in ("any", "within"):
            users.setdefault((t.get("base", "none"), t.get("pattern")), set()).add(t.get("relation"))
    for (base, pattern), rels in users.items():
        R.judge(len(rels) < 2, pattern, f"base: {base}、relation: {sorted(map(str, rels))}", "主な型が、複数の主張の種類に使われている")


@check("K06-07", "K06-10", needs=[PATTERNS, STYLE])
def k06_style(d, r):
    R7, R10 = r.of("K06-07", STYLE), r.of("K06-10", SAMPLES)
    used = sorted({t.get("pattern") for t in d.table if t.get("pattern")})
    pos = d.style.get("point_position")
    sampled = {s.get("body", {}).get("type") for specs in d.load_dir(SAMPLES).values()
               for s in specs if isinstance(s.get("body"), dict)}
    for p in used:
        if not isinstance(pos, dict):
            R7.ng(p, "point_position", "資料の表現規約に point_position がない")
        else:
            v = pos.get(p, pos.get("default"))
            R7.judge(v in point_positions(), p, f"point_position: {v}", "要点の位置が、認める3つのいずれかでない")
        R10.judge(p in sampled, p, f"見本のある型: {sorted(map(str, sampled))}", "この型の見本が 06-samples/ にない")


@check("K04-34", needs=[STORY, CHAPTERS, SOURCES, BRIEF],
       partial="行の数は、描画の道具が同じフォントの字の幅で見積もる(tools/render.py の text_fit)。ブラウザで描いた行の数とは、境目で違うことがある。"
               "要点は、型が決まる前のため、題の直下の大きさで見る")
def k04_34_fit(d, r):
    """描く前に決まる行の数。題、要点、脚注(限定と出典)は、ストーリーラインと章構成で決まり、執筆では直せない。"""
    import render
    R = r.of("K04-34", STORY)
    for e in render.text_fit(d.root):
        bad = [f"{render.FIT_NAMES[k]}が{e[k]}行(上限{limit}行)" for k, limit in render.FIT_LIMITS.items() if e[k] > limit]
        R.judge(not bad, e["id"], "、".join(f"{render.FIT_NAMES[k]} {e[k]}行" for k in render.FIT_LIMITS),
                "、".join(bad) + "。限定を、要点の範囲に関わるものに絞るか、文を短くする")


def sample_slide(d):
    """目次と一緒に見せる見本と、そのスライド。(04-sample.yaml の中身, ストーリーラインのスライドか None)"""
    doc = d.load(SAMPLE) if d.exists(SAMPLE) else None
    doc = doc if isinstance(doc, dict) else {}
    return doc, next((s for s in d.story if s.get("id") == doc.get("slide")), None)


def sample_rev(d):
    """見本の中身の印。題、要点、中身の文のどれかが変わると変わる。"""
    doc, s = sample_slide(d)
    said = [doc.get("slide"), (s or {}).get("title"), story_point(d, s)[0] if s else None, doc.get("body")]
    return hashlib.sha1(json.dumps(said, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:8]


def writing_started(d):
    """執筆を始めた資料か。07-slides/ に、スライドのある原稿が1つでもあれば、始めている。"""
    return any(p.read_text(encoding="utf-8").strip() not in ("", "[]") for p in (d.root / SLIDES).glob("*.yaml"))


def sample_problems(d):
    """見本(04-sample.yaml)の、足りない所と誤り。"""
    if not d.exists(SAMPLE):
        return [f"{SAMPLE} がない。要になるスライドを1枚選び、見本の中身を書く"]
    doc, s = sample_slide(d)
    if not doc:
        return [f"{SAMPLE} を読めない"]
    ids, out = {x.get("id") for x in d.story}, []
    if s is None:
        out.append(f"slide: {doc.get('slide')} が、ストーリーラインにない")
    for key, what in (("novel", "読み手が初めて見る考え方か形(なければ「なし」)"), ("reason", "このスライドを選んだ理由")):
        if not text_of(doc.get(key)).strip():
            out.append(f"{key}: {what}がない")
    used = doc.get("used_in")
    if not isinstance(used, list):
        out.append("used_in: 同じ考え方か形を使うほかのスライドの並びがない(なければ [])")
    elif set(map(str, used)) - ids:
        out.append(f"used_in: {'、'.join(sorted(set(map(str, used)) - ids))} が、ストーリーラインにない")
    body = doc.get("body") if isinstance(doc.get("body"), dict) else {}
    rows = body.get("data") if isinstance(body.get("data"), list) else []
    if body.get("type") != "text" or not rows or not all(isinstance(x, dict) and text_of(x.get("text")).strip() for x in rows):
        out.append("body: type: text と、text を持つ data の並びがない")
    return out


def sample_unapproved(d):
    """執筆を始めてよいかを、見本の承認で見る。始められない理由を返す。始めてよければ None。
    見本がないまま執筆を始めている資料は、この決まりができる前の資料とみなし、止めない。"""
    if not d.exists(SAMPLE):
        return None if writing_started(d) else f"目次と一緒に見せる見本({SAMPLE})がない"
    ok = sample_slide(d)[0].get("approved")
    if not isinstance(ok, dict) or not ok.get("answer") or not (d.root / str(ok["answer"])).is_file():
        return "見本の承認がない。オーナーの答えを requests/A4-<番号>.md に残し、tools/sample.py --approve で記録する"
    if not writing_started(d) and str(ok.get("rev")) != sample_rev(d):
        return "承認の後に、見本の題、要点、中身のどれかが変わった。作り直してオーナーに見せる"
    return None


@check("K04-35", needs=[STORY, CHAPTERS],
       partial="選んだスライドが要になるかは見ない。見本がないときは判定せず、執筆の前に K07-54 が止める")
def k04_35_sample(d, r):
    if d.exists(SAMPLE):
        problems = sample_problems(d)
        r.of("K04-35", SAMPLE).judge(not problems, None, f"slide: {sample_slide(d)[0].get('slide')}", "。".join(problems))


@check("K07-54", needs=[STORY, CHAPTERS],
       partial="答えの記録があることを見る。答えが承認かどうかは読まない。執筆を始めた後の、題や要点の直しは見ない。"
               "執筆を始めている資料に見本がないときは、判定しない")
def k07_54_sample_approved(d, r):
    if d.exists(SAMPLE) or not writing_started(d):
        problem = sample_unapproved(d)
        r.of("K07-54", SAMPLE).judge(not problem, None, f"approved: {sample_slide(d)[0].get('approved')}", problem)


@check("K06-22", needs=[TERMS, STORY, PROOF],
       partial="語の使用は、題、要点、立証の設計の show で見る。登録した長い語の一部は、その語の使用としない。描いた後の初出は K08-06 で見る")
def k06_22(d, r):
    """定義より前の使用。書く前に、設計の成果物だけで見つける。"""
    R = r.of("K06-22", TERMS)
    order = {s.get("id"): i for i, s in enumerate(d.story)}
    words = [t["term"] for t in d.terms if isinstance(t.get("term"), str)]
    for t in d.terms:
        word, where = t.get("term"), t.get("defined_in")
        if not isinstance(word, str) or where not in order:
            continue
        longer = sorted((w for w in words if len(w) > len(word) and word in w), key=len, reverse=True)
        early = []
        for s in d.story[:order[where]]:
            texts = (("題", s.get("title")), ("要点", story_point(d, s)[0]), ("show", (d.proof.get(s.get("id")) or {}).get("show")))
            for label, text in texts:
                text = text_of(text)
                for w in longer:
                    text = text.replace(w, "\0")
                if word in text:
                    early.append(f"{s.get('id')} の{label}")
        R.judge(not early, t.get("id"), f"{word}: defined_in: {where}",
                "defined_in のスライドより前で使う: " + "、".join(early[:4]) + "。最初に使うスライドを defined_in にするか、その語を使わない")


@check("K06-18", needs=[TERMS])
def k06_18(d, r):
    R = r.of("K06-18", TERMS)
    for t in d.terms:
        if t.get("kind") == "noun":
            ok = bool(t.get("defined_in")) or bool(text_of(t.get("no_definition")).strip())
            R.judge(ok, t.get("id"), f"{t.get('term')}: defined_in: {t.get('defined_in')}、no_definition: {t.get('no_definition')}",
                    "defined_in も、定義が要らない理由(no_definition)もない")


def definition_problems(terms, banned):
    """語彙表の定義の問題を、(語のID, 理由)の一覧で返す。

    定義の文に現れる登録した語を、長い語から順に探して消す(「応答率の変化」の中の「応答率」は数えない)。
    自分の語が現れる定義、定義をたどると自分に戻る語の組(循環)、使わない語を含む定義を挙げる。
    """
    rows = [t for t in terms if isinstance(t.get("term"), str) and isinstance(t.get("definition"), str)]
    by_term = {t["term"]: str(t.get("id")) for t in rows}
    words = sorted(by_term, key=len, reverse=True)
    uses, out = {}, []
    for t in rows:
        tid, text, found = str(t.get("id")), t["definition"], []
        for w in words:
            if w in text:
                found.append(by_term[w])
                text = text.replace(w, "\0")
        for b in banned:
            if isinstance(b, str) and b and b in text:
                out.append((tid, f"定義に、使わない語「{b}」がある"))
        if tid in found:
            out.append((tid, "定義が、自分の語を使っている"))
        uses[tid] = [x for x in found if x != tid]
    reported = set()
    for start in uses:
        stack = [(start, [start])]
        while stack:
            node, path = stack.pop()
            for nxt in uses.get(node, []):
                if nxt == start:
                    key = frozenset(path)
                    if key not in reported:
                        reported.add(key)
                        out.append((start, "定義が循環している: " + " → ".join(path + [start])))
                elif nxt not in path and nxt > start:
                    stack.append((nxt, path + [nxt]))
    return out


@check("K06-21", needs=[TERMS],
       partial="定義の文に現れる登録した語を、長い語から順に探す(形態素解析をしない)。言い換えた語や、活用した語は見つけない")
def k06_21(d, r):
    R = r.of("K06-21", TERMS)
    banned = [b.get("term") for b in dicts(d.terms_doc.get("banned"))]
    problems = {}
    for tid, reason in definition_problems(d.terms, banned):
        problems.setdefault(tid, []).append(reason)
    for t in d.terms:
        if isinstance(t.get("definition"), str):
            tid = str(t.get("id"))
            R.judge(tid not in problems, tid, f"{t.get('term')}: {t['definition']}", "。".join(problems.get(tid, [])))


# ---------------------------------------------------------------- 工程7

FLAT_PATTERNS = {"plain-list", "statement", "big-number"}


def is_figure(d, ptype):
    """図や表を載せる型か。docs/patterns.md の区分で決める。画像の区分と、箇条書き、言い切り、大きな数字は含めない。"""
    group = d.pattern_defs.get(ptype, {}).get("group")
    if ptype in FLAT_PATTERNS or group == "画像":
        return False
    return True


def count_highlight(body):
    n = 0
    if isinstance(body, dict):
        for k, v in body.items():
            if k == "highlight" and v not in (None, [], ""):
                n += len(v) if isinstance(v, list) else 1
            else:
                n += count_highlight(v)
    elif isinstance(body, list):
        n += sum(count_highlight(v) for v in body)
    return n


def strings_in(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for v in x:
            yield from strings_in(v)
    elif isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from strings_in(v)


@check("K07-02", "K07-03", "K07-04", "K07-05", "K07-06", "K07-07", "K07-08", "K07-12", "K07-16", "K07-34", "K07-38",
       needs=[STORY, PROOF, PATTERNS, SOURCES],
       partial={"K07-03": "量の区分は決められない。区分によらず型が1つに決まる場合だけ照合し、決まらない場合は不合格とする",
                "K07-05": "sources がその事実を含み、中身(body)か説明(text)がその事実のIDを参照しているか、その事実の引用(verbatim の fact)を載せていることを見る。参照した文が事実を正しく述べているかは、検査セッションが見る",
                "K07-06": "中身(body)に書かれた、仕組みの定義のIDを全て拾って照合する",
                "K07-07": "図や表を載せる型は、型の定義の区分で決める。箇条書き、言い切り、大きな数字と、画像の区分の型は除く",
                "K07-34": "body.type が型の定義にあることを見る。立体のグラフは型の定義に置かない",
                "K07-38": "Issueの番号は issue に書くものとして見る(項目の名前は道具が決めた)"})
def k07_each(d, r):
    num = Numbers(d)
    model_all = set(d.model_ids("elements")) | set(d.model_ids("relations")) | set(d.model_ids("scenarios"))
    specs = d.slide_specs()
    if not specs:
        return
    for name, s in specs:
        R = {c: r.of(c, name) for c in ("K07-02", "K07-03", "K07-04", "K07-05", "K07-06", "K07-07", "K07-08",
                                        "K07-12", "K07-16", "K07-34", "K07-38")}
        sid = s.get("id")
        story, proof = d.story_by_id.get(sid), d.proof.get(sid)
        body = s.get("body") if isinstance(s.get("body"), dict) else {}
        ptype = body.get("type")
        if story is None:
            R["K07-02"].ng(sid, f"id: {sid}", "ストーリーラインにないスライドである")
        else:
            diff = [k for k in ("title", "point", "point_from", "role", "qualifiers", "provenance") if s.get(k) != story.get(k)]
            R["K07-02"].judge(not diff, sid, f"title: {s.get('title')}", "ストーリーラインと一致しない: " + "、".join(diff))
        if proof is None:
            R["K07-03"].ng(sid, f"body.type: {ptype}", "このスライドの立証の設計がない")
            R["K07-04"].ng(sid, f"sources: {s.get('sources')}", "このスライドの立証の設計がない")
        else:
            pattern, problem = decide_pattern(d, proof)
            if not pattern:
                R["K07-03"].ng(sid, f"body.type: {ptype}", "表現の対応表が定める型を決められない。" + problem)
            else:
                R["K07-03"].judge(ptype == pattern, sid, f"body.type: {ptype}、対応表の型: {pattern}", "表現の対応表が定める型と違う")
            extra = [x for x in as_list(s.get("sources")) if x not in as_list(proof.get("facts"))]
            R["K07-04"].judge(not extra, sid, f"sources: {s.get('sources')}", "立証設計の facts にない: " + "、".join(map(str, extra)))
            if proof.get("real") is True:
                elements, relations, scenarios = view_parts(d, proof.get("view"))
                allowed = elements | relations | scenarios
                used = sorted({x for x in strings_in(body) if x in model_all})
                bad = [x for x in used if x not in allowed]
                R["K07-06"].judge(not bad, sid, f"使う仕組みの定義のID: {used}", "立証設計の view にない: " + "、".join(bad))
        if story and story.get("contradiction"):
            fid = story["contradiction"]
            cited = [x for x in strings_in([s.get("body"), s.get("text")]) if x == fid or "{" + fid + "}" in x]
            cited += [v for _, v in verbatim_entries(s)       # その事実の引用を、中身か説明に載せている
                      if v.get("fact") == fid and str(v.get("path") or "").startswith(("body", "text"))]
            bad = ([f"sources が、結論を否定する事実 {fid} を含まない"] if fid not in as_list(s.get("sources")) else []) + \
                  ([f"中身(body)と説明(text)が、結論を否定する事実 {fid} を参照していない"] if not cited else [])
            R["K07-05"].judge(not bad, sid, f"sources: {s.get('sources')}、中身での参照: {len(cited)}か所", "。".join(bad))
        if ptype and is_figure(d, ptype):
            R["K07-07"].judge(body.get("highlight") not in (None, "", []), sid, f"body.type: {ptype}、highlight: {body.get('highlight')}",
                              "図や表を載せるスライドに、強調する要素(body.highlight)の指定がない")
        n = count_highlight(body)
        R["K07-08"].judge(n <= 1, sid, f"highlight の指定 {n}か所", "強調が1枚に2か所以上ある")
        if isinstance(s.get("point"), str):
            miss = num.missing(s["point"], num.of_facts(as_list(s.get("sources"))))
            R["K07-12"].judge(not miss, sid, s["point"], "sources の事実の値にない数値がある: " + "、".join(map(fmt_q, miss)))
        if "asset" in body:
            asset = d.facts.get(body.get("asset"))
            if not asset or asset.get("kind") != "image":
                R["K07-16"].ng(sid, f"asset: {body.get('asset')}", "画像の素材が素材台帳にない")
            else:
                regions = {x.get("id") for x in dicts(asset.get("regions"))}
                refs = as_list(body.get("crop")) + (list(body["captions"]) if isinstance(body.get("captions"), dict) else [])
                if isinstance(body.get("highlight"), str):
                    refs.append(body["highlight"])
                bad = [x for x in refs if x not in regions]
                R["K07-16"].judge(not bad, sid, f"参照する regions: {refs}", "画像の素材の regions にない: " + "、".join(map(str, bad)))
        R["K07-34"].judge(ptype in d.pattern_defs, sid, f"body.type: {ptype}", "型の定義にない型である")
        if s.get("status") == "blocked":
            R["K07-38"].judge(bool(text_of(s.get("issue")).strip()), sid, f"status: blocked、issue: {s.get('issue')}",
                              "保留のスライドに、Issueの番号(issue)がない")


TEXT_KEYS = {"label", "text"}      # 文だけの原稿の、中身の1件の項目
PLACE_RE = re.compile(r"[左右上下](?:側)?の(?:図|表(?!記|示|題|現)|枠|欄|例|列|段)|矢印|(?:図|表|枠)の[左右上下]")


@check("K07-48", needs=[STORY], partial="置き場所を指す語は、「右の図」「矢印」などの決まった形だけを見つける")
def k07_48(d, r):
    """文だけの原稿の、中身の書式。型も配置も決めない。"""
    known = d.all_ids()
    for name, s in d.slide_specs():
        body, bad = s.get("body") if isinstance(s.get("body"), dict) else {}, []
        rows = body.get("data")
        if body.get("type") != "text" or set(body) - {"type", "data"}:
            bad.append("body が {type: text, data: [...]} でない")
        if not isinstance(rows, list) or not rows:
            bad.append("data が、1件以上の並びでない")
        for i, x in enumerate(rows if isinstance(rows, list) else []):
            if not isinstance(x, dict) or not text_of(x.get("text")).strip() or set(x) - TEXT_KEYS:
                bad.append(f"data[{i}] が {{label, text}} の組でない(label は省いてよい)")
        shown = [(p, v) for p, v in body_strings(body, known) if isinstance(v, str)] + [("notes", text_of(s.get("notes")))]
        bad += [f"{p} の「{m.group()}」が、置き場所を指す" for p, v in shown for m in [PLACE_RE.search(v)] if m and not is_verbatim(s, p)]
        r.of("K07-48", name).judge(not bad, s.get("id"), f"type: {body.get('type')}、中身 {len(rows) if isinstance(rows, list) else 0}件", "。".join(bad))


def git_lines(root, *args):
    """git の出力を、NUL で区切った並びで返す。git がないか失敗したら、(None, 理由) を返す。"""
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    except OSError:
        return None, "git を実行できない"
    if out.returncode != 0:
        err = out.stderr.decode("utf-8", "replace").strip().splitlines()
        return None, err[-1] if err else "git が失敗した"
    return [x for x in out.stdout.decode("utf-8", "replace").split("\0") if x], None


def branch_allowed(chapter, deck_prefix):
    """章のブランチが変えてよいファイルの判定。パスはリポジトリの根から。
    変えてよいのは、その章のスライド仕様と、その章の執筆の作業(入力を限る作業)の写しと結果の置き場だけである。
    検査の記録と状態の記録は、執筆の作業の枝で変えられない(docs/rework.md の「検査と記録を守る」)。"""
    spec = f"{deck_prefix}{SLIDES}{chapter}.yaml"
    import build_skills
    handoffs = [build_skills.handoff_dir(t, chapter) + "/" for t in tasks().values()
                if t.get("role") == "writer" and t.get("restricted")]

    def allowed(path):
        if path == spec:
            return True, "章のスライド仕様"
        if any(path.startswith(h) for h in handoffs):
            return True, "執筆の作業の、写しと結果の置き場"
        return False, None
    return allowed


@check("K07-10")
def k07_10(d, r):
    """章のブランチの変更。--chapter を指定した実行だけで調べる。
    変更は、比べる元の版と HEAD の分岐点から、作業の場所までの差分(コミットしていない変更と、Gitが無視しない新しいファイルを含む)。"""
    chapter = d.chapter
    if not BRANCH_CHAPTER or chapter != BRANCH_CHAPTER:
        return      # 章を指定しない実行には、章のブランチがない。対象がない
    R = r.of("K07-10", f"{SLIDES}{chapter}.yaml")
    if not BASE_REF:
        R.ng(None, "--base の指定がない", "比べる元の版がない。--base に、章のブランチを分けた元のブランチを指定する")
        return
    top, why = git_lines(d.root, "rev-parse", "--show-toplevel")
    if top is None:
        R.ng(None, f"資料のディレクトリ {d.root}", f"Gitのリポジトリとして読めない: {why}")
        return
    top = Path(top[0].strip())
    try:
        prefix = Path(d.root).resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        R.ng(None, f"資料のディレクトリ {d.root}", "資料のディレクトリが、リポジトリの中にない")
        return
    prefix = "" if prefix == "." else prefix + "/"
    base, why = git_lines(top, "merge-base", BASE_REF, "HEAD")
    if base is None:
        R.ng(None, f"--base {BASE_REF}", f"比べる元の版と HEAD の分岐点が見つからない: {why}")
        return
    changed, why = git_lines(top, "diff", "--name-only", "-z", "--no-renames", base[0].strip(), "--")
    new, why2 = git_lines(top, "ls-files", "-z", "--others", "--exclude-standard")
    if changed is None or new is None:
        R.ng(None, f"--base {BASE_REF}", f"変更したファイルを読めない: {why or why2}")
        return
    allowed = branch_allowed(chapter, prefix)
    for path in sorted(set(changed) | set(new)):
        ok, kind = allowed(path)
        R.judge(ok, path, f"{BASE_REF} から変更: {path}" + (f"({kind})" if ok else ""),
                f"章 {chapter} のスライド仕様({prefix}{SLIDES}{chapter}.yaml)以外のファイルを変えている")


def slide_value(slide, path):
    """スライド仕様の、位置(body.data.rows[*][1] など)に当たる文を全て返す。"""
    known = set()
    vals = [(f, slide.get(f)) for f in ("title", "point", "text", "notes") if isinstance(slide.get(f), str)]
    vals += body_strings(slide.get("body"), known)
    rx = re.compile(re.escape(path).replace(r"\[\*\]", r"\[\d+\]") + r"(?:$|[.\[])")
    return [v for p, v in vals if rx.match(p)]


@check("K07-43", needs=[SOURCES])
def k07_43(d, r):
    for name, s in d.slide_specs():
        R = r.of("K07-43", name)
        sid = s.get("id")
        for i, v in enumerate(as_list(s.get("verbatim"))):
            where = f"{sid} verbatim[{i}]"
            if not isinstance(v, dict):
                R.ng(where, str(v), "verbatim の1件が、path と kind を持つ形でない")
                continue
            path, kind = v.get("path"), v.get("kind")
            values = slide_value(s, path) if isinstance(path, str) else []
            if not values:
                R.ng(where, f"path: {path}", "path に当たる文がスライド仕様にない")
                continue
            if kind == "example":
                R.ok(where, f"例文: {short(values[0], 40)}")
            elif kind == "quote":
                fid = v.get("fact")
                fact = d.facts.get(fid)
                if fid not in as_list(s.get("sources")) or not fact:
                    R.ng(where, f"fact: {fid}", "引用の fact が、このスライドの sources の事実でない")
                    continue
                miss = [x for x in values if not quote_found(x, text_of(fact.get("quote")))]
                R.judge(not miss, where, f"{fid}: {short(values[0], 40)}",
                        f"引用の文が、事実 {fid} の quote にない(省略の印「…」で区切った断片ごとに、空白を除いて照合した): " + "、".join(short(x, 30) for x in miss))
            else:
                R.ng(where, f"kind: {kind}", "kind が quote(引用)でも example(例文)でもない")


def ordered_specs(d):
    """スライド仕様を、ストーリーラインの順に (ファイル名, スライド仕様, ストーリーラインの1件) で返す。"""
    specs = {s.get("id"): (name, s) for name, s in d.slide_specs()}
    return [(specs[x.get("id")][0], specs[x.get("id")][1], x) for x in d.story if x.get("id") in specs]


def spec_strings(slide, with_verbatim=False):
    """スライド仕様の、読み手が目にする文(題、要点、説明、ノート、中身)を (位置, 文) で返す。"""
    out = [(f, slide[f]) for f in ("title", "point", "text", "notes") if isinstance(slide.get(f), str)]
    out += body_strings(slide.get("body"), set())
    return out if with_verbatim else [(p, v) for p, v in out if not is_verbatim(slide, p)]


# 「最後のスライド」は、並びの中の位置でなく、資料の最後の1枚を指すため当てない
RELATIVE_RE = re.compile(r"(?<!最)(?:次|前|後|先|上|下|以下|以上)の(?:章|節|スライド|ページ)|前章|次章|後述|前述|後掲|前掲")
ABBREV_RE = re.compile(r"以下[、,]?[「『]([^」』]{1,20})[」』](?:という|とする|と呼ぶ)")


@check("K07-44", "K07-45", "K07-46", needs=[STORY],
       partial={"K07-46": "同じ節で続く2枚が同じ型で、列の数が同じ、かつ半分以上の列の名前が同じ表を、同じ形の表とみなす。それ以外の表どうしは比べない"})
def k07_mentions(d, r):
    order = ordered_specs(d)
    # K07-44 位置で指す言及
    for name, s, _ in order:
        R = r.of("K07-44", name)
        hits = [f"{p}: {m.group(0)}" for p, v in spec_strings(s) if p != "notes"    # ノートは話し手の合図(「次のスライドで」)に使うため見ない
                for m in RELATIVE_RE.finditer(strip_refs(v))]
        R.judge(not hits, s.get("id"), "、".join(hits) or "位置で指す言及なし",
                "別の章やスライドを、位置(「次の章」「前のスライド」など)で指している。スライドのID({ch3-s1})で指す: " + "、".join(hits))
    # K07-45 定義した略語を、後で使っているか
    flat = [(name, s, p, v) for name, s, _ in order for p, v in spec_strings(s, with_verbatim=True)]
    for i, (name, s, p, v) in enumerate(flat):
        if is_verbatim(s, p):
            continue        # 引用と例文の中の「以下「〇〇」という。」は、この資料の略語の定義ではない
        sid = s.get("id")
        for m in ABBREV_RE.finditer(v):
            ab = m.group(1)
            later = v[m.end():].count(ab) + sum(x[3].count(ab) for x in flat[i + 1:])
            r.of("K07-45", name).judge(later > 0, f"{sid} {p}", short(v, 50),
                                         f"略語「{ab}」を定義したが、後で使っていない。略語を定義せずに元の語を書く")
    # K07-46 同じ形の表の列の名前
    def cols(s):
        body = s.get("body") if isinstance(s.get("body"), dict) else {}
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        c = data.get("columns")
        if not isinstance(c, list):
            return None
        return [x.get("name") if isinstance(x, dict) else x for x in c]
    for (n1, a, sa), (n2, b, sb) in zip(order, order[1:]):
        ca, cb = cols(a), cols(b)
        same_place = sa.get("section") == sb.get("section") and sa.get("section")
        same_type = (a.get("body") or {}).get("type") == (b.get("body") or {}).get("type")
        if not (ca and cb and same_place and same_type and len(ca) == len(cb)):
            continue
        same = sum(x == y for x, y in zip(ca, cb))
        if same * 2 < len(ca):
            continue
        diff = [f"{i}: {x} / {y}" for i, (x, y) in enumerate(zip(ca, cb)) if x != y]
        r.of("K07-46", n2).judge(not diff, f"{a.get('id')} と {b.get('id')}", "列: " + "、".join(map(str, cb)),
                                 "同じ形の表なのに、列の名前が違う(列の番号: 前のスライド / このスライド): " + "、".join(diff))


def answers_of(d, name):
    """独立に書いた答え(work/answers/)。ファイルがなければ None。"""
    path = d.root / name
    if not path.is_file():
        return None
    return dicts(load_yaml(path.read_text(encoding="utf-8")))


def owns_answers(d, task):
    """答えを比べる作業そのもの(--task)か、検査のID(--id)を指定して実行したか。
    工程全体(--stage)の実行では、答えがまだないことを不合格にしない。"""
    return getattr(d, "task", None) in (task, None) and getattr(d, "stage_run", False) is False


def answer_target(t):
    """答えの target。画像のファイル名の通し番号(01-ap-s1)は外す。"""
    return re.sub(r"^\d+-", "", str(t or ""))


@check("K06-12", needs=[SAMPLES],
       partial="関係の読み取りは検査セッションが行う(read-relations-from-sample)。機械は、答えの relations と型の implies の集合の差を取る。見本が強調する要素(body.highlight)を持つときは、読み取りの emphasized を差に数えない(強調はスライド仕様の指定で付くもので、型の含意ではない)。答えがまだない間は、工程全体(--stage)の実行では判定しない")
def k06_12(d, r):
    R = r.of("K06-12", READ_RELATIONS)
    answers = answers_of(d, READ_RELATIONS)
    if answers is None:
        if not owns_answers(d, "compare-sample-relations"):
            return R.ok(None, "答えがまだない。この段では判定せず、作業 compare-sample-relations で判定する")
        return R.ng(None, READ_RELATIONS, "見本の画像から読み取った関係の答えがない。先に read-relations-from-sample を行う")
    samples = {x.get("id"): x for specs in d.load_dir(SAMPLES).values() for x in dicts(specs)}
    vocab = implications_vocab()
    for a in answers:
        sid = answer_target(a.get("target"))
        spec = samples.get(sid)
        if not spec:
            R.ng(sid, f"target: {a.get('target')}", "06-samples/ に、この ID の見本がない")
            continue
        ptype = (spec.get("body") or {}).get("type")
        pdef = d.pattern_defs.get(ptype)
        read = as_list(a.get("relations"))
        unknown = [x for x in read if x not in vocab]
        if pdef is None or not isinstance(a.get("relations"), list) or unknown:
            why = "型の定義にない型である" if pdef is None else \
                "答えに relations(含意の語彙の識別子の並び)がない" if not isinstance(a.get("relations"), list) else \
                "relations に含意の語彙にない語がある: " + "、".join(map(str, unknown))
            R.ng(sid, f"pattern: {ptype}、relations: {a.get('relations')}", why)
            continue
        implies = as_list(pdef.get("implies"))
        from_highlight = {"emphasized"} if count_highlight(spec.get("body") or {}) else set()
        only_read = sorted(set(read) - set(implies) - from_highlight)
        only_def = sorted(set(implies) - set(read))
        why = "。".join(([f"読み取りにだけある関係: {'、'.join(only_read)}"] if only_read else []) +
                       ([f"implies にだけある関係: {'、'.join(only_def)}"] if only_def else []))
        R.judge(not why, f"{sid}:{ptype}", f"implies: {implies}、読み取り: {read}", why)


# 否定と限定の語。「だけでなく」「ではなく」「でない」の「な」と、後に「ない」の続かない「しか」(「見出しか」)は数えない
NEGATION_RE = re.compile(r"(?<!で)(?<!だけで)ない|(?<!だけで)(?<!では)なく|ず[、。]|ません|しか(?=[^、。]{0,15}ない)")
SUBJECT_RE = re.compile(r"^([^、。]{1,8}?)は")
COUNT_UNITS = {"つ", "点"}
RESTORE_EXTRA_TERMS = 1    # 復元が足してよい語彙表の語の数


@check("K05-16", needs=[STORY, CHAPTERS, TERMS],
       partial="要点の復元(restore-point-from-proof)は検査セッションが書く。機械は、次の全てを満たす組を一致とし、残りを、検査セッションが比べる組として挙げる。"
               "元の要点の語彙表の語(文頭8字以内の「〜は」の主語の語を除く)が全て復元にある。復元が足した語彙表の語は1語まで。"
               "復元の数値が、元の要点、立証の設計、根拠の事実のどれかにある(9以下の「つ」「点」の数え上げは問わない)。否定と限定の語(ない、ず、しか)が同じ。"
               "順序、範囲、主張の向きの食い違いは見ない。答えがまだない間は、工程全体(--stage)の実行では判定しない")
def k05_16(d, r):
    R = r.of("K05-16", RESTORED_POINTS)
    answers = answers_of(d, RESTORED_POINTS)
    if answers is None:
        if not owns_answers(d, "narrow-restored-points"):
            return R.ok(None, "答えがまだない。この段では判定せず、作業 narrow-restored-points で判定する")
        return R.ng(None, RESTORED_POINTS, "復元した要点の答えがない。先に restore-point-from-proof を行う")
    words = sorted({t["term"] for t in d.terms if isinstance(t.get("term"), str)}, key=len, reverse=True)
    num = Numbers(d)
    proof = d.proof if d.exists(PROOF) else {}
    left = 0
    for a in answers:
        sid = answer_target(a.get("target"))
        story = d.story_by_id.get(sid)
        if not story:
            R.ng(sid, f"target: {a.get('target')}", "ストーリーラインに、この ID のスライドがない")
            continue
        point, _ = story_point(d, story)
        ans = text_of(a.get("answer"))
        if point is None:
            continue
        p_text, a_text = strip_refs(point), strip_refs(ans)
        tp, ta = terms_in(p_text, words), terms_in(a_text, words)
        m = SUBJECT_RE.match(p_text)
        need = {t for t in tp if not (m and t in m.group(1))}
        pr = proof.get(sid) or {}
        allowed = {(v, u) for v, u, _ in num.of_text(p_text)}
        allowed |= num.of_facts(set(as_list(story.get("evidence"))) | set(as_list(pr.get("facts"))))
        allowed |= {(v, u) for _, x in spec_strings(pr) for v, u, _ in num.of_text(strip_refs(x))} if pr else set()
        extra_nums = {(v, u) for v, u, _ in num.of_text(a_text)
                      if (v, u) not in allowed and not (u in COUNT_UNITS and v <= 9)}
        missing, added = sorted(need - ta), sorted(ta - tp)
        neg_p, neg_a = set(NEGATION_RE.findall(p_text)), set(NEGATION_RE.findall(a_text))
        diff = "、".join(filter(None, [
            f"元の語がない: {missing}" if missing else "",
            f"足した語が{len(added)}語: {added}" if len(added) > RESTORE_EXTRA_TERMS else "",
            f"元にも設計にもない数値がある: {sorted(extra_nums)}" if extra_nums else "",
            "否定や限定の語が違う" if neg_p != neg_a else ""]))
        if not diff:
            R.ok(sid, f"機械が一致とした: 元「{short(point, 40)}」/ 復元「{short(ans, 40)}」")
        else:
            left += 1
            R.ok(f"{sid} 検査セッションが比べる", f"{diff}。元「{point}」/ 復元「{ans}」")
    R.ok(None, f"検査セッションが比べる組は{left}組")


# ---------------------------------------------------------------- 依頼者との約束(docs/organization.md の「依頼者との約束」)

def promises(d):
    doc = d.load(PROMISES) if d.exists(PROMISES) else None
    return dicts(doc.get("promises")) if isinstance(doc, dict) else []


@check("KX-24", partial="果たす先が実在することだけを見る。中身が約束どおりかは、検査セッションが見る")
def kx_24(d, r):
    R = r.of("KX-24", PROMISES)
    items = promises(d)
    if not items:
        return R.ok(None, "約束の一覧がないか、約束がない")
    now = getattr(d, "stage", None)
    known = d.all_ids()
    specs = {s.get("id") for _, s in d.slide_specs(chapter=None)} if (d.root / SLIDES).is_dir() else set()
    for p in items:
        pid, due = p.get("id"), p.get("due")
        if p.get("withdrawn"):
            R.ok(pid, f"取り下げた: {short(p.get('withdrawn'), 40)}")
            continue
        if not isinstance(due, int):
            R.ng(pid, f"due: {due}", "期限の工程(due)が数でない")
            continue
        if now is not None and due > now:
            R.ok(pid, f"期限は工程{due}。この工程({now})では見ない")
            continue
        targets = as_list(p.get("fulfilled_by"))
        missing = [t for t in targets if t not in known]
        unwritten = [t for t in targets if t in d.story_by_id and due >= 7 and t not in specs]
        bad = (["果たす先(fulfilled_by)がない"] if not targets else []) + \
              ([f"果たす先が資料にない: {'、'.join(map(str, missing))}"] if missing else []) + \
              ([f"果たすスライドの仕様がない: {'、'.join(unwritten)}"] if unwritten else [])
        R.judge(not bad, pid, f"{short(p.get('what'), 40)}、due: {due}、fulfilled_by: {targets}", "。".join(bad))


def promise_live(items):
    return [p for p in items if not p.get("withdrawn")]


def promise_due_now(d, p):
    """期限の工程に達した約束か。工程の指定がない検査(全体)では、達したとみなす。"""
    now = getattr(d, "stage", None)
    due = p.get("due")
    return isinstance(due, int) and (now is None or due <= now)


@check("KX-25")
def kx_25(d, r):
    """約束の言葉: said は、from の記録にある依頼者の言葉をそのまま写す。what を書き換えても、約束の範囲は said で残る。"""
    R = r.of("KX-25", PROMISES)
    items = promise_live(promises(d))
    if not items:
        return R.ok(None, "約束の一覧がないか、約束がない")
    for p in items:
        pid, said = p.get("id"), p.get("said")
        if not isinstance(said, str) or not said.strip():
            R.ng(pid, f"said: {said}", "依頼者の言葉(said)がない")
            continue
        files = [str(f) for f in as_list(p.get("from"))]
        texts = []
        for f in files:
            path = d.root / f
            if path.is_file():
                texts.append(quote_norm(path.read_text(encoding="utf-8")))
        found = any(quote_norm(said) in x for x in texts)
        R.judge(found, pid, f"said: {short(said, 40)}、from: {files}",
                "said が、from の記録に見つからない" if texts else f"from の記録がない: {'、'.join(files) or 'なし'}")


HIDDEN_KEYS = {"not_copied", "summary_not_copied", "reason", "class", "verified", "confirmation", "stance", "answers", "kind"}


def shown_strings(x):
    """読み手に見せうる文字。写さない限定の理由や分類のような、作業の項目と、項目の名前は読まない。"""
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for v in x:
            yield from shown_strings(v)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in HIDDEN_KEYS:
                yield from shown_strings(v)


def promise_target_text(d, tid, shown=False):
    """果たす先の文字。スライドはストーリーラインの題と要点、立証の設計、スライド仕様の全ての文字。事実と語彙表の語も読む。
    shown なら、読み手に見せうる文字だけを読む(載せない約束の照合)。事実は文(statement)と出典(source)、
    節とスライドは、写さない限定の理由(not_copied)のような作業の項目を除く。"""
    walk = shown_strings if shown else strings_in
    parts = []
    s = d.story_by_id.get(tid)
    if s:
        parts += [s.get("title"), story_point(d, s)[0]] + (list(shown_strings(s.get("qualifiers"))) if shown else [])
        parts += list(walk(d.proof.get(tid) or {}))
        if (d.root / SLIDES).is_dir():
            for _, spec in d.slide_specs(chapter=None):
                if spec.get("id") == tid:
                    parts += list(walk(spec))
    f = d.facts.get(tid)
    if isinstance(f, dict):
        parts += [f.get("statement"), text_of(f.get("source"))] if shown else [f.get("statement"), f.get("quote")]
    parts += [t.get("term") for t in d.terms if t.get("id") == tid]
    sec = d.sections.get(tid) if isinstance(getattr(d, "sections", None), dict) else None
    if sec:
        parts += list(walk(sec[1] if isinstance(sec, tuple) else sec))
    return quote_norm(" ".join(x for x in parts if isinstance(x, str)))


def promise_look_for(p):
    """look_for を {果たす先: 語の並び} にする。並びなら、全ての果たす先に全ての語を求める。形が違えば None。"""
    targets = [str(x) for x in as_list(p.get("fulfilled_by"))]
    words = p.get("look_for")
    if isinstance(words, list):
        return {t: [str(w) for w in words] for t in targets}
    if isinstance(words, dict) and all(isinstance(v, list) for v in words.values()):
        return {str(k): [str(w) for w in v] for k, v in words.items()}
    return None


@check("KX-26")
def kx_26(d, r):
    """約束の中身: 期限の工程で、look_for の語が、果たす先の全てにある。
    果たす先ごとに語が違う約束は、look_for を {果たす先: [語]} で書く。"""
    R = r.of("KX-26", PROMISES)
    items = promise_live(promises(d))
    if not items:
        return R.ok(None, "約束の一覧がないか、約束がない")
    for p in items:
        pid, words = p.get("id"), p.get("look_for")
        want = promise_look_for(p)
        if want is None:
            R.ng(pid, f"look_for: {words}", "中身を確かめる語(look_for)がないか、語の並びでも {果たす先: [語]} でもない")
            continue
        if not (any(want.values()) or (isinstance(words, list) and words)):   # 果たす先がまだない約束の語の並びは空ではない
            ok = bool(text_of(p.get("look_for_none")).strip()) or bool(as_list(p.get("must_not")))
            R.judge(ok, pid, f"look_for: []、look_for_none: {short(text_of(p.get('look_for_none')), 40)}",
                    "look_for が空なのに、載せない語(must_not)も、機械で確かめられない理由(look_for_none)もない")
            continue
        targets = [str(x) for x in as_list(p.get("fulfilled_by"))]
        if isinstance(words, dict):
            extra, bare = sorted(set(want) - set(targets)), [t for t in targets if not want.get(t)]
            if extra or bare:
                R.ng(pid, f"look_for: {words}、fulfilled_by: {targets}", "。".join(filter(None, [
                    f"果たす先にない ID に語を書いた: {'、'.join(extra)}" if extra else "",
                    f"語を書いていない果たす先がある: {'、'.join(bare)}" if bare else ""])))
                continue
        if not promise_due_now(d, p):
            R.ok(pid, f"期限は工程{p.get('due')}。この工程では見ない")
            continue
        lost = [f"{t} に {'、'.join(w for w in ws if quote_norm(w) not in promise_target_text(d, t))}"
                for t, ws in want.items() if any(quote_norm(w) not in promise_target_text(d, t) for w in ws)]
        R.judge(not lost, pid, f"look_for: {words}、fulfilled_by: {targets}",
                "果たす先に、約束の語がない: " + "。".join(lost))


def deck_text_ids(d):
    """資料全体を読むときの ID: 節、スライド、事実、語彙表の語。"""
    return list(d.sections) + list(d.story_by_id) + list(d.facts) + [t.get("id") for t in d.terms if t.get("id")]


@check("KX-29")
def kx_29(d, r):
    """載せない約束: 期限の工程で、must_not の語が、果たす先(must_not_in: deck なら資料全体)のどこにもない。"""
    R = r.of("KX-29", PROMISES)
    items = [p for p in promise_live(promises(d)) if "must_not" in p]
    if not items:
        return R.ok(None, "載せない約束がない")
    for p in items:
        pid, words, scope = p.get("id"), p.get("must_not"), p.get("must_not_in", "targets")
        if not isinstance(words, list) or not words or scope not in ("targets", "deck"):
            R.ng(pid, f"must_not: {words}、must_not_in: {scope}",
                 "載せない語(must_not)が語の並びでないか空である。または must_not_in が targets、deck のどちらでもない")
            continue
        if not promise_due_now(d, p):
            R.ok(pid, f"期限は工程{p.get('due')}。この工程では見ない")
            continue
        ids = deck_text_ids(d) if scope == "deck" else [str(x) for x in as_list(p.get("fulfilled_by"))]
        hits = []
        for i in ids:
            text = promise_target_text(d, i, shown=True)
            found = [str(w) for w in words if quote_norm(str(w)) in text]
            if found:
                hits.append(f"{i} に {'、'.join(found)}")
        R.judge(not hits, pid, f"must_not: {words}、must_not_in: {scope}", "載せないと約束した語がある: " + "。".join(hits))


WORDING_ASK_RE = re.compile(r"そろえ|揃え|統一し|言い方|言い換え|呼び分け|呼び方|別の言葉")


@check("KX-33", partial="言い方の求めかは、依頼者の言葉(said)の印(そろえ、言い方、呼び分けなど)で見る。印のない言い方の求めは見つけない")
def kx_33(d, r):
    """言い方の求め: 直した所だけで終わらせず、資料の全体に当てる。やめる言い方を機械が全ての章で探せるようにする。"""
    R = r.of("KX-33", PROMISES)
    asks = [p for p in promise_live(promises(d)) if WORDING_ASK_RE.search(text_of(p.get("said")))]
    if not asks:
        return R.ok(None, "言い方の求めがない")
    for p in asks:
        words, why = as_list(p.get("must_not")), text_of(p.get("must_not_none")).strip()
        R.judge(bool(why) or bool(words) and p.get("must_not_in") == "deck", p.get("id"),
                f"must_not: {words}、must_not_in: {p.get('must_not_in', 'targets')}" + (f"、must_not_none: {short(why, 30)}" if why else ""),
                "言い方の求めなのに、やめる言い方(must_not)を資料の全体(must_not_in: deck)で探す形になっていない。"
                "機械で探せなければ、must_not_none に理由を書く")


ANSWER_RE = re.compile(r"^A\d+-\d+\.md$")


@check("KX-31")
def kx_31(d, r):
    """依頼者の答えの行き先: requests/ の答えの記録(A<工程>-<番号>.md)の全てを、約束の from か、
    約束の一覧の not_promised(約束にしない答えと、その理由)のどちらかに書く。"""
    R = r.of("KX-31", PROMISES)
    folder = d.root / "requests"
    answers = sorted(f"requests/{p.name}" for p in folder.iterdir() if ANSWER_RE.match(p.name)) if folder.is_dir() else []
    if not answers:
        return R.ok(None, "依頼者の答えの記録(requests/A*.md)がない")
    doc = d.load(PROMISES) if d.exists(PROMISES) else None
    cited = {str(f) for p in promises(d) for f in as_list(p.get("from"))}
    skipped = {}
    for x in dicts(doc.get("not_promised")) if isinstance(doc, dict) else []:
        skipped[str(x.get("answer"))] = text_of(x.get("reason")).strip()
    for a in answers:
        if a in cited:
            R.ok(a, "約束の from にある")
        elif a in skipped:
            R.judge(bool(skipped[a]), a, f"not_promised: {short(skipped[a], 40)}", "約束にしない答えに、理由(reason)がない")
        else:
            R.ng(a, a, "この答えが、どの約束の from にも、not_promised にもない。資料に何かを入れると約束した答えなら約束に載せ、"
                       "そうでなければ not_promised に理由を書く")
    for a in sorted(set(skipped) - set(answers)):
        R.ng(a, f"not_promised: {a}", "not_promised に書いた答えの記録が、requests/ にない")


def promise_history(root):
    """約束の一覧の、コミットした版の古い順の並び [(版, {ID: 約束})]。Git がなければ (None, 理由)。"""
    commits, why = git_lines(root, "log", "--reverse", "--format=%h", "-z", "--", PROMISES)
    if commits is None:
        return None, why
    out = []
    for h in [c.strip() for c in commits if c.strip()]:
        try:
            raw = subprocess.run(["git", "-C", str(root), "show", f"{h}:./{PROMISES}"], capture_output=True)
        except OSError:
            return None, "git を実行できない"
        if raw.returncode != 0:
            continue    # その版では消えていた
        try:
            doc = load_yaml(raw.stdout.decode("utf-8", "replace"))
        except yaml.YAMLError:
            continue
        items = dicts(doc.get("promises")) if isinstance(doc, dict) else []
        out.append((h, {p.get("id"): p for p in items if p.get("id")}))
    return out, None


def decision_ids(d):
    path = d.root / "decisions.md"
    if not path.is_file():
        return set()
    return set(re.findall(r"^#+\s*(D\d+)", path.read_text(encoding="utf-8"), re.M))


@check("KX-30")
def kx_30(d, r):
    """約束の期限と取り下げ: コミットした版で一度載せた約束を、一覧から消さない。
    期限(due)を最初に載せたときより後ろへずらしたら、due_moved に、ずらした先の工程と記録(依頼者とのやり取りか decisions.md の判断)を書く。"""
    R = r.of("KX-30", PROMISES)
    history, why = promise_history(d.root)
    if history is None:
        return R.ok(None, f"約束の一覧の履歴を読めない({why})。この検査は Git のリポジトリの中で判定する")
    if not history:
        return R.ok(None, "約束の一覧をまだコミットしていない")
    now = {p.get("id"): p for p in promises(d) if p.get("id")}
    first, seen_at = {}, {}
    for h, items in history:
        for pid, p in items.items():
            if pid not in first:
                first[pid], seen_at[pid] = p.get("due"), h
    decisions = decision_ids(d)
    for pid in sorted(first):
        p = now.get(pid)
        if p is None:
            R.ng(pid, f"{seen_at[pid]} の版にあった", "一覧から消えた。取り下げるなら、消さずに、ユーザーに確かめたうえで withdrawn に理由を書く")
            continue
        due, was = p.get("due"), first[pid]
        if p.get("withdrawn") or not isinstance(due, int) or not isinstance(was, int) or due <= was:
            R.ok(pid, f"due: {due}(最初の版 {seen_at[pid]} では {was})")
            continue
        moves = [m for m in dicts(p.get("due_moved"))]
        bad, at = [], was
        for m in moves:
            to, rec = m.get("to"), str(m.get("record") or "")
            if not isinstance(to, int) or to <= at:
                bad.append(f"due_moved の to が、前の期限({at})より後ろの工程の数でない: {to}")
                break
            if not ((rec.startswith("requests/") and (d.root / rec).is_file()) or rec in decisions):
                bad.append(f"due_moved の記録が、requests/ のファイルにも decisions.md の判断にもない: {rec or 'なし'}")
            at = to
        if not bad and at != due:
            bad.append(f"期限を工程{was}から{due}にずらしたが、due_moved でたどれるのは工程{at}まで")
        R.judge(not bad, pid, f"due: {due}(最初の版 {seen_at[pid]} では {was})、due_moved: {moves}", "。".join(bad))


@check("KX-27")
def kx_27(d, r):
    """約束の位置: position(first、last)を持つ約束どうしがぶつからない。期限の工程で、果たす先のスライドが本編のその位置にある。"""
    R = r.of("KX-27", PROMISES)
    items = [p for p in promise_live(promises(d)) if p.get("position")]
    if not items:
        return R.ok(None, "位置を約束したものがない")
    by_pos = {}
    for p in items:
        by_pos.setdefault(str(p.get("position")), []).append(p.get("id"))
    chapters = [c.get("id") for c in d.chapters]
    main = [s.get("id") for s in d.story if s.get("chapter") in chapters]
    for p in items:
        pid, pos = p.get("id"), str(p.get("position"))
        bad = []
        if pos not in ("first", "last"):
            bad.append(f"position が first、last のどちらでもない: {pos}")
        clash = [x for x in by_pos.get(pos, []) if x != pid]
        if clash:
            bad.append(f"同じ位置({pos})を約束したものがある: {'、'.join(map(str, clash))}")
        if not bad and promise_due_now(d, p) and main:
            at = main[0] if pos == "first" else main[-1]
            slides = [x for x in as_list(p.get("fulfilled_by")) if x in d.story_by_id]
            if slides and at not in slides:
                bad.append(f"本編の{'最初' if pos == 'first' else '最後'}のスライドは {at} で、果たす先 {'、'.join(slides)} でない")
        R.judge(not bad, pid, f"position: {pos}、fulfilled_by: {as_list(p.get('fulfilled_by'))}", "。".join(bad))


# ---------------------------------------------------------------- 分類の照合(docs/terms.md の「分類」)
# 語彙表の excludes(互いに排他の分類)と members(分類が列挙する要素)、素材台帳の事実の class を使う。

def class_index(d):
    """(語彙表のID -> 語, 排他の分類 {ID: ID の集合}(対称), 要素の持ち主 {要素のID: 分類のIDの集合})。"""
    by = {t["id"]: t["term"] for t in d.terms if t.get("id") and isinstance(t.get("term"), str)}
    ex = {k: set() for k in by}
    owners = {}
    for t in d.terms:
        k = t.get("id")
        if k not in by:
            continue
        for o in as_list(t.get("excludes")):
            if o in by and o != k:
                ex[k].add(o)
                ex[o].add(k)
        for m in as_list(t.get("members")):
            owners.setdefault(m, set()).add(k)
    return by, ex, owners


def classes_named(text, by, ex):
    """文が名指す分類。排他の相手も同じ文に出る分類(「決まりと選べる点を分ける」など、両方を並べる文)は除く。"""
    named = {k for k in by if ex.get(k) and by[k] in (text or "")}
    return {k for k in named if not (ex[k] & named)}


def fact_classes(d, fid):
    f = d.facts.get(fid) or {}
    return set(as_list(f.get("class")))


def class_clash(d, idx, text, fids):
    """見出しの文が名指す分類と、事実の分類が排他になる組。「F008 は 選べる点(見出しは 決まり)」の形の一覧。
    見出しが分類を名指すのに、class の項目を持たない事実も挙げる。"""
    by, ex, _ = idx
    heads = classes_named(text, by, ex)
    out = []
    for f in fids:
        fact = d.facts.get(f)
        if heads and isinstance(fact, dict) and "class" not in fact:
            # 分類を書き漏らした事実は照合から漏れる。分類に入らない事実は class: [] と書く(terms.md の「分類」)
            out.append(f"{f} に class がない(見出しは「{'」「'.join(by[h] for h in sorted(heads))}」。分類に入らないなら class: [] と書く)")
            continue
        for c in sorted(fact_classes(d, f)):
            hit = sorted(h for h in heads if c in ex.get(h, set()))
            if hit:
                out.append(f"{f} は「{by.get(c, c)}」(見出しは「{'」「'.join(by[h] for h in hit)}」)")
    return out


def has_classes(d):
    return any(t.get("excludes") for t in d.terms)


@check("K02-27", needs=[SOURCES, TERMS])
def k02_27(d, r):
    R = r.of("K02-27", SOURCES)
    if not has_classes(d):
        return R.ok(None, "語彙表に excludes がない")
    by, ex, _ = class_index(d)
    for fid in d.facts:
        cs = sorted(fact_classes(d, fid))
        bad = [f"「{by.get(a, a)}」と「{by.get(b, b)}」" for i, a in enumerate(cs) for b in cs[i + 1:] if b in ex.get(a, set())]
        R.judge(not bad, fid, f"class: {cs}", "互いに排他の分類が並んでいる: " + "、".join(bad))


# ---------------------------------------------------------------- 理由の固定(docs/stages/02-claims.md の「理由」)
# 主張の骨子の why: [{about: [語彙表のID], text: 理由の文, evidence: [事実のID]}]。理由の言い方を工程2で1つに決め、後の工程は写す。
REASON_RE = re.compile(r"ため|ので|からである|から、|理由|防ぐ|防ぎ|防止")


def claim_whys(d):
    doc = d.claims_doc if isinstance(getattr(d, "claims_doc", None), dict) else {}
    return dicts(doc.get("why"))


def why_about_words(d, w):
    by = {t.get("id"): t.get("term") for t in d.terms if isinstance(t.get("term"), str)}
    return [by[i] for i in map(str, as_list(w.get("about"))) if i in by]


@check("K02-28", needs=[CLAIMS])
def k02_28(d, r):
    """理由の書式: why の1件ずつが、理由の対象(about、語彙表の語)、理由の文(text)、根拠の事実(evidence)を持つ。
    text は要約の文(summary)に文字列のまま含む。"""
    R = r.of("K02-28", CLAIMS)
    whys = claim_whys(d)
    if not whys:
        return R.ok(None, "理由(why)を書いていない")
    summary = quote_norm(text_of(d.claims_doc.get("summary")))
    by = {t.get("id") for t in d.terms}
    for i, w in enumerate(whys, 1):
        text, about, ev = text_of(w.get("text")).strip(), [str(x) for x in as_list(w.get("about"))], [str(x) for x in as_list(w.get("evidence"))]
        bad = (["理由の文(text)がない"] if not text else []) + \
              (["理由の対象(about)がない"] if not about else []) + \
              ([f"about に語彙表にない ID がある: {'、'.join(x for x in about if x not in by)}"] if any(x not in by for x in about) else []) + \
              (["根拠の事実(evidence)がない"] if not ev else []) + \
              ([f"evidence に素材台帳にない ID がある: {'、'.join(x for x in ev if x not in d.facts)}"] if any(x not in d.facts for x in ev) else []) + \
              (["要約の文(summary)が、理由の文を文字列のまま含まない"] if text and quote_norm(text) not in summary else [])
        R.judge(not bad, f"why[{i}]", f"about: {about}、text: {short(text, 40)}", "。".join(bad))


@check("KX-32", needs=[CLAIMS, TERMS])
def kx_32(d, r, texts):
    """理由の言い換え: 理由の対象の語と理由の印(ため、ので、理由、防ぐなど)を含む文が、why の理由の文を文字列のまま含まなければ警告する。
    工程2では、語彙表の語の定義も見る。理由の対象の語の自分の定義は、語を含まなくても見る。"""
    whys = [(w, why_about_words(d, w), quote_norm(text_of(w.get("text")).strip())) for w in claim_whys(d)]
    whys = [x for x in whys if x[1] and x[2]]
    if not whys or not texts:
        return
    pool = list(texts)
    if texts[0].artifact == CLAIMS:
        pool += [Text(TERMS, t.get("id"), "definition", "text", t["definition"]) for t in d.terms if isinstance(t.get("definition"), str)]
    for t in pool:
        problems = []
        for sentence in sentences(strip_refs(t.value)):
            if not REASON_RE.search(sentence):
                continue
            for w, words, text in whys:
                own = t.artifact == TERMS and t.item in map(str, as_list(w.get("about")))    # 理由の対象の語の、自分の定義
                hit = [x for x in words if x in sentence] or (words[:1] if own else [])
                if hit and text not in quote_norm(sentence):
                    problems.append(f"「{hit[0]}」の理由を述べる文「{short(sentence, 40)}」が、決めた理由「{short(w.get('text'), 40)}」を含まない。"
                                    "同じ理由なら文字列のまま写し、別の理由なら why に足すか消す")
        r.of("KX-32", t.artifact).judge(not problems, t.where, t.value, "。".join(dict.fromkeys(problems)))


CONTENT_WORD_RE = re.compile(rf"[{KANJI}]{{2,}}|[ァ-ヴー]{{2,}}")
# 限る語と、根拠の事実にあれば限ってよいとみなす語
LIMIT_WORDS = (
    (re.compile(r"(だけ)(?:である|だ(?!け)|が|は|$|、|で、)|(のみ)(?:である|だ|が|$|、|で、)"), re.compile(r"だけ|のみ|限|しか|以外|除")),
    (re.compile(r"(必ず(?!しも)|常に|いつも|例外なく|一切|あらゆる)"),
     re.compile(r"必ず(?!しも)|常に|いつも|必要がある|なければならない|例外なく|一切|あらゆる|全て|すべて")),
)
MAY_RE = re.compile(r"場合[がも]ある|こと[がも]ある|おそれがある")
SOFT_RE = re.compile(r"場合|こと[がも]|おそれ|[もと]よい|[もと]良い|可能|だろう|多い|原則|基本|うる|限|ときに|なりやす|がち|よっては|できる|認め|省け|かもしれ")


def fact_topic(statement):
    """事実の文の、対象の句「AのBとC」の (A, [B, C])。B の側の語が2つ以上のときだけ返す。
    語が1つでは、別の話の同じ語(「見出し」「名称」など)と見分けられないためである。"""
    s = quote_norm(statement).split("。")[0]
    m = re.match(r"^(?:(?:[^、の「」]{1,8}|「[^」]*」)は、)?([^、]{3,40}?)(?:について|に関して|に特に|には|では|は|が)", s)
    m = m and re.search(r"([^の]*)の([^の]+)$", m.group(1))
    if not m:
        return None
    a, b = CONTENT_WORD_RE.findall(m.group(1))[-1:], CONTENT_WORD_RE.findall(m.group(2))
    return (a[0], b) if a and len(b) >= 2 else None


def basis_of(d, t):
    """文(Text)の根拠の事実のIDと、同じ項目の限定と理由の文字列、案として示すか。"""
    facts, unit, extra = [], {}, []
    if t.artifact == CLAIMS:
        doc = d.claims_doc
        if t.item is None:
            unit = {"qualifiers": doc.get("summary_qualifiers"), "not_copied": doc.get("summary_not_copied")}
            facts = [f for c in d.claims.values() for f in as_list(c.get("evidence"))]
        else:
            unit = d.claims.get(t.item) or {}
            facts = as_list(unit.get("evidence"))
    elif t.artifact == CHAPTERS:
        chapter = next((ch for ch in d.chapters if ch.get("id") == t.item), None)
        if chapter:
            unit = chapter
            facts = [f for c in as_list(chapter.get("claims")) for f in as_list((d.claims.get(c) or {}).get("evidence"))]
        else:
            unit = (d.sections.get(t.item) or (None, {}))[1] or {}
            facts = [f for q in as_list(unit.get("from")) for f in d.answer_evidence(q)]
    else:
        story = d.story_by_id.get(t.item) or {}
        unit = story
        point, listed = story_point(d, story)
        extra = [point] + listed
        facts = as_list(story.get("evidence"))
        if t.artifact != STORY:
            unit = next((s for _, s in d.slide_specs() if s.get("id") == t.item), {})
            facts = as_list(unit.get("sources"))
    listed = as_list(unit.get("qualifiers")) + [v for e in dicts(unit.get("not_copied")) for v in e.values()] + extra
    return [f for f in dict.fromkeys(facts) if f in d.facts], quote_norm("\n".join(map(text_of, listed))), unit.get("provenance") == "proposal"


def point_only_reasons(d, slide, body):
    """要点だけを見て「関わらない」とした限定のうち、その事実をスライドの中身が述べているもの。
    中身が述べているかは、事実の文の語の半分以上が中身にあることで見る。"""
    out, required = [], facts_qualifiers(d, slide.get("sources"))
    notes = {**not_copied_of(d.story_by_id.get(slide.get("id"), {})), **not_copied_of(slide)}
    for q, reason in notes.items():
        if q not in required or quote_norm(q) in body or "要点" not in reason or not re.search(r"述べない|述べず|述べていない|関わらない", reason):
            continue
        words = set(CONTENT_WORD_RE.findall(quote_norm(d.facts[required[q]].get("statement"))))
        if words and sum(w in body for w in words) * 2 >= len(words):
            out.append(f"「{short(q, 30)}」({required[q]})")
    return out


@check("KX-34", needs=[SOURCES],
       partial="根拠の事実を持つ項目の文だけを、語の形で見る。言い換えて広げた文、対象の句を「AのBとC」の形で書いていない事実、因果の付け足しは拾えない")
def kx_34(d, r, texts):
    """根拠より広い言い切り: 対象の語の抜け、根拠にない「だけ」「必ず」、「場合がある」の抜けを挙げる。"""
    whole = {}
    for t in texts:
        if t.kind != "notes":      # ノートだけにある対象の語は、画面を見る読み手に届かない
            whole.setdefault((t.artifact, t.item), []).append(quote_norm(t.value))
    terms = sorted({quote_norm(x) for x in Vocabulary(d).terms if any(rx.search(quote_norm(x)) for rx, _ in LIMIT_WORDS)}, key=len, reverse=True)
    basis = {}
    for t in texts:
        key = (t.artifact, t.item)
        if key not in basis:
            basis[key] = basis_of(d, t)
        ids, listed, proposal = basis[key]
        if not ids:
            continue
        value, problems = quote_norm(strip_refs(t.value)), []
        said = quote_norm("".join(text_of(d.facts[f].get(k)) for f in ids for k in ("statement", "quote", "qualifiers")))
        body = "\n".join(whole.get(key, [])) + listed
        for f in ids:
            fact, topic = d.facts[f], fact_topic(d.facts[f].get("statement"))
            if topic and t.kind not in ("title", "notes"):    # 題は短い名詞なので、対象の語を省いてよい
                a, others = topic
                first = quote_norm(fact.get("statement")).split("。")[0]
                copied = any(len(quote_norm(q)) >= 5 and quote_norm(q) in value and quote_norm(q) in first
                             for q in map(text_of, as_list(fact.get("qualifiers"))))
                if all(w in value for w in others) and a not in body:
                    problems.append(f"{f} は「{a}」の「{'」「'.join(others)}」について述べるが、「{a}」がない。対象が広がっていないか")
                elif copied and a in value and not any(w in value for w in others):
                    problems.append(f"{f} の対象「{'」「'.join(others)}」がなく、「{a}」全体について述べた文に読める")
            for source in quote_norm(text_of(fact.get("quote")) or text_of(fact.get("statement"))).split("。"):
                for m in MAY_RE.finditer(source):
                    before = re.split(r"[、「」()]", source[:m.start()])[-1]
                    core = re.sub(rf"[{HIRA}]{{1,2}}$", "", before)[-6:]
                    hit = len(core) >= 3 and re.search(rf"[{KANJI}ァ-ヴ]", core) and next(
                        (s for s in sentences(value) if core in s and not SOFT_RE.search(s)), None)
                    if hit:
                        problems.append(f"{f} は「{before}{m.group()}」と述べるが、「{short(hit, 40)}」と言い切っている")
        if not proposal:
            masked = value
            for x in terms:
                masked = masked.replace(x, "〓")
            for rx, basis_rx in LIMIT_WORDS:
                m = next((m for s in sentences(masked) if (m := rx.search(s))), None)
                if m and not basis_rx.search(said):
                    problems.append(f"根拠の事実({'、'.join(ids[:4])}{'など' if len(ids) > 4 else ''})に、「{next(filter(None, m.groups()))}」と限る語がない")
        r.of("KX-34", t.artifact).judge(not problems, t.where, t.value, "。".join(dict.fromkeys(problems)))
    if any(t.artifact.startswith(SLIDES) for t in texts):
        for name, s in d.slide_specs():
            body = "\n".join(quote_norm(t.value) for t in texts
                             if (t.artifact, t.item) == (name, s.get("id")) and t.kind in ("text", "body"))
            lost = point_only_reasons(d, s, body)
            if lost:
                r.of("KX-34", name).ng(f"{s.get('id')} not_copied", "、".join(lost), "写さない理由が要点だけについて述べるが、中身がその事実を述べている。"
                                       "中身の文に限定が要るかを見て、要らなければ、理由を中身について書き直す: " + "、".join(lost))


@check("K04-32", needs=[STORY, SOURCES, TERMS])
def k04_32(d, r):
    R = r.of("K04-32", STORY)
    if not has_classes(d):
        return R.ok(None, "語彙表に excludes がない")
    idx = class_index(d)
    for s in d.story:
        point, _ = story_point(d, s)
        text = " ".join(x for x in (s.get("title"), point) if isinstance(x, str))
        bad = class_clash(d, idx, text, as_list(s.get("evidence")))
        R.judge(not bad, s.get("id"), f"title: {s.get('title')}、point: {short(point, 40)}",
                "題か要点が名指す分類と、根拠の事実の分類が排他である: " + "、".join(bad))


@check("K05-18", needs=[PROOF, SOURCES, TERMS])
def k05_18(d, r):
    R = r.of("K05-18", PROOF)
    if not has_classes(d):
        return R.ok(None, "語彙表に excludes がない")
    idx = class_index(d)
    for sid, p in d.proof.items():
        text = " ".join(x for x in (p.get("show"), p.get("focus"), p.get("axis")) if isinstance(x, str))
        bad = class_clash(d, idx, text, as_list(p.get("facts")))
        R.judge(not bad, sid, f"show: {short(p.get('show'), 40)}、focus: {short(p.get('focus'), 40)}",
                "見せるもの、注目させる点、分類の軸が名指す分類と、使う事実の分類が排他である: " + "、".join(bad))


# 型のデータで、下の項目をまとめる見出しになる項目の名前。
LABEL_KEYS = ("root", "name", "label", "title", "heading", "group")


def members_under(d, idx, data):
    """型のデータで、分類の見出しの下に、排他の分類の要素の語が置かれた箇所。「位置: 要素(要素の分類 / 見出しの分類)」の一覧。"""
    by, ex, owners = idx
    member_words = {m: by[m] for m in owners if m in by}
    out = []

    def check_text(text, heads, path):
        for m, w in member_words.items():
            if w in text:
                for o in sorted(owners[m]):
                    hit = sorted(h for h in heads if o in ex.get(h, set()))
                    if hit:
                        out.append(f"{path}: 「{w}」は「{by[o]}」の要素(見出しは「{'」「'.join(by[h] for h in hit)}」)")

    def walk(x, heads, path):
        if isinstance(x, str):
            check_text(x, heads, path)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, heads, f"{path}[{i}]")
        elif isinstance(x, dict):
            cols = x.get("columns")
            rows = x.get("rows")
            if isinstance(cols, list) and isinstance(rows, list):
                for i, row in enumerate(rows):
                    for j, cell in enumerate(row if isinstance(row, list) else []):
                        col = cols[j] if j < len(cols) and isinstance(cols[j], str) else ""
                        walk(cell, heads | classes_named(col, by, ex), f"{path}.rows[{i}][{j}]")
            labels = " ".join(v for k, v in x.items() if k in LABEL_KEYS and isinstance(v, str))
            for k, v in x.items():
                if k in LABEL_KEYS and isinstance(v, str):
                    check_text(v, heads, f"{path}.{k}")
            inner = heads | classes_named(labels, by, ex)
            for k, v in x.items():
                if k not in LABEL_KEYS and k not in ("columns", "rows"):
                    walk(v, inner, f"{path}.{k}")

    walk(data, set(), "body.data")
    return out


@check("K07-47", needs=[STORY, SOURCES, TERMS])
def k07_47(d, r):
    if not has_classes(d):
        return r.of("K07-47", TERMS).ok(None, "語彙表に excludes がない")
    idx = class_index(d)
    for name, s in d.slide_specs():
        R = r.of("K07-47", name)
        sid = s.get("id")
        body = s.get("body") if isinstance(s.get("body"), dict) else {}
        point = s.get("point") if isinstance(s.get("point"), str) else story_point(d, d.story_by_id.get(sid, {}))[0]
        text = " ".join(x for x in (s.get("title"), point) if isinstance(x, str))
        shown = {x for x in strings_in([body, s.get("text")]) for x in ([x] if x in d.facts else REF_RE.findall(x)) if x in d.facts}
        shown |= {v.get("fact") for _, v in verbatim_entries(s) if v.get("fact") in d.facts}
        bad = class_clash(d, idx, text, sorted(shown))
        bad += members_under(d, idx, body.get("data"))
        R.judge(not bad, sid, f"title: {s.get('title')}、中身で示す事実: {sorted(shown) or 'なし'}",
                "分類の見出しと、その下に置いた事実か要素の分類が排他である: " + "、".join(bad))


@check("K04-33", needs=[STORY, CHAPTERS])
def k04_34(d, r):
    """まとめの限定: 節と章の要点は、その下の要点が持つ限定を、写すか、写さない理由を not_copied に書く。"""
    R = r.of("K04-33", CHAPTERS)

    def missing(unit, below):
        have = {quote_norm(str(q)) for q in as_list(unit.get("qualifiers"))}
        have |= {quote_norm(str(n.get("qualifier"))) for n in dicts(unit.get("not_copied"))}
        text = quote_norm(unit.get("point") if isinstance(unit.get("point"), str) else "")
        return [f"{who} の「{q}」" for who, qs in below for q in qs
                if quote_norm(str(q)) not in have and quote_norm(str(q)) not in text]

    for ch in d.chapters:
        below_ch = []
        for sec in dicts(ch.get("sections")):
            if sec.get("point_from") == "chapter" or not sec.get("point"):
                continue
            slides = [x for x in d.story if x.get("section") == sec.get("id") and x.get("point_from") != "section"
                      and isinstance(x.get("point"), str) and x["point"].strip()]
            below = [(x.get("id"), as_list(x.get("qualifiers"))) for x in slides]
            lost = missing(sec, below)
            R.judge(not lost, sec.get("id"), f"qualifiers: {as_list(sec.get('qualifiers'))}",
                    "節の要点が、下のスライドの要点の限定を写さず、not_copied にも理由がない: " + "、".join(lost))
            below_ch.append((sec.get("id"), as_list(sec.get("qualifiers"))))
        if ch.get("point"):
            lost = missing(ch, below_ch)
            R.judge(not lost, ch.get("id"), f"qualifiers: {as_list(ch.get('qualifiers'))}",
                    "章の要点が、下の節の要点の限定を写さず、not_copied にも理由がない: " + "、".join(lost))


# 章と節の番号(「第3章」など)。事実の数値でないため、K07-11 で数えない。
CHAPTER_NO_RE = re.compile(r"第[0-9０-９]+[章節部]")


# 版の番号、年、製品の型番などの数字の並び。前の英字と、後ろの単位まで含めて比べる。
NUMBER_TOKEN_RE = re.compile(r"(?:[A-Za-z]+-?)?[0-9]+(?:[.\-:][0-9]+)*(?:\.x)?(?:時台|年度|[版年月日時分秒件度])?")


def join_unit(x):
    """数字と、その後ろの単位の間の空白を除く。"""
    return re.sub(r"(?<=[0-9x])[ \t]+(?=[版年月日時分秒件度])", "", x)


def unvalued_text(facts):
    """値(value)のない事実の、文、限定、時点、出典の文字。この中にそのままある数字は、事実の文字の通りに書いてよい。"""
    out = []
    for f in facts:
        if f.get("value") is None:
            out += [str(f.get(k) or "") for k in ("statement", "as_of", "source")] + [str(q) for q in as_list(f.get("qualifiers"))]
            out += [f"{y}年" for y in re.findall(r"^((?:19|20)[0-9]{2})-[0-9]{2}", str(f.get("as_of") or ""))]
    return "\n".join(map(join_unit, out))


def number_in(token, text):
    """数字の並び token が、text に、前後の数字まで含めてそのままあるか。"""
    return re.search(r"(?<![0-9A-Za-z.\-])" + re.escape(token) + r"(?![0-9])(?![.\-][0-9])", text) is not None


@check("K07-11", "K07-24", needs=[SOURCES, STORY])
def k07_refs(d, r):
    known = d.all_ids()
    for f in d.facts.values():
        known |= {x.get("id") for x in dicts(f.get("regions"))}
    targets = set(d.facts) | set(d.story_by_id)
    for name, s in d.slide_specs():
        R11, R24 = r.of("K07-11", name), r.of("K07-24", name)
        sid = s.get("id")
        body = s.get("body") if isinstance(s.get("body"), dict) else {}
        bad = []
        plain = unvalued_text([d.facts[i] for i in as_list(s.get("sources")) if i in d.facts])

        def scan(x, path):
            if isinstance(x, bool) or x is None:
                return
            if isinstance(x, (int, float)):
                bad.append(f"{path}: {x}")
            elif isinstance(x, str):
                rest = strip_refs(x)
                if is_verbatim(s, path):
                    return
                rest = join_unit(CHAPTER_NO_RE.sub("", ID_RE.sub("", rest)))
                rest = NUMBER_TOKEN_RE.sub(lambda m: "" if number_in(m.group(), plain) else m.group(), rest)
                if x not in known and re.search(r"[0-9０-９]", rest):
                    bad.append(f"{path}: {short(x, 30)}")
            elif isinstance(x, list):
                for i, v in enumerate(x):
                    scan(v, f"{path}[{i}]")
            elif isinstance(x, dict):
                for k, v in x.items():
                    scan(v, f"{path}.{k}")

        scan(s.get("text"), "text")
        scan(body.get("data"), "body.data")
        scan(s.get("notes"), "notes")
        R11.judge(not bad, sid, f"text: {short(s.get('text'), 40)}", "事実のIDによらない数値がある: " + "、".join(bad))
        refs = [m for x in strings_in({k: v for k, v in s.items() if k != "id"}) for m in REF_RE.findall(x)]
        dangling = [f"{{{x}}}" for x in refs if x not in targets]
        R24.judge(not dangling, sid, f"参照: {['{' + x + '}' for x in refs] or 'なし'}",
                  "実在する事実もスライドも指さない参照がある: " + "、".join(dangling))


# ---------------------------------------------------------------- 描画の結果を読む検査(工程6、7、8)
# 描画上の診断は、tools/render.py が build/diagnostics.json(見本は build/samples/diagnostics.json)に書く。

# K07-41 の条件の文が挙げる診断(文字のあふれ、要素の重なり、描かれなかった内容、文字の大きさの下限)に当たる種類。
# 題が1行に収まらない、要点が2行を超える、は、文字のあふれに含める。
DIAG_KINDS_BUILD = {"overflow", "title-lines", "point-lines", "overlap", "unrendered", "font-too-small"}
DIAG_MEASURES = {"text-contrast": "text_contrast_min", "adjacent-contrast": "adjacent_contrast_min", "hue-count": "hues"}


def diag_quote(entries):
    return "、".join(f"{x.get('kind')}: {short(x.get('message'), 40)}" for x in entries[:3]) + (f" ほか{len(entries) - 3}件" if len(entries) > 3 else "")


@check("K06-06", "K06-11", needs=[PATTERNS],
       partial={"K06-06": "描ける型の一覧は、tools/render.py が診断に書いたものを使う。テンプレートで実現できるかは見ない",
                "K06-11": "色の差と色相の数の基準は、道具が決めた値による(tools/patterns-data.md)。重大度がエラーの診断を数える"})
def k06_render(d, r):
    R6, R11 = r.of("K06-06", PATTERNS), r.of("K06-11", SAMPLES)
    doc, _, shown, problem = d.diagnostics("samples")
    used = sorted({t.get("pattern") for t in d.table if t.get("pattern")})
    for p in used:
        if problem:
            R6.ng(p, shown, problem)
        else:
            can = as_list(doc.get("patterns"))
            R6.judge(p in can, p, f"描ける型: {can}", "描画の実装が描けない型である。代わりの型を選ぶか、描画の実装への要望として記録する")
    for name, specs in d.load_dir(SAMPLES).items():
        for s in specs:
            sid = s.get("id")
            e = d.diagnosed(R11, "samples", sid)
            if e is None:
                continue
            bad = [x for x in as_list(e.get("diagnostics")) if isinstance(x, dict) and x.get("severity") == "error"]
            R11.judge(not bad, sid, f"描画上の診断 {len(bad)}件" + (": " + diag_quote(bad) if bad else ""), "見本の描画上の診断がある")


def point_position_of(d, ptype):
    """型の要点の位置。tools/patterns-data.md の順(型の指定、default、型の定義の point_position、below-title)で探す。"""
    pp = d.style.get("point_position") if isinstance(d.style.get("point_position"), dict) else {}
    return pp.get(ptype) or pp.get("default") or (d.pattern_defs.get(ptype) or {}).get("point_position") or "below-title"


# 描いた要点の要素の class と、要点の位置の対応(tools/render.py の frame と、中身に要点を描く型)。
POINT_CLASS_POS = (("pt-body", "body"), ("below", "below-body"))


def drawn_points(fragment):
    """スライド1枚の HTML から、要点の要素ごとに (位置, 文) を返す。"""
    out = []
    for m in re.finditer(r'<div class="(point[^"]*)" data-role="point"[^>]*>(.*?)</div>', fragment, re.S):
        cls = m.group(1).split()
        pos = next((p for c, p in POINT_CLASS_POS if c in cls), "below-title")
        text = re.sub(r'<span class="wk"[^>]*>.*?</span>', "", m.group(2), flags=re.S)
        out.append((pos, norm_text(html.unescape(re.sub(r"<[^>]+>", "", text)))))
    return out


@check("K06-15", needs=[STORY, PATTERNS],
       partial="型の見本を描いた実物(build/samples/deck.html)で、要点を描いた要素の位置(題の直下、中身の下、中身そのもの)を、"
               "資料の表現規約の point_position から決まる位置と比べる。同じ文は、要点の文として見る")
def k06_15(d, r):
    R = r.of("K06-15", SAMPLES)
    base = Path(BUILD_DIR) if BUILD_DIR else d.root / "build"
    path = base / "samples" / DECK_HTML
    html_text = path.read_text(encoding="utf-8") if path.is_file() else None
    chunks = {}
    if html_text is not None:
        for part in re.split(r'(?=<div class="slide" data-sid=")', html_text)[1:]:
            m = re.match(r'<div class="slide" data-sid="([^"]*)"', part)
            chunks[html.unescape(m.group(1))] = part
    for name, specs in d.load_dir(SAMPLES).items():
        for s in specs:
            sid = s.get("id")
            if d.diagnosed(R, "samples", sid) is None:
                continue
            if sid not in chunks:
                R.ng(sid, "build/samples/" + DECK_HTML, "見本を描いた実物に、このスライドがない。描き直す(python3 tools/render.py <資料のディレクトリ> --samples)")
                continue
            story = d.story_by_id.get(sid, {})
            point = story.get("point") if isinstance(story.get("point"), str) and story["point"].strip() else None
            if story.get("point_from") == "section":
                ch, sec = d.sections.get(story.get("section"), (None, None))
                point = (ch.get("point") if sec.get("point_from") == "chapter" else sec.get("point")) if sec else None
            ptype = (s.get("body") or {}).get("type") if isinstance(s.get("body"), dict) else None
            drawn = drawn_points(chunks[sid])
            if point is None:
                R.judge(not drawn, sid, f"要点なし、描いた要点 {len(drawn)}か所", "要点のないスライドに要点が描かれている")
                continue
            want = point_position_of(d, ptype)
            visible = norm_text(html.unescape(re.sub(r"<[^>]+>", " ", chunks[sid])))
            bad = []
            if len(drawn) != 1:
                bad.append(f"要点が {len(drawn)}か所に描かれている")
            elif drawn[0][0] != want:
                bad.append(f"要点の位置が {drawn[0][0]} で、決めた位置({want})でない")
            if visible.count(norm_text(point)) > 1:
                bad.append("要点の文が、1枚の中に2回以上出ている")
            R.judge(not bad, sid, f"型: {ptype}、決めた位置: {want}、描いた位置: {'、'.join(p for p, _ in drawn) or 'なし'}", "。".join(bad))


@check("K07-40", "K07-41", needs=[STORY])
def k07_render(d, r):
    specs = d.slide_specs()
    doc, slides, shown, problem = d.diagnostics()
    file_of = {}
    for name, s in specs:
        file_of.setdefault(d.story_by_id.get(s.get("id"), {}).get("chapter"), name)
    targets = [(name, s.get("id")) for name, s in specs]
    # 章扉、節のまとめ、章のまとめも、その章をビルドした実物に含める
    targets += [(file_of[e.get("chapter")], sid) for sid, e in slides.items()
                if e.get("kind") not in ("本編", "付録") and e.get("chapter") in file_of]
    for name, sid in targets:
        R40, R41 = r.of("K07-40", name), r.of("K07-41", name)
        e = d.diagnosed(R41, None, sid)
        if e is None:
            R40.ng(sid, shown, problem or "このスライドの描画上の診断がない、または古い")
            continue
        colors = e.get("colors") if isinstance(e.get("colors"), dict) else {}
        missing = [m for m, key in DIAG_MEASURES.items() if m not in as_list(doc.get("measures")) or key not in colors]
        R40.judge(not missing, sid, "診断の項目: " + "、".join(f"{k}={colors.get(v)}" for k, v in DIAG_MEASURES.items()),
                  "描画上の診断に含まれない項目がある: " + "、".join(missing))
        bad = [x for x in as_list(e.get("diagnostics")) if isinstance(x, dict) and x.get("kind") in DIAG_KINDS_BUILD]
        R41.judge(not bad, sid, f"描画上の診断 {len(bad)}件" + (": " + diag_quote(bad) if bad else ""), "描画上の診断がある")


def box_overlap(a, b):
    """2つの四角([x, y, 幅, 高さ])の重なりの面積。辺が接するだけなら0。"""
    try:
        w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
        h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    except (TypeError, IndexError):
        return None
    return w * h if w > 0 and h > 0 else 0


@check("K07-18", needs=[STORY],
       partial="指す対象は、その印と説明の番号が指す範囲(枠の線を含む)とする。ほかの範囲との重なりは見ない。"
               "印は円を囲む四角、説明は番号の印と文を置く幅の四角で判定する。描画が診断に書いた位置(annotations)を読む")
def k07_18(d, r):
    for name, s in d.slide_specs():
        body = s.get("body") if isinstance(s.get("body"), dict) else {}
        if body.get("type") != "annotated-image-steps":
            continue
        sid = s.get("id")
        R = r.of("K07-18", name)
        e = d.diagnosed(R, None, sid)
        if e is None:
            continue
        anns = e.get("annotations")
        if not isinstance(anns, list):
            R.ng(sid, "annotations: なし", "印と説明を置いた位置が、描画上の診断にない。描き直す")
            continue
        quotes, bad = [], []
        for a in dicts(anns):
            for part, label in (("mark", "印"), ("caption", "説明")):
                if part not in a:
                    continue
                area = box_overlap(a.get(part), a.get("target"))
                quotes.append(f"{a.get('region')} の{label} {a.get(part)} / 対象 {a.get('target')}")
                if area is None:
                    bad.append(f"{a.get('region')} の{label}の位置を読めない")
                elif area > 0:
                    bad.append(f"{a.get('region')} の{label}が、指す対象に {area:.0f}px² 重なる")
        R.judge(not bad and quotes, sid, "、".join(quotes[:4]) + (f" ほか{len(quotes) - 4}件" if len(quotes) > 4 else "") or "位置なし",
                "、".join(bad) or "印と説明を置いた位置が、描画上の診断にない。描き直す")


@check("K07-29", needs=[STORY, TERMS],
       partial="defined_in が示すスライドの、題、要点、中身、説明の文(text)に、その語があることを見る。"
               "ひらがなで終わる語は、ひらがなの前までに、ひらがなが続く箇所も、その語とする。"
               "語を説明しているかと、定義が要らない理由が読み手の水準に合うかは、検査セッションが見る")
def k07_29(d, r):
    specs = {s.get("id"): (name, s) for name, s in d.slide_specs()}
    known = d.all_ids()
    for t in d.terms:
        word, where = t.get("term"), t.get("defined_in")
        if not isinstance(word, str) or not where or where not in specs:
            continue    # 別の章のスライド、またはスライド仕様がまだない。参照先の有無は書式で見る
        name, s = specs[where]
        R = r.of("K07-29", name)
        story = d.story_by_id.get(where, {})
        # 節の要点を引くスライドは、描かれる要点(節か章の要点)を読む
        texts = [text_of(story.get("title")), text_of(story_point(d, story)[0]), text_of(s.get("text"))]
        texts += [v for _, v in body_strings(s.get("body"), known) if isinstance(v, str)]
        m = re.match(rf"^(.*[^{HIRA}])[{HIRA}]+$", word)
        pat = re.compile(re.escape(word) + (f"|{re.escape(m.group(1))}(?=[{HIRA}])" if m else ""))
        hit = next((x for x in texts if pat.search(x)), None)
        R.judge(hit is not None, t.get("id"), f"{word}: defined_in: {where}" + (f"「{short(hit, 40)}」" if hit else ""),
                f"defined_in のスライド({where})の文に、この語がない")


@check("K07-14", needs=[STORY, SOURCES, CHAPTERS],
       partial="sources の事実の限定のそれぞれが、スライドの文(題、要点、中身、説明)か qualifiers に文字列のままあるか、"
               "スライド仕様かストーリーラインの not_copied に理由とともにあることを見る。写さない理由が正しいか、文が限定を言い換えずに落としていないかは、検査セッションが見る")
def k07_14(d, r):
    known = d.all_ids()
    for name, s in d.slide_specs():
        R = r.of("K07-14", name)
        story = d.story_by_id.get(s.get("id"), {})
        point, listed = story_point(d, story)
        texts = [text_of(story.get("title")), text_of(point), text_of(s.get("text"))]
        texts += [v for _, v in body_strings(s.get("body"), known) if isinstance(v, str)]
        notes = {**not_copied_of(story), **not_copied_of(s)}
        qualifier_check(R, s.get("id"), facts_qualifiers(d, s.get("sources")), texts, listed + as_list(s.get("qualifiers")), notes, d)


@check("K08-04", needs=[STORY])
def k08_04(d, r):
    R = r.of("K08-04", "build/")
    doc, slides, shown, problem = d.diagnostics()
    if problem:
        return R.ng(None, shown, problem)
    R.judge(doc.get("level") == "full" and doc.get("count") == len(slides), None, f"level: {doc.get('level')}、{len(slides)}枚(全体 {doc.get('count')}枚)",
            "全スライドをビルドした結果でない。全体を描き直す")
    for s in d.story:
        sid = s.get("id")
        e = d.diagnosed(R, None, sid)
        if e is not None and e.get("mode") != "spec":
            R.ng(sid, f"mode: {e.get('mode')}", "スライド仕様から描いていない(仮置き、または骨組み)")
    for sid, e in slides.items():
        if sid not in d.story_by_id and e.get("inputs_hash") != d.inputs_hash():
            R.ng(sid, shown, "描画の結果が、今の成果物より古い。描き直す")
        bad = [x for x in as_list(e.get("diagnostics")) if isinstance(x, dict) and x.get("severity") == "error"]
        R.judge(not bad, sid, f"描画上の診断 {len(bad)}件" + (": " + diag_quote(bad) if bad else ""), "描画上の診断がある")


# ---------------------------------------------------------------- 仕上がった資料と、原稿の照合(工程7、8)
# 仕上がった資料は、tools/finish.py が finish/ のコードから build/deck.pptx に組み立てる。

@check("K07-50", "K07-53", needs=[STORY, SLIDES],
       partial={"K07-50": "仕上がっているスライドだけを見る。全てそろったかは K08-14 で見る。限定、打ち消し、主体の書き換えは見逃すことがある(docs/records/received-deck.md)",
                "K07-53": "図の中の短い文は、原稿の語句が画面にあるかだけを見る。図の形が伝える関係は見ない"})
def k07_finished(d, r):
    import finish
    rows, problem = finish.compare(d.root, BUILD_DIR)
    R = {"止める": r.of("K07-50", "build/" + finish.PPTX), "警告": r.of("K07-53", "build/" + finish.PPTX)}
    if problem:
        return R["止める"].ng(None, "build/" + finish.PPTX, problem)
    for sid, found in rows.items():
        for lv, row in R.items():
            hit = [f"{kind}: {why}" for level_, kind, why in found if level_ == lv]
            row.judge(not hit, sid, f"{lv} {len(hit)}件", "。".join(hit))


@check("K08-14", needs=[STORY, SLIDES], partial="原稿との照合の限りは K07-50 と同じ")
def k08_14(d, r):
    import finish
    R = r.of("K08-14", "build/" + finish.PPTX)
    rows, problem = finish.compare(d.root, BUILD_DIR)
    if problem:
        return R.ng(None, "build/" + finish.PPTX, problem)
    want = [e["id"] for e in finish.entries(d.root)]
    R.judge(want == list(rows), None, f"仕上がった資料 {len(rows)}枚、作るスライド {len(want)}枚",
            "枚数か並びが、ストーリーラインと自動で作るスライドに合わない。まだないスライド: " + ("、".join(x for x in want if x not in rows) or "なし"))
    for sid, found in rows.items():
        bad = [f"{kind}: {why}" for level_, kind, why in found if level_ == "止める"]
        R.judge(not bad, sid, f"止める {len(bad)}件", "。".join(bad))


# ---------------------------------------------------------------- ビルドした実物の文を読む検査(工程8)
# ビルドした実物は、tools/render.py が書く build/deck.html である。スライドは data-sid を持つ要素、
# 文の役割は data-role(title、point、body、figure、note、footnote)で見分ける(tools/patterns-data.md)。

HTML_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class BuiltSlides(HTMLParser):
    """deck.html から、スライドごとに、役割を持つ要素の文を抜き出す。
    1枚は {id, parts: [(役割, 文)]}。役割は、文を囲む最も内側の data-role。
    1つの要素の文は1つにつなぐ。図の中で折り返した文(data-in が同じ text 要素)も、1つにつなぐ。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.slides, self.stack, self.n = [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("data-sid") is not None and "slide" in (a.get("class") or "").split():
            self.slides.append({"id": a["data-sid"], "groups": {}})
            self.stack.append((tag, None, True))
            return
        if tag in HTML_VOID:
            return
        group = None
        if a.get("data-role"):
            self.n += 1
            group = (a["data-role"], ("in", a["data-in"]) if a.get("data-in") else self.n)
        self.stack.append((tag, group, False))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in HTML_VOID:
            return
        while self.stack:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        for _, group, is_slide in reversed(self.stack):
            if is_slide:
                return
            if group:
                self.slides[-1]["groups"].setdefault(group, []).append(data)
                return

    def close(self):
        super().close()
        for s in self.slides:
            s["parts"] = [(g[0], "".join(texts)) for g, texts in s.pop("groups").items()]


def norm_text(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def built_texts(slide, role):
    return [norm_text(t) for r, t in slide["parts"] if r == role and norm_text(t)]


# 自動で作るスライドのうち、題を確かめるもの。目次、出どころの印の説明、出典の一覧の題は、docs に定めがないため見ない。
AUTO_KINDS = ("目次", "出どころの印の説明", "章扉", "節のまとめ", "章のまとめ", "付録の扉", "出典の一覧")
UNCHECKED = object()


def expected_slides(d):
    """ストーリーラインと、自動で作るスライド(tools/patterns-data.md の「自動で作るスライド」の表)から決まるスライドの並び。
    1件は {kind, chapter, id(本編と付録だけ), title, point}。title が UNCHECKED なら見ない。point が None なら要点がない。
    出典の一覧は、1枚に収まらない分を続きに送るため、末尾の1件が1枚以上に当たる。"""
    story, chapters = d.story, d.chapters
    out = []

    def section_point(ch, sec):
        return ch.get("point") if sec.get("point_from") == "chapter" else sec.get("point")

    def content(s, kind):
        point = s.get("point") if isinstance(s.get("point"), str) and s["point"].strip() else None
        if s.get("point_from") == "section":
            ch, sec = d.sections.get(s.get("section"), (None, None))
            point = section_point(ch, sec) if sec else None
        out.append({"kind": kind, "chapter": s.get("chapter"), "id": s.get("id"), "title": s.get("title"), "point": point})

    out.append({"kind": "目次", "chapter": None, "title": UNCHECKED, "point": None})
    ann = d.deck_type.get("annotation") if isinstance((d.deck_type or {}).get("annotation"), dict) else {}
    if ann.get("provenance") == "mark":
        out.append({"kind": "出どころの印の説明", "chapter": None, "title": UNCHECKED, "point": None})
    min_n = d.limit("section_summary_min_slides")
    for ch in chapters:
        cid = ch.get("id")
        out.append({"kind": "章扉", "chapter": cid, "title": ch.get("title"), "point": None})
        mine = [s for s in story if s.get("chapter") == cid]
        secs = [s for s in dicts(ch.get("sections")) if s.get("id")]
        done = set()
        for sec in secs:
            here = [s for s in mine if s.get("section") == sec["id"]]
            for s in here:
                content(s, "本編")
                done.add(id(s))
            if min_n is not None and len(here) >= min_n:
                out.append({"kind": "節のまとめ", "chapter": cid, "title": sec.get("title"), "point": section_point(ch, sec)})
        for s in mine:
            if id(s) not in done:
                content(s, "本編")
        if len(secs) > 1:
            out.append({"kind": "章のまとめ", "chapter": cid, "title": ch.get("title"), "point": ch.get("point")})
    known = {c.get("id") for c in chapters} | {"appendix"}
    for s in story:
        if s.get("chapter") not in known:
            content(s, "本編")
    app = [s for s in story if s.get("chapter") == "appendix"]
    if app:
        out.append({"kind": "付録の扉", "chapter": "appendix", "title": "付録", "point": None})
        for s in app:
            content(s, "付録")
    specs = {s.get("id"): s for _, s in d.slide_specs(chapter=None)}
    if any(as_list((specs.get(s.get("id")) or {}).get("sources")) or as_list((d.proof.get(s.get("id")) or {}).get("facts"))
           or as_list(s.get("evidence")) for s in story):
        out.append({"kind": "出典の一覧", "chapter": None, "title": UNCHECKED, "point": None})
    return out


def kind_counts(slides):
    n = {}
    for e in slides:
        n[e.get("kind") or "区分なし"] = n.get(e.get("kind") or "区分なし", 0) + 1
    return "、".join(f"{k} {v}" for k, v in n.items())


def slide_label(e):
    return e.get("id") or (e.get("kind") + (f"({e['chapter']})" if e.get("chapter") else ""))


@check("K08-05", needs=[STORY, CHAPTERS],
       partial="自動で作るスライドの有無、位置、題と要点は、tools/patterns-data.md の「自動で作るスライド」の表による。"
               "表紙と要約は作らないものとして見ない。目次、出どころの印の説明、出典の一覧の題は見ない。題と要点は、空白の並びを1つにまとめて、文字列で比べる")
def k08_05(d, r):
    R = r.of("K08-05", "build/" + DECK_HTML)
    slides, shown, problem = d.built()
    if problem:
        return R.ng(None, shown, problem)
    want = expected_slides(d)
    # 出典の一覧の続きの枚数は、描画が決める。末尾に続く分を、1件に当てる
    got = list(slides)
    if want and want[-1]["kind"] == "出典の一覧":
        while len(got) >= 2 and got[-1].get("kind") == "出典の一覧" and got[-2].get("kind") == "出典の一覧":
            got.pop()
    key = lambda e: (e.get("kind"), e.get("id") if e.get("kind") in ("本編", "付録") else e.get("chapter"))
    wk, gk = [key(e) for e in want], [key(e) for e in got]
    note = "(出典の一覧の続きの枚数は、描画が決める)" if len(got) < len(slides) else ""
    R.judge(wk == gk, None, f"実物 {len(slides)}枚、ストーリーラインと自動で作るスライドから {len(want)}枚{note}。実物の内訳: {kind_counts(slides)}",
            "スライドの枚数か並びが、ストーリーラインと自動で作るスライドに合わない")
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wk, gk, autojunk=False).get_opcodes():
        if op in ("delete", "replace"):
            for e in want[i1:i2]:
                R.ng(slide_label(e), f"{e['kind']}: {e['title'] if e['title'] is not UNCHECKED else ''}",
                     "ストーリーラインと自動で作るスライドから決まるスライドが、ビルドした実物のこの位置にない")
        if op in ("insert", "replace"):
            for e in got[j1:j2]:
                R.ng(e["id"], f"{e.get('kind') or '区分なし'}: {'、'.join(built_texts(e, 'title'))}",
                     "ビルドした実物に、ストーリーラインと自動で作るスライドから決まらないスライドがある(この位置にない)")
        if op != "equal":
            continue
        for w, g in zip(want[i1:i2], got[j1:j2]):
            titles, points = built_texts(g, "title"), built_texts(g, "point")
            bad = []
            if w["title"] is not UNCHECKED and not norm_text(w["title"]):
                bad.append("ストーリーラインか章構成に、比べる題がない")
            elif w["title"] is not UNCHECKED and titles != [norm_text(w["title"])]:
                bad.append(f"題が「{norm_text(w['title'])}」でない")
            if w["point"] is None and points:
                bad.append("要点のないスライドに要点が描かれている")
            elif w["point"] is not None and points != [norm_text(w["point"])]:
                bad.append(f"要点が「{norm_text(w['point'])}」でない" if points else "要点が描かれていない")
            R.judge(not bad, g["id"], f"題: {'、'.join(titles) or 'なし'}、要点: {'、'.join(points) or 'なし'}", "。".join(bad))


# 語の使用として数える文の役割と、数えないスライドの区分。
TERM_ROLES = ("title", "point", "body", "figure")
TERM_SKIP_KINDS = ("表紙", "要約", "目次", "出どころの印の説明", "章扉", "付録の扉", "出典の一覧")


@check("K08-06", needs=[STORY, TERMS],
       partial="語の使用は、題、要点、中身、図の文(data-role が title、point、body、figure)で見る。ノートと脚注(限定、出典、ページ番号)は見ない。"
               "表紙、要約、目次、章扉など、ほかの文を写すスライドは見ない。文だけの原稿の資料では、仕上がった PowerPoint の文を読む。登録した長い語の一部(「応答率の変化」の中の「応答率」)は、その語の使用としない。"
               "ひらがなで終わる語は、ひらがなの前までに、ひらがなが続く箇所も使用とする")
def k08_06(d, r):
    R = r.of("K08-06", "build/")
    targets = [t for t in d.terms if isinstance(t.get("term"), str) and t.get("defined_in")]
    if not targets:
        return R.ok(None, "defined_in のある語がない(対象がない)")
    slides, shown, problem = d.built()
    if problem:
        return R.ng(None, shown, problem)
    voc = Vocabulary(d)
    order = {s["id"]: i for i, s in enumerate(slides)}
    for t in targets:
        word, where = t["term"], t["defined_in"]
        longer = [w for w in voc.words if len(w) > len(word) and word in w]
        m = re.match(rf"^(.*[^{HIRA}])[{HIRA}]+$", word)
        pat = re.compile(re.escape(word) + (f"|{re.escape(m.group(1))}(?=[{HIRA}])" if m else ""))
        first = None
        for s in slides:
            if s.get("kind") in TERM_SKIP_KINDS:
                continue
            for role, text in s["parts"]:
                if role not in TERM_ROLES:
                    continue
                masked = text
                for w in longer:
                    masked = masked.replace(w, "\0" * len(w))
                hit = pat.search(masked)
                if hit:
                    first = (s, role, text, hit.start())
                    break
            if first:
                break
        if where not in order:
            R.ng(t.get("id"), f"{word}: defined_in: {where}", "defined_in のスライドが、ビルドした実物にない")
            continue
        if first is None:
            R.ok(t.get("id"), f"{word}: 使われていない。defined_in: {where}")
            continue
        s, role, text, at = first
        quote = f"{word}: 初出 {s['id']}({role})「{short(text[max(0, at - 15):], 40)}」、defined_in: {where}"
        R.judge(order[s["id"]] >= order[where], t.get("id"), quote, f"defined_in のスライド({where})より前の {s['id']} で使われている")


# ---------------------------------------------------------------- 工程8

@check("K08-01", partial="工程0から7の、実装した機械の検査を再実行する。実装していない検査は実行しない")
def k08_01(d, r):
    """再実行は run() が行う。"""


@check("K08-02", needs=[STORY])
def k08_02(d, r):
    for name, s in [(n, s) for n, ss in d.load_dir(SLIDES).items() for s in ss]:
        r.of("K08-02", name).judge(s.get("status") != "blocked", s.get("id"), f"status: {s.get('status')}", "保留のスライドである")


@check("K08-03")
def k08_03(d, r):
    R = r.of("K08-03", STATUS)
    doc = d.load(STATUS) if d.exists(STATUS) else None
    if not isinstance(doc, dict):
        return R.ng(None, STATUS, "状態の記録がない、または読めない")
    for key in ("artifacts", "slides"):
        for name, st in (doc.get(key) or {}).items():
            if isinstance(st, dict):
                R.judge(st.get("state") != "invalid", name, f"state: {st.get('state')}", "合格が無効になっている: " + text_of(st.get("reason")))


@check("K08-09", needs=[SCENARIOS], partial="場面ごとに、実行の記録(runs/場面の識別子--回.yaml)が1つ以上あることを見る")
def k08_09(d, r):
    R = r.of("K08-09", "runs/")
    by = {s.get("scenario"): s for s in dicts(d.load(SCENARIOS))}
    for sid in scenario_ids():
        if by.get(sid, {}).get("applicable") is False:
            R.ok(sid, f"applicable: false、reason: {by[sid].get('reason')}")
            continue
        files = sorted(p.name for p in (d.root / "runs").glob(f"{sid}--*.yaml")) if (d.root / "runs").is_dir() else []
        R.judge(bool(files), sid, f"実行の記録: {files or 'なし'}", "この場面の実行の記録がない")


# ---------------------------------------------------------------- 指摘の採否と、合格基準(工程8、9)
# 指摘は tools/findings.py が、検査セッションの記録(checks/)と読み手の役の記録(runs/)から集める。

@check("K08-15", "K08-11", partial={
    "K08-15": "直すと決めた指摘は、スライドが、指摘を受けた版から変わったことだけを見る。直しが指摘を解消したかは見ない。本編と付録のほかのスライドと、Git の外の資料では、変わったことも見ない",
    "K08-11": "重大度は、裁定が指摘の採否の記録に書いたものを見る"})
def k08_findings(d, r):
    import findings
    R15, R11 = r.of("K08-15", RULINGS), r.of("K08-11", RULINGS)
    rows = findings.state_of(d.root)
    if not rows:
        R15.ok(None, "検査セッションと読み手の役の指摘 0件")
        return R11.ok(None, "指摘 0件")
    for x in rows:
        R15.judge(not x["problem"], x["finding"], f"{x['slide']} {x['kind']}: {x['note']}", x["problem"])
        if x["finding"].startswith("runs/") or (x["row"] or {}).get("severity"):
            sev, choice = (x["row"] or {}).get("severity"), (x["row"] or {}).get("decision")
            bad = f"severity: {sev} が、高、中、低のどれでもない" if sev not in findings.SEVERITIES and findings.is_open(x) else \
                "重大度が高の指摘が残っている" if sev == "高" and findings.is_open(x) else None
            R11.judge(not bad, x["finding"], f"重大度 {sev}、採否 {choice}", bad)


@check("K08-13", partial="検査の報告(09-report.md)に、指摘の番号があることを見る")
def k08_13(d, r):
    import findings
    R = r.of("K08-13", "09-report.md")
    text = d.text("09-report.md") or ""
    rows = [x for x in findings.state_of(d.root) if x["row"] and x["row"].get("decision") != "reject"
            and (findings.is_open(x) or x["row"].get("severity") == "低")]
    if not rows:
        return R.ok(None, "残した指摘と、重大度が低の指摘 0件")
    for x in rows:
        R.judge(f"`{x['finding']}`" in text, x["finding"], f"重大度 {x['row'].get('severity')}、採否 {x['row'].get('decision')}",
                "検査の報告にない。python3 tools/acceptance.py <資料のディレクトリ> --write で作り直す")


@check("K08-16", partial="版の番号が書いてあり、今の作業の場所の履歴にあることを見る。Git の外の資料では、番号の形だけを見る")
def k08_16(d, r):
    import findings
    for name, doc in findings.records(d.root):
        commit = str(doc.get("commit") or "")
        shaped = bool(findings.COMMIT.fullmatch(commit))
        ok = shaped and findings.in_history(d.root, commit) is not False
        r.of("K08-16", name + ".yaml").judge(ok, None, f"commit: {commit or 'なし'}",
                                             "検査か通読の前の版が、Git の履歴にない。" + ("" if shaped else "検査の前にコミットし、その版を書く"))


@check("K09-17", partial="tools/acceptance.py の採点のとおり")
def k09_17(d, r):
    import acceptance
    R = r.of("K09-17", "09-report.md")
    for n, x in enumerate(acceptance.grade(d.root).items, 1):
        got = acceptance.state(x)
        R.judge(got == acceptance.OK, f"基準{n}", x["name"], f"{got}: " + "。".join(f"{what}({detail})" for what, state, detail in x["rows"] if state != acceptance.OK))


# ---------------------------------------------------------------- 文の機械の検査と、語彙の検査

@check("KX-02", "KX-04", partial={"KX-02": "上限は limits.max_commas に書くものとして見る(項目の名前は道具が決めた)",
                                  "KX-04": "上限は limits.max_kanji_run と limits.max_noun_run に書くものとして見る(項目の名前は道具が決めた)。名詞の連なりは kuromojin で切り分け、"
                                           "接頭辞、接尾辞、数、「ため」「こと」のような形式名詞は数えない。語彙表の語と allowed の語は、一つと数える"})
def kx_measure(d, r, texts):
    commas, run, nouns = d.limit("max_commas"), d.limit("max_kanji_run"), d.limit("max_noun_run")
    tokens, error = tokenize_texts([strip_refs(t.value) for t in texts]) if texts else ([], None)
    words = {w["term"] for w in d.terms if isinstance(w.get("term"), str)} | {w for w in as_list(d.terms_doc.get("allowed")) if isinstance(w, str)}
    words = sorted((w for w in words if len(w) > 1), key=len, reverse=True)
    for i, t in enumerate(texts):
        R2, R4 = r.of("KX-02", t.artifact), r.of("KX-04", t.artifact)
        plain = strip_refs(t.value)
        worst = max([s.count("、") for s in sentences(plain)] or [0])
        if commas is None:
            R2.ng(t.where, t.value, "資料の表現規約に、読点の数の上限(limits.max_commas)がない")
        else:
            R2.judge(worst <= commas, t.where, t.value, f"1文の読点が{worst}個で、上限の{commas}個を超える")
        longest = max(re.findall(rf"[{KANJI}]+", plain) or [""], key=len)
        if run is None:
            R4.ng(t.where, t.value, "資料の表現規約に、漢字の連なりの上限(limits.max_kanji_run)がない")
        else:
            problems = [] if len(longest) <= run else [f"漢字が{len(longest)}字連なり(「{longest}」)、上限の{run}字を超える"]
            if error:
                problems.append(error)
            elif nouns is None:
                problems.append("資料の表現規約に、名詞の連なりの上限(limits.max_noun_run)がない")
            else:
                problems += [f"名詞が{n}語連なり(「{run_text}」)、上限の{nouns}語を超える。助詞か動詞で関係を書く。一語として使う組なら、語彙表に登録する"
                             for run_text, n in noun_runs(tokens[i], words) if n > nouns]
            R4.judge(not problems, t.where, t.value, "。".join(problems))


def noun_runs(tokens, words):
    """続く名詞のまとまりごとに、(文字列, 語の数) を返す。words(語彙表の語。長い順)に当たる部分は、一つと数える。"""
    out, run = [], []
    for tok in list(tokens) + [["。", "記号", "", ""]]:
        surface, pos, sub, _ = tok
        if (pos == "接頭詞" or pos == "名詞" and sub not in ("非自立", "代名詞", "数", "副詞可能")) and re.match(rf"[{KANJI}ァ-ヴー]", surface):
            run.append(tok)
            continue
        if run:
            text = "".join(r[0] for r in run)
            starts = [0]
            for r in run:
                starts.append(starts[-1] + len(r[0]))
            i = n = 0
            while i < len(run):
                word = next((w for w in words if text.startswith(w, starts[i]) and starts[i] + len(w) in starts), None)
                if word:
                    i, n = starts.index(starts[i] + len(word)), n + 1
                else:
                    n += run[i][1] != "接頭詞" and run[i][2] != "接尾"
                    i += 1
            out.append((text, n))
            run = []
    return out


# 「平等」「同等」のような語の一部の「等」は数えない
HEDGE_RE = re.compile(r"など|といった|(?<![平同均対上中高初一優劣何])等(?=[、。）」]|[のをがはにでもとへ]|$)")


@check("KX-09")
def kx_hedge(d, r, texts):
    for t in texts:
        worst = max([len(HEDGE_RE.findall(x)) for x in sentences(strip_refs(t.value))] or [0])
        r.of("KX-09", t.artifact).judge(worst <= 1, t.where, t.value, f"1文に、ぼかし(「など」「等」「といった」)が{worst}回ある")


LABEL_RE = re.compile(r"(?:^|\.)label$")
# 名詞で終わらないと言い切れる文末。NON_NOUN_ENDINGS のうち、名詞の終わりにもある形(「ため」「か」など)を除く
LABEL_SENTENCE_RE = re.compile(r"(?:する|した|している|される|された|できる|なる|なった|である|です|ます|ました|れる|られる)$")


@check("KX-10", partial="文で終わる見出しのうち、決まった文末(する、である、ますなど)だけを見つける。「A / B」の形の見出しは、区切りごとに見る")
def kx_label(d, r, texts):
    for t in texts:
        if t.kind == "body" and LABEL_RE.search(t.field):
            bad = [p.strip() for p in strip_refs(t.value).split(" / ") if LABEL_SENTENCE_RE.search(p.strip().rstrip("。"))]
            r.of("KX-10", t.artifact).judge(not bad, t.where, t.value, "見出しが体言止めでない: " + "、".join(f"「{b}」" for b in bad))


def sentence_limit(d, kind):
    """limits.sentence_max_chars から、文の種類の1文の字数の上限を返す。数なら全ての種類に、対応表なら種類か default の値を使う。"""
    limits = d.style.get("limits")
    v = limits.get("sentence_max_chars") if isinstance(limits, dict) else None
    if isinstance(v, dict):
        v = v.get(kind, v.get("default"))
    return v if isinstance(v, int) and not isinstance(v, bool) else None


@check("KX-01", partial="上限は limits.sentence_max_chars に、数か、文の種類(point、claim、summary、text、notes など)ごとの対応表(default を置ける)で書くものとして見る"
                         "(項目の名前は道具が決めた)。「公用文作成の考え方」は、50から60字ほどで読みにくさを意識するとする。題は KX-13 で見るため除く。参照の {} は字数に含めない")
def kx_sentence_length(d, r, texts):
    for t in texts:
        if t.kind == "title":
            continue
        R = r.of("KX-01", t.artifact)
        top = sentence_limit(d, t.kind)
        if top is None:
            R.ng(t.where, t.value, f"資料の表現規約に、1文の字数の上限(limits.sentence_max_chars)が、この種類({t.kind})の分も default もない")
            continue
        longest = max([x.strip() for x in sentences(strip_refs(t.value))] or [""], key=len)
        R.judge(len(longest) <= top, t.where, t.value, f"1文が{len(longest)}字で、上限の{top}字を超える(「{short(longest, 30)}」)")


# 同じ語の繰り返しで数える語。名詞(一般、固有名詞、サ変接続)と、自立の動詞と形容詞。意味の軽い動詞は数えない
REPEAT_NOUNS = ("一般", "固有名詞", "サ変接続")
LIGHT_VERBS = {"する", "ある", "いる", "なる", "できる", "れる", "られる"}


def tokenize_texts(strings):
    """文字列ごとの形態素([表層形, 品詞, 品詞細分類1, 基本形])と、実行できない理由を返す。textlint と一緒に入る kuromojin を使う。"""
    root = Path(__file__).resolve().parent.parent
    if not (root / "node_modules" / "kuromojin").exists():
        return None, "形態素解析の道具(kuromojin)がない。リポジトリの最上位で npm ci を実行する"
    proc = subprocess.run(["node", str(root / "tools" / "textlint" / "tokenize.js")], input=json.dumps(strings, ensure_ascii=False),
                          cwd=root, capture_output=True, text=True)
    try:
        return json.loads(proc.stdout), None
    except ValueError:
        return None, f"形態素解析が失敗した: {short(proc.stderr.strip(), 80)}"


@check("KX-11", partial="「近い位置」を1文の中とし、同じ語(名詞の一般、固有名詞、サ変接続と、自立の動詞と形容詞の基本形。する、ある、なるなどは除く)が"
                         "現れる回数を limits.max_same_word と比べる(範囲と項目の名前は道具が決めた)。語の切り分けは kuromojin による")
def kx_repeat(d, r, texts):
    top = d.limit("max_same_word")
    rows = [(t, x.strip()) for t in texts for x in sentences(strip_refs(t.value))]
    tokens, error = tokenize_texts([x for _, x in rows]) if rows else ([], None)
    problems = {id(t): [] for t in texts}
    if not error and top is not None:
        for (t, x), toks in zip(rows, tokens):
            count = {}
            for surface, pos, sub, base in toks:
                word = base if base != "*" else surface
                if (pos == "名詞" and sub in REPEAT_NOUNS) or (pos in ("動詞", "形容詞") and sub == "自立" and word not in LIGHT_VERBS):
                    if word != "*" and not re.fullmatch(r"[0-9０-９.,%％]+", word):
                        count[word] = count.get(word, 0) + 1
            for word, n in count.items():
                if n > top:
                    problems[id(t)].append(f"1文に「{word}」が{n}回ある。上限は{top}回(「{short(x, 30)}」)")
    for t in texts:
        R = r.of("KX-11", t.artifact)
        if error:
            R.ng(t.where, t.value, error)
        elif top is None:
            R.ng(t.where, t.value, "資料の表現規約に、同じ語の繰り返しの上限(limits.max_same_word)がない")
        else:
            R.judge(not problems[id(t)], t.where, t.value, "。".join(problems[id(t)]))


@check("KX-13", "KX-14",
       partial={"KX-13": "名詞で終わるかは、名詞で終わらないと言い切れる文末(する、である、です、について、助詞など)だけを見つける。字数の上限は limits.title_max_chars",
                "KX-14": "字数の上限は limits.point_max_chars に書くものとして見る(項目の名前は道具が決めた)"})
def kx_title_point(d, r, texts):
    tmax, pmax = d.limit("title_max_chars"), d.limit("point_max_chars")
    for t in texts:
        v = t.value.strip()
        if t.kind == "title":
            problems = []
            if "。" in v:
                problems.append("句点がある")
            end = next((e for e in sorted(NON_NOUN_ENDINGS, key=len, reverse=True) if v.rstrip("。").endswith(e)), None)
            if end:
                problems.append(f"名詞で終わらない(「{end}」で終わる)")
            if tmax is None:
                problems.append("資料の表現規約に、題の字数の上限(limits.title_max_chars)がない")
            elif len(v) > tmax:
                problems.append(f"{len(v)}字で、上限の{tmax}字を超える")
            r.of("KX-13", t.artifact).judge(not problems, t.where, v, "。".join(problems))
        elif t.kind == "point":
            problems = []
            if len(sentences(v)) != 1:
                problems.append("1文でない")
            end = next((e for e in BAD_POINT_ENDINGS if v.rstrip("。").endswith(e)), None)
            if end:
                problems.append(f"文末が「{end}」である")
            if pmax is None:
                problems.append("資料の表現規約に、要点の字数の上限(limits.point_max_chars)がない")
            elif len(v) > pmax:
                problems.append(f"{len(v)}字で、上限の{pmax}字を超える")
            r.of("KX-14", t.artifact).judge(not problems, t.where, v, "。".join(problems))


@check("KX-15", "KX-16",
       partial={"KX-15": "IDの書式は、資料にあるIDと、定義の例の形(F001、Q1.1、T-xxx、ch1-s1 など)とする",
                "KX-16": "句点の決まりは、スライド仕様の中身(body)の文にだけ当てる"})
def kx_notation(d, r, texts):
    known = sorted(d.all_ids(), key=len, reverse=True)
    for t in texts:
        plain = strip_refs(t.value)
        found = [m.group() for m in ID_RE.finditer(plain)]
        found += [i for i in known if i in plain and i not in found and re.search(r"(?<![A-Za-z0-9_-])" + re.escape(i) + r"(?![A-Za-z0-9_-])", plain)]
        r.of("KX-15", t.artifact).judge(not found, t.where, t.value, "内部のIDがある: " + "、".join(found))
        problems = []
        if re.search(r"[０-９]", plain):
            problems.append("全角の数字がある")
        if re.search(r"[Ａ-Ｚａ-ｚ]", plain):
            problems.append("全角の英字がある")
        mention = re.sub(r"「[^」]{1,3}」", "「」", plain)    # 「,」のように、記号そのものを挙げた箇所は数えない
        if re.search(r"[()]", mention):
            problems.append("半角の括弧がある")
        if re.search(r"[､｡]|(?<!\d),|,(?!\d)|(?<![A-Za-z0-9])\.|\.(?![A-Za-z0-9])", mention):
            problems.append("半角の句読点がある")
        if t.kind == "body":
            n = plain.count("。")
            if n == 1 and plain.rstrip().endswith("。"):
                problems.append("1文だけの項目に句点がある")
            elif n >= 1 and not plain.rstrip().endswith("。"):
                problems.append("複数の文なのに、句点のない文がある")
        r.of("KX-16", t.artifact).judge(not problems, t.where, t.value, "。".join(problems))


@check("KX-17", "KX-18", "KX-19", needs=[TERMS],
       partial={"KX-17": "形態素解析をしない。登録した語を消して残った、漢字、カタカナ、英字の並びを、登録のない語とする。ひらがなだけの語は拾わない。"
                         "要約の文、主張、題、要点だけを見る。説明、表のセル、ノートなど、一般語の辞書を使う文は見ない",
                "KX-19": "長音の有無、全角と半角、漢字の間の送り仮名の揺れを見る。語の末尾の送り仮名の揺れは見ない"})
def kx_vocabulary(d, r, texts):
    voc = Vocabulary(d)
    for t in texts:
        if t.kind in STRICT_KINDS:
            words = list(dict.fromkeys(voc.unknown(t.value)))
            r.of("KX-17", t.artifact).judge(not words, t.where, t.value, "語彙表にも allowed にもない語がある: " + "、".join(words))
        banned = voc.banned_in(t.value)
        r.of("KX-18", t.artifact).judge(not banned, t.where, t.value, "banned の語がある: " + "、".join(banned))
        var = voc.variants(t.value)
        r.of("KX-19", t.artifact).judge(not var, t.where, t.value, "語彙表の語と表記が違う語がある: " + "、".join(var))


# 語彙表にない言い回しの揺れ(KX-28)。呼び名の句の主要部になる語
NAMING_HEADS = ("呼び方", "言い方", "呼び名", "用語", "言葉", "名前", "名称", "語")
DRIFT_ARTIFACT_STAGE = {CLAIMS: 2, CHAPTERS: 3, STORY: 4}


def noun_chunks(toks):
    """名詞句を取り出す。名詞の並び(単位)を「の」でつないだもの。単位の直前の、言い切りの形の動詞(「数える語」)も単位に含める。
    名詞句ごとに、単位の表層の並びを返す。"""
    out, chunk, unit = [], [], []

    def close_unit():
        if unit:
            chunk.append("".join(unit))
            unit.clear()

    def close_chunk():
        close_unit()
        if chunk:
            out.append(list(chunk))
            chunk.clear()

    for i, (surface, pos, sub, base) in enumerate(toks):
        prev = toks[i - 1] if i else None
        verb = prev is not None and prev[1] == "動詞" and prev[2] == "自立"
        if pos == "名詞" and sub == "接尾" and surface == "方" and not unit and verb:
            unit.extend([prev[0], surface])        # 「呼び方」は、動詞と接尾の「方」に分かれる
        elif pos == "名詞" and (sub not in ("非自立", "数", "代名詞", "副詞可能", "接尾") or (sub == "接尾" and unit)):
            if not unit and not chunk and verb and prev[0] == prev[3]:
                unit.append(prev[0])
            unit.append(surface)
        elif pos == "助詞" and sub == "連体化" and unit:
            close_unit()
        elif not (pos == "動詞" and sub == "自立" and i + 1 < len(toks) and toks[i + 1][0] == "方" and toks[i + 1][2] == "接尾"):
            close_chunk()
    close_chunk()
    return out


def naming_phrases(toks, terms):
    """語彙表にない呼び名の句(「数字の言葉」「数える語」)。主要部が NAMING_HEADS の語で、修飾する部分を持つもの。"""
    found = []
    for chunk in noun_chunks(toks):
        for i, unit in enumerate(chunk):
            head = next((h for h in NAMING_HEADS if unit.endswith(h)), None)
            if head is None:
                continue
            phrase = (chunk[i - 1] + "の" + unit) if i else unit
            if phrase != head and phrase not in terms:
                found.append((phrase, head))
    return found


def goal_action(toks):
    """文末が「〜できる」の文(到達目標の形)の、動作の語。サ変の名詞(「表記できる」)か、「〜ことができる」の動詞の基本形。"""
    words = [t for t in toks if t[1] != "記号"]
    if len(words) < 2 or words[-1][3] != "できる":
        return None
    if words[-2][2] == "サ変接続":
        return words[-2][3]
    if len(words) >= 4 and words[-2][0] == "が" and words[-3][0] == "こと":
        return words[-4][3] if words[-4][3] != "*" else words[-4][0]
    return None


@check("KX-28", needs=[TERMS],
       partial="kuromojin で名詞句を切り出し、次の3つの型だけを候補にする。"
               "呼び名の句(主要部が語、言葉など)どうしで修飾の部分が漢字を共有するもの。最後の名詞だけが違う2つの題。"
               "文末が「〜できる」の文の動作の語が、ほかの題、要点、主張にないもの。"
               "工程の文に、それより前の工程の題、要点、主張を加えて比べる。類義語の辞書を使わない")
def kx_term_drift(d, r, texts):
    strict = [t for t in texts if t.kind in STRICT_KINDS]
    if not strict:
        return
    stage = DRIFT_ARTIFACT_STAGE.get(strict[0].artifact, 7)
    pool = [t for s in KX_STAGES if s < stage for t in stage_texts(d, s) if t.kind in STRICT_KINDS] + strict
    tokens, error = tokenize_texts([strip_refs(t.value) for t in pool])
    if error:
        for t in strict:
            r.of("KX-28", t.artifact).ng(t.where, t.value, error)
        return
    terms = set(Vocabulary(d).terms)
    problems = {id(t): [] for t in pool}
    # 呼び名の句どうし
    names = {}
    for t, toks in zip(pool, tokens):
        for phrase, head in naming_phrases(toks, terms):
            names.setdefault(phrase, (head, []))[1].append(t)
    for p, q in itertools.combinations(sorted(names), 2):
        if p in q or q in p:
            continue
        shared = set(re.findall(rf"[{KANJI}]", p[:-len(names[p][0])])) & set(re.findall(rf"[{KANJI}]", q[:-len(names[q][0])]))
        if shared:
            for a, b in ((p, q), (q, p)):
                for t in names[a][1]:
                    problems[id(t)].append(f"語彙表にない呼び名「{a}」と「{b}」が、同じものを指すか分からない(「{'」「'.join(sorted(shared))}」が共通)")
    # 最後の名詞だけが違う題
    titles = [(t, toks) for t, toks in zip(pool, tokens) if t.kind == "title"]
    for (t, a), (u, b) in itertools.combinations(titles, 2):
        if (t.value != u.value and len(a) == len(b) >= 3 and [x[0] for x in a[:-1]] == [x[0] for x in b[:-1]]
                and a[-2][2] == "連体化" and a[-1][1] == b[-1][1] == "名詞"):
            problems[id(t)].append(f"題が「{u.value}」({u.item})と、最後の語だけ違う")
            problems[id(u)].append(f"題が「{t.value}」({t.item})と、最後の語だけ違う")
    # 到達目標の形の文の、動作の語
    for t, toks in zip(pool, tokens):
        if t.kind == "title":
            continue
        word = goal_action(toks)
        if word and not any(u.value != t.value and any(word in (x[0], x[3]) for x in other) for u, other in zip(pool, tokens)):
            problems[id(t)].append(f"「〜できる」の動作の語「{word}」が、ほかの題、要点、主張にない。本文の語と言い換えていないか")
    for t in strict:
        found = list(dict.fromkeys(problems[id(t)]))
        r.of("KX-28", t.artifact).judge(not found, t.where, t.value, "。".join(found))


@check("KX-23", needs=[STYLE])
def kx_23(d, r, texts):
    """資料の表現規約の規則のうち、forbid(使わない語句)を持つもの。書式は docs/style-rules.md の「規約の構成」。"""
    rules = []
    for rule in dicts((d.load(STYLE) or {}).get("rules") if isinstance(d.load(STYLE), dict) else None):
        words = [w for w in as_list(rule.get("forbid")) if isinstance(w, str) and w]
        if words:
            skip = {e.get("slide") if isinstance(e, dict) else e for e in as_list(rule.get("exceptions"))}
            rules.append((rule.get("id"), words, skip))
    if not rules:
        return r.of("KX-23", STYLE).ok(None, "forbid を持つ規則がない")
    for t in texts:
        hits = [f"{rid} の「{w}」" for rid, words, skip in rules if t.item not in skip for w in words if w in t.value]
        r.of("KX-23", t.artifact).judge(not hits, t.where, t.value, "資料の表現規約で使わないとした語句がある: " + "、".join(hits))


# textlint の規則と、検査のIDの対応。辞書(prh)の指摘は、辞書の prh の欄の先頭の [KX-xx] で振り分ける
TEXTLINT_RULES = {
    "no-doubled-joshi": "KX-03",
    "ja-no-redundant-expression": "KX-05",
    "ja-hiragana-keishikimeishi": "KX-20",
    "ja-hiragana-hojodoushi": "KX-20",
    "ja-hiragana-fukushi": "KX-20",
    "no-double-negative-ja": "KX-21",
    "no-doubled-conjunctive-particle-ga": "KX-22",
}
TEXTLINT_IDS = ("KX-03", "KX-05", "KX-06", "KX-07", "KX-08", "KX-12", "KX-20", "KX-21", "KX-22")
PRH_ID_RE = re.compile(r"\[(KX-\d\d)\]")
# 「AのBのC」。英字の語との間の空白、語の後の括弧書き、「ほか」「うち」などの仮名の名詞も、続きとみなす。括弧の中と、見出しの「A / B」の切れ目は数えない
_NO_WORD = rf"(?:[{KANJI}ァ-ヴーA-Za-z0-9$][{KANJI}ァ-ヴーA-Za-z0-9$+._ -]*|(?:[{KANJI}]+[いきしちみりえけせめれげ]){{1,2}}|[{KANJI}]*(?:ほか|うち|もの|こと|とおり|ごと|まま))(?:（[^（）]*）|「[^「」]*」)?"
_NO_UNIT_RE = re.compile(rf"{_NO_WORD} ?の ?")
NO_CHAIN_RE = re.compile(rf"(?:{_NO_WORD} ?の ?)+(?={_NO_WORD})")


def textlint_messages(texts):
    """文を成果物ごとに1つのファイルにまとめて textlint に渡し、(文ごとの指摘, 実行できない理由)を返す。

    文ごとの指摘は、id(文) から [(検査のID, 指摘の文)] への対応である。文と文の間に空の行を置き、行の番号で文に戻す。
    """
    root = Path(__file__).resolve().parent.parent
    exe = root / "node_modules" / ".bin" / "textlint"
    if not exe.exists():
        return None, "textlint がない。リポジトリの最上位で npm ci を実行する"
    found = {id(t): [] for t in texts}
    groups = {}
    for t in texts:
        groups.setdefault(t.artifact, []).append(t)
    with tempfile.TemporaryDirectory() as tmp:
        spans = {}
        for n, items in enumerate(groups.values()):
            lines, rows = [], []
            for t in items:
                start = len(lines) + 1
                lines.extend(strip_refs(t.value).replace("\r", "").split("\n"))
                rows.append((start, len(lines), t))
                lines.append("")
            path = Path(tmp) / f"{n}.txt"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            spans[str(path.resolve())] = rows
        if not spans:
            return found, None
        proc = subprocess.run([str(exe), "--format", "json", "--config", str(root / ".textlintrc.json"), *spans],
                              cwd=root, capture_output=True, text=True)
        try:
            results = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return None, "textlint を実行できない: " + (proc.stderr.strip().splitlines() or ["理由が出ていない"])[0]
    for result in results:
        rows = spans.get(str(Path(result["filePath"]).resolve()), [])
        for m in result.get("messages", []):
            text = " ".join(m.get("message", "").split())
            if m.get("ruleId") == "prh":
                hit = PRH_ID_RE.search(text)
                cid = hit.group(1) if hit else None
            else:
                cid = TEXTLINT_RULES.get(m.get("ruleId"))
            for start, end, t in rows:
                if cid and start <= m.get("line", 0) <= end:
                    found[id(t)].append((cid, text))
    return found, None


DESUMASU_RE = re.compile(r"(?:です|ます|でした|ました|ません|でしょう|ましょう|ください)$")
JOTAI_RE = re.compile(r"(?:である|であった|であろう|だ|だった|だろう|ない|なかった|[うくすつぬふむゆるたい])$")
STYLE_KINDS = ("point", "claim", "summary", "text", "notes")


def sentence_styles(texts):
    """成果物ごとに文末を数え、少ない方の文体の文を、id(文) から理由への対応で返す。"""
    out, groups = {}, {}
    for t in texts:
        if t.kind not in STYLE_KINDS:
            continue
        for s in sentences(strip_refs(t.value)):
            s = s.strip().rstrip("」）)")
            style = "です・ます調" if DESUMASU_RE.search(s) else "常体" if JOTAI_RE.search(s) else None
            if style:
                groups.setdefault(t.artifact, []).append((t, style, s))
    for rows in groups.values():
        count = {"です・ます調": 0, "常体": 0}
        for _, style, _ in rows:
            count[style] += 1
        if not all(count.values()):
            continue
        minor = "です・ます調" if count["です・ます調"] <= count["常体"] else "常体"
        for t, style, s in rows:
            if style == minor:
                out.setdefault(id(t), []).append(
                    f"文末が{style}である(「{s[-12:]}」)。この成果物は、です・ます調が{count['です・ます調']}文、常体が{count['常体']}文で混在している")
    return out


@check(*TEXTLINT_IDS, partial={
    "KX-03": "同じ助詞の重なりは textlint の no-doubled-joshi で見る(連体化の「の」と、並立の「も」「や」は除く)。「の」の連続は、「名詞+の」が続く数を limits.max_no_chain と比べる(項目の名前は道具が決めた)",
    "KX-05": "辞書は tools/textlint/redundant.yml と、textlint-rule-ja-no-redundant-expression が持つもの",
    "KX-06": "辞書は tools/textlint/decoration.yml",
    "KX-07": "辞書は tools/textlint/openers.yml",
    "KX-08": "辞書は tools/textlint/translationese.yml(英語の直訳に由来する言い回し)",
    "KX-12": "成果物ごとに、要点、主張、要約、説明、ノートの文末を、です・ます調と、常体(である調と、動詞と形容詞の終止形)に分け、少ない方を挙げる。体言止めは数えない",
    "KX-20": "辞書は tools/textlint/kobun.yml。形式名詞、補助動詞、副詞の仮名書きは textlint の規則で見る。常用漢字表にない字は見ない"})
def kx_textlint(d, r, texts):
    found, error = textlint_messages(texts)
    chain = d.limit("max_no_chain")
    styles = sentence_styles(texts)
    for t in texts:
        hits = found.get(id(t), []) if found is not None else []
        for cid in TEXTLINT_IDS:
            R = r.of(cid, t.artifact)
            if error:
                R.ng(t.where, t.value, error)
                continue
            problems = [m for c, m in hits if c == cid]
            if cid == "KX-12":
                problems += styles.get(id(t), [])
            if cid == "KX-03":
                if chain is None:
                    R.ng(t.where, t.value, "資料の表現規約に、「の」の連続の上限(limits.max_no_chain)がない")
                    continue
                for run in NO_CHAIN_RE.findall(strip_refs(t.value)):
                    n = len(_NO_UNIT_RE.findall(run))
                    if n > chain:
                        problems.append(f"「の」が{n}回続く(「{run.strip()}」)。上限は{chain}回")
            R.judge(not problems, t.where, t.value, "。".join(problems))


KX_FUNCTIONS = (kx_measure, kx_hedge, kx_label, kx_sentence_length, kx_repeat, kx_title_point, kx_notation, kx_vocabulary, kx_term_drift, kx_textlint, kx_23, kx_32, kx_34)
KX_STAGES = (1, 2, 3, 4, 7)
KX_NEEDS = {1: [SOURCES], 2: [CLAIMS], 3: [CHAPTERS], 4: [STORY], 7: [STORY]}


# ---------------------------------------------------------------- 書式(台帳にない確かめ)

def check_format(d, names, required):
    """成果物の書式と、IDの参照先を確かめる。(成果物, 箇所, 誤り) の一覧を返す。"""
    errors = []

    def err(name, where, message):
        errors.append((name, where, message))

    def need(name, item, where, keys):
        for k in keys:
            if k not in item or item[k] is None and k not in ("parent", "hypothesis"):
                err(name, where, f"{k} がない")

    def enum(name, where, key, value, allowed):
        if value is not None and value not in allowed:
            err(name, where, f"{key}: {value} は、定めた値({'、'.join(sorted(map(str, allowed)))})でない")

    def refs(name, where, key, values, pool, label):
        for v in as_list(values):
            if v not in pool:
                err(name, where, f"{key}: {v} が{label}にない")

    def unique(name, ids):
        seen = set()
        for i in ids:
            if i in seen:
                err(name, str(i), "id が重なっている")
            seen.add(i)

    for name in names:
        kind = ARTIFACTS[name][1]
        if name in (SAMPLES, SLIDES):
            if not (d.root / name).is_dir():
                if name in required:
                    err(name, "", "ディレクトリがない")
                continue
            d.load_dir(name)
        elif not d.exists(name):
            if name in required and name not in OPTIONAL:
                err(name, "", "ファイルがない")
            continue
        elif kind:
            d.load(name)
    for name, why in d.broken.items():
        err(name, "", why)

    have = lambda n: n in names and n not in d.broken and (d.exists(n) if not n.endswith("/") else (d.root / n).is_dir())
    facts, plan, claims = d.facts, d.plan, d.claims
    hyps = {h.get("id") for h in dicts(d.load(HYPS))} if d.exists(HYPS) else set()
    els, rels, scs = (d.model_ids(k) for k in ("elements", "relations", "scenarios"))
    story = d.story_by_id
    chapter_ids = {c.get("id") for c in d.chapters}

    if have(BRIEF):
        b = d.brief
        for item in brief_items():
            if item not in b:
                err(BRIEF, item, "項目がない")
            elif b[item]["state"] not in BRIEF_STATES:
                err(BRIEF, item, f"状態: {b[item]['state']} は、確定、推定、未定のいずれでもない")
            elif b[item]["state"] == "未定" and not d.brief_attrs(item, "決める人と時期"):
                err(BRIEF, item, "未定の項目に「- 決める人と時期: 」がない")
    if have(STYLE):
        st = d.load(STYLE)
        enum(STYLE, "production", "production", st.get("production"), set(PRODUCTIONS))
        for key in ("limits", "point_position"):
            if key in st and not isinstance(st[key], dict):
                err(STYLE, key, "項目の集まりでない")
        for i, rule in enumerate(dicts(st.get("rules"))):
            need(STYLE, rule, f"rules[{i}]", ("id", "rule", "check"))
            enum(STYLE, f"rules[{i}]", "check", rule.get("check"), {"structure", "mechanical", "inspection"})
            if "forbid" in rule:
                words = rule.get("forbid")
                if not (isinstance(words, list) and words and all(isinstance(w, str) and w for w in words)):
                    err(STYLE, f"rules[{i}].forbid", "語句の並びでない")
                elif rule.get("check") != "mechanical":
                    err(STYLE, f"rules[{i}].check", "forbid を持つ規則は、check を mechanical にする")
    if have(ACCEPT):
        doc = d.load(ACCEPT)
        enum(ACCEPT, "distribution", "distribution", doc.get("distribution"), {"internal", "external"})
        for i, x in enumerate(dicts(doc.get("confirmed"))):
            need(ACCEPT, x, f"confirmed[{i}]", ("item", "by", "on", "version", "result"))
            enum(ACCEPT, f"confirmed[{i}]", "item", x.get("item"), {"powerpoint", "image-rights"})
            enum(ACCEPT, f"confirmed[{i}]", "result", x.get("result"), {"ok", "ng"})
    if have(HANDOVER):
        known = chapter_ids | {"all", "appendix"}
        for key, rows in (d.load(HANDOVER) or {}).items():
            if key not in known:
                err(HANDOVER, str(key), "章のIDでも all でもない")
            if not (isinstance(rows, list) and all(isinstance(x, str) and x.strip() for x in rows)):
                err(HANDOVER, str(key), "文の並びでない")
    if have(RULINGS):
        import findings
        items = dicts(d.load(RULINGS))
        unique(RULINGS, [x.get("finding") for x in items])
        real = {x["finding"] for x in findings.findings(d.root)}
        for x in items:
            w = str(x.get("finding"))
            if x.get("finding") not in real:
                err(RULINGS, w, "この番号の指摘が、検査と通読の記録にない")
            enum(RULINGS, w, "decision", x.get("decision"), {None, *findings.DECISIONS})
            enum(RULINGS, w, "severity", x.get("severity"), {None, *findings.SEVERITIES})
    if have(PROMISES):
        items = dicts((d.load(PROMISES) or {}).get("promises"))
        unique(PROMISES, [x.get("id") for x in items])
        for x in items:
            w = str(x.get("id"))
            need(PROMISES, x, w, ("id", "what", "from", "due"))
            if not re.fullmatch(r"PM-\d+", w):
                err(PROMISES, w, "id が PM-数字 の形でない")
            if x.get("due") not in range(0, 10):
                err(PROMISES, w, "due が工程の番号(0から9)でない")
    if have(HYPS):
        items = dicts(d.load(HYPS))
        unique(HYPS, [h.get("id") for h in items])
        for h in items:
            need(HYPS, h, str(h.get("id")), ("id", "statement", "proposed_by"))
            enum(HYPS, str(h.get("id")), "proposed_by", h.get("proposed_by"), {"user", "session"})
    if have(PLAN):
        items = dicts(d.load(PLAN))
        unique(PLAN, [q.get("id") for q in items])
        for q in items:
            w = str(q.get("id"))
            need(PLAN, q, w, ("id", "question", "parent"))
            if q.get("parent") is not None:
                refs(PLAN, w, "parent", q.get("parent"), plan, "探索の計画")
            enum(PLAN, w, "priority", q.get("priority"), {"high", "low"})
            enum(PLAN, w, "result", q.get("result"), RESULTS)
    if have(SOURCES):
        items = dicts(d.load(SOURCES))
        unique(SOURCES, [f.get("id") for f in items])
        for f in items:
            w = str(f.get("id"))
            need(SOURCES, f, w, ("id", "kind", "statement", "verified"))
            enum(SOURCES, w, "kind", f.get("kind"), FACT_KINDS)
            if "verified" in f and not isinstance(f["verified"], bool):
                err(SOURCES, w, "verified が true でも false でもない")
            if have(PLAN):
                refs(SOURCES, w, "answers", f.get("answers"), plan, "探索の計画")
            if "class" in f and have(TERMS):
                refs(SOURCES, w, "class", f.get("class"), {t.get("id") for t in d.terms}, "語彙表")
            if f.get("superseded_by"):
                refs(SOURCES, w, "superseded_by", f["superseded_by"], facts, "素材台帳")
            if isinstance(f.get("stance"), dict):
                if have(HYPS):
                    refs(SOURCES, w, "stance", list(f["stance"]), hyps, "仮説の一覧")
                for v in f["stance"].values():
                    enum(SOURCES, w, "stance", v, STANCES)
            if f.get("kind") == "derived" and not f.get("formula"):
                err(SOURCES, w, "derived に formula がない")
            if f.get("kind") == "image":
                need(SOURCES, f, w, ("file",))
                unique(SOURCES, [f"{w} regions {x.get('id')}" for x in dicts(f.get("regions"))])
                for x in dicts(f.get("regions")):
                    wr = f"{w} regions {x.get('id')}"
                    need(SOURCES, x, wr, ("id", "label", "box", "box_origin"))
                    enum(SOURCES, wr, "box_origin", x.get("box_origin"), {"recorded", "user", "estimated"})
                    box = x.get("box")
                    if box is not None and not (isinstance(box, list) and len(box) == 4 and all(isinstance(n, (int, float)) for n in box)):
                        err(SOURCES, wr, "box が4つの数値(左、上、幅、高さ)でない")
                    if x.get("element") and have(MODEL):
                        refs(SOURCES, wr, "element", x["element"], els, "仕組みの定義の要素")
    if have(MODEL):
        for key, pool in (("elements", els), ("relations", rels), ("scenarios", scs)):
            unique(MODEL, [e.get("id") for e in dicts(d.model.get(key))])
        for e in els.values():
            need(MODEL, e, e["id"], ("kind", "name"))
        for e in rels.values():
            need(MODEL, e, e["id"], ("kind", "from", "to"))
            refs(MODEL, e["id"], "from", e.get("from"), els, "要素")
            refs(MODEL, e["id"], "to", e.get("to"), els, "要素")
            refs(MODEL, e["id"], "summarizes", e.get("summarizes"), rels, "つながり")
        for e in scs.values():
            need(MODEL, e, e["id"], ("name", "steps"))
            refs(MODEL, e["id"], "steps", e.get("steps"), rels, "つながり")
        if have(SOURCES):
            for pool in (els, rels, scs):
                for e in pool.values():
                    refs(MODEL, e["id"], "evidence", e.get("evidence"), facts, "素材台帳")
    if have(TERMS):
        doc = d.terms_doc
        unique(TERMS, [t.get("id") for t in d.terms])
        tids = {t.get("id") for t in d.terms}
        for t in d.terms:
            w = str(t.get("id"))
            need(TERMS, t, w, ("id", "term", "kind", "definition"))
            enum(TERMS, w, "kind", t.get("kind"), {"noun", "action"})
            refs(TERMS, w, "not", t.get("not"), tids, "語彙表")
            refs(TERMS, w, "excludes", t.get("excludes"), tids - {t.get("id")}, "語彙表(自分を除く)")
            refs(TERMS, w, "members", t.get("members"), tids - {t.get("id")}, "語彙表(自分を除く)")
            if t.get("defined_in") and have(STORY):
                refs(TERMS, w, "defined_in", t["defined_in"], story, "ストーリーライン")
        # 1つの語は1つの概念だけを指す。同じ語を、登録と使わない語の両方に置かない(SKOS の S13、S14 に当たる)
        seen_terms = {}
        for t in d.terms:
            if isinstance(t.get("term"), str):
                if t["term"] in seen_terms:
                    err(TERMS, str(t.get("id")), f"term の {t['term']} が {seen_terms[t['term']]} と重なっている")
                seen_terms.setdefault(t["term"], str(t.get("id")))
            if t.get("id") in as_list(t.get("not")):
                err(TERMS, str(t.get("id")), "not が自分を指している")
        for i, b in enumerate(dicts(doc.get("banned"))):
            need(TERMS, b, f"banned[{i}]", ("term", "reason"))
            refs(TERMS, f"banned[{i}]", "use", b.get("use"), tids, "語彙表")
            if b.get("term") in seen_terms:
                err(TERMS, f"banned[{i}]", f"使わない語の {b['term']} が、{seen_terms[b['term']]} の term として登録されている")
        if not all(isinstance(a, str) for a in as_list(doc.get("allowed"))):
            err(TERMS, "allowed", "語でないものがある")
    if have(ANSWERS):
        for a in dicts(d.load(ANSWERS)):
            w = str(a.get("question"))
            need(ANSWERS, a, w, ("question", "answer"))
            if have(PLAN):
                refs(ANSWERS, w, "question", a.get("question"), plan, "探索の計画")
                refs(ANSWERS, w, "from", a.get("from"), plan, "探索の計画")
            if have(SOURCES):
                refs(ANSWERS, w, "evidence", a.get("evidence"), facts, "素材台帳")
    if have(CLAIMS):
        doc = d.claims_doc
        for k in ("answer", "summary", "hypothesis", "axis", "claims"):
            if k not in doc:
                err(CLAIMS, "", f"{k} がない")
        if doc.get("hypothesis") is not None and have(HYPS):
            refs(CLAIMS, "", "hypothesis", doc["hypothesis"], hyps, "仮説の一覧")
        unique(CLAIMS, [c.get("id") for c in dicts(doc.get("claims"))])
        for c in dicts(doc.get("claims")):
            w = str(c.get("id"))
            need(CLAIMS, c, w, ("id", "statement", "question"))
            if have(PLAN):
                refs(CLAIMS, w, "question", c.get("question"), plan, "探索の計画")
            if have(SOURCES):
                refs(CLAIMS, w, "evidence", c.get("evidence"), facts, "素材台帳")
            for i, o in enumerate(dicts(c.get("objections"))):
                need(CLAIMS, o, f"{w} objections[{i}]", ("objection", "response"))
                if have(SOURCES):
                    refs(CLAIMS, f"{w} objections[{i}]", "evidence", o.get("evidence"), facts, "素材台帳")
        for i, c in enumerate(dicts(doc.get("contradictions"))):
            need(CLAIMS, c, f"contradictions[{i}]", ("fact", "handling"))
            enum(CLAIMS, f"contradictions[{i}]", "handling", c.get("handling"), {"rebut", "qualify", "change"})
            if have(SOURCES):
                refs(CLAIMS, f"contradictions[{i}]", "fact", c.get("fact"), facts, "素材台帳")
    if have(CHAPTERS):
        doc = d.load(CHAPTERS)
        order = doc.get("order") if isinstance(doc.get("order"), dict) else {}
        if not order:
            err(CHAPTERS, "order", "order がない")
        enum(CHAPTERS, "order", "conclusion", order.get("conclusion"), {"first", "last"})
        enum(CHAPTERS, "order", "basis", order.get("basis"), {"time", "structure", "importance"})
        if not d.chapters:
            err(CHAPTERS, "chapters", "章がない")
        unique(CHAPTERS, [c.get("id") for c in d.chapters] + [s.get("id") for c in d.chapters for s in dicts(c.get("sections"))])
        for ch in d.chapters:
            w = str(ch.get("id"))
            need(CHAPTERS, ch, w, ("id", "kind"))
            enum(CHAPTERS, w, "kind", ch.get("kind"), {"intro", "body", "closing"})
            if have(CLAIMS):
                refs(CHAPTERS, w, "claims", ch.get("claims"), claims, "主張の骨子")
            for s in dicts(ch.get("sections")):
                ws = str(s.get("id"))
                need(CHAPTERS, s, ws, ("id",))
                enum(CHAPTERS, ws, "point_from", s.get("point_from"), {"chapter"})
                if have(PLAN):
                    refs(CHAPTERS, ws, "from", s.get("from"), plan, "探索の計画")
        for i, o in enumerate(dicts(doc.get("omitted"))):
            need(CHAPTERS, o, f"omitted[{i}]", ("question",))
            enum(CHAPTERS, f"omitted[{i}]", "to", o.get("to"), {"appendix", "drop"})
            if have(PLAN):
                refs(CHAPTERS, f"omitted[{i}]", "question", o.get("question"), plan, "探索の計画")
        for i, c in enumerate(dicts(doc.get("contradictions"))):
            need(CHAPTERS, c, f"contradictions[{i}]", ("fact", "chapter"))
            refs(CHAPTERS, f"contradictions[{i}]", "chapter", c.get("chapter"), chapter_ids, "章構成")
            if have(SOURCES):
                refs(CHAPTERS, f"contradictions[{i}]", "fact", c.get("fact"), facts, "素材台帳")
        for i, o in enumerate(dicts(doc.get("objections"))):
            need(CHAPTERS, o, f"objections[{i}]", ("claim", "index", "to"))
            enum(CHAPTERS, f"objections[{i}]", "to", o.get("to"), {"body", "appendix"})
            if have(CLAIMS) and o.get("claim") is not None:
                n = len(dicts(claims.get(o["claim"], {}).get("objections")))
                if o["claim"] not in claims or not isinstance(o.get("index"), int) or not 0 <= o["index"] < n:
                    err(CHAPTERS, f"objections[{i}]", f"claim: {o.get('claim')}、index: {o.get('index')} の反論が主張の骨子にない")
    if have(STORY):
        unique(STORY, [s.get("id") for s in d.story])
        for s in d.story:
            w = str(s.get("id"))
            need(STORY, s, w, ("id", "chapter"))
            if have(CHAPTERS) and s.get("chapter") != "appendix":
                refs(STORY, w, "chapter", s.get("chapter"), chapter_ids, "章構成")
            enum(STORY, w, "role", s.get("role"), roles_vocab())
            enum(STORY, w, "point_from", s.get("point_from"), {"section"})
            enum(STORY, w, "provenance", s.get("provenance"), {"cited", "proposal", "practice"})
            if have(PLAN):
                refs(STORY, w, "from", s.get("from"), plan, "探索の計画")
            if have(SOURCES):
                refs(STORY, w, "evidence", s.get("evidence"), facts, "素材台帳")
                refs(STORY, w, "contradiction", s.get("contradiction"), facts, "素材台帳")
            if s.get("appendix_of"):
                target = story.get(s["appendix_of"])
                if not target or target.get("chapter") == "appendix":
                    err(STORY, w, f"appendix_of: {s['appendix_of']} が本編のスライドでない")
            if isinstance(s.get("objection"), dict) and have(CLAIMS):
                o = s["objection"]
                n = len(dicts(claims.get(o.get("claim"), {}).get("objections")))
                if o.get("claim") not in claims or not isinstance(o.get("index"), int) or not 0 <= o["index"] < n:
                    err(STORY, w, f"objection: {o} の反論が主張の骨子にない")
    if have(STATES):
        for st in dicts(d.load(STATES)):
            w = str(st.get("chapter"))
            need(STATES, st, w, ("chapter", "entry", "exit"))
            if have(CHAPTERS):
                refs(STATES, w, "chapter", st.get("chapter"), chapter_ids, "章構成")
            for key in ("entry", "exit"):
                part = st.get(key)
                if part is not None and not isinstance(part, dict):
                    err(STATES, w, f"{key} が項目の集まりでない")
                elif isinstance(part, dict) and have(CLAIMS):
                    refs(STATES, w, f"{key}.accepted", part.get("accepted"), claims, "主張の骨子")
    if have(SCENARIOS):
        for i, s in enumerate(dicts(d.load(SCENARIOS))):
            need(SCENARIOS, s, f"[{i}]", ("scenario",))
            enum(SCENARIOS, f"[{i}]", "scenario", s.get("scenario"), set(scenario_ids()))
    if have(PROOF):
        items = dicts(d.load(PROOF))
        unique(PROOF, [p.get("id") for p in items])
        for p in items:
            w = str(p.get("id"))
            need(PROOF, p, w, ("id",))
            if have(STORY):
                refs(PROOF, w, "id", p.get("id"), story, "ストーリーライン")
            enum(PROOF, w, "base", p.get("base"), {"none", "image"})
            for h in as_list(p.get("holds")):
                enum(PROOF, w, "holds", h, implications_vocab())
            if "real" in p and not isinstance(p["real"], bool):
                err(PROOF, w, "real が true でも false でもない")
    if have(PATTERNS):
        for i, t in enumerate(d.table):
            w = f"[{i}]"
            need(PATTERNS, t, w, ("relation", "size", "base", "pattern"))
            enum(PATTERNS, w, "relation", t.get("relation"), relations_vocab())
            enum(PATTERNS, w, "size", t.get("size"), {"any", "within", "over"})
            enum(PATTERNS, w, "base", t.get("base"), {"none", "image"})
            if t.get("pattern") is not None and t["pattern"] not in d.pattern_defs:
                err(PATTERNS, w, f"pattern: {t['pattern']} が型の定義にない")
    for dirname in (SAMPLES, SLIDES):
        if not have(dirname):
            continue
        seen = set()
        for name, specs in d.load_dir(dirname).items():
            for s in specs:
                w = str(s.get("id"))
                need(name, s, w, ("id",) if dirname == SAMPLES else ("id", "status"))
                if s.get("id") in seen:
                    err(name, w, "id が重なっている")
                seen.add(s.get("id"))
                enum(name, w, "status", s.get("status"), {"done", "blocked"})
                if not isinstance(s.get("body"), dict) or not s["body"].get("type"):
                    err(name, w, "body.type がない")
                if have(SOURCES):
                    refs(name, w, "sources", s.get("sources"), facts, "素材台帳")
    return errors


# ---------------------------------------------------------------- 実行

STAGE_NAMES = {0: "依頼の確定", 1: "探索", 2: "主張の整理", 3: "章立て設計", 4: "ストーリーライン",
               5: "立証設計", 6: "表現設計", 7: "スライド仕様", 8: "全体検査", 9: "仕上げ"}


def machine_ids(stage=None):
    out = []
    for cid, e in ledger().items():
        if is_machine(e) and (stage is None or stage in stages_of(e)):
            out.append(cid)
    return out


def available(deck, name):
    if name == BRIEF:
        return deck.brief is not None
    if name.endswith("/"):
        return True
    return deck.load(name) is not None


def run_checks(deck, selection):
    """selection は (検査のID, 工程) の一覧。KX の検査は、工程ごとの文に当てる。"""
    report = Report()
    wanted = {}
    for cid, stage in selection:
        if not applies(ledger()[cid], deck.production):
            continue
        wanted.setdefault(cid, []).append(stage)

    def run(fn, ids, needs, *args):
        if deck.production == "manuscript":
            needs = [n for n in needs if n not in PATTERNS_ONLY]
        missing = [n for n in needs if not available(deck, n)]
        before = len(report.rows)
        if missing:
            for cid in ids:
                report.add(cid, missing[0], None, "fail", missing[0],
                           "成果物がない、または読めない: " + "、".join(f"{m}({deck.broken.get(m, 'ない')})" for m in missing))
            return
        try:
            fn(deck, report, *args)
        except Exception as e:      # 書式の誤りで検査を続けられない場合
            for cid in ids:
                report.add(cid, needs[0] if needs else None, None, "fail", type(e).__name__, f"検査を実行できない。書式の誤りがある: {e}")
        report.rows[before:] = [row for row in report.rows[before:] if row["check"] in ids]
        done = {row["check"] for row in report.rows[before:]}
        for cid in ids:
            if cid not in done:
                report.add(cid, None, None, "pass", "対象がない")

    for fn, ids, needs in FUNCTIONS:
        if fn in KX_FUNCTIONS:
            for stage in KX_STAGES:
                chosen = [c for c in ids if stage in wanted.get(c, [])]
                if chosen:
                    before = len(report.rows)
                    run(fn, chosen, list(needs) + KX_NEEDS[stage], stage_texts(deck, stage))
                    for row in report.rows[before:]:
                        row["stage"] = stage
        else:
            chosen = [c for c in ids if c in wanted]
            if chosen:
                run(fn, chosen, needs)
    return report.rows


def select(stage=None, task=None, cid=None):
    """実行する検査を選ぶ。(実装した検査の (ID, 工程) の一覧、実装していない検査のIDの一覧) を返す。"""
    pairs = []
    if task is not None:
        t = tasks()[task]
        stage_of_task = as_list(t.get("stage"))
        for c in as_list(t.get("checks")):
            e = ledger().get(c)
            if e and is_machine(e):
                for s in (stage_of_task if c.startswith("KX") else stages_of(e)[:1]):
                    pairs.append((c, s))
    elif cid is not None:
        e = ledger()[cid]
        targets = e.get("refers") or [cid]
        for c in targets:
            if is_machine(ledger()[c]):
                for s in (stages_of(e) if c.startswith("KX") and "refers" in e else stages_of(ledger()[c])):
                    if stage is None or s == stage:
                        pairs.append((c, s))
    else:
        for s in ([stage] if stage is not None else range(0, 9)):
            for c in machine_ids(s):
                pairs.append((c, s))
    todo = sorted({c for c, _ in pairs if c not in CHECKS})
    return [(c, s) for c, s in pairs if c in CHECKS], todo


def format_scope(deck, stage=None, task=None):
    """書式を確かめる成果物と、なければ誤りとする成果物。"""
    skip = PATTERNS_ONLY if deck.production == "manuscript" else set()
    if task is not None:
        names = set()
        for i in as_list(tasks()[task].get("inputs")):
            base = i.split("#")[0]
            if base in ARTIFACTS and base not in skip:
                names.add(base)
        return sorted(names), names
    top = 8 if stage is None else stage
    names = [n for n, (s, _) in ARTIFACTS.items() if s <= top and n not in skip]
    required = {n for n in names if stage is not None and ARTIFACTS[n][0] == stage}
    if stage is None:
        required = {n for n in names if deck.exists(n)}
    return names, required


def level(row):
    if row["verdict"] == "pass":
        return "pass"
    if is_warning(row["check"]):
        return "warning"
    return "accepted" if row.get("accepted") else "fail"


def accepted_failures(root):
    """資料の表現規約(style.yaml)の accepted: 受け入れた不合格。(検査のID, 成果物, 対象) の集合。対象が null なら、その成果物の全ての対象。
    理由(reason)のない行は、受け入れとして扱わない。書式は docs/rework.md の「受け入れた不合格の記録」。"""
    path = Path(root) / STYLE
    try:
        doc = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except yaml.YAMLError:
        return set()
    out = set()
    for a in dicts((doc or {}).get("accepted") if isinstance(doc, dict) else None):
        if a.get("check") and a.get("artifact") and a.get("reason"):
            out.add((a["check"], a["artifact"], a.get("item")))
    return out


def is_accepted(accepted, row, target):
    cid, item = row.get("check"), row.get("item")
    return (cid, target, item) in accepted or (cid, target, None) in accepted


def mark_accepted(root, rows):
    """受け入れた不合格の行に印を付ける。印の付いた行は、出力で「受け入れ済み」とし、終了コードの不合格に数えない。検査の記録には書かない。"""
    accepted = accepted_failures(root)
    for row in rows:
        if row["verdict"] == "fail" and row.get("artifact") and is_accepted(accepted, row, row["artifact"]):
            row["accepted"] = True
    return rows


BRIEF_SHOW = 3      # --brief で、同じ理由の不合格を何件まで並べるか
BRIEF_LINES = 10    # --brief で、1件の検査について何行まで出すか
BRIEF_QUOTE = 40    # --brief で、引用を何字で切るか
BRIEF_REASON = 150  # --brief で、理由を何字で切るか
BRIEF_ERRORS = 10   # --brief で、書式の誤りを何種類まで並べるか


def print_brief(rows, errors, todo):
    """直す人に返す、短い出力。不合格と警告だけを、理由ごとにまとめて出す。全件は --id で出す。"""
    if errors:
        groups = {}
        for name, where, message in errors:
            groups.setdefault(message, []).append(f"{name} {where}".strip())
        print(f"書式: 誤り {len(errors)}件")
        for message, places in list(groups.items())[:BRIEF_ERRORS]:
            more = f" ほか{len(places) - 1}件" if len(places) > 1 else ""
            print(f"  {places[0]}{more}: {message}")
        if len(groups) > BRIEF_ERRORS:
            print(f"  ほか{len(groups) - BRIEF_ERRORS}種類")
    by = {}
    for row in rows:
        by.setdefault(row["check"], []).append(row)
    counts = {"pass": 0, "fail": 0, "warning": 0, "accepted": 0}
    order = list(ledger())
    for cid, items in sorted(by.items(), key=lambda kv: order.index(kv[0])):
        worst = next((v for v in ("fail", "warning", "accepted") if any(level(i) == v for i in items)), "pass")
        counts[worst] += 1
        if worst in ("pass", "accepted"):
            continue
        bad = [i for i in items if level(i) == worst]
        print(f"{cid} {VERDICT_JA[worst]} {ledger()[cid]['check']}({len(items)}件のうち {len(bad)}件)")
        groups = {}
        for i in bad:
            groups.setdefault(i["reason"] or "", []).append(i)
        for n, (reason, same) in enumerate(groups.items()):
            if n == BRIEF_LINES:
                rest = sum(len(v) for v in list(groups.values())[BRIEF_LINES:])
                print(f"  ほか{rest}件。全件は --id {cid} で出す")
                break
            shown = []
            for i in same[:BRIEF_SHOW]:
                where = " ".join(x for x in (i["artifact"], i["item"]) if x) or "全体"
                q = str(i["quote"] or "")
                q = q if len(q) <= BRIEF_QUOTE else q[:BRIEF_QUOTE] + "…"
                shown.append(f"{where}「{q}」" if q else where)
            more = f" ほか{len(same) - BRIEF_SHOW}件" if len(same) > BRIEF_SHOW else ""
            reason = reason if len(reason) <= BRIEF_REASON else reason[:BRIEF_REASON] + "…"
            print(f"  × {'、'.join(shown)}{more}" + (f" 理由: {reason}" if reason else ""))
    taken = f"、受け入れ済み {counts['accepted']}件" if counts["accepted"] else ""
    print(f"合格 {counts['pass']}件、不合格 {counts['fail']}件、警告 {counts['warning']}件{taken}、書式の誤り {len(errors)}件"
          + (f"、未実装 {len(todo)}件" if todo else "") + "。1件の全ての行は --id <検査のID> で出す")


def print_results(rows, errors, todo, verbose, brief=False):
    if brief:
        return print_brief(rows, errors, todo)
    if errors:
        print(f"書式: 誤り {len(errors)}件")
        for name, where, message in errors:
            print(f"  {name} {where}: {message}".replace("  :", ":"))
    by = {}
    for row in rows:
        by.setdefault(row["check"], []).append(row)
    counts = {"pass": 0, "fail": 0, "warning": 0, "accepted": 0}
    order = list(ledger())
    for cid, items in sorted(by.items(), key=lambda kv: order.index(kv[0])):
        worst = next((v for v in ("fail", "warning", "accepted") if any(level(i) == v for i in items)), "pass")
        counts[worst] += 1
        bad = [i for i in items if i["verdict"] == "fail"]
        e = ledger()[cid]
        print(f"{cid} {VERDICT_JA[worst]} {e['check']}({len(items)}件のうち、条件を満たさないもの {len(bad)}件)")
        for i in items if verbose else bad:
            where = " ".join(x for x in (i["artifact"], i["item"]) if x) or "全体"
            mark = "○" if i["verdict"] == "pass" else "△" if level(i) == "accepted" else "×"
            print(f"  {mark} {where}: 「{i['quote']}」" + (f" 理由: {i['reason']}" if i["reason"] else ""))
    taken = f"、受け入れ済み {counts['accepted']}件(資料の表現規約の accepted)" if counts["accepted"] else ""
    print(f"合格 {counts['pass']}件、不合格 {counts['fail']}件、警告 {counts['warning']}件{taken}、書式の誤り {len(errors)}件")
    if todo:
        print(f"実装していない機械の検査 {len(todo)}件: " + "、".join(todo))


# ---------------------------------------------------------------- 検査の記録を書く

def git_commit(root):
    """資料のディレクトリの版。Gitで管理していなければ None。"""
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    except OSError:
        return None
    return out.stdout.strip() or None if out.returncode == 0 else None


def git_dirty(root):
    """コミットしていない変更がある成果物の一覧。検査の記録と状態の記録は除く。"""
    try:
        out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "."], capture_output=True, text=True)
    except OSError:
        return []
    if out.returncode != 0:
        return []
    names = [line[3:].strip().strip('"') for line in out.stdout.split("\n") if line.strip()]
    return [n for n in names if "checks/" not in n and not n.endswith(STATUS) and "runs/" not in n]


def next_round(root, task, target):
    best = 0
    for p in (Path(root) / "checks").glob(f"{task}--{target}--*.yaml"):
        m = re.fullmatch(rf"{re.escape(task)}--{re.escape(target)}--(\d+)\.yaml", p.name)
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def write_record(root, task, target, rows, commit):
    """検査の記録を1つ書く。書式は docs/rework.md の「検査の記録」。"""
    root = Path(root)
    (root / "checks").mkdir(exist_ok=True)
    rnd = next_round(root, task, target)
    artifacts = sorted({r["artifact"] for r in rows if r["artifact"] and (root / r["artifact"]).exists()
                        and r["artifact"] not in (STATUS,) and not r["artifact"].endswith("/")})
    results = []
    for r in rows:
        out = {"check": r["check"]}
        if r["item"]:
            out["item"] = r["item"]
        out["verdict"] = r["verdict"]
        out["quote"] = r["quote"]
        if r["verdict"] == "fail":
            out["reason"] = r["reason"]
        results.append(out)
    if not artifacts:
        artifacts = sorted({r["artifact"] for r in rows if r["artifact"]}) or ["all"]
    doc = {"task": task, "target": artifacts[0] if len(artifacts) == 1 else artifacts,
           "commit": commit, "round": rnd, "results": results}
    path = root / "checks" / f"{task}--{target}--{rnd}.yaml"
    path.write_text(f"# checks/{path.name}\n" + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000),
                    encoding="utf-8")
    return path


# ---------------------------------------------------------------- 記録の書式を確かめる

CHAPTER_TARGET_RE = re.compile(r"^(?:ch\d+|appendix)$")


def target_files(target):
    """検査の記録の対象のファイル。章のIDだけを書いた対象(ch1)は、その章のスライド仕様とみなす。"""
    return [f"{SLIDES}{t}.yaml" if CHAPTER_TARGET_RE.match(t) else t for t in as_list(target) if isinstance(t, str)]


def check_records(root):
    """検査の記録(checks/)と実行の記録(runs/)の書式を確かめる。(ファイル, 箇所, 誤り) の一覧を返す。"""
    root, errors = Path(root), []
    deck = Deck(root)
    chapter_ids = {c.get("id") for c in deck.chapters} | {"appendix"}

    def err(path, where, message):
        errors.append((str(path.relative_to(root)), where, message))

    for path in sorted((root / "checks").glob("*")) if (root / "checks").is_dir() else []:
        m = re.fullmatch(r"(.+?)--(.+?)--(\d+)\.yaml", path.name)
        if not m:
            err(path, "", "ファイル名が「作業のid--対象--回.yaml」の形でない")
            continue
        task, target, rnd = m.group(1), m.group(2), int(m.group(3))
        try:
            doc = load_yaml(path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            err(path, "", "YAMLとして読めない")
            continue
        if not isinstance(doc, dict):
            err(path, "", "最上位が項目の集まりでない")
            continue
        t = tasks().get(task)
        if not t:
            err(path, "", f"作業 {task} が工程表にない")
        if target != "all" and deck.chapters and target not in chapter_ids:
            err(path, "", f"対象 {target} が、all でも章のIDでもない")
        for key in ("task", "target", "commit", "round", "results"):
            if key not in doc:
                err(path, "", f"{key} がない")
        if doc.get("task") != task:
            err(path, "task", f"task: {doc.get('task')} が、ファイル名の作業と違う")
        if doc.get("round") != rnd:
            err(path, "round", f"round: {doc.get('round')} が、ファイル名の回と違う")
        if "target" in doc and not target_files(doc["target"]):
            err(path, "target", "target に対象がない")
        if "commit" in doc and not (doc["commit"] is None or isinstance(doc["commit"], (str, int))):
            err(path, "commit", "commit が版のIDでない")
        if t:
            machine = t.get("role") == "machine"
            if machine and "model" in doc:
                err(path, "model", "機械的な検査の記録が model を持つ")
            if not machine and not doc.get("model"):
                err(path, "model", "判定したモデル(model)がない")
        allowed = set(as_list(t.get("checks"))) if t else set()
        if not isinstance(doc.get("results"), list) or not doc["results"]:
            err(path, "results", "results に行がない")
        for i, row in enumerate(as_list(doc.get("results"))):
            w = f"results[{i}]"
            if not isinstance(row, dict):
                err(path, w, "項目の集まりでない")
                continue
            cid = row.get("check")
            if cid not in ledger():
                err(path, w, f"check: {cid} が検査の台帳にない")
            elif "refers" in ledger()[cid]:
                err(path, w, f"check: {cid} は検査を束ねる項目である。指す検査のIDで書く")
            elif t and cid not in allowed:
                err(path, w, f"check: {cid} が、作業 {task} の検査でない")
            if row.get("verdict") not in ("pass", "fail"):
                err(path, w, f"verdict: {row.get('verdict')} が pass でも fail でもない")
            if not isinstance(row.get("quote"), str) or not row["quote"].strip():
                err(path, w, "quote がない。合格の行にも引用を書く")
            if row.get("verdict") == "fail" and not text_of(row.get("reason")).strip():
                err(path, w, "不合格の行に reason がない")
            for key in row:
                if key not in ("check", "item", "verdict", "quote", "reason"):
                    err(path, w, f"知らない項目 {key}")

    for path in sorted((root / "runs").glob("*")) if (root / "runs").is_dir() else []:
        m = re.fullmatch(r"(.+?)--(\d+)\.yaml", path.name)
        if not m:
            err(path, "", "ファイル名が「場面の識別子--回.yaml」の形でない")
            continue
        scenario, rnd = m.group(1), int(m.group(2))
        try:
            doc = load_yaml(path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            err(path, "", "YAMLとして読めない")
            continue
        if not isinstance(doc, dict):
            err(path, "", "最上位が項目の集まりでない")
            continue
        if scenario not in scenario_ids():
            err(path, "", f"場面 {scenario} が、定めた識別子でない")
        for key in ("scenario", "commit", "round", "steps"):
            if key not in doc:
                err(path, "", f"{key} がない")
        if doc.get("scenario") != scenario:
            err(path, "scenario", f"scenario: {doc.get('scenario')} が、ファイル名の場面と違う")
        if doc.get("round") != rnd:
            err(path, "round", f"round: {doc.get('round')} が、ファイル名の回と違う")
        if not isinstance(doc.get("steps"), list) or not doc["steps"]:
            err(path, "steps", "steps に行がない")
        for i, step in enumerate(as_list(doc.get("steps"))):
            w = f"steps[{i}]"
            if not isinstance(step, dict):
                err(path, w, "項目の集まりでない")
                continue
            if not step.get("slide"):
                err(path, w, "slide がない")
            if not isinstance(step.get("understood"), str) or not step["understood"].strip():
                err(path, w, "understood がない")
            if "can_do" in step and not isinstance(step["can_do"], bool):
                err(path, w, "can_do が true でも false でもない")
            elif step.get("can_do") is False and not step.get("stuck"):
                err(path, w, "can_do が false なのに、できない理由(stuck)がない")
            if "carried" in step and not (isinstance(step["carried"], list) and all(isinstance(x, str) for x in step["carried"])):
                err(path, w, "carried が語の並びでない")
            for key in step:
                if key not in ("slide", "understood", "carried", "stuck", "can_do"):
                    err(path, w, f"知らない項目 {key}")
        if "findings" in doc and doc["findings"] is not None and not isinstance(doc["findings"], list):
            err(path, "findings", "findings が並びでない")
        for i, f in enumerate(as_list(doc.get("findings"))):
            w = f"findings[{i}]"
            if not isinstance(f, dict):
                err(path, w, "項目の集まりでない")
                continue
            if not f.get("slide"):
                err(path, w, "slide がない")
            if f.get("kind") not in finding_kinds():
                err(path, w, f"kind: {f.get('kind')} が、エラーの種類の識別子でない")
            if not isinstance(f.get("note"), str) or not f["note"].strip():
                err(path, w, "note がない")
    return errors


# ---------------------------------------------------------------- 実装の状況

def coverage():
    """(工程, 実装済み, 一部だけ実装, 未実装) の一覧と、分類のない検査の一覧を返す。"""
    table, orphan = [], []
    keys = list(range(0, 10)) + ["X"]
    for key in keys:
        ids = [c for c, e in ledger().items() if is_machine(e) and
               (c.startswith("KX") if key == "X" else not c.startswith("KX") and stages_of(e) == [key])]
        full = [c for c in ids if c in CHECKS and not CHECKS[c][2]]
        part = [c for c in ids if c in CHECKS and CHECKS[c][2]]
        none = [c for c in ids if c not in CHECKS]
        orphan += [c for c in none if c not in TODO] + [c for c in ids if c in CHECKS and c in TODO]
        table.append((key, full, part, none))
    return table, orphan


def print_coverage():
    table, orphan = coverage()
    total = [0, 0, 0]
    print("台帳の機械の検査の、実装の状況(束ねる項目を除く)")
    print("| 工程 | 機械の検査 | 実装済み | うち一部だけ | 未実装 |")
    print("|---|---|---|---|---|")
    for key, full, part, none in table:
        n = len(full) + len(part) + len(none)
        total = [total[0] + len(full) + len(part), total[1] + len(part), total[2] + len(none)]
        name = "複数の工程" if key == "X" else f"{key} {STAGE_NAMES[key]}"
        print(f"| {name} | {n} | {len(full) + len(part)} | {len(part)} | {len(none)} |")
    print(f"| 計 | {total[0] + total[2]} | {total[0]} | {total[1]} | {total[2]} |")
    for key, full, part, none in table:
        name = "複数の工程で使う検査" if key == "X" else f"工程{key}"
        print(f"\n{name}")
        print("  実装済み: " + ("、".join(full) or "なし"))
        for c in part:
            print(f"  一部だけ実装: {c} {CHECKS[c][2]}")
        for c in none:
            kind, why = TODO.get(c, ("分類なし", ""))
            print(f"  未実装: {c} [{kind}] {why}")
    kinds = {}
    for c, (kind, _) in TODO.items():
        if c not in CHECKS:
            kinds.setdefault(kind, []).append(c)
    print("\n未実装の理由の分類")
    for kind, ids in kinds.items():
        print(f"  {kind}: {len(ids)}件")
    if orphan:
        print("\n道具の誤り。実装と未実装の表が台帳と合わない: " + "、".join(orphan))
    return 1 if orphan else 0


# ---------------------------------------------------------------- 入口

def chapters_with_specs(deck):
    order = [c.get("id") for c in deck.chapters] + ["appendix"]
    have = {deck.story_by_id.get(s.get("id"), {}).get("chapter") for _, s in deck.slide_specs(chapter=None)}
    return [c for c in order if c in have]


def run(root, stage=None, task=None, cid=None, chapter=None):
    """検査を実行する。(結果の行, 書式の誤り, 実装していない検査のID) を返す。"""
    deck = Deck(root, chapter)
    deck.task = task
    deck.stage_run = stage is not None
    if task and not applies(tasks()[task], deck.production):
        raise SystemExit(f"作業 {task} は、この資料の作り方(production: {deck.production})では行わない")
    selection, todo = select(stage, task, cid)
    todo = [c for c in todo if applies(ledger()[c], deck.production)]
    task_stage = as_list(tasks()[task].get("stage"))[0] if task else None
    deck.stage = stage if stage is not None else task_stage
    scope_stage = stage if stage is not None else task_stage if task else (max(s for _, s in selection) if cid and selection else None)
    names, required = format_scope(deck, scope_stage, task if task else None)
    for name, (last, empty) in EMPTY_UNTIL.items():
        if scope_stage is not None and scope_stage <= last and not deck.exists(name):
            deck._data[name] = empty
            required.discard(name)
    errors = check_format(deck, names, required)
    rows = mark_accepted(root, run_checks(deck, [p for p in selection if p[0] != "K08-01"]))
    if any(c == "K08-01" for c, _ in selection):
        inner = Deck(root)
        inner_sel = [(c, s) for s in range(0, 8) for c in machine_ids(s) if c in CHECKS]
        inner_names, inner_req = format_scope(inner, None, None)
        inner_errors = check_format(inner, inner_names, inner_req)
        inner_rows = mark_accepted(root, run_checks(inner, inner_sel))
        bad = sorted({r["check"] for r in inner_rows if level(r) == "fail"})
        ok = not bad and not inner_errors
        why = "機械的な検査に不合格がある: " + "、".join(bad) if bad else f"書式の誤りが {len(inner_errors)}件ある"
        rows.append({"check": "K08-01", "artifact": None, "item": None, "verdict": "pass" if ok else "fail",
                     "quote": f"工程0から7の機械の検査 {len({r['check'] for r in inner_rows})}件を再実行した",
                     "reason": None if ok else why})
    return rows, errors, todo


# ---------------------------------------------------------------- 対象のない作業を省く

def needed(deck_dir, task, chapter=None):
    """AI の作業を起こす前に、対象があるかを機械で決める。(要るか, 理由)。条件を持たない作業は、要るとする。"""
    d = Deck(deck_dir)
    if task == "compare-restored-points":
        rows, _, _ = run(deck_dir, task="narrow-restored-points")
        if any(row["verdict"] == "fail" for row in rows):
            return True, "機械の絞り込み(K05-16)が不合格である。先に直す"
        left = [row for row in rows if str(row.get("item") or "").endswith("検査セッションが比べる")]
        return (bool(left), f"機械が一致と言えなかった組が{len(left)}組ある" if left else "全ての組を、機械が一致とした")
    if task in ("inspect-chapter-images", "inspect-final-images"):
        specs = d.slide_specs(chapter)
        image = [s.get("id") for _, s in specs
                 if d.pattern_defs.get((s.get("body") or {}).get("type"), {}).get("group") == "画像"]
        where = f"章 {chapter} に" if chapter else "資料に"
        return (bool(image), f"画像の型のスライドがある: {'、'.join(map(str, image))}" if image else f"{where}画像の型のスライドがない")
    if task == "decide-exploration-limits":
        open_ = [q["id"] for q in d.leaves() if q.get("priority") == "high" and q.get("result") not in ("answered", "disputed")]
        return (bool(open_), f"answered にならなかった重要な問いがある: {'、'.join(open_)}" if open_ else "重要な問いは全て answered か disputed である")
    return True, "この作業には、省く条件を定めていない"


SKIPPABLE = ("compare-restored-points", "inspect-chapter-images", "inspect-final-images", "decide-exploration-limits")


def main(argv=None):
    ap = argparse.ArgumentParser(description="機械の検査。台帳のIDごとに、成果物を検査する。")
    ap.add_argument("deck", nargs="?", help="資料のディレクトリ")
    ap.add_argument("--stage", type=int, choices=range(0, 10), metavar="N", help="工程の番号(0から9)")
    ap.add_argument("--task", help="工程表の機械の作業の id")
    ap.add_argument("--id", dest="cid", help="検査のID")
    ap.add_argument("--chapter", help="工程7の検査を、この章のスライドに限る")
    ap.add_argument("--base", help="章のブランチを分けた元の版(ブランチの名前など)。K07-10 が、ここからの変更を調べる。--chapter が要る")
    ap.add_argument("--build", help="描画の結果(tools/render.py の出力)の置き場。既定は <資料のディレクトリ>/build")
    ap.add_argument("--write", action="store_true", help="検査の記録と状態の記録を書く")
    ap.add_argument("--allow-uncommitted", action="store_true", help="コミットしていない変更があっても記録を書く。commit は null になる")
    ap.add_argument("--coverage", action="store_true", help="台帳の機械の検査の、実装の状況を出す")
    ap.add_argument("--records", action="store_true", help="検査の記録と実行の記録の書式を確かめる")
    ap.add_argument("--needed", metavar="作業のid", help="AI の作業を起こす前に、対象があるかを出す。要るなら終了コード 0、省けるなら 3")
    ap.add_argument("--overlay", metavar="結果の置き場",
                    help="入力を限る作業の結果(restricted/<作業のid>/results)を資料の一時の写しに重ねて検査し、重ねたファイルの行だけを出す。記録は書かない")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true", help="合格の行も出す")
    ap.add_argument("--brief", action="store_true",
                    help="不合格と警告だけを、理由ごとにまとめて短く出す。直す人に返す出力に使う。--verbose より優先する")
    args = ap.parse_args(argv)
    if args.overlay and (args.write or args.base or args.records or args.needed or args.coverage or args.allow_uncommitted):
        ap.error("--overlay には --write、--allow-uncommitted、--base、--records、--needed、--coverage を付けない。重ねた写しは記録の対象でない")

    if args.coverage:
        return print_coverage()
    if args.build:
        global BUILD_DIR
        BUILD_DIR = args.build
    if args.base and not args.chapter:
        ap.error("--base には --chapter が要る")
    global BRANCH_CHAPTER, BASE_REF
    BRANCH_CHAPTER, BASE_REF = args.chapter, args.base
    if not args.deck:
        ap.error("資料のディレクトリがない")
    if not Path(args.deck).is_dir():
        ap.error(f"{args.deck} はディレクトリでない")
    if args.needed:
        ok, why = needed(args.deck, args.needed, args.chapter)
        print(f"{args.needed}: {'要る' if ok else '省く'}。{why}")
        return 0 if ok else 3
    if args.records:
        errors = check_records(args.deck)
        if args.json:
            print(json.dumps([{"file": f, "where": w, "error": m} for f, w, m in errors], ensure_ascii=False, indent=2))
        else:
            for f, w, m in errors:
                print(f"{f} {w}: {m}".replace(" :", ":"))
            print(f"記録の書式の誤り {len(errors)}件")
        return 1 if errors else 0
    if sum(x is not None for x in (args.stage, args.task, args.cid)) > 1 and not (args.cid and args.stage is not None and args.task is None):
        ap.error("--stage、--task、--id は、どれか1つを指定する(--id に --stage を添えるのはよい)")
    if args.task is not None and (args.task not in tasks() or tasks()[args.task].get("role") != "machine"):
        ap.error(f"{args.task} は、工程表の機械の作業でない")
    if args.cid is not None and args.cid not in ledger():
        ap.error(f"{args.cid} は、検査の台帳にない")
    if args.write and args.task is None and args.stage is None:
        ap.error("--write には、--task か --stage が要る")

    if args.overlay:
        return main_overlay(args)

    rows, errors, todo = run(args.deck, args.stage, args.task, args.cid, args.chapter)
    written = []
    if args.write:
        import status
        dirty = git_dirty(args.deck)
        commit = git_commit(args.deck)
        if dirty and not args.allow_uncommitted:
            print("コミットしていない変更があるため、記録を書かない: " + "、".join(dirty[:5]), file=sys.stderr)
            return 2
        if dirty:
            commit = None
        if errors:
            print("書式の誤りがあるため、記録を書かない。", file=sys.stderr)
        else:
            way = Deck(args.deck).production
            names = [args.task] if args.task else [t["id"] for t in tasks().values() if applies(t, way)
                                                   and t.get("role") == "machine" and as_list(t.get("stage")) == [args.stage]]
            for name in names:
                ids = {c for c, _ in select(task=name)[0]}
                if not ids:
                    continue
                per_chapter = any(i.split("#")[0] == SLIDES for i in as_list(tasks()[name].get("inputs"))) \
                    and as_list(tasks()[name].get("stage")) == [7]
                if per_chapter:
                    deck = Deck(args.deck)
                    for ch in ([args.chapter] if args.chapter else chapters_with_specs(deck)):
                        ch_rows, _, _ = run(args.deck, task=name, chapter=ch)
                        written.append(write_record(args.deck, name, ch, ch_rows, commit))
                else:
                    task_rows = [r for r in rows if r["check"] in ids] if args.task is None else rows
                    if task_rows:
                        written.append(write_record(args.deck, name, "all", task_rows, commit))
            for line in status.record_check(args.deck, [p.name for p in written]):
                print(line, file=sys.stderr)

    if args.json:
        print(json.dumps({"results": [dict(r, level=level(r)) for r in rows],
                          "format_errors": [{"artifact": a, "where": w, "error": m} for a, w, m in errors],
                          "not_implemented": todo,
                          "written": [str(p) for p in written]}, ensure_ascii=False, indent=2))
    else:
        print_results(rows, errors, todo, args.verbose, args.brief)
        for p in written:
            print(f"検査の記録を書いた: {p}")
    return 1 if errors or any(level(r) == "fail" for r in rows) else 0


# 重ねた写しでは判定できない検査。Git の版の差分を見る。
OVERLAY_SKIP = {"K07-10"}


def main_overlay(args):
    """--overlay: 結果を重ねた一時の写しを検査し、重ねたファイルの行だけを出す。docs/organization.md の「執筆の確かめ」。"""
    global BUILD_DIR
    import overlay
    tmp, use, skipped = overlay.make(args.deck, args.overlay)
    if not args.build:
        build = Path(args.overlay).resolve().parent / "build"
        BUILD_DIR = str(build) if build.is_dir() else None
    try:
        rows, errors, todo = run(str(tmp), args.stage, args.task, args.cid, args.chapter)
    finally:
        overlay.remove(tmp)
    mine = set(use)
    branch = [r for r in rows if r["check"] in OVERLAY_SKIP]
    rows = [r for r in rows if r["check"] not in OVERLAY_SKIP]
    hidden = sum(1 for r in rows if r["artifact"] not in mine)
    rows = [r for r in rows if r["artifact"] in mine]
    errors = [e for e in errors if e[0] in mine]
    notes = [f"重ねたファイル: {'、'.join(use)}"]
    if skipped:
        notes.append(f"重ねなかったもの(検査と描画の記録の置き場): {'、'.join(skipped)}")
    if hidden:
        notes.append(f"重ねたファイルでない成果物の行 {hidden}件は出さない")
    if branch:
        notes.append(f"{'、'.join(sorted({r['check'] for r in branch}))}(章のブランチの変更)は、重ねた写しでは見ない。受け入れる側が作業のブランチで見る")
    if args.json:
        print(json.dumps({"results": [dict(r, level=level(r)) for r in rows],
                          "format_errors": [{"artifact": a, "where": w, "error": m} for a, w, m in errors],
                          "not_implemented": todo, "overlay": use, "hidden": hidden}, ensure_ascii=False, indent=2))
    else:
        for line in notes:
            print(line)
        print_results(rows, errors, todo, args.verbose, args.brief)
    return 1 if errors or any(level(r) == "fail" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
