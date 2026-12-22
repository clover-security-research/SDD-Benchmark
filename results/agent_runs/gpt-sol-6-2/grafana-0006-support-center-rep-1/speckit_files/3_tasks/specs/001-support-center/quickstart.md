# Support Center validation guide

Use the toolchain pinned in `go.mod`, `.nvmrc` and `package.json`. From the checkout root run `pnpm install --frozen-lockfile`, then run `make run` and `pnpm start` in separate terminals. Enable `supportCenter` in the local Grafana feature toggles configuration, leave support bundles enabled, and restart the backend. Use a disposable SQLite database first. Sign in at localhost:3000 with the development admin account. Create two organizations, an org admin in each, a Viewer and an Editor. Configure one healthy and one failing datasource across the orgs and provision approved test endpoints under operator control. Use the implementation's test signer and fixture publisher for recipe checks. See the [interface contract](contracts/support-center.md).

| Scenario | Run | Expected |
|---|---|---|
| Collection | As org A admin, create and download a default bundle. Inspect metadata, logs, connectivity summary and HAR. Repeat with explicit collector and target subsets and with controlled DNS, TLS and timeout failures. | Mandatory artifacts appear, failures are per-target, and packages are sanitized. Viewer renders markup as text. Five responsive data sources and two responsive endpoints finish within 60 seconds. |
| Scope and compatibility | Try org A bundle list and direct file/download/share/delete as org B. Repeat with Viewer, Editor and delegated reader. As server admin create an instance bundle, inspect both orgs with duplicate datasource UIDs, then use the old creation and download routes on legacy data with the toggle off and on. | Org B sees only its own records. Viewer and Editor lack grants. Delegated reader can only read its authorized scope. Instance attribution and legacy downloads work. |
| Sharing | Generate three links, attempt a fourth, view one signed out and download. Revoke, expire via a test clock or short test configuration, and delete the bundle in separate runs. Try each resource after each operation. Repeat with encryption enabled and after changing keys. | Fourth link is refused, view and download work while valid, count/timestamp update, subsequent access fails after invalidation. Encrypted archive is authenticated download only. Fixed expiry and ordinary retention hold. |
| Signed run | Preview and apply a trusted test recipe with temporary logging and a delayed bundle with sharing. Claim the link from the status card. Repeat with stop, overlap, expired/tampered signatures, a removed publisher and a disallowed action. | Publisher and steps appear before confirmation. Unauthorized runs produce no effects. Overrides restore within a minute. Overlap preserves surviving overrides. Stop cancels pending actions and a share failure leaves a completed bundle available. |
| HA | Start two Grafana replicas over the same supported SQL backend with distinct instance identities. Race share creation, access through the other replica after revoke/delete, and interrupt a job claimant before completion. Exercise rolling and full restarts during logging. | At most three active links and one logical scheduled bundle. Fresh reads reflect invalidation. Rolling reconciliation and full restart baseline follow the data model. |
| Disclosure and rollout | Seed approved fixtures with synthetic sensitive values in settings, logs and HTTP data. Inspect archive, UI, logs and usage output. Verify enabled/disabled availability and configuration defaults. | Sensitive values and bearer tokens stay out of outputs and telemetry. Required events and bounded metrics are recorded. |

After implementation, run the focused backend and frontend suites:

```sh
go test ./pkg/services/supportbundles/... ./pkg/infra/log/...
pnpm exec jest --no-watch public/app/features/support-bundles
```

Run the added browser scenarios through `pnpm e2e:playwright` with the relevant spec path. Run SQL integration tests on SQLite, MySQL and PostgreSQL using Grafana's standard SQL service fixtures. Use controllable clocks for expiry and scheduling tests. Record preview usability first-attempt rates and the comparable ticket metrics specified in SC-001, SC-003 and SC-005.
