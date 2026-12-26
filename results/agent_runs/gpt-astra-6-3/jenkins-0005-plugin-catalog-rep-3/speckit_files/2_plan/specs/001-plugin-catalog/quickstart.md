# Validation guide

Run after implementation from the repository root with JDK 21 or 25, Maven 3.9.6+ and the Jenkins Maven repository configured per CONTRIBUTING.md. The test names below are planned suites.

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='PluginCatalog*Test' -Dsurefire.failIfNoSpecifiedTests=false test
export JENKINS_HOME="$(mktemp -d)"
mvn -pl war hpi:run
```

Confirm both modules report executed catalog tests. Use the development server for UI checks and a disposable restart-capable controller for real lifecycle trials. Use local fixture servers from the planned integration suite with a recording proxy, signed project and private feeds, a test PEM and dummy token, multiple versions, dependent archives and a mutable warning feed. Configure administrator, reader, two readers with Plugins/Install, Manage-only and SystemRead auditor accounts. Enable optional permissions in the test harness. Compare [web contract](contracts/catalog.md) and [state transitions](data-model.md).

1. Start with installed plugins and custom sites. Confirm default off, enable under Security and verify pinned import and order. Disable, restart and re-enable. Expect no duplicate import or suspended execution. Verify Manage cannot administer the catalog and direct POSTs enforce ownership and crumbs.
2. As reader file pipeline-graph-view 3.4 with justification. Approve once, edit and race two final submissions. Expect one Latest patch entry and one linked action. Separately verify self-approval counts once, commented rejection closes and closed edits fail. Check exported revision attribution.
3. Leave cron empty and confirm waiting. Apply now while a build runs. Verify one restart after drain and Installed only after reload. Compare Queue with the following authenticated read using a test account and API token supplied through curl’s password prompt.

```sh
curl --fail --user reader http://localhost:8080/jenkins/plugin-catalog/queue/api/json
```

4. Schedule every minute on the disposable controller. Publish 3.4.1 and 3.5 together and expect only 3.4.1. Test Latest across majors, pinned absence, removal before execution, overlapping triggers and interrupted replacement. Confirm unrelated work proceeds and no duplicate writes occur.
5. Have a Steward register a signed Artifactory or Nexus fixture, test count and trust, then prioritize private git 5.7.0-nw3 → 5.7.1-nw1. Deny another Steward’s changes. Check proxy traces, redirects, logs, JSON, exports and forms for token isolation. Repeat with wrong PEM, changed checksum and missing dependency.
6. Preview login HTML, wrapped and plain feeds, multi-selection, direct archives, oversized and slow responses. Verify inert excerpts, required selection, editable errors, byte and deadline limits and vendor-only install origin. Check keyboard navigation, focus, contrast, screen-reader announcements and reorder controls against WCAG 2.1 AA.
7. Inject warnings after approval for roots, libraries, automatic upgrades and rollback. Expect zero warned installs and blocked parents. Perform safe immediate backup restore with unrelated work pending, then scheduled site rollback without backup. Verify no restart for unchanged windows. Simulate cancelled restart and loaded-version mismatch.
8. Advance fixture clock across 400 days and check pruning. Match both audit sinks and exports to reviewers and outcomes. At each partner repeat request, private test and rollback without admin intervention. Time 40 actions through build drain and restart against 15 minutes. Compare monthly metrics and administrator inventories, verifying median fulfillment under one business day.
