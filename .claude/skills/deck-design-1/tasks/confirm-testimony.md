<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

# `confirm-testimony` 証言を本人に確かめる

道具 `tools/build_skills.py` が作ったファイルである。直接は直さない。正本は、工程表 `docs/tasks.yaml`、検査の台帳 `docs/checks.yaml`、`docs/` の文書である。直すときは、正本を直して、道具を実行する。

担当は設計セッション、工程は1である。

## 条件と覚え書き

- 証言(`testimony`)がない資料では、行わない

## 入力

- `01-sources.yaml`

## 読まないもの

この作業だけの制限はない。「守ること」に従う。

## 手順

### 証言の確認(`docs/stages/01-exploration.md`)

担当: 設計セッション。

収集の後に、`verified: false` の `testimony` を、証言した本人に確かめる。本人が内容を認めたものだけ、`verified: true` にし、`confirmation` に確かめた記録を書く。記録には、誰に、いつ、どのやり取りで確かめたかを書く。

```yaml
  verified: true
  confirmation: 2026-05-20 窓口の主任に、設計とのやり取りで確かめた(02-answers.yaml の A1-2)
```

本人が直した場合は、`statement` と `qualifiers` を直してから印を付ける。認めなかったものは `verified: false` のまま残し、根拠に使わない。確認の手間は増えるが、確かめていない話が根拠に交ざるのを防ぐ。

## 成果物

- `01-sources.yaml`

## 検査

### 満たす合格条件

成果物は、次の条件を満たす。括弧の中は、判定者である。「警告」とある条件は、合否にしない。

- `K01-31` `verified: true` の `testimony` に、本人に確かめた記録(`confirmation`)がある。記録のないものは `verified: false` である(機械)。

## 参照

次の箇所は、文面を写していない。必要なときに読む。パスは、リポジトリの根からである。

- `docs/stages/01-exploration.md` の「素材台帳 `01-sources.yaml`」

次の箇所は、スキル `deck-design-1` の「守ること」に写してある。

- `docs/organization.md` の「ユーザーとのやり取り」

## 次の作業

- `record-stance` 事実ごとに仮説への立場を書く(設計セッション、スキル `deck-design-1`)
