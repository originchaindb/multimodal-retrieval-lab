"""One empty loopback database with temporary test credentials and no cloud connection."""

import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

HOST = "127.0.0.1"
TENANT = "01JC3Z6V8W9X0Y1Z2A3B4C5D6E"


def available_port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


@contextmanager
def database(server):
    with tempfile.TemporaryDirectory(prefix="image-check-") as folder:
        root = Path(folder)
        token = secrets.token_hex(40)
        auth = root / "fixture.json"
        auth.write_text(json.dumps({"tokens": [{"token": token, "tenants": [TENANT]}]}))
        auth.chmod(0o600)
        port = available_port()

        def post(route, body, *, guest=False):
            conn = HTTPConnection(HOST, port, timeout=20)
            try:
                headers = {"Content-Type": "application/json"}
                if not guest:
                    headers["Authorization"] = "Bearer " + token
                conn.request(
                    "POST",
                    f"/v1/tenants/{TENANT}/vector/{route}",
                    json.dumps(body, allow_nan=False),
                    headers,
                )
                response = conn.getresponse()
                payload = response.read()
                if guest:
                    if response.status not in (401, 403):
                        raise ValueError(f"Unexpected guest status {response.status}")
                    return response.status
                if not 200 <= response.status < 300:
                    raise ValueError(f"Unexpected {response.status} at {route}")
                if route.endswith("/topk"):
                    return json.loads(payload)
            finally:
                conn.close()

        cmd = [
            str(server),
            "--addr",
            f"{HOST}:{port}",
            "--dir",
            str(root / "store"),
            "--auth-file",
            str(auth),
        ]
        env = {
            "HOME": folder,
            "TMPDIR": folder,
            "PATH": os.environ["PATH"],
            "RUST_MIN_STACK": "8388608",
            "TOKIO_WORKER_THREADS": "2",
        }
        with (root / "run.log").open("wb") as log:
            process = subprocess.Popen(cmd, env=env, cwd=root, stdout=log, stderr=log)
            try:
                for _ in range(300):
                    if process.poll() is not None:
                        raise RuntimeError(
                            "The local test server stopped during startup"
                        )
                    try:
                        with socket.create_connection((HOST, port), timeout=1):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise TimeoutError("The local test server did not start")
                yield post
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
