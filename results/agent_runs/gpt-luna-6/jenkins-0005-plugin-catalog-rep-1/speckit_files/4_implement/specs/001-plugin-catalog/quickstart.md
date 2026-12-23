# Quickstart: Validate the Plugin Catalog

This guide describes implementation-time validation for the feature. JenkinsRule integration tests belong under `test/src/test/java/jenkins/plugincatalog/`, where Jenkins core's test harness builds and loads the matching WAR. The resolver's isolated unit tests may live under `core/src/test/java/jenkins/plugincatalog/`.

## Prerequisites

- JDK and Maven versions supported by this Jenkins checkout.
- A disposable Jenkins test controller or JenkinsRule test environment.
- For manual private-site checks, a local HTTP test server serving signed Update Center metadata and plugin archives. Do not use production credentials or a production controller.
- The feature starts disabled. Administrator permissions are required for initial configuration; a test user with `Plugins/Install` is needed to validate delegated behavior.

## Automated core validation

From the repository root, first build and install the matching WAR snapshot for JenkinsRule, then run the focused feature tests:

```sh
mvn -pl war -am -DskipTests install
mvn -pl test -Dtest=PluginCatalogServiceTest,PluginCatalogSchedulerTest,PluginCatalogConfigurationTest,PluginSourceResolverTest,PluginCatalogAuditTest,PluginCatalogAccessibilityTest test
```

The focused tests should prove:

1. First enablement creates pinned entries for every installed plugin once; disabling/re-enabling does not duplicate them, and removing a catalog entry does not uninstall a plugin.
2. Disabling the catalog suspends scheduled queue processing while preserving queued records; re-enabling resumes eligible records, and a removed entry cancels its not-yet-started actions.
3. A request preview reads at most 5 MB, completes or reports timeout within 20 seconds, follows safe redirects, returns only the first 2 KB for unknown content, and rejects untrusted or invalid metadata.
4. Two distinct eligible reviewers approve a request; duplicate approvals from one identity do not count twice; rejection requires and retains a comment; edits retain approvals and produce immutable edit history.
5. `Plugins/Install` can operate catalog entries without implying `Overall/Manage`; `Overall/Read` can request and read the queue; `Overall/SystemRead` can inspect all catalog history without mutating it.
6. Site-specific signing certificates isolate trust by site; wrong certificates fail closed; credentials are encrypted and absent from views, API data, logs, and audit URLs.
7. Ordered site resolution chooses the first trusted source, dependencies are installed before dependents, active-warning versions are skipped, and rollback uses the saved prior version or a currently available selected version.
8. Scheduled work with no cron remains queued; configured cron uses controller timezone; concurrent maintenance runs do not overlap; apply-now is administrator-only; restart waits for active jobs.
9. Completed actions and associated audit events remain readable through day 400 and become eligible for cleanup only after retention.

The expected command outcome is a passing focused test run with no changes to the existing Plugin Manager behavior.

## Manual end-to-end validation

1. Start a disposable Jenkins controller with at least one installed plugin. As administrator, enable the catalog and confirm the installed plugin appears pinned at its current version.
2. Grant a test account `Overall/Read`. Submit a site plugin request with a justification. Confirm it appears as pending and that the request owner can edit it while keeping the edit in history.
3. Grant two different accounts `Plugins/Install`. Approve with the first account and verify the request remains pending; approve with the second and verify the approved request creates/reuses the expected entry and a queued action. While the action is still queued, edit the approved request and confirm the entry/action reconcile while the original approvals and before/after edit history remain visible; verify edits are locked once processing starts.
4. Configure a maintenance cron in the controller timezone and wait for a scheduled run, or use administrator apply-now. Confirm the queue shows resolved version, source, checksum, actor, related request, status, and timestamps; confirm a running job completes before the safe restart.
5. Register a private site using a test signing certificate and optional throwaway access token. Test the connection, then serve metadata signed by another certificate and confirm it is rejected. Verify the saved token is never rendered in plain text.
6. Place the private site before the public site when both advertise one plugin. Confirm the private version resolves first. Delete the site and verify its installed plugin remains installed and the action history still records its credential-free source.
7. Log in as an `Overall/SystemRead` auditor. Verify catalog, requests, sites, queue, and history are visible and every state-changing operation is denied.
8. As a normal administrator, use the existing Plugin Manager to confirm its established install/uninstall and update-site flows remain available regardless of catalog state.

## Acceptance and performance checks

- Exercise valid and invalid previews with a throttled test server: assert the 5 MB read cap and 20-second timeout handling.
- Process 40 queued actions against a representative shared-controller test fixture. Measure downloads and safe restart against the 15-minute requirement; record fixture hardware and plugin payload sizes with the result.
- Run the repository's established UI accessibility checks for WCAG 2.1 AA, including keyboard-only review/queue/site workflows and screen-reader labels for statuses, warnings, and validation errors.

For contract fields and authorization rules, see [contracts/plugin-catalog.md](contracts/plugin-catalog.md); for persisted entities and state rules, see [data-model.md](data-model.md).
