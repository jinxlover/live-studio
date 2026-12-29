"""Takes the speckle out of baked light and keeps the shadows. Processor only, about a minute:   python clean_light.py out_hq out_clean

Bake speckle is about a tenth of a stop, a shadow edge a third of a stop and more, so each point is averaged only with neighbours that are nearly as bright.
Lone dots on an even surface go first. The model and layout.json are copied along, so the second folder is ready to use. Add "fine" for a 300-sample bake."""
import os, re, shutil, sys
from multiprocessing import Pool
import numpy as np

def rd(p):
    d=open(p,'rb').read(); i=d.index(b'\n\n')+2; j=d.index(b'\n',i); h,w=[int(x) for x in re.findall(rb'\d+',d[i:j])]; b=np.frombuffer(d,np.uint8,offset=j+1); raw=b.tobytes(); o=np.empty((h,4,w),np.uint8); p=0
    if not(raw[0]==2 and raw[1]==2): o=b[:h*w*4].reshape(h,w,4).transpose(0,2,1)
    else:
        for y in range(h):
            p+=4
            for c in range(4):
                x=0; row=o[y,c]
                while x<w:
                    n=raw[p]; p+=1
                    if n>128: n-=128; row[x:x+n]=raw[p]; p+=1
                    else: row[x:x+n]=b[p:p+n]; p+=n
                    x+=n
    o=o.astype(np.float32); return (o[:,:3]*np.exp2(o[:,3:]-136)).transpose(0,2,1)
def smooth(m, R=3, s=1.9, r=.16, passes=2):
    out = m
    for _ in range(passes):
        L = np.log2(out.mean(2) + 4e-3); G = np.log2(sum(np.pad(out.mean(2) + 4e-3, 1, 'edge')[1+dy:1+dy+L.shape[0], 1+dx:1+dx+L.shape[1]] for dy in (-1,0,1) for dx in (-1,0,1)) / 9); G = np.where(np.abs(G - L) < .3, G, L)      # the guide: a little blurred, so one speckle can't defend itself
        num = np.zeros_like(m); den = np.zeros(L.shape, 'f'); P = np.pad(out, ((R,R),(R,R),(0,0)), 'edge'); Q = np.pad(G, R, 'edge'); h, w = L.shape
        for dy in range(-R, R+1):
            for dx in range(-R, R+1):
                q = Q[R+dy:R+dy+h, R+dx:R+dx+w]; k = np.exp(-(dx*dx+dy*dy)/(2*s*s) - ((q-G)/r)**2/2).astype('f'); num += P[R+dy:R+dy+h, R+dx:R+dx+w]*k[..., None]; den += k
        out = num/den[..., None]
    return out
def lone(m, t=.16):      # a dot with almost nothing like it around it on an even surface becomes the middle value of its surroundings; an edge or a thin shadow has company and stays
    for R, few in ((1, 2), (2, 6), (2, 6)):
        L = np.log2(m.mean(2) + 4e-3); Q = np.pad(L, R, 'edge'); P = np.pad(m, ((R,R),(R,R),(0,0)), 'edge'); h, w = L.shape; off = [(y, x) for y in range(-R, R+1) for x in range(-R, R+1) if y or x]; n = np.zeros((h, w), 'i4')
        for y, x in off: n += np.abs(Q[R+y:R+y+h, R+x:R+x+w] - L) < t
        ys, xs = np.nonzero(n <= few); near = np.stack([Q[R+ys+y, R+xs+x] for y, x in off]); cols = np.stack([P[R+ys+y, R+xs+x] for y, x in off]); o = np.argsort(near, 0); k = len(off); I = np.arange(len(ys)); even = near[o[int(k*.8)], I] - near[o[int(k*.2)], I] < .3; mid = o[k//2]; m = m.copy(); m[ys[even], xs[even]] = cols[mid, I][even]
    return m
def wr(p, m):
    h, w, _ = m.shape; v = m.max(2); e = np.where(v > 1e-9, np.floor(np.log2(np.maximum(v, 1e-9))) + 1, -128); s = np.where(v > 1e-9, np.exp2(8 - np.maximum(e, -60)), 0); a = np.zeros((h, w, 4), np.uint8); a[..., :3] = np.clip(np.floor(m*s[..., None] + .0), 0, 255); a[..., 3] = np.where(v > 1e-9, e + 128, 0); f = bytearray(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % (h, w))
    for y in range(h):
        f += bytes((2, 2, w >> 8, w & 255))
        for c in range(4):
            row = a[y, :, c]; cut = np.flatnonzero(np.diff(row)) + 1; st = np.concatenate(([0], cut)); ln = np.diff(np.concatenate((st, [w]))); big = np.flatnonzero(ln >= 4); raw = row.tobytes(); at = 0
            def lit(x0, x1):
                nonlocal f
                while x0 < x1: n = min(128, x1 - x0); f.append(n); f += raw[x0:x0+n]; x0 += n
            for b in big:
                x0, n = int(st[b]), int(ln[b]); lit(at, x0); at = x0 + n
                while n > 0: k = min(127, n); f.append(128 + k); f.append(raw[x0]); n -= k
            lit(at, w)
    open(p, 'wb').write(f)
def one(job):
    a, b, fine = job; m = rd(a); c = lone(smooth(lone(m), r=.11 if fine else .14, passes=1 if fine else 2)); wr(b, c); z = rd(b); d = np.abs(np.log2(z.mean(2) + 4e-3) - np.log2(m.mean(2) + 4e-3))
    return f"{os.path.basename(a)}: brightness kept {z.mean() / m.mean():.3f}, changed by more than half a stop: {(d > .5).mean() * 100:.2f}% of the points"
if __name__ == "__main__":
    src, dst = sys.argv[1:3]; assert os.path.abspath(src) != os.path.abspath(dst), "clean into another folder, so the bake itself is kept"; os.makedirs(dst, exist_ok=True)
    for f in ("hall.glb", "layout.json"):
        if os.path.exists(os.path.join(src, f)): shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
    jobs = [(os.path.join(src, f), os.path.join(dst, f), "fine" in sys.argv[3:]) for f in sorted(os.listdir(src)) if f.startswith("light_") and f.endswith(".hdr")]
    with Pool(4) as p:
        for line in p.imap_unordered(one, jobs): print(line)
