W="$(pwd -W)"; (PORT=8859 STUDIO_APP="$W/swapapp" python ../demo/demo.py --quiet </dev/null > tests/demo-8859.log 2>&1 &); sleep 4
(sleep 13; python - <<'P'
import os,shutil,filecmp
t=[]
for r,_,f in os.walk('dev'):
    for n in f:
        p=os.path.join(r,n); q=os.path.join('swapapp',os.path.relpath(p,'dev'))
        if not os.path.isfile(q) or not filecmp.cmp(p,q,False): shutil.copyfile(p,q+'.new'); t.append(q)
for q in t: os.replace(q+'.new',q)
print(len(t),'files swapped in')
P
) &
PRE=tests/gpu.js STUDIO_PORT=8859 W=1920 H=1080 LIMIT=60 node drive.mjs tests/swaploft.json | cut -c1-500; wait
