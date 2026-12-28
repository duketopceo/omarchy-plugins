# Island's core, in Blood

The arithmetic behind Island: where the pill fits, which activity is on top, timers, springs, repeating dates and todo order. It has no files, clock, network or text. Numbers go in, numbers come out.

- `logic/` holds all the code. It declares no capabilities, so the compiler refuses any outside access.
- `abi/` holds one export per function and nothing else.

Every function takes a list of numbers and fills another. It returns how many it wrote, or -1 for a wrong length and -2 for a wrong value. The comment above each function lists the numbers in order.

## Why it runs in a sandbox

[Blood](https://github.com/anomalyco/blood) is pre-alpha, and its security notes say the compiler still accepts some unsafe programs. So the core is built to WebAssembly, and the Rust engine in `../host` runs it with no imports, an instruction limit and a memory limit. A fault ends one call, not Island.

## Changing it

1. Edit `logic/src/`.
2. Run `../build-core.sh`. It checks, tests, lints and builds, then writes `../host/core.wasm` and its checksum. It needs Blood 0.0.25, `clang` and `wasm-ld`.
3. Run the comparison with today's JavaScript, from the repository root:

   ```sh
   uv run --no-project --with pytest --with python-dateutil python -m pytest tests/test_island_engine.py -q
   ```

4. Commit the source and `core.wasm` together.
