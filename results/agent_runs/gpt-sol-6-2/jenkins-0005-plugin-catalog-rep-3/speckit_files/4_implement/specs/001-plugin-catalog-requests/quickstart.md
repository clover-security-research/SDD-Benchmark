# Validate the plugin catalog

Run these scenarios after implementation. Use the checkout's supported JDK, Maven and a disposable Jenkins home. Prepare benign HPI/JPI fixtures, signed local metadata and a private HTTPS fixture server with development trust configured. Include duplicate plugin IDs across sites, versions from multiple release lines, a required dependency, an advisory fixture and a slow preview response. Use the [interface contract](contracts/plugin-catalog.md) and [state model](data-model.md) for expected fields and transitions.

From repo root build the WAR and run the feature integration suite once it exists.

```sh
mvn -pl war -am -DskipTests package
mvn -pl test -am -Dtest='PluginCatalog*Test,PluginManagerTest,UpdateCenterTest' -Dsurefire.failIfNoSpecifiedTests=false test
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

1. **Set up delegation.** Provision an administrator, a reader, two Stewards, a Manage-only user and a SystemRead auditor. Confirm the catalog ships disabled. Enable it and check installed pins and audit. Disable and re-enable it to verify edited policies survive. Verify existing administrator upload, removal and dynamic installation with disposable fixtures.
2. **Complete a request.** Register and test a private site, schedule a window, then as the reader file a request. Approve twice as one Steward, edit as the requester, and approve as the other Steward. Check one action, both reviewed revision IDs, active installed version after restart and an export visible to the auditor. Repeat with simultaneous reviewers and an overlapping window trigger. Check rejection requires a comment and an unrelated reader cannot access the request.
3. **Exercise sources and policies.** Test an owned private site's signature and plugin count, move it ahead of the public source, and confirm first-source selection and ownership enforcement on edit/delete/reorder. Convert an existing custom site. Verify patch stays within its line, Latest uses compatible releases, pinned retains exact version, and an upgrade never downgrades. Verify deleted sources, removed entries, failed refresh, incompatible core and missing dependencies have visible outcomes.
4. **Validate preview.** Preview standard and wrapped metadata, select a plugin from a multi-plugin response, and preview a small direct archive. Replace source with a test login page or 404 and confirm the inert diagnostic, then correct it. Measure the shared 20-second and 5 MB bounds with fixture counters. Check destination enforcement on redirects, configured proxy routing and absence of fixture tokens in forms, API and logs.
5. **Apply and recover.** Queue install with empty cron, verify it waits, then Apply now as administrator. Exercise advisory rejection for roots and dependencies, checksum mismatch and interrupted staging. Upgrade and roll back using a verified backup and a source-listed fallback. Hold an active build during safe restart, check waiting status and confirm success only after expected activation. Verify automatic upgrades stay suppressed after rollback.
6. **Verify access, retention and rollout.** Compare the queue and its JSON endpoint as reader and auditor. Verify direct writes and exports obey the permissions matrix and terminal records cross the 400-day boundary using a test clock. Reconcile audit outcomes and provenance with queue records. Validate keyboard, focus, labels and WCAG 2.1 AA. On design-partner controllers, measure 40 actions under 15 minutes when build draining permits, median request-to-installed under one business day, monthly request count, elapsed approval time, rollback rate and before/after administrator counts. Record draining time separately.

## Local execution record

The Maven WAR build and SpotBugs checks passed. The targeted Plugin Catalog, Plugin Manager, and Update Center suites passed all 56 tests across the core and integration modules.

On a disposable packaged controller, first enablement, installation with a required dependency, build-draining upgrade, and immediate rollback from a verified backup completed. Startup reconciled the expected active versions. The authenticated HTTPS private-site fixture verified its signature and reported two plugins. A second disposable controller used matrix authorization to verify two distinct reviews across revisions, denial to an unrelated reader, a SystemRead-only export, and activation after the scheduled restart.

A single maintenance window activated 40 small local fixture plugins in 21.6 seconds from Apply now through startup reconciliation, with no active build. In a separate upgrade run, Jenkins spent approximately 19 seconds waiting for the active build to drain after committing the upgrade. The built-in restart delay and controller startup followed that interval.

A Chromium and axe scan of the catalog landing, entries, requests list, request details, sites, and queue pages reported zero automated WCAG 2.1 A/AA violations. Keyboard focus followed the entry form from plugin ID through policy, version, and notes. The scan identified manual checks for ARIA attributes and color contrast. Design-partner measurements, an external Configuration as Code round-trip, and formal WCAG 2.1 AA acceptance remain pending.
