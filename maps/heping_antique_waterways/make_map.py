"""和平縣舊時水運圖（仿古版）：暈滃描山、舊紙、手工設色。讀取 data/，輸出到 output/。
依賴 numpy scipy opencv-python rasterio geopandas pillow 和 Noto CJK 字體。"""
import os, glob, numpy as np, cv2, rasterio, geopandas as gpd
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pyproj import Transformer
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
HERE=os.path.dirname(os.path.abspath(__file__)); G=HERE+'/data/heping_waterways_30m.gpkg'
lay=lambda n: gpd.read_file(G,layer=n)
P=4  # 線條座標的小數位
MW,MH=5000,4040; MX,MY=330,330; CW,CH=MW+2*MX,MH+2*MY+40
to=Transformer.from_crs(4326,4547,always_xy=True).transform; back=Transformer.from_crs(4547,4326,always_xy=True).transform
X0=to(114.552,24.4)[0]; X1=to(115.598,24.4)[0]; m=(X1-X0)/MW; Y1=to(115.05,24.775)[1]; Y0=Y1-MH*m
print('m/px',round(m,2))
fx=lambda x,y: ((np.asarray(x)-X0)/m+MX,(Y1-np.asarray(y))/m+MY)
ll=lambda lo,la: tuple(map(float,fx(*to(lo,la))))
hexc=lambda q: np.array([int(q[i:i+2],16) for i in (1,3,5)],'f4')/255
INK,RED,BLU=hexc('#35251A'),hexc('#8E2F22'),hexc('#1F4E63')
# ---------- 底圖資料
with rasterio.open(HERE+'/data/dem_30m_4547.tif') as r:
    z=np.zeros((CH,CW),'f4'); reproject(r.read(1).astype('f4'),z,src_transform=r.transform,src_crs=r.crs,dst_transform=from_origin(X0-MX*m,Y1+MY*m,m,m),dst_crs=r.crs,resampling=Resampling.cubic)
fr=np.zeros((CH,CW),'u1'); fr[MY:MY+MH,MX:MX+MW]=1
def polymask(geoms):
    a=np.zeros((CH,CW),'u1')
    for g in geoms:
        for p in getattr(g,'geoms',[g]):
            cv2.fillPoly(a,[np.round(np.c_[fx(*np.array(q.coords).T[:2])]*2**P).astype('i4') for q in [p.exterior,*p.interiors]],255,cv2.LINE_AA,P)
    return a
def stroke(a,xy,w,v=255): cv2.polylines(a,[np.round(np.c_[xy]*2**P).astype('i4')],False,v,max(1,int(round(w))),cv2.LINE_AA,P)
county=lay('county').geometry.iloc[0]; cin=polymask([county])>127
def noise(s,seed,o=5):
    rr=np.random.default_rng(seed); v=np.zeros((CH,CW),'f4'); a_=1.; t=0
    for _ in range(o):
        v+=a_*cv2.resize(rr.standard_normal((int(CH/s)+3,int(CW/s)+3)).astype('f4'),(CW,CH),interpolation=cv2.INTER_CUBIC); t+=a_*a_; a_*=.55; s=max(s/2,1)
    return v/np.float32(np.sqrt(t))
A3=lambda *v: np.array(v,'f4')
# ---------- 舊紙
yy,xx=np.mgrid[0:CH,0:CW].astype('f4')
ed=np.minimum(np.minimum(xx,CW-xx),np.minimum(yy,CH-yy))+55*noise(240,3)
par=hexc('#E8D6AE')*np.ones((CH,CW,1),'f4')
stain=.040*noise(950,1)+.024*noise(170,2)
fib=np.random.default_rng(4).standard_normal((CH,CW)).astype('f4')
fib=cv2.GaussianBlur(fib,(0,0),sigmaX=5,sigmaY=.8)*1.6+cv2.GaussianBlur(np.random.default_rng(6).standard_normal((CH,CW)).astype('f4'),(0,0),sigmaX=.8,sigmaY=5)*1.6
grain=(.017*fib+.011*noise(3,7,2)).astype('f4')
par*=(1-np.clip(stain+.02,-.1,.3)[...,None]*A3(.7,1,1.6))
par*=(1-(.46*np.exp(-np.clip(ed,0,None)/130))[...,None]*A3(.6,.95,1.4))
fox=np.clip(noise(70,8,3)-2.25,0,1)*.32; par*=(1-fox[...,None]*A3(.4,.8,1.2))
del stain,ed,fib
inkn=(1+.16*noise(6,9,2)-.10*np.clip(noise(420,12,3),0,3)).astype('f4')
def ink(mk,c=INK,a=1.):
    global par
    k=np.clip(mk*inkn,0,1)*np.float32(a); par=par*(1-k[...,None])+par*c*np.float32(1.12)*k[...,None]
# ---------- 設色：縣內暖、縣外淡
zs=gaussian_filter(z,1.3); lo=np.clip((zs-120)/620,0,1)
inside=cv2.GaussianBlur(cin.astype('f4'),(0,0),2)
wash=(1-lo)[...,None]*A3(.125,.075,.235)+lo[...,None]*A3(.085,.15,.27)
wv=np.clip(1+.35*noise(120,21,3),.3,1.8); par*=1-(wash*(inside*.95*wv+(1-inside)*.28*wv)[...,None]*fr[...,None]).astype('f4'); del wash
# 柔和陰影
gy,gx=np.gradient(gaussian_filter(z,2.4)); gx/=m; gy/=m; sl=np.hypot(gx,gy); hs=np.clip((gx*.7+gy*.7)*2.6,-1,1)
by,bx=np.gradient(gaussian_filter(z,16)); big=np.clip((bx*.7+by*.7)/m*4.5,-1,1)
sh=np.clip(-(.55*hs+.6*big),0,1.2)*(.34+.30*inside); li=np.clip(.5*hs+.6*big,0,1)*(.05+.07*inside)
par=par*(1-(sh*fr)[...,None]*A3(.50,.60,.70))*(1+(li*fr)[...,None]*A3(.8,.8,.6)); del sh,li,big,bx,by
# ---------- 河流
riv=lay('rivers'); rt=lay('old_routes').set_index('name').geometry; wat=lay('water')
crd=lambda g: fx(*np.array(g.coords).T[:2])
thin=np.zeros((CH,CW),'u1')
for g,u in zip(riv.geometry,riv.up_km2):
    if u>=9: stroke(thin,crd(g),2+min(np.sqrt(u)/5.2,5),255 if u>25 else 200)
dj,lz,hp,bd=[rt[k] for k in ('东江（枫树坝大坝以下）','浰江（合水以下）','县城至合水水路','贝墩水（雨季通航）')]
rw=wat[wat['type']=='river']; lk=wat[(wat['type']=='lake')&(wat.area>9e4)]
def big_line(g,w): a=np.zeros((CH,CW),'u1'); stroke(a,crd(g),w); return a
def tapered(g,w0,w1):
    a=np.zeros((CH,CW),'u1'); x,y=crd(g); n=len(x)
    for i in range(0,n-1,6): stroke(a,(x[i:i+8],y[i:i+8]),w0+(w1-w0)*i/n)
    return a
djm=np.maximum(big_line(dj,19),polymask(rw.buffer(75).geometry)); mainr=np.maximum(djm,tapered(lz,15,19)); mainr=(cv2.GaussianBlur(mainr,(0,0),2.2)>127).astype('u1')*255; mainr=cv2.GaussianBlur(mainr,(0,0),.7)
lake=polymask(lk.geometry)
sec=tapered(hp,11,12)
bx_,by_=crd(bd); s_=np.r_[0,np.cumsum(np.hypot(np.diff(bx_),np.diff(by_)))]; rain=np.zeros((CH,CW),'u1')
for a_ in np.arange(0,s_[-1],74):
    q=np.linspace(a_,min(a_+36,s_[-1]),8); stroke(rain,(np.interp(q,s_,bx_),np.interp(q,s_,by_)),12)
rivall=np.maximum.reduce([thin,mainr,lake,sec,rain]); drv=edt(rivall<90).astype('f4')
# ---------- 注記位置（先算好，讓暈滃線避開字）
FN='/usr/share/fonts/opentype/noto/NotoSerifCJK-'; fo=lambda w,s: ImageFont.truetype(FN+w+'.ttc',s,index=3)
LB=[]  # 文字, x, y, 字號, 直排, 色, 字重, 字距
def L_(t,x,y,s,v=False,c='i',w='Bold',sp=1.12): LB.append((t,x,y,s,v,c,w,sp))
T={n:g for n,g in zip(lay('towns')['name'],lay('towns').geometry)}; pt=lambda g: tuple(map(float,fx(g.x,g.y)))
TR={'大坝镇':('大壩',74,0),'长塘镇':('長塘',74,-6),'下车镇':('下車',-72,34),'上陵镇':('上陵',74,0),'优胜镇':('優勝',-20,54),'贝墩镇':('貝墩',-74,0),'古寨镇':('古寨',-78,-8),'彭寨镇':('彭寨',-78,4),'公白镇':('公白',76,0),'浰源镇':('浰源',-76,0),'热水镇':('熱水',-76,0),'礼士镇':('禮士',0,-52)}
dots=[]
for k,(t,dx,dy) in TR.items(): x,y=pt(T[k]); dots.append((x,y)); L_(t,x+dx,y+dy,50,w='SemiBold')
cx_,cy_=pt(T['阳明镇']); L_('和平縣城',cx_+226,cy_-6,78,w='Black')
ports={n:pt(g) for n,g in zip(lay('old_ports')['name'],lay('old_ports').geometry)}
L_('合水港',ports['合水港'][0]+178,ports['合水港'][1]-14,72,c='r',w='Black'); L_('林寨港',ports['林寨港'][0]+12,ports['林寨港'][1]+104,72,c='r',w='Black'); L_('東水港',ports['东水港'][0]-190,ports['东水港'][1]+34,72,c='r',w='Black')
lx,ly=ll(115.2543,24.1015); L_('老隆',lx+110,ly+4,76,w='Black')
dx_,dy_=pt(dj.interpolate(0)); L_('楓樹壩',dx_+175,dy_+44,60,w='Black'); L_('一九七三年蓄水',dx_+212,dy_+102,42,w='SemiBold')
tx,ty=pt(lz.interpolate(.50,normalized=True)); L_('浰',tx-20,ty-150,112,c='b',w='Black'); L_('江',tx+230,ty-110,112,c='b',w='Black')
L_('東江',*ll(115.309,24.180),128,True,c='b',w='Black',sp=1.35)
L_('貝墩水',*ll(115.1415,24.4385),54,c='b')
tx,ty=pt(hp.interpolate(.5,normalized=True)); L_('和平河',tx-70,ty-6,54,True,c='b')
L_('楓樹壩水庫',*ll(115.425,24.505),54,True,c='b')
for t,lo_,la,s,v in [('江西省',114.90,24.728,92,False),('龍川縣',115.30,24.60,86,False),('連平縣',114.645,24.36,86,True),('東源縣',114.80,24.205,80,False)]: L_(t,*ll(lo_,la),s,v,c='g',w='Medium',sp=1.5)
def boxes(t,x,y,s,v,sp):
    n=len(t); L=s*sp*(n-1)+s; w,h=(s,L) if v else (L,s); return x-w/2,y-h/2,x+w/2,y+h/2
clr=np.zeros((CH,CW),'f4')
for t,x,y,s,v,c,w,sp in LB:
    a,b,c2,d=boxes(t,x,y,s,v,sp); q=s*.10; cv2.rectangle(clr,(int(a-q),int(b-q)),(int(c2+q),int(d+q)),.86 if c!='g' else .5,-1)
for x,y in dots: cv2.circle(clr,(int(x),int(y)),24,.86,-1)
clr=cv2.GaussianBlur(clr,(0,0),13)
# ---------- 暈滃線
r=np.random.default_rng(5); hc=Image.new('L',(CW,CH),0); dr=ImageDraw.Draw(hc); cnt=0; ST=8
for y0 in range(MY,MY+MH,ST):
    for x0 in range(MX,MX+MW,ST):
        i=min(int(y0+r.uniform(-4,4)),MY+MH-1); j=min(int(x0+r.uniform(-4,4)),MX+MW-1); s=sl[i,j]
        if s<.10 or drv[i,j]<9 or r.random()>min(1,.18+s*1.7)*(1-clr[i,j]): continue
        ln=8+min(15,s*30); q=[(j,i)]
        for _ in range(4):
            x,y=q[-1]; a,b=int(y),int(x)
            if not(MY<=a<MY+MH and MX<=b<MX+MW) or sl[a,b]<.05 or drv[a,b]<5: break
            q.append((x-gx[a,b]/sl[a,b]*ln/4,y-gy[a,b]/sl[a,b]*ln/4))
        if len(q)>2:
            tone=95+190*min(s,.6)-85*hs[i,j]; tone*=1. if cin[i,j] else .52
            dr.line(q,fill=int(np.clip(tone,22,240)),width=3 if (s-.3*hs[i,j]>.42 and cin[i,j]) else 2); cnt+=1
print('hachures',cnt)
ink(cv2.GaussianBlur(np.asarray(hc),(0,0),.6).astype('f4')/255*fr,hexc('#4A3422'),.80); del hc
# 字下提亮
pap=hexc('#EBDCB8'); k=(clr*.62*fr)[...,None]; par=par*(1-k)+pap*k
# ---------- 縣界：手工塗色帶 + 點劃線
di=edt(cin).astype('f4'); do=edt(~cin).astype('f4'); wob=di+6*noise(60,31,3)
band=np.where(cin,np.clip(1-wob/62,0,1)**.8*.62+.30*np.exp(-np.abs(wob-3)/5),0).astype('f4')*np.clip(1+.4*noise(90,33,3),.4,1.6)
ink(cv2.GaussianBlur(band,(0,0),1.6)*fr*(drv>1),hexc('#B4553C'),.85); del band,wob,di
bl=np.zeros((CH,CW),'u1')
for p in getattr(county,'geoms',[county]):
    x,y=fx(*np.array(p.exterior.coords).T[:2]); s=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    for a in np.arange(0,s[-1],64):
        q=np.linspace(a,a+38,6); stroke(bl,(np.interp(q,s,x),np.interp(q,s,y)),6)
        c_=a+51; cv2.circle(bl,(int(np.interp(c_,s,x)*16),int(np.interp(c_,s,y)*16)),int(4.2*16),255,-1,cv2.LINE_AA,4)
ink(bl.astype('f4')/255*fr,INK,.95)
# ---------- 畫河
def halo(mask,wd,a):
    global par
    h=np.clip(1-edt(mask<100).astype('f4')/wd,0,1)*a*fr; par=par*(1-h[...,None])+pap*h[...,None]
halo(np.maximum.reduce([mainr,sec,rain,lake]),13,.85)
ink(thin.astype('f4')/255*fr*np.where(cin,1,.62),hexc('#2D6276'),.88)
def river(mask,fill,edge=3.2,a=.95):
    f=mask.astype('f4')/255; ink(f*fr,fill,a); d1=edt(mask>127).astype('f4'); e=np.where(mask>127,np.clip(edge-d1+.6,0,1),0); ink(cv2.GaussianBlur(e.astype('f4'),(0,0),.6)*fr,hexc('#0F2C3A'),.92); return d1
d1=river(lake,hexc('#5E97A5'),3)
wl=np.zeros((CH,CW),'f4')
for q in range(9,70,9): wl=np.maximum(wl,np.clip(1.2-np.abs(d1-q),0,1)*np.exp(-q/40))
ink(wl*fr,hexc('#123746'),.8); del wl,d1
river(sec,hexc('#3C7C90'),2.2); river(rain,hexc('#3C7C90'),2.2); river(mainr,hexc('#2A6E88'),2.6)
# ---------- 小帆船
def boat(x,y,s=1.,fl=1):
    q=lambda *p: [(x+fl*a*s,y+b*s) for a,b in p]; H=3; im=Image.new('L',(int(260*s)*H,)*2,0); fm=im.copy(); o=130*s
    U=lambda *p: [((fl*a*s+o)*H,(b*s+o)*H) for a,b in p]; di_,df=ImageDraw.Draw(im),ImageDraw.Draw(fm); lw=int(3.4*H*max(s,.8))
    hull=U((-72,18),(-58,40),(-30,50),(34,50),(62,38),(82,10),(50,20),(-40,22)); df.polygon(hull,fill=255); di_.line(hull+hull[:1],fill=255,width=lw,joint='curve'); di_.line(U((-60,31),(64,31)),fill=200,width=int(lw*.6))
    di_.line(U((4,20),(6,-96)),fill=255,width=lw); di_.line(U((-44,20),(-46,-52)),fill=255,width=lw)
    for S in ([(8,-92),(60,-70),(66,4),(8,10)],[(-44,-50),(-8,-38),(-4,8),(-42,12)]):
        S_=U(*S); df.polygon(S_,fill=255); di_.line(S_+S_[:1],fill=255,width=lw,joint='curve')
        for t in (.25,.5,.75):
            a=np.array(S,'f4'); l=a[0]*(1-t)+a[3]*t; r_=a[1]*(1-t)+a[2]*t; di_.line(U(tuple(l),tuple(r_)),fill=235,width=int(lw*.7))
    for k_ in range(3): di_.arc([(fl*(-70+k_*52)*s+o-26*s)*H,(54*s+o)*H,(fl*(-70+k_*52)*s+o+26*s)*H,(70*s+o)*H],200,340,fill=190,width=int(lw*.7))
    n=im.size[0]//H; im,fm=im.resize((n,n),Image.LANCZOS),fm.resize((n,n),Image.LANCZOS); a0,b0=int(x-o),int(y-o); return a0,b0,n,np.asarray(im,'f4')/255,np.asarray(fm,'f4')/255
bi=np.zeros((CH,CW),'f4'); bf=bi.copy()
def near_line(g,t,dx,dy): x,y=pt(g.interpolate(t,normalized=True)); return x+dx,y+dy
for (x,y),s,fl in [(near_line(lz,.27,-95,85),.95,1),(near_line(lz,.80,166,-112),.80,1),(near_line(dj,.17,95,95),.95,-1),(near_line(dj,.44,150,-40),1.05,1),(near_line(dj,.71,-140,-30),1.05,-1)]:
    a0,b0,n,i_,f_=boat(x,y,s,fl); bi[b0:b0+n,a0:a0+n]=np.maximum(bi[b0:b0+n,a0:a0+n],i_); bf[b0:b0+n,a0:a0+n]=np.maximum(bf[b0:b0+n,a0:a0+n],f_)
h=cv2.GaussianBlur(cv2.dilate(np.maximum(bi,bf),np.ones((15,15))),(0,0),5)*.75; par=par*(1-h[...,None])+pap*h[...,None]
par=par*(1-bf[...,None])+hexc('#F0E2C0')*bf[...,None]; ink(bi,INK,1.); del bi,bf,h
# ---------- 向量圖層：墨、朱、藍、灰 四塊版
LAY={c:Image.new('L',(CW,CH),0) for c in 'irbg'}; DR={c:ImageDraw.Draw(v) for c,v in LAY.items()}
pf=Image.new('L',(CW,CH),0); DF=ImageDraw.Draw(pf)   # 留紙色
def txt(t,x,y,s,c='i',w='Bold',an='mm'): DR[c].text((x,y),t,font=fo(w,s),fill=255,anchor=an)
for t,x,y,s,v,c,w,sp in LB:
    n=len(t)
    for i_,ch in enumerate(t):
        o=(i_-(n-1)/2)*s*sp; txt(ch,x+(0 if v else o),y+(o if v else 0),s,c,w)
ci=lambda d,x,y,r_,**k: d.ellipse((x-r_,y-r_,x+r_,y+r_),**k)
for x,y in dots: ci(DF,x,y,13,fill=255); ci(DR['i'],x,y,13,outline=255,width=5)
for x,y in [(cx_,cy_)]: DF.rectangle((x-24,y-24,x+24,y+24),fill=255); DR['i'].rectangle((x-24,y-24,x+24,y+24),outline=255,width=7); ci(DR['i'],x,y,9,fill=255)
ci(DF,lx,ly,19,fill=255); ci(DR['i'],lx,ly,19,outline=255,width=7); ci(DR['i'],lx,ly,7,fill=255)
def seal(x,y,s=37):
    DF.rounded_rectangle((x-s-7,y-s-7,x+s+7,y+s+7),12,fill=255); DR['r'].rounded_rectangle((x-s,y-s,x+s,y+s),8,fill=255); DR['r'].text((x,y-2),'港',font=fo('Black',int(s*1.55)),fill=0,anchor='mm')
for x,y in ports.values(): seal(x,y)
def dam(x,y,an=0.):
    a=np.deg2rad(an); u=np.array([np.cos(a),np.sin(a)]); v=np.array([-u[1],u[0]]); c=np.array([x,y]); q=[tuple(c+u*p*34+v*w_*11) for p,w_ in ((-1,-1),(1,-1),(1,1),(-1,1))]; DF.polygon([tuple(c+u*p*41+v*w_*18) for p,w_ in ((-1,-1),(1,-1),(1,1),(-1,1))],fill=255); DR['i'].polygon(q,fill=255)
dam(dx_,dy_,55)
# 圖廓與經緯度
x0,y0,x1,y1=MX,MY,MX+MW,MY+MH; I=DR['i']
for o_,wd in ((0,5),(26,3),(56,9),(76,3)): I.rectangle((x0-o_,y0-o_,x1+o_,y1+o_),outline=255,width=wd)
def cross(deg,axis,edge):  # 經緯線與圖廓的交點
    if axis=='lon':
        Y=Y1 if edge==0 else Y0; xs=np.linspace(X0,X1,400); lo_=back(xs,np.full(400,Y))[0]; return float(fx(np.interp(deg,lo_,xs),Y)[0])
    X=X0 if edge==0 else X1; ys=np.linspace(Y0,Y1,400); la=back(np.full(400,X),ys)[1]; return float(fx(X,np.interp(deg,la,ys))[1])
lo0,la0=back(X0,Y1); la1=back(X0,Y0)[1]; lo1=back(X1,Y1)[0]
for q in range(int(lo0*60)-1,int(lo1*60)+2):
    for e_,(a,b) in enumerate(((y0-26,y0),(y1,y1+26))):
        u,v=[np.clip(cross(t/60,'lon',e_),x0,x1) for t in (q,q+1)]
        if q%2==0 and v-u>2: I.rectangle((u,a,v,b),fill=255)
        c=cross(q/60,'lon',e_)
        if q%10==0 and x0+60<c<x1-60: txt(f'{q//60}°{q%60:02d}′',c,y0-88 if e_==0 else y1+88,46,w='Medium',an='mb' if e_==0 else 'mt')
for q in range(int(la1*60)-1,int(la0*60)+2):
    for e_,(a,b) in enumerate(((x0-26,x0),(x1,x1+26))):
        u,v=[np.clip(cross(t/60,'lat',e_),y0,y1) for t in (q+1,q)]
        if q%2==0 and v-u>2: I.rectangle((a,u,b,v),fill=255)
        c=cross(q/60,'lat',e_)
        if q%10==0 and y0+60<c<y1-60:
            t=Image.new('L',(300,80),0); ImageDraw.Draw(t).text((150,40),f'{q//60}°{q%60:02d}′',font=fo('Medium',46),fill=255,anchor='mm'); t=t.rotate(90 if e_==0 else -90,expand=True); LAY['i'].paste(t,(int((x0-118 if e_==0 else x1+118)-40),int(c-150)))
# 羅盤
RX,RY=ll(114.632,24.695); R=235; ci(DF,RX,RY,R*1.03,fill=165)
for rr,wd in ((1.02,3),(.95,8),(.60,3)): ci(I,RX,RY,R*rr,outline=255,width=wd)
for ks,rl,rw_ in (([1,3,5,7,9,11,13,15],.58,.10),([2,6,10,14],.80,.15),([0,4,8,12],1.16,.19)):
    for q in ks:
        an=q*np.pi/8; u=np.array([np.sin(an),-np.cos(an)]); v=np.array([-u[1],u[0]]); c0=np.array([RX,RY]); tip=tuple(c0+u*R*rl)
        for sg in (1,-1):
            pg=[tip,tuple(c0+(u+v*sg)/np.sqrt(2)*R*rw_),(RX,RY)]; DF.polygon(pg,fill=255); I.polygon(pg,fill=0); DR['r'].polygon(pg,fill=0)
            if sg==1: DR['r' if q==0 else 'i'].polygon(pg,fill=255)
            I.line(pg+pg[:1],fill=255,width=4,joint='curve')
ci(DR['r'],RX,RY,20,fill=255); ci(I,RX,RY,20,outline=255,width=5)
for t,a,b in (('北',0,-1),('南',0,1),('東',1,0),('西',-1,0)): txt(t,RX+a*R*1.38,RY+b*R*1.38,72,'r' if t=='北' else 'i','Black')
# ---------- 題框
panels=[]
def panel(a,b,c,d,corner=22):
    panels.append((a,b,c,d))
    for v in LAY.values(): ImageDraw.Draw(v).rectangle((a,b,c,d),fill=0)
    DF.rectangle((a,b,c,d),fill=0)
    for o_,wd in ((0,8),(18,3),(33,3)): I.rectangle((a+o_,b+o_,c-o_,d-o_),outline=255,width=wd)
    for X in (a+33,c-33):
        for Y in (b+33,d-33): DR['r'].regular_polygon((X,Y,corner),4,fill=255); I.regular_polygon((X,Y,corner),4,outline=255,width=3) if hasattr(I,'regular_polygon') else None
# 右上直排題名
a,b,c,d=x1-600,y0+70,x1-70,y0+2020; panel(a,b,c,d); tcx=c-215
for i_,ch in enumerate('和平縣舊時水運圖'): txt(ch,tcx,b+175+i_*216,196,w='Black')
I.line((tcx-150,b+80,tcx-150,d-330),fill=255,width=3)
for i_,ch in enumerate('浰江東江航道並三港'): txt(ch,a+128,b+150+i_*84,60,w='SemiBold')
sx_,sy_=a+128,d-190; DR['r'].rounded_rectangle((sx_-62,sy_-100,sx_+62,sy_+100),12,fill=255)
for i_,ch in enumerate('仿古'): DR['r'].text((sx_,sy_-47+i_*92),ch,font=fo('Black',82),fill=0,anchor='mm')
for i_,ch in enumerate('二〇二六年製'): txt(ch,a+128,b+1085+i_*62,46,w='Medium')
# 左下：圖例、三港、興衰
a,b,c,d=x0+70,y1-945,x0+2370,y1-70; panel(a,b,c,d); H_=b+118
cols=[a+95,a+800,a+1560]
for X in (cols[1]-52,cols[2]-52): I.line((X,b+80,X,d-80),fill=255,width=3)
for X,t in zip(cols,('圖例','三港紀略','水運興衰')): txt(t,X,H_,76,w='Black',an='lm'); DR['r'].line((X,H_+58,X+76*len(t),H_+58),fill=255,width=5)
LG=[]  # 圖例河流樣線，隨後以河色畫
for i_,(k_,t) in enumerate((('main','舊時主要航道'),('sec','縣城至合水舊水路'),('rain','雨季方可行船'),('thin','其他河流'),('port','舊內河港'),('dam','大壩'),('bord','縣界'))):
    Y=H_+132+i_*88; X=cols[0]; txt(t,X+185,Y,49,w='SemiBold',an='lm')
    if k_ in ('main','sec','rain','thin'): LG.append((k_,X,X+145,Y))
    if k_=='port': seal(X+72,Y,27)
    if k_=='dam': dam(X+72,Y,0)
    if k_=='bord':
        for q in (0,62): I.line((X+q,Y,X+q+38,Y),fill=255,width=6); ci(I,X+q+50,Y,4,fill=255)
        I.line((X+124,Y,X+145,Y),fill=255,width=6)
Y=H_+122
for nm,ls in (('合水港',('距縣城七公里半。','民國時年吞吐二萬餘噸。')),('林寨港',('一九六〇年代初，','年吞吐四五千噸。')),('東水港',('浰江入東江處。六〇年代初','二萬五千噸以上，','一九九五年僅一千噸。'))):
    txt(nm,cols[1],Y,56,'r','Black','lm')
    for i_,t in enumerate(ls): txt(t,cols[1]+(182 if 0 else 0),Y+58+i_*54,45,w='SemiBold',an='lm')
    Y+=58+len(ls)*54+18
Y=H_+126
for h_,t in (('一九六〇年代以前','春夏水漲，合水以下通船'),('一九六四年後','貝墩水淺，停航'),('一九七〇年後','河道日淺，浰江陸續停航'),('一九七四年前後','東水客運最盛，年五萬一千人次'),('一九八五年後','客運大體終止，僅餘少許')):
    txt(h_,cols[2],Y,46,'r','Black','lm'); txt(t,cols[2],Y+54,45,w='SemiBold',an='lm'); Y+=118
# 右下：區位小圖
a,b,c,d=x1-1230,y1-960,x1-70,y1-70; panel(a,b,c,d); ia,ib,ic,id_=a+55,b+140,c-55,d-55
txt('和平縣在廣東之位置',(a+c)/2,b+92,58,w='Black')
gd=lay('guangdong_cities'); dv=lay('dongjiang_overview'); q0=to(112.75,22.45); sc=(to(116.45,23)[0]-q0[0])/(ic-ia); cyy=to(114.5,24.90)[1]-(id_-ib)/2*sc
gxy=lambda x,y: (ia+(np.asarray(x)-q0[0])/sc,(ib+id_)/2-(np.asarray(y)-cyy)/sc)
loc={k_:np.zeros((CH,CW),'u1') for k_ in ('land','line','riv','hp')}
def pg_(arr,gm,fill=True):
    for p in getattr(gm,'geoms',[gm]):
        q=[np.round(np.c_[gxy(*np.array(p.exterior.coords).T[:2])]*16).astype('i4')]
        cv2.fillPoly(arr,q,255,cv2.LINE_AA,4) if fill else cv2.polylines(arr,q,True,255,2,cv2.LINE_AA,4)
for gm in gd.geometry: pg_(loc['land'],gm); pg_(loc['line'],gm,False)
for gm in dv.geometry:
    for p in getattr(gm,'geoms',[gm]): cv2.polylines(loc['riv'],[np.round(np.c_[gxy(*np.array(p.coords).T[:2])]*16).astype('i4')],False,255,9,cv2.LINE_AA,4)
pg_(loc['hp'],county); clip=np.zeros((CH,CW),'u1'); clip[ib:id_,ia:ic]=1
for k_ in loc: loc[k_]=loc[k_]*clip
I.rectangle((ia,ib,ic,id_),outline=255,width=4)
for t,lo_,la,dx,dy in (('廣州',113.264,23.129,0,-42),('惠州',114.415,23.096,0,44),('河源',114.70,23.734,-72,-14),('老隆',115.254,24.10,74,10)):
    X,Y=gxy(*to(lo_,la)); X,Y=float(X),float(Y); ci(DF,X,Y,11,fill=255); ci(I,X,Y,11,outline=255,width=5); txt(t,X+dx,Y+dy,46,w='Bold')
X,Y=gxy(*to(114.60,24.52)); txt('和平',float(X)-78,float(Y),56,'r','Black')
# 比例尺：置於羅盤下方
L10=10000/m; sx,sy=RX-L10/2,RY+R*1.38+118; pa=(sx-70,sy-42,sx+L10+70,sy+92); panels.append(tuple(map(int,pa)))
for v in LAY.values(): ImageDraw.Draw(v).rectangle(pa,fill=0)
I.rectangle(pa,outline=255,width=5); I.rectangle((pa[0]+11,pa[1]+11,pa[2]-11,pa[3]-11),outline=255,width=2)
for i_ in range(4):
    q=(sx+L10*i_/4,sy-6,sx+L10*(i_+1)/4,sy+14); I.rectangle(q,outline=255,width=3)
    if i_%2==0: I.rectangle(q,fill=255)
for i_,t in ((0,'〇'),(2,'五'),(4,'十公里')): txt(t,sx+L10*i_/4-(24 if i_==4 else 0),sy+24,40,w='Bold',an='mt')
txt('高程 SRTM 30 米　河道據高程以 GRASS 提取　東江水面 ASTER 30 米　縣界、鄉鎮 高德（2016）　史實 南方＋（2019）　投影 CGCS2000 三度帶 114°E　仿古風格，非標準地圖',CW/2,y1+205,37,w='SemiBold')
# ---------- 合成
for a,b,c,d in panels:
    s_=np.s_[b:d,a:c]; base=hexc('#E9D9B2')*(1-(.05+.04*np.clip(cv2.resize(np.random.default_rng(a+b).standard_normal((7,9)).astype('f4'),(c-a,d-b),interpolation=cv2.INTER_CUBIC),-1,2))[...,None]*A3(.7,1,1.6)); par[s_]=par[s_]*.10+base*.90
f=np.asarray(pf,'f4')/255; par=par*(1-f[...,None])+hexc('#EFE1BE')*f[...,None]
A=lambda k_: loc[k_].astype('f4')/255
south=(yy>float(gxy(0,to(114.5,23.4)[1])[1])).astype('f4'); sea=clip*(1-A('land'))*south; lm=clip*(1-sea)*np.where(A('land')>.5,1,.35); ink(sea.astype('f4'),hexc('#6FA3AC'),.42); ds=edt(sea>.5).astype('f4')
for q in range(8,60,10): ink((np.clip(1.2-np.abs(ds-q),0,1)*(ds>0)*np.exp(-q/45)).astype('f4'),hexc('#1F4E63'),.6)
ink(lm.astype('f4'),hexc('#D8C48E'),.35); ink(A('line'),hexc('#6B4F38'),.65); ink(A('riv'),hexc('#1F5F78'),.95); ink(A('hp'),hexc('#B8452F'),.85); del ds,sea,lm
lg={k_:np.zeros((CH,CW),'u1') for k_ in ('m','t')}
for k_,u,v,Y in LG:
    wv=[(X,Y+6*np.sin((X-u)/145*2*np.pi)) for X in np.linspace(u,v,40)]; w_=tuple(np.array(wv).T)
    if k_=='rain':
        for q in range(4): stroke(lg['m'],tuple(k9[q*10:q*10+7] for k9 in w_),10)
    else: stroke(lg['t' if k_=='thin' else 'm'],w_,{'main':16,'sec':10,'thin':4}[k_])
ink(lg['t'].astype('f4')/255,hexc('#2D6276'),.9); river_fr=fr; river(lg['m'],hexc('#2A6E88'),2.6)
for k_,c_,a_ in (('g',hexc('#6E5842'),.72),('b',hexc('#174A60'),.97),('i',INK,.97),('r',RED,.95)): ink(cv2.GaussianBlur(np.asarray(LAY[k_]),(0,0),.7).astype('f4')/255,c_,a_)
# ---------- 紙紋、摺痕、磨損
par*=(1-grain[...,None])
def crease(pos,ax,seed):
    global par
    n=CH if ax==1 else CW; w_=np.cumsum(np.random.default_rng(seed).standard_normal(n)).astype('f4'); w_=gaussian_filter(w_,40)*.10; w_-=w_.mean(); D=((xx-pos).T-w_).T if ax==1 else None
    if ax==1: D=xx-pos-w_[:,None]
    else: D=yy-pos-w_[None,:]
    D=D.astype('f4'); worn=np.clip(noise(26,seed+50,4)-.35,0,1)*np.exp(-np.abs(D)/7); par=par*(1-.13*np.exp(-np.abs(D+3)/5)[...,None]-.05*np.exp(-np.abs(D)/60)[...,None])*(1+.09*np.exp(-np.abs(D-7)/7)[...,None]); par=par*(1-worn[...,None]*.7)+hexc('#EBDDBB')*worn[...,None]*.7
for q,ax,sd in ((CW/3,1,71),(2*CW/3,1,72),(CH/2,0,73)): crease(q,ax,sd)
rub=np.clip(noise(9,91,3)*.6+noise(300,92,3)*.7-1.75,0,1)*.55; par=par*(1-rub[...,None])+hexc('#E9DAB6')*rub[...,None]
im=Image.fromarray((np.clip(par,0,1)*255).round().astype('u1')); print(im.size)
o=HERE+'/output/heping_antique_waterways'; im.save(o+'_300dpi.png',dpi=(300,300)); im.convert('RGB').save(o+'.pdf',resolution=300,quality=93); im.save(o+'.jpg',dpi=(300,300),quality=93); im.resize((1800,int(1800*CH/CW)),Image.LANCZOS).save(o+'_preview.jpg',quality=90)
