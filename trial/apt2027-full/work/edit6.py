"""原稿の直し(6回目)。画像を見て、重なりと空欄を直す。1回だけ実行する。"""
import re, pathlib
src = (pathlib.Path(__file__).parent / "edit1.py").read_text().split('rep("ch1-s1"')[0]
exec(compile(src, __file__, "exec"))
def put(sid, n, text=None, label=None):
    d = X[sid]["body"]["data"][n]
    if text: d["text"] = text
    if label: d["label"] = label
put("ch1-s2", 5, "この資料のもの", "予測 / 誰のものか")
add("ch1-s2", 6, "判断 / 誰のものか", "この資料のもの")
add("ch1-s2", 7, "提案 / 誰のものか", "この資料のもの")
put("ch3-s4", 0, "14日", "潜伏期間の中央値 / 事案の全体")
put("ch3-s4", 1, "122日", "潜伏期間の中央値 / 諜報と、北朝鮮のIT労働者による事案")
put("ch3-s4", 2, label="公開の情報の限界")
add("ch3-s4", 2, "潜伏期間", "侵入から、組織が気づくまでの日数を指す。Mandiantが2025年に調べた事案の値である。")
put("ch4-s6", 2, "14件（数の限界は{ch3-s5}）")
put("ch4-s7", 1, "32%（首位）")
put("ch4-s11", 4, label="日本政府の方針（事実）")
put("ch5-s1", 0, "32%（6年続けて首位）", "Mandiantが2025年に調べた侵入の入口 / 脆弱性の悪用")
put("ch5-s1", 1, "11%（2位）", "Mandiantが2025年に調べた侵入の入口 / 音声を使う詐欺（音声フィッシング）")
put("ch6-s10", 5, label="国際勧告への共同署名 / 2026年")
add("ch6-s10", 4, "国際勧告への共同署名 / 2024年", "APT40に関する勧告（7月）")
add("ch6-s10", 4, "国際勧告への共同署名 / 2023年", "集めた事実では見つからない")
put("ch7-s2", 2, "主因は、10月に起きたBinanceからの窃取（TRM Labsの見方）")
put("ch7-s4", 5, "45%（Binanceの事案を除く）")
add("ch7-s4", 6, "2026年の割合の読み方", "10月30日時点の値で、Binanceの事案を除くため、ほかの年とは条件が違う")
put("ch7-s13", 3, "20.2億ドル以上（Chainalysis）")
put("ch7-s13", 5, "集計した会社は、年により違う。2025年は、TRM Labsの集計では18.2億ドルである（報道による）。2021年以前の集計は、集めていない。")
add("ch10-s2", 4, "北朝鮮のIT労働者 / 国とのつながり", "北朝鮮系である")
for p, d in F.items(): p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000))
