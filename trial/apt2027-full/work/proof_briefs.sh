#!/bin/bash
# 立証の設計の作業票を作り、執筆への申し送り(07-notes.yaml)を末尾に足す。予測の中身を、立証の設計と原稿でそろえるため
D=trial/apt2027-full
for c in ch1 ch2 ch3 ch4 ch5 ch6 ch7 ch8 ch9 ch10 ch11 appendix; do
python3 tools/proof_brief.py $D --chapter $c --out $D/work/proof/brief-$c.yaml --split >/dev/null
python3 - $D $c <<'P'
import sys, yaml
d, c = sys.argv[1:]
n = yaml.safe_load(open(f"{d}/07-notes.yaml"))
with open(f"{d}/work/proof/brief-{c}-1.yaml", "a") as f:
    f.write("# 予測の中身と、載せる事項の決まり。show は、この決まりに合わせる\n" + yaml.safe_dump({"notes_to_writer": n["all"] + n.get(c, [])}, allow_unicode=True, width=1000))
P
done
