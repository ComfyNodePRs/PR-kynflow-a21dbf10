"""ComfyUI-Manager runs this hook after installing or updating the node pack."""

import os
from pathlib import Path
import shutil
import subprocess

from kynflow_node import node_executable


def install():
    root = Path(__file__).resolve().parent
    node = node_executable()
    version = subprocess.check_output([node, "-p", "process.versions.node"], text=True).strip()
    if tuple(map(int, version.split(".")[:2])) < (22, 19):
        raise RuntimeError(f"Kynflow needs Node.js 22.19+ with npm (found {version}).")
    path = str(Path(node).parent) + os.pathsep + os.environ.get("PATH", "")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm", path=path)
    if not npm:
        raise RuntimeError("Install npm alongside Node.js, then run the Manager installation again.")
    env = {**os.environ, "PATH": path, "ELECTRON_SKIP_BINARY_DOWNLOAD": "1"}
    subprocess.run([npm, "ci", "--include=dev", "--no-audit", "--no-fund"], cwd=root, env=env, check=True)
    subprocess.run([npm, "run", "build"], cwd=root, env=env, check=True)


if __name__ == "__main__":
    install()
