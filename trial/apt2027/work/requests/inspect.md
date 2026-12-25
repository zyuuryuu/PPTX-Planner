# 素材台帳の検査の依頼(K01-08、K01-10)

対象は `01-sources.yaml` のうち、起動の指示が挙げる番号の事実。1件ずつ、`locator` のURLを WebFetch で開き、次を判定する。
- K01-08: `quote` が出典に実在する。切り取り方が、前後にある条件、範囲、主体を落としていない。
- K01-10: `statement` が、出典の述べていることと合う。`qualifiers` が、条件、範囲、数量の幅、不確かさを漏れなく挙げている。`as_of` が出典の日付と合う。
同じURLの事実はまとめて1回か2回で確かめる。WebFetch の引用は1回125字までに切れるため、`quote` が文の一部で、`statement` の中身が `quote` にないときは、その中身を述べる原文の別の断片(125字以内)も取り出す。
言い切れなければ不合格とする。直し方は書かない。ただし、不合格の `reason` には、食い違う点か、足りない部分を述べる原文を、原語のまま引用する。URLを開けないときは不合格とし「出典を開けない」と書く。
記録の書式(YAML):
task: inspect-sources
target: 01-sources.yaml
commit: <対象の版>
round: 1
model: claude-sonnet-5-5
results:
  - {check: K01-08, item: F001, verdict: pass, quote: "…"}
  - {check: K01-10, item: F001, verdict: fail, quote: "…", reason: "…"}
1件の事実に2行を書く。合格の行にも quote(短くてよい)を書く。
