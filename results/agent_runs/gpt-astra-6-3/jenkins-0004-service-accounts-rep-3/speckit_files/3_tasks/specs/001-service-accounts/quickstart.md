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
