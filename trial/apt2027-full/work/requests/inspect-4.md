# 題と要点の検査の依頼(工程4)

入力は `trial/apt2027-full/04-storyline.yaml`(全スライドの題、問い、要点、根拠の事実の番号)、`03-chapters.yaml`(章と節の要点)、`01-sources.yaml`(事実の文 `statement` と `qualifiers`)、`00-brief.md` だけ。`01-sources.yaml` は大きいので、id、statement、qualifiers だけを抜き出して読む。ほかは読まない。直さない。
見ること:
- K04-19 要点(`point_from: section` のものは節の要点)が、根拠の事実より強い、広い、または事実にないことを述べていない。`provenance: proposal` は、この資料の判断や予測なので、判断と読める文かを見る。
- K04-20 要点が問いに答えている。 K04-21 題が話題を示している。 K04-23 同じことを述べる要点が2枚にない。 K04-18 要点どうしが矛盾しない。
- K04-22 要点を順に読むと、節と章の要点が導ける。読み手は脅威インテリジェンスの担当者である。
- K04-25 そのスライドを抜いても困らないもの(水増し)がない。
合格は挙げず、不合格だけを、1件ずつ「番号、検査の番号、重さ(高・中・低)、理由(事実の文を引用)」で最後の報告に書く。言い切れるものだけにし、多くて25件。記録のファイルは `trial/apt2027-full/checks/inspect-storyline--all--1.yaml`(task, target, round, model, results: [{check, item, verdict: fail, severity, reason}])に書く。
