"""原稿の直し(9回目)。3回目の通読の指摘を直す。1回だけ実行する。"""
import re, pathlib
src = (pathlib.Path(__file__).parent / "edit1.py").read_text().split('rep("ch1-s1"')[0]
exec(compile(src, __file__, "exec"))
def put(sid, n, text=None, label=None):
    d = X[sid]["body"]["data"][n]
    if text: d["text"] = text
    if label: d["label"] = label
put("ch2-s5", 3, "過去の頻度は約半分である。中国系についての国際勧告への署名が2024年から毎年続くことで上げ、公表のない年があるため「やや高い（約55〜75%）」に留めた。")
put("ch2-s2", 8, "B、D、G、Hの4件である。B、G、Hは直近の報告と専門の機関による見通し、Dは過去に例がないことを出発点とした。")
put("ch1-s4", 0, "APTに限らない侵入で、脆弱性の悪用が、入口の首位を保つ")
put("ch10-s9", 4, "北朝鮮系の窃取額。日本の例も含むが、世界の合計を問う予測のため、重点は予測Eで追う。")
put("ch11-s8", 1, "集めた事実に、主流になった例や日本で止まった例がない。Bには、主流になる可能性は低いとの見通しもある。")
put("ch8-s9", 7, "2028年3月までに、ESETか米欧の公的機関が、2027年の、ロシア系によるウクライナへの攻撃を報告する")
put("ch8-s9", 8, "同じ期限までに、どの機関も該当する攻撃を報告しない。停戦か和平合意が発効すれば、判定しない。")
put("ch7-s11", 3, "手がかりは対策の呼びかけであり、活動が減ったことを示す統計は見つからない。予測Eの確度は、公表の有無（{ch7-s12}）だけで見直す。")
put("ch7-s1", 5, "Symantecは、米国の医療と非営利の4組織への攻撃に、北朝鮮系も使うMedusaが使われたと報告した。全てが北朝鮮系の攻撃かは不明である。", "ランサムウェア / Medusa")
put("ch6-s8", 0, "取り出した設定が、承認済みの最新版と違う")
add("ch6-s8", 6, "見る順（この資料の提案）", "稼働中の機器設定を、最初に見る手がかりとする")
put("ch5-s6", 6, "攻撃者が、検知を避けることを重んじ続ける")
put("ch6-s14", 6, "攻撃者が、日本では破壊より諜報を重んじ続け、台湾をめぐる武力の衝突が起きない")
put("ch11-s4", 1, label="Verizonの年次報告「DBIR」")
for x in X.values():
    for d in x["body"]["data"]:
        d["text"] = re.sub(r"(?<!「)(\{(?:ch|ap)[-0-9a-z]+\})", r"「\1」", d["text"]) if x["id"] != "ch1-s4" or "8件" in d["text"] else d["text"]
for p, d in F.items(): p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000))
