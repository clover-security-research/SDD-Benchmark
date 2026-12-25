# Validation after implementation

Use an isolated Jenkins home, JDK 21, Maven and the build prerequisites in CONTRIBUTING.md. These proposed test classes will be added during implementation. Run from the checkout root.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -am -Dtest='AgentPool*Test' -Dsurefire.failIfNoSpecifiedTests=false test
export JENKINS_HOME="$(mktemp -d)"
mvn -pl war hpi:run
```

Configure a reachable HTTPS reverse proxy with WebSocket support and matching Jenkins URL including context path. Prepare an administrator, two distinct maintainer groups and a Read-only account. Use the [interfaces](contracts/interfaces.md) and [state transitions](data-model.md) as expected results.

## Delegation and boot

1. Confirm an empty list. Create helix-gpu with ceiling 40 and a second pool with different owners. Assign Helix, add gpu and reserve signing for administrators. Verify immediate editing and rejection of direct ceiling, assignment and cross-pool edits. Compare reader and operator pages and both depth-one exports. Check deeper exports and logs for secret disclosure.
2. Set JENKINS_URL to the configured root without trailing slash and CLI_AUTH to a protected Jenkins CLI authentication file path. Run as Helix with shell tracing off.

```sh
curl -fsS "$JENKINS_URL/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
pool_cli() { java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth "@$CLI_AUTH" "$@"; }
pool_cli list-agent-pools
umask 077
token_file="$(mktemp)"
pool_cli create-enrollment-token helix-gpu --uses 1 --lifetime 1h --note trial > "$token_file"
```

3. Prepare Linux cloud-init and systemd hosts, a Kubernetes worker and a Windows service host with Java, HTTPS trust and the tools listed by each snippet. Queue matching Freestyle and Pipeline builds on a test controller with Pipeline available, plus unrestricted work. Boot each copied template independently using unique names. Substitute the issued token for one trial. Expect ordinary online Nodes and a matching build within 60 seconds per boot. Verify unrestricted work never runs there. Confirm token attribution and first-build timing.
4. Revoke an active default using its unique displayed prefix with `pool_cli revoke-enrollment-token helix-gpu PREFIX`. Confirm the channel survives, old enrollment fails and new copies work. Verify targeted bulk removal skips members since re-enrolled under another token. Run `pool_cli remove-pool-agent helix-gpu NAME` with a remaining member name. Remove the temporary token file.

## Harness and acceptance runs

- Use a fake clock to exercise rotation at day six, overlap, expiry, revocation, restart, utilization with zero online time and 5,001 events. Verify exactly 5,000 remain and every retained success has an issuer and token reference.
- Rebuild an offline host with changed capabilities at capacity. Verify stable history and workspace, obsolete labels removed, use incremented and membership unchanged. Check online continuity, normalized collisions, manual and cloud nodes, reserved labels and implicit names. Attempt a move before and after source approval. Inject write failures and restart at journal boundaries. Verify either complete transfer with both events or intact source.
- Use a local explicitly approved HTTP fixture for allow with rack-b4, explicit denial, invalid JSON, redirects, proxy and timeout. Compare test and live masking. Confirm test consumes nothing, denial beats fail-open and unavailable inventory defaults to 503. Pause approval while revoking, expiring, lowering capacity or deleting. Expect no stale acceptance.
- Synchronize simultaneous requests at last use and last slot separately. Require one success and one corresponding 409, no excess uses or members. On eight vCPUs issue 300 concurrent eligible requests to one empty pool with ceiling 300 and unlimited default. Measure client start to complete response. Require all 300 within 60 s and p95 below 500 ms without inventory. Repeat with one ten-second delayed decision and verify independent completions before it returns.
- Disconnect three hosts, mark one Keep and reconnect another before ten minutes. Only the third should retire. Confirm Activity, membership and ordinary Computer permission behavior. Restart with JVM option `-Djenkins.agentpools.enabled=false`, verify hidden surfaces, blocked admission and suspended automation, then re-enable and verify persisted records. Delete an occupied pool and confirm only its members and credentials are removed.
- Record each beta lead's unassisted issue-to-retirement walkthrough and request-to-available times. Check median below two minutes by May 2027. Compare monthly tickets at LTS plus six months against the pre-release average and count migrated baseline Swarm users at one year. Targets are a 50% reduction and 30% migration respectively.

## Follow-up measurement records

Use pseudonymous lead and controller IDs. Record timings in UTC. Leave outcomes blank until observed. Freeze the pre-release ticket period and Swarm cohort before rollout. Count distinct baseline users once, using the same definition of active users at both dates.

| Beta lead | Request UTC | Available UTC | Elapsed seconds | Issued unaided | Retired unaided | Blocker |
|---|---|---|---|---|---|---|

Report median elapsed seconds and unaided completion rate in May 2027. The timing target is under 120 seconds.

| Controller | LTS date | Baseline months | Monthly ticket counts | Baseline mean | Month six count | Reduction |
|---|---|---|---|---|---|---|

Reduction equals one minus the month six count divided by the baseline mean. Report no data for a zero baseline. Target at least 50%.

| Controller | Baseline Swarm user ID | Baseline date | Migrated by LTS plus one year | Evidence |
|---|---|---|---|---|

Divide migrated baseline users by the frozen cohort size. Report no data for an empty cohort. Target at least 30%.

## Implementation validation notes

The startup switch is read once per JVM. Run the disabled-mode check in a separate fork with `-Djenkins.agentpools.enabled=false -Dtest=AgentPoolDisabledTest`. To run the service-level concurrency trial, select `-DagentPools.load=true -Dtest=AgentPoolLoadTest` on an eight-CPU allocation. These tests are opt-in so that ordinary harness runs use the normal enabled configuration.

On 2026-12-25 the shared Linux host completed 300 local service calls in 52,265 ms with 300 memberships and 300 successful uses. The 95th percentile was 47,940 ms, above the 500 ms target. This measures a common start through service completion and excludes HTTPS transport. The controller serializes mutations through a common store monitor and keeps inventory I/O outside that monitor. The performance criterion remains open.

Inventory configuration accepts exact URLs with canonical numeric IPv4 hosts, optionally followed by a space and a CIDR restriction. Prefix a local exception with `local `, for example `local http://127.0.0.1:8080/approve 127.0.0.0/8`. Each redirect needs its own approval. DNS names are refused because the HTTP client cannot pin the answer used at validation. Enter each reservation as an atom, optionally followed by `=` and comma-separated permitted pool UUIDs. An atom alone reserves the claim for all pools.

The harness runs a real inbound WebSocket agent with a Freestyle build. This is separate from the four prepared-machine boot trials, the Pipeline trial and the end-to-end HTTPS load test. Those deployment checks remain outstanding.
