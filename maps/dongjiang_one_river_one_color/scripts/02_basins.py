"""划分八条支流的流域，提取河网线和水库。输出 base.npz、base.pkl"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
WORK=os.environ.get("DJ_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK)
# geometry prep: basin labels, 60 m DEM, reservoirs, stream polylines
from flownet import *
import cv2,rasterio,pickle,json,subprocess
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from scipy.ndimage import label
mouth=dict(gongzhuang=9086065,xizhi=10009952,qiuxiang=8752885,xinfeng=7456097,li=5377646,beiling=4595781)
lab=np.zeros(N,'u1');lab[out]=99
names=['gongzhuang','xinfeng','li','beiling','xunwu','qiuxiang','xizhi','danshui']
for j,k in ((mouth[k],k) for k in mouth): lab[j]=names.index(k)+1
# xunwu = main stem just above the Beiling mouth
r=rec[mouth['beiling']]; xw=max((k for k in don[r] if k!=mouth['beiling']),key=lambda k:acc[k]); lab[xw]=names.index('xunwu')+1; mouth['xunwu']=xw
# danshui: largest side branch of xizhi with ~1150 km2
j=mouth['xizhi']
while True:
    u=sorted(don[j],key=lambda k:-acc[k])
    c=[k for k in u[1:] if 1000<acc[k]<1400]
    if c: mouth['danshui']=c[0];lab[c[0]]=8;break
    j=u[0]
for j in order:   # low→high: receiver labelled first
    if lab[j]==0 and rec[j]>=0: lab[j]=lab[rec[j]]
L=lab.reshape(H,W)
for i,k in enumerate(names): print(k,(L==i+1).sum()*.0081,ll(mouth[k]))
print('neutral',(L==99).sum()*.0081)
ys,xs=np.where(L>0);print('bbox cells',xs.min(),xs.max(),ys.min(),ys.max())
def trace(j,thr):
    p=[j]
    while True:
        u=[k for k in don.get(j,[]) if acc[k]>thr]
        if not u: break
        j=max(u,key=lambda k:acc[k]);p.append(j)
    return p[::-1]
stems={k:trace(mouth[k],25) for k in names}; stems['main']=trace(out,25)
# stream segments >5 km2
sel=np.where((acc>5)&(lab>0))[0]; S5=set(sel.tolist())
nd=collections.Counter(int(rec[j]) for j in sel)
segs=[]
for h in sel:
    if nd.get(int(h),0)!=1:
        p=[int(h)];j=int(h)
        while True:
            j=int(rec[j]);p.append(j)
            if nd.get(j,0)!=1 or j not in S5:break
        segs.append((int(lab[h]),float(acc[p[0]]),p))
print(len(segs),'segments')
ds=rasterio.open('data/dem.tif');w=ds.window(113.2,22.2,116.6,25.8).round_offsets().round_lengths()
a=ds.read(1,window=w)
tr60=from_origin(X0,Y1,60,60);sh=(int(H*1.5),int(W*1.5))
d=np.zeros(sh,'f4');reproject(a.astype('f4'),d,src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=tr60,dst_crs='EPSG:32650',resampling=Resampling.average)
k=np.ones((7,7),'u1');fl=((cv2.dilate(a,k)-cv2.erode(a,k))==0).astype('u1')
fl=cv2.dilate(fl,k)*1
lb,nn=label(fl);sz=np.bincount(lb.ravel());sz[0]=0
wat=(sz[lb]>4000)&(a>20)
print('reservoirs',[(int(s)*.00085) for s in sorted(sz)[-6:]])
wm=np.zeros(sh,'f4');reproject(wat.astype('f4'),wm,src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=tr60,dst_crs='EPSG:32650',resampling=Resampling.average)
np.savez('base.npz',L=L,dem=d,wat=wm);pickle.dump(dict(mouth=mouth,stems=stems,segs=segs,acc=acc.astype('f4'),names=names,out=out),open('base.pkl','wb'))
ds.close()
