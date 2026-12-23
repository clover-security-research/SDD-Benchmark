# Quickstart: Plugin Catalog Validation

This guide validates the feature end to end after implementation. Use an isolated Jenkins test controller and disposable plugin artifacts/update-site metadata; plugin installation and restart behavior must not be tried against a production controller.

## Prerequisites

- A checkout of this repository with the Java/Maven version supported by the Jenkins build.
- Node.js 24+ and Yarn 4 if frontend assets or JavaScript tests changed.
- A disposable Jenkins home and two distinct users granted the catalog steward/reviewer permission, plus a read-only requester.
- A test update site signed by a test certificate and one plugin fixture with a dependency; include an active warning for a separate test version.
- Proxy settings suitable for the test controller if the environment requires an outbound proxy.

## Build and focused checks

From the repository root, build core and its required modules and run the catalog-focused JUnit tests added with implementation:

```sh
mvn -pl core -am -Dtest=PluginCatalogTest,PluginCatalogRequestTest,PluginCatalogUpdateSiteTest -Dsurefire.failIfNoSpecifiedTests=false test
```

If shared frontend code changed, install locked dependencies and run frontend tests/lint:

```sh
yarn install --immutable
yarn test
yarn lint
```

For a packaged controller smoke test:

```sh
mvn -pl war -am -DskipTests package
```

These commands are validation instructions for implementation; the planning step does not run tests or modify source code.

## End-to-end scenarios

1. **Bootstrap and access**: Start with installed test plugins and catalog disabled. Enable as administrator. Confirm one pinned entry per installed plugin. Disable the catalog, install another fixture through the administrator Plugin Manager, then re-enable and confirm the new installed plugin is added without duplicating existing entries. Confirm a read-only user can browse entries but cannot invoke write POST routes.
2. **Request, preview, and approval**: As the reader, submit one request for a registered-site plugin with a justification. Submit an external URL request for a fixture up to 5 MB and verify the preview shows plugin ID/version/core requirement/dependencies/size. Exercise an unsupported response, a redirect, a response above the cap, and a slow response; verify capped diagnostics or a clear error within 20 seconds. Approve as one eligible reviewer and confirm it remains pending; approve as a second distinct reviewer and confirm it becomes approved, creates/updates the catalog entry, and queues an action. Repeat with the requester as one reviewer only when that account has reviewer permission.
3. **Edit and reject history**: Edit a pending request as its owner and confirm prior approvals remain and the edit appears in history. Reject a separate request with a comment and verify the request closes and both decision actor and time are visible. Export approval history and confirm the CSV is parseable and contains no credential data.
4. **Source trust and precedence**: Register a private site with a test certificate and masked credential. Test a valid and invalid signature. Configure overlapping plugin versions on two sources and confirm the first configured site supplies both the plugin and its dependency. Enable catalog on a controller with existing custom update sites and confirm their settings and relative positions remain unchanged.
5. **Window, warnings, and restart**: Queue a safe install and an install with an active warning. Confirm the warning blocks installation and the action reports a linked reason. With a configured window, confirm actions wait until the next window; without one, confirm they wait for administrator apply. Complete a batch with running builds and confirm Jenkins waits for the builds before a single safe restart. Inspect action version/source/download URL/SHA-256/actor/request/timestamps afterward.
6. **Rollback and retention**: Roll back one plugin with a retained previous version and one without, selecting an available version for the latter. Confirm both use the safe restart path. Verify completed history is queryable and remains retained through day 400; verify expired terminal records become eligible for pruning while active records remain.
7. **Accessibility and role boundaries**: Complete request, review, site test, queue review, and rollback with keyboard-only interaction and a screen reader. Check labels, focus order, validation/error announcements, contrast, and status announcements against WCAG 2.1 AA. Attempt every mutation as an unauthorized reader and verify the server rejects it.

For field relationships, transitions, validation, and retention rules, see [data-model.md](data-model.md). For route permissions and form behavior, see [contracts/stapler-ui.md](contracts/stapler-ui.md).
