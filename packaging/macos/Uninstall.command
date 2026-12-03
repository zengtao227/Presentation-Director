#!/bin/bash
set -euo pipefail
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
DEST="$HOME/Library/Application Support/PresentationDirector"
if [ ! -d "$DEST" ]; then echo 'Presentation Director 未安装。'; exit 0; fi
"$DEST/python/bin/python" "$DEST/register-hosts.py" --remove
cd "$HOME"
rm -rf "$DEST"
echo 'Presentation Director 已卸载。你的演示文件仍然保留。'
