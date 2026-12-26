"""edit11.py の直しのうち、収まらない文と、日本語の検査に当たる文を縮める。1回だけ実行する。"""
import pathlib
W = pathlib.Path(__file__).parent
exec(compile((W / "edit1.py").read_text().split('rep("ch1-s1"')[0], __file__, "exec"))
def put(sid, n, text): X[sid]["body"]["data"][n]["text"] = text
put("ch5-s6", 3, "ESETは、主流となる可能性は低いと予測した。英国のNCSCは、初めから終わりまで自動の高度な攻撃が、2027年までに現れる可能性も低いと評価した。")
put("ch5-s6", 4, "主流になることは、現れることより条件が厳しい。このため、「高い以上」とした。")
put("ch5-s6", 6, "Googleの例は一部の範囲である。警察庁の紹介も、多くのAPTがその形になったとは示していない。")
put("ch6-s14", 4, "主な根拠は、過去に例がないことである。日本での破壊に触れた見通しは、見つけていない。")
put("ch9-s8", 3, "米国の政府機関は、イラン系APTの一群が、制御装置を悪用して米国内の混乱を狙うと評価した。ESETは、2027年に欧州で、露出した制御装置などへの攻撃が増えると見込んだ。")
put("ch3-s2", 5, "8件の多くは、今の動きが続くとみる予測であり、通説に沿う側といえる")
put("ch4-s6", 4, "監視用の攻撃ツールを売る業者が、従来型の国家系集団を初めて上回った（Googleが、悪用した者を特定した件数）")
for p, d in F.items(): p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000))
