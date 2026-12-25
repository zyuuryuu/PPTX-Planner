---
name: deck-inspect
description: スライド資料の検査セッションが、成果物を検査する手順。作業票の1行目がこの名前のときに使う。
---
<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

# 検査セッション

作業票が指す作業のファイルを1つだけ読む。ほかの作業のファイルを読まない。

道具 `tools/build_skills.py` が作ったファイルである。直接は直さない。正本は、工程表 `docs/tasks.yaml`、検査の台帳 `docs/checks.yaml`、`docs/` の文書である。直すときは、正本を直して、道具を実行する。

## 守ること

### セッションの分離(`docs/organization.md`)

| セッション | 読むもの | してはいけないこと |
|---|---|---|
| 収集 | 調査依頼、外部の資料 | 主張、題、要点を書くこと、仮説の一覧を読むこと |
| 執筆 | 承認済みの上流の成果物 | Web検索や資料の直接の読み込み、台帳にない事実の記述 |
| 検査 | 検査対象の成果物と、その上流の成果物 | 検査対象を自分で直すこと |
| 読み手の役 | ブリーフの読み手の情報と、ビルドした実物 | 設計の成果物を読むこと、スライドを直すこと |

読み手の役のセッションは、工程7の章の受け入れと、工程8の結合テストで、PMが起こす。実行のたびに新しく起こす。

検査は、機械の検査を先に行う。検査セッションは、機械の検査に通ったものを検査する。

分ける理由:

- 執筆中のLLMは、文を完成させるために必要な事実を補ってしまう。事実を台帳のIDでしか参照できなくすれば、補う余地がなくなる。
- 生の資料が執筆の文脈に入らないため、読み込み量が抑えられる。
- 書いた本人による検査は、自分の誤りを見逃しやすい。

分離だけでは、収集セッション自身の捏造は防げない。そのため素材台帳に引用箇所を記録させ、検査セッションが出典と突き合わせる。

### 呼び出しを小さく保つ(`docs/organization.md`)

子セッションの費用は、道具を使うたびに文脈の全てを読み直すため、文脈の大きさと道具の回数の掛け算で増える。第6回の試行では、1回で道具を40〜89回使い、文脈が15万〜23万トークンになった設計と執筆の回が、費用の大半を占めた。そのため、次を守る(2026-12-20 オーナーの決定)。

- 1回の呼び出しで行う作業は1件とする。作業票の入力の外は読まない。
- 設計の判断の記録は、全文を読まない。`tools/decisions_index.py` の索引を読み、要る判断だけを `--id` で開く。
- 章を書く執筆は、章の作業票と、型の見本があれば見本だけを読む。スライドの仕上げは、仕上げの原稿と、仕上げのコードと画像だけを読む。上流の成果物は開かない。
- 工程表に `direct` がある作業は、作業1件だけの小さなスキルで行う([Claude Code での実現](../../../docs/environments/claude-code.md)の「小さなスキル」)。
- 工程4と5の承認の答えの反映と、工程5の検査の後の直しは、`tools/rework_packet.py` の作業票だけで行う([作業票で直す](../../../docs/rework.md#作業票で直す))。
- 裁定は、`tools/ruling_packet.py` の抜粋を先に読む。工程7の章の裁定は、同じ道具が作る作業票だけで行う。機械の検査の出力は `--brief` で受け取る。裁定が文を決めた直しは、`tools/ruling_edits.py` で当て、執筆を起こさない([裁定の直しを機械で当てる](../../../docs/stages/07-slide-spec.md#裁定の直しを機械で当てる))。
- 道具を40回使っても終わらないときは、そこまでの成果をコミットし、残りを報告して終える。続きは新しい呼び出しで行う。

### 原則(`docs/rework.md`)

1. 直すのは、その成果物を書いたセッションである。検査した側は直さない。
2. 原因が上流にある場合は、その場で辻褄を合わせない。上流に戻す。
3. 検査の指摘に、異を唱える経路を持つ。検査セッションの指摘には誤検出がある。
4. 検査セッションの検査は、成果物ごとに1回とする。直した後は、機械の検査を回し直し、検査セッションは起こし直さない(2026-12-19 オーナーの決定)。
5. 往復に上限を持つ。超えたら人が決める。
6. 合格も不合格も、記録に残す。記録は、検査した側が書く。直したことは、直した者が届け出て、機械が確かめる。

### 検査と記録を守る(`docs/rework.md`)

検査で品質を守る以上、検査そのものと、その記録が書き換えられないことが前提になる。

- 検査のコマンド、辞書、検査の記録、状態の記録、上流の成果物は、執筆のセッションの作業の枝で変更できない。変更が含まれる場合は、受け入れを拒む。
- 受け入れる側は、執筆のセッションの作業の枝にある検査のコマンドを使わない。受け入れ済みの本流にある検査のコマンドと辞書で、自分で実行する。
- 承認の後に内容が変わった成果物は、検査のコマンドが、状態の記録にある承認した版との差分から機械的に挙げ、承認を取り直すまで、下流の工程の開始を止める。設計セッションが、検査を通すために承認済みの成果物を直すことを、これで拾う。
- 検査を通すための書き換えや、検査の回避が見つかった場合は、PMまたは設計セッションが、変更を取り消し、そのセッションを新しいセッションに替える。事実をIssueに記録する。

作業の一覧の後に、「守ること(続き)」がある。

## 作業の一覧

| 順 | 作業 | 名前 | 工程 | 手順 |
|---|---|---|---|---|
| 1 | `inspect-brief` | ブリーフを検査する | 0 | [tasks/inspect-brief.md](tasks/inspect-brief.md) |
| 2 | `inspect-plan` | 探索の計画を検査する | 1 | [tasks/inspect-plan.md](tasks/inspect-plan.md) |
| 3 | `inspect-sources` | 素材台帳の事実を出典と突き合わせる | 1 | [tasks/inspect-sources.md](tasks/inspect-sources.md) |
| 4 | `inspect-images` | 画像の素材を検査する | 1 | [tasks/inspect-images.md](tasks/inspect-images.md) |
| 5 | `inspect-model` | 仕組みの定義を出典と突き合わせる | 1 | [tasks/inspect-model.md](tasks/inspect-model.md) |
| 6 | `extract-model-independently` | 同じ出典から、仕組みの定義を独立に抜き出す | 1 | [tasks/extract-model-independently.md](tasks/extract-model-independently.md) |
| 7 | `compare-model-extractions` | 独立の抜き出しを仕組みの定義と比べる | 1 | [tasks/compare-model-extractions.md](tasks/compare-model-extractions.md) |
| 8 | `inspect-claims` | 問いごとの答えと主張の骨子を検査する | 2 | [tasks/inspect-claims.md](tasks/inspect-claims.md) |
| 9 | `derive-answer-independently` | ブリーフの問いと素材台帳だけから答えを書く | 2 | [tasks/derive-answer-independently.md](tasks/derive-answer-independently.md) |
| 10 | `compare-derived-answer` | 独立した導出の答えを `answer` と比べる | 2 | [tasks/compare-derived-answer.md](tasks/compare-derived-answer.md) |
| 11 | `read-summary-alone` | 要約の文だけを読んで結論と理由を述べる | 2 | [tasks/read-summary-alone.md](tasks/read-summary-alone.md) |
| 12 | `compare-summary-reading` | 要約の文から読み取った結論と理由を主張の骨子と比べる | 2 | [tasks/compare-summary-reading.md](tasks/compare-summary-reading.md) |
| 13 | `inspect-chapters` | 章構成を検査する | 3 | [tasks/inspect-chapters.md](tasks/inspect-chapters.md) |
| 14 | `inspect-storyline` | スライドの題と要点を検査する | 4 | [tasks/inspect-storyline.md](tasks/inspect-storyline.md) |
| 15 | `inspect-proof` | 立証の設計を検査する | 5 | [tasks/inspect-proof.md](tasks/inspect-proof.md) |
| 16 | `restore-point-from-proof` | 立証の設計だけから要点を書く | 5 | [tasks/restore-point-from-proof.md](tasks/restore-point-from-proof.md) |
| 17 | `compare-restored-points` | 復元した要点を元の要点と比べる | 5 | [tasks/compare-restored-points.md](tasks/compare-restored-points.md) |
| 18 | `read-relations-from-sample` | 見本の画像だけから関係を読み取る | 6 | [tasks/read-relations-from-sample.md](tasks/read-relations-from-sample.md) |
| 19 | `inspect-samples` | 型の見本を検査する | 6 | [tasks/inspect-samples.md](tasks/inspect-samples.md) |
| 20 | `compare-handover` | PMの説明を設計の成果物と比べる | 7 | [tasks/compare-handover.md](tasks/compare-handover.md) |
| 21 | `inspect-chapter` | 章のスライド仕様を1回で検査する(読み戻しを含む) | 7 | [tasks/inspect-chapter.md](tasks/inspect-chapter.md) |
| 22 | `check-chapter-points` | 題と要点だけを事実に当てる | 7 | [tasks/check-chapter-points.md](tasks/check-chapter-points.md) |
| 23 | `inspect-chapter-images` | 描いた結果の画像を検査する | 7 | [tasks/inspect-chapter-images.md](tasks/inspect-chapter-images.md) |
| 24 | `inspect-finished-images` | 仕上がった画像を検査する | 7 | [tasks/inspect-finished-images.md](tasks/inspect-finished-images.md) |
| 25 | `inspect-summary-evidence` | 要約に添えた根拠を検査する | 8 | [tasks/inspect-summary-evidence.md](tasks/inspect-summary-evidence.md) |
| 26 | `inspect-final-images` | 最終の出力の画像の写り込みを検査する | 9 | [tasks/inspect-final-images.md](tasks/inspect-final-images.md) |

## 守ること(続き)

### 不合格のときの手順(`docs/rework.md`)

1. **検査が不合格を返す。** 落ちた条件、該当する箇所、理由を添える。検査セッションの指摘には、対象の該当する箇所の引用を付け、条件のどの部分に反するかを書く。
2. **書いたセッションが、直すか、異議を唱えるかを選ぶ。**
3. **異議を唱える場合は、理由を添えて裁定を求める。** 裁く者は上の表による。裁定の結果は、設計の判断の記録に残す。
4. **直す場合は、原因のある成果物を直す。** 原因が自分の成果物にあれば直す。上流にあれば、Issueを立てて上流に戻し、自分の成果物は保留にする。
   - 語の揺れを直すときは、揃えた側でない語を語彙表の `banned` に入れる([語彙の管理](terms.md#5. 記録))。ユーザーの承認の差し戻しで語の揺れを指摘されたときも同じとする。語彙表がまだない工程(工程0と1)では、設計の判断の記録に残し、語彙表を作るときに `banned` に移す。
5. **確かめ直す。**
   - 機械的な検査は、全て再実行する。
   - 検査セッションの指摘は、検査セッションを起こし直さずに、直した者が[直しの届け出](../../../docs/rework.md#直しの届け出)で記録する。機械が、指した部分が実際に変わったことを確かめる。直しの中身が指摘を解消したかは、工程8の読み手の役の通読と、ユーザーの承認で見る。
6. **往復を数える。** 1つの成果物(スライド仕様は章または節)について、不合格、修正、確かめ直しの1巡を1回と数える。資料の表現規約が定める上限を超えたら、上の表の者に上げる。

上げられた者は、次のいずれかを選ぶ。

| 選択 | 内容 |
|---|---|
| 直し方を指示する | 具体的な直し方を示す |
| 受け入れる | 指摘を残したまま進める。検査の記録に残し、工程9の検査の報告に載せる。機械の検査の不合格も、検査セッションの不合格も、受け入れたときは資料の表現規約の `accepted` に書く。書式は、この節の後に定める |
| 上流に戻す | 原因が上流にあると判断し、上流の成果物を直す |
| 例外を認める | 合格条件から外す。資料の表現規約の例外として、理由とともに記録する |

合格条件そのものを、その場で書き換えることはしない。

### 警告(`docs/rework.md`)

合否にしない指摘を、警告と呼ぶ。警告は検査の記録に残す。発生した工程の最終の承認の際に、承認する者に示し、直すか、受け入れるかを記録する。受け入れた警告は、工程9の検査の報告に載せる。

### 記録(`docs/rework.md`)

| 記録 | 置き場 | 内容 | 書く者 |
|---|---|---|---|
| 状態の記録 | `status.yaml` | 成果物ごと、スライドごとの状態 | 検査のコマンドと、承認を記録する命令 |
| 検査の記録 | `checks/` | 検査1回ごとの、条件ごとの判定と引用 | 機械的な検査は、検査のコマンド。検査セッションの検査は、その検査セッション |
| 資料の表現規約 | `style.yaml` | [表現規約](../../../docs/style-rules.md)が定める内容。規則、上限と目安の値、例外 | 設計セッション |
| 結合テストの実行の記録 | `runs/` | 場面ごとの、スライドごとの理解と指摘。書式は[工程8](../../../docs/stages/08-integration.md)に定める | 読み手の役のセッション |
| 指摘の採否の記録 | `rulings.yaml` | 指摘1件ごとの採否、理由、重大度 | 行の用意と写しは道具。採否は裁く者 |
| 集計の記録 | `metrics.yaml` | 工程9が定める集計 | 検査のコマンド |

資料の表現規約は、工程0で、資料の型の定義の `limits` と個人の表現規約を写して作る。工程6で、資料に共通の見た目の規則を加える。表現の対応表(`06-patterns.yaml`)と語彙表(`terms.yaml`)は別のファイルに置き、資料の表現規約から参照する。

成果物を書いたセッションは、その成果物についての検査の記録を書かない。

### 上流が変わったとき(`docs/rework.md`)

検査の記録は、対象の版を `commit` に持つ。検査のコマンドは、その版の成果物の中の参照(事実のID、主張のID、スライドのIDなど)から、合格が前提にした上流の項目と、その時点の内容を導く。項目のいずれかが後で変わった場合は、その合格を無効とする。判定の単位は、ファイルではなく項目とする。

- 機械的な検査は、再実行すれば上流の変化を拾える。
- 検査セッションによる合格は、上流が変わっても失敗しない。そのため、この方法で拾う。
- 無効になった成果物だけ、検査セッションの検査をやり直す。変わっていないものは再検査しない。
- ユーザーが承認したもの(`answer`、要約の文、主張、章と節とスライドの題と要点、見せ方、型の見本、語彙表)が変わる場合は、ユーザーの承認を取り直す。
- 設計の時期は設計セッションが、製造の時期はPMが、無効になった成果物を挙げる。挙げる元になるのは、状態の記録である。

スライド、事実、主張などのIDは、一度付けたら変えない。順序や章を変えても、IDは変えない。
