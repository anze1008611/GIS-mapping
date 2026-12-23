"""30 m DEM → 90 m，下游平原按河网校正，优先队列填洼 + D8 流向、汇流累积。输出 hyd.npz"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
WORK=os.environ.get("DJ_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK)
import numpy as np, rasterio, numba as nb, time
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
RES=90.; X0,Y1=95000.,2840000.; 
T=Transformer.from_crs(4326,32650,always_xy=True)
print(T.transform(113.4,22.6),T.transform(116.2,25.6),T.transform(113.5,25.5),T.transform(116.1,22.6))
X0=140000.;Y1=2830000.;W=3300;H=3700
tr=from_origin(X0,Y1,RES,RES)
ds=rasterio.open('data/dem.tif'); w=ds.window(113.2,22.2,116.6,25.8).round_offsets().round_lengths()
a=ds.read(1,window=w).astype('f4'); print(a.shape,a.min(),(a==-32768).mean())
dem=np.zeros((H,W),'f4')
reproject(a,dem,src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=tr,dst_crs='EPSG:32650',resampling=Resampling.average,src_nodata=-32768,dst_nodata=-50)
# minimum-ish surface for channels: blend of min keeps gorges open
dmin=np.zeros((H,W),'f4')
reproject(a,dmin,src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=tr,dst_crs='EPSG:32650',resampling=Resampling.q1,src_nodata=-32768,dst_nodata=-50)
DX=np.array([1,1,0,-1,-1,-1,0,1]);DY=np.array([0,1,1,1,0,-1,-1,-1])
@nb.njit
def flood(z,sea):
    # priority flood (Barnes): receivers assigned from the flood parent => least-cost, no pits
    H,W=z.shape;N=H*W
    hz=np.empty(N+5,np.float64);hi=np.empty(N+5,np.int64);n=0
    done=np.zeros(N,np.uint8);par=np.full(N,-1,np.int64);order=np.empty(N,np.int64);k=0
    f=z.copy().ravel()
    def push(hz,hi,n,v,i):
        c=n
        while c>0:
            p=(c-1)>>1
            if hz[p]<=v: break
            hz[c]=hz[p];hi[c]=hi[p];c=p
        hz[c]=v;hi[c]=i
        return n+1
    for y in range(H):
        for x in range(W):
            if y==0 or x==0 or y==H-1 or x==W-1 or sea[y,x]:
                i=y*W+x;done[i]=1;n=push(hz,hi,n,f[i],i)
    while n>0:
        v=hz[0];i=hi[0];n-=1
        lv=hz[n];li=hi[n];c=0
        while True:
            q=2*c+1
            if q>=n:break
            if q+1<n and hz[q+1]<hz[q]:q+=1
            if hz[q]>=lv:break
            hz[c]=hz[q];hi[c]=hi[q];c=q
        hz[c]=lv;hi[c]=li
        order[k]=i;k+=1
        y=i//W;x=i%W
        for d in range(8):
            yy=y+DY[d];xx=x+DX[d]
            if 0<=yy<H and 0<=xx<W:
                j=yy*W+xx
                if not done[j]:
                    done[j]=1;par[j]=i
                    if f[j]<=v: f[j]=v+1e-4
                    n=push(hz,hi,n,f[j],j)
    # steepest descent on filled surface
    rec=par.copy()
    for j in range(N):
        if par[j]<0: continue
        y=j//W;x=j%W;b=0.;
        for d in range(8):
            yy=y+DY[d];xx=x+DX[d]
            if 0<=yy<H and 0<=xx<W:
                s=(f[j]-f[yy*W+xx])/(1.41421 if d%2 else 1.)
                if s>b:b=s;rec[j]=yy*W+xx
    o2=np.argsort(f)
    acc=np.ones(N,np.float64)
    for t in range(N-1,-1,-1):
        j=o2[t]
        if rec[j]>=0: acc[rec[j]]+=acc[j]
    return f,rec,acc,o2
import hydrorivers as L, cv2
from scipy.ndimage import label
lb,_=label(dmin<=-1);sz=np.bincount(lb.ravel());sz[0]=0;sea=(sz[lb]>20000)
from scipy.ndimage import distance_transform_edt
m=np.zeros((H,W),'u1')
low=[i for i in L.up_all(L.OUT) if L.UP[i]>1000]
j=L.OUT
for _ in range(14): j=L.pos.get(int(L.ND[j]),j); low.append(j)
for i in low: cv2.polylines(m,[np.round(L.geom(i)).astype('i4')],False,1,1)
d=distance_transform_edt(m==0)*RES
flat=np.clip((60-dmin)/20,0,1)   # only correct the low floodplain
dmin=dmin-25*flat*np.clip(1-(d-250)/700,0,1)
t=time.time(); f,rec,acc,o=flood(dmin.astype('f8'),sea); print('flood',time.time()-t)
acc*=RES*RES/1e6
np.savez('hyd.npz',dem=dem,rec=rec,acc=acc.astype('f4'),order=o)
A=acc.reshape(H,W)
ds.close()
def snap(lon,lat,r=25):
    x,y=T.transform(lon,lat);c=int((x-X0)/RES);q=int((Y1-y)/RES)
    s=A[q-r:q+r+1,c-r:c+r+1];k=np.unravel_index(s.argmax(),s.shape);return q-r+k[0],c-r+k[1],s.max()
for nm,lo,la,ref in [('博罗',114.268,23.160,25396),('西枝江口上游',114.452,23.135,21036),('河源下',114.681,23.664,16294),('新丰江口上',114.7270,23.7604,9986),('新丰江',114.690,23.745,5820),('西枝江',114.43,23.095,4104),('公庄河',114.497,23.334,1268),('秋香江',114.65,23.42,1689),('浰江',115.175,24.26,1734),('贝岭水',115.385,24.457,2393),('寻乌水',115.40,24.457,2700),('淡水河',114.482,23.01,1156),('船塘河',114.60,23.99,2011)]:
    print(nm,snap(lo,la),ref)
