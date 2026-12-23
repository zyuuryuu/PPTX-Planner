#!/usr/bin/env python3
"""工程4と5の、検査の後の直しと、承認の答えの反映を、作業票と機械で行う。決まりは docs/rework.md の「作業票で直す」。

使い方(<回> は 4-fix、4-answer、5-fix、5-answer。もう1度直すときは 4-fix-2 のように番号を付ける):
  python3 tools/rework_packet.py <資料のディレクトリ> <回> --make     作業票 work/rework/brief-<回>-1.md を作る
  python3 tools/rework_packet.py <資料のディレクトリ> <回> --apply    直しの指示 work/rework/<回>.yaml を成果物に当てる
  python3 tools/rework_packet.py <資料のディレクトリ> <回> --allow 語 …   直した文に出た、ありふれた語を語彙表の allowed に足す
  python3 tools/rework_packet.py <資料のディレクトリ> <回> --record   コミットした後に、機械の検査と、直しの届け出を記録する

--make
  fix       検査の記録の不合格と、前の記録の後に出た機械の検査の不合格を集め、指すスライドと、同じ節のスライド、その事実を抜き出す
  answer    依頼者への問いと答え(最後の requests/A<工程>-*.md)を入れ、答えが指すページ、枚、節、引用した語のある箇所を抜き出す
  番号付き   直しの後に出た機械の検査の不合格だけを集める
  要約はしない。設計の判断は、直すスライドに触れているものだけを入れる。成果物は書き換えない。

--apply
  指示の edits、wording、banned、common_words、promises を成果物に当て、判断を decisions.md に、問いを requests/ に書く。
  当てられない指示が1つでもあれば、どのファイルも書き換えない。
  当てた後、機械の検査を流し、残った不合格を出す。記録は書かない。

--record
  機械の検査を記録し、直しで変わった検査セッションの行を全て届け出る(tools/status.py record-fix)。
  指示の fixed にない不合格は、届け出ずに挙げる。

終了コード: 当てられない指示、残った不合格、届け出られない行があれば 1、引数の誤りは 2。
"""
import argparse
import copy
import datetime
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check as C  # noqa: E402
import chapter_brief  # noqa: E402
import decisions_index  # noqa: E402
import ruling_packet  # noqa: E402
import status as S  # noqa: E402
import wording as W  # noqa: E402

WORK = Path("work") / "rework"
PASS_RE = re.compile(r"([45])-(fix|answer)(?:-([2-9]))?")
SLIDE_RE = re.compile(r"\bch\d+-s\d+\b")
MACHINE = {4: "check-storyline-machine", 5: "check-proof-machine"}
INSPECT = {4: ("inspect-storyline",), 5: ("inspect-proof", "compare-restored-points")}
BUILD = {4: "skeleton", 5: "placeholder"}
DRAFTS = {4: "storyline", 5: "proof"}      # 章の成果物の置き場(work/ の下)
STORY_FILES = [C.CHAPTERS, C.STORY, C.STATES, C.SCENARIOS]
EDITABLE = {(4, "fix"): STORY_FILES, (4, "answer"): STORY_FILES, (5, "fix"): [C.PROOF], (5, "answer"): [*STORY_FILES, C.PROOF]}
PROMISE_FROZEN = ("what", "said", "from")    # 約束の中身。探す語だけを直せる
ID_KEYS = ("id", "chapter", "scenario")    # 項目を指す鍵。前にあるものから探す
FROZEN = ("id", "chapter", "section", "scenario")   # 直しで変えない鍵
SCALE = 60       # 一覧に出す見せ方の字数


def dump(x):
    return yaml.safe_dump(x, allow_unicode=True, sort_keys=False, width=100000, default_flow_style=None).rstrip("\n")


class Rework:
    def __init__(self, root, name):
        self.root, self.name = Path(root), name
        m = PASS_RE.fullmatch(name)
        self.stage, self.kind, self.again = int(m.group(1)), m.group(2), bool(m.group(3))
        self.story = C.dicts(chapter_brief.load(root, C.STORY))
        self.proof = {p.get("id"): p for p in C.dicts(chapter_brief.load(root, C.PROOF))} if self.stage == 5 else {}
        self.chapters = C.dicts((chapter_brief.load(root, C.CHAPTERS) or {}).get("chapters"))
        self.path = self.root / WORK / f"{name}.yaml"

    # ---------------------------------------------------------------- 番号とページ

    def pages(self):
        """確認用の資料のページと、スライドのID。作れなければ空。"""
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(HERE / "build.py"), str(self.root), "--level", BUILD[self.stage], "--no-png", "--out", tmp],
                           capture_output=True, text=True)
            found = [re.fullmatch(r"(\d+)-(.+)\.html", p.name) for p in sorted((Path(tmp) / "slides").glob("*.html"))]
        return {int(m.group(1)): m.group(2) for m in found if m}

    def numbers(self):
        """スライドのIDから、依頼者に見せる番号の言い方。工程4は一覧の枚数、工程5は仮置きの資料のページ。"""
        if self.stage == 4:
            return {s.get("id"): f"{i}枚目" for i, s in enumerate(self.story, 1)}
        return {sid: f"{n}ページ" for n, sid in self.pages().items()}

    def point(self, slide):
        """スライドの要点。節の要点を引くスライドは、引いた要点。"""
        if slide.get("point"):
            return slide["point"]
        for ch in self.chapters:
            for sec in C.dicts(ch.get("sections")):
                if sec.get("id") == slide.get("section"):
                    return ch.get("point") if sec.get("point_from") == "chapter" else sec.get("point")
        return None

    # ---------------------------------------------------------------- 直す元

    def known_failures(self):
        """直しの前の、最後の機械の検査の記録にある不合格。残すと決めたものなので、直しの対象にしない。"""
        doc = next((d for _, d in S.latest_records(self.root) if d.get("task") == MACHINE[self.stage]), {})
        return {(r.get("check"), str(r.get("item"))) for r in C.dicts(doc.get("results")) if r.get("verdict") == "fail"}

    def machine_failures(self):
        known = self.known_failures()
        rows, errors, _ = C.run(self.root, task=MACHINE[self.stage])
        out = [f"[書式] {' '.join(map(str, e))}" for e in errors]
        for r in rows:
            if r["verdict"] == "fail" and not r.get("accepted") and not C.is_warning(r["check"]) and (r["check"], str(r.get("item"))) not in known:
                out.append(f"[機械] {r['check']}/{r.get('item')} {C.short(r.get('quote'), 160)} → {r.get('reason')}")
        return out

    def inspector_failures(self):
        accepted = C.accepted_failures(self.root)
        out = []
        for _, doc in S.latest_records(self.root):
            if doc.get("task") not in INSPECT[self.stage]:
                continue
            for r in C.dicts(doc.get("results")):
                taken = any(C.is_accepted(accepted, r, t) for t in C.target_files(doc.get("target")))
                if r.get("verdict") == "fail" and not C.is_warning(r.get("check")) and not taken:
                    out.append(f"{r.get('check')}/{r.get('item')} 該当: {r.get('quote')} → {r.get('reason')}")
        return out

    def dialogue(self):
        """依頼者の最後の答えと、その問い。"""
        def key(p):
            return int(re.search(r"-(\d+)$", p.stem).group(1))
        answers = sorted((p for p in (self.root / "requests").glob(f"A{self.stage}-*.md") if re.search(r"-\d+$", p.stem)), key=key)
        if not answers:
            raise SystemExit(f"requests/A{self.stage}-*.md がない。依頼者の答えを置いてから実行する")
        question = answers[-1].with_name("Q" + answers[-1].name[1:])
        return (question.read_text(encoding="utf-8") if question.is_file() else ""), answers[-1]

    def pointed(self, text):
        """答えの文が、番号で指すスライド。"""
        pages, out = self.pages(), []
        for m in re.finditer(r"([\d・、,〜~\-]+)\s*(ページ|枚目)", text):
            nums = []
            for part in re.split(r"[・、,]", m.group(1)):
                ends = [int(x) for x in re.findall(r"\d+", part)]
                nums += range(ends[0], ends[-1] + 1) if len(ends) == 2 and ends[0] < ends[1] else ends
            for n in nums:
                sid = pages.get(n) if m.group(2) == "ページ" else self.story[n - 1].get("id") if 0 < n <= len(self.story) else None
                out.append(sid)
        for n in re.findall(r"(\d+)章", text):
            out += [s.get("id") for s in self.story if s.get("chapter") == f"ch{n}"]
        for c, n in re.findall(r"(?<![\d.])(\d+)\.(\d+)(?![\d.])", text):
            out += [s.get("id") for s in self.story if s.get("section") == f"ch{c}-{n}"]
        return out + SLIDE_RE.findall(text)

    def places(self, text):
        """答えが「」で引いた語の出る箇所。[(語, ファイル, 項目のID, 鍵, 文)]。"""
        words = []
        for w in re.findall(r"「([^「」]{2,30})」", text):
            stem = re.match(r"([一-鿿]{2,})[ぁ-ん]+$", w)
            words += [w] + ([stem.group(1)] if stem else [])
        out = []
        for name in EDITABLE[self.stage, self.kind]:
            for sid, item in items_of(chapter_brief.load(self.root, name)):
                for key, value in item.items():
                    if key in FROZEN or (isinstance(value, list) and any(isinstance(v, dict) and v.get("id") for v in value)):
                        continue
                    for v in strings(value):
                        out += [(w, name, sid, key, v) for w in dict.fromkeys(words) if w in v]
        return out

    # ---------------------------------------------------------------- 作業票

    def make(self):
        own = {s.get("id") for s in self.story}
        head, found = [f"# 直しの作業票 {self.name}(工程{self.stage})", ""], []
        if self.again:
            before = yaml.safe_load(self.previous().read_text(encoding="utf-8")) or {}
            head += ["前の直しを当てた後に、機械の検査に残った不合格だけを直す。問い(request)と判断(decision)は書かない。", "",
                     "## 前の直しの判断", "", dump(before.get("decision")), ""]
        elif self.kind == "answer":
            question, path = self.dialogue()
            answer = path.read_text(encoding="utf-8")
            head += ["依頼者の答えを反映する。", "", "## 依頼者への問い", "", question.strip(), "", f"## 依頼者の答え({path.name})", "", answer.strip(), ""]
            found = [s for s in self.pointed(answer) if s in own]
        else:
            rows = self.inspector_failures()
            head += ["検査の指摘を直し、承認を求める問いを書く。", "", f"## 検査セッションの指摘 {len(rows)}件", "", *[f"- {r}" for r in rows], ""]
            found = [s for s in SLIDE_RE.findall("\n".join(rows)) if s in own]
        left = self.machine_failures()
        head += [f"## 機械の検査の不合格 {len(left)}件", "", *[f"- {r}" for r in left], ""]
        found += [s for s in SLIDE_RE.findall("\n".join(left)) if s in own]
        named = set(re.findall(r"\bch\d+-\d+\b", "\n".join(left)))      # 節を指す不合格
        found += [s.get("id") for s in self.story if s.get("section") in named]
        ids = "\n".join(head)
        if self.kind == "answer" and not self.again:
            hits = self.places(answer)
            head += ["## 答えが引いた語の出る箇所", ""]
            for w in dict.fromkeys(h[0] for h in hits):
                head.append(f"- 「{w}」: " + "、".join(dict.fromkeys(f"{h[1]} {h[2]}.{h[3]}" for h in hits if h[0] == w)))
            found += [h[2] for h in hits if h[2] in own]
            head.append("")
        found = list(dict.fromkeys(found))
        return "\n".join(head + self.material(found, ids))

    def previous(self):
        n = int(self.name[-1])
        return self.path.with_name(self.name[:-2] + (f"-{n - 1}" if n > 2 else "") + ".yaml")

    def material(self, found, text):
        """直す所の材料。"""
        slides = [s for s in self.story if s.get("id") in found]
        sections = {s.get("section") for s in slides}
        chapters = list(dict.fromkeys([s.get("chapter") for s in slides] + ([] if self.again else re.findall(r"\bch\d+\b", text))))
        out, number, wanted = [], self.numbers(), []
        if self.stage == 4:
            slides = [s for s in self.story if s.get("section") in sections]
            out += ["## 直す章(03-chapters.yaml)", "", dump([c for c in self.chapters if c.get("id") in chapters]), "",
                    "## 直すスライドと、同じ節のスライド(04-storyline.yaml)", "", dump(slides), ""]
            asked = {q for x in slides for q in C.as_list(x.get("from"))}
            answers = [{k: a[k] for k in ("question", "answer") if a.get(k)}
                       for a in C.dicts(chapter_brief.load(self.root, C.ANSWERS)) if a.get("question") in asked]
            claims = chapter_brief.load(self.root, C.CLAIMS) or {}
            extra = [] if self.again else out
            extra += ["## 承認済みの要約と主張(02-claims.yaml)", "", dump({"summary": claims.get("summary"), "claims": [
                {k: c.get(k) for k in ("id", "statement")} for c in C.dicts(claims.get("claims"))]}), "",
                    "## スライドの元になった答え(02-answers.yaml)", "", dump(answers), ""]
            states = [x for x in C.dicts(chapter_brief.load(self.root, C.STATES)) if x.get("chapter") in chapters]
            extra += ["## 章の前提と到達点(04-chapter-states.yaml)", "", dump(states), "",
                    "## テストの場面(04-scenarios.yaml)", "", dump([{k: x[k] for k in ("scenario", "expected") if k in x}
                                                                for x in C.dicts(chapter_brief.load(self.root, C.SCENARIOS))]), ""]
        else:
            story = [{"id": s.get("id"), "question": s.get("question"), "title": s.get("title"), "point": self.point(s),
                      "qualifiers": s.get("qualifiers"), "evidence": s.get("evidence")} for s in slides]
            out += ["## 直すスライドの題と要点(04-storyline.yaml。節の要点を引くスライドの point は、章構成にある)", "", dump(story), "",
                    "## 直すスライドの立証の設計(05-proof.yaml)", "", dump([self.proof[s["id"]] for s in story if s["id"] in self.proof]), ""]
        out += [f"## 全{len(self.story)}枚の一覧", ""]
        chapter = None
        for s in self.story:
            if s.get("chapter") != chapter:
                chapter = s.get("chapter")
                c = next((c for c in self.chapters if c.get("id") == chapter), {})
                out.append(f"- {chapter} {c.get('title')}: {c.get('point')}")
            shown = self.proof.get(s.get("id"), {}).get("show")
            out.append(f"  - {s.get('id')}({number.get(s.get('id'), '番号なし')}) {s.get('title')}: "
                       + (C.short(shown, SCALE) if self.stage == 5 else str(self.point(s) or f"役割 {s.get('role')}")))
        for s in slides:
            wanted += C.as_list(s.get("evidence")) + C.as_list(self.proof.get(s.get("id"), {}).get("facts"))
        wanted += ruling_packet.FACT_ID.findall(text)
        keys = [k for k in ruling_packet.FACT_KEYS if k != "quote" or self.stage == 5]   # 引用文の例は、見せ方を書くときだけ要る
        facts = [{k: f[k] for k in keys if f.get(k) not in (None, [], "")}
                 for f in C.dicts(chapter_brief.load(self.root, C.SOURCES)) if f.get("id") in wanted]
        out += ["", "## 事実", "", dump(facts), "", "## 語", ""]
        used = "\n".join([text, *out])
        for t in C.dicts((chapter_brief.load(self.root, C.TERMS) or {}).get("terms")):
            banned = [str(b) for b in C.as_list(t.get("banned"))]
            if t.get("term") and any(w in used for w in [t["term"], *banned]):
                out.append(f"- {t['term']}: {t.get('definition')}" + (f" 使わない語: {'、'.join(banned)}" if banned else ""))
        ids = {s.get("id") for s in slides} | sections
        keep = [p for p in C.dicts((chapter_brief.load(self.root, C.PROMISES) or {}).get("promises"))
                if ids & set(map(str, C.as_list(p.get("fulfilled_by")))) or p.get("must_not_in") == "deck" or str(p.get("id")) in text]
        out += ["", "## 依頼者との約束(promises.yaml)", "", dump([{k: p[k] for k in ("id", "what", "fulfilled_by", "look_for", "must_not", "must_not_in")
                                                if p.get(k)} for p in keep]) if keep else "なし", ""]
        out += ["## 上限", "", dump((chapter_brief.load(self.root, C.STYLE) or {}).get("limits")), "", "## 検査の条件", ""]
        for cid in dict.fromkeys(re.findall(r"\bK(?:\d\d|X)-\d\d\b", text)):
            if cid in C.ledger():
                out.append(f"- {cid}: {C.ledger()[cid]['check']}")
        if self.again:
            return [*out, ""]           # 前の直しで見た材料は、繰り返さない
        out += ["", *self.notes([s.get("id") for s in slides], text)]
        return out

    def notes(self, ids, text):
        """関わる設計の判断と、章の成果物に残った指摘。"""
        out, seen = ["## 関わる設計の判断", ""], set()
        for name in ids:
            lines = ruling_packet.decisions_for(self.root, name)
            for block in re.split(r"(?m)^(?=### )", "\n".join(lines)):
                if block.strip() and block not in seen:
                    seen.add(block)
                    out.append(block.rstrip())
        if self.kind == "fix" and not self.again:
            issues = []
            for p in sorted((self.root / "work" / DRAFTS[self.stage]).glob("ch*.yaml")):
                doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                issues += [f"- {p.stem}: {i.get('slide', '')} {i.get('issue')}" if isinstance(i, dict) else f"- {p.stem}: {i}"
                           for i in C.as_list(doc.get("issues") if isinstance(doc, dict) else None)]
            out += ["", "## 章を書いた者の指摘", "", *(issues or ["なし"])]
        return out + [""]

    # ---------------------------------------------------------------- 当てる

    def apply(self):
        plan = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
        allowed = [*EDITABLE[self.stage, self.kind], C.PROMISES]
        texts = {n: (self.root / n).read_text(encoding="utf-8") for n in W.artifact_files(self.root)}
        before, problems = dict(texts), []
        for i, e in enumerate(C.dicts(plan.get("edits")), 1):
            if e.get("file") not in allowed:
                problems.append(f"edits {i}: {e.get('file')} は、この回では直せない({'、'.join(allowed)})")
                continue
            try:
                texts[e["file"]] = edit_item(texts[e["file"]], e)
            except ValueError as err:
                problems.append(f"edits {i} {e.get('file')} {e.get('id')}: {err}")
        pairs = [{"old": str(p.get("old")), "new": str(p.get("new"))} for p in C.dicts(plan.get("wording"))]
        for p in pairs:
            if not p["old"] or not any(p["old"] in t for t in texts.values()):
                problems.append(f"wording 「{p['old']}」: どの成果物にもない")
        if pairs:
            texts = {n: W.apply(n, t, pairs)[0] for n, t in texts.items()}
        if C.TERMS in texts:
            texts[C.TERMS] = ban(texts[C.TERMS], C.dicts(plan.get("banned")))
        answer = self.dialogue()[1].name if self.kind == "answer" else None
        if C.dicts(plan.get("promises")):
            texts[C.PROMISES] = add_promises(texts.get(C.PROMISES, "promises:\n"), C.dicts(plan["promises"]), f"requests/{answer}")
        if answer and plan.get("not_promised"):
            row = yaml.safe_dump([{"answer": f"requests/{answer}", "reason": str(plan["not_promised"])}], allow_unicode=True, sort_keys=False, width=100000)
            texts[C.PROMISES] = path_insert(texts.get(C.PROMISES, "promises: []\n"), "not_promised", ["  " + x for x in row.rstrip("\n").split("\n")])
        for n, t in texts.items():
            try:
                C.load_yaml(t)
            except yaml.YAMLError as err:
                problems.append(f"{n}: 当てた結果が YAML として読めない({C.short(err, 120)})")
        if problems:
            return problems + ["何も書き換えていない"], False
        changed = [n for n, t in texts.items() if t != before.get(n)]
        base = self.path.with_name(f"{self.stage}-{self.kind}.base")
        if not self.again or not base.is_file():
            base.write_text(S.git(self.root, "rev-parse", "--short", "HEAD").stdout, encoding="utf-8")   # --record が、この回で変わった所を見分ける
        for n in changed:
            (self.root / n).write_text(texts[n], encoding="utf-8")
        lines = [f"{'、'.join(changed) or 'どの成果物も'} を直した" if changed else "成果物に直しはない"]
        words = [str(w) for w in C.as_list(plan.get("common_words"))]
        lines += self.allow(words)
        fresh = Rework(self.root, self.name)
        if isinstance(plan.get("decision"), dict):
            lines.append(fresh.decide(plan["decision"], answer))
        if self.kind == "fix" and plan.get("request"):
            lines += fresh.ask(str(plan["request"]))
        for key, label in (("left", "直さずに残した指摘"), ("upstream", "この回では直せない所")):
            lines += [f"{label}: {x}" for x in listed(plan.get(key))]
        left = fresh.machine_failures()
        lines += [f"機械の検査に {len(left)}件 残った" if left else "機械の検査に不合格はない", *left]
        return lines, not left

    def allow(self, words):
        """ありふれた語のうち、語彙表にないとして機械の検査が止めたものだけを、allowed に足す。"""
        path = self.root / C.TERMS
        if not words or not path.is_file():
            return []
        rows, _, _ = C.run(self.root, task=MACHINE[self.stage])
        flagged = {w for r in rows if r["verdict"] == "fail" and r["check"] == "KX-17"
                   for w in re.findall(r"[一-鿿ァ-ヶー々]+", str(r.get("reason")))}
        doc = C.load_yaml(path.read_text(encoding="utf-8"))
        new = sorted({f for f in flagged for w in words if f and f in w} - set(map(str, C.as_list(doc.get("allowed")))))
        if new:
            path.write_text(path_insert(path.read_text(encoding="utf-8"), "allowed", [f"  - {w}" for w in new]), encoding="utf-8")
        return [f"語彙表の allowed に足した: {'、'.join(new)}"] if new else []

    def decide(self, d, answer):
        path = self.root / C.DECISIONS
        text = path.read_text(encoding="utf-8") if path.is_file() else "# 設計の判断の記録\n"
        number = max([int(x[1:]) for x, _, _ in decisions_index.entries(text)] or [0]) + 1
        who = f"依頼者({Path(answer).stem})。記録は設計セッション" if answer else "設計セッション"
        body = [f"- {k}: {' '.join(str(d.get(k) or 'なし').split())}" for k in ("状況", "決めたこと", "却下した案", "受け入れた影響")]
        path.write_text(text.rstrip("\n") + f"\n\n## D{number:03d} {d.get('title')}\n" + "\n".join(body)
                        + f"\n- 決めた人と日付: {who}、{datetime.date.today().isoformat()}\n", encoding="utf-8")
        return f"{C.DECISIONS} に D{number:03d} を書いた"

    def ask(self, text):
        """依頼者への問い。{ch1-s1} を番号に直して requests/ に書き、工程4は題と要点の一覧も作る。"""
        number = self.numbers()
        wrong = sorted({s for s in SLIDE_RE.findall(text) if s not in number})
        text = re.sub(r"\{(ch\d+-s\d+)\}", lambda m: number.get(m.group(1), m.group(0)), text)
        folder = self.root / "requests"
        folder.mkdir(exist_ok=True)
        n = max([int(m.group(1)) for p in folder.glob(f"Q{self.stage}-*.md") for m in [re.search(r"-(\d+)$", p.stem)] if m] or [0]) + 1
        stem = f"{self.stage}-{n}"
        show = [f"preview/q{stem}-{BUILD[self.stage]}.pdf"]
        if self.stage == 4:
            show.insert(0, f"preview/q{stem}-storyline.md")
            (self.root / "preview").mkdir(exist_ok=True)
            (self.root / show[0]).write_text(self.outline(), encoding="utf-8")
        text = text.replace("{資料}", "\n".join(f"- {self.root.as_posix()}/{p}" for p in show))
        text = f"# お尋ね({len(re.findall(r'(?m)^(?:#+ )?問[0-9]+', text))}点)\n\n" + text.strip()
        (folder / f"Q{stem}.md").write_text(text.rstrip("\n") + "\n", encoding="utf-8")
        out = [f"requests/Q{stem}.md を書いた。{show[-1]} は、build.py --level {BUILD[self.stage]} --pdf で作って置く"]
        left = SLIDE_RE.findall(text)
        return out + ([f"問いに、番号に直せないIDが残った: {'、'.join(dict.fromkeys(left + wrong))}"] if left or wrong else [])

    def approved_points(self):
        """最後に承認された章構成の、章の要点。"""
        for c in S.git(self.root, "log", "--format=%h", "--", C.STATUS).stdout.split():
            entry = ((S.read_artifact(self.root, c, C.STATUS) or {}).get("artifacts") or {}).get(C.CHAPTERS) or {}
            if entry.get("state") == "approved":
                doc = S.read_artifact(self.root, entry.get("commit"), C.CHAPTERS) or {}
                return {x.get("id"): x.get("point") for x in C.dicts(doc.get("chapters"))}
        # 承認の記録がなければ、ストーリーラインを書き始めた版を、承認された版とみなす
        first = S.git(self.root, "log", "--diff-filter=A", "--format=%h", "--", C.STORY).stdout.split()
        doc = (S.read_artifact(self.root, first[-1], C.CHAPTERS) or {}) if first else {}
        return {x.get("id"): x.get("point") for x in C.dicts(doc.get("chapters"))}

    def outline(self):
        old, out, chapter = self.approved_points(), [], None
        for i, s in enumerate(self.story, 1):
            if s.get("chapter") != chapter:
                chapter = s.get("chapter")
                n, c = next(((n, c) for n, c in enumerate(self.chapters, 1) if c.get("id") == chapter), ("付録", {}))
                star = " ★" if old and old.get(chapter) != c.get("point") else ""
                out += ["", f"## {n}{'章' if c else ''} {c.get('title', '')}{star}".rstrip(), *([f"章の要点: {c.get('point')}"] if c else []), ""]
            out.append(f"{i}. **{s.get('title')}**  \n   {self.point(s) or ''}")
        return "\n".join([f"# 題と要点の一覧(全{len(self.story)}枚)", "", "各スライドの「題」と、そのスライドで言い切る「要点」です。",
                          "★は、前回ご承認の章立てから要点の文を変えた章です。", *out, ""])

    # ---------------------------------------------------------------- 記録する

    def record(self):
        plan = {"fixed": {}}
        for p in sorted(self.path.parent.glob(f"{self.stage}-{self.kind}*.yaml")):
            plan["fixed"].update((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("fixed") or {})
        fixed = {str(k): str(v) for k, v in plan["fixed"].items()}
        lines, ok = [], True
        base = self.path.with_name(f"{self.stage}-{self.kind}.base")
        if not base.is_file():
            return [f"{base} がない。--apply を先に実行する"], False
        base, head = base.read_text(encoding="utf-8").strip(), S.git(self.root, "rev-parse", "--short", "HEAD").stdout.strip()
        moved = [n for n in W.artifact_files(self.root) if not S.unchanged_between(self.root, base, head, n)]
        # 工程5の答えの反映で、工程4の成果物も変わったときは、両方の機械の検査を記録する
        tasks = [MACHINE[4]] if self.stage == 5 and set(moved) & set(STORY_FILES) else []
        for task in [*tasks, MACHINE[self.stage]]:
            run = subprocess.run([sys.executable, str(HERE / "check.py"), str(self.root), "--task", task, "--write", "--brief"],
                                 capture_output=True, text=True)
            lines.append(f"{task}: 終了コード {run.returncode}")
            if run.returncode == 2 or "記録を書かない" in run.stdout + run.stderr:
                return lines + [(run.stdout + run.stderr).strip()[-300:]], False
        doc = S.load_status(self.root)
        groups, records = list(S.all_rounds(self.root).values()), dict(S.latest_records(self.root))
        known = {(f["record"], f["check"], f.get("item")): f.get("note") for f in doc["fixed"]}
        todo, left, gone = {}, [], []
        if C.CHAPTERS in moved and C.STORY not in moved:
            moved.append(C.STORY)       # 節の要点を引くスライドは、章構成の直しで変わる
        for target in moved:
            _, _, stale, _, _ = S.carried_rows(self.root, target, groups, head, doc["wording"], doc["fixed"])
            for name, row in stale:
                if "model" not in records.get(name, {}) or not S.concerns(row.get("check"), target):
                    continue
                item = None if row.get("item") is None else str(row["item"])
                spec = row["check"] + (f"/{item}" if item is not None else "")

                def part(commit):
                    return S.located_in(self.root, target, item, lambda n: S.read_artifact(self.root, commit, n))
                if item is not None and part(head) is None:
                    gone.append(f"{name} {spec}")
                    continue
                if item is not None and part(base) == part(head):
                    continue            # この回より前に変わった行
                note = fixed.get(spec) or known.get((name, row["check"], item))
                if row.get("verdict") == "fail" and not note:
                    left.append(f"直したと書いていない不合格: {name} {spec}")
                    continue
                todo.setdefault((name, note or f"{self.name} の直しに伴って変わった"), []).append(spec)
        for (name, note), rows in todo.items():
            got, done = S.record_fix(self.root, name, list(dict.fromkeys(rows)), note)
            lines += got if not done else [f"{name}: {len(set(rows))}行を届け出た({C.short(note, 40)})"]
            ok &= done
        if gone:
            lines.append(f"指す部分が成果物にないため、届け出られない行 {len(gone)}件: {'、'.join(gone)}")
        lines += left + S.record_check(self.root)
        return lines, ok and not left and not S.record_check.failed


# ---------------------------------------------------------------- 文面を直す。注釈を残すため、項目の行だけを書き換える

def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (list, dict)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from strings(v)


def items_of(doc):
    """(ID, 項目) の一覧。節は章の中から取り出す。"""
    rows = doc.get("chapters") or doc.get("promises") if isinstance(doc, dict) else doc
    for x in C.dicts(rows):
        yield next((str(x[k]) for k in ID_KEYS if x.get(k)), None), x
        for s in C.dicts(x.get("sections")):
            yield str(s.get("id")), s


def item_span(lines, item):
    """項目 item の、行の範囲と、鍵の字下げ。"""
    for key in ID_KEYS:
        for i, line in enumerate(lines):
            m = re.match(rf"^(\s*)- {key}:\s*(['\"]?){re.escape(item)}\2\s*(?:#.*)?$", line)
            if m:
                depth, end = len(m.group(1)), i + 1
                while end < len(lines) and (not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > depth):
                    end += 1
                while not lines[end - 1].strip():
                    end -= 1
                return i, end, depth + 2
    raise ValueError("この ID の項目がない")


def key_span(lines, start, end, depth, key):
    """項目の中の、鍵 key の行の範囲。なければ None。"""
    for i in range(start, end):
        body = lines[i].replace("- ", "  ", 1) if i == start else lines[i]
        if re.match(rf"^ {{{depth}}}{re.escape(key)}:(\s|$)", body):
            j = i + 1
            while j < end:
                indent = len(lines[j]) - len(lines[j].lstrip())
                if lines[j].strip() and not (indent > depth or (indent == depth and lines[j].lstrip().startswith("- "))):
                    break
                j += 1
            return i, j
    return None


def deep_replace(x, old, new):
    if isinstance(x, str):
        return x.replace(old, new)
    if isinstance(x, list):
        return [deep_replace(v, old, new) for v in x]
    if isinstance(x, dict):
        return {k: v if k in FROZEN else deep_replace(v, old, new) for k, v in x.items()}
    return x


def edit_item(text, e):
    """1件の直しを、ファイルの文面に当てる。"""
    lines, item = text.split("\n"), str(e.get("id"))
    start, end, depth = item_span(lines, item)
    now = next((x for i, x in items_of(C.load_yaml(text)) if i == item), None)
    if now is None:
        raise ValueError("この ID の項目がない")
    after = copy.deepcopy(now)
    after.update(e.get("set") or {})
    for p in C.dicts(e.get("replace")):
        old, new = str(p.get("old")), str(p.get("new"))
        if not any(old in s for s in strings(after)):
            raise ValueError(f"「{C.short(old, 40)}」が項目の中にない")
        after = {k: v if k in FROZEN or k == "sections" else deep_replace(v, old, new) for k, v in after.items()}
    for key in C.as_list(e.get("remove")):
        after.pop(key, None)
    if after == now:
        raise ValueError("直しが何も変えない")
    frozen = [k for k in (*FROZEN, *(PROMISE_FROZEN if e["file"] == C.PROMISES else ())) if after.get(k) != now.get(k)]
    if frozen:
        raise ValueError(f"{'、'.join(frozen)} は変えられない")
    for key in [*now, *(k for k in after if k not in now)]:
        if after.get(key) == now.get(key) and (key in after) == (key in now):
            continue
        new = [" " * depth + line for line in yaml.safe_dump({key: after[key]}, allow_unicode=True, sort_keys=False, width=100000).rstrip("\n").split("\n")] \
            if key in after else []
        span = key_span(lines, start, end, depth, key)
        a, b = span or (end, end)
        lines[a:b] = new
        end += len(new) - (b - a)
    return "\n".join(lines)


def path_insert(text, key, new):
    """最上位の鍵 key の並びの終わりに、行を足す。鍵がなければ作る。"""
    lines = text.rstrip("\n").split("\n")
    at = next((i for i, line in enumerate(lines) if re.match(rf"{key}:", line)), None)
    if at is None or re.match(rf"{key}:\s*\[\s*\]", lines[at]):
        if at is not None:
            lines.pop(at)
        return "\n".join(lines + [f"{key}:", *new]) + "\n"
    end = at + 1
    while end < len(lines) and (not lines[end].strip() or lines[end][0] in " -#"):
        end += 1
    while not lines[end - 1].strip() or lines[end - 1].startswith("#"):
        end -= 1
    return "\n".join(lines[:end] + new + lines[end:]) + "\n"


def block(row):
    text = yaml.safe_dump([row], allow_unicode=True, sort_keys=False, width=100000).rstrip("\n")
    return ["  " + line for line in text.split("\n")]


def ban(text, rows):
    """使わない語を語彙表に足し、allowed から外す。"""
    for r in rows:
        word = str(r.get("term"))
        text = path_insert(text, "banned", block({"term": word, "reason": r.get("reason"), "use": C.as_list(r.get("use"))}))
        text = re.sub(rf"(?m)^\s*- {re.escape(word)}\n", "", text)
    return text


def add_promises(text, rows, source):
    n = max([int(x) for x in re.findall(r"id:\s*PM-(\d+)", text)] or [0])
    for i, r in enumerate(rows, n + 1):
        text = path_insert(text, "promises", block({"id": f"PM-{i:02d}", "what": r.get("what"), "said": r.get("said"), "from": source,
                                                    **{k: v for k, v in r.items() if k not in ("id", "what", "said", "from")}}))
    return text


def listed(x):
    return [f"{k}: {v}" for k, v in x.items()] if isinstance(x, dict) else [str(v) for v in C.as_list(x)]


def main(argv=None):
    ap = argparse.ArgumentParser(description="工程4と5の、検査の後の直しと、承認の答えの反映を、作業票と機械で行う")
    ap.add_argument("deck")
    ap.add_argument("name", help="4-fix、4-answer、5-fix、5-answer。もう1度直すときは 4-fix-2 など")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--make", action="store_true", help="作業票を作る")
    g.add_argument("--apply", action="store_true", help="直しの指示を成果物に当てる")
    g.add_argument("--record", action="store_true", help="コミットした後に、検査と直しの届け出を記録する")
    g.add_argument("--allow", nargs="+", metavar="語", help="--apply の後に止まった語のうち、説明の要らないありふれた語を、語彙表の allowed に足す")
    a = ap.parse_args(argv)
    if not PASS_RE.fullmatch(a.name):
        ap.error(f"{a.name} は、4-fix、4-answer、5-fix、5-answer の形でない")
    work = Rework(a.deck, a.name)
    if a.make:
        made = chapter_brief.write_split(work.root / WORK / f"brief-{a.name}.md", work.make())
        print("、".join(map(str, made)) + " に書いた")
        return 0
    if a.allow:
        left = work.allow(a.allow) + work.machine_failures()
        print("\n".join(left))
        return int(any(x.startswith("[") for x in left))
    if a.apply and not work.path.is_file():
        ap.error(f"{work.path} がない")
    lines, ok = work.apply() if a.apply else work.record()
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
