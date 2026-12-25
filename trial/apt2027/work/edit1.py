"""執筆の報告を受けて、上流の事実と、原稿の足りない中身を直す(執筆の下書きは work/chapter-draft/ に残す)。"""
import yaml,glob
D='trial/apt2027/'
p=D+'work/build_sources.py';s=open(p).read()
import re
s=re.sub(r's\("F332".*','s("F332","FBIと警察庁などは、TraderTraitorが採用前の試験を装ってGincoの従業員に接触し、その後にDMM Bitcoinの暗号資産を盗んだと発表した","報道による")',s)
s=re.sub(r'(s\("F121".*?)\)\n',r'\1,"国とのつながりは示されていない")\n',s)
s=re.sub(r's\("F213","([^"]*)と定めている"',lambda m:'s("F213","英国政府が使う確率の物差しは、可能性を表す語を7段階に分け、「unlikely」を約25〜35%、「likely」を約55〜75%、「highly likely」を約80〜90%と定めている"',s)
open(p,'w').write(s)
def load(p):
    t=open(p).readline();return (t if t.startswith('#') else ''),yaml.safe_load(open(p))
def save(p,h,d):open(p,'w').write(h+yaml.safe_dump(d,allow_unicode=True,sort_keys=False,width=3000))
def up(f,k):
    h,d=load(D+f);X={x['id']:x for x in d}
    X['ch2-s1'][k]=['F215','F216','F107','F108']
    if k=='evidence':
        X['ch2-s1']['not_copied']=[dict(qualifier=q,reason='要点は推論の手順を述べ、この限定は例の数値に付く。中身の例の行に書く') for q in('Mandiantが調べた事案','Mandiantの推定')]
        X['ch4-s2']['title']='侵入後の潜伏の長さ'
        X['ch5-s5']['point']='公的機関は、採用時と雇用中の本人確認、求人元の確認、社外の選考用コードを会社の端末で扱わない決まりを勧めている'
        X['ch5-s1']['qualifiers'].append('国とのつながりは示されていない')
    else:
        X['ch2-s1']['show']+='。段階ごとに、予測1(脆弱性の悪用が入口の首位を保つ)での当てはめを、Mandiantの調査の値を使って1行ずつ示す'
    save(D+f,h,d)
up('04-storyline.yaml','evidence');up('05-proof.yaml','facts')
_,t=load(D+'terms.yaml');T={x['term']:x for x in t['terms']}
T['Verizon']['defined_in']='ch3-s4';T['諜報']['defined_in']='ch2-s3'
t['terms'].append(dict(id='T-chainalysis',term='Chainalysis',kind='noun',definition='暗号資産の流れを調べる米国の会社',defined_in='ch4-s6',no_definition=None))
save(D+'terms.yaml','',t)
S={}
files={}
for c in range(1,7):
    f=D+f'07-slides/ch{c}.yaml';h,d=load(f);files[f]=d
    for x in d:S[x['id']]=x
L=lambda a,b:dict(label=a,text=b)
d=S['ch1-s1']['body']['data']
i=next(i for i,x in enumerate(d) if 'Ginco' in x['text'])
d[i]['text']='報道によると、FBIと警察庁などは、TraderTraitorが採用前の試験を装ってGincoの従業員に接触したと発表した。TraderTraitorは、暗号資産を狙う北朝鮮系の攻撃者である。Gincoは、暗号資産の管理ソフトを扱う日本企業である。'
d.insert(i,L('採用と開発者から入る侵入 / 公表された例','FBIは、TraderTraitorが、暗号資産企業で開発と運用を担う従業員に、偽の求人を直接送っていると警告している'))
S['ch1-s1']['sources'].append('F321')
x=S['ch2-s1'];x['sources']=['F215','F216','F107','F108'];d=x['body']['data']
ex=['過去の頻度を見る。過去の頻度は、予測する動きと同じ種類の出来事が、過去に起きた割合である。予測1の当てはめ: Mandiantが調べた侵入では、脆弱性の悪用が6年続けて入口の首位だった。',
'変化の要因で上げ下げする。予測1の当てはめ: 悪用は、平均して修正の公開より7日早く始まると、Mandiantが推定している。更新だけでは防ぎにくいため、確度を上げる。',
'反対の証拠を確かめる。予測1の当てはめ: 首位でも割合は{F107}であり、過半ではない。別の入口が首位になる余地があるため、確度を約90%より上げない。',
'前提を確かめる。予測1の当てはめ: 入口の割合が1年で大きくは変わらないことを前提に置く。',
'確度と、外れたと判断する条件を決める。予測1の当てはめ: 確度は高い（約80〜90%）とする。2027年分の統計で首位が別の入口になれば、外れたと判断する。']
for y in d:
    if y['label'].startswith('段階'):y['text']=ex[int(y['label'][2])-1]
x['not_copied']=[dict(qualifier=q,reason='要点は推論の手順を述べ、この限定は例の数値に付く。中身の例の行に書く') for q in('Mandiantが調べた事案','Mandiantの推定')]
d=S['ch2-s3']['body']['data'];d.insert(0,L('用語 / 諜報','国家の利益のために、情報をひそかに集める活動'))
def after(i,frag,a,b):
    d=S[i]['body']['data'];k=max(j for j,y in enumerate(d) if frag in y['label']);d.insert(k,L(a,b))
after('ch4-s3','予測3 / この資料の予測','予測3 / 推論','日本での侵入の公表と、2社の予測が同じ向きを示すため、確度を高いとした')
after('ch4-s3','予測4 / この資料の予測','予測4 / 推論','この資料が集めた事実には、国家の関与する破壊で日本の重要インフラが止まった例がない。破壊より諜報を重視するとの予測もあるため、確度をごく低いとした。')
d=S['ch4-s6']['body']['data']
for y in d:
    if y['label']=='予測5 / この資料の予測':y['text']='北朝鮮系が2027年に採用と開発者から日本の組織へ侵入する確度は、高い（約80〜90%）'
after('ch4-s6','予測5 / この資料の予測','予測5 / 推論','採用の試験と仕事の受注を装う手口が、日本で既に確認されているため、確度を高いとした')
after('ch4-s6','予測6 / この資料の予測','予測6 / 推論','2026年からBinanceの1件を除いた額と、2025年の額が、どちらも10億ドルを上回るため、確度を高いとした')
for y in d:
    if 'Chainalysis' in y['text']:y['text']+='。Chainalysisは、暗号資産の流れを調べる米国の会社である。';y['text']=y['text'].replace('下回ること。C','下回ること。C')
after('ch4-s8','予測7 / この資料の予測','予測7 / 推論','反対の予測は優先の順番についてのもので、攻撃が止まるとは述べていないため、確度を高いとした')
after('ch4-s9','予測8 / この資料の予測','予測8 / 推論','米国での悪用と他社の予測は同じ向きを示す。前提とする対立の行方は変わりやすいため、確度をやや高いにとどめた。')
S['ch4-s2']['title']='侵入後の潜伏の長さ'
S['ch5-s5']['point']='公的機関は、採用時と雇用中の本人確認、求人元の確認、社外の選考用コードを会社の端末で扱わない決まりを勧めている'
S['ch5-s1']['qualifiers'].append('国とのつながりは示されていない')
for y in S['ch5-s1']['body']['data']:
    y['text']=y['text'].replace('国とのつながりは、公表の文書で示されていない。','国とのつながりは、JPCERT/CCの公表で示されていない。')
for y in S['ch5-s2']['body']['data']:
    if y['label']=='入口 / TraderTraitor':y['text']='暗号資産の管理ソフトを扱う日本企業、Gincoの従業員。その後に、DMM Bitcoinの暗号資産が盗まれた。'
R=[('脆弱性の悪用が入口の首位を保つ','別の入口の割合が、脆弱性の悪用の割合に近づく。元の値は、2025年の{F107}である。','Mandiantの「M-Trends」','点検の順番を、割合の増えた入口に合わせて変える'),
('自律した攻撃が主流になる','人の介入のない攻撃の報告が、複数の機関に広がる','GoogleとNCSCの報告','検知と対応の自動化の計画を早める'),
('中国系が境界の機器から日本の組織へ侵入する','境界の機器の悪用について、国内の注意喚起が出る','警察庁とJPCERT/CCの注意喚起','該当する機器を探し、更新を前倒しする'),
('日本の重要インフラを止める破壊が公表される','重要インフラへの長い潜伏が、日本でも公表される','警察庁とJPCERT/CCの注意喚起','停止を想定した訓練を前倒しする'),
('北朝鮮系が採用と開発者から日本の組織へ侵入する','採用や受注を装う新しい手口が公表される','警察庁とFBIの注意喚起','本人確認の手順を改める'),
('北朝鮮系の窃取額が10億ドル以上になる','大規模な窃取が公表される。元の値は、2026年の74.1億ドルである。','TRM LabsとChainalysisの集計','暗号資産を扱う部門に、偽の求人の手口を知らせる'),
('ロシア系がウクライナの組織への攻撃を続ける','西側の物流企業への攻撃の公表が増える','米欧などの共同勧告','欧州の拠点を点検する'),
('イラン系が産業用の制御装置への攻撃を続ける','制御装置の悪用が、米国の外でも公表される','米欧などの共同勧告','産業用の制御装置が、インターネットに露出していないかを点検する')]
d=[L('表の位置づけ','兆候、確認先、対応は、全てこの資料の提案である。兆候は、予測が当たるか外れるかを示す、早めの変化である。')]
for n,(a,b,c,e) in enumerate(R,1):
    d+= [L(f'予測{n} / 予測',a),L(f'予測{n} / 兆候',b),L(f'予測{n} / 確認先',c),L(f'予測{n} / 兆候が出たときの対応',e)]
S['ch6-s1']['body']['data']=d;S['ch6-s1']['sources']=['F107','F009','F021','F331']
for f,d in files.items():save(f,'',d)
save(D+'07-slides/appendix.yaml','',[dict(id='ap-s1',status='done',title='攻撃者を特定する判断の確かさ',point='攻撃者の特定は、手口や基盤などの指標に基づく判断であり、確度を付けて公表された例がある',qualifiers=[],not_copied=[],provenance='cited',body=dict(type='text',data=[
L('判断に使う指標','米国の情報機関は、攻撃者を特定する指標に、手口、基盤、マルウェア、意図、外部の組織が見つけた指標の五つを挙げている'),
L('確度を付けて公表された例','英国のNCSCは、2021年に議員のメールを偵察したのは、ほぼ確実にAPT31だと評価した。APT31は、中国系とされる攻撃者である。'),
L('この資料での扱い','攻撃者の名前は、公表した機関の判断のとおりに書いた。この資料では、攻撃者を独自に特定していない。')]),sources=['F027','F028'])])
