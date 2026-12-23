"""加标题和标注，导出。"""
import os,sys,shutil
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("MAP_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK);os.makedirs("out",exist_ok=True)
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pyproj import Transformer
C=np.load('hs_cam.npz');h=C['h'];n=h.shape[0];cam,fw,rt,up=C['cam'],C['fw'],C['rt'],C['up'];foc=float(C['foc']);PY=float(C['PY'])
im=Image.open('hs_art.png').convert('RGB');CW,CH=im.size;d=ImageDraw.Draw(im,'RGBA')
T=Transformer.from_crs(4326,32650,always_xy=True);cx,cy=T.transform(118.13,30.215)
def P(lo,la,snap=6):
    x,y=T.transform(lo,la);c=(x-cx+22000)/25;r=(cy+22000-y)/25;i,j=int(r),int(c)
    if snap: w=h[i-snap:i+snap+1,j-snap:j+snap+1];q=np.unravel_index(w.argmax(),w.shape);i,j=i-snap+q[0],j-snap+q[1]
    p=np.array([j,i,h[i,j]])-cam;z=p@fw;return CW/2+foc*(p@rt)/z,PY-foc*(p@up)/z
F='/usr/share/fonts/opentype/noto/';fo=lambda k,s:ImageFont.truetype(F+k,s,index=2);IK=(40,40,42);SF=(105,102,98)
d.text((360,300),'黄山',font=fo('NotoSerifCJK-Bold.ttc',430),fill=IK)
for i,t in enumerate(['从南往北看，44 公里见方的一块山。','左后方的水面是太平湖。']): d.text((380,860+i*92),t,font=fo('NotoSerifCJK-Regular.ttc',62),fill=IK)
for t,lo,la,X,Y in [('光明顶',118.1635,30.1347,3065,2420),('莲花峰  1864 米',118.1652,30.1275,2360,2560),('天都峰',118.174,30.1211,3720,2580)]:
    x,y=P(lo,la);print(t,x,y);d.line((x,y-6,X,Y+8),fill=IK,width=5);d.ellipse((x-11,y-17,x+11,y+5),fill=(255,255,255),outline=IK,width=5)
    d.text((X,Y),t,font=fo('NotoSansCJK-Medium.ttc',68),fill=IK,anchor='mb',stroke_width=10,stroke_fill=(236,234,222,210))
d.text((2500,1855),'太平湖',font=fo('NotoSerifCJK-Bold.ttc',62),fill=(255,255,255),anchor='mm')
for i,t in enumerate(['高程：SRTM GL1 30 米，垂直方向放大 1.8 倍。颜色按海拔上色，不是真实地表颜色。','透视图，各处比例尺不同。山峰位置按高程图判读，莲花峰高度取公开资料值。']): d.text((360,CH-260+i*66),t,font=fo('NotoSansCJK-Regular.ttc',44),fill=SF)
im.save('out/huangshan.png',dpi=(300,300));im.resize((1500,1125),Image.LANCZOS).save('p2.png')

im=Image.open('out/huangshan.png').convert('RGB')
shutil.copy('out/huangshan.png',os.path.join(HERE,'output','huangshan_3d_relief_300dpi.png'));im.save(os.path.join(HERE,'output','huangshan_3d_relief.pdf'),resolution=300,quality=93)
