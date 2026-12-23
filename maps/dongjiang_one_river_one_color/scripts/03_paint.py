"""水彩底图和色带。输出 art.png、lay.pkl"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
WORK=os.environ.get("DJ_WORK",os.path.join(os.getcwd(),"_work"));os.chdir(WORK)
import numpy as np,cv2,pickle,sys
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from hydrorivers import pos,Q,OUT
CW,CH=4800,6400;OX,OY=355,-180;W0=3300
B=np.load('base.npz');P=pickle.load(open('base.pkl','rb'));acc=P['acc'];names=P['names']
rng=np.random.default_rng(7)
def hexc(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],'f4')/255
COL=dict(gongzhuang='#0F8F8A',xinfeng='#1D64A6',li='#4C9A2E',beiling='#E07F12',xunwu='#C21F46',qiuxiang='#A3961F',xizhi='#66389C',danshui='#DE6C98')
q=lambda i:float(Q[pos[i]])
QV=dict(gongzhuang=q(41061972),xinfeng=q(41040772),li=q(41014203),beiling=q(41003789),xunwu=q(41004242),qiuxiang=q(41058110),danshui=q(41078247))
QV['xizhi']=q(41074584)-QV['danshui'];QT=q(41070535)
print({k:(round(v,1),round(100*v/QT)) for k,v in QV.items()},QT,sum(QV.values())/QT)
def noise(s,seed,oct=4,ani=(1,1)):
    r=np.random.default_rng(seed);o=np.zeros((CH,CW),'f4');a=1;t=0
    for _ in range(oct):
        n=r.standard_normal((int(CH/s*ani[0])+3,int(CW/s*ani[1])+3)).astype('f4')
        o+=a*cv2.resize(n,(CW,CH),interpolation=cv2.INTER_CUBIC);t+=a*a;a*=.55;s=max(s/2,1)
    return (o/np.sqrt(t)).astype('f4')
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
M=np.float32([[1,0,OX],[0,1,OY]])
wr=lambda a,f=cv2.INTER_LINEAR:cv2.warpAffine(a,M,(CW,CH),flags=f)
dem=wr(B['dem']);wat=np.clip(wr(B['wat']),0,1)
Lc=cv2.warpAffine(cv2.resize(B['L'],None,fx=1.5,fy=1.5,interpolation=cv2.INTER_NEAREST),M,(CW,CH),flags=cv2.INTER_NEAREST)
# relief
gy,gx=np.gradient(g(dem,1.0),60.);zf=2.6
hs=(1+zf*(gx*.65+gy*.65))/np.sqrt(1+(zf*gx)**2+(zf*gy)**2);hs=hs-np.median(hs[Lc>0])
rel=np.clip((dem-g(dem,28))/170,-1,1)
paper_n=noise(5,1,2);fib=noise(3,2,1)
paper=np.stack([np.full((CH,CW),c,'f4') for c in (.988,.982,.962)],-1)*(1+.0045*paper_n+.003*noise(700,3,2))[...,None]
img=paper.copy()
blo=noise(520,11,4);mid=noise(130,12,4);warpx,warpy=noise(46,13,4)*13,noise(46,14,4)*13
yy,xx=np.mgrid[0:CH,0:CW].astype('f4')
def pigment(img,col,D): # Beer–Lambert glazing
    k=-np.log(np.clip(col,.03,.97));return img*np.exp(-k*D[...,None])
order=[('neutral',99)]+[(n,i+1) for i,n in enumerate(names)]
allm=(Lc>0).astype('f4')
outer=g(allm,46)
for nm,i in order:
    m=(Lc==i).astype('f4')
    core=g(m,2.2)
    soft=cv2.remap(g(m,17),(xx+warpx*1.6).astype('f4'),(yy+warpy*1.6).astype('f4'),cv2.INTER_LINEAR)
    # bleed only over the outer divide, in patches
    bleed=np.clip(soft*1.25,0,1)*np.clip(.55+.75*mid,0,1)*(1-allm)
    fade=np.clip((outer-.5)*2.6+.42*mid*(1-np.clip((outer-.5)*2,0,1))+.12,0,1)
    a=core*np.clip(.35+soft*1.0,0,1)*(.22+.78*fade)
    edge=np.clip(core*(1-g(m,11))*2,0,1)
    D=.50+.24*blo+.13*mid-.47*hs-.26*rel+.13*edge+.035*paper_n+.03*fib
    D=np.clip(D,.05,1.7)*a+bleed*.34
    D*=1-.72*np.clip(wat*1.0,0,1)
    if nm=='neutral': c=hexc('#B9A98C');D*=.42
    else: c=hexc(COL[nm])
    if nm in('xinfeng','xizhi','gongzhuang'): D*=.86
    img=pigment(img,c,D)
    # streams
    S=np.zeros((CH,CW),'f4')
    for lb,A,p in sorted(P['segs'],key=lambda s:s[1]):
        if lb!=i: continue
        p=np.asarray(p);X=np.c_[(p%W0+.5)*1.5+OX,(p//W0+.5)*1.5+OY]
        s=min(1.6,len(X)/8)
        if len(X)>4:
            e0,e1=X[0].copy(),X[-1].copy();X=gaussian_filter1d(X,s,axis=0,mode='nearest');X[0],X[-1]=e0,e1
        am=max(A,5);t=1+int(round(np.clip((am/60)**.5*1.5,0,5)))
        v=float(np.clip(.28+.16*np.log10(am/5),.28,.72))
        lay=(X*16).round().astype('i4')
        cv2.polylines(S,[lay],False,v,t,cv2.LINE_AA,4)
    S=g(S,.7)*.8+g(S,3)*.35
    S*=1-.8*wat
    img=pigment(img,c*(.8 if nm!='neutral' else .75),S*(1.35 if nm!='neutral' else .6))
# ---------------- ribbons
K=.37
wd={k:v*K for k,v in QV.items()}
def toC(p): p=np.asarray(p);return np.c_[(p%W0+.5)*1.5+OX,(p//W0+.5)*1.5+OY]
def resample(X,st=3.):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];keep=np.r_[True,np.diff(s)>1e-6];X,s=X[keep],s[keep]
    t=np.arange(0,s[-1],st);return np.c_[np.interp(t,s,X[:,0]),np.interp(t,s,X[:,1])]
def smooth(X,sig): 
    e0,e1=X[0].copy(),X[-1].copy();pad=int(4*sig)
    Y=np.r_[2*e0-X[1:pad+1][::-1] if len(X)>pad else np.repeat(e0[None],pad,0),X,2*e1-X[-pad-1:-1][::-1] if len(X)>pad else np.repeat(e1[None],pad,0)]
    n=(len(Y)-len(X))//2
    return gaussian_filter1d(Y,sig,axis=0)[n:n+len(X)]
main=resample(toC(P['stems']['main']))
i_x=np.argmin(np.hypot(*(main-toC([P['mouth']['xunwu']])[0]).T))
band=main[i_x-60:]
o=band[-1]
FX,FY=870.,5480.   # fan centre, end
from scipy.interpolate import CubicSpline
ctl=np.array([o,[1440,4322],[1180,4390],[975,4520],[885,4690],[870,4850]],'f8')
u=np.r_[0,np.cumsum(np.hypot(*np.diff(ctl,axis=0).T))]
ext=CubicSpline(u,ctl)(np.arange(3,u[-1],3))
C=resample(smooth(resample(np.r_[band,ext]),40)); C=resample(smooth(C,20))
T=np.gradient(C,axis=0);T/=np.hypot(*T.T)[:,None];T=gaussian_filter1d(T,10,axis=0);T/=np.hypot(*T.T)[:,None]
Nn=np.c_[-T[:,1],T[:,0]]   # image coords (y down): this points to the RIGHT bank facing downstream
near=lambda p:int(np.argmin(np.hypot(*(C-p).T)))
join={k:near(toC([P['mouth'][k]])[0]) for k in names if k not in('xunwu','danshui')};join['danshui']=join['xizhi'];join['xunwu']=0
print('join',join,len(C))
seq=['danshui','xizhi','qiuxiang','xunwu','beiling','li','xinfeng','gongzhuang'] # left bank → right bank
s=np.arange(len(C));sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
wi={k:(wd[k]*sm((s-join[k]+15)/50.) if k!='xunwu' else np.full(len(C),wd[k])) for k in seq}
tot=sum(wi.values());cum=-tot/2;offs={}
for k in seq: offs[k]=cum+wi[k]/2;cum=cum+wi[k]
sp=150;ends={k:FX+(3.5-i)*sp for i,k in enumerate(seq)}
paths={}
for k in seq:
    body=C+Nn*offs[k][:,None]
    j=join[k]
    # fan tail
    p0=body[-1];t=np.linspace(0,1,240)[1:];x=p0[0]+(ends[k]-p0[0])*(np.clip(t/.86,0,1)**2*(3-2*np.clip(t/.86,0,1)));y=p0[1]+(FY-p0[1])*t
    tail=np.c_[x,y]
    st=toC(P['stems'][k]);st=smooth(resample(st),7);a=acc[P['stems'][k]]
    af=np.interp(np.linspace(0,1,len(st)),np.linspace(0,1,len(a)),a)/a[-1]
    if k=='danshui':   # follow the xizhi stem down to the band first
        xs=smooth(resample(toC(P['stems']['xizhi'])),7);jj=int(np.argmin(np.hypot(*(xs-st[-1]).T)))
        t2=np.gradient(xs,axis=0);t2/=np.hypot(*t2.T)[:,None];n2=np.c_[-t2[:,1],t2[:,0]]
        st=np.r_[st[:-12],(xs-n2*(wd['xizhi']/2))[jj+12:]];af=np.r_[af[:-12],np.ones(len(xs)-jj-12)]
    if k=='xizhi':
        jj=int(np.argmin(np.hypot(*(st-toC([P['mouth']['danshui']])[0]).T)))
        t2=np.gradient(st,axis=0);t2/=np.hypot(*t2.T)[:,None];n2=np.c_[-t2[:,1],t2[:,0]]
        st=st+n2*(wd['danshui']/2*sm((np.arange(len(st))-jj)/30.))[:,None]
        af=np.clip(af/af[max(jj-3,0)],0,1)
    if k=='xunwu':
        cut=int(np.argmin(np.hypot(*(st-C[60]).T)));st=st[:cut-8];af=af[:cut-8];b0=68
    else:
        dd=np.array([np.hypot(*(C-p).T).min() for p in st]);lim_=np.array([tot[np.argmin(np.hypot(*(C-p).T))] for p in st])/2+wd[k]/2+16
        hit=np.where(dd<lim_)[0];hit=hit[hit>len(st)*.5];c_=max(min(hit[0] if len(hit) else len(st)-14,len(st)-14),20)
        near_=int(np.argmin(np.hypot(*(C-st[c_]).T)));st=st[:c_];af=af[:c_];b0=max(near_,j-10)+44
    X=np.r_[st,body[b0:],tail];w=np.r_[wd[k]*np.clip(af,.03,1)**.6,np.full(len(X)-len(st),wd[k])]
    X=smooth(resample(X),1) if False else X
    sseg=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];keep=np.r_[True,np.diff(sseg)>1e-6];X,w,sseg=X[keep],w[keep],sseg[keep]
    tt=np.arange(0,sseg[-1],3.);w=np.interp(tt,sseg,w);X=np.c_[np.interp(tt,sseg,X[:,0]),np.interp(tt,sseg,X[:,1])]
    # local smoothing around the merge only
    XS=smooth(X,13);f=np.exp(-((np.arange(len(X))-len(st))/45.)**2)[:,None];X=X*(1-f)+XS*f;e=len(X)-int(np.hypot(*np.diff(tail,axis=0).T).sum()/3);f2=np.exp(-((np.arange(len(X))-e)/60.)**2)[:,None];X=X*(1-f2)+smooth(X,22)*f2
    w=np.maximum(gaussian_filter1d(w,12),2.2)
    paths[k]=(X,w)
def ribbon(img,k):
    X,w=paths[k];t=np.gradient(X,axis=0);t/=np.maximum(np.hypot(*t.T),1e-6)[:,None];t=gaussian_filter1d(t,3,axis=0);nn=np.c_[-t[:,1],t[:,0]]
    x0=max(int(X[:,0].min())-60,0);x1=min(int(X[:,0].max())+60,CW);y0=max(int(X[:,1].min())-60,0);y1=min(int(X[:,1].max())+60,CH)
    R=(slice(y0,y1),slice(x0,x1));m=np.zeros((y1-y0,x1-x0),'f4');r=np.random.default_rng(names.index(k)+50)
    hw=(w/2+.4)*(1+.035*gaussian_filter1d(r.standard_normal(len(w)),9)*3)
    for i in range(len(X)-1):
        q4=np.array([X[i]+nn[i]*hw[i],X[i+1]+nn[i+1]*hw[i+1],X[i+1]-nn[i+1]*hw[i+1],X[i]-nn[i]*hw[i]])-[x0,y0]
        cv2.fillConvexPoly(m,(q4*16).round().astype('i4'),1.,cv2.LINE_AA,4)
    m=g(m,.8);pn=paper_n[R]
    st2=gaussian_filter1d(r.standard_normal(CW),3.2);st2=(st2/st2.std()).astype('f4')[None,x0:x1]
    Y=yy[R];lim=FY-60+26*st2+8*pn
    m=(m*np.where((Y>FY-150)&(np.abs(xx[R]-ends[k])<60),np.clip((lim-Y)/40,0,1),1)).astype('f4')
    inner=g(m,max(2.,float(wd[k])*.16));edge=np.clip(m-inner,0,1)*m
    D=(1.12+.13*mid[R]+.10*blo[R]+.55*edge+.07*pn+.05*fib[R]).astype('f4')
    kk=-np.log(np.clip(hexc(COL[k]),.03,.97))
    lay=paper[R]*np.exp(-kk*D[...,None]);a=np.clip(m*1.05,0,1)[...,None]
    halo=np.clip(g(m,5)-m,0,1)[...,None]*.25
    img[R]=(img[R]*(1-halo)+paper[R]*halo)*(1-a)+lay*a
    return img
del hs,rel,dem,gx,gy,wat
for k in ['xunwu','beiling','li','xinfeng','qiuxiang','gongzhuang','xizhi','danshui']: img=ribbon(img,k)
cv2.imwrite('art.png',(np.clip(img,0,1)[...,::-1]*255).round().astype('u1'))
pickle.dump(dict(ends=ends,FY=FY,QV=QV,QT=QT,paths=paths,OX=OX,OY=OY,COL=COL),open('lay.pkl','wb'))
cv2.imwrite('prev.png',cv2.resize((np.clip(img,0,1)[...,::-1]*255).astype('u1'),None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA))
