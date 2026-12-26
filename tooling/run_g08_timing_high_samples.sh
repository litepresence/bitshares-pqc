#!/usr/bin/env bash
# Reproducible high-sample dudect timing run for G8/F3.
#
# Usage:
#   tooling/run_g08_timing_high_samples.sh [all_tests_binary] [cpu]
#
# Defaults:
#   binary = repos/bitshares-core/_build_g08_dual/libraries/fc/tests/all_tests
#   cpu    = 11
#
# Logs PQ_TIMING_RESULT lines and exits nonzero if any case fails.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN="${1:-$ROOT/repos/bitshares-core/_build_g08_dual/libraries/fc/tests/all_tests}"
CPU="${2:-11}"
LOG="${G08_TIMING_LOG:-$ROOT/build/G08_F3_timing_high_samples.log}"

if [[ ! -x "$BIN" ]]; then
  echo "missing test binary: $BIN" >&2
  exit 2
fi

mkdir -p "$(dirname "$LOG")"
: > "$LOG"
{
  echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "binary=$BIN"
  echo "cpu=$CPU"
  echo "loadavg=$(cat /proc/loadavg)"
  if [[ -r /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor ]]; then
    echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"
  fi
} | tee -a "$LOG"

# test_name:sample_count (per-case total, split ~50/50 into the two classes)
CASES=(
  "ecdh_timing_constant:200000"
  "mldsa_sign_timing_constant:40000"
  "mlkem_encaps_timing_constant:500000"
  "mlkem_decaps_timing_constant:500000"
  "hybrid_combiner_timing_constant:3000000"
  "mldsa87_constant_time_test:40000"
)

for entry in "${CASES[@]}"; do
  test_name="${entry%%:*}"
  samples="${entry##*:}"
  {
    echo "=== CASE $test_name samples=$samples ==="
  } | tee -a "$LOG"
  SECONDS=0
  set +e
  taskset -c "$CPU" nice -n 19 env \
    BTS_RUN_PQ_TIMING_TESTS=1 \
    BTS_PQ_TIMING_SAMPLES="$samples" \
    "$BIN" --run_test="$test_name" --log_level=message --color_output=no 2>&1 \
    | tee -a "$LOG"
  rc=${PIPESTATUS[0]}
  set -e
  echo "RC=$rc wall=${SECONDS}s" | tee -a "$LOG"
  if [[ $rc -ne 0 ]]; then
    exit $rc
  fi
done
echo "ALL_TIMING_CASES_PASS" | tee -a "$LOG"
