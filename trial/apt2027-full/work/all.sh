#!/bin/bash
# 台帳から順に作り直す
D=trial/apt2027-full
(cd $D && python3 work/build_sources.py >/dev/null && python3 work/design.py >/dev/null) && python3 $D/work/sync.py && python3 tools/proof_brief.py $D --join >/dev/null
