# Validate job promotion

Run this guide against the implemented feature. Use JDK 21 or 25, Maven 3.9.6+, two disposable Jenkins homes and the repository root as the working directory. The proposed promotion test classes in the core and test modules should include `Promotion` in their names.

## Build and exercise the fixtures

```sh
java -version
mvn -version
mvn -am -pl test -Dtest='*Promotion*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -am -pl war,bom -Pquick-build install
```

Check the Surefire summaries in the core and test modules for executed promotion tests and zero failures. The reactor command allows unrelated modules to have no matching tests. The harness should build the release job at #412 with a recorded workspace marker, a 312-job nested folder with a view and a target-only job, an embedded test password, and a scoped credential reference. Use fixture-controlled time for retention and expiry, and an injected apply failure after at least one create and one update. See the [data model](data-model.md) for expected states.

## Rehearse with two controllers

Start the WAR in separate terminals. Keep both processes running through the rehearsal.

```sh
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpListenAddress=127.0.0.1 --httpPort=18080
```

```sh
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpListenAddress=127.0.0.1 --httpPort=18081
```

For the linked rehearsal, put the two loopback listeners behind a TLS reverse proxy using distinct host names and certificates trusted by both JVMs. Complete setup, configure each Jenkins root URL to its external HTTPS address, and install compatible Instance Identity, Folders, Pipeline and Credentials plugins on both. Configure outbound policy to allow these specific rehearsal peers. Create source jobs under a team folder, destination folders and test identities for a requester, an independent approver, a restricted reader and a token owner. Give the requester destination creation and job configuration rights and the approver configuration rights at the protected folders. Use separate browser profiles for independent identities. Fetch the target's CLI and inspect the public commands with a configured Jenkins CLI authentication file:

```sh
target="${PROMOTION_TARGET_URL:?Set the destination HTTPS root URL without a trailing slash}"
curl -fsS "$target/jnlpJars/jenkins-cli.jar" -o jenkins-cli.jar
for command in export-bundle import-bundle list-promotion-requests approve-promotion-request; do
  java -jar jenkins-cli.jar -s "$target/" -auth "@$JENKINS_CLI_AUTH_FILE" help "$command" || exit 1
done
```

Use the [interface contract](contracts/interfaces.md) for the upload and CLI invocation formats and the [transport contract](contracts/transport.md) for archive inspection.

| Journey | Actions and acceptance evidence |
| --- | --- |
| Linked pull | Configure dev-ci on the destination folder. Compare fingerprints independently and have a source administrator accept the target for the team scope. Verify browse is denied before acceptance and works afterwards for a destination requester without a source account. Change the job's Jenkinsfile path and test password. Choose **Promote from…**, inspect a single masked update, verify the old config still runs, then apply. Check build #412, next build #413, its workspace marker and successful use of the imported password without re-entry. Time selection to completion across repeated ordinary runs and check the median is under two minutes. |
| Offline import | Export ios-nightly with a passphrase. Run `unzip -l ios-nightly.jbundle` and `unzip -p ios-nightly.jbundle manifest.json`. Verify relative paths and plugin versions, and inspect the portable secret using the documented inspection method. Upload to sandbox, entering the passphrase once. Check the unresolved scoped credential ID and masked secret. Provision the credential in scope, preview again, apply and build. Repeat export as an ExtendedRead-only user and verify the omission cannot erase an existing target password. |
| Protected release | Protect release/ and submit a selection covering protected and ordinary items together. Verify the whole request stays open without writes. Deny self-approval. Change source content, refresh as requester and check the same ID and expiry. Change content again while preserving membership and approve independently. Inspect both diffs and both identities. Repeat with a changed expanded list and require refresh. Advance the fixture clock past ordinary retention but before request expiry and apply an uploaded request. Advance another pending request past expiry and verify apply is disabled. |
| Browser handoff | Start **Promote to…** at the source with the destination session signed in. Verify a populated target preview, unchanged target XML, and an explicit target confirmation. Repeat without destination authority and verify the handoff cannot apply. |
| Folder move | Apply the 312-job fixture to an existing target with a local-only job. Compare pre/post relative paths, views, folder properties, job numbers, build records and the local-only config. Re-run unchanged. Repeat from the original fixture with the injected failure and compare every preexisting config and runtime item, the absence of each planned create, and zero successful history entries. |
| Automation | Use multipart upload with a token and explicit `apply=true` at ordinary and protected destinations. Check applied versus pending responses, token-owner attribution, request listing and independent approval through the CLI. Repeat approval concurrently and verify a single successful import. |

## Failure and operations checks

Use the harness fixtures to submit a wrong passphrase, damaged archive, duplicate path, escaping path, unloadable config and type conflict. Verify each fails before commit or rolls back. Change destination XML after preview and verify apply requires a new preview. Repeat after removing a destination permission and with a source identity mismatch. Verify unchanged destination state in every case.

Check the default 200 MB limit with oversized input, ordinary staging cleanup after apply and after 24 hours, and a seven-day unapproved request expiry. Verify history access as a reader with limited configuration visibility. Compare counter deltas, median preview-to-apply time and audit events to the completed rehearsals, including failed and unchanged cases. Inspect captured logs and history for the fixture passphrase and test password without printing their values.

For the post-release outcome, record the pre-release quarterly equivalent of 13.5 lost-after-copy tickets (54 per year). Using the same support categories and counting rules, evaluate the quarterly rate by the end of the second quarter after LTS availability against the 80% reduction threshold of 2.7 tickets per quarter.

## Working-tree rehearsal results

The Java 21 Jenkins harness migrated 312 jobs in 12 nested groups under one team folder (325 selected paths). The rehearsal took 99,562 ms including export, an injected rollback, a fresh preview and apply, and an unchanged rerun. The bundle was 126,308 bytes. At 250 ms sampling intervals the highest observed JVM heap use was 173,334,944 bytes and the highest observed size of the destination promotion store was 2,005,626 bytes. Heap includes the running test controller. The store measurement includes encrypted payloads, metadata and recovery journals.

A separate restart rehearsal interrupted a batch after updating one job and creating another. On restart the target matched the original configuration bytes, both planned creates were absent, and the restored job had zero promotion history entries.

Two independent HTTPS controllers completed the Pipeline rehearsal. Build #412 and its workspace marker survived the update. Build #413 loaded the new Pipeline script and used the rebound password. The median of three subsequent ordinary linked selection-to-commit runs was 248 ms. Protected review rejected changed membership, preserved the request ID and original expiry on refresh, and applied the latest same-list source revision.

The feature reactor passed 14 Jenkins harness tests and one CLI client test, with zero failures, errors or skips. It covered scoped credentials, ExtendedRead omissions, malformed and oversized uploads, session and token authentication, both CLI transports, stale revisions, concurrent approval, permission changes, expiry and restart recovery. The WAR and BOM quick build passed. The JavaScript suite passed 43 tests and the repository frontend lint passed in a separate run.
