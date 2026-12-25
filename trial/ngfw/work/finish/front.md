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

語: 誤検知、検知漏れ、調整、基本ポリシー、侵入ポリシー、ルール、推奨ルール、ホストの情報、ネットワーク検出、変数、検知モード、防御モード、侵入イベント、影響レベル、パケットビュー、しきい値、抑制、EVE、ポートスキャン、Ignore Scanner、Ignore Target、Security Intelligence、Do Not Block、クリーンリスト、監視モード、保護モード、検出モード、感度、独自のフィード、ロールバック

## cover(表紙)

- 版: d36af101
- 題: Cisco Secure Firewall の誤検知を減らす調整の手引き
- 中身の見出し: 対象
  - Management Center で管理する Secure Firewall Threat Defense と、Snort 3 の侵入防御
- 中身の見出し: 読み手
  - セキュリティの設定を調整する、運用担当の技術者
- 中身の見出し: 根拠
  - Cisco の公式の文書。版の違う文書を使うため、本文か脚注に版か年を示す
- 中身の見出し: 位置づけ
  - 公式の文書をもとにまとめた、Cisco の公式ではない資料（2026年12月）

## summary(要約)

- 版: 5c4f61d8
- 題: 要約
- 要点: 誤検知は、原因を確かめ、影響の範囲がいちばん狭い方法で直し、変更の前後を比べる。EVE などの機能は、監視か検出だけで始める
- 中身の見出し: 第1章 調整の前に整える土台
  - 推奨の基本ポリシー、守るネットワーク、ホストの情報を整え、検知モードで確かめる
- 中身の見出し: 第2章 侵入イベントの誤検知の確かめ方
  - 誤検知かどうかは影響レベルだけで決めず、パケットを確かめ、件数の多い侵入イベントは原因を見分ける
- 中身の見出し: 第3章 侵入防御の調整の選び方
  - 方法ごとの影響を比べ、影響の範囲がいちばん狭いものを選ぶ
- 中身の見出し: 第4章 侵入防御のほかの誤検知の減らし方
  - EVE、ポートスキャン、独自のフィードは監視か検出だけで始め、誤った遮断と判定は例外の登録で直す
- 中身の見出し: 第5章 調整の後の確認と見直し
  - 大きな検査の変更の前後を比べ、残した設定と例外の登録を定期的に見直す

## toc(目次)

- 版: 1dd6f85b
- 題: 目次
- 中身の見出し: 1 調整の前に整える土台
  - 1.1 基本ポリシーと変数
  - 1.2 ホストの情報と適用の段階
- 中身の見出し: 2 侵入イベントの誤検知の確かめ方
  - 2.1 イベントで見る項目
  - 2.2 原因の見分け
- 中身の見出し: 3 侵入防御の調整の選び方
  - 3.1 方法ごとの影響の違い
  - 3.2 選ぶ順
- 中身の見出し: 4 侵入防御のほかの誤検知の減らし方
  - 4.1 EVE
  - 4.2 ポートスキャンの検出
  - 4.3 評価の悪い宛先の遮断
  - 4.4 URL とファイル
- 中身の見出し: 5 調整の後の確認と見直し
  - 5.1 変更の確認と戻し方
  - 5.2 更新と見直し
- 中身: 出典の一覧

## sources-1(出典の一覧)

- 版: a2d867ee
- 題: 出典の一覧(1/2)
- 中身: Intrusion Policy(secure.cisco.com、7.3 版)(5、6、7、8、42ページ)
- 中身: Threat Protection Best Practices(secure.cisco.com、10.1 版)(5、6、7、8、15、16、24、25、28、29、30、32、33、34、35、40、41、42ページ)
- 中身: Network Discovery Policy(secure.cisco.com、2026年8月)(8ページ)
- 中身: Edit Snort 3 Intrusion Policies(cisco.com、2026-12 閲覧)(9、21、41ページ)
- 中身: Create a Custom Snort 3 Intrusion Policy(cisco.com、2026-12 閲覧)(9ページ)
- 中身: Intrusion Events(Management Center Administration Guide、7.7 版)(12、13、14ページ)
- 中身: Network Discovery Overview(Management Center Device Configuration Guide、7.7 版)(13ページ)
- 中身: Prefilter Policies(Management Center Device Configuration Guide、7.7 版)(19、20、25ページ)
- 中身: Options to Reduce False Positive Intrusions(Document ID 117909、2014年7月10日)(22、25、43ページ)
- 中身: Snort 3 Adoption(secure.cisco.com、2026年8月)(22ページ)
- 中身: Access Control Rules(Management Center Device Configuration Guide、7.7 版)(24ページ)

## sources-2(出典の一覧)

- 版: 33205718
- 題: 出典の一覧(2/2)
- 中身: EVE Exception List(secure.cisco.com、2026年8月)(28ページ)
- 中身: Encrypted Visibility Engine(Management Center Device Configuration Guide、7.7 版)(29ページ)
- 中身: Threat Detection(Management Center Device Configuration Guide、7.7 版)(31ページ)
- 中身: Security Intelligence(Management Center Device Configuration Guide、7.7 版)(34ページ)
- 中身: URL Filtering(Management Center Device Configuration Guide、7.7 版)(36ページ)
- 中身: File Policies(Management Center Device Configuration Guide、7.7 版)(37ページ)
- 中身: Configuration Deployment(Management Center Device Configuration Guide、7.7 版)(41ページ)
- 中身: Updates(Management Center Administration Guide、7.6 版)(42ページ)
