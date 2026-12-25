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

## ch5-cover(章扉)

- 版: 2bad5faa
- 札: 第5章
- 題: 調整の前に整える土台
- 中身の見出し: この章で答える問い
  - 誤検知を調べる前に、何を整えればよいか

## ch5-s1(本編)

- 版: 62fa2a7e
- 題: 付属の基本ポリシーの種類
- 要点: 付属の基本ポリシーは、有効なルールの範囲と、通信や性能への影響の大きさが違う
- 関係: 独立した項目の並び
- 中身の見出し: Connectivity Over Security / 有効な侵入のルール
  - 約 600（遮断するルールの一部だけ）
- 中身の見出し: Connectivity Over Security / 影響と向き不向き
  - 一般には推奨されない
- 中身の見出し: Balanced Security and Connectivity / 有効な侵入のルール
  - 通常約 15,000
- 中身の見出し: Balanced Security and Connectivity / 影響と向き不向き
  - 保護の強さと接続のしやすさの釣り合いを取る
- 中身の見出し: Security Over Connectivity / 有効な侵入のルール
  - 約 19,000（異常検知のルールを多く含む）
- 中身の見出し: Security Over Connectivity / 影響と向き不向き
  - 正当な通信にアラートを出すか、落とすことがある。負荷が増え、スループットの下がる場合がある。
- 中身の見出し: Maximum Detection / 有効な侵入のルール
  - 37,000 超
- 中身の見出し: Maximum Detection / 影響と向き不向き
  - 検証用の環境向けで、本番への適用は推奨されない
- 中身の見出し: 表の見方
  - 基本ポリシーは、侵入ポリシーの土台にする付属の設定である。件数、負荷、検証用の記述は、7.3版の解説による。
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s2(本編)

- 版: d52fc8b8
- 題: 土台に選ぶ基本ポリシー
- 要点: 基本ポリシーには、公式の文書が推奨する Balanced Security and Connectivity を選ぶ
- 関係: 2つの案の対比
- 中身の見出し: Balanced Security and Connectivity / 公式の文書の扱い
  - 推奨される基本ポリシー
- 中身の見出し: Balanced Security and Connectivity / 使う場面
  - 侵入ポリシー（侵入のルールと動作をまとめた設定）の土台
- 中身の見出し: Maximum Detection / 公式の文書の扱い
  - 限られた用途でだけ推奨
- 中身の見出し: Maximum Detection / 使う場面
  - 検知の範囲の試験と、passive の構成（通信を遮断できない構成）だけ。7.3 版の解説は、本番への適用を推奨していない。
- 中身の見出し: 土台を選んだ後の調整
  - Cisco は、付属のポリシーを基に、自社のネットワークに合わせた独自のポリシーの作成を強く勧める
- 脚注: 出典: Threat Protection Best Practices(secure.cisco.com、10.1 版)、Inline Sets and Passive Interfaces、Intrusion Overview、Intrusion Policy(secure.cisco.com、7.3 版)

## ch5-s3(本編)

- 版: e2d787d5
- 題: 侵入ポリシーを作る手順
- 要点: Policies > Intrusion で作り、アクセス制御のルールの Intrusion Policy で選ぶ
- 中身の見出し: 侵入ポリシーの画面 / 作成の開始
  - Policies > Intrusion で Create Policy を押す。設定ガイドでは、Policies > Access Control の Intrusion から開く。
- 中身の見出し: 侵入ポリシーの画面 / 土台の選択
  - 名前と Base Policy（土台にする基本ポリシー）を決める
- 中身の見出し: 侵入ポリシーの画面 / 保存
  - 侵入ポリシーを保存する
- 中身の見出し: アクセス制御ポリシーの画面 / 使う場所の指定
  - 動作が Allow のアクセス制御のルールの Intrusion Policy で、作った侵入ポリシーを選び、保存する
- 中身の見出し: 機器への適用
  - 設定を機器に適用（Deploy）して、初めて効く（第1章「設定の適用」）
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)、Edit Snort 3 Intrusion Policies(cisco.com、2026-12 閲覧)

## ch5-s4(本編)

- 版: 7b028d45
- 題: ネットワーク分析ポリシーの基本ポリシー
- 要点: ネットワーク分析ポリシーには、侵入ポリシーと同じ基本ポリシーを選ぶ
- 関係: 上位と下位
- 中身の見出し: 侵入ポリシー
  - 侵入のルールで通信を検査する設定
- 中身の見出し: ネットワーク分析ポリシー
  - 通信を検査の前に整える設定
- 中身の見出し: 同じものを選ぶ理由
  - 4種の基本ポリシーは、同じ名前どうしが組で働くよう設計されている
- 中身の見出し: 両方のポリシーで選ぶ組
  - Connectivity Over Security どうし
  - Balanced Security and Connectivity どうし
  - Security Over Connectivity どうし
  - Maximum Detection どうし
- 中身の見出し: ネットワーク分析ポリシーを割り当てる場所
  - アクセス制御ポリシーの Advanced 設定にある Default Network Analysis Policy
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s5(本編)

- 版: 17e402e5
- 題: 侵入ポリシーのルールの確認
- 要点: Snort 3 の侵入ポリシーに含まれるルールは、View Effective Policy で確かめる
- 中身の見出し: 手順 / 侵入ポリシーの表示
  - 確かめたい侵入ポリシーの、Snort 3（検査エンジンの版）の画面を開く
- 中身の見出し: 手順 / ルールの一覧の表示
  - Summary タブの View Effective Policy を開き、含まれる侵入のルールを見る
- 中身の見出し: 手順 / 絞り込み
  - Filter 欄で GID（ルールの発生元を示す番号）を指定し、侵入のルールを絞り込む
- 脚注: 出典: Threat Protection Best Practices(secure.cisco.com、10.1 版)、SnortML(secure.cisco.com、2026年8月)

## ch5-s6(本編)

- 版: 65094309
- 題: 変数の働き
- 要点: 変数は、ルールが検査するアドレスやポートを、環境に合わせて指すために使う
- 関係: 上位と下位
- 中身の見出し: 侵入のルール
  - 変数を名前で参照する
  - Talos（Cisco の脅威調査の組織）のルールの大半は、$HOME_NET と $EXTERNAL_NET を使う
- 中身の見出し: 変数
  - HOME_NET や EXTERNAL_NET という名前で、検査する対象の値を指す
- 中身の見出し: 検査する対象
  - IP アドレスやポートなどの、環境ごとの値
- 中身の見出し: 環境に合わせるところ
  - 侵入のルールではなく、変数の値を変える
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)

## ch5-s7(本編)

- 版: 13abc208
- 題: HOME_NET の設定値
- 要点: HOME_NET の値は、既定の any から、ファイアウォールが守るネットワークに変える
- 関係: 前と後の対比
- 中身の見出し: 既定 / HOME_NET の値
  - any（全てのアドレス）
- 中身の見出し: 既定 / 補足
  - 誤検知を増やす場合がある
- 中身の見出し: 設定後 / HOME_NET の値
  - ファイアウォールが守るネットワーク
- 中身の見出し: 設定後 / 補足
  - 多くの利用者は、プライベートアドレスをまとめた付属のオブジェクトを入れる。公開アドレスをネットワークで使わない場合に適する。
- 中身の見出し: 変え方
  - Default-Set は編集せず、独自の変数セットを作って HOME_NET だけを変える（第5章「変数セットの作成と選択」）
- 中身の見出し: 文書による案内の違い
  - 初心者には、変数セットを変更せずに使うことを勧める文書もある
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s8(本編)

- 版: 901628a9
- 題: EXTERNAL_NET の扱い
- 要点: EXTERNAL_NET は原則として変えず、内部の機器で誤検知が多すぎる場合だけ、変更を検討する
- 関係: 2つの案の対比
- 中身の見出し: 変えない（原則） / EXTERNAL_NET の値
  - any（全てのアドレス）のまま
- 中身の見出し: 変えない（原則） / 選ぶ場合
  - 通常の場合。HOME_NET のほかの変数の値は、変えないことが推奨される。
- 中身の見出し: 変えない（原則） / 検知への影響
  - 検知漏れはもっとも起こりにくいが、誤検知の件数は増える見込みである
- 中身の見出し: 変更を検討する（例外） / EXTERNAL_NET の値
  - HOME_NET（ファイアウォールが守るネットワーク）を除いたもの
- 中身の見出し: 変更を検討する（例外） / 選ぶ場合
  - 内部の機器で誤検知が多すぎる場合。除いた後は、内部から内部への攻撃を見逃すおそれがある。
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s9(本編)

- 版: a43f7aba
- 題: 変数セットの作成と選択
- 要点: 変数セットは Object Management で作り、侵入ポリシーを付けるルールで選び直す
- 中身の見出し: 変数セットの意味
  - 変数の値をまとめた設定である
- 中身の見出し: 手順 / 変数セットの作成
  - Objects > Object Management > Variable Set を開く。Add Variable Set を押し、名前を入れる。
- 中身の見出し: 手順 / HOME_NET の変更
  - HOME_NET の Edit を押し、守るネットワークを Include（含める項目）に入れて Save を押す。変数セットも Save で保存する。
- 中身の見出し: 手順 / 侵入ポリシーの選択
  - アクセス制御のルールで侵入ポリシーを選ぶ。変数セットは、既定で Default-Set になる。
- 中身の見出し: 手順 / 変数セットの選び直し
  - 同じルールで独自の変数セットを選び、保存する。設定を機器に適用（Deploy）して、初めて効く。
- 中身の見出し: Default-Set の扱い
  - システム提供の Default-Set は、直接編集しないことが望ましいとする文書がある
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)、Object Management、Access Control Policy(secure.cisco.com、2026年8月)

## ch5-s10(本編)

- 版: bbb734ab
- 題: ネットワーク検出の働き
- 要点: ネットワーク検出は、機器を通る通信を監視して、ホストの情報を集める
- 関係: 原因と結果のつながり
- 中身の見出し: 手順 / 監視する通信
  - 機器を通る通信
- 中身の見出し: 手順 / ネットワーク検出ポリシー
  - 検出データを作る対象を指定する設定。対象の通信を受動的に監視する。
- 中身の見出し: 手順 / 数日動かすと見られる情報
  - ホストの OS
  - サーバ
  - アプリケーション
  - 存在する可能性のある脆弱性
- 脚注: 出典: Network Discovery Policy(secure.cisco.com、2026年8月)

## ch5-s11(本編)

- 版: b5a5e5be
- 題: ホストを検出するルール
- 要点: 既定のルールではホストを検出しないため、社内のアドレス範囲を対象にルールを足す
- 中身の見出し: 既定のネットワーク検出のルール / アプリケーション
  - 検出する
- 中身の見出し: 既定のネットワーク検出のルール / ホストとユーザー
  - 検出しない
- 中身の見出し: 手順 / ルールの追加
  - Policies > Network Discovery で Add Rule を押し、ネットワーク検出のルールを足す
- 中身の見出し: 手順 / 対象の指定
  - 社内で実際に使うアドレス範囲だけを指定するのが理想である
- 中身の見出し: 手順 / 検出する種類の指定
  - ホストとともに、Applications（アプリケーション）の検出も指定する。ホストを検出するルールには、この指定が必要である。
- 中身の見出し: 手順 / 機器への適用
  - 設定を機器に適用（Deploy）して、初めて効く（第1章「設定の適用」）
- 脚注: 出典: Network Discovery Policy(secure.cisco.com、2026年8月)、Access Control Policy(secure.cisco.com、2026年8月)

## ch5-s12(本編)

- 版: b1fa0914
- 題: 検出から外す機器
- 要点: NAT の機器とロードバランサは、紛らわしいイベントを大量に生む場合があるため、検出から外すことを検討する
- 関係: 独立した項目の並び
- 中身の見出し: ネットワーク検出から外す候補
  - NAT の機器（アドレスを変換する機器）
  - ロードバランサ（通信を複数のサーバに振り分ける機器）
- 中身の見出し: 二つに共通の理由
  - 紛らわしいイベントを大量に生む場合がある
- 中身の見出し: 除外の設定
  - Policies > Network Discovery で Add Rule を押す。Action を除外とし、対象の機器を指定する。
- 中身の見出し: 除外した後の記録
  - 接続は記録されるが、その機器の検出イベントは作られない
- 中身の見出し: ホストの数の上限
  - FMC（管理側の Management Center）は、上限を超えると、既定では新しいホストの登録を止める
- 脚注: 出典: Network Discovery Policy(secure.cisco.com、2026年8月)、Network Discovery Policies

## ch5-s13(本編)

- 版: 228cec7f
- 題: 推奨ルールの働き
- 要点: 推奨ルールは、ホストの情報を使い、環境に当てはまるルールを決める
- 関係: 原因と結果のつながり
- 中身の見出し: 手順 / 基にするホストの情報
  - ネットワーク検出が集めた、ホストの OS や脆弱性などの情報
- 中身の見出し: 手順 / 推奨ルールの機能
  - どの侵入のルールが環境に当てはまるかを決める
- 中身の見出し: 結果 / ルールの追加
  - 環境に当てはまる侵入のルールを追加する
  - Snort 3 では、追加されるルールの動作は、Talos のポリシーでの状態を引き継ぐ
- 中身の見出し: 結果 / ルールの無効化
  - 無効化を受け入れる設定を有効にした場合だけ、ネットワークにない脆弱性向けの侵入のルールを無効にする（第5章「ルールの無効化を受け入れる設定」）
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s14(本編)

- 版: 1b864af7
- 題: 推奨ルールを使う時期
- 要点: 推奨ルールは、ネットワーク検出が代表的なホストの情報を集めた後に実行する
- 中身の見出し: 手順 / ホストの情報の収集
  - 代表的なホストの情報が集まるまで待つ
  - 境界の機器だけの構成では、内部の通信が十分に見えず、正確なホストの情報を得られないおそれがある
- 中身の見出し: 手順 / 推奨ルールの実行
  - 収集を終えてから、侵入ポリシーの Snort 3 Version を開く。Recommendations の Not in use を押して設定する。10.x では、次の手順とする。
  - 10.x 向けの手順では、View Effective Policy の Recommendations タブを開く。Start と Generate を押し、出たルールを見直してから Accept を押す。
- 中身の見出し: 手順 / 見直しと適用
  - 変更の案を見直してから適用する
- 中身の見出し: 手順 / 定期の更新
  - System > Tools > Scheduling のタスクで、1〜2週間ごとの更新を予定できる
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Threat Protection Best Practices(secure.cisco.com、10.1 版)

## ch5-s15(本編)

- 版: c71682fa
- 題: ルールの無効化を受け入れる設定
- 要点: 推奨によるルールの無効化は、アラートが多すぎるか性能の改善が要る場合に限って、受け入れを検討する
- 関係: 条件による分かれ道
- 中身の見出し: 対象の設定
  - Accept Recommendations to Disable Rules（推奨による無効化を受け入れる設定）
- 中身の見出し: 判断の問い
  - アラートが多すぎるか、性能の改善が要るか
- 中身の見出し: 「いいえ」の場合
  - この設定を有効にしない
- 中身の見出し: 「はい」の場合
  - この設定を有効にすることを検討する
- 中身の見出し: 「はい」の場合の注意
  - Tenable 連携の文書は、基本の保護を外し得るため、無効化の受け入れを強く非推奨とする。検討は慎重に行う。
- 中身の見出し: 問いの根拠
  - 侵入ポリシーの文書（7.3 版）。Tenable 連携の文書とは案内が違う。
- 脚注: 出典: Intrusion Policy(secure.cisco.com、7.3 版)、Tenable Connector(secure.cisco.com、2026年12月)

## ch5-s16(本編)

- 版: ed2db29c
- 題: モードの切り替え
- 要点: 検査のモードは、侵入ポリシーの編集画面の Mode で切り替える
- 関係: 2つの案の対比
- 中身の見出し: Detection（検知モード） / Block の侵入のルールに一致したとき
  - アラートだけを出す
- 中身の見出し: Detection（検知モード） / 選ぶ場合
  - パッシブの構成や、遮断させない場合
- 中身の見出し: Prevention（防御モード） / Block の侵入のルールに一致したとき
  - アラートを出し、接続を落とす
- 中身の見出し: Prevention（防御モード） / 選ぶ場合
  - インライン（通信が機器を通る形）の構成
- 中身の見出し: passive の構成
  - Threat Defense は、通信の遮断ができない
- 中身の見出し: inline tap の構成
  - 機器はパケットの複製を分析し、通信の流れを変えない
- 脚注: 出典: Edit Snort 3 Intrusion Policies(cisco.com、2026-12 閲覧)、Intrusion Policy(secure.cisco.com、7.3 版)、Inline Sets and Passive Interfaces

## ch5-s17(本編)

- 版: 272e54a7
- 題: 誤検知の多いルールの洗い出し
- 要点: 防御モードを選ぶ前に検知モードで動かすと、通信を止めずに、誤検知の多いルールを見つけられる
- 中身の見出し: 通信を止めない期間 / 検知モードでの運用
  - 侵入ポリシーの編集画面の Mode で Detection を選び、機器に適用（Deploy）する。Block の侵入のルールに一致しても、アラートだけを出す。
- 中身の見出し: 通信を止めない期間 / 誤検知の洗い出し
  - 出たアラートから、誤検知の多い侵入のルールを見つける
- 中身の見出し: 接続を落とし始める時点 / 防御モードの選択
  - Mode で Prevention を選び、機器に適用（Deploy）する。Block の侵入のルールに一致すると、接続を落とす。
- 中身の見出し: 別の操作との違い / Mode の変更
  - 侵入ポリシーの検査のモードを切り替える
- 中身の見出し: 別の操作との違い / 個別のルールの変更
  - 侵入ポリシーの画面で、侵入のルールごとに Rule Action（ルールの動作）を選ぶ（第7章「ルールの動作の変え方」）
- 脚注: 出典: Edit Snort 3 Intrusion Policies(cisco.com、2026-12 閲覧)、Create a Custom Snort 3 Intrusion Policy(cisco.com、2026-12 閲覧)、Tune Intrusion Policies Using Rules(cisco.com、2026-12 閲覧)

## ch5-s18(本編)

- 版: 8abeb2d9
- 題: 記録の送り先の準備
- 要点: 7.0 以降では、侵入イベントなどを syslog で送る設定を、アクセス制御ポリシーの Logging タブで行う
- 中身の見出し: 手順 / 送り方の選択
  - ログの外部保存に、syslog（記録を外部のサーバに送る標準の方式）を選ぶ。新規の導入には syslog が推奨される。
- 中身の見出し: 手順 / 送り先の登録
  - Policies > Actions > Alerts を開く。Create Alert から Create Syslog Alert を選び、送り先のホストを入れる。
- 中身の見出し: 手順 / 設定の場所
  - 7.0 以降では、アクセス制御ポリシーを開き、右端の More から Logging を選ぶ
- 中身の見出し: 手順 / 送信の設定
  - 既定の送り先に、登録した送り先を選ぶ。Send syslog messages for intrusion events（侵入イベントの送信）を有効にする。
- 中身の見出し: 手順 / 機器への適用
  - 保存した設定を機器に適用（Deploy）して、初めて効く（第1章「設定の適用」）
- 脚注: 出典: Snort 3 Adoption(secure.cisco.com、2026年8月)、Logging Best Practices(secure.cisco.com、2026年8月)、External Alerting、Access Control Policies、Access Control Policy(secure.cisco.com、2026年8月)

## ch5-summary(章のまとめ)

- 版: 9e8767c8
- 札: 第5章のまとめ
- 題: 調整の前に整える土台
- 要点: 推奨の基本ポリシー、守るネットワーク、ホストの情報を整え、検知モードで確かめる
- 中身: 推奨の基本ポリシーを土台にし、ネットワーク分析ポリシーにも同じものを選ぶ
- 中身: HOME_NET に守るネットワークを設定し、使う変数セットをアクセス制御のルールで選ぶ
- 中身: 守るネットワークのホストの情報を集めてから、推奨ルールで環境に合うルールを選ぶ
- 中身: 検知モードで誤検知の多いルールを見つけ、記録の送り先を用意してから、防御モードを選ぶ
