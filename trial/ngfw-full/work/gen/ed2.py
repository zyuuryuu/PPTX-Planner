"""edits-r2.txt の直しを原稿(07-slides)に当てる。番号は直す前のものなので、1回だけ使う。"""
import re,yaml,sys
R='trial/ngfw-full/07-slides/'
def parse(p):
    O={};s=None
    for l in open(p):
        l=l.rstrip('\n')
        if not l or l[0]=='#': continue
        if re.fullmatch(r'ch\d+-s\d+',l): s=l;O[s]=[];continue
        if l.startswith('src '): O[s].append(('src',None,None,l[4:].split()));continue
        m=re.fullmatch(r'([=+-])(\d+|e)(?: (?:\[(.+?)\] )?(.*))?',l); assert m,l
        O[s].append((m[1],m[2],m[3],m[4]))
    return O
if __name__=='__main__':
    O=parse(sys.argv[1])
    for n in range(1,11):
        p=f'{R}ch{n}.yaml';y=yaml.safe_load(open(p))
        for s in y:
            ops=O.get(s['id'])
            if not ops: continue
            d=s['body']['data'];out=[]
            new={'text':1}
            def put(lb,t):
                x={'label':lb,'text':t} if lb else {'text':t}; return x
            for i,x in enumerate(d):
                keep=dict(x)
                for o,k,lb,t in ops:
                    if o=='=' and k==str(i):
                        keep['text']=t
                        if lb: keep['label']=lb
                if not any(o=='-' and k==str(i) for o,k,_,_ in ops): out.append(keep)
                out+=[put(lb,t) for o,k,lb,t in ops if o=='+' and k==str(i)]
            out+=[put(lb,t) for o,k,lb,t in ops if o=='+' and k=='e']
            for o,k,_,_ in ops: assert k in(None,'e') or int(k)<len(d),(s['id'],k)
            s['body']['data']=out
            for o,_,_,t in ops:
                if o=='src': s['sources']+=[f for f in t if f not in s['sources']]
        yaml.safe_dump(y,open(p,'w'),allow_unicode=True,sort_keys=False,width=9999)
