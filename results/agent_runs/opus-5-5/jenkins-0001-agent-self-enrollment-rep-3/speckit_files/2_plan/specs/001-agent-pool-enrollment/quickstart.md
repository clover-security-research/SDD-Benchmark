# Quickstart & Validation Guide: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pool-enrollment` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end. Wire formats are in [contracts/](./contracts/) and entity rules in [data-model.md](./data-model.md). This guide does not repeat them.

## Prerequisites

- JDK 21 and Maven 3.9+, as for any core build (see `CONTRIBUTING.md`).
- `curl` and `jq` on the machine that plays the enrolling agent. For Q13, an HTTP server you can script, such as `python3 -m http.server` with a small handler, or any mock server.
- A configured **Jenkins URL** (Manage Jenkins → System). Enrollment returns `503 root_url_not_configured` without it.

## Build and run

```bash
# full build of core + war (skip slow checks while iterating)
mvn -am -pl war,bom -Pquick-build clean install

# run a dev controller at http://localhost:8080/jenkins/
mvn -pl war hpi:run
```

## Automated tests

```bash
# unit tests (no controller): name normalisation, label policy, request validation,
# destination policy, reservations, rate limiter
mvn -pl core test -Dtest='jenkins.agents.pools.**'

# integration tests with JenkinsRule (enrollment over HTTP, permissions, CLI, API, WebSocket connect,
# concurrency, hook, retention, rotation, feature switch)
mvn -pl test test -Dtest='jenkins.agents.pools.**'

# static checks used by CI
mvn -pl core spotless:check spotbugs:check
```

The `test` module integration tests must cover every scenario below. The scenario IDs (Q1…Q16) should appear in the test method Javadoc so that coverage can be traced.

## Manual end-to-end scenarios

Set up a shell for the rest of this guide:

```bash
URL=http://localhost:8080/jenkins/
CLI="java -jar jenkins-cli.jar -s $URL -webSocket -auth admin:admin"
```

### Q1 – Create a pool (US2-1, US2-5)

1. As admin, open **Manage Jenkins → Agent Pools → New pool**.
2. Create `arcadia-linux` with these settings:
   - labels `linux docker`
   - allowed labels `linux docker node* amd64 arm64 cuda*`
   - ceiling `3`
   - retention `1`
   - maintainer group `arcadia-build`

   **Expected**: the list shows `arcadia-linux 0/3`. The Tokens tab shows one *default* token.
3. Try to create pools named `../x` and `My Pool`. **Expected**: both are rejected with a validation message.

### Q2 – Create a token and enroll (US1-1, US3-1, US3-2, US3-6)

```bash
TOKEN=$($CLI create-enrollment-token arcadia-linux --uses 2 --note "quickstart")
curl -sS -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"hostname":"build-17","os":"linux","arch":"amd64","labels":["node20"]}' \
  "${URL}agent-enrollment/arcadia-linux" | tee resp.json
```

**Expected**:

- HTTP 201. The fields match [enrollment-api.md](./contracts/enrollment-api.md).
- `labels` is `linux docker node20 amd64`.
- `url` equals the configured root URL.
- `$CLI list-agent-pools` shows `0/3`. The agent counts against the ceiling but is not online yet.
- The Tokens tab and `api/json?depth=1` show only the 6-character prefix and created expiry = created + 24 h.
- Activity names the note `quickstart`, the prefix, and `admin`.

### Q3 – Connect and build (US1-1, US1-2, FR-034)

```bash
jq -r .secret resp.json > secret && chmod 600 secret
curl -sSO "${URL}jnlpJars/agent.jar"
java -jar agent.jar -url "$(jq -r .url resp.json)" -name "$(jq -r .name resp.json)" \
  -secret @secret -webSocket -workDir "$(mktemp -d)" &
```

**Expected**:

- `build-17` is online under **Nodes** within seconds (SC-001).
- A Freestyle job restricted to `linux && node20` runs on it.
- A job with no label expression never runs on it.

### Q4 – Uniform refusals (US1-3, FR-024, edge cases)

Send each of these and compare the bodies:

- a random token
- a revoked token (`$CLI revoke-enrollment-token arcadia-linux <prefix>`)
- a token from another pool
- the request to pool `nope`

**Expected**: each one returns a byte-identical `401 {"error":"unauthorized",…}`.

Then check the other refusal cases:

| Request | Expected |
|---|---|
| `?token=…` in the query string | `400 token_in_url` |
| 65 KB body | `400 invalid_request` |
| label `a&&b` | `400 invalid_request` |
| `executors: 0` | `400 invalid_request` |
| `executors: 99` | `400 invalid_request` |
| more than 10 bad attempts in a minute | `429` with `Retry-After`, plus Activity `SOURCE_BLOCKED` |

### Q5 – Ceiling, single-use race, executors default (US1-4, US1-5, US1-6, SC-002)

- Enroll until the pool has 3 agents. **Expected**: the next new name gets `409 pool_full`.
- With a `--uses 1` token, fire two enrollments in parallel (`curl … & curl … & wait`). **Expected**: one gets 201 and the other `409 token_used_up`.
- An enrollment without `executors` gets the pool's `executorsPerAgent`.
- **Load test** (automated, `@Tag("slow")`): 300 parallel enrollments into a pool with ceiling 250 using a 200-use token.
  - **Expected**: exactly 200 succeed. Token `used == 200`. No duplicate nodes. All requests finish in under 60 s.
  - p95 latency without a hook is under 500 ms (SC-003). Report the measured p95 in the test log.

### Q6 – Bootstrap visibility (US4-1, US4-2, FR-013, FR-014)

1. As a maintainer, open **Bootstrap**. Each of the four snippets contains the root URL, `arcadia-linux` and the default token, and sends it only in an `Authorization` header.
2. Run the systemd or cloud-init snippet on a disposable VM or container. **Expected**: it enrolls and connects.
3. As a read-only user, open **Bootstrap** and fetch `/agent-pools/arcadia-linux/api/json?depth=2`. **Expected**: `<ENROLLMENT_TOKEN>` appears, and neither the default token value nor its prefix appears anywhere, including the page source.

### Q7 – Default token rotation (US4-3, FR-010)

The automated test advances time through an injectable clock and runs `DefaultTokenRotationWork`.

**Expected**:

- a new default token exists and is shown in the snippets
- the old one still enrolls until it expires
- Activity has `TOKEN_ROTATED`

### Q8 – Allowed labels (US5-1, US5-2, US5-3, FR-022)

- Enroll `gpu-1` reporting `cuda11 docker release-signing`. **Expected**: it gets `cuda11 docker` plus the pool labels, and Activity has `LABELS_DROPPED [release-signing]`.
- Take it offline and re-enroll it reporting `cuda12`. **Expected**: it has `cuda12` and no longer has `cuda11`.
- As a maintainer, add pool label `release-signing`. **Expected**: the save is rejected.

### Q9 – Returning machines and name protection (US6-1, US6-2, US6-3, US6-5, SC-007)

- Stop the agent from Q3 and re-enroll `build-17`. **Expected**:
  - `200` with `status: reused`
  - still one node
  - the secret is the same as before
  - the ceiling count did not increase
- While `build-17` is online, enroll `build-17` again. **Expected**: `409 agent_already_connected`, and the online agent is not affected.
- Re-enroll with `build/17` and with `build_17`. **Expected**: both resolve to `build-17`.
- As admin, create a permanent node `mac-sign-01` by hand. Enroll with `name` or `hostname` `mac-sign-01`. **Expected**: `409 name_conflict`, no `secret` in the response, and the node's config is unchanged (compare `config.xml` before and after).

### Q10 – Moves between pools (US6-4, US6-5, FR-021)

1. Create `helix-gpu-staging` with promotion target `helix-gpu`.
2. Enroll `gpu-3` in staging and take it offline.
3. Enroll it with a `helix-gpu` token. **Expected**: `200 status: moved`, the agent has the `helix-gpu` labels, and Activity in both pools records the move.
4. Remove the promotion target and repeat the move in the opposite direction. **Expected**: `409 name_conflict`.

### Q11 – Maintainer vs admin vs reader (US2-2, US2-3, SC-005)

Set up three users:

- `alice`, a member of `arcadia-build` with Overall/Read
- `bob`, with Overall/Read only
- an admin

**Expected**:

- **alice** can create and revoke tokens, edit labels, retention and hook, set Keep, and remove agents of this pool through the UI, CLI and HTTP.
- **alice** gets 403 when changing ceiling, maintainers, allowed labels, max executors or promotion targets, and cannot touch other pools.
- **bob** gets 403 or CLI exit 6 for every mutating action, sees no Tokens tab, and sees no token metadata in the API.
- `remove-pool-agent arcadia-linux mac-sign-01` exits `3` and the node is untouched.

### Q12 – Former maintainer's tokens (edge case)

Remove `alice` from `arcadia-build`. **Expected**:

- alice can no longer manage the pool
- tokens she created still work
- the Tokens tab flags those tokens

### Q13 – Admission hook (US7, FR-027 – FR-030)

1. As admin, add your hook host to **Manage Jenkins → Security → Agent pool hook destinations**.
2. For local testing only, start the controller with `-Djenkins.agents.pools.DestinationPolicy.allowLoopbackForTesting=true`.
3. Check the following:

| Hook behaviour or setting | Expected |
|---|---|
| answers `{"allow":true,"labels":["rack-b4"]}`, with `rack-b4` allowed | agent gets `rack-b4` |
| answers `{"allow":false,"reason":"not in CMDB"}` | `403` with that reason, plus Activity |
| sleeps for 11 s, pool set to `REFUSE` | `503 hook_unavailable` |
| sleeps for 11 s, pool set to `ALLOW` | joins, plus Activity `HOOK_BYPASSED` |
| hook URL `http://169.254.169.254/`, `http://127.0.0.1/` (without the test flag), or a host not on the list | rejected on save and on Test |
| hook redirects to another host, or HTTPS→HTTP | hook failure |
| **Test hook** | shows status, latency and decision. For a non-JSON answer it also shows an excerpt of at most 2 KB. It never shows headers |
| a shared secret on an `http://` URL | rejected. With `https`, requests carry `X-Jenkins-Pool-Signature` and never the secret itself |

4. Concurrency (automated): one machine's hook call blocks for 10 s while 50 other enrollments run. **Expected**: the others' latency is unchanged (SC-004).

### Q14 – Retention, Keep and removal (US9, FR-031, FR-032, US3-3)

- Kill an agent. **Expected**: it is removed about 1 minute later (retention = 1) with Activity `AGENT_REMOVED (retention)`.
- Mark another agent Keep and kill it. **Expected**: it stays.
- Revoke a token. **Expected**: agents enrolled with it stay connected, and *Remove agents enrolled with this token* removes only those agents.
- The Agents tab shows these columns: name, status, labels, executors, enrolled at, token note, image fact, last build.

### Q15 – Pool deletion (US2-4, FR-006)

Delete `arcadia-linux` with agents, tokens and one hand-made node present.

**Expected**:

- all of the pool's tokens are revoked (enrollment returns 401)
- the pool's agents are disconnected and removed
- the hand-made node remains

An enrollment that is in progress during deletion (automated, using a hook latch) leaves no orphan node.

### Q16 – Feature switch (FR-039)

Restart with `-Djenkins.agentpools.enabled=false`.

**Expected**:

- `/agent-pools/` and `/agent-enrollment/x` return 404
- there is no Manage Jenkins entry, dashboard link or Nodes button
- `list-agent-pools` reports "No such command"
- existing former pool agents are still listed under Nodes and still connect

## Security notes for reviewers

- **Name-derived secrets**: inbound agent secrets are derived from the node name, which is existing Jenkins behaviour. The name-protection rules (research R-07) are what keep a token holder from getting a hand-made node's secret. Q9 must stay green.
- **Deleted and re-created names**: a pool agent that is removed and later re-created with the same name has the same secret. This is pre-existing behaviour for all inbound agents and is out of scope.
- **Hook destinations and DNS rebinding**: the destination check resolves DNS immediately before each call. Some DNS-rebinding risk remains, and it is bounded by the admin-approved host list (research R-10).
