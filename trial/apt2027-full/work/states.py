"""章の前提と到達点。"""
import yaml
T=["事実","予測","確度"]
Q={"ch1":("2027年に、日本の組織へ及ぶ見込みが大きい動きは何か",["予測はどう立てたのか","予測はどこまで頼れるのか","日本の事案には当てはまるのか"],["どの動きを重点として追えばよいのか"],None),
"ch2":("予測はどう立てたのか",[],["予測は当たるのか。何を根拠にしているのか"],"C1"),
"ch3":("予測はどこまで頼れるのか",["何が動きを変えるのか"],[],"C1"),
"ch4":("何が動きを変えるのか",["入口と攻撃の方法は変わるのか","各国系の攻撃者はどう動くのか"],[],None),
"ch5":("入口と攻撃の方法は変わるのか",[],[],"C2"),
"ch6":("中国系の攻撃者はどう動くのか",[],[],None),"ch7":("北朝鮮系の攻撃者はどう動くのか",[],[],None),"ch8":("ロシア系の攻撃者はどう動くのか",[],[],None),
"ch9":("各国系の攻撃者はどう動くのか",[],[],"C3"),
"ch10":("日本の事案には当てはまるのか",["予測を、いつ、何を見て見直すのか"],["海外の話で、日本には当てはまらないのではないか"],"C4"),
"ch11":("予測を、いつ、何を見て見直すのか",[],[],None)}
o=[];op=[];ac=[];t=[]
for c,(a,new,con,cl) in Q.items():
    e=dict(terms=list(t),accepted=list(ac),open_questions=list(op))
    if c=="ch1":t=T[:]
    if c=="ch2":t=t+["確信度"]
    if cl and cl not in ac:ac.append(cl)
    op=[x for x in op if x!=a]+new
    o.append(dict(chapter=c,entry=e,exit=dict(terms=list(t),accepted=list(ac),answered=[a],open_questions=list(op),concerns_answered=con)))
yaml.safe_dump(o,open("04-chapter-states.yaml","w"),allow_unicode=True,sort_keys=False)
d=yaml.safe_load(open("terms.yaml"))
if not any(x["id"]=="T-confidence" for x in d["terms"]):
    d["terms"].append(dict(id="T-confidence",term="確信度",kind="noun",definition="予測の根拠の確かさ。高い、中くらい、低いの三つで示す。当たる見込みの大きさを示す確度とは別である",defined_in="ch2-s7",no_definition=None))
for x in d["terms"]:
    pass
yaml.safe_dump(d,open("terms.yaml","w"),allow_unicode=True,sort_keys=False,width=1000)
