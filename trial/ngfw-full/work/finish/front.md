# 仕上げの原稿

この原稿から、発表用のスライドを作る。見た目、図、配置は、文の中身と「関係」を見て決める。文は、次の決まりを守る。

1. 「要点」と「題」は、一字も変えずに、画面に載せる。まとめと目次の文も、変えない。
2. 「中身」の文は、短くしたり、図や表にしたりしてよい。数値、単位、「以上」「約」「場合がある」「原則として」「〜に限り」は変えず、落とさない。
3. 「語」に挙げた語は、別の語に言い換えない。
4. 原稿にない事実、数値、理由、例を足さない。
5. 「脚注」は、スライドの下に小さく、変えずに載せる。
6. 1件を1枚にする。分けたり、まとめたりしない。
7. 文字は、画像にせず、編集できる文字のまま置く。
8. 「関係」は、図や配置を選ぶ手がかりにする。この語は画面に載せない。中身にない関係を、矢印や囲みで示さない。
9. ノートは書かない。道具が書く。

語: 検知漏れ、誤検知、調整、Management Center、Threat Defense、Snort、Talos、侵入ポリシー、アクセス制御ポリシー、ネットワーク分析ポリシー、ファイルポリシー、適用、プレフィルタ、Security Intelligence、Fastpath、既定の動作、ルール、検知モード、防御モード、ルールグループ、侵入イベント、Unified Events、パケットビュー、ホストプロファイル、影響レベル、基本ポリシー、変数、変数セット、ホストの情報、ネットワーク検出、推奨ルール、しきい値、抑制、EVE、ポートスキャン、監視モード、保護モード、検出モード、感度、Ignore Scanner、Ignore Target、独自のフィード、Do Not Block、クリーンリスト、ロールバック

## cover(表紙)

- 版: 8ee087b4
- 題: Cisco Secure Firewall の誤検知を減らす調整の手引き 詳しい版
- 中身の見出し: 対象
  - Management Center で管理する Secure Firewall Threat Defense と、Snort 3 の侵入防御
- 中身の見出し: 読み手
  - Firepower や Secure Firewall に慣れていない、運用担当の技術者
- 中身の見出し: 前提
  - ネットワークとファイアウォールの基礎を知っていること。画面の操作は文字で示す
- 中身の見出し: 根拠
  - Cisco の公式の文書。脚注に版も年もないものは、7.7 版のガイドの章である
- 中身の見出し: 位置づけ
  - 公式の文書をもとにまとめた、Cisco の公式ではない資料（2026年12月）

## summary(要約)

- 版: 7c1b07c2
- 題: 要約
- 要点: 誤検知は、原因を確かめ、影響の範囲がいちばん狭い方法で直し、変更の前後を比べる。EVE（暗号化通信の分析）などの機能は、監視か検出だけで始める
- 中身の見出し: 第1章 製品の全体像と名前
  - Management Center で作った設定を機器に適用し、機器の Snort が通信の中身を調べる
- 中身の見出し: 第2章 通信が検査される順序
  - 通信はプレフィルタ、Security Intelligence、アクセス制御の順に調べ、許可した通信は中身も検査する
- 中身の見出し: 第3章 誤検知とルールの読み方
  - 誤検知の影響は検査のモードで変わり、反応したルールは番号と書き方から読み取れる
- 中身の見出し: 第4章 イベントを見る画面と項目
  - 侵入イベントは Unified Events などの画面で開き、影響レベル、優先度、処理の結果を見る
- 中身の見出し: 第5章 調整の前に整える土台
  - 推奨の基本ポリシー、守るネットワーク、ホストの情報を整え、検知モードで確かめる
- 中身の見出し: 第6章 誤検知の確かめ方
  - 誤検知かどうかは件数や影響レベルだけで決めず、一致した理由とパケットから原因を見分ける
- 中身の見出し: 第7章 侵入防御の調整の選び方
  - 方法ごとの影響を比べ、影響の範囲がいちばん狭いものを選ぶ
- 中身の見出し: 第8章 侵入防御のほかの誤検知の減らし方
  - EVE、ポートスキャン、独自のフィードは監視か検出だけで始め、誤った遮断と判定は例外の登録で直す
- 中身の見出し: 第9章 調整の後の確認と見直し
  - 大きな検査の変更の前後を比べ、戻す手順を備え、残した設定と例外の登録を定期的に見直す
- 中身の見出し: 第10章 架空の例で通す調整の手順
  - 原因が違えば選ぶ方法も違うが、理由の確認、狭い変更、前後の比較という順は変わらない

## toc(目次)

- 版: 263be0af
- 題: 目次
- 中身の見出し: 1 製品の全体像と名前
  - 1.1 製品の名前と役割
  - 1.2 設定を届ける流れ
- 中身の見出し: 2 通信が検査される順序
  - 2.1 検査の順
  - 2.2 アクセス制御のルール
  - 2.3 許可した通信の検査
- 中身の見出し: 3 誤検知とルールの読み方
  - 3.1 誤検知の影響
  - 3.2 ルールの構造と番号
- 中身の見出し: 4 イベントを見る画面と項目
  - 4.1 イベントの種類と記録
  - 4.2 イベントを見る画面
  - 4.3 侵入イベントの項目
- 中身の見出し: 5 調整の前に整える土台
  - 5.1 基本ポリシー
  - 5.2 変数
  - 5.3 ホストの情報
  - 5.4 検知モードの使い方
- 中身の見出し: 6 誤検知の確かめ方
  - 6.1 調べる順
  - 6.2 影響レベルの読み方
  - 6.3 パケットとルールの確認
  - 6.4 原因の見分け
- 中身の見出し: 7 侵入防御の調整の選び方
  - 7.1 方法の全体と選び方
  - 7.2 対象の通信を分ける
  - 7.3 ルールの動作の変更
  - 7.4 しきい値と抑制
  - 7.5 自作のルールと編集の注意
- 中身の見出し: 8 侵入防御のほかの誤検知の減らし方
  - 8.1 EVE
  - 8.2 ポートスキャンの検出
  - 8.3 評価の悪い相手の遮断
  - 8.4 URL の制御
  - 8.5 ファイルの検査
- 中身の見出し: 9 調整の後の確認と見直し
  - 9.1 適用と確認
  - 9.2 調整の戻し方
  - 9.3 定期の見直し
- 中身の見出し: 10 架空の例で通す調整の手順
  - 10.1 スキャナの通信の例
  - 10.2 業務の通信の例
- 中身: 出典の一覧

## sources-1(出典の一覧)

- 版: aaef5fc2
- 題: 出典の一覧(1/6)
- 中身: Cisco Secure Firewall(secure.cisco.com、2026年8月)(5、6ページ)
- 中身: Management Center Overview(7ページ)
- 中身: Device Registration(7、90ページ)
- 中身: Access Control Policy(secure.cisco.com、2026年8月)(7、11、12、13、14、17、18、19、21、22、23、24、25、69、71、78、82、93、109、111、115、117、124、125、132、142、167ページ)
- 中身: Snort 3 Adoption(secure.cisco.com、2026年8月)(8、9、10、11、21、26、29、78、91、106、110、114、120、122、125、127、128、171ページ)
- 中身: Threat Capabilities of Cisco Secure Firewall(secure.cisco.com、2026年8月)(8、10、14、36、55、92、97、98、170ページ)
- 中身: Intrusion Policy(secure.cisco.com、7.3 版)(8、13、28、29、35、38、42、61、62、63、64、66、67、68、69、73、74、75、76、112、113、116、117、118、128、161、171、172ページ)

## sources-2(出典の一覧)

- 版: 5a9e7454
- 題: 出典の一覧(2/6)
- 中身: Object Management(10、38、69、141、142、144、150ページ)
- 中身: Malware and File Policy(secure.cisco.com、2026年8月)(11、22、27ページ)
- 中身: Threat Protection Best Practices(secure.cisco.com、10.1 版)(11、14、17、19、20、33、36、53、61、62、63、64、65、67、68、69、73、74、81、82、83、84、88、94、95、99、102、103、104、105、110、112、131、133、135、137、138、139、140、141、142、143、145、156、159、160、161、162、165、166、168、169、170、171、172ページ)
- 中身: Licenses(14、132ページ)
- 中身: Security Intelligence(17、18、108、141、142、143、144ページ)
- 中身: Access Control Rules(17、22、23、26、109、110、112、146、155、171ページ)
- 中身: Prefilter Policies(17、18、96、102、104、107、108、109、111、165、167、168ページ)
- 中身: Logging Best Practices(secure.cisco.com、2026年8月)(18、48、78ページ)
- 中身: Decryption Policy(secure.cisco.com、2026年8月)(20ページ)
- 中身: Intrusion Overview(28、42、62、160ページ)

## sources-3(出典の一覧)

- 版: 62364d39
- 題: 出典の一覧(3/6)
- 中身: Elephant Flow Throttling(secure.cisco.com、2026年8月)(30、99ページ)
- 中身: Elephant Flow Detection(30ページ)
- 中身: Options to Reduce False Positive Intrusions(Document ID 117909、2014年7月10日)(33、102、104、119、121、122、162ページ)
- 中身: Edit Snort 3 Intrusion Policies(cisco.com、2026-12 閲覧)(34、41、63、76、77、102、114、115、117、118、125、126、128、157ページ)
- 中身: Snort 3 Rule Writing Guide(docs.snort.org、2026-12 閲覧)(37、38、39、40、55、97ページ)
- 中身: Intrusion Events(40、45、49、52、54、55、56、57、58、85、86、87、88、90、97、170ページ)
- 中身: Tune Intrusion Policies Using Rules(cisco.com、2026-12 閲覧)(40、77、119、121、123、124、125ページ)
- 中身: Connection Events(45ページ)
- 中身: File/Malware Events(45、149ページ)
- 中身: Connection Logging(46、47、93ページ)
- 中身: System Configuration(48ページ)

## sources-4(出典の一覧)

- 版: 0826d8bd
- 題: 出典の一覧(4/6)
- 中身: Unified Events(49、50、51、156ページ)
- 中身: Context Explorer(49ページ)
- 中身: SnortML(secure.cisco.com、2026年8月)(50、65、82、92、98、114、115、171ページ)
- 中身: Workflows(51ページ)
- 中身: Event Search(51ページ)
- 中身: Host Profiles(53、88、94、166ページ)
- 中身: Inline Sets and Passive Interfaces(56、62、76、154ページ)
- 中身: Network Discovery Policy(secure.cisco.com、2026年8月)(70、71、72、89ページ)
- 中身: Network Discovery Policies(72ページ)
- 中身: Tenable Connector(secure.cisco.com、2026年12月)(75、113ページ)
- 中身: Create a Custom Snort 3 Intrusion Policy(cisco.com、2026-12 閲覧)(77ページ)
- 中身: External Alerting(78ページ)

## sources-5(出典の一覧)

- 版: 3cc5a22e
- 題: 出典の一覧(5/6)
- 中身: Access Control Policies(78、111、167、168、172ページ)
- 中身: Network Discovery Overview(88ページ)
- 中身: Device Settings(90ページ)
- 中身: Advanced Logging(secure.cisco.com、2026年12月)(97ページ)
- 中身: What's New in 10.1(secure.cisco.com、10.1 版)(98ページ)
- 中身: Access Control Rule Configuration to Perform Intrusion Prevention(cisco.com、2026-12 閲覧)(110ページ)
- 中身: Understanding EVE(secure.cisco.com、2026年8月)(131、133、134ページ)
- 中身: Encrypted Visibility Engine(131、132、133、134、135、161ページ)
- 中身: EVE Exception List(secure.cisco.com、2026年8月)(134ページ)
- 中身: Threat Detection(136、137、138、140ページ)
- 中身: Port Scan Detection(secure.cisco.com、2026年8月)(136、140ページ)
- 中身: URL Filtering(145、146、147ページ)

## sources-6(出典の一覧)

- 版: 0c846e26
- 題: 出典の一覧(6/6)
- 中身: Lookups(147ページ)
- 中身: File Policies(148、149、150ページ)
- 中身: Configuration Deployment(153、154、158ページ)
- 中身: Import/Export(159ページ)
- 中身: Backup/Restore(159ページ)
- 中身: Updates(Management Center Administration Guide、7.6 版)(160ページ)
- 中身: Troubleshooting(162ページ)
- 中身: Health(162ページ)
- 中身: Policy Analyzer and Optimizer(secure.cisco.com、2026年8月)(168、172ページ)
