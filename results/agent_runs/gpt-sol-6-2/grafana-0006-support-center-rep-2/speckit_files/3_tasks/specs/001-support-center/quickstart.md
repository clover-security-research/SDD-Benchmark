# Validate Support Center

Run these checks after implementation from the repository root. Use the Node and Go versions pinned by the checkout and a clean local Grafana configuration. Read the [HTTP and UI contract](contracts/http-and-ui.md), [recipe format](contracts/recipe.md) and [lifecycle rules](data-model.md) for expected interfaces.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=supportCenter make run
```

In a second shell run `pnpm start`. Open `http://localhost:3000` and sign in using the local development admin account. Enable org bundles and sharing in the Support Bundles config. Add a local test publisher and an approved test HTTP destination through operator configuration. Prepare two orgs, separate org admins, an editor, one server admin, and a delegated team reader where Enterprise RBAC is available. Add healthy, failing and unsupported data source fixtures. Use synthetic credentials, logs and responses with known markers.

| Scenario | Procedure and expected result |
| --- | --- |
| Org collection | Under Administration → Support create a default bundle, then repeat with a datasource subset and approved endpoint. Observe pending then complete. Inspect the expected collectors, log excerpt or explicit empty log result, replica and per-target outcomes. Exercise unsupported health, DNS/TLS failure, timeout and rejected destination cases using local fixtures. Confirm capture gaps are explained and the other checks finish. |
| Artifact safety | Seed fixtures with credential markers, cross-org log entries and HTML-like text. Check the manifest, viewer, HAR, archive and generated command for safe output. Confirm the body cap and verify that disallowed redirects do not reach their destination. Try each bundle and share management API from the other org, including direct UID requests. The editor receives no default access. The delegated reader can read in its assigned org and cannot mutate. |
| Shares | Create three labeled links for a sanitized archive larger than 25 MB and confirm the fourth is rejected. Open a share in a signed-out browser, view a file and download the archive. Verify only the download updates count and last-download time. Set a short lifetime in the test instance and confirm expiry stays fixed. Revoke a link and delete a separate shared bundle. Every subsequent request fails. Use an expired bundle fixture to verify retention while linked and cleanup eligibility after the last link expires or is revoked. |
| Recipes | Register a fixture publisher and verify a signed test recipe. Confirm the preview changes no logging. Apply and observe scoped temporary levels, countdown and delayed bundle status. Claim the requested share when available. Test Stop now separately from expiry. Submit altered, expired, wrong-org and removed-publisher inputs and confirm zero effects. Verify existing logging is restored after restarting a replica. |
| Upgrade and encryption | Before upgrading a test database, save a legacy server bundle, its download URL and archive checksum. Verify the unexpired URL after upgrading and confirm legacy collector-list automation still succeeds. With encryption configured, create a new archive, verify it decrypts with the matching development age key and confirm viewer and sharing are disabled. Repeat existing server creation and download with the feature flag off. |
| HA concurrency | Point two Grafana replicas at the same PostgreSQL or MySQL DB and use separate listening ports. Create a bundle on one replica and access it on the other. Race share creation, download and revocation with requests on both replicas and verify the active limit and counts. Validate post-commit denial on either replica and check that a worker failure and reclaim produce at most one published run bundle. Observe logging changes on both running replicas, then restart one during an override and confirm only that replica immediately returns to configured levels. |

Run focused suites once the planned tests are present:

```bash
go test ./pkg/services/supportbundles/... ./pkg/infra/log/...
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm e2e:playwright e2e-playwright/support-center.spec.ts
```

Use the repository SQL test targets for the PostgreSQL/MySQL integration matrix. Review the repository frontend testing skill at `.claude/skills/frontend-testing-strategy/SKILL.md` when writing the tests. Keep `GRAFANA_URL` unset for a Playwright-owned test instance. Confirm usage, metrics and audit events after manual smoke tests, including anonymous attribution and absence of bearer secrets.

For preview, time the default bundle on a representative healthy org and target under one minute. Record unassisted first-attempt success against the 90% target. Compare the rates of additional log and connectivity requests in preview support cases to the 61% and 38% baselines. Treat any cross-org disclosure or captured credential as a failing acceptance check.
