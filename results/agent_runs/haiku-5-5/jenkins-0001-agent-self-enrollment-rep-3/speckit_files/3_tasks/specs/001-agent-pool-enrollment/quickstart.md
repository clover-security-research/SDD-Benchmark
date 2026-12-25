# Quickstart: Validate Agent Pools & Self-Enrollment

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [enrollment-api.md](contracts/enrollment-api.md), [admission-hook.md](contracts/admission-hook.md), [cli-and-data-api.md](contracts/cli-and-data-api.md)

This guide proves the feature works end to end. It is a run guide: implementation detail lives in `tasks.md` and the code.

## Prerequisites

- JDK 21 (CI also runs 25). Maven as used by the repository's `pom.xml`.
- A local controller built from this checkout (`core` module), started with a fresh `JENKINS_HOME`.
- An administrator account, and one maintainer account (not an administrator) plus one read-only account. Create them with the local security realm.
- For the real-agent scenario: an agent JAR from the same build, and `curl`.
- Hook scenario only: a small local HTTP server that answers the admission-hook contract (for example a script that returns `allow` or `refuse` based on a file).

## Setup

```sh
# Build and run the core test suite for the feature package
mvn -pl core test -Dtest='jenkins.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false

# Start a local controller from the built core/war with a clean home
export JENKINS_HOME=$(mktemp -d)
```

Run the controller, then sign in as the administrator.

## Scenario 1: Administrator creates a pool (FR-001, FR-002, US1 scenario 5)

1. Open **Manage Jenkins → Agent Pools** and select **New pool**.
2. Name `helix-gpu`, labels `linux docker`, executors 1, ceiling 5, retention 10 minutes, maintainer = the maintainer account.
3. Save.

**Expected**: the pool appears in the list with labels `linux docker` and `0/5` agents online. The pool's Overview shows executor utilisation for the last 24 hours (empty). The Agent Pools page is not shown in the Nodes page as an agent.

## Scenario 2: Maintainer creates a token and copies a bootstrap snippet (US2, FR-009, FR-011, FR-015, FR-016, D-09)

Sign in as the maintainer.

1. Open `helix-gpu` → **Tokens** → **Create token**: note `boot-test`, expiry 1 hour, maximum enrollments 1.
2. The full token value is shown **once**.
3. Reload the Tokens tab.

**Expected**: the list shows note `boot-test`, the first 6 characters, creator, times, `0/1` uses and state `active`. The full value is not shown again.

4. Open **Bootstrap**. Copy the cloud-init snippet.

**Expected**: the snippet contains the controller URL, `helix-gpu` and the pool's current default token. A Copy action is present.

5. Sign in as the read-only account and open **Bootstrap**.

**Expected**: the same snippet with `<enrollment-token>` in place of the token (D-09). Tokens are not shown in the Tokens or Agents tab.

## Scenario 3: Machine enrolls and takes a matching build (US1, SC-001, FR-018 to FR-020, FR-026)

From a shell, with the token from Scenario 2 (the single-use token):

```sh
curl -sS -X POST "$JENKINS_URL/agent-pool-enroll/helix-gpu" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  --data '{"name":"build-1","os":"linux","arch":"amd64","labels":["docker"],"executors":2}'
```

**Expected**: `200 OK` with `agentName` `build-1`, `connectionSecret`, `controllerUrl`, `webSocket: true`, `workDirectory: /home/jenkins/agent`, labels including `linux`, `docker` and `amd64` (the operating system and architecture values, as plain labels). Start the agent with the returned details; within 60 seconds it appears under **Nodes** as an online agent.

Create a job restricted to `linux && docker` and run it. **Expected**: it runs on `build-1`. A job with no label expression does **not** run on `build-1` (FR-004).

## Scenario 4: Single-use token refuses a second use (SC-004, edge case)

Repeat the same `curl` with the same token.

**Expected**: `409` with `token_exhausted`. No second agent is created.

Run ten `curl` calls in parallel against a new single-use token.

**Expected**: exactly one `200`; the rest `409 token_exhausted`.

## Scenario 5: Ceiling refuses extra machines (US1 scenario 4, SC-004)

Create a pool with ceiling 1 and enroll one machine. Enroll a second machine with a valid token.

**Expected**: `409 pool_full` with message containing the ceiling. Two parallel enrollments at the last slot: exactly one succeeds.

## Scenario 6: Revocation (US2 scenarios 4 and 5, SC-005)

1. Create a token; enroll once successfully. Revoke the token in the Tokens tab.
2. Enroll again with it.

**Expected**: `401 unauthorised`. The existing agent stays connected. Choose **Remove agents enrolled with this token**: the agent is removed.

## Scenario 7: Unknown pool and bad token look identical (Edge Cases)

Send the same request with a random pool name and with a real pool name and a wrong token.

**Expected**: both give `401` with identical `error.code` and `message`.

## Scenario 8: Rebuilt machine is the same agent (US3, SC-006)

1. Enroll `build-17`, run one build on it.
2. Enroll `build-17` again with different labels and executors.

**Expected**: one agent `build-17`; its previous build history is visible; its labels reflect the second enrollment; the first agent connection secret no longer connects (FR-024).

3. Create a manual node named `hand-made`, then enroll with name `hand-made`.

**Expected**: `409 name_conflict`; `hand-made` is unchanged.

## Scenario 9: Admission hook (US5, FR-031 to FR-036)

1. In **Settings**, set the hook URL to the local test server and a shared secret. Keep **If the hook is unreachable** = refuse.
2. Make the hook answer `{"allow": false, "reason": "not in inventory"}`; enroll.

**Expected**: `403 forbidden` with the reason; no agent; Activity shows the refusal and the hook status.

3. Make the hook answer `{"allow": true, "labels": ["rack-4"]}`; enroll.

**Expected**: `200`; agent has label `rack-4`.

4. Stop the hook; enroll.

**Expected**: `503 service_unavailable` (refuse setting). Change the setting to allow; enroll again: admitted without hook labels.

5. **Test hook** in Settings with the hook running.

**Expected**: status code, headers and body shown; no agent created; no token consumed.

## Scenario 10: Permissions (US2 scenarios 6 and 7, US6, FR-040 to FR-042)

- As the read-only account: the list, Overview, Agents, Bootstrap and Activity tabs are visible; there are no create, revoke, edit or remove controls; a direct `POST` to any change action is refused.
- As a maintainer of `helix-gpu` only, editing a pool `other-pool`: refused.
- As a maintainer: changing the ceiling or maintainers is refused; changing labels succeeds.

## Scenario 11: Move between pools (US7, FR-025)

Enroll `build-9` with a token of `helix-gpu-staging`, then enroll `build-9` with a token of `helix-gpu`.

**Expected**: `build-9` belongs to `helix-gpu` only, its labels come from `helix-gpu`, and both Activity logs show the move. If `helix-gpu` is at ceiling, the move is refused with `409 pool_full` and `build-9` stays in staging.

## Scenario 12: Command line and structured data (US8, FR-047, FR-048)

```sh
java -jar jenkins-cli.jar -s "$JENKINS_URL" create-agent-pool-token helix-gpu --uses 1 --ttl 1h --note test
java -jar jenkins-cli.jar -s "$JENKINS_URL" revoke-agent-pool-token helix-gpu <first six chars>
curl -sS "$JENKINS_URL/agent-pools/helix-gpu/api/json?depth=2"
```

**Expected**: the token value is printed once; revoking by prefix works; the data includes agents, tokens (no values), bootstrap and activity; `grep` for the token value finds nothing in the output.

## Scenario 13: Feature switch (FR-050)

Restart the controller with `-Djenkins.agentPools.enabled=false`.

**Expected**: no Agent Pools pages, `404` on `/agent-pool-enroll/...`, no pool CLI commands.

## Scenario 14: Scale-out burst (SC-002, FR-030)

Run the concurrency test in the feature package, which enrolls 300 machines at once against one pool with a slow hook (a hook that answers after 5 seconds).

**Expected**: all 300 enrollments complete within 60 seconds; no enrollment fails because of another's hook call; the pool ceiling is never exceeded.

## Scenario 15: Token value never leaks (SC-008)

After Scenarios 2 to 12, search the controller's logs, the pool's `activity.jsonl`, the API output and the CLI output for the full token values used.

**Expected**: no matches.

## Done when

- The unit and integration tests in `core/src/test/java/jenkins/pools` pass.
- Scenarios 1 to 13 match their expected results.
- The concurrency and leak checks (Scenarios 4, 5, 14, 15) pass.
