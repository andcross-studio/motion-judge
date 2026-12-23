#!/bin/bash
# Watches five rings while recordings are played into them, as a simulator would: one phone restarts, one works meanwhile, one loses
# pictures, one never comes, one is switched off at first and again at the end.
# tests/watch.sh [WORK]   needs out/motion-judge and ffmpeg; about 2 min
set -u
export BLOOD_THREADS=1      # the waiting threads must not depend on it
HERE=$(cd "$(dirname "$0")" && pwd); cd "$(dirname "$0")/.."; J=$PWD/out/motion-judge; T=${1:-$(mktemp -d)}; mkdir -p "$T"; cd "$T" || exit 2
"$J" --examples clips > /dev/null || exit 2
bad=0; check() { if eval "$2"; then echo "ok   $1"; else echo "BAD  $1"; bad=1; fi; }
rm -rf out out2 out-* out4 out5 out6 out7 out9 off r w l n s q p a b b1 b2 c1 c2 c3 c4 said* played.*; mkdir off; touch off/switched
"$J" --watch restarts="$T/r" works="$T/w" loses="$T/l" never="$T/n" switched="$T/s" --off off --out out --seconds 34 --min-free 0 > said & watcher=$!
"$J" --play clips/flash.mp4 "$T/s" 2> played.off & "$J" --play clips/flash.mp4 "$T/r" 2> played.first; wait $!
sleep 1; rm "$T/r"; rm off/switched; sleep 2.5
"$J" --play clips/backtrack.mp4 "$T/s" 2> played.on & "$J" --play clips/jump.mp4 "$T/w" 2> played.works; wait $!
touch off/switched; sleep 2.5; "$J" --play clips/smooth.mp4 "$T/l" 40 2> played.loses
"$J" --play clips/pop.mp4 "$T/r" 2> played.again
wait $watcher; rc=$?
has() { awk -F'\t' -v n="$1" -v k="$2" '$2 == n && $3 == k { f = 1 } END { exit !f }' out/findings.tsv; }
gap() { awk -F'\t' -v n="$1" -v k="$2" '$3 == n && $4 == k { c++; s += $5 } END { print c + 0, s + 0 }' out/gaps.tsv; }
published() { sed -n 's/.*published \([0-9]*\),.*/\1/p' "$1"; }
shown() { awk '{ print $5 + $6 }' "$1"; }      # published, and the same as the one before
check "it watches to the end" "[ $rc = 0 ]"
# What it must find is what the file gives without the pictures it says it missed: a picture lost and not reported fails here too.
seen() { "$J" --seen "clips/$2.mp4" "${4:-out}" "$1" "$(sed 's/.*first at //' "$3")"; }      # NAME CLIP PLAYED [OUT]
check "before the ring disappears it finds what the file gives" "seen restarts flash played.first"
check "another phone is judged like its file while it is gone" "seen works jump played.works"
check "the ring that came back is judged like its file" "seen restarts pop played.again"
check "the one that loses pictures too" "seen loses smooth played.loses"
if [ "$(uname)" = Linux ]; then check "nothing is missed, and every fault is found" "has restarts flash && has works jump && has restarts pop && ! grep missed out/gaps.tsv | grep -qv loses"; fi
check "gone twice (before the first ring and after the restart), back twice" "[ \"\$(gap restarts gone)\" = '2 0' ] && [ \"\$(gap restarts back)\" = '2 0' ]"
check "the ring that never came is gone, and not back" "[ \"\$(gap never gone)\" = '1 0' ] && [ \"\$(gap never back)\" = '0 0' ]"
check "six lost pictures are one gap" "awk -F'\t' '\$3 == \"loses\" && \$4 == \"missed\" && \$5 == 6 { c++ } END { exit c != 1 }' out/gaps.tsv"
# (a very busy Mac misses a few more, and says so; the machine that counts is Linux)
if [ "$(uname)" = Linux ]; then check "and nothing else is missed" "[ \"\$(gap loses missed)\" = '1 6' ] && [ $(grep -c missed out/gaps.tsv) = 1 ]"; fi
check "with its span, from the last picture seen to the next" "awk -F'\t' '\$3 == \"loses\" && \$4 == \"missed\" && \$5 == 6 { split(\$1, a, \":\"); split(\$2, b, \":\"); d = b[3] - a[3]; if (d < 0) d += 60; f = d > 0.1 && d < 0.14 } END { exit !f }' out/gaps.tsv"
check "the watched phone holds nothing back ($(shown played.works) of 90)" "[ $(shown played.works) -ge 88 ]"
check "the phone switched off is not judged" "! has switched flash"
if [ "$(uname)" = Linux ]; then check "and not asked for pictures ($(published played.off) of 90)" "[ $(published played.off) -le 4 ]"; fi
check "switched on, it is judged like its file" "seen switched backtrack played.on && [ $(shown played.on) -ge 88 ]"
check "off twice, back twice (switched on, and with the second clip's new ring)" "[ \"\$(gap switched off)\" = '2 0' ] && [ \"\$(gap switched back)\" = '2 0' ]"
check "nothing else is found" "[ $(sort -u -t'	' -k2,3 out/findings.tsv | wc -l) = $(wc -l < out/findings.tsv) ] && ! awk -F'\t' '{ print \$2, \$3 }' out/findings.tsv | grep -qvE '^(restarts (flash|pop)|works jump|switched backtrack)$'"
check "the summary says it was missed" "grep -Eq '^loses: .* [0-9]+ MISSED in [0-9]+ gap.*not seen: [0-9.]+%' said"
check "the summary says it was gone" "grep -q '^restarts: .*not watched 2 time' said"
check "the summary says who never came" "grep -q '^never: 0 pictures judged, none missed; its ring is GONE since' said"
check "the summary says who is off" "grep -q '^switched: .*switched OFF 2 time.*it is OFF since' said"
check "no picture is written" "[ -z \"\$(find out -type f ! -name '*.tsv')\" ]"
# A fault that falls into a gap can't be found. Then the gap must be in the log, and the check above must notice when it isn't.
"$J" --watch blind="$T/b1" early="$T/b2" --out out5 --seconds 7 --min-free 0 > said5 & watcher=$!
"$J" --play clips/flash.mp4 "$T/b2" 10 2> played.early & "$J" --play clips/flash.mp4 "$T/b1" 44 2> played.blind; wait $!; wait $watcher
check "a fault after a gap is found" "seen early flash played.early out5 && awk -F'\t' '\$3 == \"early\" && \$4 == \"missed\" && \$5 == 6 { f = 1 } END { exit !f }' out5/gaps.tsv"
check "a fault in a gap is not found, and the gap explains it" "! awk -F'\t' '\$2 == \"blind\" && \$3 == \"flash\" { f = 1 } END { exit !f }' out5/findings.tsv && seen blind flash played.blind out5"
mkdir -p out6; cp out5/findings.tsv out6/ 2>/dev/null; : > out6/gaps.tsv
check "without the gap in the log that would be noticed" "! seen blind flash played.blind out6"
# A page that stands still for a moment and then catches up in one leap is the machine's doing; one that leaps between even pictures isn't.
ffmpeg -v error -y -i clips/smooth.mp4 -vf "select='not(between(n,42,45))',setpts='if(lte(N,40),N,N+3)/60/TB'" -fps_mode passthrough -c:v ffv1 stall.mkv
"$J" --watch stalls="$T/c1" leaps="$T/c2" part="$T/c3" rested="$T/c4" --out out7 --seconds 15 --min-free 0 > said7 & watcher=$!
"$J" --play stall.mkv "$T/c1" 2> played.stalls & one=$!; "$J" --play clips/jump.mp4 "$T/c2" 2> played.leaps; wait $one
# (two at a time: each needs a decoder of its own, and a small machine then loses pictures)
"$J" --play clips/jump-part.mp4 "$T/c3" 2> played.part & two=$!; "$J" --play clips/leap-far.mp4 "$T/c4" 2> played.rested; wait $two $watcher
paced() { awk -F'\t' -v n="$1" -v p="$2" '$2 == n && $3 == "jump" { c++; if ($10 != p) bad = 1 } END { exit bad || (need && !c) }' need="$3" out7/findings.tsv; }
strict=0; [ "$(uname)" = Linux ] && strict=1      # (a slow Mac may miss the very picture)
check "a page at rest that leaps is found, however far" "paced rested still $strict && seen rested leap-far played.rested out7"
check "a page that catches up after a stall is uneven pace" "paced stalls uneven $strict"
if [ $strict = 1 ]; then
  check "nothing is missed in it" "! grep -q missed out7/gaps.tsv"
  check "one that leaps between even pictures is a jump" "paced leaps even 1"
  check "the table leads with the page that had rested and the part that jumped, then the page, then uneven pace" "[ \"\$(sed -n '/^times/,\$p' said7 | cut -f4 | tr '\n' '|')\" = 'kind|jump, the page had rested|jump, the rest moved on|jump|uneven pace|' ]"
  check "and it says how often the pace was uneven" "grep -q '^stalls: uneven pace 1 time(s) in [0-9]* moving pictures' said7"
fi
# Repeated pictures are counted as such; pictures held back while the watcher sleeps are a gap.
ffmpeg -v error -y -i clips/smooth.mp4 -vf "trim=start_frame=10:end_frame=60,setpts=PTS-STARTPTS,tpad=start=30:start_mode=clone" -c:v ffv1 still.mkv
"$J" --watch repeats="$T/q" --out out2 --seconds 7 --min-free 0 > said2 & watcher=$!
"$J" --play still.mkv "$T/q" 2> played.repeats; wait $watcher
repeated=$(sed -n 's/.*published [0-9]*, \([0-9]*\) repeated.*/\1/p' played.repeats)
if [ "$(uname)" = Linux ]; then
  check "the pictures that repeat the one before are counted ($repeated)" "[ $repeated -ge 30 ] && grep -q '^repeats: .*none missed; $repeated more only repeated the one before' said2"
else      # (a slow Mac may miss one, or stand still so long that a repeated picture is announced again; but all 80 must be accounted for)
  check "every picture is judged, missed or repeated" "awk '/^repeats:/ { n = \$2; for (i = 3; i < NF; i++) if (\$(i + 1) == \"MISSED\" || \$(i + 1) == \"more\") n += \$i; exit n != 80 }' said2 && [ $repeated -ge 30 ]"
fi
if [ "$(uname)" = Linux ]; then
  ffmpeg -v error -y -stream_loop 7 -i clips/smooth.mp4 -c copy long.mp4
  pause() { # NAME PIDS…: watches a long clip, and stops these processes of it for 5 s; "all" is the watcher and its helpers
    "$J" --watch paused="$T/p" --out "out-$1" --seconds 17 --min-free 0 > "said-$1" & watcher=$!
    "$J" --play long.mp4 "$T/p" 2> played.paused & player=$!
    sleep 5; pids=$watcher; [ "$2" = all ] && pids="$watcher $(pgrep -P $watcher)"
    kill -STOP $pids; sleep 5; kill -CONT $pids; wait $player; wait $watcher; rm -f "$T/p"
  }
  pause reader watcher
  check "a reader that stood still says what it missed; its helper kept the simulator going" "grep -Eq '^paused: .* [0-9]+ MISSED ' said-reader && ! grep -q 'HELD BACK' said-reader"
  pause both all; cp said-both said3
  check "when both stood still, it says what was missed and what was held back" "grep -Eq '^paused: .* [0-9]+ MISSED .*; [0-9]+ HELD BACK .*not seen: [0-9]+' said3"
  held=$(sed -n 's/.* \([0-9]*\) HELD BACK.*/\1/p' said3); drew=$(sed -n 's/drew \([0-9]*\) .*/\1/p' played.paused)
  check "nothing is left out of the count (but the still end, which the simulator had not reported yet)" "awk '{ n = \$2 }  /MISSED/ { for (i = 1; i <= NF; i++) { if (\$(i+1) ~ /^MISSED/) m = \$i; if (\$(i+1) == \"HELD\") h = \$i; if (\$(i+1) == \"more\") s = \$i } } NR == 1 { print n + m + h + s }' said3 | { read -r all; [ \$((all - $drew)) -ge -8 ] && [ \$all -le $drew ]; }"
fi
# Phones that start to move at the same moment, after a rest: while one's picture is read, the other's must still wake somebody.
one_core=""; [ "$(uname)" = Linux ] && one_core="taskset -c 0"      # as under a limit of one core
$one_core "$J" --watch one="$T/a" two="$T/b" --out out4 --seconds 24 --min-free 0 > said4 & watcher=$!
least=90
for i in 1 2 3 4; do
  "$J" --play clips/smooth.mp4 "$T/a" 2> played.a$i & "$J" --play clips/flash.mp4 "$T/b" 2> played.b$i; wait $!; sleep 1.2
  for f in played.a$i played.b$i; do [ $(shown $f) -lt $least ] && least=$(shown $f); done
done
wait $watcher
check "two phones that start together hold nothing back, four times (at least $least of 90)" "[ $least -ge 88 ] && ! grep -q 'HELD BACK' said4"
# A watcher that starts while the page moves already, is killed, and starts again.
if [ "$(uname)" = Linux ]; then "$HERE/start.sh" "$PWD" "$J" || bad=1; fi
# A page that rests, and moves on.
if [ "$(uname)" = Linux ]; then "$HERE/rest.sh" "$PWD" "$J" || bad=1; fi
"$J" --watch short="$T/z" --out out9 --seconds 2 --min-free 99999999 2>/dev/null; low=$?
if [ "$(uname)" = Linux ]; then check "short of memory it doesn't start at all" "[ $low = 75 ] && [ ! -e out9 ]"; fi
check "nothing is held back while it watches" "! grep -q 'HELD BACK' said && ! grep -q 'HELD BACK' said2"
cat said said2 said-* said4 said5 said7 played.* 2>/dev/null; [ $bad = 0 ] || cat out*/*.tsv
exit $bad
