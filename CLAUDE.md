# PPTX-Planner で作業するとき

## 先に読むもの

1. [判断の基準](docs/decision-criteria.md): 目的、費用の目標、出力の方式、機械と AI の線引き、任せる範囲。作り方を選ぶときは、まずこの基準に合うかを確かめる。
2. [スライド作成工程の定義](docs/README.md): 工程、台帳、道具の入口。
3. [未検証の前提と未決定の事項](docs/open-items.md)と [records/](docs/records/): 未決の事項と、これまでの決定の記録。

## 決まり

- 作業ブランチは `claude/jolly-hamilton-8253us`(既定ブランチ。main はない)。作業は別のブランチで行い、PR でここにマージする。
- 台帳か工程の文書を変えたら、`python3 tools/checks_table.py` と `python3 tools/build_skills.py` で文書とスキルを作り直し、`python3 tools/checks_table.py --check` を実行する。
- 道具か台帳を変えたら、コミットの前に `python3 tools/selftest.py` を実行する。textlint を使う検査があるため、先に `npm ci` が要る。
- 日本語の文は、文化審議会「公用文作成の考え方」に従う。直訳調を避け、1文60字以内を目安にする。
- 報告では、確認済み、推測、未確認を区別する。
