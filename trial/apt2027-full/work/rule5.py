"""4回目の通読と、画像の検査の指摘に、採否を書く。"""
import yaml, functools
D = 'trial/apt2027-full/'; p = D + 'rulings.yaml'; R = yaml.safe_load(open(p))
rec = functools.lru_cache(None)(lambda f: yaml.safe_load(open(D + f + '.yaml')))
NO = {"ch9-s4": "題は承認済みで、別の攻撃の報告であることは本文の注意で断っている(1回目の通読の同じ指摘と同じ扱い)", "ch10-s8": "分け方は仮の目安であることと、入口が示されていないことを、同じスライドに書いている", "appendix-cover": "付録の扉で、中身がないのは意図どおりである"}
n = 0
for r in R:
    if r['decision'] or not r['finding'].startswith(('runs/main-reader--4#', 'checks/inspect-finished-images')): continue
    f, i = r['finding'].split('#'); d = rec(f); row = (d.get('findings') or d.get('results'))
    r['severity'] = r.get('severity') or '低'
    if f.startswith('runs'): r['severity'] = row[int(i) - 1]['severity']
    r.update(decision='reject' if r['slide'] in NO else 'fix', reason=NO.get(r['slide']) or '指摘どおりか、同じ趣旨で直した(work/edit11.py、work/edit12.py、work/edit13.py)'); n += 1
yaml.safe_dump(R, open(p, 'w'), allow_unicode=True, sort_keys=False, width=1000); print(n, sum(not r['decision'] for r in R))
