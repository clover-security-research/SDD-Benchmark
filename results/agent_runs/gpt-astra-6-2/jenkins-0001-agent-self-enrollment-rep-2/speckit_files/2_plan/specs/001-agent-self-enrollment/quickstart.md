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
