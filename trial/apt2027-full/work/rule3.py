"""2回目の通読の指摘に、採否を書く。"""
import yaml,functools
D='trial/apt2027-full/';p=D+'rulings.yaml';R=yaml.safe_load(open(p))
OK='通読の指摘どおりか、同じ趣旨で直した(work/edit8.py、work/toc.py、work/fix.py、02-claims.yaml)'
REJ={'main-reader--2#22':'見出しは、報告された例の名前(攻撃者か移る先)を示す。攻撃者の名前が出典にない例があり、そろえられない',
'skeptic--2#4':'何も述べない場合も当たりに数えることと、条件が緩いことを、確度の高さとともに本文で示している。機関の独立は、出典で確かめていないため書かない',
'skeptic--2#11':'対象が APT に限らない侵入であることは、ch5-s1 と ch5-s3 の本文で断っている。要点の長さの上限を守る',
'skeptic--2#14':'予測は8件と依頼者が承認した。人が関わる AI の利用は、第4章で事実として扱い、予測にはしない'}
rec=functools.lru_cache(None)(lambda f:yaml.safe_load(open(D+f+'.yaml'))['findings'])
SEV={'high':'高','medium':'中','low':'低'};used=set()
for r in R:
    if r['decision'] or '--2#' not in r['finding'] or not r['finding'].startswith('runs/'):continue
    f,n=r['finding'].split('#');k=r['finding'][5:];s=rec(f)[int(n)-1]['severity'];r['severity']=SEV.get(s,s)
    if k in REJ:used.add(k);r.update(decision='reject',reason=REJ[k])
    else:r.update(decision='fix',reason=OK)
print(set(REJ)-used)
yaml.safe_dump(R,open(p,'w'),allow_unicode=True,sort_keys=False,width=1000)
