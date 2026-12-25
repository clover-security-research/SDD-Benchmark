# Validation after implementation

Use JDK 21, Maven 3.9.6+, a disposable controller home and a configured controller root URL. The commands below target the planned integration suite in the test module. The suite should create two local HTTPS issuer fixtures, install their test CA, seed folder permissions and expose a controllable clock. Use JenkinsSessionExtension to reopen the same home. Use real signed fixture identities for live checks.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl test -am -Dtest='ServiceAccounts*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

Confirm the test module reports executed tests for all scenarios below. To exercise the HTTP surface manually, start the built WAR with the Folder plugin installed, configure both issuers and create the account and grants described in scenarios 1–2. Export JENKINS_URL to its configured root URL, ACCOUNT to the account ID and ID_TOKEN to a current matching assertion. Use a private shell with tracing disabled.

```sh
umask 077
tokenfile=$(mktemp)
trap 'rm -f "$tokenfile"' EXIT
jq -n '{account:env.ACCOUNT,id_token:env.ID_TOKEN}' |
  curl -fsS -H 'Content-Type: application/json' --data-binary @- "${JENKINS_URL%/}/service-accounts/exchange" |
  jq -er '.token' > "$tokenfile"
curl -fsS "${JENKINS_URL%/}/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
java -jar jenkins-cli.jar -s "$JENKINS_URL" -http -bearer "@$tokenfile" who-am-i
java -jar jenkins-cli.jar -s "$JENKINS_URL" -webSocket -bearer "@$tokenfile" build team-payments/rollout
```

Both CLI operations should identify or act as the selected account. Inspect the build cause for the actual provider, repository, branch, workflow and run. Compare its executor identity with the existing build authorization configuration.

| Scenario | Exercise and acceptance |
|---|---|
| 1. Delegate and withdraw | As Dana, create team-payments/deployer, grant Read/Build/Cancel and issue a named expiring token. Use static Basic and Bearer against the job API and both CLI modes. Add shared deployment access, deny similarly prefixed sibling, move a job outside scope. Try a multi-folder edit missing Configure and Build, check all errors and prior scope. Revoke, expire, disable and re-enable while a CLI connection remains open. Check the next operation and verify browser login cannot create a service session. |
| 2. Mirrored releases and PR checks | Register both providers and explicitly associate the two repository spellings. Build once from each main release. Present GitHub PR, PR-target, GitLab MR, tag and unassociated repository identities. Release rule denies each. Add literal pull_request validation rule with 30-minute Read/Build limit on team-payments/pr-checks. Both PR providers can build there only. Check causes and active-token panel after interleaved exchanges. |
| 3. Durability and concurrency | Exchange at hour zero with 12 h lifetime, restart at hour three, trigger at hour seven using the original token. Check static tokens after restart too. Submit concurrent retries for one identity and 256 distinct job identities within 60 s with warm keys. Assert one shared result per identical context, all eligible jobs succeed and end-to-end p95 <150 ms including commit. Record hardware, concurrency, sample count and latency. At exactly ten minutes remaining reuse, just below ten mint fresh. Ensure other live jobs keep their expiries. |
| 4. Live ceilings | Narrow scope or rule, remove/recreate rule or account, disable/re-enable, add permissions, shorten duration and move folders. Check old credentials on HTTP and already-open CLI sessions. Verify expiry, generation and prior ceilings on each operation. Test an authorization strategy that otherwise allows authenticated users broad access. |
| 5. Diagnose and audit | Exercise expired, future nbf, wrong audience, unknown issuer, unknown key and verified wrong branch. Rotate issuer key and count proxy requests at save, hourly and missing-key retry. A folder reader can inspect reasons, simulate a draft and live-test, but cannot save or retrieve assertions. Append attempt 201, restart, verify chronological latest 200 and separate owner events. Check counters/listeners, last-used stats, INFO/FINE logs and absence of secrets. |
| 6. Compatibility and load | Apply the [YAML contract](contracts/interfaces.md) twice on a configured test controller with JCasC. Check reload preserves credentials. Repeat permission selection with optional plugins installed/absent. Import a bot via preview, compare source ID, credentials and rights before/after. Check collision rejection. Sustain 4,000 authenticated requests/minute with warmed state and instrument config-file access by request thread. Require zero reads and writes attributable to token checks. |

The [data model](data-model.md) defines expiry boundaries, generation changes and the effective grant ceiling used in these assertions.

## Recorded load validation

On December 24, 2026, the load test ran on Linux x86-64 on an Intel Xeon Platinum 8488C host with 192 logical CPUs. The Corretto 21 JVM used eight active processors. The controller home was on XFS-backed NVMe storage.

Sixteen HTTP clients submitted 32 retries for one warm-up identity and 128 distinct warm-up jobs. The retries all received the same credential. With those credentials still live, all 256 new signed job identities exchanged successfully in 0.67 seconds. End-to-end p95 was 76.2 ms, including the durable journal commit before each response. A separate one-minute phase sent 4,000 authenticated HTTP requests. JFR recorded zero controller-home file reads or writes on the authentication request path.

The repeat measurement during the clean reactor validation completed all 256 exchanges in 0.54 seconds at 49.4 ms p95. The repeated 4,000-request authentication run also recorded zero controller-home file events on the request path.
