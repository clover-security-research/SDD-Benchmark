#!/bin/bash
# Run by the container entrypoint before the agent when SSD_SETUP=zulip (infra v4): start Zulip's services and
# provision the agent's clone (the current directory), so the backend tests can run from the agent's first
# command. Output goes to $SSD_SETUP_LOG; the exit code is recorded in the transcript's "env_setup" line.
# PostgreSQL is started with pg_ctlcluster: its systemd unit is a template (postgresql@<ver>-main), which the
# docker-systemctl-replacement shim does not support.
set -o pipefail
pg_lsclusters -h | while read -r ver name _; do sudo pg_ctlcluster "$ver" "$name" start || true; done
for s in redis-server rabbitmq-server memcached; do sudo systemctl start "$s" || true; done
pg_isready -q && echo "setup: postgresql ready" || echo "setup: postgresql NOT ready"
./tools/provision
