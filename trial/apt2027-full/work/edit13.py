"""ch5-s6 の確度の決め方を、確度の行にまとめ、ch9-s8 の行の間を詰める。1回だけ実行する。"""
import pathlib, re
W = pathlib.Path(__file__).parent
exec(compile((W / "edit1.py").read_text().split('rep("ch1-s1"')[0], __file__, "exec"))
drop("ch5-s6", 4)
X["ch5-s6"]["body"]["data"][1]["text"] = "高い以上（約80%以上）。主流になることは、現れることより条件が厳しいためである。"
for p, d in F.items(): p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000))
p = W.parent / "finish/layout.txt"; t = p.read_text()
a = '("事実", None, [3]), ("判断", None, [4]), ("事実", None, [5]), ("判断", None, [6]), ("判断", None, [7]), ("提案", None, [8]), ("提案", None, [9]), ("提案", None, [10])'
b = '("事実", None, [3]), ("事実", None, [4]), ("判断", None, [5]), ("判断", None, [6]), ("提案", None, [7]), ("提案", None, [8]), ("提案", None, [9])'
L = t.split("\n")
for i, l in enumerate(L):
    if l.startswith("ch5-s6 "): assert a in l; L[i] = re.sub(r" @\w+", "", l.replace(a, b), count=1)
    if l.startswith("ch9-s8 "): L[i] = re.sub(r" @\w+", "", l.replace("gap=.05", "gap=.02"), count=1)
p.write_text("\n".join(L))
