"""整理 data/：
  python3 prepare_data.py dem      裁剪並投影 30 米高程 → $MAP_WORK/dem30.tif
  （跑 extract_streams.sh）
  python3 prepare_data.py          由流向、匯流量追蹤河道和舊航段，寫入 data/
縣界、鄉鎮、水面等圖層取自 ../heping_old_waterways/data/。"""
import os, sys, numpy as np, rasterio, geopandas as gpd
from shapely.geometry import LineString, Point
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import box
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ['MAP_WORK']+'/'
if sys.argv[1:]==['dem']:
    from rasterio.windows import from_bounds; from rasterio.warp import reproject, Resampling; from rasterio.transform import from_origin
    b=gpd.GeoSeries([box(114.49,23.94,115.6,24.86)],crs=4326).to_crs(4547).total_bounds; x0,y1=np.floor(b[0]/30)*30,np.ceil(b[3]/30)*30; nx,ny=int((b[2]-x0)/30),int((y1-b[1])/30); Z=np.zeros((ny,nx),'f4')
    with rasterio.open(W+'dem.tif') as r:
        w=from_bounds(114.45,23.9,115.65,24.9,r.transform).round_offsets().round_lengths()
        reproject(r.read(1,window=w).astype('f4'),Z,src_transform=r.window_transform(w),src_crs=r.crs,dst_transform=from_origin(x0,y1,30,30),dst_crs='EPSG:4547',resampling=Resampling.bilinear)
    with rasterio.open(W+'dem30.tif','w',driver='GTiff',height=ny,width=nx,count=1,dtype='float32',crs='EPSG:4547',transform=from_origin(x0,y1,30,30),compress='deflate',predictor=3,tiled=True) as o: o.write(Z,1)
    sys.exit()
fd=rasterio.open(W+'fd.tif').read(1); ac=np.abs(rasterio.open(W+'acc.tif').read(1)); T=rasterio.open(W+'acc.tif').transform; ny,nx=fd.shape
DR={1:(-1,1),2:(-1,0),3:(-1,-1),4:(0,-1),5:(1,-1),6:(1,0),7:(1,1),8:(0,1)}
st=fd!=0; print('stream cells',st.sum(), np.unique(fd)[:20])
nxt=np.full((ny,nx),-1,'i8'); R,C=np.nonzero(fd>0); d=fd[R,C]; dr=np.array([0]+[DR[i][0] for i in range(1,9)]); dc=np.array([0]+[DR[i][1] for i in range(1,9)])
r2,c2=R+dr[d],C+dc[d]; ok=(r2>=0)&(r2<ny)&(c2>=0)&(c2<nx); nxt[R[ok],C[ok]]=r2[ok]*nx+c2[ok]
km=ac*9e-4
# keep streams >=4 km2
s=(km>=4)&(fd!=0); idx=np.flatnonzero(s.ravel()); N=nxt.ravel(); has=np.zeros(ny*nx,bool); q=N[idx]; q=q[q>=0]; has[q]=True
heads=[i for i in idx if not has[i]]; print('heads',len(heads))
KM=km.ravel(); 
# order heads by length of path (longest first) so main stems are continuous
def path(i):
    p=[i]
    while N[p[-1]]>=0 and fd.ravel()[N[p[-1]]]!=0 and len(p)<20000: p.append(N[p[-1]])
    return p
P=sorted([path(h) for h in heads],key=len,reverse=True); seen=np.zeros(ny*nx,bool); L=[]
xy=lambda p: np.c_[T.c+(np.array(p)%nx+.5)*30, T.f-(np.array(p)//nx+.5)*30]
for p in P:
    k=next((j for j,c in enumerate(p) if seen[c]),None); q=p if k is None else p[:k+1]
    for c in p[:k] if k is not None else p: seen[c]=True
    if len(q)>8: L.append(q)
def sm(a,s):
    n=len(a); b=np.c_[gaussian_filter1d(a[:,0],s,mode='nearest'),gaussian_filter1d(a[:,1],s,mode='nearest')]; w=np.clip(np.minimum(np.arange(n),np.arange(n)[::-1])/(2*s),0,1)[:,None]; return b*w+a*(1-w)
lines=[sm(xy(q),2.2) for q in L]; kms=[np.maximum.accumulate(KM[q]) for q in L]
print(len(L), [ (round(len(q)*30/1000*1.2,1),round(float(k[-2]),0)) for q,k in list(zip(L,kms))[:12]])
# ---- 舊航段
OLD=HERE+'/../heping_old_waterways/data/heping_waterways.gpkg'; ol=lambda n: gpd.read_file(OLD,layer=n)
from shapely.geometry import LineString, Point; import json
def near(p,lo,hi=1e9,rad=2500):
    c0=int((p.x-T.c)/30); r0=int((T.f-p.y)/30); k=int(rad/30); w_=km[r0-k:r0+k+1,c0-k:c0+k+1]; rr,cc=np.nonzero((w_>=lo)&(w_<=hi)&(fd[r0-k:r0+k+1,c0-k:c0+k+1]!=0)); d=np.hypot(rr-k,cc-k); j=d.argmin(); print(' near',round(d[j]*30),'m',round(float(w_[rr[j],cc[j]]))); return (r0-k+rr[j])*nx+c0-k+cc[j]
tw={n:g for n,g in zip(ol('towns')['name'],ol('towns').geometry)}; w2=lambda lo,la: gpd.GeoSeries([Point(lo,la)],crs=4326).to_crs(4547).iloc[0]
hx=path(near(tw['阳明镇'],100)); rs=path(near(tw['热水镇'],100)); sH=set(hx); hs=next(c for c in rs if c in sH)
dj=path(near(w2(115.3575,24.4095),2000,rad=1500)); sD=set(dj); lz=path(hs); j=next(i for i,c in enumerate(lz) if c in sD); lz=lz[:j+1]; print('浰江 合水-东水 km',LineString(xy(lz)).length/1e3, KM[lz[-2]])
hp=hx[:hx.index(hs)+1]; bd=path(near(tw['贝墩镇'],250,rad=4000)); sL=set(lz); e=next(i for i,c in enumerate(bd) if c in sL); bd=bd[:e+1]
dj=path(near(w2(115.3575,24.4095),2000,rad=1500)); print('dam start',dj[0])
R_={'浰江（合水以下）':lz,'县城至合水水路':hp,'贝墩水（雨季通航）':bd,'东江（枫树坝大坝以下）':dj}
g=gpd.GeoDataFrame({'name':list(R_)},geometry=[LineString(sm(xy(p),2.2)) for p in R_.values()],crs=4547); print(g.assign(L=g.length/1e3).drop(columns='geometry'))
M=os.environ.get('MAP_OUT',HERE+'/data')+'/'; G=M+'heping_waterways_30m.gpkg'
g.to_file(G,layer='old_routes')
i_lz=Point(xy([lz[i] for i in [min(range(len(lz)),key=lambda i:Point(xy([lz[i]])[0]).distance(tw['林寨镇']))]])[0])
gpd.GeoDataFrame({'name':['合水港','林寨港','东水港']},geometry=[Point(xy([hs])[0]),i_lz,Point(xy([lz[-1]])[0])],crs=4547).to_file(G,layer='old_ports')
from shapely.geometry import box
gpd.GeoDataFrame({'up_km2':[float(k[-2]) for k in kms]},geometry=[LineString(a) for a in lines],crs=4547).to_file(G,layer='rivers')
ol('county').to_file(G,layer='county'); ol('towns').to_file(G,layer='towns'); ol('water').to_file(G,layer='water')
for l in ('guangdong_cities','dongjiang_overview'): ol(l).to_file(G,layer=l)
with rasterio.open(W+'dem30.tif') as r: Z=r.read(1); pr=r.profile
pr.update(dtype='int16',predictor=2); 
with rasterio.open(M+'dem_30m_4547.tif','w',**pr) as o: o.write(np.round(Z).astype('int16'),1)
