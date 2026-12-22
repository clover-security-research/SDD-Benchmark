# Quickstart: Validating Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Plan**: [plan.md](./plan.md)

This guide shows how to check the feature end to end. Request and response shapes are in
[contracts/](./contracts/); entities and rules are in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9+, Node/Yarn per `CONTRIBUTING.md`, `curl`, `jq`.
- A development controller started with a root URL set:
  ```bash
  mvn -am -pl war,bom -Pquick-build clean install
  mvn -pl war hpi:run          # http://localhost:8080/jenkins/
  ```
  In *Manage Jenkins → System*, set the Jenkins URL. Enable security with `MockAuthorizationStrategy`-equivalent
  matrix settings: user `admin` (Administer), user `lena` (Overall/Read only), user `dev` (Overall/Read only).

## Automated checks

```bash
# Unit tests (name/label/token/URL guard/gate concurrency/throttle)
mvn -pl core -Plight-test test -Dtest='jenkins.agents.pools.*Test'

# Functional tests (JenkinsRule: enrollment, permissions, CLI, API, hook, retention, feature flag)
mvn -pl test test -Dtest='jenkins.agents.pools.*Test'

# Formatting and frontend
mvn spotless:check && yarn lint && yarn test
```
Expected: all green. The `EnrollmentGateConcurrencyTest` runs 300 parallel reservations and checks the ceiling and
token uses are never exceeded (SC-002); `EnrollmentConcurrencyTest` checks that a 10 s stub hook adds ≤ 1 s to other
enrollments (SC-004).

## Manual scenarios

### 1. Enroll a machine and build (US1, SC-001)
1. As `admin`, open `/agent-pools/`, create `helix-gpu`: labels `gpu linux-gpu`, ceiling `40`, permitted patterns
   `gpu linux-gpu cuda* docker node*`, maintainers `lena`.
2. Tokens tab → create a 24 h token with 5 uses; copy the value once.
3. Enroll and start the agent:
   ```bash
   TOKEN=jpe_...; J=http://localhost:8080/jenkins
   R=$(curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
        -d '{"hostname":"ip-10-4-17-22","os":"linux","arch":"amd64","labels":["docker","cuda12"]}' \
        "$J/agent-pool-enroll/helix-gpu")
   echo "$R" | jq .        # name, secret, url, webSocket:true, workDir
   curl -sO "$J/jnlpJars/agent.jar"
   java -jar agent.jar -url "$(jq -r .url <<<"$R")" -name "$(jq -r .name <<<"$R")" \
        -secret "$(jq -r .secret <<<"$R")" -webSocket -workDir /tmp/agent
   ```
4. Expected: agent `ip-10-4-17-22` online on `/computer/` and in the pool's Agents tab, labels
   `gpu linux-gpu docker cuda12 linux amd64`. A Freestyle job restricted to `gpu && linux` runs on it; a job with no
   label never does. With the Pipeline plugins installed, `node('gpu && linux') { sh 'hostname' }` runs on it too.

### 2. Refusals (US1 4–6, US5, FR-029)
| Action | Expected |
|---|---|
| Bad token / unknown pool | `401 invalid_token`, identical bodies |
| Ceiling reached (set ceiling = current count) | `409 pool_full` |
| Single-use token reused | `409 token_used_up` |
| `"name":"built-in"` or the name of a manual node | `409 name_conflict` |
| `"hostname":"built-in"` with no `name` | admitted under a generated `helix-gpu-xxxxxxxx` name |
| Name of a connected pool agent | `409 name_in_use` |
| 25 bad tokens from one host | `429 throttled` after the threshold; a valid token from the same host still succeeds |

### 3. Maintainer without Administer (US2, SC-005)
As `lena`: create/revoke tokens and edit labels/hook/retention on `helix-gpu` → succeed. Submit a crafted
`configSubmit` changing `ceiling` → 400, nothing saved. `java -jar jenkins-cli.jar -auth lena:… remove-pool-agent helix-gpu
<manual-node>` → exit 3, node untouched. Open another pool's `tokens` URL → 403.

### 4. Bootstrap visibility (US3)
As `lena`: Bootstrap shows four snippets with the token. As `dev`: placeholder `<ENROLLMENT_TOKEN>`; confirm with
`curl -s -u dev:… $J/agent-pools/helix-gpu/bootstrap | grep -c jpe_` → `0`, and same for `api/json?depth=1`.

### 5. Re-enroll and move (US5, SC-007)
Stop the agent, enroll again with the same hostname → same node, build history kept, no `-2` node. Create
`helix-gpu-staging` allowing move destination `helix-gpu`; enroll `gpu-07` there, stop it, enroll with a `helix-gpu`
token → node now in `helix-gpu`, Activity of both pools shows the move.

### 6. Admission hook (US6)
Loopback hosts such as `localhost` are always refused, so run a stub hook on another reachable host (e.g. a container
`hook.test.internal:8000`). As `admin`, add `hook.test.internal:8000` to *Security → Agent pools → Permitted hook hosts*.
Set the pool hook URL; *Test hook* shows status, latency, decision and ≤ 2 KB body. Expected outcomes: allow + `rack-b4`
label; deny → `403 not in CMDB`; stub stopped → `503` (policy REFUSE) / admitted (policy ALLOW).
Saving `http://169.254.169.254/` or `http://127.0.0.1:8080/` → refused, no request sent.

### 7. Retention (US8)
Set retention to 1 minute, enroll two agents, mark one *Keep*, stop both. After ~90 s only the *Keep* agent remains;
Activity shows `AGENT_REMOVED` by `retention`.

### 8. Feature flag (FR-047)
Restart with `-Djenkins.agentpools.enabled=false`: `/agent-pools/` → 404, enrollment endpoint → 404, CLI commands absent,
existing pool agents still listed on `/computer/`.

## Deviations recorded during implementation

The manual walkthrough (§1–§8 on `mvn -pl war hpi:run`) could not be run interactively in the implementation
environment, and the Pipeline plugins are not available there. The automated functional tests listed above cover
§1–§8 instead; the Pipeline `node('gpu && linux')` check remains a manual step for reviewers. Differences from this
document found while implementing:

- §1: the Bootstrap, Tokens and Settings pages use a one-column layout with a tab bar; there is no side panel.
- §1: enrolled agents use the pool's remote root (default `/home/jenkins/agent`, `C:\jenkins\agent` on Windows). Set a
  writable *Remote root directory* in the pool settings when trying this locally as a non-root user.
- §6: the functional tests use a loopback stub hook through a test-only switch
  (`HookUrlGuard.allowLoopbackForTests`); a running controller always refuses loopback hook URLs as described.
- §8: the long help of the CLI commands is in `jenkins/agents/pools/Messages.properties`, not in per-command
  `help.properties` files.
