"""Column contexts of CM3 on held-out 2 MiB samples (small tables, no LSTM).

Costs for the baseline, the control and the routed transform; a real archive, decoded and compared, for the columns.
Usage, from the repository root: python3 research/context-mixer/columns_eval.py CM3 WORKDIR/ RAWDIR/ CORPUS/ OUT.json
"""
import json, os, re, subprocess, sys
N_,W,D,C,OUT=sys.argv[1:6]
BASE=dict(CM3_BITS="18",CM3_SLOT="4",CM3_LSTM="0",CM3_MCAND="32",CM3_M2="1",CM3_L2="6",CM3_L2LR="0.00015")
A="w1o2,s24,st1"
def run(b,args,**e): return subprocess.run([b,*args],env={**os.environ,**BASE,"CM3_ADD":A,**e},capture_output=True,text=True)
def cost(f,**e):
    r=run(N_,[f],**e); assert r.returncode==0,r.stderr; return int(re.search(r"(\d+) bytes",r.stdout).group(1))
def part(src,off,n,name):
    with open(src,"rb") as h: h.seek(off); open(W+name,"wb").write(h.read(n))
    return W+name
ALL="cf,cfp,cfa,cfl,cfn,cra"; M=2<<20
def route(d,fc,cc):
    L={}; f=c=0
    for b in d:
        L.setdefault((f,c),bytearray()).append(b)
        if b==10: f=c=0
        elif b==44: f=min(fc,f+1); c=0
        else: c=min(cc,c+1)
    return b"".join(bytes(L[k]) for k in sorted(L)), 3*len(L)
F=[("covertype, 16 MiB in",D+"covertype-prefix",16<<20),("noaa-2020",D+"noaa-2020-prefix",0),("noaa-2020, 16 MiB in",D+"noaa-2020-prefix",16<<20),
 ("kennedy.xls",C+"canterbury/kennedy.xls",0),("nci",C+"silesia/nci",8<<20),("osdb",C+"silesia/osdb",0),("sao",C+"silesia/sao",0),
 ("xml",C+"silesia/xml",0),("samba",C+"silesia/samba",4<<20),("webster",C+"silesia/webster",4<<20),("enwik8",C+"enwik8/enwik8",50_000_000),("mozilla",C+"silesia/mozilla",8<<20)]
out=[]
for n,src,off in F:
    f=part(src,off,M,"h"); sz=os.path.getsize(f); r={"file":n,"bytes":sz}
    r["base"]=cost(f); r["control_4_contexts"]=cost(f,CM3_ADD=A+",o10,h20,o3w,st2")
    for lab,fc,cc in (("routed_8x16",7,15),("routed_64x16",63,15)):
        if "covertype" in n or "noaa" in n:
            t,side=route(open(f,"rb").read(),fc,cc); open(W+"ht","wb").write(t); r[lab]=cost(W+"ht")+side
    e=dict(CM3_ADD=A+","+ALL,CM3_COLMIX="1")
    run(N_,["c",f,W+"ha"],**e); run(N_,["d",W+"ha",W+"hb"],**e)
    r["columns_archive"]=os.path.getsize(W+"ha"); r["decoded_identical"]=open(W+"hb","rb").read()==open(f,"rb").read(); out.append(r)
    b=r["base"]; print(n,sz,"base",b,{k:f"{v} {100*(v-b)/b:+.2f}%" for k,v in r.items() if k in("control_4_contexts","routed_8x16","routed_64x16","columns_archive")},r["decoded_identical"],flush=True)
json.dump(out,open(OUT,"w"),indent=1)
