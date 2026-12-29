#!/bin/bash
# tests/run_sum.sh <port> <steps> <pre> [demo options]: a sample hall on the dev copy, one visitor, pictures in shots/
for f in dev/*.js; do node --input-type=module --check < $f || { echo "$f does not parse"; exit 1; }; done
P=$1; T=$2; R=$3; shift 3; W="$(pwd -W)"; (PORT=$P STUDIO_APP="$W/dev" python ../demo/demo.py --quiet "$@" </dev/null > tests/demo-$P.log 2>&1 &); sleep 4; PRE=$R STUDIO_PORT=$P W=1600 H=900 LIMIT=${LIMIT:-150} node drive.mjs $T | sed -u "s/^\(.\{1400\}\).*/\1/"
