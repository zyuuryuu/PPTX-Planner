"""入力を限る作業の結果を資料に重ねた、一時の写しを作る。tools/check.py と tools/render.py の --overlay が使う。

執筆のセッションは、写しだけを読み、結果を写しと結果の置き場の results/ に書く(docs/organization.md の「写しと結果の置き場」)。
元のファイルを開かずに機械の検査と描画を回せるように、資料のディレクトリを一時の場所に写し、その上に results/ の中身を重ねる。
重ねた写しは、検査と描画の間だけ使い、資料のディレクトリには何も書かない。
"""
import shutil
import tempfile
from pathlib import Path

# 重ねない置き場。検査と状態の記録、描画の結果は、結果から持ち込まない。
SKIP = ("checks/", "runs/", "build/", "status.yaml")


def overlay_files(results):
    """結果の置き場にある、重ねるファイルの名前(資料のディレクトリの中での名前)の一覧と、重ねないものの一覧。"""
    results = Path(results)
    use, skipped = [], []
    for path in sorted(p for p in results.rglob("*") if p.is_file()):
        name = path.relative_to(results).as_posix()
        (skipped if any(name == s or name.startswith(s) for s in SKIP) else use).append(name)
    return use, skipped


def make(deck, results):
    """資料のディレクトリの写しに、結果を重ねる。(写しのディレクトリ, 重ねたファイルの名前, 重ねなかったもの) を返す。
    写しは呼んだ側が remove で消す。"""
    deck, results = Path(deck).resolve(), Path(results).resolve()
    if not results.is_dir():
        raise SystemExit(f"結果の置き場がない: {results}")
    use, skipped = overlay_files(results)
    if not use:
        raise SystemExit(f"結果の置き場に、重ねるファイルがない: {results}")
    tmp = Path(tempfile.mkdtemp(prefix="overlay-")) / deck.name
    shutil.copytree(deck, tmp, ignore=shutil.ignore_patterns("build", ".git"))
    for name in use:
        (tmp / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(results / name, tmp / name)
    return tmp, use, skipped


def remove(tmp):
    shutil.rmtree(Path(tmp).parent, ignore_errors=True)
