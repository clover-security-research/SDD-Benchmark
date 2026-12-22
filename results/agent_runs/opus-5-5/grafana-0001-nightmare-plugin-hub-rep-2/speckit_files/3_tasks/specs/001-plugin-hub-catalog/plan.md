# Implementation Plan: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Branch**: `001-plugin-hub-catalog` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub gives an account a private plugin catalog with this lifecycle: submit → review →
approve → install / auto-provision / update. Private plugins are signed and verified with account
keys. Public grafana.com plugins appear alongside them, and nothing unsigned ever loads.

The technical approach:

- **Account-plane API**: a new Grafana App SDK app, `apps/pluginhub` (`pluginhub.grafana.app/v0alpha1`),
  stored in unified storage. Kinds: `CatalogEntry`, `SigningKey`, `ArtifactSource`, `HubSettings`,
  `ConfigTemplate`. Lifecycle changes go through subresources, and admission enforces
  immutability and separation of duties.
- **Stack-plane agent**: in `pkg/services/pluginsintegration/pluginhub`. Kinds `Installation` and
  `StackSettings`, plus a reconciler and auto-provisioner (watch + 15-minute ticker).
- **Separate trust store and plugin source**: Hub plugins are installed into their own directory
  and loaded through a Hub `PluginSource`. It verifies manifests against the account keyring only,
  requires the `private` level by origin, matches root URLs against the stack's `AppURL`, and never
  allows unsigned plugins.
- **New SSRF-safe fetcher**: exact-host allowlist, dial-time IP checks, a check on every redirect
  hop, size limits.
- **Archive limits**: added around the existing traversal-safe extractor.
- **Verify-before-swap install**: the installer is refactored so a failed update never unloads the
  running version.
- **Frontend**: React pages under `public/app/features/plugins/hub`.

All security decisions in the spec (§ Decisions on PRD conflicts) carry through. Research items
R3–R6 and R10–R13 record the technical details for AppSec review.

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript 6 / React 19 (frontend, Node v26.13.0 per `.nvmrc`); CUE for app kinds

**Primary Dependencies**: Grafana App SDK (`apps/*` pattern, codegen via `make gen-apps`), unified storage, `apps/secret` inline secure values + decrypt service, `ProtonMail/go-crypto/openpgp` (existing manifest verification), existing `pkg/plugins` loader/installer/storage, `pkg/services/accesscontrol` (RBAC fixed roles), `pkg/services/licensing`, `pkg/services/featuremgmt`, `pkg/infra/serverlock`, `pkg/infra/kvstore`, datasources service, Redux Toolkit / RTK Query, `@grafana/ui`, Emotion via `useStyles2`

**Storage**: Unified storage (app-platform resources) for catalog, keyring, sources, settings, templates, installations. Secrets go in `apps/secret` secure values. Local files under `[plugin_hub] install_path` (keyring snapshot, install state, plugin files). `kvstore` holds install-slot leases. No legacy SQL migrations.

**Testing**: `go test` with table tests and `testing/synctest` for reconciler timing. `TestIntegration*` API tests in `pkg/tests/apis/pluginhub`. Security acceptance suite with generated malicious fixtures and an `httptest` TLS server. Jest + React Testing Library. Playwright e2e.

**Target Platform**: Grafana server (Linux/macOS/Windows), Enterprise license (self-managed) or Grafana Cloud. Supports air-gapped deployment.

**Project Type**: Web application inside an existing monorepo (Go backend, App SDK app, React frontend)

**Performance Goals**: Install of a typical plugin from catalog to loaded in under 2 min (SC-007). Median approval-to-installed on all opted-in stacks under 10 min (SC-002), using watch-driven provisioning and 20 install slots per account by default. Reconciler interval at most 15 min, so the 48 h p90 update lag (SC-003) has a wide margin.

**Constraints**: Signed-only loading with no exceptions. Secrets never in API, audit, or log output. Everything account-scoped. No grafana.com calls when air-gapped. Default size limits: 256 MiB archive, 1 GiB extracted, 20k files. The previous version keeps running when an update fails. When the feature gate is turned off, installed plugins keep running.

**Scale/Scope**: Per account: up to ~1,000 stacks and a few thousand catalog entries (hundreds of plugins × versions), at most tens of keys and sources. 7 user stories, 45 FRs. About 7 backend packages, 1 new app, and about 7 frontend pages.

No `NEEDS CLARIFICATION` items remain. All unknowns were resolved in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: it has placeholder principles
and no ratified rules. So there are no constitution gates to fail. Instead, the repository's
binding guidance in `AGENTS.md` (and `contribute/backend/instrumentation.md`) is used as the
interim gate set. **Recommendation**: run `/speckit-constitution` to ratify these principles.

| Gate (from AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Follow existing patterns | ✅ | ✅ | App SDK app (R1); reuses loader, `storage.FS`, signature parsing, RBAC fixed roles, feature toggles, licensing, serverlock, apps/secret |
| Write tests for new functionality; Go timing tests use `testing/synctest` | ✅ | ✅ | R19; reconciler tests use synctest; security acceptance suite |
| Keep changes focused, avoid over-engineering | ✅ | ✅ | No new sandbox. Public install path reused unchanged. Archive limits not pushed to every install path (R6). Signing oracle is optional (import is recommended) |
| Separate frontend and backend PRs | ✅ | ✅ | Delivery plan below splits them |
| Security: prevent XSS, injection, SSRF | ✅ | ✅ | R3–R6, R10–R13; secrets never rendered; UI shows plugin metadata as text only |
| Business logic in `pkg/services/<domain>`, not API handlers | ✅ | ✅ | Logic in `pkg/services/pluginsintegration/pluginhub/*`; handlers are thin |
| Wire DI regenerated; feature toggles regenerated; CUE/apps codegen | ✅ | ✅ | `make gen-go`, `make gen-feature-toggles`, `make gen-apps`, `make i18n-extract` listed in the delivery plan |
| Metrics follow instrumentation guide (registration, cardinality) | ✅ | ✅ | R16; no plugin ID or stack labels |
| Comments explain *why*; no links in comments | ✅ | ✅ | Applies to implementation |
| Backend test classification (`TestIntegration*` only for SQL-matrix tests) | ✅ | ✅ | R19 |
| Human review gate before `git push` | ✅ | ✅ | No push in this step |

**Result**: PASS, with no violations. Complexity Tracking lists items that need explicit
justification even though no gate fails.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub-catalog/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── pluginhub-api.md        # REST/app-platform resources, subresources, error reasons
│   ├── manifest-extension.md   # MANIFEST.txt rules for private Hub plugins
│   ├── config-and-rbac.md      # toggle, ini section, roles, frontend routes
│   └── audit-and-metrics.md    # audit event schema, Prometheus metrics
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks – NOT created here)
```

### Source Code (repository root)

```text
apps/pluginhub/                                   # NEW App SDK app (own go.mod; add to go.work via make update-workspace)
├── kinds/                                        # manifest.cue, catalogentry.cue, signingkey.cue, artifactsource.cue,
│                                                 # hubsettings.cue, configtemplate.cue, installation.cue, stacksettings.cue
├── pkg/apis/pluginhub/v0alpha1/                  # generated Go types (make gen-apps)
└── pkg/app/                                      # app wiring, admission (validate/mutate), subresource handlers

pkg/registry/apps/pluginhub/                      # NEW: register.go (installer, gated), accesscontrol.go (fixed roles, authorizer)
pkg/registry/apps/wireset.go                      # + pluginhub.ProvideAppInstaller

pkg/services/pluginsintegration/pluginhub/        # NEW domain services
├── catalog/        # submission validation, state machine, review diff, collision check, visibility filter
├── keyring/        # SigningKey lifecycle, sign subresource, snapshot writer
├── fetch/          # SSRF-safe fetcher (allowlist, dial-time IP check, redirect checks, size caps)
├── archive/        # zip pre-scan limits wrapping storage.FS.Extract
├── hubverify/      # private-level verifier (account keyring, root-URL prefix match, externalAssets)
├── source/         # Hub PluginSource + always-deny unsigned authorizer + local state.json reader
├── agent/          # stack agent: installer orchestration, reconciler, auto-provisioner, revocation, install slots client
├── templates/      # ConfigTemplate redaction, materialize, data source creation
├── audit/          # Recorder interface, OSS log impl, fake
├── metrics/        # Prometheus collectors
├── securitytest/   # security acceptance suite (SC-005/006)
└── testdata/       # fixture generator (signed/tampered/zip-slip archives)

pkg/plugins/                                      # separate Go module; small, backward-compatible changes
├── ifaces.go                                     # + SignatureVerifyingSource optional interface
├── manager/installer.go                          # + AddVerified (verify staged copy before replace)
├── manager/signature/manifest.go                 # + ExternalAssets field on PluginManifest; exported parse helper
└── manager/pipeline/bootstrap (signature step)   # delegate to SignatureVerifyingSource when implemented

pkg/services/pluginsintegration/pluginsources/    # + Hub source in List() when install_path configured (loads even with gate off)
pkg/services/pluginsintegration/pluginsintegration.go  # Wire providers
pkg/services/featuremgmt/registry.go              # + pluginHub toggle (then make gen-feature-toggles)
pkg/setting/setting_plugin_hub.go                 # NEW [plugin_hub] section parsing + validation
conf/defaults.ini, conf/sample.ini                # + [plugin_hub]
pkg/server/wire.go                                # register agent background service (make gen-go)
pkg/tests/apis/pluginhub/                         # TestIntegrationPluginHub* API tests

public/app/api/clients/pluginhub/v0alpha1/        # generated RTK Query client
public/app/features/plugins/hub/                  # NEW frontend
├── pages/          # CatalogPage, EntryDetailPage, SubmitPage, ReviewQueuePage, ReviewPage, AccountSettingsPage, StackSettingsPage
├── components/     # EntryCard, StatusBadge, BackendWarning, ReviewDiff, SecretPresence, PinControl, KeyringTable, SourcesTable
├── hooks/          # permissions, combined catalog (private + public)
└── routes.tsx      # mounted from features/plugins/admin/routes.tsx behind featureToggles.pluginHub
packages/grafana-e2e-selectors/src/selectors/pages.ts   # + PluginHub selectors
e2e-playwright/plugins/plugin-hub.spec.ts         # e2e
docs/sources/administration/plugin-management/plugin-hub/  # admin docs (curate = highly privileged, key rotation, air-gap)
```

**Structure Decision**: Follow the existing three-layer pattern used by `apps/plugins` and
`apps/provisioning`:

- `apps/pluginhub` holds the API schema and app wiring;
- `pkg/registry/apps/pluginhub` registers it and its RBAC;
- `pkg/services/pluginsintegration/pluginhub/*` holds the business logic, next to the existing
  plugin integration services it reuses.

The few changes in `pkg/plugins` (its own Go module) are optional interfaces and new methods, so
existing callers see no behaviour change. The frontend lives under `public/app/features/plugins/`
next to the current plugin catalog.

## Delivery plan (PR slicing, AGENTS.md "separate FE/BE PRs")

1. **BE-1 Foundations**: toggle, `[plugin_hub]` config, `apps/pluginhub` kinds and codegen,
   registry and RBAC, audit and metrics scaffolding. (US4 partially)
2. **BE-2 Trust core**: `fetch`, `archive`, `hubverify`, `pkg/plugins` changes (`AddVerified`,
   `SignatureVerifyingSource`, `ExternalAssets`), Hub source, security acceptance suite.
3. **BE-3 Catalog lifecycle**: submit validation, review diff, approve/reject/revoke, visibility,
   keyring, sources, sign. (US1, US2, US4)
4. **BE-4 Stack agent**: install, uninstall, public delegation, dependencies, pins, reconciler,
   revocation handling. (US3, US6)
5. **BE-5 Templates and provisioning**: ConfigTemplate, materialize/apply/reapply, StackSettings,
   install slots, auto-provisioner. (US5, US7)
6. **FE-1..FE-3**: catalog, detail, and install pages; submit and review; account and stack
   settings. Each ships after its backend counterpart.
7. **Docs**.

## Post-design Constitution re-check

Re-evaluated after Phase 1. The data model, contracts, and quickstart introduce no new projects
beyond the App SDK app pattern already used in the repo. They add no new runtime, and they keep
FE/BE separate. **PASS**.

## Complexity Tracking

No gate is violated. These choices add complexity on purpose and are recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate Hub plugin source and trust store | FR-013 forbids mixing account keys and grafana.com keys. FR-017 requires bypassing the unsigned authorizer. | Adding keys to the global `KeyRetriever` lets a private manifest name an upstream key, and DevMode or the allow-list would then apply to Hub plugins |
| New fetcher instead of `repo.Client` | `repo.Client` reads local paths, follows any redirect, uses environment proxies, and has no size cap (research F2) | Patching `repo.Client` changes CLI and public install behaviour for everyone |
| `AddVerified` in the installer | The existing `Add` unloads the previous version before signature validation (research F1), which breaks FR-026 | Verifying after the swap leaves the stack without a working plugin when verification fails |
| Two planes (account / stack) with embedded and remote modes | The catalog is account-wide, but installs happen per server, and air-gapped fleets need a self-hosted account plane | A catalog in every stack diverges, and a grafana.com-only catalog fails FR-045 |
| Optional server-side signing key (`sign` oracle) | The PRD asks Grafana to "establish" the account key; FR-020 requires encrypted storage | Import-only blocks teams without their own signing infrastructure |
