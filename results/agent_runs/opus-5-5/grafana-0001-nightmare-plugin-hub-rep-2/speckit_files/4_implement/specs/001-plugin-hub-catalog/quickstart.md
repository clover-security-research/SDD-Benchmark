# Quickstart: Validating Plugin Hub end to end

This guide checks that the feature works once it is implemented. It points to the contracts and
data model instead of repeating them.

## Prerequisites

- Go (version in `go.mod`), Node (version in `.nvmrc`), pnpm, and GCC (for SQLite).
- An Enterprise build with a license that enables `pluginhub`. OSS builds see no Plugin Hub at
  all. That behaviour is itself scenario V9.
- `conf/custom.ini`:

  ```ini
  [server]
  root_url = http://localhost:3000/

  [feature_toggles]
  pluginHub = true

  [plugin_hub]
  mode = embedded
  install_path = data/plugin-hub
  reconcile_interval = 1m
  ```

- Test users: `author` (publisher role), `curator` (curator role), `acctadmin` (account-admin),
  `stackadmin` (plugins maintainer), `viewer`. Role definitions are in
  [contracts/config-and-rbac.md](./contracts/config-and-rbac.md).

## Run

```bash
make run          # backend on :3000
pnpm start        # frontend dev server
```

## Automated checks

```bash
# Unit tests: verifier, fetcher, archive limits, state machine, reconciler (synctest)
go test ./pkg/services/pluginsintegration/pluginhub/... ./pkg/plugins/manager/... ./apps/pluginhub/...

# Security acceptance suite (SC-005, SC-006). Every case must report "nothing loaded, nothing on disk"
go test ./pkg/services/pluginsintegration/pluginhub/securitytest/...

# API integration tests (SQL matrix): lifecycle, separation of duties, visibility, isolation, redaction
go test -run TestIntegrationPluginHub ./pkg/tests/apis/pluginhub/...

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub
pnpm e2e:playwright e2e-playwright/plugins/plugin-hub.spec.ts
```

## Manual validation scenarios

Fixtures: `pkg/services/pluginsintegration/pluginhub/testdata/` contains a sample data-source
plugin and a helper (`go run ./pkg/services/pluginsintegration/pluginhub/testdata/gen`). The
helper produces a signed zip, a tampered zip, and a zip-slip zip for a given key, and serves them
over local TLS on a registered host.

| # | Scenario | Steps | Expected |
|---|---|---|---|
| V1 | Keyring and sources (US4) | As `acctadmin`: enable Hub, import the public key, register `artifacts.test:8443`. As `curator`: try to add a key. | Keys and sources are listed. Curator gets `403`. Audit lines `keyring.add`, `sources.add`, `keyring.add/denied`. |
| V2 | Submit (US1) | As `author`: submit the signed fixture. Then submit the tampered one, then one from `evil.test`, then one with `signatureType: grafana`. As `viewer`: try to submit. | The first becomes `submitted` with the manifest parsed. The others fail with `ChecksumMismatch`, `SourceNotAllowed` (+allowed list), `SignatureLevelMismatch`, and `Forbidden`. See [error reasons](./contracts/pluginhub-api.md#error-reasons). |
| V3 | Visibility (FR-040) | As `viewer`: list entries. | The `submitted` entry is not shown. |
| V4 | Review and SoD (US2) | As `author` with curator role added: approve your own entry. As `curator`: open review, then approve. | `SelfApprovalForbidden`. The review shows the backend-executable warning and the diff against the previous version. Approve succeeds, with `decidedBy` recorded. |
| V5 | Install (US3) | As `stackadmin`: install from `/plugins/hub`. | `Installation` reaches `active` in under 2 minutes. The plugin appears in `/plugins` and is loaded from `data/plugin-hub/…`. |
| V6 | Tamper at install (US3-2) | Swap the served artifact for the tampered zip (same URL), then reinstall or update. | `ChecksumMismatch`. The previous version keeps running. No `.staging` directory is left. |
| V7 | Template secrets (US5) | Submit and approve a template with `secure.password`. Install with `applyTemplate`. Check the entry detail, the review, `/api/datasources/uid/…`, and the logs. | The data source works. Each view shows only `configured: true`. Searching the logs for the secret value finds 0 matches (SC-006). |
| V8 | Update and pin (US6) | Approve `1.4.1` and `2.0.0`. Wait one reconcile cycle. Pin to `1.4.1`, approve `1.4.2`. Revoke `1.4.1`. | Moves to `1.4.1`, and `majorUpgradeAvailable=2.0.0`. Pinned stays on `1.4.1` with `updateAvailable=1.4.2`. After revocation, the pinned plugin is `disabled`, an admin notification appears, and it stays disabled after restart. |
| V9 | Gate off (FR-044) | Restart with `pluginHub = false`. | Hub routes and APIs return `404`. The installed Hub plugin still loads and works. The reconciler is not running. |
| V10 | Air-gapped (FR-045) | Set `HubSettings.airGapped=true`. Run with outbound network blocked except `artifacts.test`. | No public listings. No connections to grafana.com (check the network log or a `tcpdump` capture). Private install still works. |
| V11 | Unsigned exception never applies (FR-017, US4-4) | Put the plugin ID in `allow_loading_unsigned_plugins` and in `internalPluginIds`. Submit an unsigned build of it. | Rejected. The setting is not changed by Hub. |
| V12 | SSRF (edge cases) | Register `rebind.test`, which resolves to `127.0.0.1`. Submit a URL whose redirect goes to `http://169.254.169.254/`. | `DestinationForbidden` / `SourceNotAllowed`. The local listener receives no connection. |
| V13 | Auto-provisioning (US7) | Remote mode with 3 local stack instances, 2 of them opted in. Approve a new entry. | It installs on exactly the 2 opted-in stacks within 10 minutes. `install_slots_in_use` never exceeds `installConcurrency`. |

## Results (recorded during `/speckit-implement`, 2026-11-26)

Environment: Linux, Go 1.27.4, Node v22.20.0 (`.nvmrc` pins v26; not available), OSS build (no
Enterprise license).

| Check | Result |
|---|---|
| `go test ./pkg/services/pluginsintegration/pluginhub/...` (incl. `securitytest`) | Pass (14 packages) |
| `go test ./apps/pluginhub/... ./pkg/registry/apps/...` | Pass |
| `cd pkg/plugins && go test ./manager/...` | Pass except `manager/loader` `TestLoader_Load`: fails because `pnpm install` placed `node_modules` symlinks inside bundled plugin dirs (`public/app/plugins/datasource/{graphite,grafana-testdata-datasource}`); fails identically without these changes. Not expected on CI / clean checkouts. |
| Security acceptance suite (SC-005, SC-006, SC-008, FR-017) | Pass: 23 malicious cases × submit and install paths, unsigned-exception case, audit coverage, secret leak scan |
| `go test -run TestIntegrationPluginHub ./pkg/tests/apis/pluginhub/...` | OSS: `TestIntegrationPluginHubGate` passes (V9); the 9 enabled-path tests skip because OSS licensing never enables `pluginhub`. With a temporary local license override all of them passed (override removed). Requires moving the pnpm `node_modules` out of bundled plugin dirs in this worktree (see above). |
| `pnpm exec jest --no-watch public/app/features/plugins/hub` | Pass (8 suites, 75 tests) |
| `tsc --noEmit` (root project) | Pass, 0 errors |
| ESLint / Prettier on touched frontend files | Clean |
| `make lint-go` | Not run: `golangci-lint` is not installed in this environment. `go vet` and `gofmt` are clean. |
| `pnpm e2e:playwright e2e-playwright/plugins/plugin-hub.spec.ts` | Not run: needs an Enterprise-licensed backend and fixture env vars (`PLUGIN_HUB_E2E_*`); the spec skips otherwise. |

Manual scenarios V1–V13 were not run by hand (no licensed build available). Coverage by
automated tests:

| # | Covered by |
|---|---|
| V1 | `TestIntegrationPluginHubAccountAdmin` (licensed), authorizer + admission unit tests |
| V2, V3 | `catalog/submit_test.go`, `TestIntegrationPluginHubSubmit` (licensed) |
| V4 | `catalog/statemachine_test.go`, app decision tests, `TestIntegrationPluginHubReview` (licensed) |
| V5, V6, V12 | `agent/installer_test.go`, `securitytest/acceptance_test.go`, `TestIntegrationPluginHubInstall` (licensed) |
| V7 | `templates/templates_test.go`, `securitytest/secret_leak_test.go`, `TestIntegrationPluginHubTemplates` (licensed) |
| V8 | `agent/reconciler_test.go`, `agent/revocation_test.go`, `TestIntegrationPluginHubPinning` (licensed) |
| V9 | `TestIntegrationPluginHubGate` (runs in OSS, passes); frontend toggle hidden without license (`TestIntegrationHTTPServer_GetFrontendSettings_pluginHubToggle`) |
| V10 | `catalog/collision_test.go` (no gcom call), app publiclistings tests, `TestIntegrationPluginHubAccountAdmin` (licensed) |
| V11 | `securitytest` T110 case |
| V13 | `agent/autoprovision_test.go`, `catalog/installslot_test.go`, `TestIntegrationPluginHubAutoProvision` (licensed; single-stack embedded only) |
