#!/bin/bash
# Finder double-click entry. No dependency on the user's shell environment.
set -euo pipefail
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
SRC="$(cd "$(dirname "$0")" && pwd)/files"
DEST="$HOME/Library/Application Support/PresentationDirector"
LOG="$HOME/Library/Logs/PresentationDirector-install.log"
mkdir -p "$(dirname "$LOG")"
exec > >(tee "$LOG") 2>&1
trap 'echo "安装未完成。记录：${LOG}；如为升级，请重新运行以前可用的 ZIP。"' ERR
[ "$(uname -m)" = arm64 ]
[ -x "$SRC/python/bin/python" ] && [ -x "$SRC/node/bin/node" ]
# Reuse the stable location; do not delete the user's Documents or Necto root.
umask 077
mkdir -p "$DEST"
/usr/bin/rsync -a --checksum --delete "$SRC/" "$DEST/"
chmod -R go-rwx "$DEST"
chmod 700 "$DEST"
PY="$DEST/python/bin/python"
export PD_NODE="$DEST/node/bin/node" PYTHONPATH="$DEST" PYTHONUTF8=1
"$PY" "$DEST/register-hosts.py"
(cd "$DEST" && "$PY" -m engine.cli selftest) > "$LOG.selftest.json"
"$PY" -c 'import json,sys; r=json.load(open(sys.argv[1])); print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r.get("passed") else 1)' "$LOG.selftest.json"
echo '安装完成。请退出并重新打开 AI 工具。演示文稿将保存在文档/Presentation Director。'
