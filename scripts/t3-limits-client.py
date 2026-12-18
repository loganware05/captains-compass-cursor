"""Isolated localhost client. stdout is restricted to fixed outcome codes."""
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys


def request(providers):
    from websockets.sync.client import connect

    home = Path.home() / ".t3"
    runtime = home / "userdata/server-runtime.json"
    cli = home / "bin/t3"
    for path in (home, runtime.parent, runtime, cli.parent, cli):
        info = path.lstat()
        if info.st_uid != os.getuid() or info.st_mode & 0o022 or stat.S_ISLNK(info.st_mode):
            raise PermissionError
    config = json.loads(runtime.read_text())
    port = config["port"]
    if config["host"] != "127.0.0.1" or type(port) is not int or not 0 < port < 65536:
        raise PermissionError
    os.kill(config["pid"], 0)
    # Pin the local socket before issuing a credential. No proxies or redirects.
    with socket.create_connection(("127.0.0.1", port), timeout=2) as sock:
        token = subprocess.check_output(
            [cli, "auth", "session", "issue", "--scope", "orchestration:read",
             "--ttl", "30s", "--label", "NorthStar quota", "--token-only"],
            env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
            stderr=subprocess.DEVNULL, timeout=4, text=True).strip()
        if not token or any(c.isspace() for c in token):
            raise PermissionError
        with connect(f"ws://127.0.0.1:{port}/ws?orchestrationProtocol=2", sock=sock,
                     additional_headers={"Authorization": "Bearer " + token},
                     proxy=None, open_timeout=2, close_timeout=1, max_size=65536) as ws:
            pending = {}
            for i, provider in enumerate(providers):
                pending[str(i+1)] = provider
                payload = dict(instanceId=provider, limitsOnly=True, fresh=False)
                ws.send(json.dumps(dict(_tag="Request", id=str(i+1), tag="server.refreshProviders",
                                        payload=payload, headers=[])) + "\n")
            while pending:
                for line in ws.recv(timeout=6).splitlines():
                    response = json.loads(line)
                    key = response.get("requestId")
                    if response.get("_tag") == "Exit" and key in pending:
                        ok = response["exit"]["_tag"] == "Success"
                        print(pending.pop(key), "accepted" if ok else "refused", flush=True)


if __name__ == "__main__":
    providers = sys.argv[1:]
    if (os.environ.get("COMPASS_T3_USAGE_ENABLED") != "1" or not providers
            or not set(providers) <= {"cursor", "antigravity"} or len(set(providers)) != len(providers)):
        sys.exit(2)
    try:
        request(providers)
    except ImportError:
        sys.exit(3)
    except (PermissionError, subprocess.CalledProcessError):
        sys.exit(4)
    except (TimeoutError, subprocess.TimeoutExpired):
        sys.exit(5)
    except Exception:
        sys.exit(6)
