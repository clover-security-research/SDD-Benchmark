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

## Local implementation validation, 2026-12-25

JDK 21.0.13 and Maven 3.9.11 built the WAR. The focused Maven run executed tests in both modules. Vitest ran 45 tests. The browser tests used Chromium and the packaged WAR with fresh controller homes. The catalog uses a shared Jelly shell and hash navigation. Frontend tests live under `src/test/js` to match the Vitest include pattern.

- Enabling in Security showed the catalog. Saving a pin, queuing an install, filing a justified request and refreshing the project feed worked in the browser. The signed project feed returned 2,140 plugin IDs at the time of the check.
- A window skipped an unavailable pin and installed `antisamy-markup-formatter` version `173.v680e3a_b_69ff3`. Queue showed an installed result with a SHA-256 after the safe restart. A JenkinsRule trial blocked an active advisory without writing the archive.
- The automated axe scan reported no WCAG 2.0/2.1 A or AA violations inside the Catalog, Requests, Queue, Sites or History panels. A separate Vitest interaction submitted the keyboard reorder form with a crumb and verified focus and announcement. These checks do not establish full accessibility conformance.
- A second local controller installed 40 synthetic manifest-only plugins from a locally signed fixture feed. The window started at 22:54:10.686 UTC and reconciled 40 installed results at 22:54:35.783 UTC. No build was running in this first trial.
- A second 40-action window upgraded the synthetic plugins to 1.0.2 while a 30-second freestyle build ran. It started at 22:55:51.258 UTC, drained the successful build, requested one restart and verified all 40 installed results at 22:56:41.797 UTC (50.54 seconds).
- Latest patch advanced a fixture from 1.0 to 1.0.1. Immediate rollback restored the backup at 1.0 while an unrelated action remained pending. The next ordinary window restored 1.0.1 under the unchanged Latest patch policy.
- The preview trial required a single ID for a 40-plugin feed, accepted the selected ID, parsed a direct JPI manifest, and rendered a short HTML login response as diagnostic text. A redirect to a slow server initially took 20.43 seconds end to end. Reserving two seconds for persistence and rendering reduced the repeat to 18.63 seconds.
- Cancelling quiet mode while a second build was running left the window open with an awaiting-restart action and manual restart instructions. On that disposable controller, substituting the earlier archive before manual restart produced a failed result with a loaded-version diagnostic. The Queue export matched the actions in the page response.
- The history report on the synthetic controller counted 6 submissions, 42 verified upgrades and 1 rollback for December 2026. These are fixture counts only.

Partner measurements require participant access, business calendars and dated administrator inventories. Local measurements cannot establish the partner acceptance criteria.
