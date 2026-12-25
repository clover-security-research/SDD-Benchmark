# Validate Shared Build Links

Run these scenarios after implementation from the repository root with JDK 21 or 25 and Maven 3.9.6 or newer. Use a disposable Jenkins home. The proposed harness suite names start with SharedBuildLink.

```sh
mvn -am -pl war,bom -DskipTests clean install
mvn -pl test -Dtest='SharedBuildLink*Test' test
mvn -pl war hpi:run
```

Open the development controller at http://localhost:8080/jenkins/. Configure its root URL, enable sharing, remove anonymous read and grant an engineer Job/Read in one folder. Prepare a parameterized build with a choice, a noneditable secret, masked log output, JUnit results, two archived files and a connected upstream/downstream chain. Use a second unrelated job with the same build number. Configure a controlled SMTP sink and supported chat test destination for delivery scenarios.

1. **Compare scopes.** Create a summary-only link in the sidebar, then a console/artifacts link via CLI using the [creation contract](contracts/shared-build-links.md). Submit equivalent JSON with an API token. In a signed-out window open each URL and its api/json in alternating order. Confirm label, summary and optional keys match each scope. Request a broader link's section under the narrower URL and expect 404. Confirm an included console polls every five seconds, masks the fixture secret in both formats and stops polling on completion. Remove the creator account and repeat holder reads. Repeat with a configured resource root and a context path.
2. **Withdraw and restore.** As job configurer revoke one link and retry a previously visited page, JSON and download immediately; expect 410. Suspend the parent folder, check its sibling remains accessible, then resume. Only otherwise live links return. In harness tests advance the clock past expiry, reduce then increase maximum lifetime, restart, rename/move the job, then delete and recreate it at the original name/number. Expect preserved identity across moves, terminal expiry/revocation and 404 after deletion. Test inherited read, implication disabled, explicit Share, creation, extension, duplication and both management roles.
3. **Resume and exhaust.** Create a cap-three link. Save a transfer URL, interrupt a large download, then run the commands below with the same URL to resume and compare bytes against the archive fixture. Complete a second file, then start two independent transfers against the final slot. At most one can complete. Refresh the list and try a fresh download to see the [exhaustion message](contracts/shared-build-links.md); Summary still opens. Repeat with overlapping ranges, HEAD, a dropped reservation and restart.
   
   ```sh
   curl --fail --limit-rate 64k --max-time 2 -o image.bin "$TRANSFER_URL"
   curl --fail -C - -o image.bin "$TRANSFER_URL"
   cmp image.bin "$EXPECTED_FILE"
   ```

4. **Read a case and retry.** As a holder open a failing test case, edit a valid choice and submit Run again with executors paused. Expect queued state, then run number and progress after restoring an executor. Verify attribution in Jenkins and preservation of the secret parameter without its appearance in holder responses. Try an invalid choice and disable the job before another submission; neither queues work.
5. **Follow release evidence.** Enable Related builds and add a downstream run after sharing. Follow a named nested-folder build, then follow its own relationships. Verify unrelated same-number requests yield 404, suspended intermediate nodes hide evidence beyond them, cycles terminate and duplicates appear once. Related pages and their direct artifact/retry paths cannot serve original-only sections.
6. **Deliver.** Send test to a supported chat fixture, inspect exact status/body including markup rendered as text, then exercise a redirect and a connection timeout. Verify proxy use and rejection of unsupported redirect targets. Test all four providers, Mailer and each plugin-absent state. Schedule a running build, finish with ABORTED, return controlled failures, advance the harness clock through 1, 5 and 15 minutes and inspect delivery status after restart. Revoke before a due retry and verify the sink sees no further attempt. Confirm five-entry per-user history and sanitized logs, audit events and opt-in aggregates.
7. **Measure scope isolation and memory (SC-005).** Use 40 separately labeled links with mixed sections to one finished release. Poll HTML and JSON every 30 seconds for at least 100 rounds. Assert allowed fields, labels and denied section paths for each holder each round. Sample the retained size of any reusable finished-page content each round using heap inspection or cache instrumentation. Report nearest-rank p99 in bytes and require less than 64,000,000. With the proposed uncached renderer verify no rendered page remains reachable from shared storage after each round.

Use fresh-home and upgraded-home fixtures for the weekly enablement boundary, including wizard bypass, and check all eight holder locales. SC-004 passes when the signed-out journeys above complete with zero disclosure outside scope. For SC-001–003, record the baseline anonymous-read cohort before rollout, compare its grants at day 90 after LTS (target ≥30% removed), measure design partners' median ready-to-first-view time (target <5 minutes) and count first-quarter sharing support tickets (target <10). These release measurements require field data.
