#!/usr/bin/env python3
"""目次と一緒にオーナーに見せる、要になるスライドの見本を1枚作る。承認も記録する。AI は使わない。
決まりは docs/stages/04-storyline.md の「14. 見本にするスライドを選び、中身を書く」と「16. 承認する」。

使い方:
  python3 tools/sample.py <資料のディレクトリ>                                     04-sample.yaml から build/sample.pptx と build/sample.png を作る
  python3 tools/sample.py <資料のディレクトリ> --approve requests/A4-1.md          オーナーの答えの記録を添えて、見本の承認を 04-sample.yaml に書く

題と要点はストーリーライン、出典は根拠の事実から取る。中身(body)と組み立て(layout)は 04-sample.yaml に書く。
layout は finish/layout.txt と同じ書き方で、部品は tools/finish_kit/ にある。書かなければ、文を並べるだけにする。
この資料だけの図は、finish/figs.py に書けば使える。
仕上げの道具(tools/finish.py)で、一時の写しの中に作る。資料のほかのファイルは変えない。
"""
import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as C  # noqa: E402


def render(root):
    """見本を仕上げて、build/sample.pptx と build/sample.png に書く。見本のほかのスライドは作らない。"""
    import finish
    root = Path(root)
    deck = C.Deck(root)
    sample, slide = C.sample_slide(deck)
    out = root / "build"
    out.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="sample-"))
    try:
        copy = tmp / "deck"
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns("build", ".git", "07-slides", "finish", "work", "checks", "runs", "requests"))
        spec = {**{k: slide[k] for k in ("id", "title", "point", "point_from", "role", "qualifiers", "not_copied", "provenance") if k in slide},
                "body": sample["body"], "sources": C.as_list(slide.get("evidence"))}
        (copy / "07-slides").mkdir()
        (copy / "07-slides" / f"{slide['chapter']}.yaml").write_text(yaml.safe_dump([spec], allow_unicode=True, sort_keys=False), encoding="utf-8")
        code = copy / finish.CODE
        code.mkdir()
        for name in (finish.FIGS, finish.PARTS):
            if (root / finish.CODE / name).is_file():
                shutil.copyfile(root / finish.CODE / name, code / name)
        entry = next(e for e in finish.entries(copy) if e["id"] == slide["id"])
        layout = sample.get("layout") or f"k.put(k.notes(0, {len(entry['lines'])}))"
        (code / finish.LAYOUT).write_text(f"{slide['id']} @{finish.shape_of(entry)} {layout}\n", encoding="utf-8")
        built = tmp / "out" / "build"
        finish.build(copy, built, only={slide["id"]})
        problems = finish.built_problems(built)
        images = finish.shoot(built, dpi=120)
        shutil.copyfile(built / finish.PPTX, out / "sample.pptx")
        shutil.copyfile(images[0], out / "sample.png")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def approve(root, answer):
    """承認を書く。中身の印(rev)も残すため、承認の後に見本を変えると、機械が気づく。"""
    root = Path(root)
    deck = C.Deck(root)
    C.sample_slide(deck)
    if not re.fullmatch(r"requests/A4-[\w-]+\.md", answer) or not (root / answer).is_file():
        raise SystemExit(f"承認を記録しない: オーナーの答えの記録 {answer} がない。requests/A4-<番号>.md に、答えをそのまま書く")
    path = root / C.SAMPLE
    kept = re.sub(r"(?m)^approved:.*(?:\n[ \t]+.*)*\n?", "", path.read_text(encoding="utf-8")).rstrip("\n")
    path.write_text(f"{kept}\napproved: {{answer: {answer}, rev: '{C.sample_rev(deck)}'}}\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="目次と一緒に見せる、要になるスライドの見本を1枚作る")
    ap.add_argument("deck")
    ap.add_argument("--approve", metavar="requests/A4-<番号>.md", help="見本の承認を記録する")
    a = ap.parse_args(argv)
    if not Path(a.deck).is_dir():
        ap.error(f"{a.deck} はディレクトリでない")
    problems = C.sample_problems(C.Deck(a.deck))
    if problems:
        raise SystemExit(f"{C.SAMPLE} を直す\n  " + "\n  ".join(problems))
    if a.approve:
        approve(a.deck, a.approve)
        print(f"見本の承認を {C.SAMPLE} に書いた({a.approve})")
        return 0
    found = render(a.deck)
    print(f"{Path(a.deck) / 'build'} に sample.pptx と sample.png を書いた")
    for x in found:
        print(f"直す: {x}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
