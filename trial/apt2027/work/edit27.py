"""edit26 の後の収まりを直す。1回だけ実行した。"""
import glob
def r(ps,a,b):
    n=0
    for p in ps:
        s=open(p).read();n+=s.count(a)
        if a in s:open(p,'w').write(s.replace(a,b))
    assert n,a
A=glob.glob('0[0-7]*.yaml')+glob.glob('07-slides/*.yaml')
r(A,'予測は、四半期ごとに兆候を確かめて確度を見直し、年が終わった後に当たり外れを決める','確度は四半期ごとに見直し、当たり外れは年が終わった後に決める')
S=['07-slides/ch6.yaml']
r(S,'主流との評価がある','評価がある');r(S,'ウクライナへの攻撃の例がある','攻撃の例がある');r(S,'制御装置への攻撃の例がある','攻撃の例がある')
r(S,'ロシア系が攻撃を続ける','ウクライナへの攻撃が続く');r(S,'イラン系が攻撃を続ける','制御装置への攻撃が続く')
import re
s=open('07-slides/ch1.yaml').read();m=re.search(r'2027年を対象とする、この資料の判断である。.*',s);print(m[0])
open('07-slides/ch1.yaml','w').write(s.replace(m[0],'2027年を対象とする、この資料の判断である。Aの侵入は、APTに限らない。Gは、戦争が続く場合に限る。'))
