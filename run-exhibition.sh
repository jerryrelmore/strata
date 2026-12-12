#!/usr/bin/env bash
# Crash watchdog: normal exit stops; repeated fast failures stop instead of thrashing.
set -u
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
if [[ ! -x .venv/bin/python ]]; then echo 'First run ./install.sh' >&2; exit 1; fi
state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/strata"
mkdir -p "$state_dir" || exit 1
failures=0
while true; do
    start=$SECONDS
    ./start-strata.sh >> "$state_dir/watchdog.log" 2>&1
    rc=$?
    [[ $rc -eq 0 || $rc -eq 130 || $rc -eq 143 ]] && exit "$rc"
    if (( SECONDS - start > 120 )); then failures=0; fi
    failures=$((failures+1))
    printf '%s Strata exited %s; failure %s/5\n' "$(date -Is)" "$rc" "$failures" >> "$state_dir/watchdog.log"
    (( failures >= 5 )) && exit "$rc"
    sleep 5
done
