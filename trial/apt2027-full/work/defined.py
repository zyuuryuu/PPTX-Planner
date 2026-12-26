"""語の定義の場所(defined_in)を、本文に初めて出るスライドに付け替える。"""
import yaml
D='trial/apt2027-full/'
T=yaml.safe_load(open(D+'terms.yaml'));S=[]
for c in ['ch%d'%i for i in range(1,12)]+['appendix']:S+=yaml.safe_load(open(D+f'07-slides/{c}.yaml'))
body=lambda s:' '.join((d.get('label')or'')+' '+d['text'] for d in s['body']['data'])
full=lambda s:' '.join([s['title'],s.get('point')or'',body(s)])
for t in T['terms']:
    if t.get('defined_in'):
        f=next((s['id'] for s in S if t['term'] in body(s)),None) or next((s['id'] for s in S if t['term'] in full(s)),t['defined_in'])
        if f!=t['defined_in']:print(t['term'],t['defined_in'],'→',f)
        t['defined_in']=f
yaml.safe_dump(T,open(D+'terms.yaml','w'),allow_unicode=True,sort_keys=False,width=1000)
