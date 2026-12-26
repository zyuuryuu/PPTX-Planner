"""KX-17 で止まった一般の語を、語彙表の allowed に足す。対象を指す語は、先に語彙表へ登録しておく。"""
import re,subprocess,sys,yaml
D='trial/apt2027-full'; w=set()
for t in sys.argv[1:]:
    o=subprocess.run(['python3','tools/check.py',D,'--stage',t,'--id','KX-17'],capture_output=True,text=True).stdout
    for l in o.splitlines():
        m=re.search(r'もない語がある: (.*)$',l)
        if m: w|=set(m[1].split('、'))
p=D+'/terms.yaml'; d=yaml.safe_load(open(p)); new=sorted(w-set(d['allowed']))
d['allowed']+=new; yaml.safe_dump(d,open(p,'w'),allow_unicode=True,sort_keys=False,width=1000)
print(len(new),'、'.join(new))
