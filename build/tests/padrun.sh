#!/bin/bash
# tests/padrun.sh <port> <test.json> [demo options]: a demo hall and a pretend controller, inside one turn of the graphics card
P=$1; T=$2; shift 2; W="$(pwd -W)"; N=${NODRAW:+_nodraw}; (STUDIO_SERVER="${STUDIO_SERVER:-server.py}" PORT=$P STUDIO_APP="$W/dev" python ../demo/demo.py --quiet "$@" </dev/null > tests/demo-$P.log 2>&1 &); sleep 4; PRE=tests/dualsense$N.js STUDIO_PORT=$P W=1600 H=900 LIMIT=${LIMIT:-60} node drive.mjs "$T" | cut -c1-400
