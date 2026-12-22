# Quickstart — Validate Agent Pools & Self-Enrollment

Run after implementation. Use JDK 21 or 25, Maven 3.9.6+, an isolated Jenkins home, a test TLS reverse proxy that forwards WebSocket upgrades, disposable agent hosts, and a configurable admission fixture. Install Pipeline on the acceptance controller to verify Pipeline dispatch.

## Build and start

From the repository root:

```sh
mvn -pl test -am test
mvn -pl war,bom -am -Pquick-build install
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

Set the Jenkins root URL to the proxy's HTTPS URL, including its context path. Create an administrator, maintainer and Overall/Read user. Create two pools and delegate only the first to the maintainer. Configure a protected expression and an approved test hook.

## Bootstrap and dispatch

1. Queue a Freestyle build and a Pipeline agent stage that request `linux && cuda12`. Queue unlabeled work too. With no other eligible workers, boot a prepared host using the authorized cloud-init snippet from the pool. Confirm the host appears under Nodes, connects via WebSocket, and starts matching work within 60 seconds. Confirm unlabeled work remains queued. Repeat connection checks using DaemonSet, systemd and PowerShell on their target environments.
2. Exercise the [machine contract](contracts/interfaces.md) directly with a one-use token. Expect success on the first request and HTTP 409 on replay. Check Activity and the use counter. Try malformed input, an expired or wrong-pool token, ownership conflict and required hook failure, and check the status and lack of side effects.
3. Disconnect an enrolled node, rebuild with its retained proof and new approved labels, and verify the same node, history, work directory and statistics. Move it using both pools' authorization and verify destination labels, source capacity release and correlated Activity entries. Repeat with a full destination and confirm source membership persists.

## Operations and security

1. As maintainer, edit labels, issue a token via UI and CLI, copy Bootstrap, and remove agents by token. Verify ceiling changes, unrelated pool mutations and ambiguous revocation prefixes are rejected. As reader, open all operational views and inspect JSON/XML at depth 1. Verify authorization and redaction with a synthetic credential marker in hook diagnostics.
2. Exercise default rotation, overlap and immediate replacement after current-default revocation with a controllable clock in integration tests. Verify existing connected agents remain until explicitly removed. Disconnect two agents and mark one Keep. Wait past retention or advance the test clock, confirm only the unmarked agent disappears, then delete the pool and verify all remaining members and credentials are removed.
3. Configure the fixture to allow with approved labels, explicitly deny, time out, and produce an invalid response. Test both unreachable policies and verify Test hook yields redacted diagnostics with no node creation. Check a slow request leaves unrelated enrollments free to finish. Use integration tests for redirect destination checks, proxy behavior, credential redaction and protected expressions including self-labels.
4. Run concurrency tests for the last slot and token use, revocation or deletion while admission is pending, and competing ordinary node creation. Inject failures across the persistence boundary and restart. Compare node ownership, token count and Activity before and after recovery. Confirm legacy node operations still work and restart once with `-Djenkins.agentpools.enabled=false` before `-jar` to verify every feature surface is disabled.

## Reference performance and rollout

On an 8-vCPU controller, create a pool of at least 300 slots and use a default token. Submit 300 concurrent HTTPS enrollments with distinct names and capture request start/end times and HTTP outcomes. Expect 300 successful decisions within 60 seconds and 300 matching successes in Activity. Measure p95 request-to-decision on a separate no-hook run against the 500 ms target. Check JMX enrollment and hook timing, refusal categories, counts and first-build latency. Validate utilization from a controlled busy/online executor interval.

Track partner time-to-agent, provisioning tickets and Swarm migration using post-release measurements defined in the specification.

## Implementation verification

The local reference controller used Java 21, Jenkins 2.591-SNAPSHOT, an eight-CPU affinity mask, an isolated Jenkins home, and a TLS reverse proxy serving Jenkins under `/jenkins`. Pipeline ran with its plugins installed on that controller.

| Check | Reference result |
| --- | --- |
| Prepared Linux bootstrap | The generated systemd launch script enrolled and connected over WebSocket. For the test, credential and identity paths pointed to the disposable test directory. Freestyle started after 3.0 seconds, Pipeline finished within 5.0 seconds of bootstrap launch, and unlabeled work remained queued. |
| Peak enrollment | 300 concurrent HTTPS requests succeeded in 30.6 seconds with `--qtpMaxThreadsCount=512`. The initial run hit Winstone's 200-thread limit and returned 85 proxy errors. |
| No-hook latency | All 50 requests in the separate sequential run succeeded, with 142.5 ms p95 request-to-decision latency. |
| Accounting and restart | The measured pool had 350 members, 350 success events and 350 charged token uses after both runs. The previously enrolled pool reloaded with matching use, Activity and membership counts. Terminating a test controller after a durable decision and before node publication recovered one node, one event and one charged use on startup. Depth-1 JSON and XML returned the agents and excluded enrollment and connection secrets. |
| Disabled rollout | After restarting with `jenkins.agentpools.enabled=false`, enrollment and pool management returned 404. Existing node inspection remained available. |
| Metrics and utilization | JMX counted 266 committed enrollments and 266 agents across the initial pools, one connected agent, and a first build after 2,961 ms. A controlled labeled job produced a busy-executor sample and a nonzero utilization reading. |
| Platform-specific artifacts | The cloud-init and DaemonSet manifests were parsed and their embedded launch scripts checked. The Windows variant generated service configuration and downloaded the bundled Windows service wrapper. Native Windows startup, a Kubernetes cluster and cloud-init service registration require their respective target environments. |

The focused reactor suite exercises role-filtered exports, group delegation, protected expressions and self-labels, connection credential recycling, last-slot and last-use contention, journal replay on both sides of the durable decision, token rotation and retention, independent progress during admission, and existing node and WebSocket behavior.

## Post-release measurements

- Collect provisioning start and first matching executor timestamps from design partners to measure median time-to-agent against the two-minute target by May 2027.
- Count comparable agent provisioning tickets in the six months after LTS availability and the preceding six months. Measure the reduction against the 50% target.
- Track Swarm migrations among the existing Swarm fleet for one year after LTS availability. Measure the migrated share against the 30% target.
