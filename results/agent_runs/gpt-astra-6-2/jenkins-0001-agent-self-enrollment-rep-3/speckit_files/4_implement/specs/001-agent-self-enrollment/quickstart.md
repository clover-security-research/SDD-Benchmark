# Validate Agent Pools & Self-Enrollment

Run these checks from the repository root after implementing the feature. Use a disposable Jenkins home, JDK 21 or 25, Maven 3.9.6+, curl and jq. The bootstrap checks require prepared Linux and Windows images, a Kubernetes test cluster and a trusted HTTPS endpoint with WebSocket forwarding. Install Pipeline in the test instance for the Pipeline routing check.

## Build and start

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run -Dhost=127.0.0.1 -DjenkinsHome="$(mktemp -d)"
```

Configure the HTTPS reverse proxy to forward to the development controller at `http://127.0.0.1:8080/jenkins/`. Set Jenkins Location URL to its externally reachable HTTPS URL, including the context path. Set `JENKINS_URL` in the client shell to that URL without a trailing slash. Confirm the initial listing is empty via the dashboard, Nodes and Manage Jenkins.

Create an administrator, a maintainer in the Helix group, a different team's maintainer and an Overall/Read user. As administrator create pool `helix` with ceiling 40, Linux default root, Helix ownership and authority for the test machines' names and capabilities. Configure one offered label `linux`, allow `docker` and `cuda12`, and leave inventory unset. Set controller executors to zero and queue a Freestyle job restricted to `linux && docker`.

## Verify the first build and delegated workflows

1. As the Helix maintainer, copy the cloud-init snippet from Bootstrap into a prepared VM launch template. Set its machine attributes to include docker, boot it and record boot, online and build-start times. Within 60 seconds of boot the matching job should start on that VM. Confirm one online member in both Nodes and Overview and verify executor count, labels, provenance, image and last build on Agents.
2. Repeat with a Kubernetes DaemonSet, a Linux systemd service and a Windows PowerShell service. Verify automatic launch, WebSocket transport, the configured external URL and the platform work directory. Update the executor default between boots and confirm it takes effect on the next enrollment. Run Pipeline with a matching node expression. Queue an unlabeled job and a job requiring an unoffered label and verify neither runs on a pool member.
3. As the reader, inspect Overview, Agents, Activity, Bootstrap and both pool API formats with `?depth=1`. Check the bootstrap placeholder and absence of token details. Repeat exports as maintainer and check for absence of reusable secrets. As the other maintainer try the Helix mutation URLs and CLI actions directly. Confirm denial and unchanged state. As Helix maintainer try changing ownership or the ceiling and confirm denial.

## Exercise a single-use credential

On a client with Bash, set `CLI_AUTH_FILE` to a private file containing the maintainer's `user:apiToken`. Use two previously unused names within the pool's routing authority and make sure at least two places are free.

```bash
umask 077
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
curl -fsS "$JENKINS_URL/jnlpJars/jenkins-cli.jar" -o "$scratch/cli.jar"
poolcli() { java -jar "$scratch/cli.jar" -s "$JENKINS_URL/" -auth "@$CLI_AUTH_FILE" "$@"; }
poolcli list-agent-pools
poolcli create-enrollment-token helix --uses 1 --note installer > "$scratch/token"
printf 'Authorization: Bearer %s\n' "$(cat "$scratch/token")" > "$scratch/header"
for agent in installer-a installer-b; do
  curl -sS -X POST -H "@$scratch/header" -H 'Content-Type: application/json' \
    --data "$(jq -cn --arg name "$agent" '{name:$name,os:"linux"}')" \
    -o "$scratch/$agent.json" -w '%{http_code}\n' \
    "$JENKINS_URL/agent-pools/helix/enroll" > "$scratch/$agent.status" &
done
wait
cat "$scratch"/*.status
```

Expect one success and one 409. Inspect the winning response locally for name, secret, url, webSocket true and workDir. Activity identifies the installer token and its creator, and Tokens shows one use. Revoke a separate reusable token by its unique prefix while a machine is online. Verify its next request returns 401 and its connected machine can still run a job. Exercise ambiguous prefix, token-scoped removal and `remove-pool-agent helix NAME`; each successful removal releases only the selected membership.

## Inventory, lifecycle and restart

- Configure an administrator-approved inventory fixture with allow, deny, delayed and malformed responses. Use Test hook and check sanitized response details and unchanged usage. Enroll against each mode and compare status with the [interface contracts](contracts/). Repeat unreachable cases under both availability policies. Include a redirect to a second approved origin and confirm the fixture receives the shared secret only at its authorized origin. Confirm disallowed destinations are rejected at each hop.
- With a successful response held at the fixture, revoke the token, fill the pool or delete the pool in separate runs, then release the response. Verify that state at commit determines the outcome. With one free place and two valid requests, exactly one new member succeeds.
- At full occupancy, re-enroll a known host using its independent continuity proof, omitting an old capability. Verify a single node, unchanged history/workspace, one additional use and removal of the old label. A fresh host reusing that name receives 409. Test an inventory-confirmed rebuild, then an explicitly authorized transfer to another pool. Try the transfer first with a full destination and verify the source is intact. Upon success confirm one node and matching activity in both pools.
- Disconnect two enrolled hosts and mark one Keep. Reconnect and disconnect the other. Restart Jenkins with the same home. Verify the fresh offline interval, Keep flag, occupancy, uses and activity survive. Advance the fixture clock past retention and verify only the unkept host disappears. Advance across default rotation, overlap, revocation and expiry boundaries and verify the corresponding bootstrap and predecessor credentials.
- Generate more than 5,000 events, restart and check exactly the latest 5,000 per pool remain. Compare reader and maintainer diagnostic visibility using synthetic credential markers in hook output. Verify a known busy/available executor-time ratio over the prior 24 hours, including offline intervals, and the no-capacity indication for an empty window. Cross-check rate, reason counts, latency, membership and first-build observations against fixture events.
- Delete a pool during overlapping default validity. Verify every member disappears, all default and manual credentials cease working, and unrelated nodes remain. Restart the WAR with the JVM option `-Djenkins.agentpools.enabled=false`. Check navigation, direct pages, APIs, CLI operations and enrollment are disabled.

## Reference-controller qualification

On an eight-vCPU controller create a fresh pool with room and routing authority for 300 distinct names. From a separate load driver with at least 300 connections, pre-create the JSON bodies, use a valid reusable token, and release all 300 requests with a start barrier. Measure HTTPS response time at the client with a monotonic clock and retain only timestamps, statuses and request IDs. With inventory off, require 300 successes within 60 seconds and sorted latency sample 285 of 300 below 500 ms. Check 300 distinct nodes, 300 committed uses and 300 success events. Repeat on a clean pool with exactly one inventory response held for ten seconds, comparing independent completion times against the held response. Record controller/JVM, client and storage configuration alongside the results.

For SC-05, collect partner boot and online timestamps and compare median elapsed time against two minutes by May 2027. Count provisioning tickets for the same partners and equal pre-release and post-LTS six-month windows, targeting a reduction of at least half. Record baseline Swarm users at release and confirm migration of at least 30% of that cohort within a year. Exercise the migration guide with a Swarm configuration containing `-labels`, `-name` and `-executors` and compare the enrolled member's effective configuration.

### Working-tree qualification, 2026-12-25

A disposable Linux controller ran Corretto 21 and Winstone with a 1–3 GiB heap, 480 request threads and an XFS volume on NVMe. The controller had affinity to eight Xeon Platinum 8488C logical CPUs. A separate Go client and TLS reverse proxy ran on another eight. The shared host had 192 logical CPUs and a load average around 596. Affinity did not reserve CPU time.

| Exercise | Observed result |
| --- | --- |
| 300 simultaneous no-hook enrollments | Final warmed run finished in 222.083 ms with p95 219.752 ms, 300 HTTP 200 responses and exactly 300 distinct members, token uses and enrollment events. Earlier warmed runs had p95 values of 584.516 and 505.672 ms. The three consecutive fresh-pool trials had p95 values of 3294.777, 1585.605 and 219.752 ms. The target was reached once on this shared host. |
| One held inventory response in a burst of 300 | All 300 returned HTTP 200. The other 299 completed before the held request returned at 10.361 s. The independent requests completed within ten seconds. |
| Durable counts after the no-hook and delayed bursts | Each pool reported 300 distinct members, 300 committed token uses and 300 enrollment events. |
| Pipeline through TLS and WebSocket | A fresh agent enrolled through the proxy, connected using the returned settings and ran a matching Pipeline to SUCCESS on worker-pipeline. |
| Kubernetes and systemd | The generated DaemonSet ran on Kubernetes 1.32.2 with the fixture CA. The generated service ran under systemd on Debian 12 with JDK 21. Both agents connected through the HTTPS proxy, then reconnected after a DaemonSet rollout and a service restart using their saved settings. |
| cloud-init | A separate Debian 12 system booted with the generated NoCloud user-data. cloud-init completed and its systemd service joined the pool with the updated two-executor default. All three Linux agents ran a matching Freestyle build. After service and pod restarts the pool still reported exactly three token uses. |
| Restart and feature switch | With the JVM switch disabled, the three management and bootstrap routes and the enrollment endpoint returned 404, and all three navigation pages hid the feature. After re-enabling the same home, the controller recovered all three platform members and their three committed uses. |
| Automated regression tests | The reactor built successfully. Four focused core tests and 41 controller and node tests passed, including recovery from a missing commit marker, 5,000 retained events across restart, and ordinary node compatibility. |
| Windows | PowerShell 7.4 parsed both the generated installer and embedded service script. Installation and service restart on a Windows host remain outstanding. |

Partner boot-time, ticket and Swarm adoption measurements require the post-release observation windows above.
