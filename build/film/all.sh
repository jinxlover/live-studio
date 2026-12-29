# Films every shot from the sample hall: ./locked.sh bash film/all.sh [shots]      out_film/<shot>.mp4      FW, FH: its size
# Every shot starts a sample hall of its own, because one that waits three minutes without a window shuts itself down
D="$(pwd -W)"; mkdir -p out_film; P="$( { cd public/tabletop/campaigns 2>/dev/null || cd ../tabletop/campaigns; } && pwd -W)"; Q=$((8900 + RANDOM % 90 * 10))
for n in ${*:-a_meet b_bay e_office f_break g_loft h_table}; do Q=$((Q + 1)); case $n in a_*) F="";; b_*|e_*) F="--calm";; *) F="--calm --free 5";; esac; echo "$n"
(cd ..; STUDIO_STORY="$P" STUDIO_TABLE="$D/tests/table_pub" STUDIO_VOICE="$(pwd -W)/voice" PORT=$Q python demo/demo.py --quiet $F </dev/null >/dev/null 2>&1 &); sleep 6
PRE=loft/page/tests/watch.js PORT=$Q W=${FW:-1920} H=${FH:-1080} CRF=17 node film.mjs film/$n.json out_film/$n.mp4; done
