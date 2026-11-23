"""Start and supervise the local Tutor Maker development servers."""
import argparse
from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser


ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
API_PORT = 8000
WEB_PORT = 5173
WEB_URL = f"http://{HOST}:{WEB_PORT}/"


def require_free_port(port: int) -> None:
    with socket.socket() as probe:
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind((HOST, port))
        except OSError as error:
            raise RuntimeError(f"Port {port} is unavailable. Stop the existing server and retry.") from error


def check_servers(servers: list[tuple[str, subprocess.Popen]]) -> None:
    for name, process in servers:
        if (code := process.poll()) is not None:
            raise RuntimeError(f"{name} exited with code {code}. See the output above.")


def wait_until_ready(servers: list[tuple[str, subprocess.Popen]], url: str) -> None:
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        check_servers(servers)
        try:
            with urlopen(url, timeout=1):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("Startup timed out. See the server output above.")


def stop_server(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        taskkill = Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"
        subprocess.run(
            [str(taskkill), "/pid", str(process.pid), "/t", "/f"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Start servers without opening a tab.")
    args = parser.parse_args()
    servers: list[tuple[str, subprocess.Popen]] = []
    try:
        node = shutil.which("node")
        vite = ROOT / "node_modules" / "vite" / "bin" / "vite.js"
        if not node or not vite.is_file():
            raise RuntimeError("Install Node.js and run npm.cmd ci from the repository root.")
        for port in (API_PORT, WEB_PORT):
            require_free_port(port)

        commands = [
            ("FastAPI", [sys.executable, "-m", "uvicorn", "backend.app:app", "--host", HOST,
                         "--port", str(API_PORT)]),
            ("Vite", [node, str(vite), "--host", HOST, "--port", str(WEB_PORT), "--strictPort"]),
        ]
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        for name, command in commands:
            servers.append((name, subprocess.Popen(command, cwd=ROOT, creationflags=creationflags)))
            if name == "FastAPI":
                wait_until_ready(servers, f"http://{HOST}:{API_PORT}/api/tools")

        wait_until_ready(servers, WEB_URL)
        wait_until_ready(servers, WEB_URL + "api/tools")
        print(f"Tutor Maker is ready at {WEB_URL}  Press Ctrl+C to stop both servers.", flush=True)
        if not args.no_browser:
            webbrowser.open(WEB_URL)
        while True:
            check_servers(servers)
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping Tutor Maker.")
        return 0
    except (OSError, RuntimeError) as error:
        print(f"Unable to run Tutor Maker: {error}", file=sys.stderr)
        return 1
    finally:
        for _, process in reversed(servers):
            stop_server(process)


if __name__ == "__main__":
    sys.exit(main())
