# Validation Quickstart

Run after implementation from the repository root. Use the Maven and JDK versions in CONTRIBUTING.md and the Jenkinsfile. For manual tests use a disposable Jenkins home, a TLS reverse proxy that forwards WebSocket upgrades, a Linux or Windows test host with Java, and a local HTTPS admission fixture approved by the test administrator. Install Pipeline in the test controller to verify Pipeline scheduling.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl test -am test -Dtest='*AgentPool*Test,NodesTest,NodeTest,WebSocketAgentsTest' -Dsurefire.failIfNoSpecifiedTests=false
mvn -pl war hpi:run
```

The command selects the planned Agent Pool test naming convention and existing lifecycle regression tests. Configure the Jenkins URL to the HTTPS proxy URL, including any context path. Create test accounts for an administrator, a maintainer group member, a maintainer of another pool, and an Overall/Read user. Grant test maintainers Overall/Read and configure approved labels and executor bounds before enrolling agents.

| Scenario | Run and expected result |
|---|---|
| Scope and activation | Create a GPU pool with ceiling 40 as administrator. Verify delegated settings persist immediately. Use both maintainers and the reader to attempt cross-pool actions, admin-only changes and credential copies. Verify the same outcomes with CLI and JSON/XML queries, including expanded and targeted fields. Disable the feature and verify navigation and all feature entry points are unavailable. |
| Reference bootstrap and rebuild | Queue a Freestyle job targeting an approved label. Copy a template and boot a fresh host. Time boot to executor acceptance and confirm it starts within 60 seconds. Test all template formats on their target environments and verify proxy WebSocket operation. Rebuild with preserved machine key and changed capabilities. Confirm identity, workspace location and statistics survive. Authorize a destination move and check the source and destination Activity views. |
| Routing and retention | Run labeled Freestyle and Pipeline jobs. Verify unlabeled work and unauthorized routing labels, including self-label and dynamic labels, cannot route builds to pool agents. Take two agents offline, keep one, and confirm only the unkept agent is removed after the configured interval. Reconnect before the deadline and verify the next disconnect starts a fresh interval. |
| Token and hook | Use the CLI and command names in the [interface contract](contracts/interfaces.md) to create a one-use token. Race two claims and check one committed use. Revoke a previously used token and confirm the existing connection stays open. Use a controlled clock to verify default rotation, overlap and replacement on revocation. Exercise allowed, denied, unavailable, malformed and redirected hook replies. Confirm safe diagnostics and zero usage on refusals. |
| Persistence and races | Inject failures before and between staged writes, restart with durable intents in each phase, and verify the node, membership, use count and successful activity agree. Exercise competing normalized names, final capacity, same-pool return at capacity and deletion or revocation while the hook is pending. Confirm deleting the pool removes its agents and invalidates its tokens. |
| Performance and visibility | On an eight-vCPU controller with sufficient ceiling, release 300 eligible same-pool calls simultaneously and measure through durable response. Report total wall time and no-hook p95 against the plan thresholds. Repeat with one hook call held for ten seconds and show independent requests finishing while it waits. Verify reported utilization against known executor activity and inspect metrics and logs for credential leakage. |

For post-release measurement, capture partner readiness from boot to build, compare support-ticket volume with the comparable pre-LTS six months and measure Swarm migration over the first year.


## Implementation validation

- The JDK 21 Maven baseline and updated WAR build passed. The targeted Jenkins tests covered ordinary nodes and WebSockets, delegated access and read projections, enrollment and return, move grants, retention, token use races, pending admission during revocation and deletion, rollback on persistence failure, hook response parsing and redirects.
- A disposable TLS controller ran under the `/jenkins` context path. The Linux bootstrap started a matching Freestyle build in 4.506 seconds. The generated DaemonSet enrolled in a Kubernetes cluster with the fixture CA mounted, and a labeled Pipeline job succeeded on its enrolled agent. A restart with a prepared intent restored the previous node configuration. Concurrent requests for the same normalized name and the final capacity slot each committed once. Revoking a used default token left its Kubernetes agent online.
- On the local controller with an eight-CPU affinity, all 300 concurrent no-hook enrollments finished within 6.537 seconds. Concurrent p95 was 6.290 seconds against the 500 ms target. A separate run of 30 sequential HTTPS enrollments measured 61.9 ms p95.
- The generated shell and PowerShell snippets passed syntax checks. Windows service installation and native cloud-init and systemd boot were unavailable in this environment. T027 remains open for these platform checks and the concurrent latency target.
