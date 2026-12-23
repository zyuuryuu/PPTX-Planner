---
name: deck-storyline-chapter
description: スライド資料の作業「章のスライドの題と要点を書く」を、1件だけ行う。作業票が起動の行を示したときに使う。
argument-hint: <資料のディレクトリ> <章のID>
context: fork
agent: deck-author
model: opus
allowed-tools:
- Bash(python3 tools/storyline_brief.py *)
---
<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

# 章のスライドの題と要点を書く

- 下の作業票だけを材料に、`$0/work/storyline/$1.yaml` を1回で書く。ほかのファイルを開かない。書いた後に読み直さない。
- 骨組みのスライドの並び、`form`、`from`、`evidence` を変えない。そのままでは書けないときは、骨組みのまま書いて `issues` に理由を書く。
- 要点(`point`)は、そのスライドの問いへの答えの1文とする。素材は `from` の答えから取る。主語と述語を持ち、否定しても主張として成り立つ具体さにする。2つの主張をつながない。2行に収める。「〜がわかる」「〜について」「〜すべき」で終えない。
- 題は、話題を名詞で示す。句点を付けない。要点の言い換えにしない。作業票の章と節の題と、最後の語だけが違う題にしない。
- `form: point_from` のスライドは `point_from: section` と書き、`point`、`qualifiers`、`not_copied` を書かない。要点のないスライドは、`point: null` と `role` を書く。
- `evidence` の事実の `qualifiers` は、1件ずつ全て、文字列のまま、要点の文か `qualifiers` に写す。写さないものは、`not_copied` に理由と書く。理由は、要点が別の言い方で述べている(どの語句かを書く)か、要点の範囲に関わらない(なぜかを書く)かのどちらかに限る。迷えば写す。
- 出どころは要点に書かず、`provenance`(cited / proposal / practice)に書く。
- 語は、語彙表の語を使う。`banned` の語を使わない。題と要点に、語彙表にない名詞か動作の語を使ったら、必ず全て `new_terms` に定義と挙げる。書き終える前に、題と要点を1件ずつ語彙表と照らす。
- 約束の探す語(`look_for`)は、果たす先のスライドの文に入れる。
- 1文に同じ助詞を重ねない。二重否定、「など」の多用、逆接の「が」の2回の使用を避ける。数字と英字は半角にする。内部のIDを、読み手に見せる文に書かない。
- 同じことを述べる要点を、2枚に書かない。題と要点を順に読めば、節と章の要点が導けるようにする。
- 骨組みにある `objection`、`contradiction`、`required` は写す。

書式:

```yaml
slides:
- id: ch2-s1
  chapter: ch2
  section: ch2-2
  question: 伸びは続いているのか
  title: △△領域の年ごとの市場規模
  point: △△の領域の市場規模は、5年続けて前の年を上回った
  qualifiers: [国内]
  not_copied: []            # [{qualifier, reason}]
  provenance: cited
  from: [Q1.1]
  evidence: [F015]
new_terms: []               # [{term, definition}]
issues: []                  # 文字列の一覧。骨組みのままでは書けない点と、その理由
```

最後に、書いた枚数と、`new_terms` と `issues` の件数だけを報告する。

## 作業票

!`python3 tools/storyline_brief.py $0 --chapter $1 --from-skeleton $0/work/storyline/skeleton.yaml --part 1/3`
!`python3 tools/storyline_brief.py $0 --chapter $1 --from-skeleton $0/work/storyline/skeleton.yaml --part 2/3`
!`python3 tools/storyline_brief.py $0 --chapter $1 --from-skeleton $0/work/storyline/skeleton.yaml --part 3/3`
