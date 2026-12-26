"""最後の読み直し(6回目)の指摘に、採否を書く。重い指摘が0件のため、ここで直しを止め、理由をつけて残す。"""
import yaml
D = 'trial/apt2027-full/'; p = D + 'rulings.yaml'; R = yaml.safe_load(open(p)); f = yaml.safe_load(open(D + 'runs/main-reader--6.yaml'))['findings']
W = {"ch1-s1": "題の主語は「確度は」で、同じスライドの予測の行に「IT労働者の受注」と「確度は高い（約80〜90%）」を書いている",
 "ch6-s12": "承認済みの目次の言い方である。2024年と2026年に公表がないことは、同じスライドの反対の証拠に書いている",
 "ch4-s6": "材料の使い方は、第5章と第6章の予測のスライドで述べる", "ch4-s8": "材料の使い方は、第7章と、挙げた「見送った予測の候補」で述べる",
 "ch11-s5": "長い潜伏の長さを決める根拠が、集めた事実にない。目安を置くと、根拠のない数になる"}
n = 0
for r in R:
    if not r['decision'] and r['finding'].startswith('runs/main-reader--6#'):
        x = f[int(r['finding'].split('#')[1]) - 1]; w = W.get(r['slide'])
        if r['slide'] == 'ch7-s1': w = "2025年時点なのは Kimsuky の手口だけで、その行に書いている" if '限定' in x['note'] else "同じスライドの図の最上段に、313総局と書いている"
        r.update(severity=x['severity'], decision='accept', reason=w); n += 1
yaml.safe_dump(R, open(p, 'w'), allow_unicode=True, sort_keys=False, width=1000); print(n, sum(not r['decision'] for r in R))
