# 主張の理由を項目にする(案A)の決定

- 決めた日: 2026-12-19。第5回の試行の後の改善の順を任された監督が、案A を選んだ(案は [reason-wording-draft.md](reason-wording-draft.md))。
- 決めたこと: 主張の骨子に `why`(`about`、`text`、`evidence`)を足す。`K02-28`(機械)が書式と、`summary` が `text` を含むことを確かめる。`KX-32`(機械、警告)が、工程2・3・4・7の読み手に見せる文と、工程2の語彙表の語の定義から、理由の対象の語と理由の印を含む文を拾い、`text` を含まなければ警告する。
- 理由の印: ため、ので、からである、から、、理由、防ぐ、防ぎ、防止(`tools/check.py` の `REASON_RE`)。
- 強さ: 警告から始める。次の通しの試行で件数と誤検出を見て、不合格に上げるかを決める。
- 戻し方: `tools/check.py` の「理由の固定」の節(`REASON_RE`、`claim_whys`、`why_about_words`、`k02_28`、`kx_32`)と `KX_FUNCTIONS` の `kx_32` を消す。docs/checks.yaml の `K02-28` と `KX-32`(と `count`)、docs/tasks.yaml の両ID、docs/stages/02-claims.md の「理由」の節と書式例の `why`、見本 tools/fixtures/mini/02-claims.yaml の `why`、tools/fixtures/breaks.yaml の2件を消し、`tools/checks_table.py` と `tools/build_skills.py` で文書を作り直す。`why` を書いた資料は、項目が残っても読まれないだけで、壊れない。
