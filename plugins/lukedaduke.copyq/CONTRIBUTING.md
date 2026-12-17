# Contributing

This repo is the published subtree of
[duketopceo/omarchy-plugins](https://github.com/duketopceo/omarchy-plugins) at
`plugins/lukedaduke.copyq/`. **Open issues and PRs against the umbrella repo** —
commits made directly here are overwritten by the next `scripts/publish.sh`
subtree push.

## Workflow

1. Fork/branch off `duketopceo/omarchy-plugins` `main`.
2. Edit under `plugins/lukedaduke.copyq/`; tests live in `tests/test_copyq.py`.
3. `pytest tests/test_copyq.py` must pass; CI also runs manifest, contract,
   QML-syntax, ruff, and shellcheck checks (`.github/workflows/ci.yml`).
4. Conventional commits (`feat(copyq): …`, `fix(copyq): …`).

## Runtime notes

- Requires Omarchy + stock `copyq` daemon (`copyq --start-server`).
- Helpers honor `COPYQ_BIN` for tests; runtime uses `/usr/bin/copyq` and
  `/usr/bin/python3` fixed paths by design.
- Optional config: `~/.config/lukedaduke.copyq/config.json` (see README).
