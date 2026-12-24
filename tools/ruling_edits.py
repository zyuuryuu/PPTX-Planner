#!/usr/bin/env python3
"""章の裁定が文をそのまま決めた直しを、執筆を起こさずに、スライド仕様に当てる。決まりは docs/stages/07-slide-spec.md の「裁定の直しを機械で当てる」。

使い方:
  python3 tools/ruling_edits.py <資料のディレクトリ> --chapter ch1 --apply    裁定の直後、上流の直しの前に行う
  python3 tools/ruling_edits.py <資料のディレクトリ> --chapter ch1 --finish   上流の直しを終えた後に行う(なくても行う)

--apply
  裁定(work/answers/rule-on-chapter-<章>.md)の「機械で当てる」の指示を 07-slides/<章>.yaml に当てる。
  当てる先が一意に決まらない指示は当てない。同じスライドの同じ指摘(for)の指示は、1つでも当たらなければ、まとめて当てない。
  当てなかった指示は、理由を付けて、--finish で執筆に回す。
  直したスライドが型の見本(06-samples/)なら、見本にも同じ指示を当てる。見本は、書かれた通りにスライドへ写す決まりのため。
--finish
  1. 上流から写す項目(題、要点、限定など)を、今の 04-storyline.yaml に合わせる。
  2. 裁定の後に直された見本を、同じIDのスライドに写し直す。
  3. 章を描いて検査し、執筆に残る直しを work/chapter-draft/<章>/check.txt に書く。残らなければ、執筆は要らない。
     根拠より広い言い切りの疑い(KX-34)は、執筆に回さずに出す。章の受け入れの作業票にも載る。

終了コード: --finish で執筆に残る直しがあれば 1、引数か書式の誤りは 2。
"""
import argparse
import copy
import hashlib
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chapter_brief  # noqa: E402
import chapter_check  # noqa: E402
import check as C  # noqa: E402
import rework_packet as R  # noqa: E402
import status as S  # noqa: E402

COPIED = ("title", "point", "point_from", "role", "qualifiers", "not_copied", "provenance")   # ストーリーラインから写す項目
SAMPLED = ("body", "text", "notes", "sources", "verbatim")                                    # 見本から写す項目
EDITABLE = re.compile(r"(text|notes|sources|verbatim|body\.data|body\.highlight)(?=$|[.\[])")
STEP = re.compile(r"\.?([^.\[\]]+)|\[(\d+)\]")
KEYS = {"slide", "for", "at", "old", "new", "set", "remove"}


def path_steps(at):
    return [int(m.group(2)) if m.group(2) else m.group(1) for m in STEP.finditer(str(at or ""))]


def section(text, title):
    """番号の付いた見出し「## 1. <title>」の節の中身。"""
    m = re.search(rf"(?ms)^## \d+\. {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text)
    return m.group(1) if m else ""


def table_rows(text):
    rows = [line for line in text.split("\n") if line.startswith("|")]
    return [r for r in rows if not re.match(r"\|\s*(スライド|直す先|-+)\s*\|", r)]


def edits_of(text):
    """「機械で当てる」の指示の一覧。書式の誤りは ValueError。"""
    m = re.search(r"(?ms)^```yaml\n(.*?)^```", section(text, "機械で当てる"))
    if not m:
        return []
    try:
        rows = C.load_yaml(m.group(1)) or []
    except yaml.YAMLError as err:
        raise ValueError(f"「機械で当てる」が YAML として読めない({C.short(err, 200)})") from err
    if not isinstance(rows, list) or not all(isinstance(e, dict) for e in rows):
        raise ValueError("「機械で当てる」は、指示の並びで書く")
    return rows


def steps(at, slide):
    """位置の文字列を、鍵と番号の並びにする。検査が出す body.items[0] の形も、body.data.items[0] と読む。"""
    at = str(at or "")
    body = slide.get("body") if isinstance(slide.get("body"), dict) else {}
    m = re.match(r"body\.([^.\[]+)", at)
    if m and m.group(1) not in body and isinstance(body.get("data"), dict) and m.group(1) in body["data"]:
        at = "body.data." + at[len("body."):]
    if not EDITABLE.match(at):
        raise ValueError(f"{at or '位置なし'} は、ここでは直せない")
    if STEP.sub("", at):
        raise ValueError(f"{at} を位置として読めない")
    return path_steps(at)


def edit_one(slide, e):
    """1件の指示を slide に当てる。当てられなければ ValueError。"""
    unknown = sorted(set(map(str, e)) - KEYS)
    if unknown:
        raise ValueError(f"知らない項目 {'、'.join(unknown)} がある")
    if ("set" in e) + ("old" in e) + bool(e.get("remove")) != 1 or ("old" in e) != ("new" in e):
        raise ValueError("old と new の組、set、remove のうち、1つだけを書く")
    path = steps(e.get("at"), slide)
    parent = slide
    for x in path[:-1]:
        if not (isinstance(parent, list) and isinstance(x, int) and x < len(parent)) and not (isinstance(parent, dict) and x in parent):
            raise ValueError(f"{e['at']} がない")
        parent = parent[x]
    last = path[-1]
    there = last in parent if isinstance(parent, dict) else isinstance(parent, list) and isinstance(last, int) and last < len(parent)
    if not there and not ("set" in e and isinstance(parent, dict) and isinstance(last, str)):
        raise ValueError(f"{e['at']} がない")
    if e.get("remove"):
        del parent[last]
        return
    if "set" in e:
        if there and type(parent[last]) is not type(e["set"]):
            raise ValueError(f"{e['at']} の形(文、並び、項目の組)が、今と違う")
        new = e["set"]
    else:
        old, now = str(e["old"]), parent[last]
        if not isinstance(now, str):
            raise ValueError(f"{e['at']} は1つの文字列でない")
        if not old or now.count(old) != 1:
            raise ValueError(f"「{C.short(old, 60)}」が {e['at']} に {now.count(old) if old else 0}か所ある(1か所でないと当てられない)")
        new = now.replace(old, str(e["new"]))
        if not new.strip():
            raise ValueError(f"{e['at']} が空になる。消すなら remove を使う")
    if there and new == parent[last]:
        raise ValueError(f"{e['at']} は、すでにその中身である")
    parent[last] = copy.deepcopy(new)


def edit_slide(slide, rows):
    """スライド1枚の指示を当てる。(直した後のスライド, 当てた数, [(指示, 理由)]) を返す。"""
    groups = {}
    for e in rows:
        groups.setdefault(tuple(map(str, C.as_list(e.get("for")))), []).append(e)
    bad = {}

    def attempt():
        """当てられる組だけを、書かれた順に当てる。並びの番号がずれないよう、消す指示は最後に後ろから当てる。"""
        after = copy.deepcopy(slide)
        good = [(k, e) for k, es in groups.items() if k not in bad for e in es]
        gone = sorted((x for x in good if x[1].get("remove")),
                      key=lambda x: [n if isinstance(n, int) else -1 for n in path_steps(x[1].get("at"))], reverse=True)
        for k, e in [x for x in good if not x[1].get("remove")] + gone:
            try:
                edit_one(after, e)
            except ValueError as err:
                bad[k] = (e, str(err))
                return None
        return after

    after = attempt()
    while after is None:
        after = attempt()
    back = [(e, bad[k][1] if e is bad[k][0] else "同じ指摘のほかの指示が当てられない") for k in bad for e in groups[k]]
    return after, len(rows) - len(back), back


def write_back(text, sid, now, after):
    """変わった最上位の項目だけを書き直す。注釈と、ほかのスライドの文面は残す。"""
    if now == after:
        return text
    return R.edit_item(text, {"file": "", "id": sid, "set": {k: v for k, v in after.items() if k not in now or now[k] != v},
                              "remove": [k for k in now if k not in after]})


class Chapter:
    def __init__(self, root, chapter):
        self.root, self.chapter = Path(root), chapter
        self.path = self.root / C.SLIDES / f"{chapter}.yaml"
        self.ruling = self.root / "work" / "answers" / f"rule-on-chapter-{chapter}.md"
        self.record = self.root / "work" / "rulings" / f"applied-{chapter}.yaml"
        self.check = self.root / "work" / "chapter-draft" / chapter / "check.txt"
        for p in (self.path, self.ruling):
            if not p.is_file():
                raise SystemExit(f"{p} がない")
        self.text = self.path.read_text(encoding="utf-8")
        self.slides = {str(s.get("id")): s for s in C.dicts(C.load_yaml(self.text))}

    def head(self):
        return S.git(self.root, "rev-parse", "HEAD").stdout.strip()

    def apply(self):
        if self.record.is_file() and (yaml.safe_load(self.record.read_text(encoding="utf-8")) or {}).get("ruling") == self.fingerprint():
            raise SystemExit(f"この裁定は、もう当ててある({self.record})")
        rows, text, back, count = edits_of(self.ruling.read_text(encoding="utf-8")), self.text, [], 0
        for sid in dict.fromkeys(str(e.get("slide")) for e in rows):
            mine = [e for e in rows if str(e.get("slide")) == sid]
            if sid not in self.slides:
                back += [(e, "このIDのスライドが章にない") for e in mine]
                continue
            after, n, left = edit_slide(self.slides[sid], mine)
            text, count, back = write_back(text, sid, self.slides[sid], after), count + n, back + left
            failed = [id(e) for e, _ in left]
            self.sample(sid, [e for e in mine if id(e) not in failed])
        if text != self.text:
            C.load_yaml(text)
            self.path.write_text(text, encoding="utf-8")
        self.record.parent.mkdir(parents=True, exist_ok=True)
        self.record.write_text(yaml.safe_dump({"ruling": self.fingerprint(), "base": self.head(), "applied": count,
                                               "returned": [{**e, "why": why} for e, why in back]},
                                              allow_unicode=True, sort_keys=False, width=100000), encoding="utf-8")
        print(f"{self.chapter}: 指示 {len(rows)}件のうち {count}件を当てた。執筆に回す指示 {len(back)}件")
        for e, why in back:
            print(f"- {e.get('slide')} {e.get('at')}: {why}")
        return 0

    def sample_files(self):
        """型の見本。文だけの原稿を書く資料では、残っていても使わない。"""
        return [] if C.Deck(self.root).production == "manuscript" else sorted((self.root / "06-samples").glob("*.yaml"))

    def sample(self, sid, rows):
        """スライドに当てた指示を、同じIDの見本にも当てる。"""
        for p in self.sample_files():
            text = p.read_text(encoding="utf-8")
            now = next((s for s in C.dicts(C.load_yaml(text)) if str(s.get("id")) == sid), None)
            mine = [e for e in rows if now is not None and (path_steps(e.get("at")) or [None])[0] in now]   # 見本が持たない項目は、合わせなくてよい
            if not mine:
                continue
            after, count, left = edit_slide(now, mine)
            if count:
                p.write_text(write_back(text, sid, now, after), encoding="utf-8")
                print(f"見本 06-samples/{p.name} も {count}件直した。依頼者の確認に載せる")
            for e, why in left:
                print(f"見本 06-samples/{p.name} に {e.get('at')} の指示を当てられない: {why}。上流の直しで合わせる")

    def fingerprint(self):
        return hashlib.sha256(self.ruling.read_bytes()).hexdigest()[:12]

    # ---------------------------------------------------------------- 上流の直しの後

    def changed_samples(self, base):
        """裁定の後に、写す項目が変わった見本。{スライドのID: {項目: 今の値}}"""
        out = {}
        for p in self.sample_files():
            was = {x.get("id"): x for x in C.dicts(S.read_artifact(self.root, base, f"06-samples/{p.name}"))}
            for s in C.dicts(C.load_yaml(p.read_text(encoding="utf-8"))):
                diff = {k: s.get(k) for k in SAMPLED if s.get(k) != (was.get(s.get("id")) or {}).get(k)}
                if diff and s.get("id") in was:
                    out[str(s.get("id"))] = diff
        return out

    def changed_proof(self, base):
        """裁定の後に、立証の設計が変わったスライド。{ID: [項目]}"""
        was = {p.get("id"): p for p in C.dicts(S.read_artifact(self.root, base, C.PROOF))}
        return {p.get("id"): [k for k in p if p.get(k) != was[p.get("id")].get(k)]
                for p in C.dicts(chapter_brief.load(self.root, C.PROOF)) if p.get("id") in was and p != was[p.get("id")]}

    def finish(self):
        if not self.record.is_file():
            raise SystemExit(f"{self.record} がない。先に --apply を行う")
        done = yaml.safe_load(self.record.read_text(encoding="utf-8")) or {}
        if done.get("ruling") != self.fingerprint():
            raise SystemExit("裁定が、--apply の後に変わっている。先に --apply を行う")
        ruling = self.ruling.read_text(encoding="utf-8")
        story = {str(s.get("id")): s for s in C.dicts(chapter_brief.load(self.root, C.STORY))}
        samples, text = self.changed_samples(done["base"]), self.text
        for sid, now in self.slides.items():
            after = copy.deepcopy(now)
            for source, keys in ((story.get(sid), COPIED), (samples.get(sid), tuple(samples.get(sid) or ()))):
                for k in keys if source is not None else ():
                    if source.get(k) is not None:
                        after[k] = source[k]
                    elif k != "not_copied" or source is not story.get(sid):   # 写さない限定は、スライドだけが持つことがある
                        after.pop(k, None)
            if after != now:
                keys = [k for k in {**now, **after} if now.get(k) != after.get(k)]
                if keys:
                    print(f"{sid}: 上流に合わせた({'、'.join(keys)})")
                text = write_back(text, sid, now, after)
        if text != self.text:
            C.load_yaml(text)
            self.path.write_text(text, encoding="utf-8")

        rows = table_rows(section(ruling, "執筆へ"))
        back = C.dicts(done.get("returned"))
        touched = {str(e.get("slide")) for e in edits_of(ruling)} | set(re.findall(r"\bch\d+-s\d+\b", "\n".join(rows)))
        proof = {k: v for k, v in self.changed_proof(done["base"]).items() if k in self.slides and k not in touched and k not in samples and v != ["question"]}
        own, up, warn, _ = chapter_check.examine(self.root, self.chapter)
        self.widened(warn)
        dismissed = table_rows(section(ruling, "却下"))
        own = [x for x in own if not self.is_dismissed(x, dismissed)]
        lines = ["## 執筆が直す", ""]
        if rows:
            lines += ["| スライド | 指摘 | 直す中身 |", "|---|---|---|", *rows, ""]
        for e in back:
            what = {k: v for k, v in e.items() if k in ("old", "new", "set", "remove")}
            lines.append(f"- {e.get('slide')} の {e.get('at')}: {yaml.safe_dump(what, allow_unicode=True, sort_keys=False, default_flow_style=True, width=100000).strip()}"
                         f" とする直しを、機械で当てられなかった({e['why']})。同じ趣旨に直す")
        lines += [f"- {sid}: 立証の設計の {'、'.join(keys)} が変わった。中身を合わせる" for sid, keys in proof.items()]
        lines += [f"- {x}" for x in own]
        if up:
            print(f"## 上流に戻す {len(up)}件")
            print("\n".join(f"- {x}" for x in up))
        count = len(rows) + len(back) + len(proof) + len(own)
        if not count:
            self.check.unlink(missing_ok=True)
            print(f"{self.chapter}: 執筆に残る直しはない。執筆は起こさない")
            return 0
        self.check.parent.mkdir(parents=True, exist_ok=True)
        self.check.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))
        print(f"{self.chapter}: 執筆に残る直しが {count}件ある。{self.check} に書いた。seclude.py open --fix で執筆に渡す")
        return 1

    @staticmethod
    def widened(warn):
        """根拠より広い言い切りの警告を出す。裁定が決めた文は、執筆の目を通らずに載るためである。"""
        lines = [x for x in warn if "(KX-34)" in x]
        if lines:
            print(f"## 根拠より広い言い切りの疑い {len(lines)}件(執筆は起こさない。章の受け入れで、根拠の事実と比べる)")
            print("\n".join(f"- {x}" for x in lines))

    @staticmethod
    def is_dismissed(line, dismissed):
        """裁定が却下した、機械の検査の行か。"""
        sid, check = re.search(r"\bch\d+-s\d+\b", line), re.search(r"\bK(?:\d\d|X)-\d\d\b", line)
        return bool(sid and check) and any(re.search(re.escape(sid.group()) + r"(?!\d)", r) and check.group() in r for r in dismissed)


def main(argv=None):
    ap = argparse.ArgumentParser(description="章の裁定が文を決めた直しを、スライド仕様に当てる")
    ap.add_argument("deck")
    ap.add_argument("--chapter", required=True)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--apply", action="store_true")
    what.add_argument("--finish", action="store_true")
    a = ap.parse_args(argv)
    if not Path(a.deck).is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    try:
        chapter = Chapter(Path(a.deck).resolve(), a.chapter)
        return chapter.apply() if a.apply else chapter.finish()
    except ValueError as err:
        print(err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
