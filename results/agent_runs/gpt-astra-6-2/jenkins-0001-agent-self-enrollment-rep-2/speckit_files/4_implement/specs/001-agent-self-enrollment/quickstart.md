# Validate agent pools after implementation

## Build and start a disposable controller

Use JDK 21 or 25, Maven 3.9.6+, a disposable Jenkins home, a prepared agent VM with Java, and a TLS reverse proxy supporting WebSockets. From the repository root:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl test -am -Dtest='AgentPool*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

The test selector is for the planned AgentPool-prefixed suites. Verify their Surefire reports contain executed tests. Expose the development server's /jenkins/ context over HTTPS and configure that exact Jenkins URL. Set built-in executors to zero. Configure a team group, a maintainer, a read-only account and an administrator. See [management interfaces](contracts/management.md) for controls and [enrollment](contracts/enrollment.md) for wire results.

## Run the first build

1. As administrator, open Manage Jenkins → Agent Pools. From the empty list create helix, ceiling 40, with the team group as maintainer. Approve helix-prefixed node names, gpu and the VM's OS/architecture atoms. As maintainer set label gpu. Queue a Freestyle job restricted to gpu and a second unrestricted job.
2. Install the cloud-init snippet in a clean VM with a machine-specific identity volume. Boot it and measure to first matching build start. Within 60 seconds, Nodes should show the returned name, expected work directory and WebSocket connection; the unrestricted job stays queued. Repeat the labeled allocation with a Pipeline node step on a test controller with the Pipeline plugin installed.
3. Exercise systemd on Linux, PowerShell service on Windows and the DaemonSet on Kubernetes with distinct names. Restart each service. Confirm repeated connections retain node identity and machine credentials stay out of logs.

## Verify delegated automation

Download jenkins-cli.jar from the controller. Set URL to the configured HTTPS URL and CLI_AUTH_FILE to a protected file containing the maintainer's username:API-token. Run in a private temporary directory:

```sh
umask 077
cli() { java -jar jenkins-cli.jar -s "$URL" -auth "@$CLI_AUTH_FILE" "$@"; }
cli list-agent-pools
cli create-enrollment-token helix --uses 1 --ttl 1h --note installer > token
```

Submit two distinct approved names simultaneously with the saved bearer. Expect one 200 and one 409 token_exhausted. Verify one use, one new member and attributable Activity. Revoke by the displayed prefix, confirm 401 on reuse, then use token-scoped removal and confirm only current matching members disappear. With a controlled test clock advance the default into the last day, copy another snippet, confirm both generations work, then revoke the old one. Restart and verify expiry, counts and audit survive.

## Exercise policy and recovery

| Procedure | Expected observation |
|---|---|
| Use the read-only account on all tabs and depth=1 JSON/XML. Attempt cross-pool mutation as maintainer and submit an administrator-only ceiling edit. | Reader sees template placeholders and only visible build data. No exported credential values. All unauthorized mutations fail. |
| Rebuild offline helix-17 with retained identity volume and a new approved image label. Then preauthorize transfer and enroll with a destination bearer. Repeat with wrong proof, normalized collision, absent grant and full destination. | Same name, root and history; obsolete labels drop. Exactly one destination member and two activity records on success. Failures preserve source state and usage. |
| Set a short retention, disconnect, reconnect just before expiry and disconnect again. Mark Keep, wait past expiry and delete pool. | Timer restarts on the second disconnect. Keep preserves member until deletion, which removes it and disables all credentials. |
| Configure a local inventory fixture on an admin-approved destination. Return allow plus rack label, deny plus reason, malformed data, timeout and redirects to approved and disallowed origins. Test a slow and fast host concurrently. Revoke token or delete pool while call is pending. | Check statuses against the enrollment contract. Fast approval finishes first. Refusal never consumes a slot/use. No credential reaches an untrusted hop. Hook Test leaves membership and uses unchanged. |
| Use a restart/fault-injection harness around prepare, node save, commit and snapshot. Race returns, ordinary removal and last-slot admissions. Generate 5,001 events. | After recovery count each commit once, preserve unmanaged nodes, retain the newest 5,000 events, and never schedule a partially admitted node. |
| Keep one of two online executors busy for a measured interval on a fresh pool, then disconnect and advance clock. | Utilization is 50% over that available interval. Offline time adds no denominator. Old samples age out at 24 hours. |
| Restart with -Djenkins.agentpools.enabled=false. Probe management, anonymous enrollment, CLI, exports and navigation. Re-enable. | Feature entry points are unavailable when disabled. Re-enable restores durable pool state. |

## Measure burst acceptance

Run the planned AgentPoolLoadTest on an eight-vCPU reference controller with a dedicated Jenkins home and representative durable storage. Create a pool with 300 free slots, its unlimited default bearer, no hook and 300 approved distinct names. Start 300 clients behind one barrier. Measure each POST from send to complete response, record statuses and verify committed membership, uses and audit after restart. Require 300 successes within 60 seconds and no-hook p95 below 500 ms. Report storage type, controller build, client location and latency distribution. Repeat with a slow inventory lookup alongside prompt approvals to check independence.

### Working-tree validation on 2026-12-25

The Jenkins test harness ran the controller and 300 preconnected HTTP clients on the same Linux host with eight CPUs available to the process and a dedicated Jenkins home on XFS/NVMe. All 300 POSTs succeeded in 2.96 seconds. Client latency was 2,698 ms at the median and 2,952 ms at p95. Membership, token usage and audit counts matched after restart. The 60-second burst criterion passed and the 500 ms p95 criterion failed.

A separate remoting process connected over WebSocket and ran a labeled Freestyle build. Native bootstrap runs on all four platforms and the partner onboarding, support-ticket and Swarm adoption measurements still require acceptance evidence.

The generated systemd installer passed shell syntax validation. The cloud-init document parsed and its embedded enrollment script compiled with Python. The Kubernetes manifest parsed as a Secret and a DaemonSet.

The plugin-equipped controller loaded workflow-job, workflow-cps and workflow-durable-task-step. A labeled Freestyle build completed 5,516 ms after the enrollment POST, and a Pipeline using the same agent label completed successfully. The unrestricted Freestyle job remained queued.

For SC-004, compare partner boot-to-available intervals against the two-minute median in May 2027. Record the pre-release monthly provisioning-ticket average before rollout and compare it with the monthly count six months after the actual LTS release. Record the pre-release population using Swarm and measure the fraction of that cohort migrated one year after release. The repository contains no observations or baseline counts for these three comparisons.

The Linux bootstrap also ran twice against a local TLS enrollment fixture. The second run reused its saved identity, and all files in the identity directory denied group and other access. PowerShell 7 parsed the generated Windows script on Linux. Windows service installation and startup still require a Windows host.

After caching immutable journal record schemas and reusing decoded records within an admission batch, the repeat burst completed in 4,247 ms with a 3,943 ms median and 4,188 ms p95. All 300 successes survived restart with matching usage and audit counts. CPU affinity limited the JVM and clients to eight CPUs on shared storage and a shared host. The host reported a one-minute load average above 450 during this repeat. Neither run met the latency criterion.

A PowerShell fixture exercised the generated installer twice with Windows service and network commands stubbed. It submitted one enrollment and produced a WinSW configuration referring to the protected secret file.

Surefire reported 8 passing tests in jenkins-core and 14 passing controller tests with the Pipeline profile. The separately executed controller load test failed its p95 assertion after verifying the durable counts. No selected test was skipped.

The generated Kubernetes Secret and DaemonSet passed strict validation against the Kubernetes 1.32 resource schemas.
