"""读取 HydroRIVERS 二进制转存（河段属性、线形），并定义 90 m 计算格网。"""
import os
import numpy as np,struct,collections
from pyproj import Transformer
S=os.environ.get('DJ_WORK',os.path.join(os.getcwd(),'_work') if os.path.isdir('_work') else os.getcwd())+'/'
RES=90.;X0=140000.;Y1=2830000.;W=3300;H=3700
T=Transformer.from_crs(4326,32650,always_xy=True)
b=open(S+'data/hr.bin','rb').read(); n=struct.unpack('<I',b[8:12])[0]; o=12
def rd(t):
    global o
    a=np.frombuffer(b,t,n,o); o+=a.nbytes; return a
ID,ND,MR=[rd('<i4') for _ in range(3)]
LEN,DDN,UP,Q=[rd('<f4') for _ in range(4)]
g=open(S+'data/hrg.bin','rb').read(); _,n2,nv=struct.unpack('<III',g[4:16])
off=np.frombuffer(g,'<u4',n+1,16); xy=np.frombuffer(g,'<i4',nv*2,16+4*(n+1)).reshape(-1,2)/1e5
pos={int(v):i for i,v in enumerate(ID)}
ups=collections.defaultdict(list)
for i in range(n): ups[int(ND[i])].append(i)
def up_all(i):
    st=[i];r=[]
    while st:
        j=st.pop();r.append(j);st+=ups[int(ID[j])]
    return r
def px(lon,lat):
    x,y=T.transform(lon,lat);return (np.asarray(x)-X0)/RES,(Y1-np.asarray(y))/RES
def geom(i): 
    p=xy[off[i]:off[i+1]];return np.c_[px(p[:,0],p[:,1])]
OUT=pos[41070535]
