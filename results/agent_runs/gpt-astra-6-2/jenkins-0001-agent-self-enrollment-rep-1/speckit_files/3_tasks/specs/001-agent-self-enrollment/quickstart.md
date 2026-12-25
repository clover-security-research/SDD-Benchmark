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

Run the proposed integration suite once implemented:

```sh
mvn -pl test -am -Dtest='jenkins.agents.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Inspect the test module's Surefire reports to confirm the pool tests actually ran. Keep load timings separate from functional CI results.
