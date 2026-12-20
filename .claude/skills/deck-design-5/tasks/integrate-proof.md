<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

# `integrate-proof` つないだ立証の設計を直す

道具 `tools/build_skills.py` が作ったファイルである。直接は直さない。正本は、工程表 `docs/tasks.yaml`、検査の台帳 `docs/checks.yaml`、`docs/` の文書である。直すときは、正本を直して、道具を実行する。

担当は設計セッション、工程は5である。

## 条件と覚え書き

- 先に python3 tools/check.py <資料のディレクトリ> --task check-proof-machine --brief を実行して結果を読む。機械の検査は3回まで

## 入力

- `05-proof.yaml`
- 「立証の骨組み」(ファイル名は決まっていない)
- 「章の立証の作業票」(ファイル名は決まっていない)

## 読まないもの

この作業だけの制限はない。「守ること」に従う。

## 手順

番号は、正本の手順の番号のままである。この作業にない番号の手順は、次の作業が行う。

- 「1. 骨組みの作業票を作る」: `make-proof-skeleton-brief`(機械)
- 「2. 主張の種類を判定する」: `write-proof-skeleton`(設計セッション)
- 「3. 表現の偏りを見る」: `write-proof-skeleton`(設計セッション)
- 「4. 章の作業票を作る」: `make-proof-chapter-brief`(機械)
- 「5. 見せるものを決める」: `write-proof-chapter`(設計セッション)
- 「6. 注目させる点を決める」: `write-proof-chapter`(設計セッション)
- 「7. 実在の仕組みを写す図では、仕組みの定義から選ぶ」: `write-proof-chapter`(設計セッション)
- 「8. 成り立つ関係を申告する」: `write-proof-chapter`(設計セッション)
- 「9. 章の成果物をつなぐ」: `join-proof`(機械)
- 「11. 仮置きの資料をビルドする」: `build-placeholder-deck`(機械)
- 「12. 承認する」: `approve-proof`(ユーザー)

### 10. つないだ後に直す(`docs/stages/05-proof.md`)

担当: 設計セッション。

機械の検査(`check-proof-machine`、`--brief`)の結果と、つなぐ道具が挙げたスライドと、章の成果物の `issues` を読み、不合格を直す。読むのは、`05-proof.yaml` の該当する箇所と、事実を確かめるときの章の作業票だけとする。機械の検査は3回までとする。残った不合格は、理由とあわせて報告する。

## 成果物

- `05-proof.yaml`

## 検査

工程表に、この作業の検査がない。

## 参照

次の箇所は、文面を写していない。必要なときに読む。パスは、リポジトリの根からである。

- `docs/rework.md` の「不合格のときの手順」

## 次の作業

- `check-proof-machine` 立証の設計を機械で検査する(機械)
