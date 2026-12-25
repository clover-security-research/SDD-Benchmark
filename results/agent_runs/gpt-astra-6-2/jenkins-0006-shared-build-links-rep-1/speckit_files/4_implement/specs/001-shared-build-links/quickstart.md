# Validate Shared Build Links

Run after implementation from the repository root with JDK 21 or 25, Maven 3.9.6+, a disposable controller home and sufficient disk for a 3 GB artifact. Build the WAR and start a preview instance.

```sh
mvn -am -pl war,bom -Pquick-build clean install
export JENKINS_HOME="$(mktemp -d)"
java -Djenkins.share.ShareLinks.enabled=true -jar war/target/jenkins.war --httpPort=8080
```

Install compatible Matrix Authorization, Folders, JUnit and Mailer plugins. Configure controller URL, a local test SMTP sink, two sibling folders, a sharer, job owner and administrator. Disable anonymous read. Configure a parameterized build with string, choice and protected parameters, masked console output, a JUnit XML case and an archived image. Create an upstream release and a downstream deployment triggered by it. Use signed-out sessions for all holder checks.

1. **Summary and scope.** Create a Summary link in the dialog, another with Console via CLI and one via JSON. Compare summary fields against the build. Alternate requests from the same browser for the first two links. Only the second serves console. Disable the creator account and recheck both. Use the [contract](contracts/shared-links.md) for routes and failures.
2. **Management.** Toggle the global read implication under matrix ACLs, verifying explicit folder-inherited Share still works for readers. Extend and duplicate as creator. Revoke the copy from the job tab. Disable one folder, then the controller. Verify the next HTML, JSON, log, file and rerun request for each affected link returns 410. Re-enable and verify only otherwise live links recover. Check expiry with a controlled clock and retained build. Rename/move the job, restart the controller and reuse the same URL. Delete the build and check 404 and removal of pending sends.
3. **Firmware quota.** Create a three-download link. Fetch a prefix, retain the final transfer URL and resume as below. Compare the result to the original image with cmp. Check a single counted download. Interrupt without resuming and confirm no increment. Race two independent attempts for the final slot. At most one completes, and exhaustion leaves Summary available.
4. **External QA.** Inspect failed case details and download masked text. Watch the running console across two five-second intervals. Confirm refresh stops after completion. Queue with an edited choice. Verify cause text, protected parameter preservation and queue-to-run progress. Disable the job between render and submit and verify refusal with no new build number.
5. **Release evidence.** Finish a downstream build after issuing a link. Open it from the release then follow an upstream case page. Try an unrelated address, a deleted build and a path crossing a disabled folder. Verify no identifying content. Seed repeated/cyclic causes in harness fixtures and verify termination and deduplication.
6. **Notifications.** With a provider transport fixture, return a rejection containing markup and confirm exact inert status/body in Send test. Exercise approved redirect, denied destination, proxy and timeout. Finish and abort deferred builds. Advance the harness clock through retry intervals and restart between attempts. Confirm final cards or visible failure, suppression after revocation and isolation of recent URLs between users. Verify Mailer delivery and behavior with Mailer or JUnit absent.

With the authenticated build URL, username and API token in BUILD_URL, SHARE_USER and API_TOKEN, create a link and poll anonymously.

```sh
curl --fail-with-body -u "$SHARE_USER:$API_TOKEN" -H 'Content-Type: application/json' \
  --data '{"label":"Vendor status","days":7,"sections":[]}' "$BUILD_URL/share/create"
curl --fail-with-body "${SHARE_URL%/}/api/json"
```

Set SHARE_URL to the returned URL. For the firmware trial set FILE_URL to the file link and ORIGINAL to the local archived input. Treat the effective URL as confidential.

```sh
TRANSFER_URL=$(curl -fsSL --range 0-1048575 -o image.part -w '%{url_effective}' "$FILE_URL")
curl -fsS -C - -o image.part "$TRANSFER_URL"
cmp "$ORIGINAL" image.part
```

**Integration and load gates.** Run the proposed harness tests with the reactor command below, verifying the test report contains the new suite. Repeat authenticated creation and anonymous reads with a configured resource origin and non-root context path. Check all eight holder locales, keyboard access, no navigation into ordinary Jenkins, and ordinary controller CSRF enforcement.

```sh
mvn -pl test -am -Dtest='SharedBuildLinks*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

In the workload fixture give 40 recipients distinct links with alternating scopes and poll a finished release every 30 seconds for ten minutes. Revoke one link and add a downstream build mid-run. Assert scope and first-request policy enforcement on each response, and appearance of the new eligible relationship. Sample retained shared-page buffers/cache weights per second (include in-flight rendering buffers), report p99 bytes and require less than 64 MB. Repeat with an actively updating build to verify freshness. Confirm audit events contain non-redeemable references and weekly telemetry respects opt-in.

## Implementation validation

The December 24, 2026 preview build used JDK 21 and a controller under `/jenkins/`. With anonymous read disabled, the ordinary build API returned 403. Authenticated REST creation returned 201. The signed-out Summary and scoped Console routes returned 200, and Summary-only links returned 404 for Console and its script. The holder pages returned no-store and no-referrer headers. The localized titles matched all eight requested languages and an unsupported language fell back to English.

A Chromium trial submitted the authenticated Share dialog using the keyboard. In a fresh signed-out browser context, Tab and Enter opened the shared Console, then submitted Run again and displayed its assigned build number.

The feature sources compiled against the published Jenkins 2.543, 2.545, and 2.552 core APIs. The rollout's adoption, median first vendor view, and support-ticket criteria require consenting partner observations during the 90-day and first-quarter windows after the planned May 2027 LTS. Those windows have not started.

The ten-minute workload passed with 40 independent grants, mid-run revocation, and a new downstream deployment. Two ten-minute trials measured p99 upper bounds of 8,580,808 and 7,589,168 bytes for shared-page storage. The artifact trial compared the SHA-256 digest of a resumed 1 GiB file after controller restart and exercised simultaneous attempts for the last slot, HEAD, unlimited empty-file downloads, exhaustion, and continued Summary access.

The final Maven reactor passed all 19 Shared Build Links integration tests and all 43 frontend tests. Its ten-minute trial measured a p99 storage upper bound of 6,043,720 bytes. Configured SMTP delivery, completion after abort, and restart between retries passed with controlled destinations.
