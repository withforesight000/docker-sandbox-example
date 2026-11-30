import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib


def shell_path(config):
    return config.get("shell_environment_policy", {}).get("set", {}).get("PATH")


def apply_edits(edits):
    messages = (
        {
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "sandbox-provision", "version": "1"}},
        },
        {"method": "initialized"},
        {"id": 2, "method": "config/batchWrite", "params": {"edits": edits}},
    )
    requests = "".join(json.dumps(message) + "\n" for message in messages)
    with subprocess.Popen(
        ["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as server:
        server.stdin.write(requests)
        server.stdin.flush()
        for line in server.stdout:
            response = json.loads(line)
            if "id" in response and "error" in response:
                raise SystemExit("Codex rejected a configuration request")
            if response.get("id") == 2 and "result" in response:
                return
        raise SystemExit("Codex closed before confirming the configuration update")


home = Path.home()
config_file = Path(os.environ.get("CODEX_HOME") or home / ".codex") / "config.toml"
current = tomllib.loads(config_file.read_text()) if config_file.exists() else {}
overrides = tomllib.loads(sys.stdin.read())
edits = [
    {"keyPath": key, "value": value, "mergeStrategy": "upsert"}
    for key, value in overrides.items()
]

data_home = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
mise_data = Path(os.environ.get("MISE_DATA_DIR") or data_home / "mise")
shims = str(mise_data / "shims")
path = shell_path(overrides) or shell_path(current) or os.environ["PATH"]
updated_path = ":".join([shims, *(entry for entry in path.split(":") if entry != shims)])
if updated_path != shell_path(current) or shell_path(overrides) is not None:
    edits.append({
        "keyPath": "shell_environment_policy.set.PATH",
        "value": updated_path,
        "mergeStrategy": "replace",
    })

if edits:
    apply_edits(edits)
