#!/bin/bash
# Full EP01 render: night set then day set, 540x960 Cycles (upscaled 2x in edit).
OUT=${1:-/tmp/claude-0/s/033061293794/scratchpad/frames}
RES=${2:-540x960}
SAMPLES=${3:-8}
cd "$(dirname "$0")"
python3 render_ep01.py --set night --res $RES --samples $SAMPLES --out $OUT --blend ../04_episodes/ep01/project/EP01_night_set.blend
python3 render_ep01.py --set day --res $RES --samples $SAMPLES --out $OUT --blend ../04_episodes/ep01/project/EP01_day_set.blend
