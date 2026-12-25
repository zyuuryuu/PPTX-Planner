"""用語が、説明するスライドより前に出る14件と、語彙表にない略語1件を直す。"""
import re
def sub(c,pairs):
    p=f'07-slides/{c}.yaml';s=open(p).read()
    for a,b in pairs:
        assert s.count(a)>=1,(c,a);s=s.replace(a,b,1)
    open(p,'w').write(s)
sub('ch1',[
 ('FBIは、TraderTraitorが、暗号資産企業で','FBIは、北朝鮮系の集団TraderTraitorが、暗号資産企業で'),
 ('TraderTraitorは、採用前の試験を装ってGincoの従業員に接触した（報道による）。Gincoは、暗号資産の管理ソフトを扱う。','TraderTraitorは、暗号資産の管理ソフトを扱うGincoの従業員に、採用前の試験を装って接触した（報道による）'),
 ('    - label: 用語 / APT\n','    - label: 用語 / 事実と予測\n      text: 事実は、公表された文書で確かめた事柄をいう。予測は、2027年に起きることを確度付きで述べる文をいう。\n    - label: 用語 / 確度\n      text: 予測が当たる見込みの大きさ\n    - label: 用語 / APT\n'),
 ('この資料が導いた評価。推論の方法も含む。','この資料が導いた評価。導き方も含む。'),
 ('長く潜む諜報の動きが遅れて現れる','長く潜む攻撃者の動きが遅れて現れる')])
sub('ch2',[('例: 脆弱性の悪用が、Mandiantの調査で','例: 脆弱性の悪用が、Google傘下の調査会社Mandiantの調査で'),
 ('集団QTFYが、未公開と','中国系の集団が、未公開と'),
 ('LLM（AIの一種）で、発見と','AIで、発見と'),
 ('情報機関FSBが、設定の','ロシアの情報機関FSBが、設定の')])
sub('ch3',[('    - label: 用語 / NCSC\n','    - label: 用語 / 兆候\n      text: 予測が当たるか外れるかを示す、早めの変化\n    - label: 用語 / NCSC\n')])
s=open('terms.yaml').read()
for i,d in {'T-fact':'ch1-s1','T-forecast':'ch1-s1','T-likelihood':'ch1-s1','T-tt':'ch1-s1','T-plc':'ch1-s3','T-autonomous':'ch1-s3','T-icd':'ch1-s2','T-mandiant':'ch2-s1','T-fsb':'ch2-s3','T-sign':'ch3-s2'}.items():
    s,n=re.subn(r'(id: '+i+r'\n(?:(?!- id:|\n  - id:).*\n)*?\s*defined_in: )\S+',r'\g<1>'+d,s);assert n==1,(i,n)
open('terms.yaml','w').write(s)
