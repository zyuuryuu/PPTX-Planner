#!/bin/bash
# 台帳から資料までを作り直し、工程1から7の検査で不合格のものを出す
D=trial/apt2027-full
bash $D/work/all.sh; for s in "defined.py" "allow_words.py 1 2 3 4" "accept.py"; do python3 $D/work/$s >/dev/null; done
python3 tools/finish.py seal $D | cut -c1-100; python3 tools/finish.py build $D 2>&1 | tail -2
bash $D/work/chk.sh 1 3 4 5 7 2>&1 | grep -A8 不合格 | grep -v "KX-10\|体言止め\|K07-53\|語句の抜け" | cut -c1-260
