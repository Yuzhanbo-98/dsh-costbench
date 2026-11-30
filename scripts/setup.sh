#!/usr/bin/env bash
# Rebuild the benchmark environment from scratch:
#   Node 24, dsh pinned to the tested version, and one isolated DSH_HOME per plugin,
#   each plugin installed from the exact npm tarball that was source-reviewed
#   (sha256 below; see docs/plugin-reviews.md). Prints the env vars for bench/run.py.
set -euo pipefail
ROOT=${COSTBENCH_ROOT:-$HOME/.costbench}
DSH_VERSION=0.2.2-rc.5
NODE_VERSION=24.22.3
mkdir -p "$ROOT"

if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 24 ]; then
  cd "$ROOT"
  curl -fsSLO "https://nodejs.org/dist/v$NODE_VERSION/node-v$NODE_VERSION-linux-x64.tar.xz"
  curl -fsSL "https://nodejs.org/dist/v$NODE_VERSION/SHASUMS256.txt" | grep "linux-x64.tar.xz" | sha256sum -c
  tar xf "node-v$NODE_VERSION-linux-x64.tar.xz"
  export PATH="$ROOT/node-v$NODE_VERSION-linux-x64/bin:$PATH"
fi

mkdir -p "$ROOT/dsh" && cd "$ROOT/dsh"
[ -f package.json ] || npm init -y >/dev/null
npm i "@deepseek-ai/dsh@$DSH_VERSION" >/dev/null
DSH="$ROOT/dsh/node_modules/.bin/dsh"

# name | npm spec | reviewed sha256
PLUGINS="readprune|dsh-readprune@0.6.0|393b224b3a506f43248c725267e07931cb89c96242728a4660f9a40c70a847f3
strata|@lightcheng/dsh-strata@0.5.1|96c9861f42d65b57353cbb2df3841acf0abb2d062f65f620adc94389a57d0b67
cci|dsh-context-compression-improved@0.15.9|4a198734343bc4065de736996e131bfc93fa4c6961dc5c323b7a445a85bbff61"

HOMES="{"
while IFS='|' read -r name spec sha; do
  dir="$ROOT/tarballs/$name"; mkdir -p "$dir"; cd "$dir"
  tgz=$(npm pack "$spec" --silent)
  echo "$sha  $tgz" | sha256sum -c --quiet || { echo "tarball for $spec does not match the reviewed one; re-review before use"; exit 1; }
  home="$ROOT/homes/$name"
  if [ ! -d "$home/profiles/headless/node_modules" ]; then
    DSH_HOME="$home" "$DSH" plugin --profile headless add "$dir/$tgz" >/dev/null
  fi
  HOMES="$HOMES\"$name\": \"$home\","
done <<< "$PLUGINS"
HOMES="${HOMES%,}}"

cat <<MSG
Done. Before running bench/run.py:
  export PATH="$(dirname "$(command -v node)"):\$PATH"
  export DSH_BIN="$DSH" DSH_HOME="$ROOT/homes/baseline"
  export COSTBENCH_HOMES='$HOMES'
  export DSH_REFERENCE_SESSION_COLLECTOR_DIR="$ROOT/drsc"
  export DEEPSEEK_API_KEY=...   # your key
MSG
