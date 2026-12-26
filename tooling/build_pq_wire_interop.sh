#!/usr/bin/env bash
# Build tooling/pq_wire_interop.cpp against the local bitshares-core build and
# emit build/fixtures/pq_wire_interop.json (the AX-J1 interop oracle).
#
# Usage: tooling/build_pq_wire_interop.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORE="$ROOT/repos/bitshares-core"
BUILD="$CORE/build"
OUT_DIR="$ROOT/build/fixtures"
BIN="$OUT_DIR/pq_wire_interop"

mkdir -p "$OUT_DIR"

CXXFLAGS=(
  -DBOOST_ATOMIC_NO_LIB -DBOOST_CHRONO_NO_LIB -DBOOST_CONTEXT_NO_LIB
  -DBOOST_COROUTINE_NO_LIB -DBOOST_DATE_TIME_NO_LIB -DBOOST_FILESYSTEM_NO_LIB
  -DBOOST_IOSTREAMS_NO_LIB -DBOOST_PROGRAM_OPTIONS_NO_LIB -DBOOST_REGEX_NO_LIB
  -DBOOST_SYSTEM_NO_LIB -DBOOST_THREAD_NO_LIB -DBOOST_UNIT_TEST_FRAMEWORK_NO_LIB
  -DFC_PQ_BACKEND_LIBOQS -DFC_PQ_BACKEND_OPENSSL -DFC_PQ_REQUIRE_DUAL_VERIFIER
  -I"$CORE/libraries/protocol/include"
  -I"$CORE/libraries/fc/include"
  -I"$CORE/libraries/fc/vendor/diff-match-patch-cpp-stl"
  -I"$CORE/libraries/fc/vendor/websocketpp"
  -I"$CORE/libraries/fc/vendor/editline/include"
  -I"$CORE/libraries/fc/vendor/secp256k1-zkp/include"
  -std=gnu++20 -O0 -g0 -fno-omit-frame-pointer
)

LIBS=(
  "$BUILD/libraries/protocol/libgraphene_protocol.a"
  "$BUILD/libraries/protocol/libgraphene_protocol_custom_auths.a"
  "$BUILD/libraries/utilities/libgraphene_utilities.a"
  "$BUILD/libraries/fc/libfc.a"
  "$BUILD/libraries/fc/libsecp256k1.a"
  "$ROOT/tooling/liboqs_install/lib/liboqs.a"
  -lssl -lcrypto -lz -lpthread
  -lboost_filesystem -lboost_system -lboost_thread -lboost_chrono
  -lboost_date_time -lboost_program_options -lboost_iostreams -lboost_atomic
  -lboost_context -lboost_coroutine -ldl
)

nice -n 19 g++ "${CXXFLAGS[@]}" "$ROOT/tooling/pq_wire_interop.cpp" \
  -o "$BIN" "${LIBS[@]}"

JS_DIR="$ROOT/repos/bitshares-js/test/fixtures"
mkdir -p "$JS_DIR"
"$BIN" > "$OUT_DIR/pq_wire_interop.json"
cp "$OUT_DIR/pq_wire_interop.json" "$JS_DIR/pq_wire_interop.json"
echo "wrote $OUT_DIR/pq_wire_interop.json and $JS_DIR/pq_wire_interop.json"
