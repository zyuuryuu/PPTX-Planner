<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

# `make-sample-slide` 目次と一緒に見せる見本のスライドを選び、中身を書く

道具 `tools/build_skills.py` が作ったファイルである。直接は直さない。正本は、工程表 `docs/tasks.yaml`、検査の台帳 `docs/checks.yaml`、`docs/` の文書である。直すときは、正本を直して、道具を実行する。

担当は設計セッション、工程は4である。

## 入力

- `00-brief.md`
- `01-sources.yaml`
- `03-chapters.yaml`
- `04-storyline.yaml`
- `04-chapter-states.yaml`

## 読まないもの

この作業だけの制限はない。「守ること」に従う。

## 手順

番号は、正本の手順の番号のままである。この作業にない番号の手順は、次の作業が行う。

- 「1. 骨組みの作業票を作る」: `make-storyline-skeleton-brief`(機械)
- 「2. 読み手の問いを書き出す」: `write-storyline-skeleton`(設計セッション)
- 「3. 要点のないスライドを足す」: `write-storyline-skeleton`(設計セッション)
- 「4. 節の要点を載せるスライドを決める」: `write-storyline-skeleton`(設計セッション)
- 「5. 必ず置くスライドを入れる」: `write-storyline-skeleton`(設計セッション)
- 「6. 枚数を章構成の配分に合わせる」: `write-storyline-skeleton`(設計セッション)
- 「7. 素材と、章をまたぐ決まりを決める」: `write-storyline-skeleton`(設計セッション)
- 「8. 章の前提と到達点を書く」: `write-storyline-skeleton`(設計セッション)
- 「9. テストの場面と、期待する結果を書く」: `write-storyline-skeleton`(設計セッション)
- 「10. 章の作業票を作る」: `make-storyline-chapter-brief`(機械)
- 「11. 問いに、題と要点で答える」: `write-storyline-chapter`(設計セッション)
- 「12. 章の成果物をつなぐ」: `join-storyline`(機械)
- 「13. つないだ後に直す」: `integrate-storyline`(設計セッション)
- 「15. 骨組みの資料と見本をビルドする」: `build-sample-slide`(機械)、`build-skeleton-deck`(機械)
- 「16. 承認する」: `approve-storyline`(ユーザー)

### 14. 見本にするスライドを選び、中身を書く(`docs/stages/04-storyline.md`)

担当: 設計セッション。

資料の中で要になるスライドを1枚選び、読み手に渡す出来上がりの形で作る。題と要点だけでは、初めて見る考え方が読み手に伝わるかを確かめられないためである。2027年のAPTの動向予測の資料では、「外れたと判断する条件」の意味が伝わらないことに、完成の後まで気づかなかった。

次の順に選ぶ。1つに絞れたところで決める。

1. 読み手が初めて見る考え方か形を使うスライドを挙げる。資料が独自に定めた区分、尺度、条件と、読み方の説明が要る表や図が当たる。初めてかどうかは、ブリーフの読み手と、章の前提(`entry`)で決める。
2. その中から、読み手が判断や行動に使うものを残す。
3. 同じ考え方か形を使うスライドが、最も多いものを残す。
4. 最も前にあるものにする。

初めて見るものが1つもなければ、結論を最も直接に支えるスライドを選び、`novel` に「なし」と書く。要点のないスライドは、その考え方か形をほかのスライドが使わないときだけ選ぶ。作りやすさや見栄えでは選ばない。

中身は `04-sample.yaml` の `body` に、[文章の書き方](../../../../docs/writing.md)に従って、事実の範囲で書く。`novel` の考え方は、見本の中だけで意味が分かるように説明する。条件なら、何が起きたら、何をどう変えるのかまで書く。

ビルドした画像 `build/sample.png` を自分で見て、文字のあふれと、意味の取れない所を直してから見せる。

### 見本のスライド `04-sample.yaml`(`docs/stages/04-storyline.md`)

目次と一緒にオーナーに見せ、執筆の前に確認を得る、1枚のスライド。題、要点、限定、出典は `04-storyline.yaml` から取り、ここには書かない。

```yaml
slide: ch5-s3                    # 見本にするスライド
novel: 外れたと判断する条件        # 読み手が初めて見る考え方か形。なければ「なし」
reason: 確度の見直しに使い、予測の8枚に同じ欄がある   # このスライドを選んだ理由
used_in: [ch4-s3, ch4-s6]        # 同じ考え方か形を使う、ほかのスライド
body:                            # 中身。書式は工程7の「文だけの原稿」と同じ
  type: text
  data:
    - {label: 予測, text: 2027年に、△△を狙う侵入が公表される}
    - {label: 外れたと判断する条件, text: 2027年12月末までに、公的機関の発表が1件もない}
layout: k.put(k.notes(0, 2))     # 組み立て。finish/layout.txt と同じ書き方
approved: {answer: requests/A4-1.md, rev: 1a2b3c4d}   # 承認。道具が書く
```

## 成果物

- `04-sample.yaml`

## 検査

工程表に、この作業の検査がない。

## 参照

次の箇所は、文面を写していない。必要なときに読む。パスは、リポジトリの根からである。

- `docs/stages/04-storyline.md` の「16. 承認する」
- `docs/stages/07-slide-spec.md` の「文だけの原稿」
- `docs/writing.md` の「限定の引き継ぎ」

## 次の作業

- `build-sample-slide` 見本のスライドをビルドする(機械)
