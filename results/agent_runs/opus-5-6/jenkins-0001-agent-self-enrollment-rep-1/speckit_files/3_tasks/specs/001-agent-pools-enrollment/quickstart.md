# Quickstart: validating Agent Pools & Self-Enrollment

Proves the feature end to end once implemented. Formats: [enrollment](contracts/enrollment-api.md), [hook](contracts/admission-hook.md), [CLI](contracts/cli.md), [pages and API](contracts/web-and-read-api.md).

## Prerequisites

JDK 21 or 25, Maven (version in `CONTRIBUTING.md`), `curl`, `jq`.

```sh
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME=/tmp/pools-home java -jar war/target/jenkins.war
```

In the setup wizard set the Jenkins URL to `http://localhost:8080/`. Create users `maint` and `reader` with Overall/Read only. As administrator create pool `demo`: ceiling 2, labels `linux`, allowed labels `linux`, `cuda*`, maintainer user `maint`.

## Automated checks

```sh
mvn -pl core test -Dtest='jenkins.agents.pools.*Test'
mvn -pl test test -Dtest='jenkins.agents.pools.*Test,NodesTest,WebSocketAgentsTest,JNLPLauncherTest'
mvn spotless:check && yarn lint
```

Expected: all pass, including the unchanged node and inbound-agent tests.

## Manual scenarios

### 1. Enroll and build (Story 1)

As `maint`, create a token with 2 uses (create further ones as the scenarios use them up), then:

```sh
umask 077; printf 'Authorization: Bearer %s' "$TOKEN" > auth
curl -sS -H @auth -H 'Content-Type: application/json' \
  -d '{"name":"m1","os":"linux","labels":["cuda12","release-signing"]}' \
  http://localhost:8080/agent-pools/demo/enroll > m1.json
jq -r .secret m1.json > secret
curl -sSO http://localhost:8080/jnlpJars/agent.jar
java -jar agent.jar -url http://localhost:8080/ -name m1 -secret @secret -webSocket -workDir /tmp/m1
```

Expected: `droppedLabels` is `["release-signing"]`; `m1` is online with `cuda12` and `linux`; a job restricted to `cuda12` runs there; a job without a label never does.

### 2. Name protection (Story 5)

| Do | Expect |
|---|---|
| Enroll `m1` again while connected | 409 `name_conflict`; `m1` undisturbed |
| Create permanent agent `mac-sign-01` by hand, enroll that name, then `MAC-SIGN-01` | 409 both times, node unchanged |
| Give a non-pool node the label `release-signing`, enroll that name | 409 |
| Stop the agent, enroll `m1` again, reconnect with the **old** secret | New secret returned; old one refused |
| Remove `m1`, create it by hand, connect with the enrollment secret | Refused |

### 3. Limits and tokens

| Do | Expect |
|---|---|
| Enroll a third machine | 409 `pool_full` |
| Wrong token, revoked token, unknown pool | Byte-identical 401 bodies |
| `create-enrollment-token demo --ttl 0` | Exit code 2, no token |

### 4. Delegation (Story 2)

As `maint`, submit `limitsSubmit`, and `configSubmit` with a `ceiling` field: 403 both times. As `reader`, open Bootstrap and `/agent-pools/demo/api/json?depth=2`: placeholder only, no `tokens`, no sensitive Activity fields.

### 5. Hook (Story 6)

Run a stub on `localhost:9999` that can allow, refuse, sleep and redirect. Before `http://127.0.0.1:9999` is approved, saving it is refused and the stub sees no request. Once approved, check each row of the outcomes table in the hook contract.

### 6. Retention and switching off (Story 8)

Set retention to 1 minute and stop an agent: removed within about 2 minutes, unless *Keep* is set. Restart with `-Djenkins.agentpools.enabled=false`: `/agent-pools/` is 404, existing agents still connect with their enrollment secret and not with the name-derived one.

### 7. Snippets (Story 3)

Paste each of the four snippets unchanged on a matching machine, reboot it, and confirm it returns. While it runs, `ps -ef` must show neither token nor secret. This needs real Linux, Windows and Kubernetes hosts and an HTTPS controller; it is not covered by the automated tests.

## Load check (FR-054, FR-055)

On an 8 vCPU controller run `AgentPoolLoadTest` (excluded from the normal build, start it explicitly):

| Case | Pass |
|---|---|
| 300 simultaneous enrollments, no hook, ceiling 250 | Exactly 250 succeed, done in 60 s, 95% within 500 ms |
| 300 waiting on a 10 s hook, 100 into another pool | 95% of the 100 within 500 ms; page loads ≤ 10% slower |
