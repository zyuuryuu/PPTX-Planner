"""3回目の通読の指摘と、残りの採否を書く。"""
import yaml,functools
D='trial/apt2027-full/';p=D+'rulings.yaml';R=yaml.safe_load(open(p))
rec=functools.lru_cache(None)(lambda f:yaml.safe_load(open(D+f+'.yaml'))['findings'])
for r in R:
    if not r['decision'] and r['finding'].startswith('runs/main-reader--3#'):
        f,n=r['finding'].split('#');r.update(severity=rec(f)[int(n)-1]['severity'],decision='fix',reason='通読の指摘どおりか、同じ趣旨で直した(work/edit9.py、work/toc.py)')
yaml.safe_dump(R,open(p,'w'),allow_unicode=True,sort_keys=False,width=1000)
