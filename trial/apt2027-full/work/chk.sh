# 工程ごとの検査を同時に流す。使い方: chk.sh 1 3 4 5 7
D=trial/apt2027-full; O=$(mktemp -d)
for i in "$@"; do python3 tools/check.py $D --stage $i --brief >$O/$i 2>&1 & done; wait
for i in "$@"; do echo "== $i"; cut -c1-420 $O/$i; done
