// 標準入力の JSON(文字列の配列)を形態素に分け、文字列ごとに [表層形, 品詞, 品詞細分類1, 基本形] の配列を返す。
// tools/check.py が KX-11 で使う。形態素解析は textlint と一緒に入る kuromojin による。
const { tokenize } = require("kuromojin");
let input = "";
process.stdin.on("data", (c) => (input += c));
process.stdin.on("end", async () => {
  const texts = JSON.parse(input);
  const out = [];
  for (const t of texts) {
    const tokens = await tokenize(t);
    out.push(tokens.map((k) => [k.surface_form, k.pos, k.pos_detail_1, k.basic_form]));
  }
  process.stdout.write(JSON.stringify(out));
});
