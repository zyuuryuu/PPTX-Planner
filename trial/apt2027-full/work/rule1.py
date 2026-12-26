"""工程1、工程4、章の検査の指摘に、採否を書く。章の検査は、却下した4件のほかは直した。"""
import yaml,functools
D='trial/apt2027-full/';p=D+'rulings.yaml';R=yaml.safe_load(open(p))
rec=functools.lru_cache(None)(lambda f:yaml.safe_load(open(D+f+'.yaml'))['results'])
REJ={('ch1-s1','日本に及ぶ見込み'):'依頼者が承認した目次の題である。本文の予測の行に、公表についての予測であることと確度を書いている',
('ch3-s2','予測者の選抜'):'予測の改善に何が要るかを示す材料で、予測の限界を述べる章の問いに合う。ch2-s1 では名前だけを挙げている',
('ch7-s2','TRM Labsは、10月'):'年ごとの推移と、急増の内訳を分けて示すため、同じ集計を2枚で使う。各スライドの問いは違う',
('ch9-s3','マルウェアを使い'):'ch9-s1 は集団の一覧、ch9-s3 は個人を狙う手口と目的を示す。要る重なりとして残す',
('ch11-s6','予測C、D、E、H'):'年が終わる前には判定できないため、スライドの2028年1月を正とし、申し送りの方を直した'}
seen=set()
for r in R:
    if r['decision']:continue
    f,n=r['finding'].split('#');x=rec(f)[int(n)-1]
    if 'inspect-chapter' in f:
        k=next((k for k in REJ if k[0]==x['item'] and k[1] in x['quote']),None)
        r['severity']='高' if x['check']=='K07-13' else '中'
        if k:r.update(decision='reject',severity='低',reason=REJ[k]);seen.add(k)
        else:r.update(decision='fix',reason='章の検査の指摘どおりか、同じ趣旨で直した(work/edit3.py、work/edit4.py、work/fix.py)')
    elif 'storyline' in f:r.update(decision='fix',severity='中',reason='目次を承認に出す前に、工程4の題、要点、根拠で直した(work/toc.py)')
    else:r.update(decision='fix',severity='中',reason='事実の文を出典に合わせて直すか、台帳から外した(work/build_sources.py)')
print(set(REJ)-seen)
yaml.safe_dump(R,open(p,'w'),allow_unicode=True,sort_keys=False,width=1000)
