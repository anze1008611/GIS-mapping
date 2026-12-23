"""从 30 m DEM 裁出 44 km 见方的黄山地区，识别太平湖水面。"""
import os,sys,shutil
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("MAP_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK);os.makedirs("out",exist_ok=True)
import numpy as np,numba as nb,rasterio,cv2
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
from scipy.ndimage import maximum_filter,label
C0=(118.13,30.215);R=22000.;n=1760;cs=2*R/n   # 25 m cells
T=Transformer.from_crs(4326,32650,always_xy=True);cx,cy=T.transform(*C0)
ds=rasterio.open('data/dem.tif');w=ds.window(117.75,29.9,118.5,30.55).round_offsets().round_lengths();a=ds.read(1,window=w)
z=np.zeros((n,n),'f4');tr=from_origin(cx-R,cy+R,cs,cs)
kw=dict(src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=tr,dst_crs='EPSG:32650')
reproject(a.astype('f4'),z,resampling=Resampling.cubic,**kw)
k=np.ones((7,7),'u1');fl=cv2.dilate(((cv2.dilate(a,k)-cv2.erode(a,k))==0).astype('u1'),k);lb,_=label(fl);sz=np.bincount(lb.ravel());sz[0]=0
core=sz[lb]>3000
W_=np.zeros(a.shape,bool)
for i in np.unique(lb[core]):
    lv=np.median(a[(lb==i)&(cv2.erode((lb==i).astype('u1'),k)>0)]);q,_=label(np.abs(a.astype('f4')-lv)<=1.0);ids=np.unique(q[lb==i]);ids=ids[ids>0];W_|=np.isin(q,ids);print('lake',lv)
W_=cv2.morphologyEx(W_.astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1'));lz,_=label(W_);s2=np.bincount(lz.ravel());s2[0]=0
wt=np.zeros((n,n),'f4');reproject((s2[lz]>1500).astype('f4'),wt,resampling=Resampling.bilinear,**kw);ds.close()
inv=Transformer.from_crs(32650,4326,always_xy=True)
mx=(maximum_filter(z,31)==z)&(z>1350)
for r,c in sorted(zip(*np.where(mx)),key=lambda p:-z[p])[:16]: print(round(float(z[r,c])),[round(v,4) for v in inv.transform(cx-R+(c+.5)*cs,cy+R-(r+.5)*cs)])
print('min',z.min(),'water',wt.mean()*(2*R/1000)**2)
np.savez('hs.npz',z=z,wt=wt)

for nm,arr in(('huangshan_dem_25m',np.round(z).astype('int16')),('taiping_lake',(wt>.5).astype('uint8'))):
    with rasterio.open(os.path.join(HERE,'data',nm+'.tif'),'w',driver='GTiff',width=n,height=n,count=1,dtype=arr.dtype,crs='EPSG:32650',transform=tr,compress='deflate') as o: o.write(arr,1)
