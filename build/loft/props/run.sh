#!/bin/bash
# Everything here runs on the processor, at the lowest priority: no graphics card, so no lock.
# ./run.sh make names... | ./run.sh look out.jpg w h cols cell names... | ./run.sh fitting out.jpg w h pose 0..1 "thing+thing#colour@yaw"...
B=/e/Blender/5.2/blender.exe; cd "$(dirname "$0")"; k=$1; shift; t=$(mktemp)
if [ "$k" = look ] || [ "$k" = fitting ]; then nice -n 19 "$B" -b --factory-startup --python-exit-code 1 --python $k.py -- "$@" > "$t" 2>&1; r=$?; grep -E 'Error|line [0-9]' "$t"; else nice -n 19 "$B" -b --factory-startup --python-exit-code 1 --python minis.py -- "$@" > "$t" 2>&1; r=$?; grep -vE '^$|^Blender|Warning|^  [a-z]* = ' "$t"; fi; rm -f "$t"; exit $r
