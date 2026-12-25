# Validate the plugin catalog

Run these scenarios after the implementation lands. Use a disposable controller home, JDK 21 or 25, Maven 3.9.6+ and the checkout's normal build dependencies. From the repository root build the WAR and start the development controller:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Open `http://localhost:8080/jenkins/`. Use a restart-capable lifecycle for build-drain acceptance. In the planned harness suite use a dummy security realm, MockAuthorizationStrategy, a controllable clock, a local HTTP proxy with request capture, signed project/private fixture sites and generated test plugin archives. Give Ola Overall/Read, Tomasz and Rita Overall/Read plus Plugins/Install, and a separate account Overall/Administer. Include SystemRead and Manage-only privilege checks. Run the proposed catalog tests and existing integration regressions from a separate shell:

```sh
mvn -pl test -am -Dtest='*PluginCatalog*Test,hudson.PluginManagerTest,hudson.model.UpdateSiteTest' -Dsurefire.failIfNoSpecifiedTests=false test
```

Confirm the test report actually lists the catalog suites. The quick-build profile skips tests. See the [interface contract](contracts/catalog.md) for roles and [data model](data-model.md) for expected transitions.

1. **Enable and delegate.** Start with an installed plugin. Confirm the catalog defaults off, then enable it in Manage Jenkins → Security → Plugin catalog. Verify one exact pin per installed plugin. Disable and re-enable across a restart and check preserved history. Queue an upgrade and remove the entry before the window. Verify a visible cancellation and unchanged installed bytes. Try the same administrative operations as a Steward and a reader through direct form submissions. Verify access denial and preserved administrator upload/removal.
2. **Request through installation.** Set a cron window, file a single compatible plugin request as Ola, approve as Tomasz and verify zero new actions. Approve as Rita, including concurrent retries. Verify one Latest patch entry and one linked action. Run a build across the window, then release it. Check the build finishes before restart and the returned controller reports the installed version and digest. Repeat without cron and confirm the queue waits for administrator Apply now.
3. **Resolve an internal patch.** Serve the same ID from both sites. Register the private fixture first with its PEM and token. Test the connection and compare signature result/count with the fixture. Publish 5.7.1-nw1 after 5.7.0-nw3. Trigger a window and check the private patch, source, checksum and dependency order. Inspect proxy captures for correct credential scope across redirects. Inspect HTML, JSON, export and logs for absent token values. Verify a different Steward cannot manage this site.
4. **Correct a source.** File a landing-page URL. Check status, content type and at most 2 KB of inert diagnostic text. Replace it with a valid archive and inspect manifest identity, constraints, size, digest and edit trail. Try wrapped and unwrapped multi-plugin metadata and select exactly one ID. Exercise oversized, delayed and denied-redirect fixtures. Measure elapsed wall time and bytes at the client boundary. Expect at most 20 seconds and 5 MB per preview, including redirects. Change the archive after review and verify installation is skipped.
5. **Reconstruct decisions.** Let Tomasz file and approve twice. Verify one sign-off. Edit justification, obtain Rita's approval and compare both revision numbers and timestamps in the export. Separately reject a request with a comment and verify it closes without work. Advance the clock to just before and just after completion plus 400 days. Verify row expiry and persistent export evidence.
6. **Recover and fail safely.** Exercise scheduled restore from a verified backup and immediate restore from a still-listed version without a backup. Verify safe restart, initiating user, dependency checks and policy resumption next window. Repeat with a warning on each of the root, dependency and rollback versions, an unavailable warning feed, withdrawn release, incompatible core and bad checksum. Verify affected actions stay unapplied, warnings link the advisory, and independent eligible actions finish. Interrupt a window after staging and after replacement, reload and replay the same trigger. Verify no duplicate install.
7. **Inspect and measure.** As Ola inspect the queue page and run the following request with a disposable read account's API credentials. Compare rows, versions, redaction and timestamps. Repeat with SystemRead and verify keyboard traversal, screen-reader labels/status, focus, contrast and error feedback against WCAG 2.1 AA. Follow each repository setup example using its stated metadata path and token scope.

```sh
curl --fail --user "$CATALOG_USER:$CATALOG_API_TOKEN" http://localhost:8080/jenkins/plugin-catalog/queue/api/json
```

For the April partner trial, time a representative 40-action window from start through controller return, including running-build drain (target under 15 minutes). Record median filing-to-install business time against the partner calendar (under one business day), administrator interventions after setup (zero) and warned installs (zero). Group filings by month, compute filing-to-approval and filing-to-install intervals from linked records, and divide rollback actions by applied changes using the same reporting period. Compare dated before/after counts of Overall/Administer holders using the partner's authorization backend, including group membership. Retain the denominator, calendar and window workload with results.
