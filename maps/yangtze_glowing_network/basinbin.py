"""读取 hydrorivers_v2 的 HRB1 格式（全流域河段）。"""
import gzip,json,struct,numpy as np
def rd(f):
    b=gzip.decompress(open(f,'rb').read());n=struct.unpack('<I',b[4:8])[0];m=json.loads(b[8:8+n]);o=8+n+(-n)%4
    A={}
    for k,t,c in m['arrays']:
        dt=np.dtype(t);pass
        A[k]=np.frombuffer(b,dt,c,o);o+=A[k].nbytes+(-A[k].nbytes)%4
    print(f,m['arrays'],o,len(b));return m,A
