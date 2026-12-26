"""原稿と立証の設計を、今のストーリーラインにそろえる。題、要点、限定、出どころを写し、事実の一覧を根拠と同じにする。何度でも実行できる。"""
import pathlib, yaml
D = pathlib.Path(__file__).resolve().parents[1]
rd = lambda p: yaml.safe_load(p.read_text())
wr = lambda p, o: p.write_text(yaml.safe_dump(o, allow_unicode=True, sort_keys=False, width=1000))
S = {s["id"]: s for s in rd(D / "04-storyline.yaml")}
KEYS = ("title", "point", "point_from", "role", "qualifiers", "not_copied", "provenance")
for p in sorted((D / "07-slides").glob("*.yaml")):
    d = rd(p)
    for x in d:
        s = S[x["id"]]
        for k in KEYS:
            if k in s: x[k] = s[k]
            else: x.pop(k, None)
        x["sources"] = list(s["evidence"])
    wr(p, d)
for p in sorted((D / "work/proof").glob("*.yaml")):
    if p.stem == "skeleton" or p.stem.startswith("brief"): continue
    d = rd(p)
    for x in d["slides"]: x["facts"] = list(S[x["id"]]["evidence"])
    wr(p, d)
