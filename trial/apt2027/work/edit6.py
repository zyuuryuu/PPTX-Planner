"""組み替えの後の、機械の検査の指摘を直す。"""
import yaml
exec(open('work/reader_change.py').read().split("APEX=")[0])
def sub(p,m):
    s=open(p).read()
    for a,b in m.items():
        if a not in s:print('ない',p,a[:40])
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('03-chapters.yaml',{'point: 2027年も日本の組織に及ぶ確度が高いのは':'point: 日本の組織に及ぶ確度が高いのは','2028年に当たり外れを採点する':'期間の終わりに当たり外れを採点する','過去の例の有無と前提の崩れやすさで分かれた':'過去に例があるかと、前提の崩れやすさで分かれた'})
t=rd('04-storyline.yaml');S={x['id']:x for x in t}
S['ch4-s10']['evidence']=['F001','F331','F321','F325','F015','F018','F021','F201','F202']
S['ch4-s11']['evidence']=['F331','F325','F009','F202','F308','F021','F230','F201','F213']
x=S['ch5-s3'];x['evidence']=['F021','F202','F325','F331','F332','F213'];nc=x['not_copied']+[dict(qualifier=q,reason='要点は予測の分類を述べ、この限定は本文の該当する行に書いた') for q in x['qualifiers']];x['not_copied']=nc;x['qualifiers']=[]
x['point_from']='section';x.pop('point')
wrh('04-storyline.yaml',t)
p=rd('05-proof.yaml')
for q in p:
    if q['id'] in('ch4-s10','ch4-s11','ch5-s3'):q['facts']=S[q['id']]['evidence']
wrh('05-proof.yaml',p)
a=rd('work/answers/restore-point-from-proof.yaml')
print(type(a),str(a)[:200])
def e(c,m,extra=None):
    f=f'07-slides/ch{c}.yaml';d=rd(f);X={x['id']:x for x in d}
    for (s,i),v in m.items():X[s]['body']['data'][i]['text' if not isinstance(v,tuple) else 'label']=v if isinstance(v,str) else v[0]
    if extra:extra(X)
    wr(f,d)
W='2027年も日本の組織に及ぶ確度は、高い（約80〜90%）'
def ch1(X):X['ch1-s1']['sources']=X['ch1-s1']['sources']+['F213']
e(1,{('ch1-s1',0):W,('ch1-s1',3):W,('ch1-s1',6):'TraderTraitorは、採用前の試験を装ってGincoの従業員に接触した（報道による）。Gincoは、暗号資産の管理ソフトを扱う。'},ch1)
S['ch1-s1']['evidence'].append('F213');wrh('04-storyline.yaml',t)
p=rd('05-proof.yaml')
for q in p:
    if q['id']=='ch1-s1':q['facts'].append('F213')
wrh('05-proof.yaml',p)
e(2,{('ch2-s3',16):'左の二つを比べた、この資料の判断である。「確かめられない」は、挙げた事実だけでは分からないことを示す。'})
e(3,{('ch3-s4',0):'Mandiantが2025年に調べた侵入で、脆弱性の悪用は入口の32%を占め、6年続けて首位だった。米国の会社Verizonの調査でも、侵害の31%を占めた。'})
def ch4(X):
    for i in('ch4-s10','ch4-s11'):X[i]['sources']=S[i]['evidence']
e(4,{('ch4-s6',7):'TRM Labsの集計では、2025年が18.2億ドル、2026年が74.1億ドルである（12月7日まで、報道による）。2026年のうち63.6億ドルは、Binanceの分である。',
('ch4-s3',8):'反対の材料に、Volt Typhoonの標的は通常の諜報と合わない、という米国の政府機関の評価がある（高い確信度）',
('ch4-s11',16):'2025年と2026年に超過',('ch4-s11',18):'大規模な窃取の有無で、額が変わること'},ch4)
def ch5(X):
    y=X['ch5-s3'];y['sources']=S['ch5-s3']['evidence'];y['qualifiers']=[];y['not_copied']=nc;y['point_from']='section';y.pop('point',None)
e(5,{('ch5-s3',2):'予測G: ロシア系によるウクライナの組織への攻撃（戦争が続く間）。根拠は、ESETの予測と米欧などの共同勧告である。'},ch5)
e(6,{('ch6-s1',2):'別の入口が、脆弱性の悪用に近づく（元の値は、2025年の32%）',('ch6-s1',10):'境界の機器を悪用した侵入に、国内の注意喚起が出る',
('ch6-s2',1):'8件の予測について兆候を確かめ、確度を見直す',('ch6-s2',3):'予測Aは「M-Trends」で、予測FはTRM LabsとChainalysisの集計で採点する。予測Bは、複数の機関が出す報告で採点する。',
('ch6-s2',4):'当たり外れを確度ごとに数え、次の予測で過去の頻度として使う'})
e(6,{('ch6-s2',3):('採点 / 集計の公表後（2028年）',)})
