# Validation quickstart

## Prerequisites and test commands

Use Java 21 and Maven. Use the test reactor's Folders and Credentials plugins. Add compatible Pipeline Replay and JCasC versions for optional-plugin scenarios. Set a controller root URL and start with disposable controller state. For deterministic integration tests, use a fixture HTTPS discovery/JWKS server, trusted test certificates, signed tokens and an injectable clock. Use live GitHub and GitLab providers for the mirrored-pipeline acceptance check.

After implementation, run the planned feature suites from the repository root. The class patterns below identify the suites to add in the indicated modules.

```sh
mvn -pl core -am -Dtest='*ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl test -am -Dtest='*ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

For interactive validation, build with `mvn -pl war -am -DskipTests package` and start a disposable controller with `JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war`. Download the CLI JAR from the controller. Follow the [interface contract](contracts/service-accounts.md) for request fields and UI surfaces.

## Acceptance scenarios

| Criterion | Procedure and expected result |
| --- | --- |
| SC-001 | Create jobs under team, shared and excluded folders. Give the owner Read and Build on team and shared, with Cancel on team only. Create a bot and static token. Read and build allowed jobs through the API and run the CLI `build` command with both `-http` and `-webSocket`. Verify denied grants identify the missing permission and target, and attempts to configure or access excluded jobs fail. Repeat with a supported Credentials store, Replay permission and a directly granted nested folder behind a hidden ancestor. |
| SC-002 | Warm provider keys, then concurrently exchange 256 eligible distinct run contexts for one account. Measure end-to-end exchange p95 under 150 ms and confirm all usable results within one minute. Confirm each credential schedules a build attributed to its own context. Repeat identical-context exchanges at exactly ten minutes remaining and just under the threshold. |
| SC-003 | Issue a 12-hour credential. Build at hour zero, restart with the same home at hour three and build again at hour seven with the original bearer and no exchange. Use clock-controlled integration coverage and a timed staging run. Verify expiration after hour twelve. |
| SC-004 | Exchange mirrored main-branch GitHub and GitLab tokens and verify the same rule matches and distinct attribution is captured. Test pull and merge request variants against implicit, wildcard and explicit Event conditions. Only the explicit pull-request rule succeeds and its token can build only in checks. |
| SC-005 | Test static and exchanged credentials before and immediately after grant removal, rule scope reduction, trust edit, disable and delete. Repeat after restart and on already open CLI transports. Test re-enable, scope re-addition and delete/recreate of folder, account and rule. Confirm static scope is live and exchanged scope cannot grow without a fresh exchange. |
| SC-006 | Submit a verified mismatch and open history using a human reader. Inspect the failed conditions, preview a corrected rule through diagnostic replay, then test a fresh identity. Confirm there is no issuance, owner-only edits are denied, and logs, history and exports contain no raw token or sensitive claims. Verify history survives restart and retains exactly the most recent 200 attempts at overflow. |

Also exercise issuer saves through the configured proxy, key rotation and coalesced unknown-key refresh, wrong audiences, invalid signatures and validity windows. Round-trip JCasC into an initialized controller and reload existing definitions without churning credential identities. Verify import preserves the source user, authentication events fire for both token types, audit records capture changes, and metrics counts reflect the exercised outcomes.

## Local implementation verification

The focused reactor build uses Java 21 and packages the controller WAR with the
service account unit and Jenkins harness suites enabled.

```sh
mvn -pl test -am -Pquick-build -Dmaven.test.skip=false -DskipTests=false \
  -Dtest='*ServiceAccount*Test,JenkinsItemOrNullTest' \
  -Dsurefire.failIfNoSpecifiedTests=false package
```

| Scenario | Local evidence |
| --- | --- |
| SC-001 | Static Basic and Bearer authentication, API and build access through hidden folder ancestors, both CLI transports, excluded items, and the Credentials store ACL were exercised. |
| SC-002 | All 256 distinct pipeline contexts received usable credentials within one minute. Local warm-key runs measured p95 values of 478 ms, 4,580 ms, and 1,469 ms. The latest run completed all 256 calls within 1,592 ms and missed the 150 ms p95 target. The unit suite checks the inclusive ten-minute boundary. |
| SC-003 | The same bearer worked after a harness controller restart. A persisted 12-hour token passed the seven-hour validity check and expired at hour twelve in the unit suite. The timed staging run remains outstanding. |
| SC-004 | The signed HTTPS fixture exercised GitHub and GitLab claim normalization, distinct queue attribution, and checks-only access with the explicit pull-request rule. Live provider jobs remain outstanding. |
| SC-005 | The harness covered immediate disable and scope reduction, reload, folder deletion, and a failed write that left the last committed authorization state visible. |
| SC-006 | A verified branch mismatch supplied a replayable diagnostic without issuing a credential. The fixture checked raw token and arbitrary-claim redaction and the 200-attempt bound. |

The HTTPS fixture also exercised discovery through the Jenkins proxy and coalesced unknown-key refresh during signing-key rotation.

JCasC represents account definitions as a sequence under
`security.serviceAccounts.accounts`. Each entry has a unique `folder` and
`name` pair. The JCasC configurator skips map-valued global setters, so this
representation keeps the configuration compatible with its native import and
export tooling. A harness round trip preserved account, rule and permission
identities while excluding credentials.

```yaml
security:
  serviceAccounts:
    lifetimeCap: 720
    accounts:
    - folder: team
      name: deploy
      grants:
      - folder: team
        permissions:
        - hudson.model.Item.Read
        - hudson.model.Item.Build
      rules:
      - name: main
        repository: team/project
        branch: main
```
