"""詳しい版の、問い、答え、主張、章立て、ストーリーラインを書く。今の版の答えとスライドは写し、新しい分を足す。"""
import yaml,re
rd=lambda p:yaml.safe_load(open(p)); O="../apt2027/"
def wr(p,d): yaml.safe_dump(d,open(p,"w"),allow_unicode=True,sort_keys=False,width=1000)
F={f["id"]:f for f in rd("01-sources.yaml")}
def quals(ev):
    o=[]
    for e in ev:
        for q in F[e]["qualifiers"]:
            if q not in o:o.append(q)
    return o
# --- 問いと答え(新しい末端)
NEW={
"Q1.5":("Q1","2026年を対象とした、ほかの会社の予測は何を述べたか","AIが人の入力なしに弱点を悪用するとの予測は、確認された事例と合う","F581 F101"),
"Q1.6":("Q1","2027年について、ほかの機関は何を見込んでいるか","AIと国家系の作戦が強まるとの見通しは多いが、自律の広がりには差がある","F589 F591 F593 F596"),
"Q1.7":("Q1","分析の手引きは、推論の誤りをどう減らすか","手引きは、前提の点検と、競合する仮説の比較を勧めるが、比較の効果を支持しない研究もある","F599 F601 F602 F603 F605 F606"),
"Q1.8":("Q1","予測の正確さは、どう採点されてきたか","情報機関による予測を採点した研究は、確率と当たった割合がよく合うと評価した","F607 F608 F609 F610"),
"Q1.9":("Q1","攻撃者の特定を誤らせるものは何か","別の集団に見せかけた攻撃と、会社ごとに違う集団の名前が、特定を難しくする","F611 F613 F614 F615 F616"),
"Q2.6":("Q2","国家系の攻撃者は、AIをどの工程に使っているか","AIの利用は、偵察、命令の生成、面接での偽装など、工程の一部で報告されている","F621 F622 F623 F624 F625 F626 F627 F628"),
"Q2.7":("Q2","未公開の脆弱性の悪用は、どう推移しているか","未公開の脆弱性の悪用は2025年に90件が確認され、企業向けの製品が半数近くを占めた","F629 F630 F631 F633 F634"),
"Q2.8":("Q2","脆弱性のほかの入口は、どう変わっているか","音声を使う詐欺が入口の11%に達し、供給網を通じた侵入も報告されている","F636 F637 F638 F639 F640 F641 F643"),
"Q2.9":("Q2","国際情勢の変化は、攻撃の量を変えてきたか","情勢の緊張の後に攻撃が激しくなった例と、急増が見られなかった例の両方がある","F644 F645 F647 F502"),
"Q2.10":("Q2","制度は、攻撃の公表と発見をどう変えるか","日本と欧州では、事案か脆弱性を当局へ報告する義務が2026年に始まった","F650 F651 F652 F655 F656"),
"Q3.1.3":("Q3.1","中国系の集団は、どう入り、どう潜むか","中国系は、境界の機器から入り、正規の機能と管理者の権限を使って移動し、長く潜む","F401 F402 F403 F404 F405 F406 F407 F408 F410 F411 F412 F413"),
"Q3.1.4":("Q3.1","中国系の侵入は、何を見れば気づけるか","通信機器の設定の変化と、機器から端末へのログインが、探索の手がかりになる","F414 F415 F416 F417 F418 F419 F420"),
"Q3.1.5":("Q3.1","中国系の活動には、どのような別の見方があるか","諜報か破壊の準備かで評価が分かれ、検知の件数が減ったとの報告もある","F422 F423 F424 F425 F427 F428 F429"),
"Q3.2.3":("Q3.2","北朝鮮系の集団は、どう役割を分けているか","北朝鮮系は、求職者への接触、偽の採用、認証情報の窃取を、集団ごとに行っている","F441 F442 F443 F444 F448 F449 F451 F455 F457 F458 F461"),
"Q3.2.4":("Q3.2","北朝鮮系の接触は、何を見れば気づけるか","採用の応募、開発の端末、給与の支払い先に、見分ける手がかりが残る","F446 F447 F450 F452 F453 F454 F456"),
"Q3.2.5":("Q3.2","窃取額の集計は、会社によりどう違うか","2025年の窃取額は、18.2億ドルから20億ドル超まで、集計する会社で差がある","F009 F011 F462 F463 F464 F465 F466 F467"),
"Q3.2.6":("Q3.2","窃取額と帰属には、どのような不確かさがあるか","Binanceの事案は、2026年10月末の時点で、政府による帰属の発表がなかった","F468 F469 F470"),
"Q3.3.3":("Q3.3","ロシア系の集団は、どの機関に属し、何をしているか","ロシア系は、FSBとGRUに結び付く集団が、破壊、諜報、認証情報の窃取を行っている","F481 F482 F483 F484 F485 F486 F487 F488 F489 F490 F492 F495"),
"Q3.3.4":("Q3.3","ロシア系の活動は、何で気づけ、停戦でどう変わるか","通信機器とメールの権限が手がかりになり、和平の後も攻撃は消えないとの見方がある","F493 F494 F496 F497 F498 F499 F500"),
"Q3.4.3":("Q3.4","イラン系の集団は、どう分かれ、何をしているか","イラン系は、制御装置への攻撃と、記者や専門家を狙う諜報を行っている","F502 F503 F504 F507 F509 F510 F511"),
"Q3.2.7":("Q3.2","窃取額が10億ドルを超えた年はあるか","窃取額は、2022年が13.5億ドル、2025年が18.2億ドル、2026年が74.1億ドルと集計された","F464 F009 F011"),
"Q3.4.4":("Q3.4","イラン系の活動の効果と手がかりは何か","一部で操業の混乱が出たが、攻撃者の主張は、検証できる被害を超えることが多い","F505 F506 F512 F513"),
"Q4.3":("Q4","日本の公的機関は、いつ、どの集団を名指ししたか","警察庁の一覧では、名指しの公表が2021年から2025年まで毎年ある","F541 F542 F543 F544 F545 F334 F546 F547 F548 F549 F550"),
"Q4.4":("Q4","日本の組織は、どのように侵入されたか","JAXAとNISCでは、機器の脆弱性が侵入の起点か原因とされた","F551 F552 F553 F554 F555 F556 F557 F558"),
"Q4.5":("Q4","日本の標的型攻撃の統計は、何を示すか","標的型攻撃に分類された報告は、2026年の四半期ごとに2件から8件だった","F560 F561 F562 F563 F564 F565 F566"),
"Q4.6":("Q4","日本の組織は、APTの情報をどこから得られるか","警察、IPA、JPCERT/CCが、情報を共有する枠組みを運営している","F567 F568 F570"),
}
plan=rd(O+"01-plan.yaml")
for q,(p,t,a,e) in NEW.items():
    plan.append(dict(id=q,question=t,parent=p,evidence_type="公的機関と調査会社の報告、研究",priority="high",perspective=None,result="answered"))
wr("01-plan.yaml",plan)
ANS=rd(O+"02-answers.yaml"); leaf=[a for a in ANS if "evidence" in a]; par=[a for a in ANS if "from" in a]
for a in ANS:  # 通読の指摘により、公表の見込みだと分かる文に直す
    a["answer"]={'2027年も日本に及ぶ見込みが大きい動きは、境界の機器から入る中国系の侵入と、採用と開発者から入る北朝鮮系の侵入である':'2027年に日本で重点として追う動きは、境界の機器から入る中国系の侵入と、採用と開発者から入る北朝鮮系の侵入である','2027年も、中国系と北朝鮮系の侵入が日本の組織に及ぶ見込みは大きく、ロシア系とイラン系で公表された標的は日本の外にある':'2027年も、中国系と北朝鮮系の侵入が日本で公表され、北朝鮮系の窃取額が10億ドル以上になる見込みで、ロシア系とイラン系で公表された標的は日本の外にある'}.get(a["answer"],a["answer"])
for q,(p,t,a,e) in NEW.items():
    e=e.split(); leaf.append(dict(question=q,answer=a,qualifiers=quals(e),not_copied=[],evidence=e))
    x=next(y for y in par if y["question"]==p); x["from"].append(q)
K={a["question"]:a["qualifiers"] for a in leaf}
done=[]
for q in ["Q3.1","Q3.2","Q3.3","Q3.4","Q1","Q2","Q3","Q4","Q0"]:
    x=next(y for y in par if y["question"]==q); k=[]
    for c in x["from"]:
        for z in K[c]:
            if z not in k:k.append(z)
    x["qualifiers"]=k;K[q]=k;done.append(x)
wr("02-answers.yaml",leaf+done)
# --- 章と節
NC="要点は予測か整理を述べ、この限定は根拠の数え方か出方に関わる。根拠を示すスライドの脚注か本文に写す"
def nc(ks): return [dict(qualifier=q,reason=NC) for q in ks]
FROM={};CH=[];SL=[];OLD={s["id"]:s for s in rd(O+"04-storyline.yaml")};NOTE={}
def ch(i,kind,title,q,point,claims,reason):
    c=dict(id=i,kind=kind,title=title,question=q,point=point)
    if claims:c.update(not_copied=[],claims=claims)
    c.update(sections=[],slides=0,slides_reason=reason);CH.append(c)
def sec(title,point,fr=None):
    c=CH[-1];i=f"{c['id']}-{len(c['sections'])+1}";s=dict(id=i,title=title,point=point)
    if fr:
        fr=fr.split();k=[]
        for f in fr:
            for x in K[f]:
                if x not in k:k.append(x)
        s.update(qualifiers=[],not_copied=nc(k));s["from"]=fr
    c["sections"].append(s)
def add(note,question,title,point,ev,fr="",role=None,prov="cited",old=None,keep=(),**kw):
    """note: 今の版との関係。point=None で節の要点を引く。old を渡すと、今の版の1枚を写して上書きする"""
    c=CH[-1];c["slides"]+=1;i=f"{c['id']}-s{c['slides']}"
    x=FIX.get(i,{});title=x.get("title",title);point=x.get("point",point);ev=x.get("ev",ev)
    s=dict(id=i,chapter=c["id"],section=c["sections"][-1]["id"])
    ev=ev.split() if ev else []
    if old:
        FROM[i]=old
        o=OLD[old]; ev=ev or list(o["evidence"]); fr=fr or " ".join(o["from"]); question=question or o["question"]; title=title or o["title"]; prov=o["provenance"]; role=o.get("role")
        for k in("objection","contradiction"):
            if o.get(k):kw.setdefault(k,o[k])
        if point is None and o.get("point"):point=o["point"]
    s.update(question=question,title=title)
    if role: s.update(role=role,point=None)
    elif point is None or point=="節": s["point_from"]="section"
    else: s["point"]=point
    q=quals(ev)
    if not role:
        text=point or CH[-1]["sections"][-1]["point"]
        k=[x for x in q if x in keep] if keep else (q if len(q)<=2 and prov=="cited" else [])
        if old and "qualifiers" in OLD[old] and not keep: k=[x for x in q if x in OLD[old]["qualifiers"]] 
        s["qualifiers"]=k; s["not_copied"]=nc([x for x in q if x not in k])
    s.update(provenance=prov); s["from"]=fr.split(); s["evidence"]=ev; s.update(kw)
    SL.append(s);NOTE[i]=note
exec(open("work/fix.py").read())
exec(open("work/toc.py").read())
OM=[dict(question="Q1.4",to="appendix",reason="攻撃者を特定する判断の指標は、専門の担当者が確かめたい内容であるため"),dict(question="Q4.2",to="drop",reason="読み手が脅威インテリジェンスの担当者に決まり、依頼者が対策を薄くすると選んだため")]
o=rd(O+"03-chapters.yaml")
for s in CH[-1]["sections"]: pass
wr("03-chapters.yaml",dict(order=o["order"],chapters=CH,omitted=OM,contradictions=[],objections=o["objections"]))
ap=[dict(x) for x in OLD.values() if x["chapter"]=="appendix"]
B={v:k for k,v in FROM.items()}
for x in ap: x["appendix_of"]=B.get(x["appendix_of"],x["appendix_of"])
wr("04-storyline.yaml",SL+ap)
yaml.safe_dump(NOTE,open("work/note.yaml","w"),allow_unicode=True,sort_keys=False)
from collections import Counter
print(len(SL),Counter(NOTE.values()),{c["id"]:c["slides"] for c in CH})
