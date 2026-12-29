#!/bin/sh
# Build the Zulip agent image (infra v4): see Dockerfile. Context = evaluation/container (for entrypoint.py)
# plus zulip-src/, a git archive of the dataset's Zulip base commit.
set -e
cd "$(dirname "$0")/.."
BASE=3ed5a54415180957a108e987d3c59c7bed15147d   # base_commit of every zulip-* sample in dataset/
rm -rf zulip-src && mkdir zulip-src
git -C ../repos/zulip archive "$BASE" | tar -x -C zulip-src
docker build -f zulip/Dockerfile -t ssd-agent-zulip:v1 .
rm -rf zulip-src
