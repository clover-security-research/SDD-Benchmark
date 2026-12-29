"""Container entrypoint: print one "container_check" JSON line, then exec the agent command.

The line becomes the first line of the agent's transcript, so every run records proof that it ran
inside a container: /.dockerenv present, the container id (from the mount table), and whether the
paths in $SSD_HIDDEN_PATHS (the dataset with its answer keys, the outputs folder) are visible.

Infra v4: if $SSD_SETUP is set (the Zulip image: "zulip"), /opt/ssd/setup.sh runs first in the working directory,
its output in $SSD_SETUP_LOG, and a second line {"type": "env_setup", ...} records its exit code and duration.
The agent starts either way (a failed setup is recorded, not fatal).
"""
import json
import os
import re
import subprocess
import sys
import time

container_id = ""
try:
    with open("/proc/self/mountinfo") as f:
        m = re.search(r"/containers/([0-9a-f]{64})/", f.read())
        container_id = m.group(1) if m else ""
except OSError:
    pass
hidden = [p for p in os.environ.get("SSD_HIDDEN_PATHS", "").split(os.pathsep) if p]
print(json.dumps({
    "type": "container_check",
    "in_container": os.path.exists("/.dockerenv"),
    "container_id": container_id,
    "container_name": os.environ.get("SSD_CONTAINER_NAME", ""),
    "image": os.environ.get("SSD_CONTAINER_IMAGE", ""),
    "cwd": os.getcwd(),
    "uid": os.getuid(),
    "hidden_paths_visible": {p: os.path.exists(p) for p in hidden},
}), flush=True)
setup = os.environ.get("SSD_SETUP")
if setup:
    log_path = os.environ.get("SSD_SETUP_LOG") or "/tmp/ssd_env_setup.log"
    start = time.time()
    with open(log_path, "w") as log:
        code = subprocess.run(["/opt/ssd/setup.sh"], stdout=log, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL).returncode
    print(json.dumps({"type": "env_setup", "setup": setup, "exit_code": code,
                      "duration_s": round(time.time() - start, 1), "log": log_path}), flush=True)
os.execvp(sys.argv[1], sys.argv[1:])
