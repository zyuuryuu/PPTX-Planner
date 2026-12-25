"""4回目の通読の重い指摘6件と、題が表に重なる2枚を直す。1回だけ実行した。"""
import glob,copy
exec(open('work/reader_change.py').read().split("APEX=")[0])
S=rd('01-sources.yaml');L=S if isinstance(S,list) else next(v for v in S.values() if isinstance(v,list))
x=copy.deepcopy(next(x for x in L if x['id']=='F336'));x.update(id='F337',statement='政府は2025年8月に、北朝鮮のIT労働者が日本人になりすまし、日本企業などの仲介サイトで業務を受注した事例を確認したと公表した',source='警察庁ほか 注意喚起（IT労働者）',locator='https://www.mofa.go.jp/mofaj/files/100895563.pdf',as_of='2025-08-27',quote='北朝鮮 IT 労働者が日本人になりすまして、日本企業等が提供する業務の受発注のためのオンラインのプラットフォーム');L.append(x);wrh('01-sources.yaml',S)
R=[('2027年も、中国系が境界の機器を通じて日本の組織へ侵入する確度は、やや高い','中国系の日本への侵入が、2027年も公表される確度は、やや高い'),
('2027年も、北朝鮮系が採用や開発者を通じて日本の組織へ侵入する確度は高い','北朝鮮系の日本への侵入が、2027年も公表される確度は高い'),
('日本に及ぶ見込みが大きい侵入の入口は、境界の機器と、採用と開発者である','日本への侵入が見込まれる入口は、境界の機器と、採用と開発者である'),
('予測は、通説に沿えば当たりやすいとの調査があるが、根拠の統計は見つかった事案に限られる','的中率の調査は査読がなく、事案の統計は見つかった分に限られる'),
('どちらの入口も、日本で例が公表され、Googleも前回の予測で挙げていた','どちらの入口も、日本で例が公表されている。確度は、中国系がやや高い、北朝鮮系が高い'),
('イラン系に関する事実と予測','イラン系に関する予測')]
hit=dict.fromkeys([a for a,_ in R],0)
for p in glob.glob('0[0-7]*.yaml')+glob.glob('07-slides/*.yaml'):
    s=o=open(p).read()
    for a,c in R:hit[a]+=s.count(a);s=s.replace(a,c)
    if s!=o:open(p,'w').write(s)
assert all(hit.values()),hit
M={'ch4-s3':['F007'],'ch4-s6':['F337'],'ch3-s4':['F207'] if 0 else []}
for p,k in(('04-storyline.yaml','evidence'),('05-proof.yaml','facts')):
    d=rd(p);X=d if isinstance(d,list) else next(v for v in d.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'id' in v[0])
    for x in X:x.get('id') in M and x[k].extend(f for f in M[x['id']] if f not in x[k])
    wrh(p,d)
def ed(c,sl,ch):
    p=f'07-slides/{c}.yaml';d=rd(p);X=d if isinstance(d,list) else d['slides'];x=next(x for x in X if x['id']==sl)
    for (lab,n),t in ch.items():[y for y in x['body']['data'] if y['label']==lab][n]['text']=t
    for f in M.get(sl,[]):
        if f not in x['sources']:x['sources'].append(f)
    wrh(p,d)
ed('ch1','ch1-s3',{('予測C / 予測',0):'中国系の日本への侵入が公表される',('予測E / 予測',0):'北朝鮮系の日本への侵入が公表される',('予測D / 予測',0):'日本の重要インフラの停止が公表される'})
ed('ch3','ch3-s4',{('予測B / 反対の証拠',0):'発見と悪用が自動の事例、人の介入がないとする民間の報告、完全な自律に近づくとの推測'})
ed('ch4','ch4-s3',{('予測C / 推論',0):'公表のある年とない年が半々である。中国系の脆弱性の悪用は2026年の共同勧告でも続くため、五分五分より上げ、やや高いとした。'})
ed('ch4','ch4-s6',{('予測E / 根拠の事実',0):'2024年に、Gincoの従業員への接触が公表された（報道による）。2025年に、日本人を装うIT労働者の受注が公表された。',
 ('予測E / 根拠の事実',1):'2026年に、IT技術者を狙う北朝鮮のWaterPlumが、日本でも端末をマルウェアに感染させたと公表された',
 ('予測E / 推論',0):'3年続けて公表されたため、公表のない年がある予測Cより高くした。受注も、データに触れる立場を得るため侵入に数えた。'})
ed('ch4','ch4-s11',{('予測C / 過去の例',0):'日本で公表。ない年もある',('予測C / 不確かな点',0):'公表が毎年ではない',('予測E / 過去の例',0):'日本で3年続けて公表',
 ('比べ方',0):'点数は計算していない。予測Gは、戦争が続く場合だけの確度である。予測Hは、対立が終わる場合も含むため低くした。予測Dを支えるESETの予測は、中国系だけを対象とする。'})
ed('ch5','ch5-s3',{('重点として追う（提案）',0):'予測CとE。Cは狙われる機器の種類、Eは近づく経路を、この資料の例と四半期ごとに比べる。'})
ed('ch6','ch6-s1',{('予測C / 予測',0):'中国系の侵入が日本で公表される',('予測C / 兆候',0):'9月末まで、該当する侵入の公表がない',('予測E / 予測',0):'北朝鮮系の侵入が日本で公表される',('予測E / 兆候',0):'9月末まで、該当する事案の公表がない'})
