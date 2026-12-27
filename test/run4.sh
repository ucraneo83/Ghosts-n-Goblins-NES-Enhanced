#!/bin/bash
# Run a test over all 14 sections, in 4 processes, or in 1 when the machine is busy (load above 10).
# usage: test/run4.sh LOGNAME test/compare.py [options]
cd "$(dirname "$0")/.."
. test/jobs.sh
n=$1; shift; rm -f build/log/$n.*.txt
for s in 0,4,8,12 1,5,9,13 2,6,10 3,7,11; do job $n.$s "$@" --sections $s; done
finish "$n.*.txt"
