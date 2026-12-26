"""別の担当(Agent、sonnet)の使用量を metrics.yaml に書く。道具の回数を控えていない分は null とする。"""
import yaml
A = "2026-12-26"
row = lambda st, task, role, tok, uses=None, note=None: dict(stage=st, task=task, role=role, kind="agent", model="claude-sonnet-5-6", tokens=tok, usage=None, tool_uses=uses, seconds=None, note=note, at=A)
C = [row(1, "collect-and-inspect-g-to-l", "collector", 1160000, None, "収集6回、照合5回、題の検査1回、見本の通読1回の合計(概数)"), row(1, "collect-m", "collector", 92907), row(1, "inspect-sources-m", "inspector", 81893)]
C += [row(7, "inspect-chapter-%d" % i, "inspector", t) for i, t in enumerate([86580, 88487, 88941, 93208], 1)]
C += [row(8, "read-round-1", "reader", t) for t in [148222, 116860, 86599]] + [row(8, "read-round-2", "reader", t) for t in [136018, 123558]] + [row(8, "read-round-3", "reader", 127395)]
C += [row(8, "read-round-4", "reader", 117601, 14), row(7, "inspect-finished-images", "inspector", 118010, 30), row(8, "check-last-24", "inspector", 85463, 6), row(8, "read-round-5", "reader", 75120, 7)]
C += [row(8, "read-round-6", "reader", 65823, 14)]
C += [row(7, "write-chapters", "author", None, None, "執筆の量は、道具が返さない。設計、裁定、仕上げをした主セッションの量も同じ")]
yaml.safe_dump(dict(calls=C), open("trial/apt2027-full/metrics.yaml", "w"), allow_unicode=True, sort_keys=False)
print(sum(c["tokens"] or 0 for c in C))
