# Validate Plugin Catalog after implementation

Use a disposable controller, JDK 21 or 25 and Maven 3.9.6+. From repository root run the proposed catalog tests and launch the development WAR as in CONTRIBUTING.md.

```sh
mvn -pl war -am clean install -DskipTests
mvn -pl core,test -am -Dtest='*PluginCatalog*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Use harness fixtures for two signed sites with overlapping IDs, a recording proxy, test PEM and dummy token, vendor responses, warning feed, test plugins and a controllable clock. Use a restart-capable WAR for real restart timing. Create reader Ola, two distinct Stewards with Read and Install, a Manage-only delegate with Read, a SystemRead auditor and an administrator. Enable optional permissions in the fixture. Follow the [interface contract](contracts/catalog.md) and compare persisted [records](data-model.md).

1. Start with installed plugins and custom sites. Verify disabled default, enable under Security and compare pins and site order. Try direct form and JSON access across roles. Verify denied changes leave state intact. Queue without cron, disable, restart and re-enable. Confirm preserved work waits for admin Apply now. Remove an entry and confirm its queued upgrade cannot run and installed copy remains.
2. Configure a local cron window. File pipeline-graph-view 3.4 as Ola. Vote twice as one Steward, edit reason as Ola and race second approvals. Expect two distinct votes, one Latest patch entry and one action. Compare Queue with its JSON as Ola. After restart verify the viewer loads and auditor export links both revisions to installation. Repeat with Steward self-vote and separately with commented rejection.
3. Test private git with correct and mismatched PEM, then signature override. Verify owner-only moves and admin conversion. Publish 5.7.1-nw1 over 5.7.0-nw3 with newer public git. Expect private patch and private-first dependencies. Break preferred refresh and verify no substitution. Inspect proxy redirects, logs, exports and HTML for token leakage.
4. Preview login HTML, slow and oversized streams, wrapped multi-plugin metadata and a corrected archive. Measure total bytes and wall time against 5 MB and 20 seconds. Verify inert diagnostic, selection and changed digest rejection.
5. Exercise immediate saved rollback during a build and scheduled listed rollback without backup. Inject warnings for each path, vendor and required dependency. Verify zero warned installs, linked advisories and unrelated successes. Test incompatible core, missing pin and mismatched checksum separately. Expect one safe restart after changes and none after empty runs.
6. Interrupt during replacement and verify reconciliation without duplicate work. Advance clock across 400 days after completion and compare UI and JSON expiry. Reconcile audit file and logger by event ID. Check keyboard-only reordering, focus, labels, contrast and screen-reader announcements against WCAG 2.1 AA.
7. At each partner time 40 actions from window start through readiness, including build wait, targeting under 15 minutes. Report wait separately. Group requests by filing month, join approval and installation times by ID, and measure median filing-to-install for installed requests using partner business calendars. Target under one business day. Report completed rollback operations divided by completed change operations and compare administrator counts from pre/post access reviews.
