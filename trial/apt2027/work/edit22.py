import yaml
exec(open('work/reader_change.py').read().split("APEX=")[0])
for p,k in(('04-storyline.yaml','evidence'),('05-proof.yaml','facts'),('07-slides/ch4.yaml','sources')):
    d=rd(p);X=d if isinstance(d,list) else next(v for v in d.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'id' in v[0])
    x=next(x for x in X if x['id']=='ch4-s11');x[k]=[f for f in x[k] if f!='F334'];wrh(p,d)
p='07-slides/ch4.yaml';s=open(p).read()
a='どの国系にも、破壊で日本の重要インフラが止まった例が見つからないため、ごく低いとした';assert a in s
open(p,'w').write(s.replace(a,'破壊で日本の重要インフラが止まった例は、どの国系にも見つからない。このため、ごく低いとした。'))
