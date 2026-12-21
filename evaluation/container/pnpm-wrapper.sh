#!/bin/sh
# pnpm / pnpx / pn / pnx in the agent image (infra v5), installed as /opt/pnpm/bin/<name>, ahead of the host's
# corepack shims in /usr/local/bin on PATH. Runs the pnpm version that the nearest package.json (from the current
# directory up) pins in "packageManager": "pnpm@<version>[+sha...]", from /opt/pnpm/versions/<version>. If none is
# pinned, or the pinned one is not in the image, it runs the newest installed version (and says so on stderr when a
# pinned version is missing). Versions are installed by container/build.sh.
name=$(basename "$0")
root=/opt/pnpm/versions
want=
d=$PWD
while :; do
  if [ -f "$d/package.json" ]; then
    want=$(sed -n 's/.*"packageManager"[[:space:]]*:[[:space:]]*"pnpm@\([0-9][0-9.]*\).*/\1/p' "$d/package.json" | head -n 1)
    [ -n "$want" ] && break
  fi
  [ "$d" = / ] && break
  d=$(dirname "$d")
done
if [ -z "$want" ] || [ ! -x "$root/$want/node_modules/.bin/$name" ]; then
  [ -n "$want" ] && echo "pnpm: pnpm@$want is not installed in this image; using the newest installed version" >&2
  want=$(ls "$root" | sort -V | tail -n 1)
fi
exec "$root/$want/node_modules/.bin/$name" "$@"
