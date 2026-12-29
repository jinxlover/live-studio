#!/bin/bash
# look.sh: runs a private engine on the dev copy, takes pictures, closes it again
export STUDIO_DRAFTS=${DRAFTS:-none} PORT=${PORT:-8799} STUDIO_APP="$(cygpath -w "$PWD/${APPDIR:-dev}")"
if ! curl -s -m 2 http://127.0.0.1:$PORT/hello >/dev/null; then (python "../${ENGINE:-server.py}" > "tests/dev-$PORT.log" 2>&1 &) ; for i in $(seq 40); do curl -s -m 1 http://127.0.0.1:$PORT/hello >/dev/null && break; sleep .25; done; sleep 1.5; fi
STUDIO_PORT=$PORT LIMIT=${LIMIT:-70} node shot.mjs "$@"
