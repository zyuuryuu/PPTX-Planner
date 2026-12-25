"""組み立ての一覧(work/gen/layout.txt)から、仕上げのコード finish/chN.py を書く。使い方: リポジトリの直下で mkfin.py [章の番号 ...]"""
import re,sys
sys.path.insert(0,'tools')
import finish
D='trial/ngfw-full/'
rev={e['id']:e['rev'] for e in finish.entries(D)}
S={}
for l in open(D+'work/gen/layout.txt'):
    m=re.match(r'(ch(\d+)-s(\d+)) (.+)',l.rstrip('\n'))
    if m: S.setdefault(int(m[2]),{})[int(m[3])]=m[4]
for n in map(int,sys.argv[1:] or S):
    o=[f'"""第{n}章の組み立て。work/gen/layout.txt から書いた。"""','from blocks import *','']
    ids=[i for i in rev if re.match(rf'ch{n}-',i)]
    for i in ids:
        f=i.split('-')[1]
        if f=='cover': o+=['','def cover_(prs, d):','    cover(prs, d)','']
        elif f=='summary': o+=['','def summary_(prs, d):','    shut(prs, d)','']
        else:
            c=S[n].get(int(f[1:]))
            if not c: continue
            o+=['',f'def {f}(prs, d):','    k = K(prs, d)',*['    '+x.strip() for x in c.split(' ;; ')],'']
    o+=['','SLIDES = {']
    for i in ids:
        f=i.split('-')[1]
        if f[0]=='s' and f[1:].isdigit() and int(f[1:]) not in S[n]: continue
        o.append(f'    "{i}": ("{rev[i]}", {f+"_" if not f[1:].isdigit() else f}),')
    o+=['}','']
    open(f'{D}finish/ch{n}.py','w').write('\n'.join(o))
