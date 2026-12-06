#!/usr/bin/env bash
# Rebuild the plugin package: refresh the Wiki knowledge base, run the tests, build dist/*.whl.
#   ./tools/build_wheel.sh            # clones the current OrcaSlicer Wiki
#   ./tools/build_wheel.sh /path/wiki # uses a local copy of the Wiki
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/build_wiki_index.py "$@"
python3 -m pip install --quiet build pytest "anthropic>=2.17"
python3 -m pytest -q tests
rm -rf dist build src/*.egg-info
python3 -m build --wheel --outdir dist .
rm -rf build src/*.egg-info
ls -l dist
