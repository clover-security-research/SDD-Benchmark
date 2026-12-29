# Image for agents working on Zulip PRDs (infra v4). Zulip's dev setup (tools/provision) supports only
# Debian/Ubuntu/Fedora, so on the Amazon Linux image (../Dockerfile) agents could not run the backend tests:
# 18 of the 315 final runs (2026-11-29) ran none, and which models got tests running depended on improvising.
#
# Ubuntu 24.04 with Zulip's own recipe for dev containers (tools/setup/dev-vagrant-docker/Dockerfile): the
# docker-systemctl-replacement shim so PostgreSQL, Redis, RabbitMQ and memcached run without systemd, and
# passwordless sudo (provision installs packages and manages services). tools/provision is run here at build
# time on the dataset's Zulip base commit (every Zulip PRD uses the same one), so the apt packages, services,
# databases and the uv / pnpm / emoji caches are in the image. The runner (scripts/run_agent_on_prd.py) then
# runs ./tools/provision again in the agent's own clone before the agent starts (container/zulip/setup.sh):
# with warm caches that only recreates .venv, node_modules and var/ (gitignored, so not in the patch).
#
# Host tools: unlike the main image, the host's /usr/local is NOT mounted over this image's (Zulip installs its
# pinned node and uv in /usr/local/bin); claude comes from /opt/hostbin, codex from /opt/npm-global.
# Build: container/zulip/build.sh (needs the zulip clone in evaluation/repos/zulip).
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install --no-install-recommends -y \
        ca-certificates curl git locales sudo python3 jq less file unzip zip xz-utils procps \
    && echo "C.UTF-8 UTF-8" > /etc/locale.gen && locale-gen \
    && rm -rf /var/lib/apt/lists/*

# docker-systemctl-replacement, pinned as in Zulip's dev-vagrant-docker Dockerfile. Diverted at /usr/bin (Ubuntu 24.04
# is usr-merged and systemd, pulled in later by PostgreSQL, ships /usr/bin/systemctl). RabbitMQ's node name is pinned
# to rabbit@localhost: by default it follows the hostname, which differs in every container.
RUN curl -fLsS --retry 3 --output-dir /bin \
        -O 'https://raw.githubusercontent.com/gdraheim/docker-systemctl-replacement/v1.7.1097/files/docker/systemctl3.py' \
        -O 'https://raw.githubusercontent.com/gdraheim/docker-systemctl-replacement/v1.7.1097/files/docker/journalctl3.py' \
    && printf '5f5a47f321c7a8881dfd01f774106dc4012d664bee238eada86a7112674fea93  /bin/systemctl3.py\n16a52fe484d7c0fca464c82a56de58980440362942482c0d1fbc424e69f8f833  /bin/journalctl3.py\n' | sha256sum -c \
    && chmod +x /bin/systemctl3.py /bin/journalctl3.py \
    && dpkg-divert --local --add --rename /usr/bin/systemctl && ln -s /bin/systemctl3.py /usr/bin/systemctl \
    && dpkg-divert --local --add --rename /usr/bin/journalctl && ln -s /bin/journalctl3.py /usr/bin/journalctl \
    && ln -nsf /bin/true /usr/sbin/policy-rc.d \
    && mkdir -p /etc/rabbitmq && echo 'NODENAME=rabbit@localhost' > /etc/rabbitmq/rabbitmq-env.conf

# uid/gid 1000 = ec2-user on the host (files in the worktree stay the host user's); gid 993 = host docker group.
# Ubuntu 24.04 ships a uid-1000 "ubuntu" user: remove it first.
RUN userdel -r ubuntu 2>/dev/null; groupdel ubuntu 2>/dev/null; \
    groupadd -g 1000 agent && useradd -u 1000 -g 1000 -m -d /home/agent -s /bin/bash agent \
    && groupadd -g 993 docker && usermod -aG docker agent \
    && echo 'agent ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/agent && chmod 440 /etc/sudoers.d/agent \
    && echo 'Defaults:agent !requiretty, env_keep += "PATH"' >> /etc/sudoers.d/agent

# Provision Zulip at the dataset's base commit (build context zulip-src/ = git archive of that commit).
COPY --chown=agent:agent zulip-src /tmp/zulip-build
USER agent
WORKDIR /tmp/zulip-build
RUN git init -q && git add -A && git -c user.email=b@b -c user.name=build commit -qm base \
    && ./tools/provision \
    && sudo rm -rf /tmp/zulip-build/* /tmp/zulip-build/.[!.]* \
    && sudo find /tmp -mindepth 1 -maxdepth 1 -exec rm -rf {} +
WORKDIR /

USER root
COPY entrypoint.py /opt/ssd/entrypoint.py
COPY zulip/setup.sh /opt/ssd/setup.sh
RUN chmod 755 /opt/ssd/setup.sh
ENV PATH=/opt/hostbin:/usr/local/bin:/opt/npm-global/bin:/usr/bin:/bin \
    HOME=/home/agent TMPDIR=/tmp LANG=C.UTF-8
USER agent
ENTRYPOINT ["/usr/bin/python3", "-I", "/opt/ssd/entrypoint.py"]
