"""沿 D8 流向查上游、坐标换算的工具函数。"""
from hydrorivers import *
z=np.load('hyd.npz');rec=z['rec'];acc=z['acc'].astype('f8');order=z['order']
N=H*W
out=2980*W+866
don=collections.defaultdict(list)
big=np.where(acc>20)[0]
for j in big:
    if rec[j]>=0: don[rec[j]].append(j)
inv=Transformer.from_crs(32650,4326,always_xy=True)
def ll(j): return tuple(round(v,3) for v in inv.transform(X0+(j%W+.5)*RES,Y1-(j//W+.5)*RES))
def stem(j,thr,lab,maxd=1):
    while True:
        u=sorted(don[j],key=lambda k:-acc[k])
        if not u: break
        for k in u[1:]:
            if acc[k]>thr: print(lab,k,round(acc[k]),ll(k))
        j=u[0]
    return j
