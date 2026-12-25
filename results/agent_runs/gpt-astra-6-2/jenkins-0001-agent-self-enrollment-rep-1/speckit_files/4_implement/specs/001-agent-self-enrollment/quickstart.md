# Validate agent pools after implementation

Use a disposable controller home, JDK 21, Maven 3.9.6+, a prepared Linux or Windows agent with Java, and a trusted HTTPS reverse proxy with WebSocket upgrade support. Install Pipeline on the test controller for the Pipeline scheduling scenario. The feature itself ships in core.

From the checkout root, build and launch the WAR:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run -DjenkinsHome="$PWD/war/work-pool-validation"
```

Set Jenkins Location to the external HTTPS URL including the context path. Set built-in executors to zero. Create administrator, Helix group maintainer and read-only test accounts. Use a test authorization strategy granting the maintainer Overall/Read and group membership without global node permissions.

1. **First build.** From Manage Jenkins create helix, ceiling 40, grant name prefix helix-, allow labels linux, amd64 and cuda, and delegate the group. As maintainer change default executors to two. Queue a Freestyle job restricted to cuda, a Pipeline using node('cuda') and an unrestricted Freestyle job. Copy the matching Bootstrap template to a prepared machine and run it. Verify the registered node has two executors, the matching jobs run and the unrestricted job remains queued. Measure machine boot to first start against 60 seconds. Repeat launch with each of the four templates using distinct machine identities.
2. **Authority and visibility.** Visit Nodes and dashboard as reader. Follow both links and compare tabs with JSON and XML at depths 0, 1 and 5. Attempt direct management URLs as reader. Confirm placeholders, escaped activity and safe job links. As maintainer try increasing the ceiling or adding an unauthorized label through a direct POST. Both changes must fail. Verify ordinary node-specific permissions still work on their respective native endpoints.
3. **Credential lifecycle.** Download jenkins-cli.jar from this controller. Set JENKINS_URL to the external URL and use a mode-600 file containing maintainer username and API token for CLI authentication:
   
   ```sh
   umask 077
   java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @maintainer.auth list-agent-pools
   java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @maintainer.auth create-enrollment-token helix --uses 1 --ttl 1h --note race > token.txt
   ```

   Submit two parallel [enrollment requests](contracts/interfaces.md) with separate fresh names, request IDs and proofs using the issued bearer. Expect one 200, one 409 and one consumed use. Verify token note and creator in Activity. Revoke an active multi-use token by unique prefix, confirm subsequent admission gets 401 and its connected member keeps running. Remove its members from Agents. With a controlled clock, advance six days after default issuance and verify overlap, expiry and immediate replacement after revoking the current default.
4. **Inventory.** Point the pool at an admin-allowlisted mock inventory. Return allow plus an approved rack label, deny with a reason, then delay longer than ten seconds. Confirm 200, 403 and default 503 respectively. Repeat timeout with allow-on-failure. Test Hook with a diagnostic containing markup and synthetic secret values. Verify inert, redacted output and unchanged membership and uses. Check a cross-origin redirect at the receiving test service for absence of the shared secret. A disallowed destination must receive no request.
5. **Identity and retirement.** Refresh a full pool member with its local proof, changed image and fewer capabilities. Check stable name, history and root, replaced labels and unchanged membership count. Repeat with only name and pool token, expecting 409. Try an explicit normalized collision with a manual node and the built-in identity. Compare their original credentials and configuration. Preauthorize a move into a second pool, first with no destination capacity, then with a place available. Check original membership on refusal and paired events on success. Disconnect two members, mark one Keep and advance past retention. Only the kept member survives. Reconnect another before expiry and verify it survives its old deadline.
6. **Recovery and load.** Run harness tests with barriers at the last place, revocation and pool deletion while inventory is waiting. Inject process termination before and after the durable commit marker and restart on the same home. Compare node XML, usable credentials, token uses, audit and membership to the committed state. On an eight-vCPU controller use a ceiling and token sufficient for 300 fresh names. Release 300 clients from one barrier, time each POST to completed response, and verify 300 distinct commits within 60 seconds, no-hook p95 below 500 ms. Repeat with one delayed hook and require ready approvals to finish first. Inspect per-minute admissions, refusal counts, hook latency and first-build timing.
7. **Disable.** Restart with JVM option -Djenkins.agentpools.enabled=false. Check dashboard, Nodes, management URL, enrollment POST and all four CLI commands. Restart enabled and verify retained state. Delete a populated pool during a pending admission and verify every member disconnects, both default generations lose authority and the delayed admission creates no node.

Run the integration suite with JDK 21.

```sh
mvn -pl test -am -Dtest='jenkins.agents.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Inspect the test module’s Surefire reports to confirm the pool tests ran. For the separate Linux barrier measurement, assign eight available CPUs to the controller and a disjoint CPU set to its client JVM. For example, on a host with CPUs 0 through 15 available, run the following after packaging the controller.

```sh
taskset -c 0-7 mvn -pl test -Dtest=PoolFirstBuildTest#simultaneousAdmissionsOnReferenceHost \
  -Djenkins.agentpools.loadTest=true -Djenkins.agentpools.loadClientCpus=8-15 test
```

## Partner measurements

| Outcome | Measurement owner | Cohort and collection procedure | Observation date | Result |
|---|---|---|---|---|
| SC-005, request-to-availability median below two minutes | Each design partner’s fleet operator supplies paired timestamps. The release coordinator aggregates them. | Enroll participating fleets before collection. Join the operator’s UTC machine-request timestamp to the controller’s first online transition for the same machine. Report the pooled median, sample count, unmatched requests and observation window. | Close the observation window on 2027-05-31 UTC. | Pending partner observations. |
| SC-006, 50% reduction in provisioning tickets | Each partner’s service desk owner exports ticket counts. | Freeze the participating teams and provisioning-ticket filter before LTS. Compare distinct ticket IDs from the same teams in the six calendar months preceding and following the first LTS containing the feature. Calculate (baseline minus follow-up) / baseline and report both counts. A zero baseline cannot establish a reduction. | Six calendar months after that LTS release date. | Pending the LTS release and both ticket exports. |
| SC-006, 30% Swarm migration | Each partner’s Jenkins administrator maintains the baseline roster. | At LTS release record the distinct participating Swarm users. At follow-up count roster members whose fleet migrated to pool enrollment, retaining the original denominator. Report migrated and baseline counts. | One year after that LTS release date. | Pending the baseline roster and one-year follow-up. |

The owner assignments above identify roles. Partner names, enrollment dates and release-relative calendar dates require partner and release records.

## Local validation on 2026-12-24

| Check | Observed result |
|---|---|
| Packaged Jenkins controller | JDK 21 and Maven 3.9.11 built the WAR. |
| First build through a TLS-terminating reverse proxy | A real WebSocket agent enrolled under the Jenkins context path, downloaded agent.jar and ran the matching Freestyle build. The edited pool supplied two executors and the unrestricted job stayed queued. Prepared-machine enrollment through build completion took 5.407 seconds in the initial run. |
| Freestyle and Pipeline | Both labeled builds succeeded on a disposable HTTPS controller with Pipeline installed. |
| Native systemd | The service enrolled and connected. Restarting the service reconnected the same member using identical protected settings. The rendered unit also passed systemd 247 verification. |
| Native Kubernetes | On Kubernetes 1.32 the rendered DaemonSet enrolled the node. Deleting the pod produced a replacement that reconnected using the same host-persisted settings. A ConfigMap supplied the private test CA to Python and Java. The Secret and DaemonSet passed strict schema validation. |
| Native cloud-init stages | The NoCloud datasource consumed the rendered user-data. Its initialization, configuration and final stages installed and enabled the systemd unit, enrolled helix-cloud and established a WebSocket connection. The stages ran explicitly inside the disposable Debian node. A VM boot remains unverified. The user-data passed the cloud-init 25.2 schema. |
| Windows | The PowerShell parser reported zero syntax errors. Windows service installation and restart remain unverified. |
| Crash recovery | Six starts on the same home covered termination before commit, termination after the reply, replay, disabled startup, re-enable, and interruption during deletion. Assertions checked node XML, inbound authority, membership, token use and enrollment audit count. Ordinary inbound authority remained usable with pools disabled. |
| Pending inventory decisions | An unrelated ready approval committed while another waited. Revocation, policy edits and deletion invalidated pending approvals. An explicit denial prevailed under the allow-on-failure policy. |

### Reactor results

Surefire reported 40 CLI tests and three WAR tests with no failures. Core reported 21,599 tests with no failures and 22 skips. The integration module reported 2,556 tests, two failures, zero errors and 55 skips. All five pool unit tests and all 16 pool integration tests passed. The optional 300-client benchmark ran separately.

The integration failures were `hudson.model.JobTest.interruptOnDelete` and `lib.layout.IconTest.testBallColorTd`. The former measured 1.145 seconds against a one-second job-deletion limit and took 4.060 seconds and 1.061 seconds on two focused Maven reruns. In three alternating standalone JUnit runs per checkout, it passed twice on the feature revision and three times on the unmodified revision. The cause of the timing difference remains unresolved. The icon test encountered trailing whitespace in the status label. The same assertion failed on unmodified commit `013d202165` under the same build configuration.

### Eight-vCPU load observations

Each run released 300 prepared clients at one barrier, timed each HTTPS POST through its completed response and checked that the controller contained 300 distinct nodes. TLS negotiation was warmed before the barrier. The controller ran on eight pinned CPUs of a shared host.

| Run | p95 | Slowest response |
|---|---:|---:|
| Grouped durable commits | 8.768 s | 8.778 s |
| Grouped node registration and label refresh | 2.566 s | 2.587 s |
| Incremental accounting journal and client JVM on a separate eight-CPU set, during reactor tests | 6.533 s | 6.555 s |
| Final packaged WAR and separate client CPU set, with the local reactor paused | 16.977 s | 17.005 s |

All four runs met the 60-second completion criterion. They exceeded the 500 ms p95 target. Commit timing showed that flushing the staging journal alone took 3.186 seconds for one batch during the instrumented incremental-journal run. In a separate calibration run, 300 simultaneous HTTPS requests rejected before admission had a p95 of 944 ms. A 30-sample local filesystem check that wrote 16 KiB, forced the file, renamed it and forced its parent directory measured a median of 49.9 ms and p95 of 307.5 ms.

### Environment settings

For direct inventory connections, set `jenkins.agentpools.inventoryOrigins` to administrator-approved HTTP(S) origins, separated by commas. Direct connections require IP literals. Hostname destinations require a configured Jenkins proxy enforcing approved destination addresses and `jenkins.agentpools.inventoryProxyEnforcesDestinations=true`. For inventory identity, bind `jenkins.agentpools.trustedInventory.<pool UUID>` to the exact HTTPS issuer endpoint and configure trusted client-certificate authentication. The issuer receives the authenticated certificate fingerprint and independently maps it to its machine subject.

Prepare `/var/lib/jenkins-pool` and `/var/lib/jenkins-pool-workspace` for the DaemonSet service identity (UID 1000). Restrict access to rendered bootstrap templates and the Kubernetes Secret. The systemd installer expects a jenkins service account, Java and Python 3. The Windows installer expects WinSW and Java.
