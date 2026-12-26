"""原稿の直し(5回目)。図と表に載せやすいように、中身を分ける。1回だけ実行する。"""
import re, pathlib
src = (pathlib.Path(__file__).parent / "edit1.py").read_text().split('rep("ch1-s1"')[0]
exec(compile(src, __file__, "exec"))
def put(sid, n, text=None, label=None):
    d = X[sid]["body"]["data"][n]
    if text: d["text"] = text
    if label: d["label"] = label
rep("ch2-s1", ("平均して修正の公開より7日早く始まる。首位が続く方向の材料である。", "平均して修正の公開より7日早く始まる"))
put("ch2-s1", 2, label="段階2 変化の要因（事実）")
add("ch2-s1", 3, "段階2 変化の要因（この資料の判断）", "修正より早い悪用は、首位が続く方向の材料とみる")
put("ch6-s9", 4, label="ntds.ditの作成 / 出典の機関")
add("ch6-s9", 3, "データベースの処理を記録したログ / 出典の機関", "米国の政府機関")
rep("ch11-s9", ("クラウドの事業者を侵害して", "SaaSの事業者を侵害して"))
for p, d in F.items(): p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000))
