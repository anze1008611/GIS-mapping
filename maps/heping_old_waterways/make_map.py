"""和平县旧时水运图：读取 data/ 出图到 output/。依赖 numpy scipy matplotlib geopandas rasterio fonttools 和 Noto CJK 字体。"""
import os, glob, tempfile, numpy as np, rasterio, geopandas as gpd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
from matplotlib.lines import Line2D
from matplotlib.path import Path; from matplotlib.patches import PathPatch
from shapely.geometry import Point, box, LineString
from shapely.ops import substring
from scipy.ndimage import gaussian_filter
from fontTools.ttLib import TTCollection
HERE=os.path.dirname(os.path.abspath(__file__)); GPKG=HERE+'/data/heping_waterways.gpkg'
# matplotlib 只认 ttc 里的第一个字体（日文字形），先把简体字形拆出来
TMP=tempfile.mkdtemp()
for k_ in ('Sans','Serif'):
    for w_ in ('Regular','Medium','Bold'):
        for f in glob.glob(f'/usr/share/fonts/**/Noto{k_}CJK-{w_}.ttc',recursive=True)[:1]:
            for ft in TTCollection(f).fonts:
                if f'Noto {k_} CJK SC' in (ft['name'].getDebugName(16) or ft['name'].getDebugName(1)): ft.save(f'{TMP}/{k_}-{w_}.otf'); fm.fontManager.addfont(f'{TMP}/{k_}-{w_}.otf'); break
plt.rcParams['font.family']=['Noto Sans CJK SC','DejaVu Sans']; SER='Noto Serif CJK SC'
C=4547
lay=lambda n: gpd.read_file(GPKG,layer=n)
cty,towns,riv,wat=lay('county'),lay('towns'),lay('rivers').rename(columns={'hyriv_id':'id','up_km2':'up'}),lay('water').rename(columns={'type':'t'})
one=lambda g: g.geoms[0] if g.geom_type.startswith('Multi') and len(g.geoms)==1 else g
riv['geometry']=[one(g) for g in riv.geometry]
with rasterio.open(HERE+'/data/dem_smooth_4547.tif') as f_: Z=f_.read(1); b_=f_.bounds; ext=(b_.left,b_.right,b_.bottom,b_.top); res=f_.res[0]
w2=lambda lon,lat: gpd.GeoSeries([Point(lon,lat)],crs=4326).to_crs(C).iloc[0]
INK='#22323a'; NAV='#0d4f7c'; NAV2='#2f86b5'; THIN='#6fa9c4'; RED='#b23a2a'; PAPER='#f4efe4'; MUTE='#5d6a6c'
FW,FH=16.5,11.7; fig=plt.figure(figsize=(FW,FH),dpi=240,facecolor=PAPER)
mx,my,mw,mh=0.45,0.6,11.35,10.65
ax=fig.add_axes([mx/FW,my/FH,mw/FW,mh/FH]); 
cx,cy=(w2(114.655,24.4).x+w2(115.44,24.4).x)/2,0
X0,X1=w2(114.655,24.4).x,w2(115.44,24.4).x; H=(X1-X0)*mh/mw; yc=(w2(115,24.075).y+w2(115,24.735).y)/2; Y0,Y1=yc-H/2,yc+H/2
print('km',(X1-X0)/1000,H/1000)
# relief
def hs(z,az,alt,ex=2.6):
    gy,gx=np.gradient(z*ex,res); gy=-gy; sl=np.arctan(np.hypot(gx,gy)); asp=np.arctan2(-gx,-gy)  # aspect cw from north
    a=np.radians(az); t=np.radians(alt); return np.clip(np.sin(t)*np.cos(sl)+np.cos(t)*np.sin(sl)*np.cos(a-asp),0,1)
z=gaussian_filter(Z,3.5); sh=.55*hs(z,315,42)+.2*hs(z,270,45)+.15*hs(z,0,45)+.1*hs(z,45,50)
big=hs(gaussian_filter(Z,28),315,40,4); sh=.78*sh+.22*big
lo,hi=np.percentile(sh,[1,99]); sh=np.clip((sh-lo)/(hi-lo),0,1)
cm=LinearSegmentedColormap.from_list('t',[(0,'#d3dcc0'),(.14,'#dfe0c3'),(.32,'#e9dcb9'),(.55,'#dcc299'),(.8,'#c9a583'),(1,'#efe6da')])
rgb=cm(np.clip((z-70)/(1050-70),0,1))[:,:,:3]
f=(0.50+0.62*sh)[:,:,None]; col=np.clip(rgb*f*np.array([1,1,1.0])+(1-np.clip(f,0,1))*np.array([.16,.2,.27])*.55,0,1)
ax.imshow(col,extent=ext,interpolation='bicubic',zorder=0)
ax.set_xlim(X0,X1); ax.set_ylim(Y0,Y1); ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect('equal')
# veil outside county
def ppath(geom):
    v=[];c=[]
    for p in getattr(geom,'geoms',[geom]):
        for r in [p.exterior,*p.interiors]:
            a=np.array(r.coords); v+=a.tolist(); c+=[1]+[2]*(len(a)-2)+[79]
    return Path(v,c)
G=cty.geometry.iloc[0]; out=box(X0-9e3,Y0-9e3,X1+9e3,Y1+9e3).difference(G)
ax.add_patch(PathPatch(ppath(out),fc=PAPER,ec='none',alpha=.56,zorder=1))
for k,(w,a) in enumerate([(13,.10),(8.5,.14),(4.5,.2)]):
    ax.add_patch(PathPatch(ppath(G),fc='none',ec='#7b5a3c',lw=w,alpha=a,zorder=1.2,joinstyle='round'))
ax.add_patch(PathPatch(ppath(G),fc='none',ec='#5a3d28',lw=1.5,ls=(0,(7,2,1.5,2)),zorder=1.4))
R=riv.set_index('id').geometry
liz,bei,hep=R[41014203],R[41012262],R[41007298]; dj=R[41032774]
def ln(g,**k): 
    for q in getattr(g,'geoms',[g]): ax.plot(*np.array(q.coords).T,solid_capstyle='round',solid_joinstyle='round',**k)
view=box(X0,Y0,X1,Y1)
main={41014203,41012262,41007298,41032774}
for _,r in riv[(riv.up>40)&~riv.id.isin(main)].iterrows():
    if r.geometry.intersects(view): ln(r.geometry,color=THIN,lw=.7+min(np.sqrt(r.up)/22,1.5),zorder=2,alpha=.9 if r.geometry.intersects(G) else .6)
# key points on rivers
T={n:g for n,g in zip(towns['name'],towns.geometry)}
def on(l,p): return l.project(p)
hs_s=on(liz,Point(hep.coords[-1])); port_hs=liz.interpolate(hs_s)
port_lz=liz.interpolate(on(liz,T['林寨镇'])); port_ds=Point(liz.coords[-1])
hc=T['阳明镇']; s_hc=on(hep,hc); bd_s=on(bei,T['贝墩镇'])
liz_up=substring(liz,0,hs_s); liz_nav=substring(liz,hs_s,liz.length)
hep_up=substring(hep,0,s_hc); hep_nav=substring(hep,s_hc,hep.length)
bei_up=substring(bei,0,bd_s); bei_nav=substring(bei,bd_s,bei.length)
for g in (liz_up,hep_up,bei_up): ln(g,color=THIN,lw=2.2,zorder=2.2)
# Dongjiang trunk : 30 m water polygons + line where raster has no data
rw=wat[wat.t=='river'].union_all(); lk=wat[wat.t=='lake']
trunk_top=on(dj,w2(115.303,24.345)); s0=on(dj,w2(115.3606,24.4119)); s0=on(dj,w2(115.366,24.416))
gap=substring(dj,s0,trunk_top); upr=substring(dj,0,s0)
CAS='#fbf8f0'
ln(upr,color=THIN,lw=2.4,zorder=2.2)
ln(R[41003789],color=THIN,lw=2.0,zorder=2.2)
ln(liz_nav,color=CAS,lw=7.6,zorder=3); ln(hep_nav,color=CAS,lw=5.6,zorder=3); ln(bei_nav,color=CAS,lw=5.2,zorder=3)
ln(gap,color=CAS,lw=7.6,zorder=3)
for g in getattr(rw,'geoms',[rw]): 
    if g.intersects(view): ax.add_patch(PathPatch(ppath(g),fc=CAS,ec=CAS,lw=7.2,zorder=3,joinstyle='round'))
ln(gap,color=NAV,lw=4.6,zorder=4)
for g in getattr(rw,'geoms',[rw]):
    if g.intersects(view): ax.add_patch(PathPatch(ppath(g),fc=NAV,ec=NAV,lw=3.6,zorder=4,joinstyle='round'))
ln(liz_nav,color=NAV,lw=4.4,zorder=4); ln(hep_nav,color=NAV2,lw=3.0,zorder=4)
for q in [bei_nav]: ax.plot(*np.array(q.coords).T,color=NAV2,lw=3.0,ls=(0,(2.6,1.1)),zorder=4)
for g in lk.geometry:
    if g.intersects(view) and g.area>2e5: ax.add_patch(PathPatch(ppath(g),fc='#4b93b8',ec=NAV,lw=.5,zorder=3.6))
# flow arrows
def arrow(l,s,c='white',sz=1.0):
    a=l.interpolate(s); b=l.interpolate(s+500); v=np.array([b.x-a.x,b.y-a.y]); v/=np.hypot(*v); n=np.array([-v[1],v[0]]); p=np.array([a.x,a.y]); q=np.array([p-v*230*sz+n*250*sz,p+v*230*sz,p-v*230*sz-n*250*sz])
    ax.plot(*q.T,color=c,lw=1.25,solid_capstyle='round',zorder=4.6)
L=liz_nav.length
halo=[pe.withStroke(linewidth=2.8,foreground='#faf6ec',alpha=.92)]
# towns
off={'大坝镇':(9,0,'left'),'长塘镇':(9,0,'left'),'下车镇':(9,0,'left'),'上陵镇':(9,0,'left'),'优胜镇':(-9,0,'right'),'贝墩镇':(9,4,'left'),'古寨镇':(-9,0,'right'),'彭寨镇':(-9,2,'right'),'公白镇':(-9,0,'right'),'浰源镇':(9,6,'left'),'热水镇':(-9,2,'right'),'礼士镇':(-9,0,'right')}
for n,(dx,dy,ha) in off.items():
    p=T[n]; ax.plot(p.x,p.y,'o',ms=5,mfc='#fffdf7',mec=INK,mew=1.1,zorder=6)
    ax.annotate(n,(p.x,p.y),xytext=(dx,dy),textcoords='offset points',ha=ha,va='center',fontsize=10.5,color=INK,path_effects=halo,zorder=7)
ax.plot(hc.x,hc.y,'o',ms=10,mfc='#fffdf7',mec=INK,mew=1.6,zorder=6); ax.plot(hc.x,hc.y,'o',ms=4.2,color=INK,zorder=6.1)
ax.annotate('和平县城',(hc.x,hc.y),xytext=(12,3),textcoords='offset points',va='center',fontsize=14,weight='bold',color=INK,path_effects=halo,zorder=7)
ll=w2(115.2543,24.1015); ax.plot(ll.x,ll.y,'o',ms=8,mfc='#fffdf7',mec=INK,mew=1.4,zorder=6)
ax.annotate('龙川老隆',(ll.x,ll.y),xytext=(12,-3),textcoords='offset points',va='center',fontsize=13,weight='bold',color=INK,path_effects=halo,zorder=7)
dm=w2(115.3606,24.4119); ax.plot(dm.x,dm.y,marker='s',ms=10,mfc=INK,mec='white',mew=1.2,zorder=6)
ax.annotate('枫树坝大坝',(dm.x,dm.y),xytext=(-12,13),textcoords='offset points',ha='right',fontsize=12,weight='bold',color=INK,path_effects=halo,zorder=7)
ax.annotate('1973年蓄水',(dm.x,dm.y),xytext=(-12,1),textcoords='offset points',ha='right',fontsize=9.5,color=INK,path_effects=halo,zorder=7)
# ports
def port(p): 
    ax.plot(p.x,p.y,'o',ms=19,mfc=RED,mec='#fffaf0',mew=2,zorder=8); ax.text(p.x,p.y,'\u2693',family='DejaVu Sans',ha='center',va='center_baseline',fontsize=12,color='white',zorder=8.1)
for p in (port_hs,port_lz,port_ds): port(p)
def card(p,x,y,w,t,ls,h=None):
    # x,y inches in map frame (lower-left)
    k=(X1-X0)/mw; h=h or .40+.235*len(ls); x_,y_=X0+x*k,Y0+y*k; W_,H_=w*k,h*k
    tx=min(max(p.x,x_),x_+W_); ty=min(max(p.y,y_),y_+H_)
    ax.plot([p.x,tx],[p.y,ty],color=RED,lw=1.3,zorder=7.5)
    ax.add_patch(FancyBboxPatch((x_,y_),W_,H_,boxstyle=f'round,pad=0,rounding_size={.05*k}',fc='#fffcf4',ec=RED,lw=1.1,zorder=9,alpha=.97))
    ax.text(x_+.13*k,y_+H_-.20*k,t,fontsize=13.5,weight='bold',family=SER,color=RED,va='center',zorder=9.1)
    for i,s in enumerate(ls): ax.text(x_+.13*k,y_+H_-(.46+.235*i)*k,s,fontsize=10,color=INK,va='center',zorder=9.1)
card(port_hs,0.85,1.78,2.3,'合水港',['离县城 7.5 公里','民国时年吞吐 2 万多吨','1970 年后河浅停用'])
card(port_lz,4.75,0.42,2.45,'林寨港',['1960 年代初年吞吐','4000–5000 吨','1970 年后河浅停用'])
card(port_ds,8.88,2.02,2.35,'东水港',['浰江在这里汇入东江','1960 年代初 2.5 万吨以上','1995 年只剩 1000 吨'])
# river names
def rn(l,s,t,dx,dy,fs=15,c=NAV):
    p=l.interpolate(s); ax.text(p.x+dx,p.y+dy,t,fontsize=fs,family=SER,weight='bold',style='normal',color=c,ha='center',va='center',path_effects=halo,zorder=7)
p=liz_nav.interpolate(L*.36); lx,ly=p.x+4700,p.y+1500
ax.text(lx,ly,'浰　江',fontsize=18,family=SER,weight='bold',color=NAV,ha='center',va='center',path_effects=halo,zorder=7)
ax.annotate('',xy=(lx+2300,ly-1500),xytext=(lx-1900,ly-1500),arrowprops=dict(arrowstyle='-|>',color=NAV,lw=1.6,mutation_scale=13),zorder=7)
p=liz_up.interpolate(liz_up.length*.55); ax.text(p.x-900,p.y,'浰江上游',fontsize=11.5,family=SER,color=NAV2,ha='right',va='center',path_effects=halo,zorder=7)
p=hep_nav.interpolate(hep_nav.length*.55); ax.text(p.x-900,p.y,'和平河',fontsize=12,family=SER,weight='bold',color=NAV2,ha='right',va='center',path_effects=halo,zorder=7)
p=bei_nav.interpolate(bei_nav.length*.62); ax.text(p.x+1000,p.y,'贝墩水',fontsize=13,family=SER,weight='bold',color=NAV2,ha='left',va='center',path_effects=halo,zorder=7)
q=w2(115.312,24.158); ax.annotate('',xy=(q.x,q.y-4600),xytext=(q.x,q.y-1300),arrowprops=dict(arrowstyle='-|>',color=NAV,lw=1.8,mutation_scale=14),zorder=7); ax.text(q.x,q.y,'东　江',fontsize=20,family=SER,weight='bold',color=NAV,ha='center',va='center',path_effects=halo,zorder=7)
q=w2(115.356,24.468); ax.text(q.x,q.y,'枫树坝水库',fontsize=12,family=SER,weight='bold',color=NAV,ha='right',va='center',path_effects=halo,zorder=7)
for (lo_,la,t,fs) in [(114.86,24.695,'江 西 省',14),(115.36,24.62,'龙 川 县',13),(114.893,24.115,'东 源 县',13),(114.683,24.40,'连\n平\n县',13)]:
    q=w2(lo_,la); ax.text(q.x,q.y,t,fontsize=fs,color='#8a8172',ha='center',va='center',zorder=5)
# exit label
ax.text(X0+8.12*(X1-X0)/mw,Y0+.2*(X1-X0)/mw,'↙ 往河源、惠州、广州',fontsize=12.5,weight='bold',color=NAV,ha='left',va='center',path_effects=halo,zorder=7)
# scale & north
k=(X1-X0)/mw; sx,sy=X0+.35*k,Y0+.42*k
for i,c in enumerate([INK,'#fffdf7',INK,'#fffdf7']): ax.add_patch(Rectangle((sx+i*2500,sy),2500,.075*k,fc=c,ec=INK,lw=.8,zorder=8))
for v in (0,5,10): ax.text(sx+v*1000,sy+.17*k,f'{v}'+(' km' if v==10 else ''),ha='center',fontsize=9.5,color=INK,path_effects=halo,zorder=8)
nx,ny=X1-.5*k,Y1-.95*k
ax.add_patch(plt.Polygon([(nx,ny+.55*k),(nx-.14*k,ny),(nx,ny+.12*k)],fc=INK,ec=INK,zorder=8)); ax.add_patch(plt.Polygon([(nx,ny+.55*k),(nx+.14*k,ny),(nx,ny+.12*k)],fc='#fffdf7',ec=INK,lw=.9,zorder=8))
ax.text(nx,ny+.68*k,'N',ha='center',va='center',fontsize=14,weight='bold',family=SER,color=INK,zorder=8)
for s in ax.spines.values(): s.set_color(INK); s.set_linewidth(1.6); s.set_zorder(20)
# ---------------- side panel
px=mx+mw+.35; pw=FW-px-.45
def T_(x,y,s,**kw): kw.setdefault('color',INK); kw.setdefault('va','center'); return fig.text(x/FW,y/FH,s,**kw)
def rule(y,lw=.8,c=INK): fig.add_artist(Line2D([px/FW,(px+pw)/FW],[y/FH]*2,color=c,lw=lw))
T_(px,10.92,'和平县旧时水运图',fontsize=30,weight='bold',family=SER)
T_(px,10.38,'浰江、东江航道与三个内河港',fontsize=14,color=MUTE)
rule(10.08,1.6)
# locator
la=fig.add_axes([px/FW,7.42/FH,pw/FW,2.42/FH]); gd=lay('guangdong_cities')
gd.plot(ax=la,color='#e6dfcd',edgecolor='#fffdf7',linewidth=.7); 
ne=lay('dongjiang_overview'); ne.plot(ax=la,color=NAV,linewidth=2)
cty.plot(ax=la,color=RED,edgecolor='#fffdf7',linewidth=.6)
a,b=w2(112.72,22.42),w2(116.6,25.1); la.set_xlim(a.x,b.x); mid=(a.y+b.y)/2-6e3; hh=(b.x-a.x)*2.42/pw/2; la.set_ylim(mid-hh,mid+hh); la.set_aspect('equal'); la.set_facecolor('#dfe6e2'); la.set_xticks([]); la.set_yticks([]); la.set_xlabel(''); la.set_ylabel('')
for s in la.spines.values(): s.set_color(INK); s.set_linewidth(1)
h2=[pe.withStroke(linewidth=2.2,foreground='#f7f2e6')]
for n,lo_,l_,dx,dy,ha in [('广州',113.264,23.129,0,9,'center'),('惠州',114.415,23.096,4,-10,'center'),('河源',114.70,23.734,-7,3,'right'),('老隆',115.254,24.10,8,-3,'left')]:
    q=w2(lo_,l_); la.plot(q.x,q.y,'o',ms=5,mfc='#fffdf7',mec=INK,mew=1.2,zorder=5); la.annotate(n,(q.x,q.y),xytext=(dx,dy),textcoords='offset points',ha=ha,va='center',fontsize=10.5,color=INK,path_effects=h2,zorder=6)
q=w2(114.76,24.60); la.annotate('和平县',(q.x,q.y),xytext=(-6,3),textcoords='offset points',ha='right',fontsize=12,weight='bold',color=RED,path_effects=h2)
T_(px+.1,7.58,'大概位置：广东省东北部',fontsize=9.5,color=INK,path_effects=h2)
# legend
y=7.05; T_(px,y,'图例',fontsize=15,weight='bold',family=SER)
def leg(y,kind,t):
    x0=px+.05; x1=px+.62; 
    A=lambda **k:fig.add_artist(Line2D([x0/FW,x1/FW],[y/FH]*2,**k))
    if kind=='nav': A(color=NAV,lw=4.6)
    if kind=='nav2': A(color=NAV2,lw=3)
    if kind=='rain': A(color=NAV2,lw=3,ls=(0,(2.6,1.1)))
    if kind=='thin': A(color=THIN,lw=1.8)
    if kind=='cty': A(color='#5a3d28',lw=1.6,ls=(0,(7,2,1.5,2)))
    xm=(x0+x1)/2/FW
    if kind=='port': fig.add_artist(Line2D([xm],[y/FH],marker='o',ms=15,mfc=RED,mec='#fffaf0',mew=1.4,ls='')); fig.text(xm,y/FH,'\u2693',family='DejaVu Sans',ha='center',va='center_baseline',fontsize=9.5,color='white',zorder=10)
    if kind=='dam': fig.add_artist(Line2D([xm],[y/FH],marker='s',ms=9,mfc=INK,mec='white',ls=''))
    T_(px+.82,y,t,fontsize=11)
for i,(a_,t) in enumerate([('nav','主要旧航道（浰江合水以下、东江）'),('nav2','县城到合水的旧水路'),('rain','雨季才能行船（贝墩水）'),('thin','其他河流'),('port','旧内河港'),('dam','大坝'),('cty','县界')]): leg(y-.36-.31*i,a_,t)
rule(4.42)
T_(px,4.12,'船是怎么没的',fontsize=15,weight='bold',family=SER)
ev=[('1960年代前','春夏季，合水以下能通航'),('1964年后','贝墩水太浅，停航'),('1970年后','河道日浅，浰江陆续停航'),('1974前后','东水客运高峰，年 5.1 万人次'),('1985年后','水上客运基本结束，\n只剩东水到老隆少量业务')]
yy=3.72; xs=px+.12; ys=[]
for i,(a_,t) in enumerate(ev):
    ys.append(yy); T_(px+.36,yy,a_,fontsize=11,weight='bold',color=RED); T_(px+1.36,yy+(0 if '\n' not in t else -.1),t,fontsize=11,linespacing=1.45); yy-=.38
fig.add_artist(Line2D([xs/FW]*2,[ys[0]/FH,ys[-1]/FH],color=RED,lw=1.4))
for q in ys: fig.add_artist(Line2D([xs/FW],[q/FH],marker='o',ms=7,mfc=PAPER,mec=RED,mew=1.8,ls=''))
rule(1.72)
T_(px,1.12,'河网 HydroRIVERS v1.0（约 500 m）；东江水面 ASTER 水体数据（30 m）\n高程瓦片 Asukana/Elevation（应源自 GMTED2010，约 560 m）\n县界、乡镇点 高德（2016，已转 WGS84）；水运史实 南方+（2019）\nCGCS2000 3 度带，中央经线 114°E。河线经平滑，港口位置按河口和镇区\n估定，贝墩水通航终点为约略位置。学习用图，非审图底图。2026-12',fontsize=7.6,color=MUTE,linespacing=1.6)
for e_,k_ in (('_A3.pdf',{}),('_A3_240dpi.png',{'dpi':240})): fig.savefig(HERE+'/output/heping_old_waterways'+e_,facecolor=PAPER,**k_)
print('ok')
