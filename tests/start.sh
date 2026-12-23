#!/bin/bash
# A watcher that starts while a page moves already is killed and starts again: what was held back before the simulator noticed it is
# "starting" and not a gap, and the time it was down is told. Linux only. Needs WORK/clips (motion-judge --examples) and ffmpeg.
# tests/start.sh WORK [MOTION-JUDGE]
set -u
J=${2:-$(cd "$(dirname "$0")/.." && pwd)/out/motion-judge}; cd "$1" || exit 2
bad=0; check() { if eval "$2"; then echo "ok   $1"; else echo "BAD  $1"; bad=1; fi; }
await() { for _ in $(seq 300); do eval "$1" && return 0; sleep 0.1; done; echo "BAD  waited 30 s for: $1"; exit 1; }
newest() { od -An -tu8 -j32 -N8 z 2>/dev/null | tr -d ' '; }      # the number of the ring's newest picture
rm -rf z out8 said8; [ -f longer.mp4 ] || ffmpeg -v error -y -stream_loop 19 -i clips/smooth.mp4 -c copy longer.mp4
"$J" --play longer.mp4 "$PWD/z" 2>/dev/null & player=$!
await '[ "$(newest)" -ge 2 ] 2>/dev/null'      # the second picture comes after a second in which nobody looked: it plays, and holds back
"$J" --watch again="$PWD/z" --out out8 --seconds 60 --min-free 0 > /dev/null & watcher=$!
await 'grep -qE "	(starting|held)	" out8/gaps.tsv 2>/dev/null'      # it has said what was held back, whatever it calls it
kill -9 $watcher; wait $watcher 2>/dev/null
sleep 2; "$J" --watch again="$PWD/z" --out out8 --seconds 4 --min-free 0 > said8; kill $player; wait $player 2>/dev/null
# (that nothing is missed is for watch.sh to say; here it is about what the first moments are called, in the log and in the summary)
check "the first moments are starting, not a gap" "grep -Eq '^again: .*; [1-9][0-9]* held back while starting' said8 && ! grep -q 'HELD BACK' said8 && [ \"\$(awk -F'\t' '\$4 == \"starting\" || \$4 == \"held\" { print \$4; exit }' out8/gaps.tsv)\" = starting ]"
check "the time it was down is told (from its last line on: nobody vouches for what came after)" "grep -Eq '^again: .*the watcher was DOWN 1 time.s., [0-9.]+ s' said8 && awk -F'\t' '\$4 == \"down\" { n++ } END { exit n != 1 }' out8/gaps.tsv"
[ $bad = 0 ] || cat said8 out8/*.tsv
exit $bad
