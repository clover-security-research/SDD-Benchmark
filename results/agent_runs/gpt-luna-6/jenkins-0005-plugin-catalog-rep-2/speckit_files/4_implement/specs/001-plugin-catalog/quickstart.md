# Quickstart: Plugin Catalog Validation

This guide describes implementation-phase checks for the catalog feature. It uses the Jenkins core test harness and the repository frontend test runner. Network sources should be deterministic test fixtures; validation must not depend on the live public update center.

## Prerequisites

- JDK and Maven versions supported by this Jenkins checkout.
- Node.js 24 or newer and Yarn 4.18.1.
- The implementation's `PluginCatalogTest`, `PluginCatalogStaplerTest`, and `PluginCatalogSchedulerTest` in `core/src/test/java/jenkins/plugin/catalog/`.
- The implementation's Vitest coverage in `src/test/js/plugin-catalog-ui.test.js`.
- For JCasC checks, Configuration as Code plugin available to the Jenkins test harness.

## Run Focused Validation

From the repository root, run the catalog backend and frontend suites:

```sh
mvn -pl core -Dtest=PluginCatalogTest,PluginCatalogStaplerTest,PluginCatalogSchedulerTest test
yarn test src/test/js/plugin-catalog-ui.test.js
```

Expected result: Maven reports all targeted Java suites passing, Vitest reports the catalog UI tests passing, and neither suite makes an uncontrolled external network request.

## End-to-End Scenarios

1. **Enable and inventory**: Start a Jenkins test controller with installed plugin fixtures and the catalog disabled. Enable the catalog as Overall/Administer. Confirm every installed plugin appears pinned to its installed version; disable and re-enable and confirm entries and policies are not reseeded.
2. **Request and approve**: Sign in as an Overall/Read user, request a plugin from a registered fixture site, and confirm the request shows source, optional version, dependencies, and current warning state. Approve the current revision as two distinct Plugins/Install users. Confirm the request closes as approved, one catalog entry is created with Latest patch (or Pinned for an explicit pin), and one install action is queued. The requester can inspect the status and timestamps.
3. **Edit after approval**: Record an approval, edit the request as its requester while still pending, and verify the new revision is visible, the old approval remains in history, and it does not count toward the new revision's two-approval threshold.
4. **Source preview bounds**: Preview a valid update-site document and plugin archive fixture. Verify plugin ID, version, required core version, dependencies, and size. Exercise redirect, malformed response, 404/login/portal response, timeout, and >5 MB fixtures. Confirm unrecognized body output never exceeds 2 KiB and that the configured proxy/client policy and redirect validation apply.
5. **Private source trust and order**: Register a private site with a valid test certificate and token. Confirm connection check reports plugin count and valid signature, token is not returned by forms or JSON, and invalid signature is rejected. Put the same plugin on private and public fixtures and confirm the first configured private site is selected, including for dependencies. Remove the site and confirm installed plugin state is unchanged.
6. **Policy, security, and queue**: Queue installs/upgrades for pinned, Latest patch, and Latest entries. Apply a maintenance run. Confirm Latest patch stays on its major/minor line, dependencies are included, warned versions are skipped with advisory links, and each action records resolved source, exact URL, SHA-256, actor, status, and timestamps. Confirm an unavailable or changed fixed artifact fails visibly rather than silently substituting another artifact.
7. **Rollback and safe restart**: Roll back a plugin with a retained prior artifact, then one without it by selecting a still-listed source version. Confirm both run through the queue, safe restart is requested when needed, and the test harness observes Jenkins' wait-for-running-builds behavior.
8. **Authorization and accessibility**: Verify Overall/Read can browse/request but cannot steward or admin; Overall/SystemRead is read-only; Plugins/Install does not grant Overall/Manage or Overall/Administer; catalog mutation endpoints reject unauthorized requests even when called directly. Navigate all pages and form/error states by keyboard, inspect accessible names/focus order, and perform the project's documented screen-reader check for WCAG 2.1 AA.
9. **Persistence, export, and retention**: Restart the test controller during a queued/running action and verify reconciliation. Retrieve queue/history JSON and confirm its required fields and secret redaction. Advance the test clock past 400 days and verify completed actions remain available at day 400 and are eligible for pruning only after the minimum retention period.
10. **JCasC**: Load a YAML fixture containing `pluginCatalog` settings for enabled state, entries, schedule, and private site definition. Confirm values are applied, a secret stays encrypted/write-only, and reloading declarative settings leaves operational request and action history intact.

The API field contract is in [contracts/stapler-api.md](contracts/stapler-api.md); record relationships, states, and validation rules are in [data-model.md](data-model.md).
