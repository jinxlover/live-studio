# every hollow piece, looked at from above and from the side: needs cache/ (./run.sh make). Usage: python holes.py
# a sight line from above or from the side that first meets the BACK of a face looks through a hole into something hollow
import numpy as np, glob, os, sys
rng=np.random.default_rng(3); bad=[]
for p in sorted(glob.glob('cache/*.npz')):
    z=np.load(p,allow_pickle=True)
    if 'pt' not in z.files or 'pv' not in z.files: continue
    v=np.concatenate([z[k+'v']*1000 for k in 'pmg' if k+'v' in z.files]); t=np.concatenate([z[k+'v'][z[k+'t'][:, :3]]*1000 for k in 'pmg' if k+'t' in z.files and len(z[k+'t'])]); a,e1,e2=t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0]; n=np.cross(e1,e2); lo,hi=v.min(0),v.max(0); c=(lo+hi)/2; r=np.linalg.norm(hi-lo); back=tot=0
    for k in range(700):
        el=np.radians(rng.uniform(20,75)); az=rng.uniform(0,2*np.pi); d=-np.array((np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el))); o=rng.uniform(lo,hi)-d*r*1.5
        q=np.cross(d,e2); det=(e1*q).sum(1); ok=abs(det)>1e-12; f=np.where(ok,1/np.where(ok,det,1),0); s=o-a; u=f*(s*q).sum(1); w=np.cross(s,e1); vv=f*(w@d); T=f*(e2*w).sum(1); h=ok&(u>=0)&(vv>=0)&(u+vv<=1)&(T>0)
        if h.any():
            i=np.where(h)[0][T[h].argmin()]; tot+=1; back+=(n[i]@d)>1e-9
    if back/max(tot,1)>.004: bad.append((round(100*back/tot,1),os.path.basename(p)[:-4],back,tot))
print(len(bad),'to look at:'); [print(*b) for b in sorted(bad,reverse=True)]
