#!/usr/bin/env python3
"""状態の記録(status.yaml)を書く機械の命令。書式と決まりは docs/rework.md の「状態の記録」「前の回の合格の引き継ぎ」「承認の記録」「上流が変わったとき」。

使い方:
  python3 tools/status.py record-check <資料のディレクトリ> [--strict]
      検査の記録(checks/)から、成果物の状態を checked にする。不合格のある成果物は draft にする
  python3 tools/status.py record-fix <資料のディレクトリ> <検査の記録> --row K01-14/F015 ... --note 直した内容
      検査セッションの指摘を直したことを届け出る。指した部分が記録の版から変わっていなければ拒む。検査セッションは起こし直さない
  python3 tools/status.py record-approval <資料のディレクトリ> <成果物>... --by user|pm [--on 日付]
      承認を記録する。成果物が checked でなければ拒む
  python3 tools/status.py invalidate <資料のディレクトリ> [--old <前の版のディレクトリ>] [--dry-run]
      検査した版から変わった項目を見つけ、合格が無効になった成果物とスライドを invalid にする
  python3 tools/status.py show <資料のディレクトリ> [--invalid]
      状態の記録を表にして出す

状態の記録は、この道具と tools/check.py --write だけが書く。人とセッションは、直接は書かない。
終了コード: 拒んだ場合と、不合格で draft にした成果物がある場合は1。引数の誤りは2。
"""
import argparse
import datetime
import functools
import subprocess
import sys
from pathlib import Path

import yaml

import check as C
import wording as W

HEADER = "# 状態の記録。機械の命令(tools/status.py、tools/check.py --write)だけが書く。直接は直さない。\n"

# 台帳の target の先頭の名前と、成果物のファイル。
NAMES = {
    "ブリーフ": C.BRIEF, "資料の表現規約": C.STYLE, "仮説の一覧": C.HYPS, "探索の計画": C.PLAN,
    "素材台帳": C.SOURCES, "画像の素材": C.SOURCES, "仕組みの定義": C.MODEL, "問いごとの答え": C.ANSWERS,
    "主張の骨子": C.CLAIMS, "章構成": C.CHAPTERS, "ストーリーライン": C.STORY, "見本のスライド": C.SAMPLE, "章の前提と到達点": C.STATES,
    "テストの場面": C.SCENARIOS, "立証の設計": C.PROOF, "表現の対応表": C.PATTERNS, "語彙表": C.TERMS,
}
# 下流の順。ある成果物「以降の全て」を挙げるのに使う。
ORDER = [C.BRIEF, C.STYLE, C.HYPS, C.PLAN, C.SOURCES, C.MODEL, C.TERMS, C.ANSWERS, C.CLAIMS, C.CHAPTERS,
         C.STORY, C.STATES, C.SCENARIOS, C.PROOF, C.PATTERNS]


def load_status(root):
    path = Path(root) / C.STATUS
    doc = {}
    if path.is_file():
        doc = C.load_yaml(path.read_text(encoding="utf-8")) or {}
        if not isinstance(doc, dict):
            raise SystemExit(f"{path} が読めない。最上位が項目の集まりでない")
    doc.setdefault("artifacts", {})
    doc.setdefault("slides", {})
    for key in ("artifacts", "slides"):
        if not isinstance(doc[key], dict):
            doc[key] = {}
    for key in ("wording", "fixed"):
        if not isinstance(doc.get(key), list):
            doc[key] = []
    return doc


def save_status(root, doc):
    out = {"artifacts": doc.get("artifacts") or {}, "slides": doc.get("slides") or {}}
    for key in ("wording", "fixed"):
        if doc.get(key):
            out[key] = doc[key]
    text = yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=1000)
    (Path(root) / C.STATUS).write_text(HEADER + text, encoding="utf-8")


def git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError:
        return None


def unchanged_between(root, a, b, name):
    """成果物が、2つの版の間で変わっていないか。確かめられなければ False。"""
    if a == b:
        return True
    if a is None or b is None:
        return False
    return _same_in_git(str(Path(root).resolve()), str(a), str(b), name)


@functools.lru_cache(maxsize=None)
def _same_in_git(root, a, b, name):
    """コミットした2つの版の比較。版の中身は変わらないため、1回の命令の中で同じ問い合わせを繰り返さない。"""
    out = git(root, "diff", "--quiet", a, b, "--", name)
    return out is not None and out.returncode == 0


def unchanged_since(root, commit, name):
    """成果物が、その版から今の作業の場所まで変わっていないか。確かめられなければ None。"""
    if commit is None:
        return None
    out = git(root, "diff", "--quiet", str(commit), "--", name)
    if out is None or out.returncode not in (0, 1):
        return None
    return out.returncode == 0


COMMIT_RE = C.re.compile(r"^commit:[ \t]*['\"]?([0-9a-fA-F]{7,40})['\"]?[ \t]*(?:#.*)?$", C.re.M)


def read_record(path):
    """検査の記録を読む。引用符のない版(commit)は、数字だけだと YAML が数として読むため、文面から文字列で取り直す。"""
    text = Path(path).read_text(encoding="utf-8")
    doc = C.load_yaml(text)
    m = COMMIT_RE.search(text)
    if isinstance(doc, dict) and m:
        doc["commit"] = m.group(1)
    return doc


def all_rounds(root):
    """作業と対象ごとの、全ての回の検査の記録。{(作業, 対象): [(回, ファイル名, 中身), ...]}。回の昇順。"""
    groups = {}
    base = Path(root) / "checks"
    for path in sorted(base.glob("*.yaml")) if base.is_dir() else []:
        m = C.re.fullmatch(r"(.+?)--(.+?)--(\d+)\.yaml", path.name)
        if not m:
            continue
        doc = read_record(path)
        if isinstance(doc, dict):
            groups.setdefault((m.group(1), m.group(2)), []).append((int(m.group(3)), f"checks/{path.name}", doc))
    return {k: sorted(v, key=lambda r: r[0]) for k, v in groups.items()}


def latest_records(root):
    """作業と対象ごとの、最後の回の検査の記録。(ファイル名, 中身) の一覧。"""
    return [(name, doc) for rounds in all_rounds(root).values() for _, name, doc in rounds[-1:]]


def newest_commit(root, commits):
    """記録の版のうち、ほかの全ての版を祖先に持つもの。決められなければ None。"""
    known = sorted({c for c in commits if c is not None})
    for c in known:
        ok = True
        for o in known:
            out = git(root, "merge-base", "--is-ancestor", o, c)
            if out is None or out.returncode != 0:
                ok = False
                break
        if ok:
            return c
    return None


def find_item(doc, item):
    """成果物の中で、検査の記録の item が指す部分の一覧。見つからなければ None。
    id がその値の項目、その名前の鍵の値、ドットでつないだ道(order.conclusion など)の順に探す。"""
    hits = []

    def walk(x):
        if isinstance(x, dict):
            if str(x.get("id")) == item or str(x.get("question")) == item:   # 問いごとの答えは question で指す
                hits.append(x)
            if item in x:
                hits.append({item: x[item]})
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(doc)
    if not hits and "." in item:
        cur, found = doc, True
        for part in item.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                found = False
                break
        if found:
            hits.append(cur)
    return hits or None


def wording_path(root, target, wording, start, newest):
    """start の版から newest の版まで、字句の直しの届け出だけでたどれるか。たどれれば、使った届け出の並び。"""
    cur, used = start, []
    for _ in range(len(wording) + 1):
        if unchanged_between(root, cur, newest, target):
            return used
        step = next((w for w in wording if w.get("target") == target and w not in used
                     and unchanged_between(root, cur, w.get("base"), target)), None)
        if step is None:
            return None
        used.append(step)
        cur = step.get("commit")
    return None


def apply_wording(text, replace):
    for pair in replace:
        text = text.replace(pair["old"], pair["new"])
    return text


def read_artifact(root, commit, target):
    """成果物の版の中身。ブリーフ(Markdown)は見出しごとの項目にする。得られなければ None。"""
    key = (str(root), str(commit), target)
    if key in _ARTIFACTS:
        return _ARTIFACTS[key]
    text = old_text(root, None, commit, target)
    if target.endswith(".md"):
        doc = brief_items_of(text) if text is not None else None
    else:
        doc = parse(text)
    if C.re.fullmatch(r"[0-9a-f]{7,40}", str(commit)):     # コミットIDの中身は変わらない。ブランチの名前は覚えない
        _ARTIFACTS[key] = doc
    return doc


_ARTIFACTS = {}     # read_artifact の結果。検査の行ごとに同じ版を読み直さないため。中身を書き換えない


SLIDE_ITEM_RE = C.re.compile(r"^((?:ch\d+|ap)-s\d+)(?![\w-])[#./ ]*(\w*)")


def item_parts(doc, item):
    """item が指す部分の並び。「A と B」の組はそれぞれ。どれかが見つからなければ None。
    「ch1-s2#主体」「ch5-s2.text」「ch4-s1 notes」のように、スライドのIDの後に書き足した item は、
    書き足しがスライドの項目の名前ならその項目、ほかはスライドの全体を指すとみなす。"""
    if doc is None:
        return None
    parts = [p.strip() for p in C.re.split(r" と |、|,", item) if p.strip()]
    found = [find_item(doc, p) for p in parts]
    if found and all(f is not None for f in found):
        return found
    m = SLIDE_ITEM_RE.match(item)
    hits = find_item(doc, m.group(1)) if m else None
    if not hits:
        return None
    field = m.group(2)
    return [[{field: h[field]} if isinstance(h, dict) and field in h else h for h in hits]]


def located_in(root, target, item, tree):
    """item が指す部分。成果物になく、語彙表の語のIDなら、語の項目と、この成果物でその語を説明するスライド(defined_in)。
    章の検査(K07-29)の指摘は、語のIDで書く。
    ストーリーラインでは、節の要点を引くスライドの要点と、節を指す行の中身を、章構成から読む。tree は、成果物の名前から、その版の中身を返す関数。"""
    found = item_parts(tree(target), item)
    if target == C.STORY:
        if found is None:      # 節を指す行(K04-22 など)。節の題と要点は章構成にある
            return item_parts(tree(C.CHAPTERS), item) if tree(target) is not None and tree(C.CHAPTERS) is not None else None
        return with_section_point(found, tree)
    if found is not None or not item.startswith("T-") or target == C.TERMS:
        return found
    term = find_item(tree(C.TERMS), item)
    if term is None or not isinstance(term[0], dict):
        return None
    return [term, find_item(tree(target), str(term[0].get("defined_in")))]


def with_section_point(found, tree):
    """節の要点を引くスライドには、引いた要点を添える。要点の本体は章構成にあり、スライドの項目だけでは直したことが分からない。"""
    if not any(isinstance(h, dict) and h.get("point_from") == "section" for hits in found for h in hits):
        return found
    points = {}
    for ch in C.dicts((tree(C.CHAPTERS) or {}).get("chapters")):
        for sec in C.dicts(ch.get("sections")):
            points[sec.get("id")] = (ch if sec.get("point_from") == "chapter" else sec).get("point")
    return [[{**h, "section_point": points.get(h.get("section"))} if isinstance(h, dict) and h.get("point_from") == "section" else h
             for h in hits] for hits in found]


def item_in(root, target, commit, item):
    return item_parts(read_artifact(root, commit, target), item) is not None


def carried_rows(root, target, groups, newest, wording=(), fixed=()):
    """成果物について、今の版(newest)に当てはまる検査の行を集める。docs/rework.md の「前の回の合格の引き継ぎ」。
    各作業の最後の回の行に加えて、検査セッションの記録では、前の回にあって最後の回が見ていない行も集める。
    行の版が newest と違うときは、成果物の全体か、行の item が指す部分が変わっていなければ、その行を引き継ぐ。
    item が消えた行は捨てる。前の回の行で引き継げないものは、最後の回が見直したものとして捨てる。
    最後の回の行で引き継げないものは、引き継げない行として返す。
    検査セッションの行は、記録の版から newest まで字句の直しの届け出(wording)だけでたどれれば、引き継ぐ。
    検査セッションの行は、直しの届け出(fixed)があり、指す部分が届け出の版から変わっていなければ、合格として引き継ぐ。
    戻り値は (当てはまる行, {記録: 引き継いだ行の数}, [(記録, 引き継げない行)], {記録: 捨てた前の回の行の数}, 使った届け出)。"""
    rows, carried, stale, dropped, trees, used = [], {}, [], {}, {}, []

    def tree(commit, name=target):
        if (commit, name) not in trees:
            trees[commit, name] = parse(old_text(root, None, commit, name))
        return trees[commit, name]

    def located(commit, item):
        """item が指す部分。「ch1-s1 と ch2-s1」のように組を指す item は、それぞれの部分の並び。"""
        return located_in(root, target, item, lambda name: tree(commit, name))

    def elsewhere(doc, item, commit):
        """複数の成果物を対象にする記録で、item がこの成果物になく、ほかの対象の成果物にある。"""
        others = [t for t in C.target_files(doc.get("target")) if t != target]
        return bool(others) and tree(commit) is not None and located(commit, item) is None and \
            any(item_in(root, t, commit, item) for t in others)

    def fix_for(name, key):
        """行についての直しの届け出のうち、指す部分が届け出の版から newest まで変わっていないもの。"""
        for f in fixed:
            if f.get("record") != name or f.get("target") != target or f.get("check") != key[0]:
                continue
            if (None if f.get("item") is None else str(f["item"])) != key[1]:
                continue
            if key[1] is None:
                if unchanged_between(root, f.get("commit"), newest, target):
                    return f
            elif located(f.get("commit"), key[1]) is not None and located(f.get("commit"), key[1]) == located(newest, key[1]):
                return f
        return None

    for rounds in groups:
        rounds = [r for r in rounds if target in C.target_files(r[2].get("target"))]
        if not rounds:
            continue
        machine = "model" not in rounds[-1][2]     # 機械の記録は、最後の回が全てを見ている
        seen = set()
        for i, (_, name, doc) in enumerate(reversed(rounds)):
            if i > 0 and machine:
                break
            c = doc.get("commit")
            whole = unchanged_between(root, c, newest, target)
            words = None if whole or "model" not in doc else wording_path(root, target, wording, c, newest)
            for row in C.dicts(doc.get("results")):
                item = row.get("item")
                key = (row.get("check"), None if item is None else str(item))
                if key in seen:
                    continue
                seen.add(key)
                if whole:
                    rows.append(row)
                    if i > 0:
                        carried[name] = carried.get(name, 0) + 1
                    continue
                fx = fix_for(name, key) if "model" in doc else None
                if fx is not None:
                    rows.append(dict(row, verdict="pass", fixed=fx.get("note")))   # 直しの届け出による
                    carried[name] = carried.get(name, 0) + 1
                    continue
                before = located(c, key[1]) if item is not None else None
                after = located(newest, key[1]) if before is not None else None
                if before is None and item is not None and elsewhere(doc, key[1], newest):
                    continue                    # 複数の成果物を対象にする記録で、ほかの成果物を指す行
                if before is not None and after == before:
                    rows.append(row)
                    carried[name] = carried.get(name, 0) + 1
                elif before is not None and after is None and tree(newest) is not None:
                    continue                    # 項目が消えた
                elif words is not None:
                    rows.append(row)            # 字句の直しだけ
                    carried[name] = carried.get(name, 0) + 1
                    used += [w for w in words if w not in used]
                elif i > 0:
                    dropped[name] = dropped.get(name, 0) + 1    # 前の回の行は、最後の回が見直したものとして捨てる
                else:
                    stale.append((name, row))
    return rows, carried, stale, dropped, used


def ledger_checks_for(name, production):
    """その成果物を対象にする、工程0から7の合否にする検査のうち、機械と検査セッションが判定するもの。"""
    out = []
    for cid, e in C.ledger().items():
        if "refers" in e or not C.applies(e, production) or e.get("level") == "warning" or max(C.stages_of(e)) > 7:
            continue
        head = e.get("target", "").split(":")[0].strip()
        target = NAMES.get(head)
        if head == "スライド仕様" and name.startswith(C.SLIDES):
            target = name
        if target == name and {"machine", "inspector"} & set(C.as_list(e.get("judge"))):
            out.append(cid)
    return out


OTHER = {"状態の記録": C.STATUS, "実行の記録": "runs/", "全ての成果物": "*", "Issue": "*", "スライド仕様": C.SLIDES,
         "型の見本": C.SAMPLES, "ビルドした実物": "build/", "仕上がった資料": "build/", "要約": "*", "約束の一覧": C.PROMISES,
         "章のブランチ": C.SLIDES, "描いた結果の画像": C.SLIDES, "描画上の診断": C.SLIDES, "章をビルドした実物": C.SLIDES, "要約、章のまとめ、節のまとめ": "*"}


def concerns(cid, name):
    """検査の行が、その成果物についてのものか。台帳の target から決める。決められない検査(文の機械の検査など)は、記録の全ての対象についてのものとする。"""
    head = C.ledger().get(cid, {}).get("target", "").split(":")[0].strip()
    owner = NAMES.get(head, OTHER.get(head))
    return owner is None or owner == name or (owner.endswith("/") and name.startswith(owner))


def carriers(deck, sid):
    """スライドの合格を持つ成果物。ストーリーライン、立証の設計、そのスライドの仕様のファイル。"""
    out = [C.STORY]
    if deck.exists(C.PROOF):
        out.append(C.PROOF)
    out += [name for name, s in deck.slide_specs(chapter=None) if s.get("id") == sid]
    return out


accepted_failures = C.accepted_failures
is_accepted = C.is_accepted


def record_check(root, only=None, strict=False):
    """検査の記録から、状態の記録を更新する。出した知らせの行の一覧を返す。"""
    root = Path(root)
    lines = []
    errors = [e for e in C.check_records(root) if e[0].startswith("checks/")]
    if errors:
        lines.append("検査の記録に書式の誤りがあるため、状態の記録を書かない。")
        lines += [f"  {f} {w}: {m}" for f, w, m in errors]
        record_check.failed = True
        return lines
    groups = list(all_rounds(root).values())
    records = [(name, doc) for rounds in groups for _, name, doc in rounds[-1:]]
    by = {}
    for name, doc in records:
        for target in C.target_files(doc.get("target")):
            if (root / target).is_file():       # 成果物のファイルだけを、状態の記録に載せる
                by.setdefault(target, []).append((name, doc))
    wanted = set(by)
    if only is not None:
        only = {o if o.startswith("checks/") else f"checks/{o}" for o in only}
        wanted = {t for t, recs in by.items() if any(n in only for n, _ in recs)}
    status = load_status(root)
    accepted = accepted_failures(root)
    way = C.Deck(root).production
    record_check.failed = False
    for target in sorted(wanted):
        recs = by[target]
        commits = [doc.get("commit") for _, doc in recs]
        newest = newest_commit(root, commits) or max(recs, key=lambda r: (root / r[0]).stat().st_mtime)[1].get("commit")
        rows, carried, stale_rows, dropped, used = carried_rows(root, target, groups, newest, status["wording"], status["fixed"])
        stale_rows = [(n, r) for n, r in stale_rows if concerns(r.get("check"), target)]
        fails = [row for row in rows
                 if row.get("verdict") == "fail" and not C.is_warning(row.get("check")) and concerns(row.get("check"), target)]
        failing = sorted({row["check"] for row in fails if not is_accepted(accepted, row, target)})
        taken = sorted({row["check"] for row in fails if is_accepted(accepted, row, target)})
        if taken:
            lines.append(f"{target}: 受け入れた不合格として扱う({'、'.join(taken)})。資料の表現規約の accepted による")
        done = {row.get("check") for row in rows}
        open_ = [c for c in ledger_checks_for(target, way) if c not in done]
        waiting = [c for c in open_ if not (C.is_machine(C.ledger()[c]) and c not in C.CHECKS)]
        entry = dict(status["artifacts"].get(target) or {})
        was = entry.get("state")
        new = {"commit": newest, "rounds": max(int(doc.get("round") or 1) for _, doc in recs),
               "checks": sorted(n for n, _ in recs)}
        if carried and not stale_rows:
            new["carried_over"] = [{"record": n, "rows": k} for n, k in sorted(carried.items())]
        if not failing and not done & set(ledger_checks_for(target, way)):
            lines.append(f"{target}: 状態を変えない。この成果物を対象にする、工程0から7の検査の記録がない")
            continue
        stale = sorted(set(C.as_list(entry.get("checks"))) & set(new["checks"])) if was == "invalid" else []
        if stale and not failing:
            lines.append(f"{target}: invalid のまま。無効になる前の検査の記録が残っている({'、'.join(stale)})。検査し直す")
            record_check.failed = True
            continue
        shown = [f"{n} {r.get('check')}{'/' + str(r['item']) if r.get('item') is not None else ''}" for n, r in stale_rows[:8]]
        more = f" ほか{len(stale_rows) - 8}行" if len(stale_rows) > 8 else ""
        stale_text = (f"版 {newest or 'なし'} に引き継げない検査の行がある({'、'.join(shown)}{more})。"
                      f"記録の版({'、'.join(sorted(set(map(str, commits))))})から、成果物の全体か、行の item が指す部分が変わった。機械の検査は回し直し、検査セッションの行は直しの届け出(record-fix)で挙げる")
        if failing:
            new = {"state": "draft", **new}
            lines.append(f"{target}: draft。不合格の検査がある({'、'.join(failing)})")
            if stale_rows:
                lines.append(f"  ほかに、{stale_text}")
            record_check.failed = True
        elif stale_rows:
            new = {"state": "draft", **new}
            lines.append(f"{target}: draft。{stale_text}")
            record_check.failed = True
        elif strict and waiting:
            new = {"state": "draft", **new}
            lines.append(f"{target}: draft。検査の記録にない検査がある({'、'.join(waiting)})")
            record_check.failed = True
        elif was == "approved" and unchanged_between(root, entry.get("commit"), newest, target):
            new = {"state": "approved", **new, "commit": entry.get("commit"),
                   "approved_by": entry.get("approved_by"), "approved_on": entry.get("approved_on")}
            lines.append(f"{target}: approved のまま。承認した版が検査に通っている")
        else:
            new = {"state": "checked", **new}
            lines.append(f"{target}: checked(版 {newest or 'なし'}、{new['rounds']}回目)")
        if dropped and not stale_rows:
            lines.append(f"  前の回の行のうち、項目が変わったため引き継がなかったもの: {'、'.join(f'{n} {k}行' for n, k in sorted(dropped.items()))}")
        if carried and not stale_rows:
            lines.append(f"  前の版の記録から、変わっていない項目の行を引き継いだ({'、'.join(f'{n} {k}行' for n, k in sorted(carried.items()))})")
            if used:
                pairs = "、".join(f"{p['old']}→{p['new']}" for w in used for p in w.get("replace", []))
                lines.append(f"  うち、字句の直しの届け出({pairs})で変わった部分の、検査セッションの行を含む")
        if open_ and not failing:
            lines.append(f"  検査の記録にない、合否にする検査: {'、'.join(open_)}")
        status["artifacts"][target] = new
    deck = C.Deck(root)
    for sid in list(status["slides"]):
        states = [(status["artifacts"].get(n) or {}).get("state") for n in carriers(deck, sid)]
        if states and all(s in ("checked", "approved") for s in states):
            del status["slides"][sid]
            lines.append(f"スライド {sid}: 無効を解いた。ストーリーライン、立証の設計、スライド仕様が検査に通っている")
    save_status(root, status)
    return lines


def record_wording(root, targets, base, replace):
    """字句の直しを届け出る。base の版の文面に置き換えを当てると、今の版(HEAD)の文面と一致するときだけ記録する。
    docs/rework.md の「字句だけの直し」。成果物はいくつでも指定できる。成果物ごとに、直す前の版にある語の置き換えだけを当てる。
    どれか1つでも通らなければ、どれも記録しない。"""
    root = Path(root)
    if isinstance(targets, str):
        targets = [targets]
    pairs = []
    for item in replace:
        old, sep, new = item.partition("=")
        if not sep or not old or old == new:
            return [f"--replace {item} が「前の語=後の語」の形でない"], False
        pairs.append({"old": old, "new": new})
    head = git(root, "rev-parse", "--short", "HEAD")
    if head is None or head.returncode != 0:
        return ["Gitの版が得られない"], False
    head = head.stdout.strip()
    problems, entries, seen = [], [], set()
    for target in dict.fromkeys(targets):
        if git(root, "status", "--porcelain", "--", target).stdout.strip():
            problems.append(f"{target}: コミットしていない変更がある。コミットしてから届け出る")
            continue
        before, after = old_text(root, None, base, target), old_text(root, None, head, target)
        if before is None or after is None:
            problems.append(f"{target}: 版 {base} か {head} の文面が得られない")
            continue
        if before == after:
            problems.append(f"{target}: 版 {base} から変わっていない。届け出は要らない")
            continue
        used = [p for p in pairs if p["old"] in before]
        seen.update(p["old"] for p in used)
        if not used:
            problems.append(f"{target}: 版 {base} に、置き換える前の語がどれもない")
            continue
        # 出典の写しなどを残す tools/wording.py の当て方と、全てに当てる当て方の、どちらかで説明できればよい
        if after not in (apply_wording(before, used), W.apply(target, before, used)[0]):
            problems.append(f"{target}: 版 {base} の文面に置き換えを当てても、版 {head} の文面にならない。置き換え以外の変更がある")
            continue
        entries.append({"target": target, "base": base, "commit": head, "replace": used})
    missing = [p["old"] for p in pairs if p["old"] not in seen]
    if missing and not problems:
        problems.append(f"版 {base} のどの成果物にも「{'」「'.join(missing)}」がない")
    if problems:
        return problems + ["どの成果物も記録していない"], False
    status = load_status(root)
    status["wording"].extend(entries)
    save_status(root, status)
    lines = []
    for e in entries:
        shown = "、".join(f"{p['old']}→{p['new']}" for p in e["replace"])
        lines.append(f"{e['target']}: 字句の直しを記録した(版 {base}→{head}、{shown})")
    return lines + ["機械の検査は回し直す"], True


def record_fix(root, record, rows, note):
    """検査セッションの指摘を直したことを届け出る。docs/rework.md の「直しの届け出」。
    指した行が記録にあり、行の item が指す部分(item のない行は成果物の全体)が、記録の版から今の版(HEAD)までに変わったときだけ記録する。
    どれか1つでも通らなければ、どれも記録しない。"""
    root = Path(root)
    if not note or not note.strip():
        return ["--note に、直した内容を書く"], False
    record = record if record.startswith("checks/") else f"checks/{record}"
    path = root / record
    if not path.is_file():
        return [f"{record} がない"], False
    doc = read_record(path) or {}
    if "model" not in doc:
        return [f"{record} は機械の検査の記録である。機械の検査は回し直す"], False
    targets = [t for t in C.target_files(doc.get("target")) if (root / t).is_file()]
    if not targets:
        return [f"{record} の対象の成果物がない({doc.get('target')})"], False
    base = doc.get("commit")
    head = git(root, "rev-parse", "--short", "HEAD")
    if head is None or head.returncode != 0:
        return ["Gitの版が得られない"], False
    head = head.stdout.strip()
    dirty = [t for t in targets if git(root, "status", "--porcelain", "--", t).stdout.strip()]
    if dirty:
        return [f"{'、'.join(dirty)}: コミットしていない変更がある。コミットしてから届け出る"], False
    trees = {t: (read_artifact(root, base, t), read_artifact(root, head, t)) for t in targets}
    unread = [t for t, (b, a) in trees.items() if b is None or a is None]
    if unread:
        return [f"{'、'.join(unread)}: 版 {base} か {head} の文面が得られない"], False
    def located(commit, target, item):
        return located_in(root, target, item, lambda name: read_artifact(root, commit, name))

    have = {(r.get("check"), None if r.get("item") is None else str(r["item"])) for r in C.dicts(doc.get("results"))}
    problems, entries = [], []
    for spec in dict.fromkeys(rows):
        cid, sep, item = spec.partition("/")
        key = (cid, item if sep else None)
        if key not in have:
            problems.append(f"{spec}: {record} にこの行がない")
            continue
        if key[1] is None:
            changed = any(not unchanged_between(root, base, head, t) for t in targets)
            hit = targets
        else:
            hit = [t for t in targets if located(head, t, key[1]) is not None]
            if not hit:
                problems.append(f"{spec}: 版 {head} に、行の指す部分がない。消した項目は届け出なくてよい")
                continue
            changed = any(located(base, t, key[1]) != located(head, t, key[1]) for t in hit)
        if not changed:
            problems.append(f"{spec}: 版 {base} から、行の指す部分が変わっていない。直していない")
            continue
        entries += [{"record": record, "target": t, "check": cid, "item": key[1], "base": base, "commit": head,
                     "note": note.strip()} for t in hit]
    if problems:
        return problems + ["どの行も記録していない"], False
    status = load_status(root)
    status["fixed"].extend(entries)
    save_status(root, status)
    shown = "、".join(dict.fromkeys(f"{e['check']}{'/' + e['item'] if e['item'] else ''}" for e in entries))
    target = "、".join(dict.fromkeys(e["target"] for e in entries))
    return [f"{target}: 直しを記録した(版 {base}→{head}、{shown})。検査セッションは起こし直さない。機械の検査は回し直す"], True


def record_approval(root, artifacts, by, on):
    root = Path(root)
    status = load_status(root)
    problems = []
    for name in artifacts:
        entry = status["artifacts"].get(name)
        if not entry:
            problems.append(f"{name}: 状態の記録にない。検査の記録から checked にしてから承認を記録する")
        elif entry.get("state") != "checked":
            problems.append(f"{name}: 状態が {entry.get('state')} で、checked でない")
        elif unchanged_since(root, entry.get("commit"), name) is False:
            problems.append(f"{name}: 検査した版({entry.get('commit')})の後に内容が変わっている。検査し直す")
    if problems:
        return problems, False
    lines = []
    for name in artifacts:
        entry = status["artifacts"][name]
        entry.update({"state": "approved", "approved_by": by, "approved_on": on})
        lines.append(f"{name}: approved(版 {entry.get('commit')}、{by}、{on})")
    save_status(root, status)
    return lines, True


# ---------------------------------------------------------------- 上流が変わったとき

def old_text(root, old_dir, commit, name):
    """前の版の成果物の文面。得られなければ None。"""
    if old_dir is not None:
        path = Path(old_dir) / name
        return path.read_text(encoding="utf-8") if path.is_file() else None
    return _text_in_git(str(Path(root).resolve()), str(commit), name) if commit is not None else None


@functools.lru_cache(maxsize=None)
def _text_in_git(root, commit, name):
    """コミットした版の文面。得られなければ None。"""
    top = git(root, "rev-parse", "--show-prefix")
    if top is None or top.returncode != 0:
        return None
    out = git(root, "show", f"{commit}:{top.stdout.strip()}{name}")
    return out.stdout if out is not None and out.returncode == 0 else None


def parse(text):
    try:
        return C.load_yaml(text) if text is not None else None
    except yaml.YAMLError:
        return None


def by_key(items, key="id"):
    return {i.get(key): i for i in C.dicts(items) if i.get(key) is not None}


def changed_items(old, new, key="id", fields=None):
    """前の版と今の版で、中身が違う件、足した件、消した件のID。fields を指定すると、その項目だけを比べる。"""
    a, b = by_key(old, key), by_key(new, key)
    out = []
    for k in list(dict.fromkeys(list(a) + list(b))):
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            out.append(k)
        elif fields is None and x != y:
            out.append(k)
        elif fields is not None and any(x.get(f) != y.get(f) for f in fields):
            out.append(k)
    return out


def brief_items_of(text):
    items, cur = {}, None
    for line in (text or "").split("\n"):
        if line.startswith("## "):
            cur = line[3:].strip()
            items[cur] = []
        elif cur is not None and line.strip():
            items[cur].append(line.strip())
    return items


def invalidate(root, old_dir=None, dry_run=False):
    """変わった項目から、合格が無効になった成果物とスライドを導く。docs/rework.md の「直す成果物と、無効になる範囲」の表のうち、機械で導けるもの。"""
    root = Path(root)
    status = load_status(root)
    deck = C.Deck(root)
    arts, slides, notes = {}, {}, []

    def art(name, reason):
        arts.setdefault(name, reason)

    def slide(sid, reason):
        if sid in deck.story_by_id:
            slides.setdefault(sid, reason)
            for name in spec_file.get(sid, []):
                art(name, f"スライド {sid}: {reason}")

    def after(name, reason):
        for n in ORDER[ORDER.index(name) + 1:]:
            art(n, reason)
        for n in list(deck.load_dir(C.SLIDES)) + list(deck.load_dir(C.SAMPLES)):
            art(n, reason)
        for sid in deck.story_by_id:
            slides.setdefault(sid, reason)

    spec_file = {}
    for name, s in deck.slide_specs(chapter=None):
        spec_file.setdefault(s.get("id"), []).append(name)
    files = list(ORDER) + list(deck.load_dir(C.SLIDES)) + list(deck.load_dir(C.SAMPLES))
    if (root / C.PATTERN_DEFS_FILE).is_file():
        files.append(C.PATTERN_DEFS_FILE)
    changed = {}
    for name in files:
        entry = status["artifacts"].get(name) or {}
        before = old_text(root, old_dir, entry.get("commit"), name)
        now = (root / name).read_text(encoding="utf-8") if (root / name).is_file() else None
        if before is None or now is None or before == now:
            continue
        changed[name] = (before, now)
        if entry.get("state") in ("checked", "approved"):
            art(name, "承認の後に内容が変わった" if entry["state"] == "approved" else "検査の後に内容が変わった")

    chapter_order = [c.get("id") for c in deck.chapters]

    def slides_from(chapter_ids, reason):
        if not chapter_ids:
            return
        first = min((chapter_order.index(c) for c in chapter_ids if c in chapter_order), default=None)
        if first is None:
            return
        later = set(chapter_order[first:])
        for s in deck.story:
            if s.get("chapter") in later:
                slide(s.get("id"), reason)

    for name, (before, now) in changed.items():
        old, new = parse(before), parse(now)
        if name == C.BRIEF:
            a, b = brief_items_of(before), brief_items_of(now)
            diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
            core = [k for k in diff if k in ("主な読み手", "目的", "答えるべき問い")]
            if core:
                after(C.STYLE, f"ブリーフの{'、'.join(core)}が変わった")
            if "外に出せない情報" in diff:
                art(C.SOURCES, "ブリーフの「外に出せない情報」が変わった。全ての画像の写り込みの検査をやり直す")
            rest = [k for k in diff if k not in core and k != "外に出せない情報"]
            if rest:
                notes.append(f"ブリーフの{'、'.join(rest)}が変わった。影響を受ける成果物は、設計セッションが挙げる")
        elif name == C.STYLE:
            notes.append("資料の表現規約が変わった。全ての成果物に、機械的な検査を再実行する")
        elif name == C.HYPS:
            art(C.SOURCES, "仮説の一覧が変わった。全ての事実の stance を見直す")
            art(C.CLAIMS, "仮説の一覧が変わった。仮説の比較を見直す")
        elif name == C.PLAN:
            for q in changed_items(old, new, fields=("question", "parent", "axis")):
                hit = ({q} | deck.descendants(q)) & set(deck.answers)
                if hit:
                    art(C.ANSWERS, f"問い {q} が変わった")
        elif name == C.SOURCES:
            ids = changed_items(old, new, fields=("statement", "value", "unit", "qualifiers", "file", "regions", "masked", "superseded_by"))
            for f in ids:
                why = f"{f} の値、記述、限定が変わった"
                if any(f in C.as_list(a.get("evidence")) for a in deck.answers.values()):
                    art(C.ANSWERS, why)
                if any(f in C.as_list(c.get("evidence")) for c in deck.claims.values()):
                    art(C.CLAIMS, why)
                for s in deck.story:
                    if f in C.as_list(s.get("evidence")):
                        art(C.STORY, why)
                        slide(s.get("id"), why)
                for sid, p in deck.proof.items():
                    if f in C.as_list(p.get("facts")):
                        art(C.PROOF, why)
                        slide(sid, why)
                for fname, s in deck.slide_specs(chapter=None):
                    if f in C.as_list(s.get("sources")) or s.get("body", {}).get("asset") == f:
                        slide(s.get("id"), why)
                if any(f in C.as_list(e.get("evidence")) for k in ("elements", "relations", "scenarios")
                       for e in deck.model_ids(k).values()):
                    art(C.MODEL, why)
        elif name == C.MODEL:
            ids = set()
            for key in ("elements", "relations", "scenarios"):
                ids |= set(changed_items((old or {}).get(key), (new or {}).get(key)))
            for sid, p in deck.proof.items():
                els, rels, scs = C.view_parts(deck, p.get("view"))
                hit = sorted(ids & (els | rels | scs))
                if hit:
                    art(C.PROOF, f"仕組みの定義の {'、'.join(hit)} が変わった")
                    slide(sid, f"仕組みの定義の {'、'.join(hit)} が変わった")
        elif name == C.ANSWERS:
            for q in changed_items(old, new, key="question", fields=("answer",)):
                why = f"問い {q} の答えが変わった"
                if any(q in C.as_list(a.get("from")) for a in deck.answers.values()):
                    art(C.ANSWERS, why + "。親の問いの答えを見直す")
                if any(c.get("question") == q for c in deck.claims.values()):
                    art(C.CLAIMS, why)
                if any(q in C.as_list(s.get("from")) for _, s in deck.sections.values()):
                    art(C.CHAPTERS, why)
                for s in deck.story:
                    if q in C.as_list(s.get("from")):
                        art(C.STORY, why)
                        slide(s.get("id"), why)
        elif name == C.CLAIMS:
            old, new = old or {}, new or {}
            if old.get("answer") != new.get("answer"):
                after(C.CLAIMS, "主張の骨子の結論(answer)が変わった")
            ids = changed_items(old.get("claims"), new.get("claims"), fields=("statement",))
            hit = [ch.get("id") for ch in deck.chapters if set(ids) & set(C.as_list(ch.get("claims")))]
            if hit:
                art(C.CHAPTERS, f"主張 {'、'.join(map(str, ids))} の文言が変わった")
                for s in deck.story:
                    if s.get("chapter") in hit:
                        art(C.STORY, f"主張 {'、'.join(map(str, ids))} の文言が変わった")
                        slide(s.get("id"), f"主張 {'、'.join(map(str, ids))} の文言が変わった")
            if old.get("summary") != new.get("summary"):
                notes.append("要約の文(summary)が変わった。要約のスライドを作り直し、ユーザーの承認を取り直す")
        elif name == C.CHAPTERS:
            old, new = old or {}, new or {}
            ids = changed_items(old.get("chapters"), new.get("chapters"))
            if [c.get("id") for c in C.dicts(old.get("chapters"))] != [c.get("id") for c in C.dicts(new.get("chapters"))]:
                ids = chapter_order
            if ids:
                why = f"章構成の {'、'.join(map(str, ids))} が変わった"
                art(C.STORY, why)
                art(C.STATES, why)
                slides_from(ids, why)
        elif name == C.STORY:
            fields = ("title", "point", "point_from", "role", "qualifiers", "provenance", "chapter", "section")
            ids = changed_items(old, new, fields=fields)
            a = [s.get("id") for s in C.dicts(old)]
            b = [s.get("id") for s in C.dicts(new)]
            kept = [i for i in a if i in b]
            if kept != [i for i in b if i in a]:
                notes.append("スライドの順序が変わった。章の前提と到達点と、そのスライドへの言及を持つスライドを見直す")
            for sid in ids:
                why = f"ストーリーラインの {sid} が変わった"
                art(C.PROOF, why)
                art(C.STATES, why)
                slide(sid, why)
                for fname, s in deck.slide_specs(chapter=None):
                    if any("{" + str(sid) + "}" in x for x in C.strings_in(s)):
                        slide(s.get("id"), f"言及する {sid} が変わった")
        elif name == C.STATES:
            ids = changed_items(old, new, key="chapter")
            slides_from(ids, f"章の前提と到達点の {'、'.join(map(str, ids))} が変わった")
        elif name == C.SCENARIOS:
            notes.append("テストの場面が変わった。その場面の実行の結果は使えない")
        elif name == C.PROOF:
            for sid in changed_items(old, new):
                slide(sid, f"立証の設計の {sid} が変わった")
                art(C.PATTERNS, f"立証の設計の {sid} が変わった。表現の対応表の集計を見直す")
        elif name in (C.PATTERNS, C.PATTERN_DEFS_FILE):
            if name == C.PATTERNS:
                a = {(t.get("relation"), t.get("size"), t.get("base")): t.get("pattern") for t in C.dicts(old)}
                b = {(t.get("relation"), t.get("size"), t.get("base")): t.get("pattern") for t in C.dicts(new)}
                types = {p for k in set(a) | set(b) if a.get(k) != b.get(k) for p in (a.get(k), b.get(k)) if p}
                why = "表現の対応表の型の割り当てが変わった"
            else:
                types = set(changed_items(old, new))
                why = "型の定義が変わった"
            for fname, s in deck.slide_specs(chapter=None):
                if s.get("body", {}).get("type") in types:
                    slide(s.get("id"), f"{why}({s['body']['type']})")
            for fname, specs in deck.load_dir(C.SAMPLES).items():
                if any(s.get("body", {}).get("type") in types for s in specs):
                    art(fname, why)
        elif name == C.TERMS:
            a = {t.get("id"): t.get("term") for t in C.dicts((old or {}).get("terms"))}
            b = {t.get("id"): t.get("term") for t in C.dicts((new or {}).get("terms"))}
            words = [w for i, w in a.items() if b.get(i) != w and isinstance(w, str)]
            for fname, s in deck.slide_specs(chapter=None):
                hit = [w for w in words if any(w in x for x in C.strings_in(s))]
                if hit:
                    slide(s.get("id"), f"語彙表の語「{'」「'.join(hit)}」が変わった")
        elif name.startswith(C.SLIDES):
            for sid in changed_items(old, new):
                slides.setdefault(sid, "スライド仕様の中身が変わった")

    lines = []
    for name, reason in arts.items():
        entry = status["artifacts"].get(name)
        if entry and entry.get("state") in ("checked", "approved"):
            lines.append(f"{name}: invalid。{reason}")
            entry["state"], entry["reason"] = "invalid", reason
    tracked = set(status["artifacts"])
    for sid, reason in slides.items():
        if tracked & set(carriers(deck, sid)):
            lines.append(f"スライド {sid}: invalid。{reason}")
            status["slides"][sid] = {"state": "invalid", "reason": reason}
    lines += [f"知らせ: {n}" for n in notes]
    if not changed:
        lines.append("検査した版から変わった成果物はない。" if old_dir is None else "前の版から変わった成果物はない。")
    if not dry_run:
        save_status(root, status)
    return lines


def show(root, only_invalid=False):
    status = load_status(root)
    lines = ["| 成果物 | 状態 | 版 | 回 | 承認 | 理由 |", "|---|---|---|---|---|---|"]
    for name, e in status["artifacts"].items():
        if only_invalid and e.get("state") != "invalid":
            continue
        who = f"{e.get('approved_by')} {e.get('approved_on')}" if e.get("state") == "approved" else ""
        lines.append(f"| {name} | {e.get('state')} | {e.get('commit')} | {e.get('rounds', '')} | {who} | {e.get('reason', '')} |")
    if status["slides"]:
        lines += ["", "| スライド | 状態 | 理由 |", "|---|---|---|"]
        lines += [f"| {sid} | {e.get('state')} | {e.get('reason', '')} |" for sid, e in status["slides"].items()]
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description="状態の記録(status.yaml)を書く機械の命令。")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("record-check", help="検査の記録から、成果物の状態を checked にする")
    p.add_argument("deck")
    p.add_argument("--strict", action="store_true", help="検査の記録にない検査(実装していない機械の検査を除く)があれば、checked にしない")
    p = sub.add_parser("record-wording", help="字句だけの直しを届け出る。検査セッションの行を、直した後の版に引き継げるようにする")
    p.add_argument("deck")
    p.add_argument("artifacts", nargs="+", help="成果物のファイル名(資料のディレクトリからの相対)。いくつでも")
    p.add_argument("--base", required=True, help="直す前の版(検査の記録の commit)")
    p.add_argument("--replace", action="append", required=True, metavar="前の語=後の語", help="置き換え。いくつでも")
    p = sub.add_parser("record-fix", help="検査セッションの指摘を直したことを届け出る。検査セッションを起こし直さずに、行を合格として引き継ぐ")
    p.add_argument("deck")
    p.add_argument("record", help="指摘のある検査の記録(checks/ のファイル名)")
    p.add_argument("--row", action="append", required=True, metavar="検査のID[/item]", help="直した行。いくつでも")
    p.add_argument("--note", required=True, help="直した内容")
    p = sub.add_parser("record-approval", help="承認を記録する")
    p.add_argument("deck")
    p.add_argument("artifacts", nargs="+", help="成果物のファイル名(資料のディレクトリからの相対)")
    p.add_argument("--by", required=True, choices=["user", "pm"], help="承認した者")
    p.add_argument("--on", help="承認した日(YYYY-MM-DD)。省くと今日")
    p = sub.add_parser("invalidate", help="合格が無効になった成果物とスライドを invalid にする")
    p.add_argument("deck")
    p.add_argument("--old", help="前の版を置いたディレクトリ。省くと、状態の記録の版をGitから取り出す")
    p.add_argument("--dry-run", action="store_true", help="挙げるだけで、状態の記録を書かない")
    p = sub.add_parser("show", help="状態の記録を出す")
    p.add_argument("deck")
    p.add_argument("--invalid", action="store_true", help="無効のものだけを出す")
    args = ap.parse_args(argv)
    if not Path(args.deck).is_dir():
        ap.error(f"{args.deck} はディレクトリでない")

    if args.command == "record-check":
        lines = record_check(args.deck, strict=args.strict)
        print("\n".join(lines) if lines else "検査の記録がない。")
        return 1 if record_check.failed else 0
    if args.command == "record-wording":
        lines, ok = record_wording(args.deck, args.artifacts, args.base, args.replace)
        print("\n".join(lines))
        return 0 if ok else 1
    if args.command == "record-fix":
        lines, ok = record_fix(args.deck, args.record, args.row, args.note)
        print("\n".join(lines))
        return 0 if ok else 1
    if args.command == "record-approval":
        on = args.on or datetime.date.today().isoformat()
        try:
            datetime.date.fromisoformat(on)
        except ValueError:
            ap.error(f"--on {on} が日付(YYYY-MM-DD)でない")
        lines, ok = record_approval(args.deck, args.artifacts, args.by, on)
        print("\n".join(lines))
        if not ok:
            print("承認を記録しなかった。", file=sys.stderr)
        return 0 if ok else 1
    if args.command == "invalidate":
        print("\n".join(invalidate(args.deck, args.old, args.dry_run)))
        return 0
    print("\n".join(show(args.deck, args.invalid)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
