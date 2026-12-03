#!/usr/bin/env bash
# Build on Apple Silicon; the receiving Mac needs no Python, uv or Node.
set -euo pipefail
[ "$(uname -m)" = arm64 ] || { echo 'This package targets Apple Silicon.' >&2; exit 1; }
PY_VER=3.12.9
NODE_VER=22.23.3
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
CACHE="$HERE/.cache"
OUT="$HERE/out"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/engine/__init__.py")"
NAME="PresentationDirector-macOS-arm64-$VERSION"
STAGE="$OUT/stage/$NAME"
FILES="$STAGE/files"
mkdir -p "$CACHE" "$OUT"
rm -rf "$STAGE"
mkdir -p "$FILES/python" "$FILES/node/bin"
# uv's managed install is a relocatable standalone CPython distribution, not a venv.
uv python install "$PY_VER" --no-bin
PYTHON="$(uv python find --system --managed-python "$PY_VER")"
"$PYTHON" -c 'import sys; assert sys.prefix == sys.base_prefix and sys.version_info[:3] == (3,12,9)'
cp -R "$(dirname "$(dirname "$PYTHON")")/"* "$FILES/python/"
REQ="$OUT/requirements-engine.txt"
(cd "$ROOT" && uv export --frozen --extra engine --no-hashes --no-emit-project --no-dev -o "$REQ" >/dev/null)
uv pip install --quiet --target "$FILES/python/lib/python3.12/site-packages" --python "$FILES/python/bin/python" --only-binary :all: -r "$REQ"
# Build-time script wrappers embed absolute paths; the product uses python scripts/modules.
rm -rf "$FILES/python/lib/python3.12/site-packages/bin"
TAR="node-v$NODE_VER-darwin-arm64.tar.gz"
[ -s "$CACHE/$TAR" ] || curl -fsSL "https://nodejs.org/dist/v$NODE_VER/$TAR" -o "$CACHE/$TAR"
[ -s "$CACHE/SHASUMS256-$NODE_VER.txt" ] || curl -fsSL "https://nodejs.org/dist/v$NODE_VER/SHASUMS256.txt" -o "$CACHE/SHASUMS256-$NODE_VER.txt"
(cd "$CACHE" && grep "  $TAR\$" "SHASUMS256-$NODE_VER.txt" | shasum -a 256 -c -)
tar -xzf "$CACHE/$TAR" -C "$FILES/node" --strip-components=1 "node-v$NODE_VER-darwin-arm64/bin/node" "node-v$NODE_VER-darwin-arm64/LICENSE"
bash "$ROOT/packaging/stage-engine.sh" "$FILES"
python3 "$ROOT/packaging/windows/collect_notices.py" "$FILES" "$FILES/THIRD_PARTY_NOTICES.txt"
cp "$HERE/Setup.command" "$HERE/Uninstall.command" "$HERE/README.txt" "$STAGE/"
cp "$HERE/Uninstall.command" "$HERE/register-hosts.py" "$FILES/"
chmod +x "$STAGE/"*.command "$FILES/Uninstall.command"
find "$STAGE" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$STAGE" -name '.DS_Store' -delete
# A relocated archive must not point at the builder's venv/cache.
python3 - "$FILES" <<'PYLINK'
from pathlib import Path
import sys
root = Path(sys.argv[1]).resolve()
for link in root.rglob('*'):
    if link.is_symlink():
        assert not link.readlink().is_absolute() and link.resolve(strict=True).is_relative_to(root), link
PYLINK
ZIP="$OUT/$NAME.zip"
rm -f "$ZIP"
(cd "$OUT/stage" && zip -qry -X "$ZIP" "$NAME")
shasum -a 256 "$ZIP" | tee "$ZIP.sha256"
du -h "$ZIP"
