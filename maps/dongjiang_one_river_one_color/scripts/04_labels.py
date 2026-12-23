"""标题、地名、图例、比例尺，导出 PNG 和 PDF。"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
WORK=os.environ.get("DJ_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK)
import pickle,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from hydrorivers import px
Y=pickle.load(open('lay.pkl','rb'));OX,OY=Y['OX'],Y['OY']
im=Image.open('art.png').convert('RGB');CW,CH=im.size
F='/usr/share/fonts/opentype/noto/'
def font(k,sz,idx=2): return ImageFont.truetype(F+k,sz,index=idx)
import os
SB,SR='NotoSerifCJK-Bold.ttc','NotoSerifCJK-Regular.ttc' if os.path.exists(F+'NotoSerifCJK-Regular.ttc') else 'NotoSansCJK-Regular.ttc'
NR='NotoSansCJK-Regular.ttc'
INK=(38,42,52);SOFT=(98,100,106);d=ImageDraw.Draw(im,'RGBA')
def pt(lon,lat):
    x,y=px(lon,lat);return float(x)*1.5+OX,float(y)*1.5+OY
def vert(x,y,t,f,fill,gap=1.12):
    for c in t: d.text((x,y),c,font=f,fill=fill,anchor='mt');y+=f.size*gap
    return y
# province line
gj=json.load(open('data/provinces.geojson'))
L=np.load('base.npz')['L'];M=cv2.dilate((L>0).astype('u1'),np.ones((41,41),'u1'))
for f in gj['features']:
    if '广东' not in f['properties']['name']: continue
    G=f['geometry'];polys=G['coordinates'] if G['type']=='MultiPolygon' else [G['coordinates']]
    ring=max((p[0] for p in polys),key=len);r=np.array(ring);x,y=px(r[:,0],r[:,1]);P=np.c_[x*1.5+OX,y*1.5+OY]
    seg=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];t=np.arange(0,seg[-1],2);P=np.c_[np.interp(t,seg,P[:,0]),np.interp(t,seg,P[:,1])]
    for i in range(0,len(P)-9,16):
        a=P[i:i+9];cx,cy=int((a[4,0]-OX)/1.5),int((a[4,1]-OY)/1.5)
        if 0<=cy<M.shape[0] and 0<=cx<M.shape[1] and a[4,1]<3000 and M[cy,cx]: d.line([tuple(v) for v in a],fill=(45,45,50,150),width=4)
# title
d.text((330,400),'一水一色',font=font(SB,300),fill=INK)
sub=['东江，从寻乌、定南的山里流到博罗。','每条支流带着自己的颜色一路向下，','水越多，色带越宽。']
for i,t in enumerate(sub): d.text((342,850+i*94),t,font=font(SR,60),fill=INK)
# river names
lab={'xunwu':('寻乌水',4030,1130),'beiling':('贝岭水',3440,1010),'li':('浰江',3140,1740),'xinfeng':('新丰江',2130,2010),'gongzhuang':('公庄河',1880,3560),'qiuxiang':('秋香江',3030,3600),'xizhi':('西枝江',2940,4230),'danshui':('淡水河',1770,4960)}
def halo(x,y,t,f,fill,hc,an='mm',r=9,al=1.0):
    global im,d
    b=Image.new('L',im.size,0);ImageDraw.Draw(b).text((x,y),t,font=f,fill=255,anchor=an,stroke_width=r)
    bx=b.getbbox();bx=(bx[0]-40,bx[1]-40,bx[2]+40,bx[3]+40)
    m=cv2.GaussianBlur(np.array(b.crop(bx)),(0,0),9);m=Image.fromarray((m*al).astype('u1'))
    im.paste(Image.new('RGB',m.size,hc),bx[:2],m);d=ImageDraw.Draw(im,'RGBA');d.text((x,y),t,font=f,fill=fill,anchor=an)
CN={k:v[0] for k,v in lab.items()}
for k,(t,x,y) in lab.items():
    c=tuple(int(int(Y['COL'][k][i:i+2],16)*.62) for i in(1,3,5))
    halo(x,y,t,font(SB,72),(255,255,255),c,al=.62)
halo(*(np.array(pt(114.60,23.80))+[-330,95]),'新丰江水库',font(SR,46),(24,60,100),(226,238,246),al=.8)
for t,lo,la,dx,dy,an in [('和平',114.9368,24.4462,26,0,'lm'),('龙川',115.2516,24.1039,26,0,'lm'),('河源',114.6921,23.7489,150,30,'lm'),('紫金',115.1795,23.6362,26,0,'lm'),('惠东',114.7184,22.9858,24,30,'lm'),('惠州',114.4090,23.0824,-10,120,'rm'),('博罗',114.2794,23.1702,0,-110,'mm')]:
    x,y=pt(lo,la);d.ellipse((x-9,y-9,x+9,y+9),fill=(255,255,255),outline=INK,width=4)
    halo(x+dx,y+dy,t,font(NR,46),INK,(250,247,240),an,al=.75)
halo(2500,1370,'江西',font(SR,50),SOFT,(252,250,245),al=0);halo(2420,1570,'广东',font(SR,50),SOFT,(252,250,245),al=0)
# legend
seq=sorted(Y['ends'],key=lambda k:Y['ends'][k])
for k in seq:
    x=Y['ends'][k];y=vert(x,Y['FY']+28,CN[k],font(SB,60),INK)
for k in seq:
    d.text((Y['ends'][k],Y['FY']+262),f"{round(100*Y['QV'][k]/Y['QT'])}%",font=font(NR,50),fill=INK,anchor='mt')
tot=sum(Y['QV'].values());print('rest',100-100*tot/Y['QT'],sum(round(100*v/Y['QT']) for v in Y['QV'].values()))
d.text((330,Y['FY']+372),f"各支流占博罗断面年均流量的比例，其余 {round(100-100*tot/Y['QT'])}% 来自未上色的小溪流。",font=font(NR,44),fill=SOFT)
# scale + notes
x0=2560;y0=5530;w=50000/60
d.line((x0,y0,x0+w,y0),fill=INK,width=5)
for i in (0,.5,1): d.line((x0+w*i,y0-16,x0+w*i,y0),fill=INK,width=5)
for i,t in ((0,'0'),(.5,'25'),(1,'50 公里')): d.text((x0+w*i,y0-30),t,font=font(NR,40),fill=INK,anchor='mb')
note=['流量：HydroRIVERS v1.0 多年平均天然流量（模型值，博罗断面 773 立方米/秒）。色带宽度按','各支流河口流量绘制，在支流内部随集水面积变化；干流线形经平滑，色带宽度不代表河宽。',
'地形与流域：SRTM GL1 30 米高程，自行计算流向与分水岭。博罗以上 2.55 万平方公里。','省界：阿里云 DataV，仅作示意。投影：UTM 50N，上北。']
for i,t in enumerate(note): d.text((x0,5590+i*62),t,font=font(NR,38),fill=SOFT)
print([d.textlength(t,font=font(NR,38))+x0 for t in note])
OUT_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','output','dongjiang_one_river_one_color')
im.save(OUT_+'_300dpi.png',dpi=(300,300))
im.save(OUT_+'.pdf',resolution=300,quality=93)
