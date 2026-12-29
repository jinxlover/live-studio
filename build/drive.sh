#!/bin/bash
# drive.sh: runs a private engine on the dev copy and plays a visitor from a list of steps (docs/EXTRAS.md); the engine stops by itself
for f in ${APPDIR:-dev}/*.js; do node --input-type=module --check < "$f" || { echo "$f does not parse"; exit 1; }; done
export STUDIO_DRAFTS=${DRAFTS:-none} PORT=${PORT:-8799} STUDIO_APP="$(cygpath -w "$PWD/${APPDIR:-dev}")"
if ! curl -s -m 2 http://127.0.0.1:$PORT/hello >/dev/null; then (python "../${ENGINE:-server.py}" > "tests/dev-$PORT.log" 2>&1 &) ; for i in $(seq 40); do curl -s -m 1 http://127.0.0.1:$PORT/hello >/dev/null && break; sleep .25; done; sleep 1.5; fi
STUDIO_PORT=$PORT node drive.mjs "$@"
