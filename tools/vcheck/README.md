# vcheck: 目視の確認を安い方法から順に試す

画面やスライドの見た目、証拠の画像を AI が確かめるときに使う。画像をそのまま AI に見せると、1280×720 の画像1枚で約1,200トークンかかる。安い方法から順に試し、画像は差のある部分だけを切り出して見せる。

## 段階

| 段階 | 方法 | AI が読むもの | 使う場面 |
|---|---|---|---|
| 1 構造 | Playwright で画面を開き、見えている文字を位置つきで読む(`dom`) | 文字 | HTML や Web の画面がある |
| 2 比較 | 前回の正しい画像とのピクセルの差(`diff`) | なし(差の範囲の座標だけ) | 前回の正しい画像がある |
| 3 OCR | Tesseract で文字に起こす(`ocr`) | 文字 | 構造が取れない画像(PDF の画像、証拠のスクリーンショット) |
| 4 画像 | 差のある部分を、重なる文字の塊ごと切り出して縮める(`crop`) | 小さな画像 | 段階1〜3で判断できない見た目 |

`run` は段階1から4を順に試す。差がなければ段階2で止まり、画像を作らない。

## 使い方

```
python3 tools/vcheck/vcheck.py run <PNG かディレクトリ> [--base <前回の PNG かディレクトリ>] [--html <HTML かディレクトリ か URL>]
        [--expect <あるはずの文字> ...] [--log <記録.jsonl>] [--label <名前>] [--quiet] [--show-text]
python3 tools/vcheck/vcheck.py run [<撮った画像の置き場>] --url <URL> [--size 1280x720] [--full] [--base <前回の PNG>] [--expect ...]
python3 tools/vcheck/vcheck.py shot <URL か HTML> --out <PNG> [--size 1280x720] [--full]
python3 tools/vcheck/vcheck.py dom <URL か HTML> [--mode text|aria] [--size 1280x720]
python3 tools/vcheck/vcheck.py diff <新しい PNG> <前回の PNG>
python3 tools/vcheck/vcheck.py ocr <画像> [--box x,y,w,h] [--lang jpn+eng]
python3 tools/vcheck/vcheck.py crop <画像> --box x,y,w,h --out <出力>
python3 tools/vcheck/vcheck.py tokens <ファイル ...>
python3 tools/vcheck/vcheck.py report <記録.jsonl>
python3 tools/vcheck/vcheck.py selftest
```

- ディレクトリを渡すと、同じ名前の PNG と HTML を対にする。`--expect` は、全体のどこかにあるかを確かめる。
- `--url` は、Web の画面を撮ってから確かめる。撮った画像を対象にし、同じ URL を構造として読む。前回の撮影を `--base` に渡せば、変わった箇所だけを切り出す。
- 構造の文字には、入力欄の値、選択肢、画像の代わりの文字(alt)も入る。パスワードは伏せる。
- 結果の印: `unchanged`(前回と同じ)、`ok`(文字を確かめ、見る画像なし)、`look`(「見る」の画像を AI が見る)、`missing-text`(あるはずの文字がない)。終了コードは、`look` か `missing-text` があれば1。
- `look` の画像だけを AI が開く。「差の中の文字」で判断できれば、画像は開かなくてよい。
- `--log` の記録に、この方法のトークン数と、全画像を見る場合のトークン数を1行ずつ足す。`report` で集計する。

## 守ること

- 比較の相手(`--base`)は、確かめて正しいと決めた画像にする。正しくない画像と同じなら、正しくないまま `unchanged` になる。
- OCR は数字と記号を取り違える(試しでは「9,876」を「9.876」と読んだ)。数値の正しさは OCR で決めない。構造か元のデータで確かめる。
- 画像を見るのは段階4の切り出しだけにする。全体の画像を開くのは、切り出しで判断できないときに限る。

## トークン数の見積もり

- 画像: Claude の資料の式による。28px 四方で1トークン。Claude 4.7 以降は長辺 2,576px かつ 4,784 トークンを上限に縮める([出典](https://platform.claude.com/docs/en/build-with-claude/vision)、2026-12-19 確認)。
- 文字: ASCII は4字で1、それ以外は1字で1とする。日本語を多めに数えるため、節約は小さめに出る。実際の値とは照合していない。

## 依存とライセンス

| ソフト | 版(2026-12-19) | ライセンス | 入れ方 |
|---|---|---|---|
| Pillow | 13.0 | MIT-CMU(HPND) | 既存 |
| Playwright(Node.js) | 1.63.0 | Apache-2.0 | 既存(`render.py` と共用) |
| Tesseract | 5.3.4 | Apache-2.0 | `apt-get install tesseract-ocr tesseract-ocr-jpn` |
| Tesseract の日本語データ(tesseract-ocr-jpn) | 4.1.0 | Apache-2.0 | 同上 |
| Leptonica(Tesseract が使う) | Ubuntu 24.04 の版 | BSD 系(Leptonica の許諾) | 同上 |

Tesseract は、このコンテナに入れただけで、環境の設定(セットアップの手順)には入れていない。`ocr` は Tesseract がなければ止まる。段階1、2、4は Tesseract なしで動く。

## ほかのプロジェクトで使う

このディレクトリは、ほかのファイルに依存しない。`vcheck.py` と `dom.js` を写せば動く。PPTX-Planner は公開リポジトリなので、認証なしで取れる。

```
REF=claude/jolly-hamilton-8253us   # 版を固定するときは、コミットの SHA にする
mkdir -p tools/vcheck
for f in vcheck.py dom.js README.md; do
  curl -fsSL -o tools/vcheck/$f https://raw.githubusercontent.com/zyuuryuu/PPTX-Planner/$REF/tools/vcheck/$f
done
python3 tools/vcheck/vcheck.py selftest
```

- 自己確認は、使えない段階(Tesseract がない、Playwright がない)を `skip` と出して続ける。
- Playwright は、そのプロジェクトの `node_modules` にあればそれを使い、なければグローバルに入ったものを使う。
- Tesseract などのソフトを入れるかは、そのプロジェクトの決まりに従う。

### 場面ごとの使い方

| 場面 | 命令の例 |
|---|---|
| Web アプリの画面(UI) | `run --url http://localhost:3000/form --base shots/form.png --expect 送信する` |
| 描き直したスライドや帳票(HTML あり) | `run build/slides --base prev/slides --html build/slides --quiet` |
| 証拠のスクリーンショット(構造なし) | `run evidence.png --expect "エラー 0件"`(OCR で探す) |
| UI の部品の名前と役割 | `dom http://localhost:3000 --mode aria` |
