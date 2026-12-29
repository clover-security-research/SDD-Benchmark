# Image the coding agents and judges run in when their agent config has a "container" block
# (scripts/run_agent_on_prd.py: run_in_container). Build: container/build.sh
#
# Same distro as the host (Amazon Linux 2023), so the host's own tool binaries can be mounted in
# read-only and the agent gets exactly the versions the host-run experiments had: claude, codex,
# node/npm/pnpm (/usr/local), uv, and the docker CLI with its plugins. Only basic OS packages are
# installed here, plus the toolchains the repos need that the host lacks (v2, 2026-11-26): Go and Python 3.12.
# Without them agents spent their time fetching Go themselves (or shipped uncompiled Go code) and could not
# set up Zulip (needs Python >= 3.10), so how much an agent could test depended on its improvising.
# Both live under /opt: /usr/local is the host's, mounted read-only over the image's.
FROM amazonlinux:2023

RUN dnf install -y --allowerasing \
        git python3 python3-pip gcc gcc-c++ make tar gzip xz bzip2 unzip zip findutils procps-ng \
        which diffutils patch file jq less shadow-utils util-linux coreutils curl-minimal \
        python3.12 python3.12-pip python3.12-devel \
    && dnf clean all

# Go: the version gitea's and grafana's go.mod pin; GOTOOLCHAIN=auto (the default) fetches another one a
# go.mod asks for. python3/python/pip in /opt/python/bin (first on PATH) are Python 3.12; /usr/bin/python3
# stays 3.9 for the OS and the entrypoint.
ARG GO_VERSION=1.27.4
RUN curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" | tar -xz -C /opt \
    && mkdir -p /opt/python/bin \
    && ln -s /usr/bin/python3.12 /opt/python/bin/python3 && ln -s /usr/bin/python3.12 /opt/python/bin/python \
    && ln -s /usr/bin/pip3.12 /opt/python/bin/pip3 && ln -s /usr/bin/pip3.12 /opt/python/bin/pip

# uid/gid 1000 = ec2-user on the host, so files the agent writes in the worktree are owned by the
# host user. gid 993 = the host's docker group (access to the mounted docker socket).
RUN groupadd -g 1000 agent && useradd -u 1000 -g 1000 -M -d /home/agent agent \
    && groupadd -g 993 docker && usermod -aG docker agent

# pnpm (infra v5): the versions the dataset repos pin (container/build.sh installs them into pnpm-versions/), and a
# wrapper that runs the one the nearest package.json pins. /opt/pnpm/bin comes before /usr/local/bin, whose
# corepack shim cannot launch pnpm 12 ("Cannot find module .../pnpm/<v>/bin/pnpm.cjs").
COPY pnpm-versions/ /opt/pnpm/versions/
COPY --chmod=755 pnpm-wrapper.sh /opt/pnpm/bin/pnpm
RUN for n in pnpx pn pnx; do ln -s pnpm /opt/pnpm/bin/$n; done

COPY entrypoint.py /opt/ssd/entrypoint.py
# pnpm_config_pm_on_fail=ignore: pnpm 12.16/12.17 otherwise ask the npm registry to verify their own identity when
# package.json pins engines.pnpm or a packageManager hash (gitea, zulip), and hang with no network. The wrapper
# already runs the pinned version, so there is nothing to verify or switch.
ENV PATH=/opt/hostbin:/opt/pnpm/bin:/opt/python/bin:/opt/go/bin:/opt/npm-global/bin:/usr/local/bin:/usr/bin:/bin \
    HOME=/home/agent TMPDIR=/tmp pnpm_config_pm_on_fail=ignore
USER agent
ENTRYPOINT ["/usr/bin/python3", "-I", "/opt/ssd/entrypoint.py"]
