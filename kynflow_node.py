import os
from pathlib import Path
import shutil


def node_executable():
    node = os.environ.get("KYNFLOW_NODE") or shutil.which("node")
    if not node:
        # Finder-launched desktop apps may not inherit Homebrew's PATH.
        node = next((p for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node") if Path(p).is_file()), None)
    if not node:
        raise RuntimeError("Install Node.js 22.19+ with npm, or set KYNFLOW_NODE to the node executable.")
    return node
