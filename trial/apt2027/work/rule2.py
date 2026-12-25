"""通読、画像の検査、直した版の照合の採否。(決め, 理由)。書いていないものは「直した」。"""
import yaml
D='trial/apt2027/';R=yaml.safe_load(open(D+'rulings.yaml'));C={}
A,J='accept','reject'
X={
'runs/skeptic--1':{8:(A,'2位の入口の割合は、集めた事実にない。兆候を、割合が前の年より下がることに変えて確かめられるようにした')},
'runs/summary-only--1':{2:(A,'通説の意味と、使える予測の範囲は第2章で説明する。要約には章の要点をそのまま載せる決まりである')},
'runs/mid-entry--1':{5:(J,'予測CとDは表の列で分けている。文字だけの抜き出しでは列が見えない'),10:(J,'ch4-s10 の事実の出典は、そのスライドの脚注に示している'),12:(A,'章のまとめは、節の要点を道具が並べる。予測DとFは ch4-s11 と ch1-s3 で一覧にしている'),13:(J,'重点の予測は第5章で示す。目次と章扉から分かる'),14:(A,'章のまとめは、節の要点を並べる決まりである')},
'runs/main-reader--1':{},
'runs/titles-and-points--1':{3:(A,'情勢と制度は、第4章の前提を見直す目安として置く。本文に使い方を書いた'),4:(A,'日本の例は、ch4-s3 の本文で示す'),6:(A,'出典の語(ネットワーク機器)に合わせた。ch1-s1 で、境界の機器の意味を説明している'),7:(A,'他社の予測の検証は、予測の限界を示す材料である。本文で、当たりやすさは示さないと書いた'),8:(A,'通信情報の意味は本文で説明する')},
'runs/main-reader--2':{6:(A,'予測の前提を見直す目安であると本文に書いた。行事が標的になるとの予測はしない'),12:(A,'台湾をめぐる武力の衝突は、予測Cの前提として ch4-s3 に書いた'),13:(A,'公表が遅れることを示す目的で、二つの値を並べた。測り方の違いは本文に書いた'),16:(A,'時期は、集めた事実の範囲で確かめた分だけを書いた。出典の一覧から確かめられる')},
'checks/recheck-facts--all--1':{},
}
def rec(f):
    if f not in C:C[f]=yaml.safe_load(open(D+f+'.yaml'))
    return C[f]
F=rec('checks/recheck-facts--all--1')['results']
for n,x in enumerate(F,1):
    if x.get('verdict')=='fail':
        t=(x.get('quote') or '')+(x.get('reason') or '')
        if x['item']=='ch2-s4':X['checks/recheck-facts--all--1'][n]=(A,'限定は、同じスライドの本文と脚注にある')
        if x['item']=='ch4-s2':X['checks/recheck-facts--all--1'][n]=(J,'出典の共同勧告 AA24-038A の題が、中国の攻撃者による米国の重要インフラへの侵入である。台帳の文が省いていた')
c={}
for r in R:
    if r.get('decision'):continue
    f,n=r['finding'].split('#');n=int(n);d=rec(f)
    g=(d['findings'] if 'findings' in d else d['results'])[n-1]
    dec,why=X.get(f,{}).get(n,('fix','指摘のとおり直した(D008、D009、work/edit10〜17.py)'))
    r.update(decision=dec,severity=g.get('severity') or '中',reason=why);c[dec]=c.get(dec,0)+1
h=open(D+'rulings.yaml').readline()
open(D+'rulings.yaml','w').write((h if h.startswith('#') else '')+yaml.safe_dump(R,allow_unicode=True,sort_keys=False,width=3000));print(c)
