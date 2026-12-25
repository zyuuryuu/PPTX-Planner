#!/usr/bin/env python3
"""入力を限る作業の間だけ、渡した写しのほかを、作業の場所から外す。小さなスキル(docs/environments/claude-code.md)で使う。

使い方(リポジトリの根で、起こす側が実行する):
  python3 tools/seclude.py open <資料のディレクトリ> --chapter ch1 --chapter ch2 [--fix]
  <open が示す命令>                      作業が終わったら、元に戻して結果を取り込む

open が行うこと:
1. 章ごとに、作業の置き場 restricted/<作業のid>-<章>-<合い言葉>/ を作り、views/ に作業票だけを置く。
   --fix では、前の下書き(work/chapter-draft/<章>/07-slides/。資料に移した後なら 07-slides/)と、直しの指摘(work/chapter-draft/<章>/check.txt)も置く。
2. リポジトリの根の中身を、.git と .claude と、今作った置き場を除いて、全て .git/secluded-<合い言葉>/ に移す。
   Git に入っていないもの(描画の結果など)も移る。消したり書き換えたりはしない。
3. 起動の行と、元に戻す命令を示す。

close が行うこと: 元の場所に戻し、結果の 07-slides/<章>.yaml だけを work/chapter-draft/<章>/ に写し、作業の置き場を消す。

- 専用のエージェントが持つのは、場所を指定してファイルを読み書きする道具だけである。一覧を出す道具も、シェルもない。
  元のファイルは、指定しうる場所にない。置き場と退避の場所には、毎回変わる合い言葉が付き、ほかの章の置き場も当てられない。
- 開いている間は、リポジトリの道具と文書を使えない。ほかの作業を同時に行わない。
- 途中で止まっても、中身は .git/secluded-*/ に残る。その中の tools/seclude.py の close で戻せる。
"""
import argparse
import re
import secrets
import shutil
import sys
from pathlib import Path

# 作り方(資料の表現規約の production)ごとの、作業の id と、小さなスキルの名前
TASKS = {"patterns": ("write-chapter-slides", "deck-slides-chapter"),
         "manuscript": ("write-chapter-manuscript", "deck-manuscript-chapter")}
KEEP = {".git", ".claude"}
PLACES = "restricted"
STORE = "secluded-"


def repo_of(path):
    path = Path(path).resolve()
    for p in (path, *path.parents):
        if (p / ".git").is_dir():
            return p
    raise SystemExit(f"{path} は、Git のリポジトリの中にない。別の作業ツリー(.git がファイル)では使えない")


def stores(repo):
    return sorted((repo / ".git").glob(STORE + "*"))


def prepare(deck, chapter, place, fix):
    """作業の置き場に、作業票と、直しのときは前の下書きと検査の結果を置く。"""
    import chapter_brief
    (place / "results" / "07-slides").mkdir(parents=True)
    doc = chapter_brief.build(deck, chapter)
    if doc.get("patterns"):
        doc["sample_specs"] = chapter_brief.sample_specs(Path(deck), doc)
    chapter_brief.write_split(place / "views" / "brief.yaml", chapter_brief.dump(doc))
    if fix:
        draft = Path(deck) / "work" / "chapter-draft" / chapter
        spec = draft / "07-slides" / f"{chapter}.yaml"
        if not spec.is_file():   # 下書きを資料に移した後の直し(裁定、受け入れの戻し)
            spec = Path(deck) / "07-slides" / f"{chapter}.yaml"
        for source, dest in ((spec, place / "results" / "07-slides"), (draft / "check.txt", place / "views")):
            if not source.is_file():
                raise SystemExit(f"--fix に要る {source} がない")
            shutil.copy(source, dest)


def hide(repo, token):
    """根の中身を退避の場所に移す。途中で失敗したら、移した分を戻す。"""
    store = repo / ".git" / f"{STORE}{token}"
    store.mkdir()
    try:
        for p in sorted(repo.iterdir()):
            if p.name not in KEEP:
                p.rename(store / p.name)
    except OSError:
        bring_back(repo, store)
        raise
    return store


def bring_back(repo, store):
    """退避した中身を戻す。同じ名前のものができていたら、上書きせずに止める。"""
    clash = [p.name for p in store.iterdir() if (repo / p.name).exists()]
    if clash:
        raise SystemExit(f"戻す先に同じ名前がある: {'、'.join(clash)}。中身を確かめて、どかしてから、もう一度行う。退避した中身は {store} にある")
    for p in sorted(store.iterdir()):
        p.rename(repo / p.name)
    store.rmdir()


def take(repo, deck):
    """結果を資料に取り込み、作業の置き場を消す。(取り込んだファイル, 結果がない章, 取り込まなかったもの) を返す。"""
    took, empty, extra = [], [], []
    names = "|".join(task for task, _ in TASKS.values())
    for place in sorted((repo / PLACES).glob("*")):
        hit = re.fullmatch(rf"(?:{names})-(.+)-[0-9a-f]+", place.name)
        if not hit:
            continue
        chapter = hit.group(1)
        want = place / "results" / "07-slides" / f"{chapter}.yaml"
        extra += [str(p.relative_to(place)) for p in place.rglob("*") if p.is_file() and p != want and place / "views" not in p.parents]
        if want.is_file():
            dest = deck / "work" / "chapter-draft" / chapter / "07-slides" / want.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(want, dest)
            took.append(dest)
        else:
            empty.append(chapter)
        shutil.rmtree(place)
    if (repo / PLACES).is_dir() and not any((repo / PLACES).iterdir()):
        (repo / PLACES).rmdir()
    return took, empty, extra


def main(argv=None):
    ap = argparse.ArgumentParser(description="入力を限る作業の間だけ、渡した写しのほかを作業の場所から外す")
    ap.add_argument("action", choices=("open", "close"))
    ap.add_argument("deck", help="資料のディレクトリ")
    ap.add_argument("--chapter", action="append", default=[])
    ap.add_argument("--fix", action="store_true", help="前の下書きと検査の結果も渡す")
    a = ap.parse_args(argv)
    if a.action == "close":
        here = Path(__file__).resolve()
        store = here.parent.parent
        if not (store.name.startswith(STORE) and store.parent.name == ".git"):
            raise SystemExit("退避した中身がない。open が示した命令で行う")
        repo = store.parent.parent
        if Path(a.deck).is_absolute() or not (store / a.deck).is_dir():
            raise SystemExit(f"資料のディレクトリ {a.deck} がない。リポジトリの根から見た場所で書く")
        took, empty, extra = take(repo, store / a.deck)   # 退避した側の資料に写してから、まとめて戻す
        bring_back(repo, store)
        took = [repo / p.relative_to(store) for p in took]
        for p in took:
            print(f"取り込んだ: {p}")
        for x in extra:
            print(f"取り込まなかった: {x}")
        for c in empty:
            print(f"結果がない: {c}")
        return 1 if empty else 0

    deck = Path(a.deck).resolve()
    if not deck.is_dir() or not a.chapter:
        ap.error("資料のディレクトリと、--chapter が要る")
    repo = repo_of(deck)
    if repo == deck:
        raise SystemExit("始められない: 資料がリポジトリの根にある。根の下のディレクトリにする")
    if stores(repo):
        raise SystemExit(f"始められない: 前の退避が残っている。先に戻す: {stores(repo)[0]}/tools/seclude.py close <資料のディレクトリ>")
    import check
    stop = check.sample_unapproved(check.Deck(deck))
    if stop:
        raise SystemExit(f"始められない: {stop}")
    task, skill = TASKS[check.Deck(deck).production]
    token = secrets.token_hex(8)
    lines, made = [], repo / ".git" / f"places-{token}"
    try:
        for chapter in a.chapter:
            place = made / f"{task}-{chapter}-{secrets.token_hex(8)}"
            prepare(deck, chapter, place, a.fix)
            rel = f"{PLACES}/{place.name}"
            lines.append(f"/{skill} {rel} {chapter}" + (f" {rel}/views/check.txt" if a.fix else ""))
        store = hide(repo, token)
    except BaseException:
        shutil.rmtree(made, ignore_errors=True)
        raise
    made.rename(repo / PLACES)
    print("作業の場所から、写しのほかを外した。次の行で起動する(リポジトリの根で行う):")
    print("\n".join(lines))
    print("終わったら、元に戻して結果を取り込む:")
    print(f"python3 {store}/tools/seclude.py close {deck.relative_to(repo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
