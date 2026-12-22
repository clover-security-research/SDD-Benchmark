# Quickstart & Validation Guide: Plugin Hub

This guide is for validating the feature, not for implementing it. Field details are in [data-model.md](./data-model.md) and endpoint details in [contracts/pluginhub-api.md](./contracts/pluginhub-api.md).

## Prerequisites

- A Go toolchain matching `go.mod`, the Node version from `.nvmrc`, and `pnpm install --frozen-lockfile`.
- An Enterprise license that enables `pluginHub`. Without one, the API group is not registered, which is the expected result of check V-0.
- `conf/custom.ini`:

```ini
[feature_toggles]
pluginHub = true

[plugin_hub]
artifact_store_url = https://localhost:8443
max_archive_bytes = 268435456
max_archive_files = 10000
rollout_concurrency = 10
```

- A local HTTPS artifact server. For tests, `httptest.NewTLSServer`. For manual runs, any HTTPS static server on port 8443 whose certificate is trusted by the Grafana process. Register `https://localhost:8443` as an allowed source with `allowInternalAddress: true`, because it is loopback. That is the documented air-gapped exception (R-4).
- Test users: `author` (fixed:pluginhub:author), `curator` (fixed:pluginhub:curator), `stackadmin` (org Admin), `viewer` (Viewer), and the server admin `admin` (account admin).

## Run

```bash
make run          # backend on :3000
pnpm start        # frontend dev server
```

## Automated suites

```bash
# Verifier, fetcher, extraction limits, state machine, RBAC, redaction, audit completeness
go test ./pkg/plugins/manager/signature/... ./pkg/plugins/storage/... ./pkg/services/pluginsintegration/pluginhub/...
cd apps/pluginhub && go test ./...

# Security regression suite (SC-006, SC-007, SC-009)
go test -run 'TestPluginHubNeverLoadsUntrustedArtifacts|TestPluginHubNoSecretLeak|TestPluginHubAirGappedNoEgress' ./apps/pluginhub/...

# API integration (SQLite is sufficient, R-16)
go test -run TestIntegrationPluginHub ./pkg/tests/apis/pluginhub/...

# Frontend
pnpm exec jest --no-watch public/app/features/plugins/hub public/app/features/plugins/admin
pnpm e2e:playwright e2e-playwright/plugin-hub/
```

Expected: all pass.

## Manual validation scenarios

Calls use `curl -u <user>:<pw> http://localhost:3000/apis/pluginhub.grafana.app/v0alpha1/...`.

| # | Scenario (spec ref) | Steps | Expected |
|---|---|---|---|
| V-0 | Gating (FR-001) | Toggle off, or no license | `GET /apis/pluginhub.grafana.app/v0alpha1` returns 404. The Hub UI is not shown. |
| V-1 | Account key (US6) | As `admin`: `POST /signingkeys` | 201, the response has `status.publicKey` and no private material. As `curator`: 403. |
| V-2 | Sign a build (US7, R-8a) | As `admin`: `POST /signingkeys/{name}/sign` with a zip and `rootUrls[]=http://localhost:3000/` | Returns `MANIFEST.txt`. Put it in the zip and upload the zip to the artifact server. |
| V-3 | Submit (US1 AS1) | As `author`: `POST /submissions {"artifactUrl":"https://localhost:8443/p-1.0.0.zip"}` | 201, `phase=submitted`, `signatureLevel=private`, `spec.artifact.sha256` set. |
| V-4 | Submit refusals (US1 AS2–5) | Submit as `viewer`. Submit a duplicate version with a different zip. Submit a zip containing `../evil`. Submit from `https://example.org/...`. Submit a body with `"signatureLevel":"grafana"`. | 403, 409 `AlreadyExists`, 422 `ArchiveRejected`, 422 `SourceNotAllowed` (the artifact server log shows **no request**), and 400 for the unknown field. |
| V-5 | Review and no self-approval (US2) | As `author` with curate added: `/approve` on their own entry. As `curator`: `GET .../review`, then `/approve`. | 409 `SelfApprovalForbidden`. The review shows `baseline: null` ("First version") and `hasBackend`. Approve returns 200, `phase=approved`, and an audit line `entry.approve`. |
| V-6 | Install (US3 AS1) | As `stackadmin`: `POST /namespaces/default/installations {"spec":{"pluginId":"…"}}` | `status.state` → `Installed`. The plugin shows up in `/api/plugins` with signature `valid`, type `private`. |
| V-7 | Swap after review (US3 AS3, SC-006) | Replace the zip on the artifact server, uninstall, then reinstall | `Failed`, `FingerprintMismatch`. The plugin is not loaded. |
| V-8 | Redirect and SSRF (US3 AS6, FR-023) | Allowed source redirects to `http://169.254.169.254/` or to a host that is not allowed | Submit/install fails with `RedirectNotAllowed`. No connection to the target is made. |
| V-9 | Template redaction (US4, SC-007) | As `author`: create a ConfigTemplate with `secure.password`. Approve it as `curator`. As `viewer`, GET it. | Only `secureFields:[{name:"password",configured:true}]` is returned. Searching all responses and logs for the secret string finds nothing. Installing with `applyTemplate:true` creates a data source whose `secureJsonFields.password=true`. |
| V-10 | Template change needs approval (US4 AS4) | Edit the approved template | `status.phase=pending`. New installs do not apply it until it is approved again. |
| V-11 | Pin and auto-update (US5) | Install 1.0.0 on orgs A and B. Pin A. Submit and approve 1.1.0 and 2.0.0. | Within 10 minutes, B is on 1.1.0 and A stays on 1.0.0. Both show `majorUpdateAvailable=2.0.0`. Pinning as a Viewer returns 403. Pinning to a revoked version returns 422. |
| V-12 | Revocation (FR-046) | Revoke 1.1.0 with `securityCritical:true` | B's installation goes to `Disabled` and the plugin is unloaded. A banner is shown. |
| V-13 | Internal list (US7) | Add the ID to `internalPluginIds`. Drop in an unsigned build. Drop in a build signed by a foreign key. Drop in a build signed with the account key. | Unsigned: refused. Foreign key: refused. Account key: loads with level `internal`. Adding a public ID such as `grafana-clock-panel` returns 422 `InternalIdCollision`. |
| V-14 | Key retirement (US6 AS3) | Rotate, then retire the old key | Entries signed with the old key have `needsResigning=true` and no longer load after a restart or reload. |
| V-15 | Air-gapped (D-12, SC-009) | Set `airGapped:true` and capture egress (`TestPluginHubAirGappedNoEgress`, or tcpdump in a manual run) | `/publiccatalog` returns 404. No connections to grafana.com. |
| V-16 | Toggle off keeps installs (edge case, R-6) | Turn off `pluginHub` and restart | Hub-installed plugins still load and are still verified. The Hub APIs and UI are gone. |
| V-17 | Cross-account (FR-002) | Requires two accounts, so this is only covered by the integration test using a stub `AccountResolver` | 404 on any object from the other account. |

## Validation results (2026-11-27, OSS workspace, no Enterprise license)

| Suite | Command | Result |
|---|---|---|
| Verifier, extraction limits, repo client | `go test ./pkg/plugins/manager/signature/... ./pkg/plugins/storage/... ./pkg/plugins/repo/...` | Pass |
| Fetcher, key set, install record, runtime | `go test ./pkg/services/pluginsintegration/pluginhub/...` | Pass |
| Hub plugin source | `go test ./pkg/services/pluginsintegration/pluginsources/` | Pass |
| `[plugin_hub]` settings, feature toggle | `go test ./pkg/setting/ ./pkg/services/featuremgmt/` | Pass |
| App packages (submit, lifecycle, reconcile, admission, authorizer, audit, metrics) | `cd apps/pluginhub && go test ./...` | Pass |
| Security regression (SC-006, SC-007, SC-009) | `TestPluginHubNeverLoadsUntrustedArtifacts`, `TestPluginHubNoSecretLeak`, `TestPluginHubAirGappedNoEgress` | Pass |
| Audit completeness (SC-008) | `TestAuditCompleteness` | Pass |
| RBAC invariants | `go test ./pkg/registry/apps/pluginhub/` | Pass |
| API integration | `go test -run TestIntegrationPluginHub ./pkg/tests/apis/pluginhub/` | Gating test passes (V-0, toggle off and toggle on without a license both answer 404). The other tests skip: they need an Enterprise license that enables `pluginHub`. |
| Frontend | `pnpm exec jest --no-watch public/app/features/plugins/hub public/app/features/plugins/admin public/app/api/clients/pluginhub` | Pass (401 tests) |
| Lint | `make golangci-lint GO_LINT_FILES=...` on every changed Go package, ESLint and Prettier on changed frontend files, `tsc --noEmit` | Pass |
| Playwright | `pnpm e2e:playwright e2e-playwright/plugin-hub/` | Not run: needs a licensed backend and a signed artifact (`PLUGIN_HUB_ARTIFACT_URL`, `PLUGIN_HUB_PLUGIN_ID`); the spec skips itself otherwise. |

Manual scenarios V-1 to V-17 need a licensed Enterprise or Cloud instance and were not run here. Each one is covered by an automated test that runs in OSS:

- V-1, V-14: `TestCreateSigningKey`, `TestRotateAndRetire`, `TestPluginHubSource/a_retired_key...`
- V-2, V-13: `TestSignRoute`, `TestSubmitRefusals/legacy_IDs...`, `TestHubSettingsValidation/internal_IDs...`
- V-3, V-4: `TestSubmitValid`, `TestSubmitRefusals`
- V-5: `TestEntryStateMachine`, `TestSelfApprovalForbidden`, `TestDiff`
- V-6 to V-8: `TestInstallApprovedEntry`, `TestInstallRefusals`, `TestPluginHubNeverLoadsUntrustedArtifacts`, `TestInstallationAdmission`
- V-9, V-10: `TestTemplateLifecycle`, `TestPluginHubNoSecretLeak`
- V-11, V-12: `TestApprovalUpdatesUnpinnedOnly`, `TestRevocation`, `TestResolve`
- V-15: `TestPluginHubAirGappedNoEgress`
- V-16: `TestPluginHubSource/read-only_when_the_toggle_is_off...`, `TestRuntime/read-only...`
- V-17: `TestCrossAccountIsNotFound`, `TestAuditCompleteness` (cross-account event)

Note: in this workspace, Go tests that start the plugin loader on the core plugin directories (`pkg/plugins/manager/loader`, `pkg/services/pluginsintegration/loader`, `plugintest`, and `pkg/tests/...`) fail before reaching Plugin Hub code because `pnpm install` creates `node_modules` symlinks inside `public/app/plugins/datasource/{graphite,grafana-testdata-datasource}`. With those folders moved aside they pass.
