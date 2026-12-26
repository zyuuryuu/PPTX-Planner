"""章の検査の作業票を作る。スライドの文、根拠の事実(文、限定、引用、出典、時点)、予測の申し送り、確認する項目だけを1つにまとめる。
使い方: inspect_brief.py <名前> ch1 ch2 …"""
import yaml,sys,pathlib
D=pathlib.Path('trial/apt2027-full');name,*chs=sys.argv[1:]
SR=yaml.safe_load((D/'01-sources.yaml').read_text());SR=SR if isinstance(SR,list) else next(v for v in SR.values() if isinstance(v,list))
F={f['id']:f for f in SR};C={c['id']:c for c in yaml.safe_load(open('docs/checks.yaml'))['checks']}
o=['# 章の検査の作業票','','## 確認する項目','']
for c in('K07-13','K07-14','K07-15','K07-25','K07-26','K07-27','K07-28','K07-49'):o.append(f"- {c}: {C[c]['check']}")
o+=['','## 予測の申し送り(予測AからHの中身、確度、確信度、兆候、判定の正本)','','```yaml',(D/'07-notes.yaml').read_text(),'```','','## スライド','']
used=[]
for c in chs:
    for s in yaml.safe_load((D/f'07-slides/{c}.yaml').read_text()):
        o+=[f"### {s['id']} {s['title']}",f"要点: {s.get('point')}",f"出どころ: {s.get('provenance')} / 根拠: {' '.join(s.get('sources')or[])}",f"写さなかった限定: {'、'.join(q['qualifier'] for q in s.get('not_copied')or[]) or 'なし'}",'本文:']
        o+=[f"- [{n}] {d.get('label')or''} :: {d['text']}" for n,d in enumerate(s['body']['data'])]+['']
        used+=[f for f in s.get('sources')or[] if f not in used]
o+=['## 根拠の事実','']
for i in used:
    f=F[i];o.append(f"- {i}: {f['statement']} / 限定: {'、'.join(f.get('qualifiers')or[]) or 'なし'} / 引用: {f.get('quote')} / 出典: {f.get('source') or f.get('publisher') or f.get('title')} {f.get('as_of') or f.get('published') or ''}")
p=D/'work/inspect';p.mkdir(exist_ok=True);(p/f'{name}.md').write_text('\n'.join(o));print(name,len('\n'.join(o)))
