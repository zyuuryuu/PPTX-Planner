#!/usr/bin/env python3
"""工程表(docs/tasks.yaml)を確かめ、作業の一覧を文書に書き出す。

使い方:
  python3 tools/tasks_table.py            文書の中の作業の一覧を書き換える
  python3 tools/tasks_table.py --check    工程表と文書を確かめる。誤りがあれば終了コード1
  python3 tools/tasks_table.py --stats    作業ごと、担当ごとの読む量(バイト)を出す
  python3 tools/tasks_table.py --table    工程ごとの作業の一覧を Markdown で出す

文書の中の、次の2行の間を書き換える。

  <!-- tasks:begin -->          作業の一覧
  <!-- tasks:begin skills -->   スキルの一覧
  <!-- tasks:end -->

begin と end の組が崩れている文書が1つでもあれば、何も書かずにエラーで終わる。

sections と references は「文書#見出し」の形で書く。見出しは、文書にある文字列のままとする。
「文書#前文」は、文書の題から最初の見出しまでを指す。見出しを付けなければ、文書まるごとを指す。
1箇所は、見出しから、次の見出しの手前までである。下位の見出しは含まない。下位の見出しは、個別に書く。

--check が確かめること:
  - sections と references の見出しが実在する。
  - 工程の文書(stages/)の見出しが、いずれかの作業の sections にある。次の見出しは対象から外す。
      直下に文がない見出し
      直下が、検査の台帳から作る区間だけの見出し(合格条件、開始の条件、終了の条件)
  - 見出しの直下に「担当: 〇〇。」の行がある場合は、その見出しを sections に持つ作業の担当が、それと合う。
  - 台帳の検査が、判定者ごとに、その判定者が担当である作業の checks にある。
    資料の作り方(production)を分けた検査では、その作り方の資料で行う作業にある。
  - 担当が、決めた一覧にある。skill が、工程表の skills にある、その担当と工程のスキルである。
  - 工程表の skills と roles の書式が正しい。roles の rules と report の見出しが実在する。
  - 工程表の formats が、成果物の名前から、実在する「文書#見出し」への対応である。その成果物が、いずれかの作業の outputs にある。
  - next が実在する作業を指す。どこからも来ない作業は start: true、次がない作業は end: true である。
  - restricted: true の作業の inputs が、「ファイル#項目」か「ファイル#-項目」の形で項目まで絞られている。
    同じファイルに、項目だけを渡す書き方と、項目を除く書き方を混ぜていない。
    まるごとのファイルを渡す場合は、そう定めた箇所(検査のID、または「文書#見出し」)が restricted_by にある。
  - inputs の「00-brief.md#項目」の項目が、工程0のブリーフの項目にある。
  - 全ての入力が、上流の作業の outputs にあるか、工程表の boundary の external_inputs にある。
    全ての出力が、いずれかの作業の inputs にあるか、boundary の final_outputs にある。
"""
import argparse
import os
import re
import statistics
import sys

import yaml

from checks_table import PRODUCTIONS

ROLES = {
    "user": "ユーザー",
    "designer": "設計セッション",
    "collector": "収集セッション",
    "writer": "執筆のセッション",
    "inspector": "検査セッション",
    "reader": "読み手の役のセッション",
    "pm": "PM",
    "machine": "機械",
}
NO_SKILL = ("user", "machine")
SKILL_NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
REQUIRED = ("id", "stage", "name", "role", "skill", "inputs", "outputs", "sections", "references", "checks", "next")
DIRECT = ("name", "agent", "model", "arguments", "body", "basis")   # 小さなスキル(direct)の項目
DIRECT_MODELS = ("opus", "sonnet", "haiku")
AGENT = ("description", "tools", "prompt")   # 専用のエージェントの項目
SECLUDED_TOOLS = {"Read", "Write", "Edit"}   # 入力を限る作業の、専用のエージェントに持たせてよい道具(tools/seclude.py)
OPTIONAL = ("production", "notes", "direct", "command", "restricted", "restricted_by", "start", "end")
BOUNDARY = ("external_inputs", "final_outputs")
LISTS = ("inputs", "outputs", "sections", "references", "checks", "next")
PREAMBLE = "前文"
BEGIN = re.compile(r"^<!-- tasks:begin(?: (.+?))? -->$")
END = "<!-- tasks:end -->"
NOTICE = "<!-- この区間は tools/tasks_table.py が tasks.yaml から作る。直接は直さない -->"
HEADING = re.compile(r"^(#{1,6}) (.+?)\s*$")
CHECKS_BEGIN = re.compile(r"^<!-- checks:begin(?: .+?)? -->$")
CHECKS_END = "<!-- checks:end -->"
ROLE_LINE = re.compile(r"^担当: (.+?)。$")
BRIEF = "00-brief.md"


MODELS = ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5")   # 役ごとのモデル(organization.md「役ごとのモデル」)

def as_list(value):
    return value if isinstance(value, list) else [value]


class Doc:
    """文書の行と見出し。見出しごとに、範囲(end)と、直下の範囲(own_end)を持つ。"""

    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.lines = f.read().split("\n")
        self.sizes = [len((text + "\n").encode("utf-8")) for text in self.lines]
        if self.lines and self.lines[-1] == "":
            self.sizes[-1] = 0
        found, fenced = [], False
        for number, text in enumerate(self.lines):
            if text.startswith("```"):
                fenced = not fenced
            m = None if fenced else HEADING.match(text)
            if m:
                found.append({"line": number, "level": len(m.group(1)), "title": m.group(2)})
        total = len(self.lines)
        for k, h in enumerate(found):
            later = found[k + 1:]
            h["own_end"] = later[0]["line"] if later else total
            h["end"] = next((x["line"] for x in later if x["level"] <= h["level"]), total)
            h["parents"] = []
        stack = []
        for h in found:
            while stack and stack[-1]["level"] >= h["level"]:
                stack.pop()
            h["parents"] = [x["title"] for x in stack]
            stack.append(h)
        self.headings = found

    def span(self, title):
        """見出しの直下の範囲を、行の番号の集合で返す。見出しがなければ、エラーの文を返す。"""
        if title is None:
            return set(range(len(self.lines)))
        if title == PREAMBLE:
            if not self.headings or self.headings[0]["level"] != 1:
                return "題がない"
            return set(range(self.headings[0]["line"], self.headings[0]["own_end"]))
        found = [h for h in self.headings if h["title"] == title]
        if len(found) != 1:
            return "見出しがない" if not found else f"同じ見出しが {len(found)} つある"
        return set(range(found[0]["line"], found[0]["own_end"]))

    def role_of(self, title):
        """見出しの直下の「担当: 〇〇。」の行が示す担当。なければ None。"""
        for h in self.headings:
            if h["title"] == title:
                for text in self.lines[h["line"] + 1:h["own_end"]]:
                    m = ROLE_LINE.match(text.strip())
                    if m:
                        return m.group(1)
        return None

    def own_text(self, h):
        """見出しの直下の文。空行と、検査の台帳から作る区間を除く。"""
        kept, inside = [], False
        for text in self.lines[h["line"] + 1:h["own_end"]]:
            text = text.strip()
            if CHECKS_BEGIN.match(text):
                inside = True
            elif text == CHECKS_END:
                inside = False
            elif text and not inside:
                kept.append(text)
        return kept


class Docs:
    def __init__(self, root):
        self.root, self.cache = root, {}

    def get(self, path):
        if path not in self.cache:
            full = os.path.join(self.root, path)
            self.cache[path] = Doc(full) if os.path.isfile(full) else None
        return self.cache[path]

    def resolve(self, ref):
        """「文書#見出し」を、(文書, 行の集合)にする。だめなら (文書, エラーの文)。"""
        path, _, title = ref.partition("#")
        doc = self.get(path)
        if doc is None:
            return path, "文書がない"
        return path, doc.span(title or None)

    def size(self, path, numbers):
        doc = self.get(path)
        return sum(doc.sizes[n] for n in numbers)


class Plan:
    """工程表。作業(tasks)、スキル(skills)、担当ごとの項目(roles)、成果物の書式の置き場(formats)を持つ。"""

    def __init__(self, tasks, skills, roles, formats=None, boundary=None, agents=None):
        self.tasks, self.skills, self.roles = tasks, skills, roles
        self.formats = formats if isinstance(formats, dict) else {}
        self.boundary = boundary if isinstance(boundary, dict) else {}
        self.agents = agents if isinstance(agents, dict) else {}
        self.by_id = {t.get("id"): t for t in tasks}

    def skill_for(self, role, stage):
        """担当と工程から、スキルを返す。なければ None。"""
        for s in self.skills:
            if s.get("role") == role and stage in as_list(s.get("stages", [])):
                return s
        return None

    def skill_of(self, task):
        """作業の手順を持つスキルの名前。複数の工程で行う作業は、最初の工程のスキルが持つ。"""
        if task.get("role") in NO_SKILL:
            return None
        found = self.skill_for(task.get("role"), as_list(task.get("stage", [None]))[0])
        return found["name"] if found else None

    def tasks_of(self, skill):
        """スキルが扱う作業を、(作業, 手順を持つか)の組で、工程表の順に返す。"""
        out = []
        for t in self.tasks:
            if t["role"] == skill["role"] and set(as_list(t["stage"])) & set(skill["stages"]):
                out.append((t, t["skill"] == skill["name"]))
        return out


def load_plan(path):
    """工程表を読み、(工程表, 誤りの一覧)を返す。"""
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        return Plan([], [], {}), ["工程表に count と tasks がない"]
    tasks, errors = data["tasks"], []
    if data.get("count") != len(tasks):
        errors.append(f"count が {data.get('count')} で、作業は {len(tasks)} 件ある")
    skills, roles = data.get("skills"), data.get("roles")
    if not isinstance(skills, list) or not isinstance(roles, dict):
        return Plan(tasks, [], {}), errors + ["工程表に skills と roles がない"]
    formats = data.get("formats", {})
    if not isinstance(formats, dict):
        errors.append("formats が、成果物の名前から「文書#見出し」への対応でない")
    boundary = data.get("boundary", {})
    if not isinstance(boundary, dict) or set(boundary) - set(BOUNDARY) or any(
            not isinstance(boundary.get(k, []), list) or any(not isinstance(x, str) for x in boundary.get(k, []))
            for k in BOUNDARY):
        errors.append("boundary が、external_inputs と final_outputs の、文字列の一覧でない")
        boundary = {}
    agents = data.get("agents", {})
    if not isinstance(agents, dict):
        errors.append("agents が、エージェントの名前から項目への対応でない")
    return Plan(tasks, skills, roles, formats, boundary, agents), errors


def load(path):
    plan, errors = load_plan(path)
    return plan.tasks, errors


def check_skills(plan, docs):
    """skills と roles の誤りを挙げる。"""
    errors, seen = [], set()
    for s in plan.skills:
        name = str(s.get("name", "(nameなし)")) if isinstance(s, dict) else "(書式が違う)"
        if not isinstance(s, dict) or set(s) != {"name", "role", "stages", "description"}:
            errors.append(f"skills の {name}: 項目は name、role、stages、description である")
            continue
        if not SKILL_NAME.fullmatch(name) or len(name) > 64:
            errors.append(f"skills の {name}: name が小文字とハイフンの形でない。または64字を超える")
        if name in seen:
            errors.append(f"skills の {name}: name が重なっている")
        seen.add(name)
        if s["role"] not in ROLES or s["role"] in NO_SKILL:
            errors.append(f"skills の {name}: スキルを持てない担当 {s['role']}")
        stages = s["stages"]
        if not isinstance(stages, list) or not stages or any(not isinstance(n, int) or not 0 <= n <= 9 for n in stages):
            errors.append(f"skills の {name}: stages が0から9の番号の一覧でない")
        text = s["description"]
        if not isinstance(text, str) or not text.strip() or "\n" in text or len(text) > 200 or set(text) & set("<>"):
            errors.append(f"skills の {name}: description は、1行で、200字までで、< と > を使わずに書く")
    if errors:
        return errors
    pairs = {}
    for s in plan.skills:
        for stage in s["stages"]:
            if (s["role"], stage) in pairs:
                errors.append(f"skills の {s['name']}: 担当と工程が {pairs[(s['role'], stage)]} と重なっている")
            pairs[(s["role"], stage)] = s["name"]
    for role, entry in plan.roles.items():
        if role not in ROLES or role in NO_SKILL:
            errors.append(f"roles の {role}: スキルを持てない担当である")
        if not isinstance(entry, dict) or not set(entry) <= {"rules", "rules_after", "report", "model"} or not entry.get("rules"):
            errors.append(f"roles の {role}: 項目は rules、rules_after、report、model で、rules は必ず書く")
            continue
        if "model" in entry and entry["model"] not in MODELS:
            errors.append(f"roles の {role}: model は {'、'.join(MODELS)} のどれか")
        for key in ("rules", "rules_after", "report"):
            refs = entry.get(key, [])
            if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
                errors.append(f"roles の {role}: {key} が文字列の一覧でない")
                continue
            for ref in refs:
                if "#" not in ref or isinstance(docs.resolve(ref)[1], str):
                    errors.append(f"roles の {role}: {key} の {ref}: 実在する「文書#見出し」でない")
    for s in plan.skills:
        if s["role"] not in plan.roles:
            errors.append(f"skills の {s['name']}: roles に担当 {s['role']} がない")
    made = {name for t in plan.tasks for name in t.get("outputs", [])}
    for name, ref in plan.formats.items():
        if not isinstance(ref, str) or "#" not in ref or isinstance(docs.resolve(ref)[1], str):
            errors.append(f"formats の {name}: {ref}: 実在する「文書#見出し」でない")
        if name not in made:
            errors.append(f"formats の {name}: どの作業の outputs にもない")
    return errors


def check_direct(plan, docs):
    """小さなスキル(direct)と、専用のエージェント(agents)の誤りを挙げる。"""
    errors, names, used = [], {s["name"] for s in plan.skills}, set()
    for name, entry in plan.agents.items():
        if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
            errors.append(f"agents の {name}: 名前が小文字とハイフンの形でない")
        if not isinstance(entry, dict) or set(entry) != set(AGENT):
            errors.append(f"agents の {name}: 項目は {'、'.join(AGENT)} である")
        elif not isinstance(entry["tools"], list) or not entry["tools"] or any(
                not isinstance(x, str) or not x for x in entry["tools"] + [entry["description"], entry["prompt"]]):
            errors.append(f"agents の {name}: tools は空でない文字列の一覧、ほかは文で書く")
    for t in plan.tasks:
        if "direct" not in t:
            continue
        tid, d = t.get("id"), t["direct"]
        if not isinstance(d, dict) or set(d) - {"secluded"} != set(DIRECT):
            errors.append(f"{tid}: direct の項目は {'、'.join(DIRECT)} である")
            continue
        if t.get("role") in NO_SKILL:
            errors.append(f"{tid}: direct は、LLMの担当の作業だけに書く")
        # 検査と読み手は、見せないものが見えると判断が変わる。例外を作らない
        if bool(t.get("restricted")) != (d.get("secluded") is True):
            errors.append(f"{tid}: 入力を限る作業の direct には、secluded: true を書く。ほかの作業には書かない")
        agent_tools = (plan.agents.get(d["agent"]) or {}).get("tools") if isinstance(plan.agents.get(d["agent"]), dict) else None
        if d.get("secluded") and (t.get("role") in ("inspector", "reader") or set(as_list(agent_tools)) - SECLUDED_TOOLS):
            errors.append(f"{tid}: secluded は、執筆の作業と、読み書きの道具だけを持つエージェントに限る")
        if not isinstance(d["name"], str) or not SKILL_NAME.fullmatch(d["name"]) or d["name"] in names:
            errors.append(f"{tid}: direct の name が小文字とハイフンの形でない。またはほかのスキルと重なっている")
        else:
            names.add(d["name"])
        if d["agent"] not in plan.agents:
            errors.append(f"{tid}: direct の agent {d['agent']} が agents にない")
        used.add(d["agent"])
        if d["model"] not in DIRECT_MODELS:
            errors.append(f"{tid}: direct の model は {'、'.join(DIRECT_MODELS)} のどれか")
        if not isinstance(d["arguments"], str) or not isinstance(d["basis"], str):
            errors.append(f"{tid}: direct の arguments と basis は文字列で書く")
        if not isinstance(d["body"], str) or "#" not in d["body"] or isinstance(docs.resolve(d["body"])[1], str):
            errors.append(f"{tid}: direct の body {d['body']}: 実在する「文書#見出し」でない")
    errors += [f"agents の {name}: どの作業の direct にもない" for name in plan.agents if name not in used]
    return errors


def is_stage_doc(path):
    return path.startswith("stages/")


def check(plan, docs, ledger):
    """工程表の誤りを挙げる。"""
    tasks = plan.tasks
    errors, seen = check_skills(plan, docs), set()
    if errors:
        return errors
    for t in tasks:
        tid = str(t.get("id", "(idなし)"))
        for key in REQUIRED:
            if key not in t:
                errors.append(f"{tid}: {key} がない")
        for key in t:
            if key not in REQUIRED + OPTIONAL:
                errors.append(f"{tid}: 知らない項目 {key}")
        if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", tid):
            errors.append(f"{tid}: id が小文字とハイフンの形でない")
        if tid in seen:
            errors.append(f"{tid}: id が重なっている")
        seen.add(tid)
        stages = as_list(t.get("stage", []))
        if not stages or any(not isinstance(s, int) or not 0 <= s <= 9 for s in stages):
            errors.append(f"{tid}: stage が0から9の番号でない")
        if not isinstance(t.get("name"), str) or not t.get("name"):
            errors.append(f"{tid}: name がない")
        role = t.get("role")
        if role not in ROLES:
            errors.append(f"{tid}: 知らない担当 {role}")
        elif t.get("skill") != plan.skill_of(t):
            errors.append(f"{tid}: skill が {t.get('skill')} で、担当 {role} の、この工程のスキルは {plan.skill_of(t)} である")
        elif role not in NO_SKILL:
            for stage in stages:
                if plan.skill_for(role, stage) is None:
                    errors.append(f"{tid}: 担当 {role} の工程{stage}のスキルが skills にない")
        if t.get("production", "patterns") not in PRODUCTIONS:
            errors.append(f"{tid}: production は {'、'.join(PRODUCTIONS)} のどちらかである")
        if role == "machine":
            if "command" not in t:
                errors.append(f"{tid}: 機械の作業に command がない")
            elif t["command"] is not None and not isinstance(t["command"], str):
                errors.append(f"{tid}: command がコマンドの文でも null でもない")
        elif "command" in t:
            errors.append(f"{tid}: command は機械の作業だけに書く")
        for key in LISTS + ("restricted_by", "notes"):
            if not isinstance(t.get(key, []), list) or any(not isinstance(x, str) for x in t.get(key, [])):
                errors.append(f"{tid}: {key} が文字列の一覧でない")
        for key in ("restricted", "start", "end"):
            if t.get(key, True) is not True:
                errors.append(f"{tid}: {key} は true だけを書ける")
    errors += check_direct(plan, docs)
    if errors:
        return errors
    errors += check_inputs(tasks, docs, ledger)
    errors += check_flow(tasks)
    errors += check_dataflow(tasks, plan.boundary)
    for t in tasks:
        for key in ("sections", "references"):
            for ref in t[key]:
                _, numbers = docs.resolve(ref)
                if isinstance(numbers, str):
                    errors.append(f"{t['id']}: {key} の {ref}: {numbers}")
        for ref in t["sections"]:
            if "#" not in ref:
                errors.append(f"{t['id']}: sections の {ref}: 見出しがない。文書まるごとは references に書く")
        for target in t["next"]:
            if target not in seen:
                errors.append(f"{t['id']}: next の先がない {target}")
        for cid in t["checks"]:
            if cid not in ledger:
                errors.append(f"{t['id']}: 台帳にない検査 {cid}")
        for ref in t["sections"]:
            path, _, title = ref.partition("#")
            label = docs.get(path).role_of(title) if docs.get(path) else None
            if label and label != ROLES[t["role"]]:
                errors.append(f"{t['id']}: {ref} の担当は {label} で、作業の担当は {ROLES[t['role']]} である")
    for cid, entry in ledger.items():
        for judge in as_list(entry["judge"]):
            for way in PRODUCTIONS:
                if entry.get("production", way) == way and not any(
                        t["role"] == judge and cid in t["checks"] and t.get("production", way) == way for t in tasks):
                    errors.append(f"{cid}: {PRODUCTIONS[way]}で、判定者 {ROLES.get(judge, judge)} が担当である作業の checks にない")
    errors += uncovered(tasks, docs)
    return errors


def brief_items(docs):
    """工程0の成果物の表から、ブリーフの項目の名前を集める。"""
    doc, items = docs.get("stages/00-brief.md"), set()
    for h in doc.headings if doc else []:
        if h["title"] == "成果物":
            for text in doc.lines[h["line"]:h["own_end"]]:
                cells = [c.strip() for c in text.strip().strip("|").split("|")]
                if text.startswith("|") and len(cells) == 2 and not set(cells[0]) <= set("-"):
                    items.add(cells[0])
                elif items and not text.startswith("|"):
                    break
    return items


def check_inputs(tasks, docs, ledger):
    """inputs の書き方と、入力を限る作業の絞り方を確かめる。"""
    errors, items = [], brief_items(docs)
    for t in tasks:
        for entry in t["inputs"]:
            name, sep, item = entry.partition("#")
            if not name or (sep and not item):
                errors.append(f"{t['id']}: inputs の {entry}: 「ファイル#項目」の形でない")
            if name == BRIEF and sep and item not in items:
                errors.append(f"{t['id']}: inputs の {entry}: ブリーフにない項目である")
        if "restricted_by" in t and not t.get("restricted"):
            errors.append(f"{t['id']}: restricted_by は restricted: true の作業だけに書く")
        if not t.get("restricted"):
            continue
        if not t["inputs"]:
            errors.append(f"{t['id']}: restricted なのに inputs が空である")
        for ref in t.get("restricted_by", []):
            if ref not in ledger and isinstance(docs.resolve(ref)[1], str):
                errors.append(f"{t['id']}: restricted_by の {ref}: 検査のIDでも、実在する見出しでもない")
        for name in dict.fromkeys(e.partition("#")[0] for e in t["inputs"]):
            picked = [e.partition("#")[2] for e in t["inputs"] if "#" in e and e.partition("#")[0] == name]
            if len({i.startswith("-") for i in picked}) > 1:
                errors.append(f"{t['id']}: inputs の {name}: 項目だけを渡す書き方と、項目を除く書き方を混ぜている")
            if "-" in picked:
                errors.append(f"{t['id']}: inputs の {name}#-: 除く項目の名前がない")
        whole = [e for e in t["inputs"] if "#" not in e]
        if whole and not t.get("restricted_by"):
            errors.append(f"{t['id']}: restricted なのに、項目まで絞っていない入力がある {whole}。"
                          "まるごと渡すと定めた箇所を restricted_by に書く")
    return errors


def check_flow(tasks):
    """next のつながりを確かめる。"""
    errors = []
    reached = {target for t in tasks for target in t["next"]}
    for t in tasks:
        if t["id"] in t["next"]:
            errors.append(f"{t['id']}: next が自分を指している")
        if t["id"] not in reached and not t.get("start"):
            errors.append(f"{t['id']}: どの作業の next からも来ない。始点なら start: true を書く")
        if t["id"] in reached and t.get("start"):
            errors.append(f"{t['id']}: start: true なのに、ほかの作業の next から来る")
        if not t["next"] and not t.get("end"):
            errors.append(f"{t['id']}: next が空である。終点なら end: true を書く")
        if t["next"] and t.get("end"):
            errors.append(f"{t['id']}: end: true なのに next がある")
    return errors


def artifact(entry):
    """inputs と outputs の書き方から、成果物の名前(「#」の前)を返す。"""
    return entry.partition("#")[0]


def upstream(tasks):
    """作業ごとに、next をさかのぼって届く作業の id の集合を返す。"""
    before = {t["id"]: set() for t in tasks}
    for t in tasks:
        for target in t["next"]:
            if target in before:
                before[target].add(t["id"])
    found = {}
    for tid in before:
        seen, stack = set(), list(before[tid])
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack.extend(before[x])
        found[tid] = seen
    return found


def check_dataflow(tasks, boundary):
    """inputs と outputs のつながりを確かめる。

    - 全ての入力が、その作業より上流(next をさかのぼって届く作業)の outputs にあるか、boundary の external_inputs にある。
    - 全ての出力が、いずれかの作業の inputs にあるか、boundary の final_outputs にある。
    - boundary に挙げたものが、実際に作業の inputs、outputs にある。作業が作るものを external_inputs に挙げていない。
    """
    errors = []
    external = set(boundary.get("external_inputs", []))
    final = set(boundary.get("final_outputs", []))
    made = {artifact(o): t["id"] for t in tasks for o in t["outputs"]}
    read = {artifact(i) for t in tasks for i in t["inputs"]}
    ups = upstream(tasks)
    by_id = {t["id"]: t for t in tasks}
    for t in tasks:
        before = {artifact(o) for u in ups[t["id"]] for o in by_id[u]["outputs"]}
        for entry in dict.fromkeys(artifact(i) for i in t["inputs"]):
            if entry in external:
                continue
            if entry not in made:
                errors.append(f"{t['id']}: inputs の {entry}: どの作業の outputs にもない。工程の外から来るなら、boundary の external_inputs に書く")
            elif entry not in before and entry not in {artifact(o) for o in t["outputs"]}:
                errors.append(f"{t['id']}: inputs の {entry}: 上流の作業が作らない(作るのは {made[entry]})")
    for entry, tid in made.items():
        if entry not in read and entry not in final:
            errors.append(f"{tid}: outputs の {entry}: どの作業も読まない。工程の外へ出すなら、boundary の final_outputs に書く")
    for entry in sorted(external):
        if entry not in read:
            errors.append(f"boundary の external_inputs の {entry}: どの作業の inputs にもない")
        if entry in made:
            errors.append(f"boundary の external_inputs の {entry}: 作業 {made[entry]} が作る")
    for entry in sorted(final - set(made)):
        errors.append(f"boundary の final_outputs の {entry}: どの作業の outputs にもない")
    return errors


def uncovered(tasks, docs):
    """工程の文書の見出しのうち、どの作業の sections にも割り当たっていないものを挙げる。"""
    listed = {}
    for t in tasks:
        for ref in t["sections"] + ([t["direct"]["body"]] if "direct" in t else []):
            path, _, title = ref.partition("#")
            listed.setdefault(path, set()).add(title)
    errors = []
    stage_dir = os.path.join(docs.root, "stages")
    for name in sorted(os.listdir(stage_dir)):
        if not name.endswith(".md"):
            continue
        path = "stages/" + name
        doc, titles = docs.get(path), listed.get("stages/" + name, set())
        for h in doc.headings:
            if not doc.own_text(h):
                continue
            label = PREAMBLE if h["level"] == 1 else h["title"]
            if label not in titles:
                errors.append(f"{path}#{label}: どの作業の sections にもない")
    return errors


def volume(task, docs):
    """作業が読む箇所を、文書ごとの行の集合で返す。"""
    selected = {}
    for ref in task["sections"] + task["references"]:
        path, numbers = docs.resolve(ref)
        selected.setdefault(path, set()).update(numbers)
    return selected


def stats(tasks, docs):
    per_role, merged = {}, {}
    print("作業ごと(バイト):")
    for t in tasks:
        selected = volume(t, docs)
        size = sum(docs.size(path, numbers) for path, numbers in selected.items())
        per_role.setdefault(t["role"], []).append(size)
        for path, numbers in selected.items():
            merged.setdefault(t["role"], {}).setdefault(path, set()).update(numbers)
        print(f"  {t['id']}({ROLES[t['role']]}): {size:,}")
    print("担当ごと(バイト。作業の数、合計、1つの作業の最大、中央、重なりを除いた量):")
    everything = []
    for role, label in ROLES.items():
        sizes = per_role.get(role)
        if not sizes:
            continue
        everything += sizes
        union = sum(docs.size(path, numbers) for path, numbers in merged[role].items())
        print(f"  {label}: {len(sizes)}件、{sum(sizes):,}、{max(sizes):,}、{int(statistics.median(sizes)):,}、{union:,}")
    print(f"  計: {len(everything)}件、{sum(everything):,}、{max(everything):,}、{int(statistics.median(everything)):,}")


def stage_text(stages):
    stages = as_list(stages)
    return str(stages[0]) if len(stages) == 1 else f"{stages[0]}〜{stages[-1]}"


def table(tasks):
    """工程ごとの作業の一覧を、Markdown の行の一覧で返す。"""
    out = ["| 工程 | 作業 | 名前 | 担当 |", "|---|---|---|---|"]
    for t in tasks:
        only = f"({PRODUCTIONS[t['production']]}だけ)" if t.get("production") else ""
        out.append(f"| {stage_text(t['stage'])} | `{t['id']}` | {t['name']}{only} | {ROLES[t['role']]} |")
    return out


def skills_table(plan):
    """スキルの一覧を、Markdown の行の一覧で返す。作業の数は、手順を持つ作業の数である。"""
    out = ["| スキル | 担当 | 工程 | 作業の数 |", "|---|---|---|---|"]
    for s in plan.skills:
        count = sum(1 for t in plan.tasks if t["skill"] == s["name"])
        out.append(f"| `{s['name']}` | {ROLES[s['role']]} | {stage_text(s['stages'])} | {count} |")
    return out


def documents(root):
    for folder, _, files in sorted(os.walk(root)):
        for name in sorted(files):
            if name.endswith(".md"):
                yield os.path.join(folder, name)


def outside(lines, path):
    """区間の外の行を返す。begin と end の組が崩れていれば、エラーにする。"""
    kept, inside = [], False
    for number, text in enumerate(lines, 1):
        text = text.strip()
        if BEGIN.match(text):
            if inside:
                raise ValueError(f"{path}:{number}: end の前に次の begin がある")
            inside = True
        elif text == END:
            if not inside:
                raise ValueError(f"{path}:{number}: begin のない end がある")
            inside = False
        elif "tasks:begin" in text or "tasks:end" in text:
            raise ValueError(f"{path}:{number}: begin か end の書き方が違う")
        elif not inside:
            kept.append(text)
    if inside:
        raise ValueError(f"{path}: begin の後に end がない")
    return kept


def rebuild(path, bodies):
    """文書を読み、区間を作り直した全文と、元の全文を返す。区間がなければ None。

    bodies は、区間の名前(名前のない区間は None)から、中身の行の一覧への対応。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    before = outside(lines, path)
    out, skipping, found = [], False, False
    for text in lines:
        begin = BEGIN.match(text.strip())
        if begin:
            if begin.group(1) not in bodies:
                raise ValueError(f"{path}: 知らない区間の名前 {begin.group(1)}")
            found, skipping = True, True
            out += [text, NOTICE, ""] + bodies[begin.group(1)] + [""]
        elif text.strip() == END:
            skipping = False
            out.append(text)
        elif not skipping:
            out.append(text)
    if outside(out, path) != before:
        raise ValueError(f"{path}: 区間の外の文面が変わる。書き込まない")
    return ("\n".join(out), "\n".join(lines)) if found else None


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="工程表を確かめ、作業の一覧を文書に書き出す")
    parser.add_argument("--check", action="store_true", help="工程表と文書を確かめる")
    parser.add_argument("--stats", action="store_true", help="読む量を出す")
    parser.add_argument("--table", action="store_true", help="作業の一覧を Markdown で出す")
    parser.add_argument("--docs", default=os.path.join(here, "..", "docs"), help="文書のディレクトリ")
    args = parser.parse_args()
    root = os.path.normpath(args.docs)

    plan, errors = load_plan(os.path.join(root, "tasks.yaml"))
    tasks = plan.tasks
    if not errors:
        with open(os.path.join(root, "checks.yaml"), encoding="utf-8") as f:
            ledger = {e["id"]: e for e in yaml.safe_load(f)["checks"]}
        errors = check(plan, Docs(root), ledger)
    if errors:
        print("工程表に誤りがある:", *errors, sep="\n  ")
        return 1
    if args.stats:
        stats(tasks, Docs(root))
        return 0
    if args.table:
        print("\n".join(table(tasks)))
        return 0

    stale, broken, found = {}, [], False
    bodies = {None: table(tasks), "skills": skills_table(plan)}
    for path in documents(root):
        try:
            result = rebuild(path, bodies)
        except ValueError as error:
            broken.append(str(error))
            continue
        if result is not None:
            found = True
            if result[0] != result[1]:
                stale[path] = result[0]
    if broken:
        print("区間が崩れている。何も書いていない:", *broken, sep="\n  ")
        return 1
    if not found:
        print("作業の一覧を書く区間が、どの文書にもない")
        return 1
    if not args.check:
        for path, text in stale.items():
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    if args.check and stale:
        print("工程表とずれている文書がある:", *stale, sep="\n  ")
        return 1
    if stale:
        print("書き換えた文書:", *stale, sep="\n  ")
    else:
        print(f"工程表に誤りはない。文書は工程表と一致している(作業 {len(tasks)} 件)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
