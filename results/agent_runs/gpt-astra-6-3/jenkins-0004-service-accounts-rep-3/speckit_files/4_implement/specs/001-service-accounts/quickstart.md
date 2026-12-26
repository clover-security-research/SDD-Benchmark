# Validation guide

Run from the repository root after implementation with JDK 21, Maven, a writable temporary directory and dependency access. The named test classes are planned. Use isolated Jenkins test homes, CloudBees Folder and test-scoped authorization, credentials, replay and JCasC plugins. Fixtures should configure a controller root URL, local proxy and HTTPS issuer mirrors with test-only keys. Never use production tokens.

```sh
java -version
mvn -version
mvn -pl test -am -DskipTests install
mvn -pl core -Dtest='ServiceAccount*Test' test
mvn -pl test -Dtest='ServiceAccount*Test' test
```

Check Surefire reports for executed tests and failures. Repeat on JDK 25. Use the [interface contract](contracts/interfaces.md) and [state transitions](data-model.md) as oracles.

1. **ServiceAccountDelegationTest / SC-001–002** Create team-payments, pr-checks beneath it, shared and unrelated folders. Give Dana Configure locally and Read/Build in shared. As Dana create deployer and two expiring tokens. Verify shared build succeeds, cancel fails, a forbidden change reports every missing right and leaves scope intact. Check overlapping grants, restricted descendants, reader access, user collisions, invalid expiry and unsupported permissions.
2. **ServiceAccountTransportTest / SC-002,004** Use the harness web client against job API and build POST plus the controller's CLI jar. With JENKINS_URL set and a protected file containing the issued value, run the following commands.

   ```sh
   java -jar jenkins-cli.jar -s "$JENKINS_URL" -http -bearer @token who-am-i
   java -jar jenkins-cli.jar -s "$JENKINS_URL" -webSocket -bearer @token who-am-i
   ```

   Expect the full account ID. Repeat with -auth @basic containing full ID and static value separated by a colon. Reject exchange Basic, invalid headers, UI sessions and account management. Revoke one token, narrow grants, disable and re-enable, move and recreate folders and delete/recreate accounts. Check next operations on held connections and unchanged human controls.
3. **ServiceAccountExchangeTest / SC-002** Submit signed mirror main pushes, target PRs, PRs and merge requests. Check first-match ordering, literal request gate and 30-minute validation-only limits. Test tags, absent claims, wrong audience, expiry, future nbf, issuer outage, hourly refresh and key rotation. Verify preview never issues.
4. **ServiceAccountRestartTest / SC-004** Advance test clock three hours into a 12-hour issue, restart with the same home and finish at hour seven. Repeat with rule edit, removal, provider withdrawal and maximum reduction. Expect immediate denial after each withdrawal. Test reuse at 600 and replacement at 599 seconds, old expiry unchanged.
5. **ServiceAccountDiagnosticsTest / SC-005** Generate 201 attempts, inspect newest 200 as reader and deny outsiders. Have a reader identify a branch correction via replay and live draft preview. Trace simultaneous builds and edits to distinct runs. Inspect events, metrics, audit and logs for counts and absence of token values.
6. **ServiceAccountAdoptionTest** Check empty trust and 720-minute default. Compare manual and YAML decisions including invalid saves. Import a mixed-rights user, confirm only proven local grants and verify source tokens remain valid.
7. **ServiceAccountLoadTest / SC-003** Warm keys, start 256 distinct jobs against one account with concurrent duplicate requests. Measure end-to-end p95 below 150 ms and all successes within 60 seconds. Verify one result per equivalent context. Sustain 4,000 authenticated calls in 60 seconds and instrument configuration paths for zero reads and writes during ordinary checks.

## Implementation verification, 2026-12-25

The Linux workspace used Maven 3.9.11 and Amazon Corretto 21 and 25. JDKs and Maven were installed outside the checkout. The reactor install through the test module succeeded with SpotBugs, Spotless, frontend lint and license comment stripping skipped. The first full SpotBugs check reported 498 findings, including many skipped classes, during overlapping builds. The isolated full core SpotBugs rerun passed with zero findings and zero errors. Core and test module Checkstyle ran separately. ESLint and Prettier checked the folder editor.

- On each JDK the Jenkins harness passed 15 functional tests and one separately run load test. The optional-plugin-absent controller matrix remains unverified.
- Core Surefire ran 9 feature tests on each JDK with zero failures or errors. The discovery fixture uses an isolated loopback HTTPS server, temporary certificate and client trust store.
- The existing ACL, Basic header and security realm suites passed all 16 tests on both JDKs.
- The JDK 21 delegation and transport run passed five tests including the CLI jar over HTTP and WebSocket with both credential flags. A separate two-session controller test restored the original 12-hour issue at hour seven after shutdown at hour three and rejected it after provider removal.
- With no local provenance adapter, import proposes no permissions. Tests use a strategy-specific adapter to confirm positive evidence and a second effective-permission check. JCasC tests load the YAML fixture twice, check exported configuration for runtime data and reject an invalid maximum.
- The initial in-process saturation benchmark showed variable p95 under concurrent Maven builds. One run measured 140 ms for 512 requests across 256 runs in 4.555 seconds. A later run measured 487 ms. The HTTP benchmark uses signed requests with warm keys at eight distinct runs per second plus duplicate retries. Its elapsed time includes pacing.
- Windows and guided human acceptance trials were unavailable. Automated tests exercise the folder page and historical branch diagnosis. The authentication throughput check verifies configuration modification time, without tracing all filesystem reads.

The first signed HTTP runs missed the latency target. Flight Recorder showed journal flushes of up to 798 ms on the shared filesystem. After reserving journal extents and syncing each committed batch, the isolated Surefire load tests passed with the following results.

| Linux runtime | Signed HTTP p95 | 256 runs with duplicate retries | 4,000 local authentication and ACL checks |
|---|---:|---:|---:|
| JDK 21 | 40 ms | 31.778 s | 28 ms |
| JDK 25 | 46 ms | 31.780 s | 18 ms |

The warm HTTP measurement includes the exchange endpoint, signed JWT verification, rule evaluation, scope freezing and durable storage. It uses a preloaded test key. A separate HTTPS fixture covers discovery, key replacement, exact issuer checks and redirect rejection. The 4,000 checks run as a burst inside the controller. The focused SpotBugs scan of the service account package reported zero findings.
