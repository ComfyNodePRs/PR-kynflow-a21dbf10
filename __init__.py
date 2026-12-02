"""ComfyUI entry point for the Kynflow canvas."""

import asyncio
import atexit
import ipaddress
import os
from pathlib import Path
import subprocess
import tempfile

from aiohttp import web
import folder_paths
from server import PromptServer
from .kynflow_node import node_executable


WEB_DIRECTORY = "./comfyui/web"
NODE_CLASS_MAPPINGS = {}

ROOT = Path(__file__).resolve().parent
_child = None
_port = None
_lock = asyncio.Lock()


def _stop():
    if _child is not None and _child.poll() is None:
        _child.terminate()
        try:
            _child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _child.kill()
            _child.wait()


atexit.register(_stop)


async def _start(comfy_url):
    global _child, _port
    async with _lock:
        if _child is not None and _child.poll() is None:
            return _port
        _port = None
        node = node_executable()
        if not (ROOT / "dist/index.html").is_file() or not (ROOT / "node_modules/tsx/package.json").is_file():
            raise RuntimeError("Run python install.py in the Kynflow plugin directory and reopen the canvas.")

        port = int(os.environ.get("KYNFLOW_PLUGIN_PORT", "8788"))
        if not 1 <= port <= 65535:
            raise ValueError("KYNFLOW_PLUGIN_PORT must be between 1 and 65535.")
        data = Path(folder_paths.get_user_directory()).resolve().with_name("kynflow-data")
        with tempfile.TemporaryDirectory(prefix="kynflow-start-") as temp:
            ready = Path(temp) / "ready"
            env = {
                **os.environ, "NODE_ENV": "production", "HOST": "127.0.0.1", "PORT": str(port),
                "KYNFLOW_APP_ROOT": str(ROOT), "PRESETS_DIR": str(ROOT / "presets"),
                "DATA_DIR": str(data), "KYNFLOW_PARENT_PID": str(os.getpid()),
                "KYNFLOW_HOST_COMFY_URL": comfy_url, "SSH_HOST": "", "KYNFLOW_READY_FILE": str(ready),
            }
            _child = subprocess.Popen([node, "--import", "tsx", "server/index.ts"], cwd=ROOT, env=env)
            try:
                deadline = asyncio.get_running_loop().time() + 30
                while not ready.exists():
                    if _child.poll() is not None:
                        raise RuntimeError(f"Kynflow exited ({_child.returncode}). Check the ComfyUI log and port {port}.")
                    if asyncio.get_running_loop().time() >= deadline:
                        raise RuntimeError("Timed out starting Kynflow. Check the ComfyUI log.")
                    await asyncio.sleep(0.1)
                _port = port
                return port
            finally:
                if _port is None:
                    _stop()


@PromptServer.instance.routes.post("/kynflow/launch")
async def launch(request):
    # The returned port is on the browser's own machine. Never expose the local
    # assistant or MCP through a proxy, or start the process for a remote client.
    local_names = {"localhost", "127.0.0.1", "::1"}
    if (not request.remote or not ipaddress.ip_address(request.remote).is_loopback
            or request.url.host not in local_names
            or request.headers.get("Origin", str(request.url.origin())) != str(request.url.origin())):
        return web.json_response({"error": "Open ComfyUI on localhost to launch Kynflow."}, status=403)
    try:
        address, port, *_ = request.transport.get_extra_info("sockname")
        host = f"[{address}]" if ":" in address else address
        app_port = await _start(f"{request.scheme}://{host}:{port}")
        return web.json_response({"port": app_port, "pid": _child.pid})
    except (OSError, ValueError, RuntimeError, asyncio.TimeoutError) as err:
        return web.json_response({"error": str(err) or "Timed out starting Kynflow. Check the ComfyUI log."}, status=503)
