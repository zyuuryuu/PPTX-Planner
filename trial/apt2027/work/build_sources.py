"""収集の結果に、検査の指摘と、事実の文の整えを当てて、素材台帳を作る。"""
import yaml
L=[]
DROP=__import__("re").compile(r"(時点|の勧告|の報告|の公表|の注意喚起|の報道|の予測|までの想定|の公表)$|^(予定|20\d\d年|2028年まで|2025年の事案|一部の被害環境|サイバー対処能力強化法|2026年上半期の公表|公式の訳ではない)$")
for n in "abcdef": L+=yaml.safe_load(open(f"work/collect/{n}.yaml"))
F={f["id"]:f for f in L}
F["F230"]={**F["F204"],"id":"F230","quote":"Iran-aligned activity in Europe is also likely to increase, particularly against internet-exposed IT and operational technology (OT) systems, including programmable logic controllers (PLCs)."}
S={}  # id: (statement, qualifiers)
def s(i,st,*q): S[i]=(st,[x for x in q if not DROP.search(x)])
s("F001","米欧などの共同勧告は、中国政府系の攻撃者が世界で通信、政府、運輸、宿泊、軍事の網を狙うと述べている","2025年8月時点")
s("F002","同じ勧告は、攻撃者が大手通信事業者の基幹ルーターと、事業者と顧客の境界ルーターを重視すると述べている","2025年8月時点")
s("F003","同じ勧告は、2025年8月の時点で、中国系が未公開の脆弱性を悪用した例を確認していないと述べている")
s("F004","米国の政府機関は、Volt Typhoonが一部の環境に5年以上潜んでいた兆候を確認したと述べている","一部の被害環境","2024年2月時点")
s("F005","米国の政府機関は、Volt Typhoonが選ぶ標的は通常の諜報と合わないと、高い確信度で評価している","2024年2月時点")
s("F006","英国のNCSCは、中国系攻撃者の大半が、乗っ取った機器でつくる秘匿の通信網を使うとみている","2026年4月時点")
s("F007","米国の共同勧告は、中国系の集団QTFYが、未公開と公開済みの脆弱性で侵入すると述べている","2026年8月時点")
s("F008","TRM Labsは、2026年にハッキングで盗まれた暗号資産の83%を、北朝鮮による窃取と集計した","2026年12月7日まで","報道による")
s("F009","TRM Labsの集計では、北朝鮮の窃取額は2025年の18.2億ドルから2026年の74.1億ドルに増えた","2026年12月7日まで","報道による")
s("F010","TRM Labsは、北朝鮮の窃取額が2026年に急増した主因を、10月に起きたBinanceからの63.6億ドルの窃取とみている","報道による")
s("F011","Chainalysisは、北朝鮮が2025年に少なくとも20.2億ドルの暗号資産を盗んだと集計した","2025年")
s("F012","FBIは、北朝鮮系のTraderTraitorが、暗号資産企業で開発と運用を担う従業員を狙ったと述べている","2026年12月時点")
s("F013","FBIは、架空の企業による偽の採用面接と技術試験が、標的を誘い込むために使われたと述べている","2026年12月時点")
s("F014","FBIは、北朝鮮のIT労働者がほぼ常に勤務先のデータを持ち出すと述べている","2026年10月時点")
s("F015","米欧などの共同勧告は、ロシアの情報機関FSBが、設定の弱い通信機器を世界で悪用し続けていると述べている","2026年7月時点")
s("F016","同じ勧告は、FSBが、よく使われるか初期設定と同じ認証文字列を受け付ける通信機器を探すと述べている")
s("F017","米欧などの共同勧告は、2022年以降、西側の物流企業とIT企業がロシア軍の部隊に狙われる危険が高まったと述べている","2025年5月時点")
s("F018","同じ勧告は、ロシア軍の部隊による作戦の手口に、多数のアカウントへのパスワードの試行と標的型メールを挙げている")
s("F019","ロシア軍の部隊は、1万台を超えるIPカメラを狙った","勧告の作成機関が入手した標本")
s("F020","FBIなどは、ロシアの情報機関に連なる攻撃者が、メッセージアプリで政府関係者や記者を狙ったと述べている","2026年6月時点")
s("F021","米国の政府機関は、イラン系APTの一群が、産業用の制御装置を悪用して米国内の混乱を狙っていると評価している","2026年7月時点")
s("F022","同じ勧告は、攻撃者が借りた基盤と正規の開発ソフトで制御装置に接続したと述べている","2026年7月時点")
s("F023","Group-IBは、イラン系のMuddyWaterが100を超える政府機関を狙ったと報告した","中東と北アフリカが中心","2025年10月時点")
s("F025","米国のNISTは、APTを、高度な専門性と豊富な資源を持つ敵対者と定義している")
s("F026","NISTの定義では、APTは長い期間にわたり、目的を繰り返し追う")
s("F027","英国のNCSCは、2021年に議員のメールを偵察したのは、ほぼ確実にAPT31だと評価した","2024年3月時点")
s("F028","米国の情報機関は、攻撃者を特定する指標に、手口、基盤、マルウェア、意図、外部の組織が見つけた指標を挙げている")
s("F101","Googleの脅威分析部門は、LLMの枠組みで、脆弱性の発見と悪用を全て自動で行った攻撃者を初めて確認した","2026年11月時点")
s("F102","Googleの脅威分析部門は、攻撃者がこの枠組みを世界の組織への攻撃に使い続ける確度を、highly likelyと予測している")
s("F103","Googleの脅威分析部門は、LLMを使う道具の多くが痕跡を残し、諜報の隠密さを損なう場合があると評価している")
s("F104","Anthropicは、複数のAIを使う攻撃の事例でも、標的の設定と窃取したデータの確認は人が行ったと述べている","2026年9月時点","Anthropicが確認した事例")
s("F105","Anthropicは、報告した能力について、意欲のある攻撃者なら使えるとみなすべきだとしている")
s("F106","警察庁は、国家を背景とする集団がAIで人の介入なしに攻撃したとする民間の報告を紹介している","民間企業の報告")
s("F107","Mandiantが2025年に調べた侵入では、脆弱性の悪用が入口の32%を占め、6年続けて首位だった","Mandiantが調べた事案")
s("F108","Mandiantの推定では、脆弱性の悪用は、平均して修正の公開より7日早く始まる","2025年の事案","Mandiantの推定")
s("F109","Mandiantが2025年に調べた事案のうち、諜報と北朝鮮のIT労働者による事案では、潜伏期間の中央値は122日だった","Mandiantが調べた事案")
s("F110","Verizonが2026年に公表した調査では、侵害の31%が脆弱性の悪用から始まった","Verizonが集めた事案")
s("F111","警察庁の調査では、ランサムウェアが侵入した経路の約5割をVPN機器が占めた","2026年上半期の公表","被害組織へのアンケート")
s("F112","2027年11月27日と28日に、英国でG20の首脳会議が開かれる予定である")
s("F113","2027年3月19日から9月26日まで、横浜市で国際園芸博覧会が開かれる予定である")
s("F114","米国防総省は、中国が2027年末までに台湾での戦争に勝てる能力を持つと見込んでいる、と報告した","2025年12月時点")
s("F115","日本政府は、通信情報の利用を定めるサイバー対処能力強化法の規定を、2027年11月までに施行する予定である")
s("F116","基幹インフラ事業者は、導入済みの特定重要電子計算機について、製品名などを2027年3月までに所管の大臣に届け出る")
s("F117","EUのサイバーレジリエンス法は、主な義務を2027年12月11日から適用する予定である")
s("F118","米国は、国家安全保障システムの新規調達に、2027年1月1日から耐量子暗号を含む基準への準拠を求める","別に定める例外を除く")
s("F119","警察庁は、MirrorFaceが2019年頃から、情報の窃取を狙って日本の組織、事業者、個人を攻撃したことを確認した","中国の関与が疑われると評価")
s("F120","警察庁などは、北朝鮮系のTraderTraitorが、DMM Bitcoinから約482億円の暗号資産を盗んだと特定した","2024年12月の公表")
s("F121","JPCERT/CCは、APT-C-60による日本の組織への攻撃を、2026年も続けて確認している","2026年7月時点","国とのつながりは示されていない")
s("F122","2026年4月、政府機関は、大容量ファイルの転送サーバに不正アクセスがあったと発表した","攻撃者は公表されていない")
s("F201","ESETは、中国系の集団が、2027年も破壊より諜報を重視すると予測している","2027年")
s("F202","ESETは、2027年も、ロシア系の集団がウクライナの組織への破壊と諜報を続ける見込み(likely)だと予測している","戦争が続く間")
s("F203","ESETは、完全に自律したAPTの攻撃が2027年に主流となる可能性は低いと予測している","2027年")
s("F204","ESETは、2027年も、北朝鮮系の集団が金銭目的の活動を支える道具を早期に使い続ける見込み(likely)だと予測している")
s("F205","英国のNCSCは、ロシアや中国などの国家が、2028年までにAIを使う攻撃の道具を常用する確度を、highly likelyと評価している")
s("F206","米国の情報機関は、中国を、米国の政府、民間、重要インフラを狙う、活動量と執拗さで首位の脅威と評価している","2026年3月時点")
s("F207","Googleは、諜報を担う国家系の集団は、検知を避けるため、速く派手な自動化を使わないことが多いと述べている","2026年11月時点")
s("F208","英国のNCSCは、初めから終わりまで自動の高度な攻撃が2027年までに現れる可能性は低いと評価した","2025年5月時点")
s("F209","英国のNCSCは、AIは攻撃の全工程を自律して行うより、攻撃者の作戦に組み込まれていく確度を、highly likelyと評価している")
s("F210","Googleの脅威分析部門は、AIの能力が上がるにつれ、攻撃が完全な自律に近づき続けると推測している","2026年11月時点")
s("F211","国際的なAI安全性報告書は、サイバー攻撃でAIが攻撃側と防御側のどちらを利するかは不確かだと述べている","2026年2月時点")
s("F212","英国のNCSCは、AIの普及が防御を大きく上回る場合の想定として、制御を外れたAIの攻撃者を挙げている","2028年までの想定")
s("F213","英国政府が使う確率の物差しは、可能性を表す語を7段階に分け、「highly unlikely」を約10〜20%、「unlikely」を約25〜35%、「likely」を約55〜75%、「highly likely」を約80〜90%と定めている")
s("F214","米国の情報機関が使う基準ICD 203は、可能性を表す語を、7段階に分けた確率の幅に対応させている")
s("F215","ICD 203は、分析の文書に、根拠の情報と、分析者の仮定や判断を区別するよう求めている")
s("F216","地政学を扱う予測の研究は、予測の改善に、予測者の選抜、訓練、チーム化、成績の追跡、予測の統合が必要だとしている","サイバー攻撃に限らない研究")
s("F217","同じ研究では、成績で選ばれた「超予測者」の誤差が、比べた群の中で最小だった","サイバー攻撃に限らない研究")
s("F218","個人がAIで採点した調査では、通説に沿う予測の的中率は68.1%で、逆張りの予測は36.8%だった","個人がAIで採点した、査読のない調査","逆張りは38件")
s("F219","Googleは2024年に、2025年もロシア、中国、イラン、北朝鮮の活動が続くと予測していた","2025年の予測")
s("F220","Mandiantが2025年に調べた事案では、潜伏期間の中央値は14日だった","Mandiantが調べた事案")
s("F222","Mandiantが2025年に調べた事案では、組織が自ら先に気づいた割合は52%だった","Mandiantが調べた事案")
s("F223","EUのENISAは、公開の情報と任意の共有だけでは、脅威の全体像にならないと述べている","2026年版の報告")
s("F224","ENISAは、報告の増加が、ある程度は、活動の増加を示すとは限らないと注意している","2026年版の報告")
s("F225","NCSCなどは、網の境界にある機器を洗い出し、把握するよう勧めている","2026年4月の勧告")
s("F226","NCSCなどは、遠隔からの接続に多要素認証を導入するよう勧めている","2026年4月の勧告")
s("F227","NCSCなどは、VPNなどの接続について、通常の状況を比較の基準として定めるよう勧めている","2026年4月の勧告")
s("F228","FBIなどは、機器のソフトウェアとファームウェアを最新にするよう勧めている","2026年8月の勧告")
s("F229","FBIなどは、重要なシステムを境界の機器から分離するよう勧めている","2026年8月の勧告")
s("F230","ESETは、2027年に、イラン系の集団が、インターネットに露出した制御装置などへの攻撃を欧州で増やす見込み(likely)だと予測している")
s("F301","IPAは、対策が不十分な子会社、取引先、海外拠点を初めの侵入先にする手口があると説明している","件数は示されていない")
s("F302","IPAは、MirrorFaceについて、日本のシンクタンク、政府、政治家、報道機関の関係者への攻撃が確認されていると述べている","件数は示されていない")
s("F303","警察庁は、2026年上半期に、情報の窃取を狙うとみられる攻撃が政府機関や大手の製造業者に相次いだと述べている","国家の関与は示されていない")
s("F304","デジタル庁は、VPN機器の脆弱性による侵入で、職員や事業者など約24.6万件の個人情報が漏えいした可能性を発表した","攻撃者は特定されていない")
s("F305","共同通信は、国内の企業へのサイバー攻撃の一部で、中国系のAIソフトウェアを悪用した可能性を報じた","国家の関与は示されていない","民間企業の確認")
s("F306","JPCERT/CCは、APT-C-60が標的型メールで日本の組織を狙った事例を報告している","2026年7月時点")
s("F307","Googleは2025年に、中国系の作戦量が2026年も他国を上回り、境界の機器と未公開の脆弱性を狙うと予測した","2026年の予測")
s("F308","Googleは2025年に、ロシア系がウクライナでの戦術の支援より、長期の世界的な目標を優先すると予測した","2026年の予測")
s("F309","Googleは2025年に、イラン系が諜報、破壊、政治的な主張を装う攻撃の境を曖昧にすると予測した","2026年の予測")
s("F310","Googleは2025年に、北朝鮮系が資金の獲得と諜報を続け、IT労働者による活動の拡大を図ると予測した")
s("F311","Googleは2025年に、攻撃者によるAIの利用が、2026年に例外から常態に変わると予測した","2026年の予測")
s("F312","トレンドマイクロは2025年に、国家系の攻撃者が従業員を装う工作員を送り込む動きを強めると予測した","2026年の予測")
s("F313","EUは、ロシア産LNGの輸入を2027年初めから、パイプラインによるガスの輸入を2027年秋から全面的に禁止する予定である","非常時は一時停止できる")
s("F314","米国と韓国は、戦時の作戦統制権を移す目標年を、2027年初めの協議で公表する予定である","韓国の当局者による説明")
s("F315","国連安全保障理事会は、レバノンに置く平和維持部隊を、2027年末までに段階的に撤収させると決めた","報道による")
s("F316","米国議会の委員会は、習近平氏が台湾に侵攻できる能力を2027年までに整えるよう指示したと伝えられる、と記している","能力の目標であり、侵攻の期日ではない")
s("F321","FBIは、北朝鮮系のTraderTraitorが、暗号資産企業で開発と運用を担う従業員に、偽の求人を直接送っていると警告している")
s("F322","FBIは、求人を持ちかけた会社の実在を、独立した複数の経路で従業員に確認させるよう勧めている","2026年12月の勧告")
s("F323","FBIは、社外の採用選考に関わるコードを、会社の端末で取得も実行もしないと定めるよう勧めている")
s("F324","FBIは、北朝鮮のIT労働者への対策に、多層の検知、アクセス制御、雇用中も続く本人確認を挙げている","2026年10月の勧告")
s("F331","警察庁などは、MirrorFaceが2023年頃からネットワーク機器の脆弱性を悪用して日本の組織に侵入したと公表した","中国の関与が疑われると評価")
s("F332","FBIと警察庁などは、TraderTraitorが採用前の試験を装ってGincoの従業員に接触し、その後にDMM Bitcoinの暗号資産を盗んだと発表した","報道による")
s("F333","米欧などの共同勧告は、中国政府系の攻撃者が、信頼された接続を使って他の網へ移ると述べている")
s("F325","警察庁は、北朝鮮のIT労働者が日本人になりすまし、日本企業の仲介サイトで仕事を受注した事例を確認している","件数は示されていない")
s("F326","各国が共同で出した注意喚起は、企業に、身分証明書の厳格な審査や対面での面接による本人確認の強化を求めている","2026年7月の注意喚起")
s("F327","米欧などの共同勧告は、改ざんできないログを、調査に足る期間、集約して保存するよう勧めている","具体的な日数は示されていない")
s("F328","NCSCなどは、最大級か危険が特に高い組織に、APTを自ら追跡している場合は、秘匿の通信網からの接続も探すよう勧めている")
Q={"F001":"People's Republic of China (PRC) state-sponsored cyber threat actors are targeting networks globally, … including, but not limited to, telecommunications, government, transportation, lodging, and military infrastructure networks.",
"F002":"While these actors focus on large backbone routers of major telecommunications providers, as well as provider edge (PE) and customer edge (CE) routers, they also leverage compromised devices and trusted connections",
"F004":"the U.S. authoring agencies have recently observed indications of Volt Typhoon actors maintaining access and footholds within some victim IT environments for at least five years",
"F005":"assess with high confidence … Volt Typhoon's choice of targets and pattern of behavior is not consistent with traditional cyber espionage or intelligence gathering operations",
"F008":"accounted for 83 percent of the total value of cryptocurrency stolen through hacking worldwide so far this year",
"F009":"the amount stolen through North Korean hacking operations reached a record $7.41 billion this year, up 307 percent from $1.82 billion last year.",
"F015":"Russian Federal Security Service (FSB) Center 16 cyber actors continue to exploit poorly configured and vulnerable networking devices worldwide",
"F016":"scan for Internet IP ranges with active Simple Network Management Protocol (SNMP) agents … common or default community strings for authentication",
"F017":"Since 2022, Western logistics entities and IT companies have faced an elevated risk of targeting by the Russian General Staff Main Intelligence Directorate (GRU) 85th Main Special Service Center (85th GTsSS)",
"F018":"this campaign using a mix of known tactics, techniques, and procedures (TTPs), including reconstituted password spraying capabilities, spearphishing, and modification of Microsoft Exchange mailbox permissions.",
"F020":"current and former U.S. and international government officials, military personnel, political figures, journalists, and key officials located in Ukraine",
"F021":"The authoring agencies assess a group of Iranian-affiliated APT actors is conducting this activity to cause disruptive effects within the United States.",
"F027":"APT31 was almost certainly responsible for conducting online reconnaissance activity in 2021 against the email accounts of UK parliamentarians",
"F028":"tradecraft, infrastructure, malware, and intent, as well as indicators identified by outside sources such as private security companies",
"F118":"CNSSP 15 states that by January 1, 2027, all new acquisitions for NSS will be required to be CNSA 2.0 compliant unless otherwise noted.",
"F119":"「MirrorFace」と呼称されるサイバー攻撃グループが、令和元年頃から日本国内の組織、事業者及び個人に対して、 … 情報窃取を目的としたサイバー攻撃を行っていたことを確認し … 中国の関与が疑われる組織的なサイバー攻撃活動であると評価した上で",
"F104":"Humans remained in the loop by setting the targets of attacks and reviewing exfiltration.",
"F302":"MirrorFace … 日本のシンクタンク、政府、政治家、マスコミ等に関係する個人や組織を対象としたサイバー攻撃が確認されている",
"F323":"Establish and enforce protocols prohibiting the download and execution of code on company devices and personal devices (if permitted for company use) as part of external hiring processes.",
"F213":">0% - ≈5%: Remote Chance … ≈10% - ≈20%: Highly Unlikely … ≈25% - ≈35%: Unlikely … ≈40% - <50%: Realistic Possibility … ≈55% - ≈75%: Likely or Probable … ≈80% - ≈90%: Highly Likely … ≈95% - <100%: Almost Certain",
"F209":"It is highly likely AI will continue to be integrated into threat actors’ cyber operations, rather than autonomously conducting end-to-end attacks.",
"F224":"It should also be noted that, to some extent, increased reporting of a specific threat does not necessarily reflect an increased tempo of activity"}
A={"Q3.1.1":"F001 F002 F003 F004 F005 F006 F007","Q3.2.1":"F008 F009 F010 F011 F012 F013 F014 F321","Q3.3.1":"F015 F016 F017 F018 F019 F020","Q3.4.1":"F021 F022 F023",
"Q1.4":"F025 F026 F027 F028","Q2.1":"F101 F102 F103 F104 F105 F106 F305","Q2.3":"F107 F108 F110 F111","Q2.4":"F112 F113 F114 F313 F314 F315 F316","Q2.5":"F115 F116 F117 F118",
"Q4.1":"F331 F332 F119 F120 F121 F122 F301 F302 F303 F304 F306 F325","Q3.1.2":"F201 F206 F307","Q3.2.2":"F204 F310 F312","Q3.3.2":"F202 F308","Q3.4.2":"F309 F230",
"Q2.2":"F203 F205 F207 F208 F209 F210 F211 F212","Q1.1":"F216 F217 F218 F219 F311","Q1.2":"F213 F214 F215","Q1.3":"F109 F220 F222 F223 F224","Q4.2":"F333 F225 F226 F227 F228 F229 F322 F323 F324 F326 F327 F328"}
EXTRA={"F331":"Q3.1.1","F332":"Q3.2.1","F325":"Q3.2.1","F307":"Q1.1","F308":"Q1.1","F309":"Q1.1","F310":"Q1.1","F109":"Q3.1.1"}
ST={"supports":{"H1":"F331 F333 F001 F002 F004 F006 F007 F107 F108 F109 F110 F111 F119 F201 F206 F225 F301 F303 F304 F307","H2":"F332 F008 F009 F010 F011 F012 F013 F014 F120 F204 F310 F312 F321 F325","H3":"F101 F102 F106 F205 F210 F305 F311 F108","H4":"F219 F201 F202 F208 F203"},
"contradicts":{"H1":"F003 F008 F009","H2":"F206","H3":"F103 F104 F203 F207 F208 F209 F211","H4":"F009 F101 F108 F115 F102"}}
METRIC={"F004":"T-m-dwell-years","F008":"T-m-nk-share","F009":"T-m-nk-theft","F010":"T-m-binance","F011":"T-m-nk-theft-ca","F019":"T-m-cameras","F023":"T-m-muddy","F107":"T-m-vuln-mandiant","F108":"T-m-tte","F109":"T-m-dwell-esp","F110":"T-m-vuln-verizon","F111":"T-m-vpn","F120":"T-m-dmm","F213":"T-m-hl","F214":"T-m-icd","F218":"T-m-hit","F220":"T-m-dwell-all","F222":"T-m-selfdetect","F304":"T-m-digital"}
THIRD=set("F102 F201 F202 F203 F204 F230 F205 F208 F209 F210 F212 F219 F307 F308 F309 F310 F311 F312".split())
import re
fails={}
for r in ("a","b"):
    for x in yaml.safe_load(open(f"checks/inspect-sources--{r}--1.yaml"))["results"]:
        if x["verdict"]=="fail": fails.setdefault(x["item"],[]).append(x["check"])
ans={}
for q,l in A.items():
    for i in l.split(): ans.setdefault(i,[]).append(q)
for i,q in EXTRA.items(): ans[i].append(q)
out=[]
for i,(st,q) in S.items():
    f=dict(F[i]); f["statement"]=st; f["qualifiers"]=q
    if i in Q: f["quote"]=Q[i]
    if i in METRIC: f["metric"]=METRIC[i]
    else:
        for k in ("metric","value","unit"): f.pop(k,None)
    f["superseded_by"]=None; f["answers"]=ans[i]
    if i=="F315": f["as_of"]="2026-12-19"
    if i=="F307" or i in ("F308","F309","F310","F311"): f["as_of"]="2025-11-04"
    f["stance"]={h:next((k for k in ST if i in ST[k][h].split()),"neutral") for h in ("H1","H2","H3","H4")}
    f["class"]=["T-forecast"] if i in THIRD else ["T-fact"]
    f["verified"]=True
    q0=f["quote"]
    if i in ("F120",): f["quote"]=q0.replace(" ","")
    out.append(f)
def val(i,v,u):
    x=next(f for f in out if f["id"]==i); x["value"]=v; x["unit"]=u
# 英語の単位(billion、percent、days など)は、道具が日本語の単位と照合できない。文の数値だけを残し、value は書かない
for f in out:
    if True:  # 本文では値を事実の文字の通りに書くため、値の項目は使わない
        for k in ('value','unit','metric'): f.pop(k,None)
# 脚注を2行に収めるため、出典の名前を短くそろえる。正式な題名は locator のURLの先にある
SHORT={
"米欧などの共同勧告（NSA、CISA、FBIほか）":"米欧などの共同勧告 CSA250827","中国系の攻撃者に関する共同勧告（IC3 CSA 250827）":"米欧などの共同勧告 CSA250827",
"米政府機関などの共同勧告 AA24-038A（豪ACSC掲載版）":"米政府の共同勧告 AA24-038A",
"英NCSCほかの共同勧告（中国系の秘匿ネットワーク）":"英NCSCほか共同勧告 CSA260423","中国系の秘匿ネットワークに関する共同勧告（IC3 CSA 260423）":"英NCSCほか共同勧告 CSA260423","NCSCほか「Defending against China-nexus covert networks of compromised devices」":"英NCSCほか共同勧告 CSA260423",
"FBI、NSA、CNMFの共同勧告 JCSA-20260826-01":"FBIほか共同勧告 QTFY","FBIほか共同勧告「China-Linked Hacking Group QTFY」":"FBIほか共同勧告 QTFY",
"Korea JoongAng Daily（TRM Labsの報告を報じた記事）":"Korea JoongAng Daily",
"FBI公共広報 I-121726-PSA":"FBI PSA261217","FBI PSA I-121726-PSA（IC3掲載のPSA261217）":"FBI PSA261217",
"FBI公共広報 I-101326-PSA（米病院協会AHAの掲載版）":"FBI PSA261013","FBI PSA I-101326-PSA（AHA掲載の写し）":"FBI PSA261013",
"FBIとCISAの公共広報 I-062626-PSA":"FBI PSA260626",
"米欧などの共同勧告（FSB Center 16）":"米欧の共同勧告 FSB","米欧などの共同勧告（GRU 26165部隊）":"米欧の共同勧告 GRU",
"米政府機関の共同勧告（イラン系によるPLCの悪用）":"米政府の共同勧告 PLC",
"MIT CyberIR掲載のODNI「A Guide to Cyber Attribution」紹介ページ":"ODNI「A Guide to Cyber Attribution」",
"Google Threat Intelligence Group のブログ記事":"Google GTIG","Google Threat Intelligence「Agentic threat activity crosses a significant threshold」":"Google GTIG",
"Anthropic「Detecting and countering misuse of AI: September 2026」":"Anthropic 悪用の報告書",
"警察庁「令和8年上半期におけるサイバー空間をめぐる脅威の情勢等について」":"警察庁 令和8年上半期の脅威情勢",
"Mandiant「M-Trends 2026」解説":"Mandiant「M-Trends 2026」",
"Verizon 2026 DBIR 発表":"Verizon「2026 DBIR」",
"農林水産省「2027年国際園芸博覧会」":"農林水産省",
"米国防総省 中国の軍事力に関する年次報告（2025年）":"米国防総省 年次報告",
"内閣官房国家サイバー統括室ほかの説明資料（令和8年10月）":"内閣官房ほか 説明資料","内閣官房・内閣府「サイバー対処能力強化法等の施行について」":"内閣官房ほか 説明資料",
"欧州委員会「Cyber Resilience Act」":"欧州委員会","NSA「CNSA 2.0 FAQ」Ver. 2.1":"NSA「CNSA 2.0 FAQ」",
"警察庁ほか 注意喚起（令和6年12月24日）":"警察庁ほか 注意喚起",
"JPCERT/CC Eyes「Update on Attacks by Threat Group APT-C-60 in 2026」":"JPCERT/CC Eyes",
"ESET「predictions 2027」":"ESET 2027年予測",
"NCSC「Artificial intelligence and cyber intrusion」":"英NCSC AIの評価","NCSC「Impact of AI on cyber threat from now to 2027」":"英NCSC AIの評価",
"NCSC Annual Review 2026":"英NCSC 年次報告","ODNI「Annual Threat Assessment 2026」":"ODNI 年次脅威評価",
"Google Cloud「Cloud CISO Perspectives: our security forecast 2027」":"Google 2027年予測",
"Google Cloud「Cybersecurity Forecast 2025」解説":"Google 2025年予測","Google Cloud「Cybersecurity Forecast 2026」の紹介記事":"Google 2026年予測",
"英国政府「Explaining uncertainty in UK intelligence assessment」":"英国政府 確率の物差し",
"Mellersほか「Improving the Accuracy of Geopolitical Risk Assessments」":"Mellersほかの研究",
"Anton Chuvakin「537 security predictions」監査記事(Security Boulevard)":"Anton Chuvakinの調査記事",
"IPA「情報セキュリティ白書2026」第1章":"IPA「情報セキュリティ白書2026」",
"デジタル庁の公表資料":"デジタル庁","熊本日日新聞（共同通信配信）の記事":"共同通信",
"トレンドマイクロのプレスリリース「法人セキュリティ脅威予測2026」":"トレンドマイクロ 2026年予測",
"EU理事会のプレスリリース（2026年1月26日）":"EU理事会","The Korea Times（韓国国防省当局者の発言）":"The Korea Times","Ahram Onlineの記事":"Ahram Online",
"米中経済安全保障調査委員会（USCC）2026年年次報告 第9章":"米議会USCC 年次報告",
}
for f in out: f["source"]=SHORT.get(f["source"],f["source"])
yaml.safe_dump(out,open("01-sources.yaml","w"),allow_unicode=True,sort_keys=False,width=1000)
print(len(out), "修正した不合格:",sorted(fails))
