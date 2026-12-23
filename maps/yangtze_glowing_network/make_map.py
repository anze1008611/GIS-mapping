"""长江发光河网。依赖工作目录里的 k/ 和 data/，见 README。"""
import os,sys,shutil
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("MAP_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK);os.makedirs("out",exist_ok=True)
import numpy as np,cv2,collections
from basinbin import rd
from pyproj import Transformer
from PIL import Image,ImageDraw,ImageFont
from hydrorivers import ID,Q,UP,MR,ND,ups,pos,off,xy
def P(f):
    m,A=rd(f);s=A['start'];X=A['x0y0'].reshape(-1,2);d=A['dxy'].reshape(-1,2)
    return [(X[i]+d[s[i]:s[i+1]])/1e4 for i in range(len(s)-1)],A
a,A=P('k/y.bin');b,B=P('k/yd.bin')
paths=a+b;q=np.r_[A['q'],B['q']];dn=np.r_[A['d'],B['d']];na=len(a)
x1=xy[off[1:]-1]
def up2(k): # biggest upstream list
    r=[];j=k
    while True:
        u=sorted(ups[int(ID[j])],key=lambda t:-Q[t])
        if not u:break
        r+=u[1:];j=u[0]
    return r
dt=pos[40710578]
for k in up2(dt):
    if UP[k]>15000: print('dongting',ID[k],round(float(UP[k])),round(float(Q[k])),x1[k])
G=[('雅砻江',40878458,'#9B7BFF'),('岷江',40742119,'#4FA8FF'),('嘉陵江',40704059,'#2FE0C8'),('乌江',40697757,'#8BE04E'),('汉江',40661624,'#FFD23F'),('洞庭湖水系',40710578,'#FF8A3C'),('鄱阳湖水系',40696883,'#FF5470'),('淮河',40601241,'#FF7AD1')]
grp=np.full(len(paths),-2)
ends=np.array([p[-1] for p in paths[:na]])
for g,(nm,i,c) in enumerate(G):
    k=pos[i];d=np.hypot(*(ends-x1[k]).T)+(np.abs(np.log(q[:na]/Q[k]))*1e-3);j=int(d.argmin());grp[j]=g;print(nm,ends[j],x1[k],q[j],Q[k])
def find(i):
    st=[]
    while grp[i]==-2:
        st.append(i)
        if dn[i]<0: grp[i]=-1;break
        i=dn[i]
    for s in st: grp[s]=grp[i]
sys.setrecursionlimit(10000)
for i in range(len(paths)): find(i)
print(collections.Counter(grp.tolist()))
T=Transformer.from_crs(4326,'+proj=aea +lat_1=26 +lat_2=34 +lat_0=30 +lon_0=105.5 +datum=WGS84',always_xy=True)
CW,CH=7200,4500
allp=np.concatenate(paths);X,Y=T.transform(allp[:,0],allp[:,1])
sc=(CW-900)/(X.max()-X.min());ox=450-X.min()*sc;oy=CH*.56+(Y.max()+Y.min())/2*sc
print('m/px',1/sc,(Y.max()-Y.min())*sc)
f=lambda lo,la:(lambda x,y:np.c_[np.atleast_1d(x)*sc+ox,oy-np.atleast_1d(y)*sc])(*T.transform(lo,la))
hexc=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],'f4')/255
MAIN='#EAF4FF'
img=np.zeros((CH,CW,3),'f4')
yy,xx=np.mgrid[0:CH,0:CW].astype('f4')
order=np.argsort(q)
for g in range(-1,len(G)):
    c=hexc(MAIN if g<0 else G[g][2]);L=np.zeros((CH,CW),'f4');Hh=np.zeros((CH,CW),'f4')
    for i in order:
        if grp[i]!=g: continue
        p=f(paths[i][:,0],paths[i][:,1]);v=q[i]
        t=float(np.clip(1.25*(v/10)**.36,1,26));al=float(np.clip(.34+.16*np.log10(max(v,1)),.34,1))
        if g<0 and v<900: al*=.62
        pts=[(p*16).round().astype('i4')]
        cv2.polylines(L,pts,False,al,max(1,int(round(t))),cv2.LINE_AA,4)
        if v>150: cv2.polylines(Hh,pts,False,float(min(1,np.log10(v)/4.2)),max(2,int(t*.8)),cv2.LINE_AA,4)
    s=cv2.resize(Hh,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)
    gl=.55*cv2.GaussianBlur(s,(0,0),4)+.8*cv2.GaussianBlur(s,(0,0),14)+.9*cv2.GaussianBlur(s,(0,0),45)
    gl=cv2.resize(gl,(CW,CH),interpolation=cv2.INTER_LINEAR)
    lw=cv2.resize(L,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA);bas=cv2.resize(cv2.GaussianBlur(lw,(0,0),30),(CW,CH))
    core=np.clip(L-.55,0,1)[...,None]*.55
    img+=L[...,None]*c*(1-core)+core*1.0*L[...,None]+(gl*.55+bas*.5)[...,None]*c
    del L,Hh,gl,bas,core
bg=hexc('#05070F')+(hexc('#0D1526')-hexc('#05070F'))*np.exp(-(((xx-CW*.55)/(CW*.5))**2+((yy-CH*.55)/(CH*.5))**2))[...,None]
img=bg+(1-bg)*(1-np.exp(-2.3*img));img+=np.random.default_rng(1).normal(0,.004,(CH,CW,1)).astype('f4')
im=Image.fromarray((np.clip(img,0,1)*255).round().astype('u1'));d=ImageDraw.Draw(im,'RGBA')
F='/usr/share/fonts/opentype/noto/';fo=lambda n,s:ImageFont.truetype(F+n,s,index=2)
W=(236,242,250);S=(150,162,182)
d.text((440,250),'长江',font=fo('NotoSerifCJK-Light.ttc',420),fill=W)
for i,t in enumerate(['五万三千多段河道，汇成一条江。','线越粗越亮，水量越大。']): d.text((460,840+i*92),t,font=fo('NotoSansCJK-Light.ttc',62),fill=S)
lab={'雅砻江':(100.6,29.6,-1),'岷江':(102.6,31.9,0),'嘉陵江':(106.0,33.9,0),'乌江':(107.6,26.45,0),'汉江':(110.0,34.05,0),'洞庭湖水系':(110.9,25.2,0),'鄱阳湖水系':(115.9,24.75,0),'淮河':(116.0,34.6,0)}
qg={G[g][0]:float(Q[pos[G[g][1]]]) for g in range(len(G))}
for nm,i,c in G:
    p=f(lab[nm][0],lab[nm][1])[0];col=tuple(int(v*255) for v in hexc(c))
    ft=fo('NotoSansCJK-Medium.ttc',68);
    d.text(p,nm,font=ft,fill=col,anchor='mm',stroke_width=9,stroke_fill=(5,8,16,215));d.text((p[0],p[1]+66),f'{round(qg[nm],-1):,.0f} 立方米/秒',font=fo('NotoSansCJK-Regular.ttc',42),fill=(205,214,228),anchor='mm',stroke_width=7,stroke_fill=(5,8,16,200))
for nm,lo,la,an in[('重庆',106.58,29.56,'lt'),('宜昌',111.29,30.69,'lb'),('武汉',114.30,30.59,'lt'),('南京',118.78,32.06,'lt'),('金沙江',98.2,32.2,'x')]:
    p=f(lo,la)[0]
    if an=='x': d.text(p,nm,font=fo('NotoSansCJK-Medium.ttc',62),fill=W,anchor='mm',stroke_width=9,stroke_fill=(5,8,16,215));continue
    d.ellipse((p[0]-11,p[1]-11,p[0]+11,p[1]+11),fill=(5,8,16),outline=W,width=5);d.text((p[0]+22,p[1]+(16 if an=='lt' else -16)),nm,font=fo('NotoSansCJK-Regular.ttc',50),fill=W,anchor=an,stroke_width=7,stroke_fill=(5,8,16,215))
x0=460;y0=CH-420;w=500000*sc
d.line((x0,y0,x0+w,y0),fill=S,width=5)
for k in(0,1): d.line((x0+w*k,y0-18,x0+w*k,y0),fill=S,width=5)
d.text((x0+w+30,y0-6),'500 公里',font=fo('NotoSansCJK-Regular.ttc',46),fill=S,anchor='lm')
for i,t in enumerate(['数据：HydroRIVERS v1.0，流量为模型多年平均天然值，数字是各支流河口流量。不含流量低于 1 立方米/秒的小溪。','淮河经入江水道汇入长江，这里一并画出。投影：阿尔伯斯等积圆锥，上北。']): d.text((x0,y0+60+i*66),t,font=fo('NotoSansCJK-Regular.ttc',42),fill=S)
im.save('out/yangtze.png',dpi=(300,300));im.resize((1800,1125),Image.LANCZOS).save('p1.png')

im=Image.open('out/yangtze.png').convert('RGB')
shutil.copy('out/yangtze.png',os.path.join(HERE,'output','yangtze_glowing_network_300dpi.png'));im.save(os.path.join(HERE,'output','yangtze_glowing_network.pdf'),resolution=300,quality=93)

# 数据图层
import geopandas as gpd
from shapely.geometry import LineString
i=[t for t in range(len(paths)) if len(paths[t])>1]
gpd.GeoDataFrame(dict(system=['长江干流及其他' if grp[t]<0 else G[grp[t]][0] for t in i],q_m3s=[round(float(q[t]),1) for t in i],color=['#7F93A8' if grp[t]<0 else G[grp[t]][2] for t in i]),geometry=[LineString(paths[t]) for t in i],crs=4326).to_file(os.path.join(HERE,'data','yangtze_rivers.gpkg'),layer='rivers',driver='GPKG',engine='pyogrio')
