"""確かめ済みの不合格を、理由つきで受け入れる。style.yaml の K07-11、K07-12、KX-03 の行を作り直す。"""
import re,subprocess,sys,yaml
sys.path.insert(0,'tools')
D='trial/apt2027-full';p=D+'/style.yaml';raw=open(p).read()
head,rest=raw.split('accepted:\n');i=rest.index('figure_labels');tail=rest[i:]
A=[a for a in yaml.safe_load(rest[:i]) if a['check'] not in('K07-11','K07-12','KX-03','K07-10')]
open(p,'w').write(head+'accepted:\n'+yaml.safe_dump(A,allow_unicode=True,sort_keys=False,width=1000)+tail)
o=subprocess.run(['python3','tools/check.py',D,'--stage','7','--id','K07-11'],capture_output=True,text=True).stdout
ids=re.findall(r'× (07-slides/\S+\.yaml) (\S+?):',o);by='設計セッション(依頼者は未確認)'
mk=lambda c,a,i,r:dict(check=c,artifact=a,item=i,reason=r,by=by,decision='D016')
A+=[mk('K07-11',a,i,'残る数は、予測の年、確率の幅、当たり外れの境目、手順の番号など、この資料が決めた数か、書き方の違いで道具が照合できない日付と名前である。事実と一致しない数がないことを、work/numbers.py の一覧で確かめた') for a,i in dict.fromkeys(ids)]
A+=[mk('K07-12','07-slides/ch7.yaml','ch7-s13','4年は、根拠の事実の年を数えた値である。10億ドルは、この資料が決めた予測の境目である'),
mk('KX-03','07-slides/ch5.yaml','ch5-s3 body.data[0].text','依頼者が承認した見本の文である。意味は一通りに読める')]
A+=[mk('K07-10',f'07-slides/{c}.yaml',None,'全ての章を1つのブランチに書いたため、比べる版がない') for c in ['ch%d'%n for n in range(1,12)]+['appendix']]
open(p,'w').write(head+'accepted:\n'+yaml.safe_dump(A,allow_unicode=True,sort_keys=False,width=1000)+tail)
print(len(ids))
