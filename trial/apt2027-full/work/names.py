"""画面に出る略語のうち、読み手が知っている名前と、画面で説明している語を、語彙表に登録する。"""
import yaml
K = "読み手(脅威インテリジェンスの担当者)が知っている名前か用語"
S = "使うスライドの中で説明している"
N = {
 "QRコード": ("四角い模様に情報を収めた符号", K), "PC": ("個人用の計算機", K), "VS Code": ("Microsoftの開発ツール", S),
 "UNC5807": ("Salt Typhoonと活動が一部重なる呼び名", S), "UNC5221": ("中国系と疑われる集団の、Googleによる呼び名", S),
 "ITG": ("7か国の勧告が名指しした、中国の企業", S), "XJW": ("QTFYの帰属先とされる、中国の南京の企業", S),
 "TACACS+": ("ネットワーク機器の認証に使う通信の方式", K), "IPアドレス": ("通信機器の番号", K), "RDP": ("Windowsの遠隔操作の機能", S),
 "GRE": ("通信を包んで運ぶトンネルの方式", K), "JDYボットネット": ("KVボットネットの姉妹に当たる通信網", S), "TCP": ("インターネットの通信の方式", K),
 "ESENT": ("Windowsが使うデータベースの仕組み", K), "J-CSIP": ("IPAが運営する、情報共有の取り組み", S), "DBIR": ("Verizonが毎年出す報告書", S),
 "APT10": ("中国を拠点とする集団の呼び名", K), "APT28": ("GRUに属するとされる集団の呼び名", S), "APT29": ("MicrosoftがMidnight Blizzardと呼ぶ集団の別名", S),
 "APT40": ("中国政府が背景にいるとされる集団の呼び名", S), "APT42": ("イラン系の集団の呼び名", S), "UNC2452": ("APT29と同じ集団とされうる呼び名", S),
 "UNC2970": ("北朝鮮系の集団の、Googleによる呼び名", S), "TA453": ("イラン系の集団の、Proofpointによる呼び名", S), "CERT Polska": ("ポーランドの、事案に対応する公的な組織", K),
 "DNS": ("名前からIPアドレスを引く仕組み", K), "CVE": ("脆弱性に付ける番号", K), "TFTP": ("認証のない、簡単なファイル転送の方式", K), "CIA": ("米国の情報機関", K)}
p = __file__.rsplit("/", 2)[0] + "/terms.yaml"; d = yaml.safe_load(open(p)); have = {t["term"] for t in d["terms"]}
for i, (t, (de, why)) in enumerate(N.items()):
    if t not in have: d["terms"].append(dict(id=f"T-name-{i + 1}", term=t, kind="noun", definition=de, defined_in=None, no_definition=why))
yaml.safe_dump(d, open(p, "w"), allow_unicode=True, sort_keys=False, width=1000)
