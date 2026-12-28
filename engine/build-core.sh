#!/usr/bin/env bash
# Builds engine/host/core.wasm from the Blood sources. Needs Blood (the version
# in blood/workspace.blood), clang and wasm-ld. Nobody else needs any of them.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/blood"
blood check
blood test
blood lint
blood build island_core --target wasm32-unknown-unknown --emit cdylib \
  --release --opt s -o ../host/core.wasm
cd ../host
chmod 644 core.wasm
# The sources are listed too, so a source changed without a rebuild is noticed.
# Comparing rebuilt bytes would not do: each LLVM version links them differently.
{
  sha256sum core.wasm
  find ../blood -type f -name '*.blood' | LC_ALL=C sort | xargs sha256sum
} > core.wasm.sha256
