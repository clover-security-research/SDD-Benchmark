# Quickstart: Validating Agent Pools

Shapes and codes are in [contracts/](contracts/); fields are in [data-model.md](data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, `curl`, `jq`
- A second host or container for the hook stub. Loopback is always blocked, even for tests.

## Build and automated checks

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core test -Dtest='jenkins.agents.pools.*Test'
mvn -am -pl test install -DskipTests
mvn -pl test test -Dtest='jenkins.agents.pools.*Test,WebSocketAgentsTest,JNLPLauncherTest'
yarn lint && yarn test
mvn spotless:check
```

Expected: all pass, and the existing inbound agent tests pass unchanged.

## Setup

1. Run `mvn -pl war hpi:run`, finish setup, and set the Jenkins URL.
2. Create user `mia` with only Overall/Read, and user `dev` with only Overall/Read.
3. As administrator, create hand-made nodes `mac-sign-01` and `mac-sign-02` with label `release-signing`.
4. Create pool `helix-gpu`: ceiling 5, maintainer `mia` (user), permitted labels `gpu` and `cuda*`.
5. As `mia`, set the pool label to `gpu` and create a token with 5 uses.

```sh
export J=http://localhost:8080/jenkins
read -rs TOKEN
printf 'Authorization: Bearer %s\n' "$TOKEN" > token.hdr && chmod 600 token.hdr
enroll() { curl -sS -w '\n%{http_code}\n' -H @token.hdr -H 'Content-Type: application/json' -d "$2" "$J/agent-pools/$1/enroll"; }
```

## Scenarios

**1. Enroll and build (US1, US5)**

`enroll helix-gpu '{"name":"build-17","os":"linux","arch":"amd64","labels":["cuda12","release-signing"]}'` → 200. Start `agent.jar` with the result. Expect:

- labels `gpu cuda12 linux amd64`, and `release-signing` shown as dropped;
- a job restricted to `cuda12` runs there; a job with no label does not, even with 0 executors on the built-in node.

**2. Protection (US2)**

| Request | Expect |
|---|---|
| `{"name":"MAC-SIGN-01"}` | 403 `name_not_allowed`; node unchanged |
| `{"name":"release-signing"}` | 403 `name_not_allowed` |
| `{"name":"b2","labels":["docker release-signing"]}` | 200, label dropped |
| Bad token to `helix-gpu`, and to `no-such-pool` | Identical 401 responses |
| `{"name":"build-17"}` while it is online | 409 `agent_online` |

Stop `build-17` and enroll it again: the old secret gives 401 from `check-connection` and cannot connect; the new one works. The secrets of `mac-sign-*` have not changed.

**3. Delegation (US3)**

- As `mia`: manage tokens and agents; changing the ceiling gives 403; adding pool label `release-signing` is explained and rejected.
- As `dev`: Tokens and Settings are refused, Bootstrap shows the placeholder, and `api/json?depth=2` has no `tokens` or `settings`.
- `create-enrollment-token helix-gpu --ttl 0` fails and names the 7-day maximum.

**4. Moves (US6)**

Create `helix-gpu-staging`, enroll `stage-1` there, keep it offline, then enroll it with a `helix-gpu` token. Expect 403. Add `helix-gpu` to the staging pool's destinations and repeat: 200, with entries in both Activity tabs.

**5. Hook (US7)**

Run a stub on the second host that can allow, refuse, wait 15 seconds, redirect, and return bad JSON.

- Before its private address is approved: *Test hook* reports it blocked and the stub receives nothing. After approval: it works.
- Check each outcome in [admission-hook.md](contracts/admission-hook.md), with both *unreachable* settings for the waiting case.
- `http://127.0.0.1/`, `http://169.254.169.254/` and a redirect to either are never contacted.
- Revoke the token while the stub waits 5 seconds, then allows: 401, no agent.

**6. Limits and load (US8)**

`AgentPoolLoadTest` sends 300 simultaneous enrollments to a ceiling of 300, then 50 to a pool with one place, then 300 where the hook is slow for some. Expect all 300 within 60 seconds, exactly one success, and no delay for unaffected machines or for a page request made meanwhile.

**7. Bootstrap (US4)**

Copy each snippet unmodified to a clean matching host. Expect the agent online. Reboot: it returns and the token's use count does not change. Remove the agent in Jenkins: the machine enrolls again. `ps` never shows the token or secret.

**8. Retention, restart and switch (US10, FR-061)**

- Retention 1 minute: an offline agent goes, one marked *Keep* stays, and a connected agent marked temporarily offline stays.
- Restart the controller: pools, tokens and secrets survive, and offline agents get a full minute from startup.
- Restart with `-Djenkins.agentpools.enabled=false`: `/agent-pools/` is 404, the CLI commands are absent, and an enrolled agent still connects.
