"""収まらない3枚と、脚注が長い1枚を縮める。1回だけ実行した。"""
def r(p,ps):
    s=open(p).read()
    for a,b in ps:
        assert a in s,a;s=s.replace(a,b)
    open(p,'w').write(s)
r('07-slides/ch1.yaml',[('日本への侵入が公表される確度は、','公表が続く確度は、')])
r('07-slides/ch4.yaml',[
('警察庁などは、中国を背景とするBlackTechの手口を2023年に公表した。2025年には、中国の関与が疑われるMirrorFaceの侵入を公表した。どちらも入口は、ネットワーク機器である。','警察庁などは、ネットワーク機器から入る集団を公表した。中国を背景とするBlackTech（2023年）と、関与が疑われるMirrorFace（2025年）である。'),
('集めた事実に、破壊で日本の重要インフラが止まった例は、どの国系にもない。中国系はESETの予測も踏まえ、ごく低いとした。','どの国系にも、破壊で日本の重要インフラが止まった例が見つからないため、ごく低いとした'),
('TraderTraitorによるGincoの従業員への接触が、2024年に公表された（報道による）','2024年に、Gincoの従業員への接触が公表された（報道による）'),
('警察庁などは2026年に、IT技術者を狙うWaterPlumの感染が日本にも及ぶと公表した。IT労働者の受注も確認した（件数は示されていない）。','2026年に、IT技術者を狙うWaterPlumの日本での感染が公表された'),
('日本の例は少なく、受注は件数が不明である','IT労働者の受注は、件数が示されていない'),
('日本で公表が続くため、高いとした。受注は、データに触れる立場を得るため、侵入に数えた。','公表が続くため、高いとした。受注も、データに触れる立場を得るため侵入に数えた。')])
import yaml
exec(open('work/reader_change.py').read().split("APEX=")[0])
for p,k in(('04-storyline.yaml','evidence'),('05-proof.yaml','facts'),('07-slides/ch4.yaml','sources')):
    d=rd(p);X=d if isinstance(d,list) else next(v for v in d.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'id' in v[0])
    x=next(x for x in X if x['id']=='ch4-s11');x[k]=[f for f in x[k] if f!='F336'];wrh(p,d)
