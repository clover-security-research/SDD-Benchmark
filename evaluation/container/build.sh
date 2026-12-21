#!/bin/sh
# Build the agent container image (tag used by agent configs' "container": {"image": ...}).
set -e
cd "$(dirname "$0")"

# pnpm (infra v5): the exact versions the dataset repos pin in package.json "packageManager", installed with the
# host's npm into the build context (the image has no node at build time; node comes from the host's /usr/local at
# run time) and copied to /opt/pnpm/versions/<version>. The host's corepack (0.34) cannot launch pnpm 12 (it looks
# for bin/pnpm.cjs, which pnpm 12 no longer ships), so `pnpm` failed in every container up to infra v4.
# container/pnpm-wrapper.sh picks the version per project. Add a version here when a repo pins a new one.
PNPM_VERSIONS="11.10.0 12.16.1 12.17.0 12.21.0"   # plane, zulip, gitea, grafana (at the dataset's base commits)
rm -rf pnpm-versions && mkdir -p pnpm-versions
for v in $PNPM_VERSIONS; do
  npm install --no-audit --no-fund --loglevel=error --prefix "pnpm-versions/$v" "pnpm@$v"
  test "$("pnpm-versions/$v/node_modules/.bin/pnpm" --version)" = "$v"
done

docker build -t ssd-agent:v2 .  # v2: + Go 1.27.4, Python 3.12 (v1 kept for the record); infra v5: + pnpm versions
