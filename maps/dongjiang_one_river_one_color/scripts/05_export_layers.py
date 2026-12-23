"""把流域面、河网线、水量统计导出到 data/，坐标系 EPSG:4547。"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("DJ_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK)
import numpy as np,pickle,geopandas as gpd,csv
from shapely.geometry import shape,LineString
from rasterio.features import shapes
from rasterio.transform import from_origin
from hydrorivers import X0,Y1,RES,W
P=pickle.load(open('base.pkl','rb'));Y=pickle.load(open('lay.pkl','rb'));L=np.load('base.npz')['L']
CN=dict(gongzhuang='公庄河',xinfeng='新丰江',li='浰江',beiling='贝岭水',xunwu='寻乌水',qiuxiang='秋香江',xizhi='西枝江',danshui='淡水河')
key={i+1:k for i,k in enumerate(P['names'])};nm=lambda i:CN[key[i]] if i in key else '其他（未上色）'
g=gpd.GeoDataFrame([dict(id=int(v),geometry=shape(s)) for s,v in shapes(L,mask=L>0,transform=from_origin(X0,Y1,RES,RES))],crs=32650).dissolve('id').reset_index()
g['name']=g.id.map(nm);g['area_km2']=(g.area/1e6).round(1)
g['q_m3s']=g.id.map(lambda i:round(Y['QV'][key[i]],1) if i in key else round(Y['QT']-sum(Y['QV'].values()),1))
g['pct_boluo']=(100*g.q_m3s/Y['QT']).round(1);g['color']=g.id.map(lambda i:Y['COL'].get(key.get(i),'#D8CFBD'))
out=os.path.join(HERE,'..','data');gp=os.path.join(out,'one_river_one_color.gpkg')
if os.path.exists(gp): os.remove(gp)
g.to_crs(4547).to_file(gp,layer='basins',driver='GPKG',engine='pyogrio')
acc=P['acc'];r=[]
for i,a,p in P['segs']:
    p=np.asarray(p)
    if len(p)>1: r.append(dict(name=nm(i),up_km2=round(float(acc[p[-2]]),1),geometry=LineString(np.c_[X0+(p%W+.5)*RES,Y1-(p//W+.5)*RES])))
gpd.GeoDataFrame(r,crs=32650).to_crs(4547).to_file(gp,layer='streams',driver='GPKG',engine='pyogrio')
g.drop(columns=['geometry','id']).sort_values('q_m3s',ascending=False).to_csv(os.path.join(out,'tributary_flow.csv'),index=False,encoding='utf-8-sig')
print(g.drop(columns='geometry'))
