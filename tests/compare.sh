#!/bin/bash
# `compare` from the files to the exit code, and `record` against a stand-in for agent-device.
# tests/compare.sh   needs out/motion-judge; a few seconds
set -u
cd "$(dirname "$0")/.."; J=$PWD/out/motion-judge; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T" || exit 2
bad=0; check() { if eval "$2"; then echo "ok   $1"; else echo "BAD  $1"; bad=1; fi; }
"$J" --examples . > /dev/null 2>&1; [ -f second.png ] || exit 2      # (the clips need ffmpeg, the pages don't)
"$J" compare first.png second.png --json d.json --picture d.png > said; rc=$?
cat said
check "the planted faults are differences" "[ $rc = 1 ]"
check "all three and no other" "[ \"\$(sed -n 's/.*\"kind\": \"\([a-z]*\)\".*/\1/p' d.json | sort | tr '\n' ' ')\" = 'colour missing moved ' ]"
check "the JSON names its schema" "grep -q '\"schema\": \"motion-judge-compare/1\"' d.json"
check "the picture shows both pages side by side" "[ \"\$(od -An -tx1 -j16 -N8 d.png | tr -d ' ')\" = 000008e2000004b0 ]"
"$J" compare first.png first.png > same; check "a page against itself is clean" "[ $? = 0 ]"
"$J" compare first.png second.png --region 0,0,1125,200 > same; check "outside the region nothing is reported" "[ $? = 0 ]"
"$J" compare first.png second.png --ignore 0,300,1125,1000 > same; check "nor what is ignored" "[ $? = 0 ]"
"$J" compare first.png second.png --in-place 0,700,1125,1000 > place; check "in place, the button differs" "[ $? = 1 ] && grep -q '1 part(s) differ' place"
echo no > bad.png; "$J" compare first.png bad.png 2> why; check "what is no picture can't be read" "[ $? = 2 ] && grep -q \"can't decode bad.png\" why"
"$J" compare first.png 2> why; check "one picture is not enough" "[ $? = 2 ]"

cat > stand-in <<'S'
#!/bin/sh
echo "$@" >> calls; echo "did $1 $2"; [ "$2" != "${FAIL:-}" ]
S
chmod +x stand-in
"$J" record drag.mp4 200 600 300:900:300 --width 402 --with ./stand-in > said; check "a drag is recorded" "[ $? = 0 ]"
check "started, moved and stopped, in that order" "[ \"\$(cut -d' ' -f1,2 calls | tr '\n' ' ')\" = 'record start gesture path record stop ' ]"
check "the gesture lasts as long as asked" "grep -q '^gesture path {\"durationMs\": 1200, \"samples\": \[{\"offsetMs\": 0, \"point\": {\"x\": 200' calls"
check "the touch file says where the finger was" "grep -q '^{\"width\": 402.*\"ms\": 900, \"x\": 200[.0]*, \"y\": 300[.0]*}, {\"ms\": 1200' drag.touch.json"
"$J" record --help > said; check "record says how to call it" "[ $? = 0 ] && grep -q 'motion-judge record OUT.mp4' said"
rm calls; FAIL=path "$J" record drag.mp4 200 600 300 --with ./stand-in 2> /dev/null; check "a gesture that fails still ends the recording" "[ $? = 2 ] && grep -q '^record stop' calls"
exit $bad
