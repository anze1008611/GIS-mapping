"""光影（阴影、天光遮蔽）和透视渲染，numba 实现。"""
import os,sys,shutil
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
WORK=os.environ.get("MAP_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK);os.makedirs("out",exist_ok=True)
import numpy as np,numba as nb,cv2
from scipy.ndimage import gaussian_filter
D=np.load('hs.npz');z=D['z'].astype('f4');wt=np.clip(D['wt'],0,1);n=z.shape[0];cs=25.;VE=1.8
z=gaussian_filter(z,.6);h=(z-60)*VE/cs   # in cell units
BASE=-(260*VE/cs)
@nb.njit(parallel=True,fastmath=True)
def shadow(h,sx,sy,sz):
    n=h.shape[0];o=np.ones((n,n),np.float32);mx=h.max()
    for r in nb.prange(n):
        for c in range(n):
            x=float(c);y=float(r);t=h[r,c]+.05;m=1.;d=0.
            while True:
                x+=sx;y+=sy;t+=sz;d+=1
                if t>mx or x<0 or y<0 or x>n-2 or y>n-2: break
                i=int(y);j=int(x);fy=y-i;fx=x-j
                q=(h[i,j]*(1-fx)+h[i,j+1]*fx)*(1-fy)+(h[i+1,j]*(1-fx)+h[i+1,j+1]*fx)*fy
                s=(t-q)/(d*.035)+.5
                if s<m:
                    m=s
                    if m<=0: m=0.;break
            o[r,c]=m
    return o
@nb.njit(parallel=True,fastmath=True)
def sky(h):
    n=h.shape[0];o=np.zeros((n,n),np.float32);K=16
    for r in nb.prange(n):
        for c in range(n):
            a=0.
            for k in range(K):
                dx=np.cos(2*np.pi*k/K);dy=np.sin(2*np.pi*k/K);m=0.;d=1.
                while d<130:
                    i=int(r+dy*d);j=int(c+dx*d)
                    if i<0 or j<0 or i>=n or j>=n: break
                    s=(h[i,j]-h[r,c])/d
                    if s>m:m=s
                    d*=1.25
                a+=1-m/np.sqrt(1+m*m)
            o[r,c]=a/K
    return o
az=np.deg2rad(305);al=np.deg2rad(33)   # light from NW-ish left
L=np.array([np.sin(az)*np.cos(al),-np.cos(az)*np.cos(al),np.sin(al)])
s=np.hypot(L[0],L[1]);sh=shadow(h,L[0]/s,L[1]/s,L[2]/s);ao=sky(h)
gy,gx=np.gradient(h);nl=np.sqrt(1+gx**2+gy**2);lam=np.clip((-gx*L[0]-gy*L[1]+L[2])/nl,0,1)
hexc=lambda q:np.array([int(q[i:i+2],16) for i in(1,3,5)],'f4')/255
st=[(80,'#5C6F55'),(250,'#7F8C66'),(450,'#ABA97F'),(750,'#CDB88C'),(1050,'#D6AE84'),(1350,'#C99A86'),(1600,'#E3D3CB'),(1830,'#FFFDFA')]
lin=lambda c:c**2.2
alb=np.stack([np.interp(z,[a for a,_ in st],[lin(hexc(c))[k] for _,c in st]) for k in range(3)],-1).astype('f4')
slope=np.sqrt(gx**2+gy**2)/VE
alb*=(1-.18*np.clip(slope-.45,0,.6)/.6)[...,None]
alb=alb*(1-wt[...,None])+lin(hexc('#2F6675'))*wt[...,None]
sun=np.array([1.0,.93,.80],'f4')*3.0;amb=np.array([.62,.74,.95],'f4')*.85
col=(alb*(lam[...,None]*sh[...,None]*sun+(ao**1.5)[...,None]*amb)).astype('f4')
CW,CH=6000,4500;SS=1
# camera: from the south, looking north, perspective
tgt=np.array([n/2,n*.53,8.]);ele=np.deg2rad(31);yaw=np.deg2rad(20);dist=n*2.9
cam=tgt+dist*np.array([np.sin(yaw)*np.cos(ele),np.cos(yaw)*np.cos(ele),np.sin(ele)])
fw=(tgt-cam)/np.linalg.norm(tgt-cam);rt=np.cross(fw,[0,0,1.]);rt/=np.linalg.norm(rt)
# image x right: grid has y down so handedness flips
rt=-rt;up=np.cross(rt,fw);up=up if up[2]>0 else -up
foc=CW*2.0;PY=CH*.60
@nb.njit(parallel=True,fastmath=True)
def render(h,col,cam,fw,rt,up,foc,PY,CW,CH,BASE):
    n=h.shape[0];out=np.zeros((CH,CW,3),np.float32);al=np.zeros((CH,CW),np.float32);mx=h.max()
    for v in nb.prange(CH):
        for u in range(CW):
            acc0=0.;acc1=0.;acc2=0.;hit=0.
            for sm in range(4):
                uu=u+(.25 if sm%2 else .75);vv=v+(.25 if sm<2 else .75)
                a=(uu-CW/2)/foc;b=(PY-vv)/foc
                dx=fw[0]+a*rt[0]+b*up[0];dy=fw[1]+a*rt[1]+b*up[1];dz=fw[2]+a*rt[2]+b*up[2]
                t0=0.;t1=1e9
                for (o,d,lo,hi) in ((cam[0],dx,0.,n-1.001),(cam[1],dy,0.,n-1.001),(cam[2],dz,BASE,mx)):
                    p=(lo-o)/d;q=(hi-o)/d
                    if p>q:p,q=q,p
                    if p>t0:t0=p
                    if q<t1:t1=q
                if t1<=t0: continue
                t=t0;st_=.55;first=True;pt=t0
                while t<=t1:
                    x=cam[0]+t*dx;y=cam[1]+t*dy;w=cam[2]+t*dz
                    x=min(max(x,0.),n-1.001);y=min(max(y,0.),n-1.001)
                    i=int(y);j=int(x);fy=y-i;fx=x-j
                    q=(h[i,j]*(1-fx)+h[i,j+1]*fx)*(1-fy)+(h[i+1,j]*(1-fx)+h[i+1,j+1]*fx)*fy
                    if w<=q:
                        hit+=1
                        if first:
                            # cut face
                            dep=q-w;k=.92 if x>1.5 and x<n-3 else .60
                            b_=.5+.5*np.sin((w+ .25*q)*1.15);g_=k*(.80+.07*b_)*(1-.35*min(1.,dep/70.))
                            if dep<1.2: g_*=.62
                            acc0+=.52*g_;acc1+=.43*g_;acc2+=.35*g_
                        else:
                            lo=pt;hi=t
                            for _ in range(5):
                                m=.5*(lo+hi);x=cam[0]+m*dx;y=cam[1]+m*dy;w=cam[2]+m*dz;i=int(y);j=int(x);fy=y-i;fx=x-j
                                q=(h[i,j]*(1-fx)+h[i,j+1]*fx)*(1-fy)+(h[i+1,j]*(1-fx)+h[i+1,j+1]*fx)*fy
                                if w<=q:hi=m
                                else:lo=m
                            for c in range(3):
                                val=(col[i,j,c]*(1-fx)+col[i,j+1,c]*fx)*(1-fy)+(col[i+1,j,c]*(1-fx)+col[i+1,j+1,c]*fx)*fy
                                if c==0:acc0+=val
                                elif c==1:acc1+=val
                                else:acc2+=val
                        break
                    first=False;pt=t
                    t+=max(st_,(w-q)*.35)
            if hit>0:
                out[v,u,0]=acc0/hit;out[v,u,1]=acc1/hit;out[v,u,2]=acc2/hit;al[v,u]=hit/4
    return out,al
im,A=render(h.astype('f8'),col,cam,fw,rt,up,float(foc),PY,CW,CH,BASE)
im=im*.80;im=(im*(2.51*im+.03))/(im*(2.43*im+.59)+.14);im=np.clip(im,0,1)**(1/2.2)
yy,xx=np.mgrid[0:CH,0:CW].astype('f4')
bg=hexc('#ECE7DE')*(1-.13*np.clip(((xx/CW-.45)**2+(yy/CH-.45)**2)*1.6,0,1))[...,None]
def proj(p):
    d=np.asarray(p,float)-cam;q=d@fw;return CW/2+foc*(d@rt)/q,PY-foc*(d@up)/q
m=np.zeros((CH//4,CW//4),'f4');off=130
cv2.fillConvexPoly(m,np.array([np.array(proj(p))/4 for p in((off,30,BASE),(n+off,30,BASE),(n+off,n+60,BASE),(off,n+60,BASE))]).round().astype('i4'),1.)
sm=.38*cv2.GaussianBlur(m,(0,0),45)+.2*cv2.GaussianBlur(m,(0,0),12)
bg=bg*(1-cv2.resize(sm,(CW,CH))[...,None]*np.array([.95,1,1.02],'f4'))
o=bg*(1-A[...,None])+im*A[...,None]+np.random.default_rng(2).normal(0,.005,(CH,CW,1)).astype('f4')
cv2.imwrite('hs_art.png',(np.clip(o,0,1)[...,::-1]*255).round().astype('u1'))
np.savez('hs_cam.npz',cam=cam,fw=fw,rt=rt,up=up,foc=foc,PY=PY,h=h)
cv2.imwrite('p2.png',cv2.resize((np.clip(o,0,1)[...,::-1]*255).astype('u1'),(1500,1125),interpolation=cv2.INTER_AREA))
