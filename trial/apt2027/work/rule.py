"""指摘の採否を、設計セッションの判断で書く。決めは (検査, 項目) ごとの表にある。"""
import yaml
D='trial/apt2027/'
R=yaml.safe_load(open(D+'rulings.yaml'));C={}
def get(fi):
    f,n=fi.split('#')
    if f not in C:C[f]=yaml.safe_load(open(D+f+'.yaml'))
    return C[f]['results'][int(n)-1]
NEED='依頼は攻撃者全体の動向の予測であり、章の要点を支えなくても、範囲を示すために要る'
REJ={('K03-19',None):NEED,('K04-25','ch4-s2'):'潜伏の長さは、公表が遅れることと、見つけにくさの根拠として要る',
('K02-11','C2'):'出典の「可能性は低い」は現れることを含む評価で、この予測は、より狭い「主流になる」を対象とする。前提に理由を書き、この資料の判断と示した',
('K03-09','ch3-1'):'同上。「ごく低い」は、主流になることについてのこの資料の判断である',('K04-22','ch3-1'):'ch3-s4 の本文が、確度と理由を述べる',
('K05-05','ch4-s1'):'実在する網の構成でなく、勧告の内容を分けて示す考え方の図である。本文にもそう書いた',
('K05-13','ch2-s5'):'二つの中央値の比較で要点を示すため、項目の比較のままとする',('K05-13','ch4-s2'):'二つの調査の値を並べて示すため、項目の比較のままとする',
('K05-15','ch2-s3'):'出典の予測の分け方に従って並べた',('K05-15','ch2-s5'):'一部であることを、ラベルに「全体のうち」と書いて示した'}
for s in('ch2-s1','ch4-s6','ch4-s8','ch5-s1','ch5-s2','ch5-s5','ch6-s1','ch6-s2'):REJ[('K05-14',s)]='根拠の限界、反論への答え、別の期限を示すため、同じスライドに要る'
CH={('check-chapter-points','ch2-s4'):'条件は脚注の限定と、本文の「調査の方法」に書いてある',('check-chapter-points','ch2-s5'):'統計の遅れはこの資料の判断で、「提案」の印と本文で示した',
('check-chapter-points','ch5-s1'):'要点は主な3件を述べ、APT-C-60は本文の表に示した',
('inspect-chapter','ch3-s3','K07-26'):'反対の順に見える値を、時間の順で確かめられるように残す',
('inspect-chapter','ch1-s1','K07-14'):'本文に「件数は示されていない」を足した',}
cnt={}
for r in R:
    f=r['finding'].split('/')[1];t=f.split('--')[0];g=get(r['finding']);k=g['check'];it=g.get('item') or '';sl=r.get('slide') or it
    why=REJ.get((k,None)) or REJ.get((k,it.split(' ')[0]))  if not t.startswith(('inspect-chapter--','check-')) else None
    if t=='inspect-chapter':why=None
    dec='reject' if why else 'fix'
    if t in('check-chapter-points','inspect-chapter'):
        w=CH.get((t,sl)) or CH.get((t,sl,k))
        if w: why=w;dec='fix' if '足した' in w else 'reject'
    if not why:
        why={'inspect-sources':'事実の文、引用、限定を出典に合わせて書き直した','inspect-claims':'根拠の事実を足し、主張と答えを根拠の範囲に狭めた','inspect-chapters':'章と節の要点を、答えの範囲と限定に合わせて直した','inspect-storyline':'題か要点を、根拠と問いに合わせて直した','inspect-proof':'主張の種類、関係、軸か、見せる事実を直した','check-chapter-points':'題か要点を、事実の対象と条件に合わせて直した','inspect-chapter':'本文の帰属、時期、対象か条件を直した'}[t]
    r['decision']=dec;r['reason']=why
    r['severity']='高' if k in('K01-08','K01-10','K02-04','K02-11','K04-19','K07-13','K07-14') else '中' if k in('K07-15','K02-03','K02-22','K03-09','K04-20','K04-21') else '低'
    cnt[dec]=cnt.get(dec,0)+1
h=open(D+'rulings.yaml').readline()
open(D+'rulings.yaml','w').write(h+yaml.safe_dump(R,allow_unicode=True,sort_keys=False,width=2000));print(cnt)
