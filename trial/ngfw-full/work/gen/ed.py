"""原稿の直しを当てる。使い方: ed.py <直しのYAML>。1件は {s: スライドID, i: 番号(省略可), old:, new:} か {s:, add: {label:,text:}, at:} か {s:, del: 番号} か {s:, src: [..]} か {s:, nc: [..]}"""
import yaml,sys,re
R='trial/ngfw-full/07-slides/';E=yaml.safe_load(open(sys.argv[1]));Y={}
def g(s):
    c=s.split('-')[0]
    if c not in Y: Y[c]=yaml.safe_load(open(R+c+'.yaml'))
    return next(x for x in Y[c] if x['id']==s)
dels=[]
for e in E:
    s=g(e['s']);d=s['body']['data']
    if 'old' in e:
        h=0
        for j,x in enumerate(d):
            if 'i' in e and e['i']!=j: continue
            for k in('label','text'):
                if e['old'] in x.get(k,''): x[k]=x[k].replace(e['old'],e['new']);h+=1
        if not h: print('当たらない',e['s'],e['old'][:50])
    elif 'set' in e: d[e['i']].update(e['set'])
    elif 'add' in e: d.insert(e.get('at',len(d)),dict(e['add']))
    elif 'del' in e: dels.append((e['s'],e['del']))
    if 'src' in e: s['sources']+=[f for f in e['src'] if f not in s['sources']]
    if 'nc' in e:
        q={x['qualifier'] for x in e['nc']}; s['not_copied']=[x for x in s.get('not_copied') or [] if x['qualifier'] not in q]+e['nc']
for s,i in sorted(dels,reverse=True): g(s)['body']['data'].pop(i)
for c,y in Y.items(): yaml.safe_dump(y,open(R+c+'.yaml','w'),allow_unicode=True,sort_keys=False,width=9999)
