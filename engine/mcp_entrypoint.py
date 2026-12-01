"""Script-first entry point for owner-installed application MCP clients."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    # The Windows distribution includes its own Node executable. Other installations
    # can provide PD_NODE or use the existing runtime on PATH.
    bundled_node = root / "node" / ("node.exe" if os.name == "nt" else "bin/node")
    if bundled_node.is_file():
        os.environ.setdefault("PD_NODE", str(bundled_node))
    from engine.mcp_server import main as run_server

    run_server()


if __name__ == "__main__":
    main()
