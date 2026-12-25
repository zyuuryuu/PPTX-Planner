import yaml
src=open('work/edit6.py').read();exec(open('work/reader_change.py').read().split("APEX=")[0])
exec(src[src.index('def e(c'):src.index("W='")])
P=dict(A='脆弱性の悪用が入口の首位を保つ',C='中国系が境界の機器から日本へ侵入する',E='北朝鮮系が採用と開発者から侵入する',G='ロシア系がウクライナへの攻撃を続ける',F='北朝鮮系の窃取額が10億ドル以上になる',H='イラン系が制御装置への攻撃を続ける',B='自律した攻撃が主流になる',D='日本の重要インフラの破壊が公表される')
def c1(X):
    for y in X['ch1-s3']['body']['data']:
        for k,v in P.items():
            if y['label']==f'予測{k} / 予測':y['text']=v
        if y['label'].startswith('予測の期間'):y['text']='2027年の年末までを対象とする。予測、確度、外れの条件は、この資料の判断である。予測Aの侵入は、APTに限らない。'
e(1,{},c1)
e(5,{('ch5-s3',1):'予測E: 北朝鮮系による採用と開発者からの侵入。日本の例は、接触（報道による）と受注である。'})
