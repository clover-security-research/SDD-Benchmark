# Quickstart: Validate Agent Pools & Self-Enrollment

This guide defines end-to-end checks for the implementation. It is a run guide; implementation details are in [data-model.md](data-model.md) and [contracts/enrollment-api.md](contracts/enrollment-api.md).

## Prerequisites

- A Jenkins controller built from this checkout, running with security enabled and configured for HTTPS.
- The implementation's system property enabled (or unset, using its documented default).
- An administrator, a non-admin pool maintainer, and a read-only user for permission checks.
- A controller-reachable test machine with Java and the standard Jenkins agent JAR.
- A test admission endpoint if exercising hook behavior.

Build and run the focused Jenkins test suite from the repository root:

```sh
mvn -pl war -am -DskipTests install
mvn -pl test -am -Dtest='*AgentPool*Test,*MachineEnrollmentRequestTest' -Dsurefire.failIfNoSpecifiedTests=false test
```

## Create a pool and verify delegated permissions

1. As an administrator, create a pool with a URL-safe name, maximum size, labels, default executors/work directory, and a non-admin maintainer.
2. As the maintainer, open Agent Pools and verify access to pool settings and token operations.
3. As a read-only user, verify the pool name, description, labels, online count, ceiling, and utilization are visible. Verify token details and mutation controls are not returned by UI or API.
4. Attempt a settings mutation as a non-maintainer; expect authorization denial. Verify that administrator-only ceiling changes and pool deletion are denied to a maintainer.

## Enroll and connect an agent

Create a short-lived test token from the pool Tokens view or `agent-pool-token-create`; keep its one-time value out of shell history and logs. Submit a request using the contract:

```sh
curl --fail-with-body --silent --show-error \
  --request POST "https://jenkins.example.net/agentPools/build-linux/enroll" \
  --header "Authorization: Bearer ${POOL_ENROLLMENT_TOKEN}" \
  --header 'Content-Type: application/json' \
  --data '{"name":"worker-17","hostname":"worker-17.example.net","os":"linux","architecture":"amd64","labels":["gpu"],"executors":2,"facts":{"image":"ci-worker:2026.12"}}'
```

Expected: HTTP 201 and JSON containing `name`, `secret`, `controllerUrl`, `webSocket: true`, `workDirectory`, and combined `labels`. Start the standard Jenkins agent client using those returned connection values. Confirm the node is visible in the normal Nodes experience, appears in the pool Agents view, and can run a job whose label expression matches it. Confirm the enrollment secret is not shown in pool/API views or server logs.

Re-submit the request with the same resolved name and verify HTTP 200, stable node identity, refreshed labels/executors, and preserved build history/workspace statistics. Change the name to a manually created node's name and verify a refusal with no changes to that node. Enroll the same pool-owned agent with a destination pool token and verify it moves without creating a duplicate and that both Activity views contain the move.

## Verify capacity, token limits, and independent admission

1. Set a small pool ceiling and a token maximum use count. Enroll to the ceiling, then verify another new identity receives the documented 409 capacity response. Re-enroll an existing member while full and verify it succeeds without adding a slot.
2. Make concurrent successful submissions up to and beyond the remaining token uses and pool capacity. Confirm exactly the allowed number commit and that uses/capacity never exceed their limits.
3. Configure a test hook with an allow decision and extra label, then verify enrollment includes the label and Activity records hook status/latency. Configure explicit refusal and verify 403 plus the reason in the event. Make the required hook time out and verify the default refusal policy returns 503.
4. Delay one admission response while sending independent enrollments; confirm unrelated requests complete without waiting for the delayed hook, subject to final capacity.

The reference performance run should submit 300 concurrent unique enrollments to one adequately sized pool and measure completion within 60 seconds. Run the no-hook latency measurement separately and report the 95th percentile against the 500 ms target.

## Verify token lifecycle, activity, and retention

- Create a token and confirm its full value is returned only once; subsequent views show prefix, note, creator, times, use count, and revocation action.
- Revoke it and verify another request is rejected immediately while an already connected agent remains connected. Use “remove agents” and verify only members enrolled using that token are removed.
- Confirm the default token rotates one day before expiry, Bootstrap uses the new token, and the predecessor remains usable through its own expiry.
- Disconnect a member, verify it is retained until its offline deadline, mark another offline member to keep, and verify only the unkept expired member is removed.
- Generate more than 5,000 pool events and verify the most recent 5,000 remain. Check failure events retain no more than the first 2 KB of hook response data and contain no token secret.

## Verify API, CLI, and feature disablement

- Query `GET /agentPools/api/json` as a read-only user and verify summaries; query detailed responses as a maintainer and verify the permission-filtered agent/activity/bootstrap fields.
- Run `agent-pool-list`, `agent-pool-token-create`, `agent-pool-token-revoke`, and `agent-pool-agent-remove` through the Jenkins CLI. Repeat with a principal lacking pool access and expect non-zero status without state changes.
- Start Jenkins with `-Djenkins.agents.pools.disabled=true`. Verify Agent Pools navigation/pages, API, CLI operations, scheduled work, and enrollment are unavailable and no new agent is created.

## Test coverage map

See [contracts/enrollment-api.md](contracts/enrollment-api.md) for request fields, HTTP status mapping, JSON fields, permissions, and CLI names. See [data-model.md](data-model.md) for state, persistence, and consistency invariants. Unit/integration coverage should include malformed input, token states, collision protection, parallel capacity/use enforcement, hook policy/timeout, permission parity across surfaces, persistence/reload, token rotation, retention, and normal node scheduling/history.

## Implementation routes and CLI examples

Pool summaries are available at `GET /agentPools/api/json`; authorized detail is at `GET /agentPools/{poolId}/api/json`. The management views are `/agentPools/{poolId}/`, `/agents/`, `/tokens/`, `/bootstrap/`, `/activity/`, and `/configure/`. The public enrollment route is `POST /agentPools/{poolId}/enroll` and accepts a bearer token in the `Authorization` header.

The corresponding CLI command forms are:

```sh
java -jar jenkins-cli.jar -s https://jenkins.example.net/ agent-pool-list -format json
java -jar jenkins-cli.jar -s https://jenkins.example.net/ agent-pool-token-create build-linux -note 'worker group' -ttl 24h -max-uses 20
java -jar jenkins-cli.jar -s https://jenkins.example.net/ agent-pool-token-revoke build-linux TOKEN_ID
java -jar jenkins-cli.jar -s https://jenkins.example.net/ agent-pool-agent-remove build-linux worker-17
```

The token-create command prints the bearer value once on stdout and token metadata on stderr. The token is scoped to the named pool and expires after the selected `1h`, `24h`, or `7d` lifetime. Input parsing is covered by `MachineEnrollmentRequestTest`; run the focused Jenkins tests with:

```sh
mvn -pl war -am -DskipTests install
mvn -pl test -am -Dtest='*AgentPool*Test,*MachineEnrollmentRequestTest' -Dsurefire.failIfNoSpecifiedTests=false test
```
