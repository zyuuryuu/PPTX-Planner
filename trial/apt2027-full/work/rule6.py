"""直した13枚の読み直し(5回目)の指摘に、採否を書く。"""
import yaml
D = 'trial/apt2027-full/'; p = D + 'rulings.yaml'; R = yaml.safe_load(open(p)); f = yaml.safe_load(open(D + 'runs/main-reader--5.yaml'))['findings']
for r in R:
    if not r['decision'] and r['finding'].startswith('runs/main-reader--5#'):
        r.update(severity=f[int(r['finding'].split('#')[1]) - 1]['severity'], decision='fix', reason='指摘どおりか、同じ趣旨で直した(work/edit14.py)。ch5-s6 の食い違いは、ch5-s5 の側を直した')
yaml.safe_dump(R, open(p, 'w'), allow_unicode=True, sort_keys=False, width=1000)
