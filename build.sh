#!/bin/sh
# Builds out/motion-judge with the Blood version this repository is written for.
set -eu
cd "$(dirname "$0")"
want=$(cat .blood-version)
command -v blood >/dev/null || { echo "build.sh: install Blood $want first (README)" >&2; exit 2; }
have=$(blood --version | awk 'NR == 1 { print $2 }')
[ "$have" = "$want" ] || { echo "build.sh: this needs Blood $want, and blood here is $have (README)" >&2; exit 2; }
blood pkg fetch >&2
mkdir -p out
blood build -o out/motion-judge
