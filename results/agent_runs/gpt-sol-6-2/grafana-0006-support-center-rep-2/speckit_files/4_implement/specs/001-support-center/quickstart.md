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


## Implementation validation

The feature remains off by default for 13.4. Enable it for the browser suite with
`GF_FEATURE_TOGGLES_ENABLE=supportCenter` and `GF_SUPPORT_BUNDLES_SHARING_ENABLED=true`.
The Playwright project is named `support-center`.

Use exact HTTP(S) URLs in `approved_endpoints`. Extra probes reject nonpublic addresses and
check both the endpoint list and the datasource proxy whitelist when it is configured.
Use synthetic transports to exercise DNS, TLS and redirect failures without granting access
to an internal endpoint. The archive contains structured log metadata and allowlisted health
body values. Plugin-managed transports report a capture gap when they do not provide evidence.

Configure operator keys through `instance_publisher_keys`. The built-in publisher uses a
verified release key injected into `setting.SupportCenterReleasePublicKey` when building
Grafana. No Grafana Labs Support key was supplied for this checkout. For test recipes with
an org publisher, use `urls` for the endpoint array and `ids` for the collector array.

| Check | Local result |
| --- | --- |
| Build and focused suites | The Grafana backend and production frontend built. Feature-toggle generation, Wire generation, TypeScript, targeted ESLint, focused Go tests and five Support Center frontend tests passed. |
| Browser | Playwright passed the authentication setup and four Support Center journeys, including signing and applying an org recipe, viewing and revoking a signed-out share, and downloading a 28 MiB browser fixture with header-only authorization. The suite ran against a staged local Grafana because the Playwright-owned server timed out during its first build. |
| Database lifecycle | SQLite, PostgreSQL and MySQL passed the focused lifecycle tests. The tests streamed a 32 MiB binary fixture, exercised concurrent share admission, checked expiry retention and rejected stale lease publication. |
| HTTP and artifacts | A running SQLite instance generated and streamed an org archive. The archive contained the expected allowlisted files. Signed-out file reads preserved download counts. Archive admission updated the count. Revocation and deletion returned uniform 404s on subsequent recipient requests. |
| Legacy compatibility and encryption | The collector-list request worked with the gate off and on. An archive created with the gate off retained its original URL and SHA-256 checksum after enabling Support Center. The focused age test decrypted the streamed archive. |
| PostgreSQL replicas | Two running replicas shared archive and share state. Six concurrent creates across the replicas admitted three links. A download admitted on one replica appeared in the other replica's count, and revocation and deletion took effect across both. A signed org override applied on both replicas. Restart restored the restarted replica's configured levels. Stop now restored the other replica while scheduled bundle collection continued. |
| Authorization, artifact safety and telemetry | Focused tests exercised delegated reads, denied editor mutations and cross-org resource access, bounded response capture, and checked inert rendering. Live requests emitted lifecycle events and distinguished anonymous downloads. The request path and lifecycle events did not include the bearer secret. |

Preview defaults, gate removal and SC-001 through SC-006 comparisons remain on the
13.5 and 13.6 release schedule. This implementation run did not collect preview support case data.
