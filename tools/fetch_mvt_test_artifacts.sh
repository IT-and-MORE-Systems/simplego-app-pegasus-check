#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Fetch MVT's public test artifacts at the pinned tag into a cache OUTSIDE this
# repository (they stay under MVT's own licence and are never committed here).
#   tools/fetch_mvt_test_artifacts.sh [CACHE_DIR]
set -eu
CACHE="${1:-$HOME/.cache/simplego-pegasus-check/mvt-src}"
TAG="v2026.12.17"
EXPECT="420534b5211484a226fa109bfc49c7a0aecc2f84"
rm -rf "$CACHE"
git clone -q --depth 1 --branch "$TAG" https://github.com/mvt-project/mvt.git "$CACHE"
GOT="$(git -C "$CACHE" rev-parse HEAD)"
[ "$GOT" = "$EXPECT" ] || { echo "unexpected commit $GOT" >&2; exit 1; }
echo "PEGASUS_CHECK_MVT_ARTIFACTS=$CACHE/tests/artifacts"
