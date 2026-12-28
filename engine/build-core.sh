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
sha256sum core.wasm > core.wasm.sha256
