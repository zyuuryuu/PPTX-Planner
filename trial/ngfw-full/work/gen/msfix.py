"""原稿を機械で整える。題と要点などを今のストーリーラインに合わせ、数え方の表記をそろえ、直しの表(msedit.yaml)を当てる。"""
import re,yaml,os,sys
R='trial/ngfw-full/';K='〇一二三四五六七八九'
load=lambda p:yaml.safe_load(open(p))
S=load(R+'04-storyline.yaml');S=S if isinstance(S,list) else S['slides'];S={s['id']:s for s in S}
F={f['id'] for f in load(R+'01-sources.yaml')}
E={}
K1=lambda m:K[int(m[1])]
def tidy(t):
    t=re.sub(r'(?<![0-9.,])([1-9])つ',lambda m:K1(m)+'つ',t)
    t=re.sub(r'(?<![0-9.,〜])([1-9])(?=台|層目|段目|組)',K1,t); t=re.sub(r'第([1-9])(?=段階)',lambda m:'第'+K1(m),t)
    t=re.sub(r'問い([1-9])',lambda m:'問い'+K1(m),t)
    for x,y in(('最も','もっとも'),('一致した時、','一致したとき、')): t=t.replace(x,y)
    if '。' in t and not t.endswith('。') and not t.endswith('」'): t+='。'
    return t
def lab(t):
    t=tidy(t);t=t.replace('できない所','できないところ').replace('選べない所','選べないところ').replace('合わせる所','合わせるところ')
    t=re.sub(r'^手順\s*[1-9]の',r'手順の',t); t=re.sub(r'^手順\s*[1-9]\s*[/:：、 ]?\s*',r'手順 / ',t)
    t=re.sub(r'^[1-9]\. *(?=.* / )','',t); t=re.sub(r'^[1-9]\. *','手順 / ',t)
    return re.sub(r'(?<=/ )[1-9]\. *','',t)
for n in range(1,11):
    p=f'{R}07-slides/ch{n}.yaml';y=load(p)
    for s in y:
        o=S[s['id']]
        for k in('title','point'): s[k]=o[k]
        d=s['body']['data']
        for x in d:
            x['text']=tidy(x['text'])
            if 'label' in x: x['label']=lab(x['label'])
        for e in (E.get(s['id']) or []):
            if 'sources' in e: s['sources']+= [f for f in e['sources'] if f not in s['sources']]
            if 'drop_sources' in e: s['sources']=[f for f in s['sources'] if f not in e['drop_sources']]
            if 'add' in e and not any(x['text']==e['add']['text'] for x in d): d.insert(e.get('at',len(d)),dict(e['add']))
            if 'drop' in e: d[:]=[x for x in d if e['drop'] not in x['text']]
            if 'old' in e:
                hit=0
                for x in d:
                    for k in('label','text'):
                        if e['old'] in x.get(k,'') and not (e['old'] in e['new'] and e['new'] in x[k]): x[k]=x[k].replace(e['old'],e['new']);hit=1
                        elif e['new'] and e['new'] in x.get(k,''): hit=1
                if not hit: print('当たらない',s['id'],e['old'][:40])
            if 'set_not_copied' in e: s['not_copied']=e['set_not_copied']
            if 'verbatim' in e: s['verbatim']=e['verbatim']
        bad=[f for f in s['sources'] if f not in F]
        if bad: print(s['id'],'台帳にない',bad)
    yaml.safe_dump(y,open(p,'w'),allow_unicode=True,sort_keys=False,width=9999)
