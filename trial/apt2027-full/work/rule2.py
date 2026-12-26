"""1回目の通読の指摘に、採否を書く。"""
import yaml
D='trial/apt2027-full/';p=D+'rulings.yaml';R=yaml.safe_load(open(p))
OK='通読の指摘どおりか、同じ趣旨で直した(work/edit7.py、work/toc.py、work/fix.py)'
REJ={'main-reader--1#9':'題の「主張と確認できた被害の差」は承認済み。比較でないことは本文の注意で断り、節の要点は対象を限る文に直した',
'main-reader--1#17':'予測のスライドは、1枚で根拠を確かめられるよう、数を再掲する。要る重なりとして残す',
'main-reader--1#18':'第4章は要因、第5章は予測Bの別の見方を扱い、スライドの問いが違う。承認済みの構成として残す',
'main-reader--1#19':'別の見方のスライドは、根拠と推論を1枚でたどれるよう、同じ勧告を再掲する。承認済みの構成として残す',
'main-reader--1#20':'第11章は、四半期ごとの見直しで開く一覧である。予測のスライドとの重なりは、使う場面が違うため残す',
'main-reader--1#29':'日程は、分析者が監視の時期を決める材料である。攻撃との関係を確かめていないことは、本文で断っている',
'main-reader--1#30':'予測の限界を述べる章で、公開の調査が少ないことを含めて示す。依頼者が承認した目次に入る',
'skeptic--1#15':'予測Aの前提は、差が保たれる状況を数で置いたもので、兆候(10ポイント未満)と対になっている',
'titles-and-points--1#4':'承認済みの目次の順である。見直すときに確度の理由と見送った候補を開けるよう、第11章に置く',
'titles-and-points--1#7':'節の要点は、推論の手順と、確度と確信度の区別に絞る。変化の要因は ch2-s1 の要点が示す',
'titles-and-points--1#8':'第4章は見通しの並べ方、第5章は予測Bの根拠と別の見方を扱い、スライドの問いが違う',
'mid-entry--1#6':'図は、通信網とルーターが別の勧告の内容であることを示すため、線で結ばない。整理の範囲を本文で断っている'}
import functools
rec=functools.lru_cache(None)(lambda f:yaml.safe_load(open(D+f+'.yaml'))['findings'])
used=set()
for r in R:
    if r['decision'] or not r['finding'].startswith('runs/'):continue
    f,n=r['finding'].split('#');k=r['finding'][5:]
    r['severity']=rec(f)[int(n)-1]['severity']
    if k in REJ:used.add(k);r.update(decision='reject',reason=REJ[k])
    else:r.update(decision='fix',reason=OK)
print(set(REJ)-used)
yaml.safe_dump(R,open(p,'w'),allow_unicode=True,sort_keys=False,width=1000)
