# 計画(plan.txt)と収集した事実から、工程0〜4の成果物を作る。リポジトリの根で実行する
import yaml,re,subprocess
R='trial/ngfw-full/';O='trial/ngfw/'
L=lambda p:yaml.safe_load(open(p))
def W(p,o): yaml.safe_dump(o,open(R+p,'w'),allow_unicode=True,sort_keys=False,width=1000)
def space(t):
    # 和文と英数字の間に空白を入れる(30枚の版と同じ表記)
    J='[ぁ-んァ-ヶ一-龠々ー]'
    t=re.sub(f'({J})(?=[A-Za-z0-9])',r'\1 ',t); t=re.sub(f'([A-Za-z0-9%])(?={J})',r'\1 ',t)
    t=re.sub(r'(?<![A-Za-z.])([0-9][0-9,.]*%?) (?=[件つ種枚台分秒年月日時週回段層版個])',r'\1',t)
    return re.sub(r'([ぁ-んァ-ヶ一-龠々ー]) (?=[0-9][0-9,.]*[件つ種枚台分秒年月日時週回段層個])',r'\1',t)
# --- 計画
CH=[];cur=None
for l in open(R+'work/gen/plan.txt'):
    p=[x.strip() for x in l.strip().split(' | ')]
    if not l.strip():continue
    if l[0]=='@': CH.append(dict(id=p[0][1:],title=p[1],question=p[2],point=p[3],claim=p[4],secs=[]))
    elif l[0]=='#': CH[-1]['secs'].append(dict(title=p[0][2:],question=p[1],point=p[2],slides=[]))
    else: CH[-1]['secs'][-1]['slides'].append(dict(title=p[0],question=p[1],point=p[2],ev=p[3].split()))
CL={};n={}
for c in CH:
    k=0
    for i,s in enumerate(c['secs'],1):
        s['id']=f"{c['id']}-{i}"; q=c['claim'][1:]; n[q]=n.get(q,0)+1; s['q']=f'Q{q}.{n[q]}'
        for x in s['slides']: k+=1; x['id']=f"{c['id']}-s{k}"
    c['n']=k
use={}
for c in CH:
    for s in c['secs']:
        for x in s['slides']:
            for e in x['ev']: use.setdefault(e,[]).append(s['q'])
# --- 事実
SRC={}
exec(open(R+'work/gen/srcnames.py').read())
_w={'__name__':'wording'}; exec(open(R+'work/gen/wording.py').read(),_w); WORD=_w['fix']
old=L(O+'01-sources.yaml');new=[]
fix={r['id']:r for k in '123' for r in L(f'trial/ngfw-full/work/gen/res{k}.yaml')} if __import__('os').path.exists('trial/ngfw-full/work/gen/res1.yaml') else {}
exec(open(R+'work/gen/factfix.py').read())
for k in 'ABCDEGHJ':
    for f in L(R+f'collect/{k}.yaml'):
        s,ql=f['s'],f.get('qual') or []
        if f['id'] in fix and fix[f['id']].get('直した文'): s,ql=fix[f['id']]['直した文'],fix[f['id']].get('qual') or []
        if f['id'] in FIX: s,ql=FIX[f['id']]
        nm,asof=srcname(f['src'],f['title'])
        u=f['src'] if f['src'].startswith('http') else url(f['src'])
        d=dict(id=f['id'],statement=space(s.rstrip('。')),kind='fact',source=nm,locator=u,as_of=asof,superseded_by=None,quote=f['quote'])
        if not f['src'].startswith('http'): d['source_file']='sources/'+f['src']
        d['qualifiers']=[space(x.rstrip('。')) for x in ql]
        d['qualifiers']=[x for x in d['qualifiers'] if x in d['statement'] and x not in DROPQ]
        d['origin']='Snort' if 'snort.org' in u else 'Cisco'
        new.append(d)
for f in old:
    f=dict(f); f['source']=f['source'].replace('Management Center Device Configuration Guide、7.7 版',_G).replace('Management Center Administration Guide、7.7 版',_A); f.pop('answers');f.pop('stance');f.pop('verified'); new.append(f)
S=[]
for f in sorted(new,key=lambda f:int(f['id'][1:])):
    if f['id'] in OLDFIX: f.update(OLDFIX[f['id']])
    f['statement']=WORD(f['statement']); f['qualifiers']=[WORD(x) for x in f.get('qualifiers') or []]
    if f['id'] not in use: continue
    f['answers']=sorted(set(use[f['id']]),key=use[f['id']].index); f['stance']={'H1':'supports' if f['id'] in('F039','F020','F041') else 'neutral','H2':'contradicts' if f['id']=='F020' else 'neutral','H3':'neutral'}; f['verified']=True; S.append(f)
W('01-sources.yaml',S); F={f['id']:f for f in S}
miss=[e for e in use if e not in F]; assert not miss,miss
# --- 問い
QT={'1':'Firepower と呼ばれる製品は、通信をどう検査し、結果をどこに記録するか','2':'調整を始める前に、何を準備するか','3':'アラートが誤検知かどうかを、どう確認するか','4':'侵入防御の誤検知を減らす方法を、どう選び、どう設定するか','5':'侵入防御以外の機能で起きる誤検知を、どう減らすか','6':'調整した後に、何を確認し、どう維持するか'}
AX={'1':'製品、検査の順、ルール、画面','2':'基本ポリシー、変数、ホスト情報、モード','3':'調べる順、影響レベル、パケットとルール、原因','4':'選び方、対象通信、ルールの動作、件数、自作ルール','5':'機能の種類','6':'適用、戻し方、見直し、例'}
P=[dict(id='Q0',question='検知漏れを増やさずに誤検知を減らすには、どの順で、何を調整すればよいか',parent=None,axis='仕組みの理解、準備、原因の確認、調整の方法、侵入防御のほかの機能、調整の後')]
for q in '123456':
    P.append(dict(id='Q'+q,question=QT[q],parent='Q0',axis=AX[q]))
    for c in CH:
        for s in c['secs']:
            if s['q'].split('.')[0]=='Q'+q: P.append(dict(id=s['q'],question=s['question'],parent='Q'+q,evidence_type='公式の設定ガイド',priority='high',perspective=PERSP.get(s['q']),result='answered' if s['q'] not in DISP else 'disputed'))
W('01-plan.yaml',P)
CLAIM={'C1':'通信は決まった順に検査され、侵入ルールに一致した通信は、侵入イベントとして残る',
'C2':'推奨の基本ポリシー、保護対象のネットワーク、ホスト情報を設定し、検知モードで確認する',
'C3':'誤検知かどうかは件数や影響レベルだけで決めず、一致した理由とパケットから原因を判断する',
'C4':'調整方法ごとの影響を比較し、影響範囲がもっとも狭いものを選ぶ',
'C5':'EVE、ポートスキャン、独自フィードは監視か検出だけで始め、誤った遮断と判定には例外の登録で対処する',
'C6':'検査を大きく変更するときは前後を比較し、戻す手順を用意し、残した設定と例外の登録を定期的に見直す'}
CEV={'C1':['F210','F203','F401','F608'],'C2':['F002','F005','F009','F013'],'C3':['F078','F017','F019','F020','F021'],'C4':['F039','F023','F029','F035','F041'],'C5':['F050','F055','F061','F062'],'C6':['F045','F043','F048','F070']}
def nc(ids,a,why):
    r=[];s=set()
    for f in ids:
        for x in F[f]['qualifiers']:
            if x not in a and x not in s: s.add(x); r.append({'qualifier':x,'reason':why.format(f=f)})
    return r
A=[];carried={}
for c in CH:
    for s in c['secs']:
        ev=[e for f in s['slides'] for e in f['ev']]; ev=sorted(set(ev),key=ev.index)
        d=dict(question=s['q'],answer=s['point']); m=nc(ev,s['point'],'事実 {f} の細部の限定で、答えはその細部を述べない。スライドの中身が述べる')
        if m:d['not_copied']=m
        d['evidence']=ev; carried[s['q']]=sorted({x for e in ev for x in F[e]['qualifiers'] if x in s['point']}); A.append(d)
for q in '123456':
    ks=[a['question'] for a in A if a['question'].split('.')[0]=='Q'+q and '.' in a['question']]
    a=CLAIM['C'+q]; m=[{'qualifier':x,'reason':f'{k} の答えの限定で、この答えはその細部を述べない'} for k in ks for x in carried[k] if x not in a]
    d=dict(question='Q'+q,answer=a); 
    if m: d['not_copied']=list({y['qualifier']:y for y in m}.values())
    d['from']=ks; d['assumes']=[]; A.append(d)
    carried['Q'+q]=sorted({x for k in ks for x in carried[k] if x in a})
ANS='検査の仕組みを理解して準備を整え、原因を確認し、影響範囲がもっとも狭い方法で調整し、変更前後を比較する。侵入防御以外の機能は、監視か検出だけで始めて例外の登録で対処する'
d=dict(question='Q0',answer=ANS); m=[{'qualifier':x,'reason':f'Q{q} の答えの限定で、この答えはその細部を述べない'} for q in '123456' for x in carried['Q'+q] if x not in ANS]
if m:d['not_copied']=m
d['from']=['Q'+q for q in '123456'];d['assumes']=[];A.append(d);W('02-answers.yaml',A)
C=[]
for k,v in CLAIM.items():
    C.append(dict(id=k,statement=v,not_copied=nc(CEV[k],v,'事実 {f} の限定で、この文はその細部を述べない。章のスライドが述べる'),question='Q'+k[1:],evidence=CEV[k],assumes=[],objections=[]))
C[3]['objections']=[dict(objection='信頼する通信なら、検査から外すほうが早いのではないか',response='Fastpath は、後続の検査と処理を全て省略する。信頼でき、効果がない通信に限って使う',evidence=['F023','F026']),dict(objection='しきい値や抑制は全てのポリシーに適用されるため、狭い変更のつもりでも、攻撃のイベントを見落とすのではないか',response='抑制としきい値は、Snort 3 では全てのポリシーに効き、イベントが出ないまま通信が落ちる場合もある。使う前に、減らすものを確認する',evidence=['F035','F036','F037'])]
SUM='誤検知は、原因を確認し、影響範囲がもっとも狭い方法で調整し、変更前後を比較する。EVE（暗号化通信の分析）などの機能は、監視か検出だけで始める'
snc=[{'qualifier':x,'reason':'主張の細部の限定で、要約は手順の順だけを述べる。章のスライドが述べる'} for x in sorted({x for c in C for e in c['evidence'] for x in F[e]['qualifiers'] if x in c['statement'] and x not in SUM})]
W('02-claims.yaml',dict(answer=ANS,summary=SUM,summary_not_copied=snc,hypothesis='H1',axis='読み手の作業の段階(仕組みの理解、準備、原因の確認、侵入防御の調整、ほかの機能の調整、調整の後)',why=[],claims=C,contradictions=[]))
# --- 章
cap={}
chs=[]
for c in CH:
    st=CLAIM[c['claim']]; secs=[]
    for s in c['secs']:
        m=[y for a in A if a['question']==s['q'] for y in a.get('not_copied',[])]
        secs.append(dict(id=s['id'],title=s['title'],point=s['point'],not_copied=[],**{'from':[s['q']]}))
    low={x for s in c['secs'] for f in s['slides'] for e in f['ev'] for x in F[e]['qualifiers'] if x in s['point']}|{x for e in CEV[c['claim']] for x in F[e]['qualifiers'] if x in st}
    chs.append(dict(id=c['id'],kind='body',title=c['title'],question=c['question'],point=c['point'],not_copied=[{'qualifier':x,'reason':'節の要点の限定で、章の要点はその細部を述べない'} for x in sorted(low) if x not in c['point']],claims=[c['claim']],sections=secs,slides=c['n'],slides_reason=WHYN[c['id']]))
    # 節の要点は、スライドの要点が写した限定も引き継ぐ
    for s,o in zip(c['secs'],secs):
        o['not_copied']=[{'qualifier':x,'reason':'スライドの要点の限定で、節の要点はその細部を述べない'} for x in sorted({x for f in s['slides'] for e in f['ev'] for x in F[e]['qualifiers'] if x in f['point'] and x not in s['point']})]
W('03-chapters.yaml',dict(order=dict(conclusion='first',basis='time'),chapters=chs,omitted=[],contradictions=[],objections=[dict(claim='C4',index=0,to='body'),dict(claim='C4',index=1,to='body')]))
# --- ストーリーライン
SL=[];sid={x['title']:x['id'] for c in CH for s in c['secs'] for x in s['slides']}
OBJ={sid['Fastpath を使う条件']:0,sid['抑制後も残る影響']:1}
for c in CH:
    for s in c['secs']:
        for x in s['slides']:
            d=dict(id=x['id'],chapter=c['id'],section=s['id'],question=x['question'],title=x['title'],point=x['point'],qualifiers=[])
            d['not_copied']=[y if y['qualifier'] not in NCR.get(x['title'],{}) else dict(qualifier=y['qualifier'],reason=NCR[x['title']][y['qualifier']]) for y in nc(x['ev'],x['point'],'要点は細部を述べず、中身の文がこの条件を付けて述べている')]
            d['provenance']='cited'; d['from']=[s['q']]; d['evidence']=x['ev']
            if x['id'] in OBJ: d['objection']={'claim':'C4','index':OBJ[x['id']]}
            SL.append(d)
W('04-storyline.yaml',SL)
# --- 状態、場面、仮説、ブリーフ
T=[]
exec(open(R+'work/gen/terms.py').read())
st=[];seen=[];ans=[];last=None
for i,c in enumerate(CH):
    ent=list(seen)
    seen=seen+[t[1] for t in TERMS if t[3] and t[3] in sid and sid[t[3]].startswith(c['id']+'-')]
    nq=CH[i+1]['question'] if i+1<len(CH) else None
    acc=sorted({x['claim'] for x in CH[:i]}); acc2=sorted({x['claim'] for x in CH[:i+1] if x['claim']!=c['claim'] or c is [y for y in CH if y['claim']==c['claim']][-1]})
    acc=[a for a in acc if not any(y['claim']==a for y in CH[i:])]
    st.append(dict(chapter=c['id'],entry=dict(terms=ent,accepted=acc,open_questions=[last] if last else []),exit=dict(terms=seen,accepted=acc2,answered=([last] if last else [])+CONC.get(c['id'],[]),open_questions=[nq] if nq else [])))
    last=nq
W('04-chapter-states.yaml',st)
W('01-hypotheses.yaml',L(O+'01-hypotheses.yaml'))
W('04-scenarios.yaml',SCEN)
b=open(O+'00-brief.md').read()
for x,y in BR: assert b.count(x)==1,x; b=b.replace(x,y)
open(R+'00-brief.md','w').write(b)
sty=open(O+'style.yaml').read()
for x,y in ST: assert sty.count(x)==1,x; sty=sty.replace(x,y)
sty=sty.replace('max_no_chain: 2 ','max_no_chain: 1 ')   # 「AのBのC」を止める(2026-12-25 オーナーの指摘)
sty+=open(R+'work/gen/figure_labels.yaml').read()
open(R+'style.yaml','w').write(sty)
# --- 工程5の骨組み
REL=dict(S='structure',C='contrast-options',B='contrast-before-after',P='process',F='branching-flow',K='causality',L='list',T='statement')
sk=[]
for c in CH:
    r=RELS[c['id']].replace(' ',''); assert len(r)==c['n'],(c['id'],len(r),c['n'])
    i=0
    for s in c['secs']:
        for x in s['slides']: sk.append(dict(id=x['id'],relation=REL[r[i]],real=False,reason='比べる相手や順序がなく、1つの決まりを言い切るため' if r[i]=='T' else '互いに独立した項目で、順序や上下の関係がないため' if r[i]=='L' else None)); i+=1
import os; os.makedirs(R+'work/proof',exist_ok=True)
W('work/proof/skeleton.yaml',dict(rules=RULES,slides=sk))
for s_ in st:
    if s_['chapter'] in ('ch7','ch9'): s_['exit']['concerns_answered']={'ch7':['調整したせいで、本物の攻撃を見逃さないか','ルールを止める以外に、どの方法があるのか分からない'],'ch9':['調整した後に、戻し方が分からなくならないか']}[s_['chapter']]
W('04-chapter-states.yaml',st)
print(len(S),'件の事実、',len(SL),'枚')
def wt(al): W('terms.yaml',dict(terms=[dict(id='T-'+a,term=t,kind='noun',definition=d,defined_in=sid[w] if w in sid else None,no_definition=None if w in sid else w) for a,t,d,w in TERMS],allowed=sorted(al),banned=[]))
al=set(L(O+'terms.yaml')['allowed']);wt(al)
for _ in range(3):
    n=set()
    for s in '2345':
        r=subprocess.run(['python3','tools/check.py',R[:-1],'--stage',s,'--id','KX-17'],capture_output=True,text=True).stdout
        for m in re.findall(r'語がある: (.+)',r): n|={x.strip() for x in m.split('、')}
    if n<=al:break
    al|=n;wt(al)
