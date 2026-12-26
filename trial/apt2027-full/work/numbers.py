"""本文と要点の数のうち、そのスライドの根拠の事実(文、限定、時点、出典)に見つからない数を挙げる。
引数に --accept を付けると、残りが確かめ済みの種類だけのとき、style.yaml に理由つきの受け入れを書く。"""
import yaml,re,sys,unicodedata,subprocess
D='trial/apt2027-full/'
SR=yaml.safe_load(open(D+'01-sources.yaml'));SR=SR if isinstance(SR,list) else next(v for v in SR.values() if isinstance(v,list))
B={f['id']:unicodedata.normalize('NFKC',' '.join(str(v) for v in f.values())) for f in SR}
num=re.compile(r'\d+(?:,\d{3}(?!\d))*(?:\.\d+)?')
def nums(t):
    t=unicodedata.normalize('NFKC',t);t=re.sub(r'\{[^}]*\}','',t);return [m[0].lstrip('0') or '0' for m in num.finditer(t)]
S={}
for c in ['ch%d'%i for i in range(1,12)]+['appendix']:
    for s in yaml.safe_load(open(D+f'07-slides/{c}.yaml')):S[s['id']]=(c,s)
if __name__=='__main__':
    for i,(c,s) in S.items():
        have=set(nums(' '.join(B.get(f,'') for f in s.get('sources')or[])))
        for n,d in enumerate(s['body']['data']):
            for k in('label','text'):
                t=d.get(k)or'';bad=[x for x in nums(t) if x not in have]
                if bad:print(i,n,k,bad,t[:90])
