W="$(pwd -W)"; (PORT=8860 STUDIO_APP="$W/dev" python ../demo/demo.py --quiet </dev/null > tests/demo-8860.log 2>&1 &); sleep 4
PRE=tests/gpu.js STUDIO_PORT=8860 W=1920 H=1080 LIMIT=60 node drive.mjs tests/leak.json | cut -c1-2500
