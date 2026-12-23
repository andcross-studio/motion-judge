#!/bin/bash
# A page that moves, rests for 5 s, is drawn again unchanged twice and moves on: nothing is held back, and nothing may be said to be.
# Linux only. Needs WORK/clips (motion-judge --examples) and ffmpeg.
# tests/rest.sh WORK [MOTION-JUDGE of the watcher] [MOTION-JUDGE of the player]
set -u
J=${2:-$(cd "$(dirname "$0")/.." && pwd)/out/motion-judge}; P=${3:-$J}; cd "$1" || exit 2
rm -rf y out10 said10
[ -f rest.mkv ] || ffmpeg -v error -y -i clips/smooth.mp4 -vf "loop=loop=2:size=1:start=39,setpts='if(lt(N,40),N,if(eq(N,40),N+300,if(eq(N,41),N+318,N+330)))/60/TB'" -fps_mode passthrough -c:v ffv1 rest.mkv
"$J" --watch rests="$PWD/y" --out out10 --seconds 14 --min-free 0 > said10 & watcher=$!
"$P" --play rest.mkv "$PWD/y" 2> played.rests; wait $watcher
if grep -Eq '^rests: [0-9]+ pictures judged' said10 && ! grep -qE 'HELD BACK' said10 && [ "$(sed -n 's/^drew \([0-9]*\) .*/\1/p' played.rests)" = 92 ]; then echo "ok   nothing is held back after a rest"
else echo "BAD  nothing is held back after a rest"; cat said10 played.rests out10/*.tsv; exit 1; fi
