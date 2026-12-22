# Quickstart & Validation Guide: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-self-enrollment` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end to end. Wire formats are in [contracts/](./contracts/); entities and rules in [data-model.md](./data-model.md). It contains no implementation code.

## Prerequisites

- JDK 21 (or 25), Maven 3.9+, `curl`, `jq`; Docker (optional, for scenario 6).
- Build once from the repository root:

  ```sh
  mvn -am -pl war,bom -Pquick-build clean install
  ```

## A. Automated validation

| Command (repository root) | Proves |
|---|---|
| `mvn -pl core test -Dtest='jenkins.agentpools.**'` | unit rules: name normalisation, labels/protected labels, token hashing/expiry/prefix, throttle, allow-list matching, hook answer parsing, activity compaction |
| `mvn -pl test test -Dtest='jenkins.agentpools.**'` | integration: enrollment API (all status codes), permission matrix UI/CLI/HTTP, CLI commands, InboundAgent WebSocket connection + label routing, returning/rebuilt agents, pool moves, hook (fake HTTP server), retention, restart persistence, feature flag |
| `mvn -pl test test -Dtest=AgentPoolConcurrencyTest` | SC-002/SC-003: 300 and 1,000 concurrent enrollments, ceiling 250/300, slow hook (8 s) parallelism |
| `mvn spotless:check` and `mvn -pl core -am verify -DskipTests` (SpotBugs) | repository quality gates |

Expected: all green; concurrency test reports `violations=0`.

## B. Manual end-to-end run

1. **Start a development controller**

   ```sh
   mvn -pl war hpi:run
   ```

   Open `http://localhost:8080/jenkins/`, complete setup, set **Manage Jenkins → System → Jenkins URL** to `http://localhost:8080/jenkins/`. In the built-in user database, create the users `admin`, `lead` and `reader`. Install *Matrix Authorization Strategy*, give `admin` Overall/Administer, and give `lead` and `reader` Overall/Read only. The built-in user database has no groups, so this guide names `lead` as a maintainer directly. Group maintainers are covered by the integration tests.

2. **Create a pool (US-2)** — as `admin`: *Manage Jenkins → Agent Pools → New pool*: name `helix-gpu`, labels `gpu`, ceiling `40`, maintainer `lead`.
   Expected: pool listed with `0/40`, Tokens tab shows one default token.

3. **Create a token (US-3)** — as `lead`:

   ```sh
   export JENKINS_URL=http://localhost:8080/jenkins/
   TOKEN=$(java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth lead:<api-token> \
           create-enrollment-token helix-gpu --uses 2 --ttl 1h --note quickstart)
   ```

   Expected: one line with the token on stdout. `--ttl 0` → exit code 3 and the allowed-lifetimes message.

4. **Enroll a machine (US-1)**

   ```sh
   curl -sS -X POST "${JENKINS_URL}agent-pools-enroll/helix-gpu" \
        -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
        -d '{"hostname":"ip-10-4-17-22","os":"linux","arch":"amd64","labels":["docker","cuda12"]}' | tee enroll.json
   ```

   Expected `200` body per [enrollment-api.md](./contracts/enrollment-api.md#success-response--200-ok); node `ip-10-4-17-22` visible under *Nodes* with labels `amd64 cuda12 docker gpu linux`.

5. **Connect and build**

   ```sh
   curl -sSO "${JENKINS_URL}jnlpJars/agent.jar"
   java -jar agent.jar -url "$JENKINS_URL" -name "$(jq -r .name enroll.json)" \
        -secret "$(jq -r .secret enroll.json)" -webSocket -workDir /tmp/agent-work
   ```

   Create a Freestyle job restricted to `gpu && cuda12` → runs on the agent. A job with no label expression → never runs there. (With the Pipeline plugins installed, `node('gpu && cuda12') { … }` behaves the same.)

6. **Bootstrap snippet (US-4)** — as `lead`, open *Bootstrap*, copy the **systemd** or **cloud-init** snippet into a fresh VM or `docker run -it eclipse-temurin:21 bash` (systemd: run its script part). Expected: the machine appears online within 60 s (SC-001). As an Overall/Read-only user the same tab shows `<ENROLLMENT_TOKEN>`.

7. **Refusals (US-1 #3–#5)** — repeat step 4 with: a random token → `401 unauthorized`; the token a third time → `409 token_used_up`; 21 bad tokens within a minute → `429 throttled` with `Retry-After`. No new nodes; token `uses` unchanged by failures.

8. **Returning machine (US-5)** — stop the agent; enroll again with the same hostname and labels `["docker","node20"]`. Expected: same node, build history intact, labels updated, no `-2` node. Enroll with hostname set to the name of a manually created node (create `mac-sign-01` as `admin` first) → response name is `helix-gpu-xxxxxxxx`, Activity shows `NAME_COLLISION`, `mac-sign-01` unchanged. Enroll while the agent is online → `409 name_in_use`.

9. **Admission hook (US-6)** — as `admin`, add `localhost:9999` to *Agent Pools → Settings → Allowed hook destinations*. Run a tiny local responder (for example `python3 -m http.server`-style script that answers `{"allow": true, "labels": ["rack-b4"]}` for hostnames starting with `ok-` and `{"allow": false, "reason": "not in CMDB"}` otherwise). As `lead`, set the hook URL to `http://localhost:9999/check`, press *Test hook* → status, headers and body shown. Enroll `ok-1` → label `rack-b4`; `bad-1` → `403 forbidden` "not in CMDB". Stop the responder → `503 hook_unavailable` (refuse mode). Set the URL to `http://169.254.169.254/` as `lead` → save rejected.

10. **Retention (US-8)** — set retention to 1 minute, kill the agent process; after ~1–2 minutes the node is gone and Activity shows `AGENT_REMOVED (retention)`. Repeat with *Keep* set → node stays. `remove-pool-agent helix-gpu mac-sign-01` → exit 3, nothing removed.

11. **Permissions (US-2 #2–#3)** — as `lead`, ceiling and maintainers fields are read-only; as a user who is not a maintainer, `create-enrollment-token helix-gpu` → exit 6, `POST …/createToken` → 403, Tokens tab → 403.

12. **Read API (US-7)** — as a read-only user: `curl -u reader:<api-token> "${JENKINS_URL}manage/agent-pools/helix-gpu/api/json?depth=1"`. Expected: agents, bootstrap with placeholder, activity, `tokens` absent, no hook secret or response bodies.

13. **Restart** — restart the controller (`Ctrl-C`, re-run step 1). Pools, tokens with use counts, memberships and Activity are intact.

14. **Feature flag** — restart with `MAVEN_OPTS=-Djenkins.agentpools.enabled=false mvn -pl war hpi:run`. Expected: no Agent Pools links, `/manage/agent-pools/` and `/agent-pools-enroll/helix-gpu` → 404, `list-agent-pools` → unknown command; the enrolled agent still listed as a node.

## Success-criteria mapping

| SC | Validated by |
|---|---|
| SC-001 | B6 (manual timing), integration test `EnrollAndBuildTest` |
| SC-002 / SC-003 | `AgentPoolConcurrencyTest` |
| SC-004 | `AgentPoolPermissionsTest`, B11 |
| SC-005 | `AgentPoolSecurityTest` (non-pool takeover, secret disclosure, reserved labels, token/hook body exposure), B8, B9, B12 |
| SC-006 | `ReturningAgentTest` (10 re-enrollments) |
| SC-007 | product analytics after release (not testable in CI) |

## Validation record and deviations

Recorded during `/speckit-implement` (T099).

**Section A (automated)** — run offline against the locally installed snapshot:

| Suite | Result |
|---|---|
| `mvn -pl core test -Dtest='jenkins.agentpools.**'` | 56 unit tests green |
| `mvn -pl test test -Dtest='jenkins.agentpools.**'` | 82 integration and CLI tests green (17 classes) |
| `AgentPoolConcurrencyTest` | 3/3 green. 1,000 requests: `violations=0` (300 enrolled, 700 `token_used_up`, nodes = uses = 300). 300 concurrent enrollments finished in ≈ 11 s (SC-002 budget 60 s). Ceiling 250 held exactly (250 × 200, 50 × `pool_full`). **Not met here:** the SC-002 latency target (p95 ≤ 500 ms) — measured p95 under these all-at-once bursts was 7–10 s on a shared, non-reference test host. The latency is queueing on the single enrollment lock and node persistence during the burst. It still needs measuring on the 8-vCPU reference controller with a realistic arrival rate. |
| `mvn spotless:check`, `mvn -pl core verify -DskipTests` | green (Checkstyle, SpotBugs, access-modifier checks) |

**Section B (manual)** — no interactive browser or second machine was available, so B1–B14 were exercised through the integration tests that drive the same URLs, CLI commands and agent connection (`InboundAgentExtension`, WebSocket):
B2/B11 `AgentPoolAdminTest`, `AgentPoolPermissionsTest`; B3 `CreateEnrollmentTokenCommandTest`; B4/B5/B7 `EnrollAndBuildTest`; B6 `BootstrapTabTest`; B8 `ReturningAgentTest`; B9 `AdmissionHookTest`; B10 `RetentionTest`, `RemovePoolAgentCommandTest`; B12 `AgentPoolApiTest`; B13 `AgentPoolPersistenceTest`; B14 `AgentPoolsDisabledTest`.

**Deviations from this guide and from tasks.md**

- The slow-hook (8 s) parallelism check lives in `AdmissionHookTest.slowHookDoesNotSerialiseEnrollments`, not in `AgentPoolConcurrencyTest`.
- The link from a pool agent's node page back to its pool is contributed by `AgentPoolComputerActionFactory` (a `TransientComputerActionFactory`) instead of `PoolAgent/sidepanel-extra.jelly`, because `Slave` has no side-panel extension point.
- Bootstrap snippets are generated in `BootstrapSnippets` (Java, with POSIX-shell, PowerShell and YAML quoting) and the `snippets/*.jelly` views only render them escaped.
- No pool-specific `Permission` is registered; maintainer checks use `AgentPool.hasMaintainerAccess()` and report Overall/Administer in access-denied errors.
- Disconnecting an inbound agent closes its channel; like the standard *Disconnect* action, the agent process may reconnect by itself.
- A `303` answer from the hook is treated as unreachable (only 301/302/307/308 are followed), because following it would turn the POST into a GET.
- With `jenkins.agentpools.enabled=false`, `/agent-pools-enroll/` stays registered and answers 404 itself (an unknown URL would be 403 for anonymous callers when security is on).
- `built-in` and `master` are always protected labels, besides the labels and names of every non-pool node.
