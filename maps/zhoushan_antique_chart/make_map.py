"""舟山群岛仿古海图：晕滃线、水纹线、罗盘和经纬度边框。"""
import os,sys,shutil
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("MAP_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK);os.makedirs("out",exist_ok=True)
import json,numpy as np,cv2,rasterio
from shapely.geometry import shape,box
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
CW,CH=4800,6200;MX,MY=330,330;MW,MH=CW-2*MX,CH-2*MY
W,S_,E=121.70,29.58,122.88
# equirectangular, true scale at 30.2N, so the graticule is a rectangle
k=np.cos(np.deg2rad(30.2));px=MW/(E-W);py=px/k;N=S_+MH/py;print('N',N,'m/px',111320*k/px)
f=lambda lo,la:((np.asarray(lo)-W)*px+MX,(N-np.asarray(la))*py+MY)
g=json.load(open('data/counties.geojson'));B=box(W-.05,S_-.05,E+.05,N+.05)
land=np.zeros((CH,CW),'u1')
for q in g['features']:
    s=shape(q['geometry'])
    if not s.intersects(B): continue
    for p in getattr(s,'geoms',[s]):
        if p.geom_type!='Polygon' or not p.intersects(B): continue
        x,y=f(*np.array(p.exterior.coords)[:,:2].T);cv2.fillPoly(land,[(np.c_[x,y]*16).round().astype('i4')],1,cv2.LINE_8,4)
xa,ya=f(121.88,30.90);xb,yb=f(122.045,30.648);land[int(ya):int(yb),int(xa):int(xb)]=0   # 洋山港区行政范围，非陆地
ds=rasterio.open('data/dem.tif');w=ds.window(W-.15,S_-.15,E+.15,N+.15).round_offsets().round_lengths();a=ds.read(1,window=w)
z=np.zeros((CH,CW),'f4');reproject(a.astype('f4'),z,src_transform=ds.window_transform(w),src_crs=ds.crs,dst_transform=from_origin(W-MX/px,N+MY/py,1/px,1/py),dst_crs='EPSG:4326',resampling=Resampling.cubic);ds.close()
from rasterio.features import shapes
import geopandas as gpd
gt=from_origin(W-MX/px,N+MY/py,1/px,1/py);kw=dict(width=CW,height=CH,count=1,crs='EPSG:4326',transform=gt,compress='deflate')
with rasterio.open(os.path.join(HERE,'data','zhoushan_dem.tif'),'w',driver='GTiff',dtype='int16',predictor=2,nodata=-32768,**kw) as o: o.write(np.where(land>0,np.round(z),-32768).astype('int16'),1)
gpd.GeoDataFrame(geometry=[shape(s) for s,v in shapes(land,mask=land>0,transform=gt)],crs=4326).to_file(os.path.join(HERE,'data','zhoushan_land.gpkg'),layer='land',driver='GPKG',engine='pyogrio')
z=np.maximum(gaussian_filter(z,1.6),0)*(land>0)
r=np.random.default_rng(5)
def noise(s,seed,o=5):
    rr=np.random.default_rng(seed);v=np.zeros((CH,CW),'f4');a_=1;t=0
    for _ in range(o):
        v+=a_*cv2.resize(rr.standard_normal((int(CH/s)+3,int(CW/s)+3)).astype('f4'),(CW,CH),interpolation=cv2.INTER_CUBIC);t+=a_*a_;a_*=.55;s=max(s/2,1)
    return (v/np.sqrt(t)).astype('f4')
A3=lambda *v:np.array(v,'f4')
hexc=lambda q:np.array([int(q[i:i+2],16) for i in(1,3,5)],'f4')/255
yy,xx=np.mgrid[0:CH,0:CW].astype('f4')
ed=np.minimum(np.minimum(xx,CW-xx),np.minimum(yy,CH-yy))+60*noise(260,3)
edge=(1-(.42*np.exp(-np.clip(ed,0,None)/150))[...,None]*A3(.6,.95,1.4)).astype('f4')
par=hexc('#E9D9B4')*np.ones((CH,CW,1),'f4')
stain=.036*noise(900,1)+.022*noise(160,2)+.012*noise(5,4,2)
fox=np.clip(noise(90,8,3)-2.1,0,1)*.35
par=par*(1-np.clip(stain+.02,-.1,.3)[...,None]*A3(.7,1,1.6))*edge*(1-fox[...,None]*A3(.4,.8,1.2))
fold=(1-.07*np.exp(-np.abs(yy-CH/2)/9)+.03*np.exp(-np.abs(yy-CH/2-14)/9))*(1-.07*np.exp(-np.abs(xx-CW/2)/9)+.03*np.exp(-np.abs(xx-CW/2-14)/9))
par=(par*fold[...,None]).astype('f4');blank=par.copy()
INK=hexc('#3B2A1C');inkn=1+.12*noise(7,9,2)
def ink(m,c=INK,a=1.):
    global par
    m=(np.clip(m*inkn,0,1)*a).astype('f4');par=par*(1-m[...,None])+par*c*m[...,None]*np.float32(1.15)
dsea=edt(land==0).astype('f4');di=edt(land>0).astype('f4');sea=land==0
par=np.where(sea[...,None],par*(1-(.30*np.exp(-dsea/70))[...,None]*A3(1.25,.55,.45)),par*(1-(.10+.10*np.clip(z/300,0,1))[...,None]*A3(.55,.35,1.1))).astype('f4')
wl=np.zeros((CH,CW),'f4');d=9.;dn=dsea+2.2*noise(40,12,3)
for i in range(13):
    wl=np.maximum(wl,np.clip(1.3-np.abs(dn-d),0,1)*np.float32(.8*np.exp(-i/6.5)));d+=9+i*2.0
ink(wl*sea,hexc('#3E5560'),.95);del wl,dn
rh=np.zeros((CH,CW),'u1');RC=(MX+MW*.19,MY+MH*.17)
for i in range(32):
    an=i*np.pi/16;cv2.line(rh,(int(RC[0]*16),int(RC[1]*16)),(int((RC[0]+9000*np.sin(an))*16),int((RC[1]-9000*np.cos(an))*16)),255 if i%4==0 else 150,2,cv2.LINE_AA,4)
fr=np.zeros((CH,CW),'u1');fr[MY:CH-MY,MX:CW-MX]=1
ink(rh.astype('f4')/255*sea*fr*(dsea>26),hexc('#8A4B32'),.34)
gy,gx=np.gradient(gaussian_filter(z,2.2));sl=np.hypot(gx,gy)
hs=np.clip((gx*.7+gy*.7)*3,-1,1)      # >0: rises to SE => faces NW (lit)
hc=Image.new('L',(CW,CH),0);dr=ImageDraw.Draw(hc);cnt=0
for y0 in range(MY,CH-MY,9):
    for x0 in range(MX,CW-MX,9):
        i=int(y0+r.uniform(-4,4));j=int(x0+r.uniform(-4,4));s=sl[i,j]
        if not land[i,j] or s<.12 or r.random()>min(1,.25+s*1.1): continue
        ln=8+min(13,s*14);pts=[(j,i)]
        for _ in range(4):
            x,y=pts[-1];q,p=int(y),int(x)
            if not(0<=q<CH and 0<=p<CW) or sl[q,p]<.05 or not land[q,p]: break
            pts.append((x-gx[q,p]/sl[q,p]*ln/4,y-gy[q,p]/sl[q,p]*ln/4))
        if len(pts)>2: dr.line(pts,fill=int(np.clip(115+70*s-75*hs[i,j],35,245)),width=2 if s-.4*hs[i,j]<.8 else 3);cnt+=1
print('hachures',cnt)
ink(np.asarray(hc).astype('f4')/255,INK,.85)
par=(par*(1-.16*np.clip(gaussian_filter(np.maximum(-hs,0),3),0,1)*(land>0))[...,None]).astype('f4')
ink(np.clip(2.1-np.abs(np.where(land>0,di,dsea)-.5),0,1).astype('f4'),INK,1.)
par=np.where(fr[...,None]>0,par,blank)
im=Image.fromarray((np.clip(par,0,1)*255).round().astype('u1'));del par,blank
d_=ImageDraw.Draw(im,'RGBA');IK=(56,38,26);RD=(140,52,36)
F='/usr/share/fonts/opentype/noto/';fo=lambda n,s:ImageFont.truetype(F+n,s,index=3)
print(fo('NotoSerifCJK-Bold.ttc',50).getname())
B_,M_='NotoSerifCJK-Bold.ttc','NotoSerifCJK-Medium.ttc'
x0,y0,x1,y1=MX,MY,CW-MX,CH-MY
for o_,wd in((0,5),(26,3),(56,8),(74,3)): d_.rectangle((x0-o_,y0-o_,x1+o_,y1+o_),outline=IK,width=wd)
for m in range(int(W*60),int(E*60)+1):
    a_=max(m/60,W);b_=min((m+1)/60,E)
    if m%2==0 and b_>a_:
        xa,xb=float(f(a_,N)[0]),float(f(b_,N)[0]);d_.rectangle((xa,y0-26,xb,y0),fill=IK);d_.rectangle((xa,y1,xb,y1+26),fill=IK)
    if m%15==0 and W<m/60<E:
        for yv,an in((y0-92,'mb'),(y1+92,'mt')): d_.text((float(f(m/60,N)[0]),yv),f"{m//60}°{m%60:02d}′",font=fo(M_,50),fill=IK,anchor=an)
for m in range(int(S_*60),int(N*60)+1):
    a_=max(m/60,S_);b_=min((m+1)/60,N)
    if m%2==0 and b_>a_:
        ya,yb=float(f(W,b_)[1]),float(f(W,a_)[1]);d_.rectangle((x0-26,ya,x0,yb),fill=IK);d_.rectangle((x1,ya,x1+26,yb),fill=IK)
    if m%15==0 and S_<m/60<N:
        for xv,an in((x0-125,1),(x1+125,-1)):
            t=Image.new('L',(320,90),0);ImageDraw.Draw(t).text((160,45),f"{m//60}°{m%60:02d}′",font=fo(M_,50),fill=255,anchor='mm');t=t.rotate(90*an,expand=True)
            im.paste(Image.new('RGB',t.size,IK),(int(xv-t.size[0]/2),int(float(f(W,m/60)[1])-t.size[1]/2)),t);d_=ImageDraw.Draw(im,'RGBA')
cx,cy=RC;R=300
d_.ellipse((cx-R,cy-R,cx+R,cy+R),fill=(232,214,172,150))
for rr,wd in((R*1.02,3),(R*.96,7),(R*.62,3)): d_.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline=IK,width=wd)
for ks,rl,rw in(([1,3,5,7,9,11,13,15],.60,.10),([2,6,10,14],.80,.15),([0,4,8,12],1.18,.19)):
    for q in ks:
        an=q*np.pi/8;u=np.array([np.sin(an),-np.cos(an)]);v=np.array([-u[1],u[0]]);c0=np.array([cx,cy]);tip=c0+u*R*rl
        for sg,fl in((1,IK),(-1,(236,220,182))): d_.polygon([tuple(tip),tuple(c0+(u+v*sg)/np.sqrt(2)*R*rw),(cx,cy)],fill=(RD if q==0 and sg==1 else fl),outline=IK)
d_.ellipse((cx-24,cy-24,cx+24,cy+24),fill=RD,outline=IK,width=4)
for t,dx,dy in(('北',0,-1),('南',0,1),('東',1,0),('西',-1,0)): d_.text((cx+dx*R*1.38,cy+dy*R*1.38),t,font=fo(B_,88),fill=RD if t=='北' else IK,anchor='mm',stroke_width=8,stroke_fill=(228,212,174,190))
def lab(t,lo,la,s=60,v=False,c=IK,fn=B_):
    x,y=map(float,f(lo,la));ft=fo(fn,s);hl=(232,216,178,225)
    if v:
        y-=s*1.1*len(t)/2
        for ch in t: d_.text((x,y),ch,font=ft,fill=c,anchor='mt',stroke_width=7,stroke_fill=hl);y+=s*1.1
    else: d_.text((x,y),t,font=ft,fill=c,anchor='mm',stroke_width=7,stroke_fill=hl)
for t,lo,la,s,v in[('舟山島',122.10,30.06,104,0),('普陀山',122.452,30.0,56,0),('朱家尖',122.47,29.90,56,0),('岱山島',122.145,30.262,68,0),('衢山島',122.355,30.402,64,0),('六橫島',122.105,29.727,64,0),('金塘島',121.868,30.04,60,1),('桃花島',122.355,29.80,56,0),('蝦峙島',122.36,29.745,52,0),('秀山島',122.225,30.175,50,0),('登步島',122.345,29.862,46,0),('長塗山',122.34,30.212,54,0),('泗礁山',122.46,30.68,58,0),('大洋山',122.10,30.56,50,0),('枸杞島',122.755,30.685,48,0),('東極諸島',122.70,30.155,54,0)]:
    if la<N-.02: lab(t,lo,la,s,bool(v))
SC=(92,72,54);lab('東海',122.72,29.98,190,True,SC,M_);lab('寧波',121.80,29.86,80)
bw,bh=1150,900;bx=x1-bw-95;by=y1-bh-95
q=im.crop((bx,by,bx+bw,by+bh));im.paste(Image.blend(q,Image.new('RGB',q.size,(233,216,176)),.95),(bx,by));d_=ImageDraw.Draw(im,'RGBA')
for o_,wd in((0,7),(18,3),(34,3)): d_.rectangle((bx+o_,by+o_,bx+bw-o_,by+bh-o_),outline=IK,width=wd)
for X_ in(bx+34,bx+bw-34):
    for Y_ in(by+34,by+bh-34): d_.regular_polygon((X_,Y_,26),4,fill=RD,outline=IK)
d_.text((bx+bw/2,by+80),'舟山群島圖',font=fo('NotoSerifCJK-Black.ttc',176),fill=IK,anchor='mt')
d_.line((bx+190,by+345,bx+bw-190,by+345),fill=RD,width=5)
for i,t in enumerate(['暈滃描山　水線繞岸','高程：SRTM 30 米　岸線：阿里雲 DataV','仿古風格　非航海用圖　非標準地圖']): d_.text((bx+bw/2,by+385+i*82),t,font=fo(M_,50 if i else 62),fill=IK,anchor='mt')
L20=20000/(111320*k/px);sx=bx+bw/2-L20/2;sy=by+bh-165
for i in range(4): d_.rectangle((sx+L20*i/4,sy,sx+L20*(i+1)/4,sy+22),fill=IK if i%2==0 else (236,220,182),outline=IK,width=3)
for i,t in((0,'0'),(2,'10'),(4,'20 公里')): d_.text((sx+L20*i/4,sy+34),t,font=fo(M_,42),fill=IK,anchor='mt')
im.save('out/zhoushan.png',dpi=(300,300));im.resize((1200,1550),Image.LANCZOS).save('p3.png')
im.crop((1000,2900,3400,4700)).resize((1200,900),Image.LANCZOS).save('p3c.png')

im=Image.open('out/zhoushan.png').convert('RGB')
shutil.copy('out/zhoushan.png',os.path.join(HERE,'output','zhoushan_antique_chart_300dpi.png'));im.save(os.path.join(HERE,'output','zhoushan_antique_chart.pdf'),resolution=300,quality=93)
