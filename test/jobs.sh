# Shared by the test scripts: up to 4 processes at once (JOBS), but only 1 while the load is above 10 (LOAD), or none (BUSY=0).
mkdir -p build/log; count=0
busy() { read l rest < /proc/loadavg; [ "${l%%.*}" -ge ${LOAD:-10} ]; }
job() {  # job LOGNAME command..
  log=build/log/$1.txt; shift
  # RESUME=1: what has passed before is not repeated (the log gets its name when the job is through)
  if [ -n "$RESUME" ] && [ -s "$log" ] && ! grep -q "FAIL\|Traceback" "$log"; then return; fi
  while :; do
    count=$(jobs -r | wc -l)
    if busy; then max=${BUSY:-1}; else max=${JOBS:-4}; fi
    [ "$count" -lt "$max" ] && break
    sleep 1
  done
  ( nice timeout ${LIMIT:-500} python3 "$@" > "$log.part" 2>&1 || echo "FAILED (exit $?)" >> "$log.part"; mv "$log.part" "$log" ) &
  sleep 0.3
}
finish() {  # finish PATTERN: wait, show the logs, say how it went (not in a pipe: it could not wait there)
  wait
  cat build/log/$1
  if grep -q "FAIL\\|Traceback" build/log/$1; then echo "SOMETHING FAILED"; return 1; fi
  echo "ALL PASSED"
}
