# 見せ方の設計の後に集めた事実(collect/H.yaml)を、スライドに割り当てる。(スライド: 事実, show に足す文)
ADD={
'ch1-s4':('F1137','Snort に「公開されている侵入検知・防御のソフト」と短い説明を添える'),
'ch1-s6':('F1136','Security Intelligence のフィードに「IP アドレスやドメイン名の集まり」と短い説明を添える'),
'ch2-s2':('F023 F1016','Fastpath の行き先には、以後の全ての検査と処理を通さないことを書く'),
'ch2-s12':('F1128 F1129 F1130','3段目に、そろえる例として、IP の断片化を悪用する攻撃の検知と、TCP と UDP のセッションの前処理を添える。右端に、この後にファイルと侵入の検査が続くことを書く'),
'ch3-s6':('F1110','$HOME_NET に「守るネットワーク」、$EXTERNAL_NET に「保護していない外側のネットワーク」と意味を添える(多くのルールの場合)'),
'ch4-s7':('F1108','2段目に、ワークフローの画面では、右上の日付の範囲で変えることを添える'),
'ch4-s10':('F1101 F1102','Vulnerable に、ホストが悪意のあるソフトで侵害された可能性がある場合も加える'),
'ch4-s11':('F106','Talos に、Cisco の脅威インテリジェンスの調査組織、と説明を添える'),
'ch4-s12':('F1103 F1104 F1105 F1112 F1113','欄の値を、落とした印、Would have dropped、空欄の3つで示し、それぞれの意味を書く。Passive のインターフェイスには「複製した通信を見るだけ」と添える'),
'ch4-s13':('F1109','Access Control Rule 欄は、イベントを起こした侵入ポリシーを呼び出したアクセス制御のルールを示すと書く'),
'ch4-s14':('F1106 F1107','操作として、イベントを選んで Review を押すこと、確認済みのイベントは Analysis > Intrusions > Reviewed Events で見られることを添える'),
'ch5-s1':('F1133','Maximum Detection の有効な侵入のルールは「37,000 超」とする'),
'ch5-s17':('F1114 F1115','個別の侵入のルールの動作は、Policies > Access Control > Intrusion で開いた画面の Rule Action で変える別の操作だと添える'),
'ch6-s6':('F1101 F1102 F1020','色は Vulnerable が赤。条件は、Vulnerable に侵害の可能性がある場合、Potentially Vulnerable にポートを使わない通信でホストがそのプロトコルを使う場合を加える'),
'ch6-s7':('F1048 F1049','色は、Currently Not Vulnerable が黄、Unknown Target が青とする'),
'ch7-s9':('F1116','3段目に、画面の場所として、アクセス制御のルールの編集の Inspection を書く'),
'ch7-s23':('F1117 F1118','抑制も Alert Configuration 列から開き、Suppressions タブで Source Networks か Destination Networks を足すと書く'),
'ch7-s24':('F1119 F1120','3段目に、Snort 3 All Rules で Local Rules を開き、ルールを選んで有効にすることと、侵入ポリシーに追加して有効にしないと通信に適用されないことを書く'),
'ch8-s1':('F1134',''),
'ch8-s3':('F1121 F1122','画面の場所(アクセス制御ポリシーの More > Advanced Settings)と、遮断は Block based on EVE threat confidence level を有効にしたときだけ働くことを添える'),
'ch8-s7':('F1123 F1124','画面での名前 Portscan mode の Detection(通知だけ)と Prevention(スキャンしたホストを遮断)、設定の場所を添える'),
'ch8-s10':('F1125','手動の解除は、機器の CLI の clear threat-detection portscan attacker で行うと添える'),
'ch8-s11':('F1135','リストは手で管理する固定の集まり、フィードは一定の間隔で自動に更新される集まり、と説明する'),
'ch8-s19':('F1126','Unknown は、照会したが、まだ分類されていない判定だと書く'),
'ch9-s2':('F1138 F1139','Fail Open の Down の既定は有効(検査なしで通す)だと添える'),
'ch9-s5':('F1127','2段目に、Rule Action のリストで Revert to default を選ぶことと、元の値に手で戻しても Overridden のままであることを書く'),
'ch9-s9':('F1134','EVE に、TLS を使うアプリケーションとプロセスを見分ける機能、と説明を添える'),
'ch10-s2':('F416',''),
'ch10-s4':('F1131 F1132','Fastpath のルールは、今も使われているかを見直し、使われていないルールは無効にして削除する、と書く(アクセス制御のルールの一致回数は hit count で見られる)'),
'ch10-s8':('F1131 F1132','分けたアクセス制御のルールは、hit count(一致した接続の回数)で使われているかを確かめ、使われていないルールは無効にして削除する、と書く'),
}
MORE={'ch1-s4':'F113','ch4-s7':'F1142','ch4-s8':'F1143','ch4-s12':'F1141','ch5-s7':'F523','ch10-s4':'F1144','ch10-s7':'F210','ch2-s1':'F205 F023'}
from ed2 import parse
for _s,_f in {'ch3-s6':'F004','ch7-s2':'F721','ch7-s14':'F086','ch8-s16':'F027','ch9-s10':'F616','ch10-s7':'F1255'}.items(): MORE[_s]=(MORE.get(_s,'')+' '+_f).strip()
for _s,_o in parse('trial/ngfw-full/work/gen/edits-r2.txt').items():
    for _x in _o:
        if _x[0]=='src': MORE[_s]=(MORE.get(_s,'')+' '+' '.join(_x[3])).strip()
def apply():
    """割り当てを、題と要点の表(plan.txt)と見せ方(work/proof/chN.yaml)に入れる。何度実行しても同じ結果になる"""
    import yaml
    D='trial/ngfw-full/';A={}
    for k,v in ADD.items(): A[k]=v[0].split()
    for k,v in MORE.items(): A[k]=A.get(k,[])+v.split()
    S=yaml.safe_load(open(D+'04-storyline.yaml'));S=S if isinstance(S,list) else S['slides']
    N={}; L=open(D+'work/gen/plan.txt').read().split('\n'); c=k=0
    for i,l in enumerate(L):
        if l.startswith('@'): c+=1;k=0
        elif l and l[0]!='#':
            k+=1; key=f'ch{c}-s{k}'
            if key in A:
                a=l.split(' | ');h=a[3].split();a[3]=' '.join(h+[x for x in A[key] if x not in h]);L[i]=' | '.join(a)
    open(D+'work/gen/plan.txt','w').write('\n'.join(L))
    for n in range(1,11):
        p=f'{D}work/proof/ch{n}.yaml';y=yaml.safe_load(open(p))
        for s in y['slides']: s['facts']+=[x for x in A.get(s['id'],[]) if x not in s['facts']]
        yaml.safe_dump(y,open(p,'w'),allow_unicode=True,sort_keys=False,width=9999)
if __name__=='__main__': apply()
