#!/bin/bash
# Watches four rings while recordings are played into them: one phone restarts, one works meanwhile, one loses pictures, one never comes.
# tests/watch.sh [WORK]   needs out/motion-judge and ffmpeg; about 35 s
set -u
cd "$(dirname "$0")/.."; J=$PWD/out/motion-judge; T=${1:-$(mktemp -d)}; mkdir -p "$T"; cd "$T" || exit 2
"$J" --examples clips > /dev/null || exit 2
bad=0; check() { if eval "$2"; then echo "ok   $1"; else echo "BAD  $1"; bad=1; fi; }
rm -rf out r w l n; "$J" --watch restarts="$T/r" works="$T/w" loses="$T/l" never="$T/n" --out out --seconds 30 --min-free 0 > said & watcher=$!
"$J" --play clips/flash.mp4 "$T/r" 2>/dev/null; sleep 1; rm "$T/r"; sleep 1
"$J" --play clips/jump.mp4 "$T/w" 2>/dev/null
"$J" --play clips/smooth.mp4 "$T/l" 40 2>/dev/null
"$J" --play clips/pop.mp4 "$T/r" 2>/dev/null
wait $watcher; rc=$?
has() { awk -F'\t' -v n="$1" -v k="$2" '$2 == n && $3 == k { f = 1 } END { exit !f }' out/findings.tsv; }
gap() { awk -F'\t' -v n="$1" -v k="$2" '$3 == n && $4 == k { c++; s = $5 } END { print c + 0, s + 0 }' out/gaps.tsv; }
check "it watches to the end" "[ $rc = 0 ]"
check "a finding before the ring disappears" "has restarts flash"
check "another phone is judged while it is gone" "has works jump"
check "the ring that came back is judged again" "has restarts pop"
check "nothing else is found" "[ $(wc -l < out/findings.tsv) = 3 ]"
check "gone twice (before the first ring and after the restart), back twice" "[ \"\$(gap restarts gone)\" = '2 0' ] && [ \"\$(gap restarts back)\" = '2 0' ]"
check "the ring that never came is gone, and not back" "[ \"\$(gap never gone)\" = '1 0' ] && [ \"\$(gap never back)\" = '0 0' ]"
check "six lost pictures are one gap" "[ \"\$(gap loses missed)\" = '1 6' ]"
check "with its span, from the last picture seen to the next" "awk -F'\t' '\$4 == \"missed\" { split(\$1, a, \":\"); split(\$2, b, \":\"); d = b[3] - a[3]; if (d < 0) d += 60; f = d > 0.1 && d < 0.14 } END { exit !f }' out/gaps.tsv"
check "the summary says it was missed" "grep -q '^loses: .* 6 MISSED .* in 1 gap' said"
check "the summary says it was gone" "grep -q '^restarts: .*none missed; its ring was GONE 2 time' said"
check "the summary says who never came" "grep -q '^never: 0 pictures judged, none missed; its ring is GONE since' said"
check "no picture is written" "[ -z \"\$(find out -type f ! -name '*.tsv')\" ]"
cat said; [ $bad = 0 ] || cat out/*.tsv
exit $bad
