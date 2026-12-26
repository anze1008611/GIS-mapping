"""把下载的原始数据整理成 data/ 里的图层。原始数据放在环境变量 MAP_WORK 指的文件夹，下载命令见 README。"""
import os, geopandas as gpd, numpy as np, rasterio, math, json
from rasterio.merge import merge; from rasterio.features import shapes; from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin, from_bounds
from shapely.geometry import LineString, Point, shape, Polygon, MultiPolygon, box
from shapely.ops import unary_union, linemerge
from scipy.ndimage import gaussian_filter1d, gaussian_filter
D=os.environ['MAP_WORK']+'/'; C=4547
HERE=os.path.dirname(os.path.abspath(__file__)); GPKG=os.environ.get('MAP_OUT',HERE+'/data')+'/heping_waterways.gpkg'
def g2w(lon,lat):
    a=6378245.0; ee=0.00669342162296594323; x=lon-105; y=lat-35; pi=math.pi
    dlat=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x))+(20*math.sin(6*x*pi)+20*math.sin(2*x*pi))*2/3+(20*math.sin(y*pi)+40*math.sin(y/3*pi))*2/3+(160*math.sin(y/12*pi)+320*math.sin(y*pi/30))*2/3
    dlon=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x))+(20*math.sin(6*x*pi)+20*math.sin(2*x*pi))*2/3+(20*math.sin(x*pi)+40*math.sin(x/3*pi))*2/3+(150*math.sin(x/12*pi)+300*math.sin(x/30*pi))*2/3
    r=lat/180*pi; m=1-ee*math.sin(r)**2; s=math.sqrt(m)
    return lon-dlon*180/(a/s*math.cos(r)*pi), lat-dlat*180/((a*(1-ee))/(m*s)*pi)
W=(114.45,23.95,115.6,24.9)
cty=gpd.GeoDataFrame({'name':['和平县']},geometry=[Polygon([g2w(*c) for c in json.load(open(D+'v.json'))['coordinates'][0]])] if json.load(open(D+'v.json'))['type']=='Polygon' else [MultiPolygon([Polygon([g2w(*c) for c in p[0]]) for p in json.load(open(D+'v.json'))['coordinates']])],crs=4326).to_crs(C)
print('area km2',cty.area.sum()/1e6)
import csv
T=[]
for r in csv.reader(open(D+'v.csv')):
    if r[3]=='town' and r[12] and r[12]!='': T.append((r[2],Point(*g2w(float(r[12]),float(r[13])))))
towns=gpd.GeoDataFrame({'name':[t[0] for t in T]},geometry=[t[1] for t in T],crs=4326).to_crs(C)
# rivers
h=gpd.read_file(D+'HydroRIVERS_v10_as.shp',bbox=(114.5,23.9,115.6,24.9)); h['geometry']=[g if g.geom_type=='LineString' else linemerge(g) for g in h.geometry]
h=h.to_crs(C); d=h.set_index('HYRIV_ID'); up={}
for i,n in zip(h.HYRIV_ID,h.NEXT_DOWN): up.setdefault(n,[]).append(i)
def smooth(l,s=350,st=60):
    n=max(int(l.length/st),4); p=np.array([l.interpolate(k/n,normalized=True).coords[0] for k in range(n+1)])
    q=np.c_[gaussian_filter1d(p[:,0],s/st,mode='nearest'),gaussian_filter1d(p[:,1],s/st,mode='nearest')]
    w=np.minimum(np.arange(n+1),np.arange(n+1)[::-1])/(2.0*s/st); w=np.clip(w,0,1)[:,None]; return LineString(q*w+p*(1-w))
# main-stem decomposition
paths=[]
def stem(o):
    s=[o]
    while True:
        u=[k for k in up.get(s[-1],[]) if d.loc[k].UPLAND_SKM>25]
        if not u: return s
        s.append(max(u,key=lambda k:d.loc[k].UPLAND_SKM))
def rec(o,parent):
    s=stem(o); pts=[]
    for k in s[::-1]:
        c=list(d.loc[k].geometry.coords); pts+=c if not pts else c[1:]
    if parent is not None: # attach
        pts.append(parent.interpolate(parent.project(Point(pts[-1]))).coords[0])
    l=smooth(LineString(pts)); paths.append((o,d.loc[o].UPLAND_SKM,l))
    for i,k in enumerate(s):
        for u in up.get(k,[]):
            if u not in s and d.loc[u].UPLAND_SKM>25: rec(u,l)
for o in h[~h.NEXT_DOWN.isin(h.HYRIV_ID)&(h.UPLAND_SKM>25)].HYRIV_ID: rec(o,None)
riv=gpd.GeoDataFrame({'id':[p[0] for p in paths],'up':[p[1] for p in paths]},geometry=[p[2] for p in paths],crs=C); print(len(riv)); print(riv.sort_values('up',ascending=False).assign(L=riv.length/1000).drop(columns='geometry').head(14))
# water polygons
m,tr=merge([rasterio.open(D+f'ast/ASTWBDV001_{t}_att.tif') for t in ['N24E114','N24E115','N23E114','N23E115']],bounds=W)
P=[(shape(s),v) for s,v in shapes(m[0],mask=m[0]>0,transform=tr)]
wat=gpd.GeoDataFrame({'t':['river' if p[1]==2 else 'lake' for p in P]},geometry=[p[0] for p in P],crs=4326).to_crs(C)
wat=wat[wat.area>4e4]; wat['geometry']=wat.buffer(45).buffer(-75).buffer(35).simplify(8)
# dem
def el(x,y): return np.genfromtxt(D+f'elev_{x}_{y}.tsv',delimiter='\t')
E=np.vstack([np.hstack([el(209,109),el(210,109)]),np.hstack([el(209,110),el(210,110)])]).astype('float32'); E=np.where(np.isnan(E),0,E).astype('float32')
R=20037508.342789244; px=2*R/65536; st=from_origin(-R+209*256*px,R-109*256*px,px,px)
b=gpd.GeoSeries([box(114.5,23.98,115.56,24.85)],crs=4326).to_crs(C).total_bounds; res=40
nx=int((b[2]-b[0])/res); ny=int((b[3]-b[1])/res); Z=np.zeros((ny,nx),'float32'); dt=from_origin(b[0],b[3],res,res)
reproject(E,Z,src_transform=st,src_crs='EPSG:3857',dst_transform=dt,dst_crs=f'EPSG:{C}',resampling=Resampling.cubic_spline)
print(Z.min(),Z.max())
with rasterio.open(os.path.dirname(GPKG)+'/dem_smooth_4547.tif','w',driver='GTiff',height=ny,width=nx,count=1,dtype='float32',crs='EPSG:4547',transform=dt,compress='deflate',predictor=3,tiled=True) as f: f.write(Z,1)
cty.to_file(GPKG,layer='county'); towns.to_file(GPKG,layer='towns')
riv.rename(columns={'id':'hyriv_id','up':'up_km2'}).to_file(GPKG,layer='rivers'); wat.rename(columns={'t':'type'}).to_file(GPKG,layer='water')
gpd.read_file(D+'gd.json').set_crs(4326,allow_override=True).to_crs(C)[['name','geometry']].to_file(GPKG,layer='guangdong_cities')
n=gpd.read_file(D+'ne_10m_rivers_lake_centerlines.geojson'); n[n.index==776][['name','geometry']].to_crs(C).to_file(GPKG,layer='dongjiang_overview')
# old_routes、old_ports 两层是从 make_map.py 里的航段和港口点导出的，不在这里生成
