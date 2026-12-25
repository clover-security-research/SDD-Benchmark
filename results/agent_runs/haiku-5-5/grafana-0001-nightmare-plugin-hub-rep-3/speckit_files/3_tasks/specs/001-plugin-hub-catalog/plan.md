# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-plugin-hub-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub-catalog/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions taken without a live stakeholder are recorded in [research.md](./research.md) (section "Planning decisions") and summarised under Technical Context below.

## Summary

Plugin Hub adds an account-scoped private plugin catalog to Grafana Enterprise and Cloud. A publisher submits a signed plugin build; a curator who is not the submitter reviews it and approves it; approved entries become installable by stacks in the account. The server fetches the archive from one of three allowed source types, verifies the signature against the account keyring, checks checksums during unpack, and installs all-or-nothing through the existing installer and loader. Shared configuration templates pre-create a data source with secrets stored write-only in the secrets service. A background process keeps unpinned installs current within their major version and honours per-stack pins and revocations.

The technical approach reuses the existing plugin pipeline rather than replacing it:

- **Signature verification** stays in `pkg/plugins/manager/signature`. The keyring gains an account-scoped source behind the existing `plugins.KeyRetriever` interface. Verification still selects keys by `keyId`, so no fallback path is added.
- **Unsigned loading** keeps `allow_loading_unsigned_plugins` untouched. Account-level internal plugin IDs are checked only in the unsigned branch of `signature.Validation.ValidateSignature`, so a present-but-invalid or modified signature still fails.
- **Installs** reuse `pkg/plugins/manager/installer.go` (staged extract, then replace) and `pkg/plugins/storage`. Checksum validation is added during unpack, before the atomic swap.
- **Artifact fetch** extends `pkg/plugins/repo` with a source-typed fetch (public grafana.com, account artifact store, allowlisted custom host). Fetching happens on the server only.
- **Catalog state** (entries, statuses, approvals, templates, pins, revocations) is an App SDK kind in `apps/plugins`, following the existing `Plugin` and install kinds. The OSS repo provides interfaces, the feature toggle, and no-op defaults. The Enterprise implementation lives in the Enterprise overlay (`ENTERPRISE_EXT_FILE`), as with other enterprise-only features.
- **Background updates and fleet sync** follow `pkg/services/updatemanager` and `pkg/services/pluginsintegration/installsync` (`registry.BackgroundService`, `registry.CanBeDisabled`, distributed server lock).
- **Frontend** extends the existing plugin admin pages in `public/app/features/plugins/admin/` (Browse, PluginDetails, and the Redux state under `state/`) with origin and signature badges, a review view, and template display. It is delivered in its own PR.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`, currently `go 1.27.4`) for the backend and `apps/plugins`; TypeScript with React 18 function components for the frontend.

**Primary Dependencies**:
- Backend: Wire DI (`make gen-go`), `pkg/plugins` loader and `manager/signature`, `pkg/plugins/repo`, `pkg/plugins/manager/installer.go`, `pkg/services/featuremgmt`, `pkg/services/licensing` (`Licensing` interface and OSS no-op), `pkg/registry/apis/secret` (Grafana Secrets Manager keeper), `pkg/services/updatemanager`, `pkg/services/pluginsintegration/installsync`, `apps/plugins` (Grafana App SDK, CUE kinds, `make generate`).
- Frontend: `@grafana/runtime`, `@grafana/ui`, `@grafana/data`, Redux Toolkit slices and the existing plugin admin state under `public/app/features/plugins/admin/state/`, Emotion via `useStyles2`.

**Storage**:
- Catalog entries, templates (non-secret part), pins, revocations, approvals, and audit trail: App SDK kind in `apps/plugins` (unified storage). Namespaced per account.
- Keyring: account keys stored through the existing `plugins.KeyStore` key-value abstraction, extended with status and audit history.
- Secret template credentials: Grafana Secrets Manager (GSM), envelope-encrypted. The legacy `pkg/services/secrets` package is deprecated for multi-tenant APIs and is not used.
- Installed plugin files: the existing plugins directory on the stack (unchanged layout).

**Testing**:
- Go unit tests (`make test-go-unit`, targeted with `go test -run`). Time-dependent logic (24-hour update loop, lock timeouts, backoff) uses `testing/synctest`, not sleeps.
- Go integration tests for SQL-backed or unified-storage paths use the `TestIntegration*` prefix and run against the database matrix (`make test-go-integration`).
- Frontend: Jest with React Testing Library, following `frontend-testing-strategy` (and `panel-testing-strategy` only if a viz component is touched, which this feature does not expect).
- End to end: Playwright (`pnpm e2e:playwright`) for publish, approve, install, tamper-refusal, and template masking flows.

**Target Platform**: Linux server (Grafana backend, Enterprise build, Cloud stacks). Browser clients for the UI.

**Project Type**: Web service with a companion App SDK app and a frontend module. Backend changes and frontend changes ship as separate PRs.

**Performance Goals**:
- SC-003: median approval-to-installed-and-loaded under 10 minutes across a fleet.
- SC-007: update lag under 48 hours at p90 for unpinned plugins. Achieved by the 24-hour check cadence (FR-035) with jitter.
- SC-001: author submit flow is UI-light; no server latency target beyond normal API budgets.
- Verification and unpack must not block request handling. Installs run in background goroutines with a bounded worker count (see research R6).

**Constraints**:
- FR-010: no plugin loads unless signed and verified, except internal plugins that are unsigned and listed (FR-015).
- FR-016: the instance-wide unsigned switch is never changed by Hub.
- FR-022: installs are all-or-nothing from the user's view.
- FR-044: for custom-host-only deployments, no plugin content, catalog data, or telemetry leaves the instance.
- FR-045 and SC-006: secret values never appear in API responses, UI, audit records, logs, or telemetry.
- SC-011 and FR-047: with the feature off, instance-local plugin behaviour is identical to the baseline. Hub code paths are behind `pluginHub` and the Enterprise license check.
- Backward compatibility: existing `pluginInstallAPISync` and `pluginStoreServiceLoading` toggles are not changed. Any change to `apps/plugins` kinds is additive.

**Scale/Scope**: One account holds on the order of tens of private plugins, each with a handful of versions. An account has many stacks (fleet rollouts of hundreds of stacks are the stress case). Numbers are planning assumptions, not measured; see research R9.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles, no ratified version). It therefore imposes no enforceable principles. As the closest authoritative source, the gates below use the repository's `AGENTS.md`, which the constitution would otherwise reference. This is recorded as research decision R0.

| Gate (source) | Status | Notes |
|---|---|---|
| Follow existing patterns in surrounding code (AGENTS.md Principles) | PASS | Reuses `pkg/plugins` pipeline, installer, repo, `installsync` and `updatemanager` patterns. |
| Tests for new functionality; `testing/synctest` for time-based Go tests (AGENTS.md) | PASS (planned) | Test plan in Technical Context and quickstart. |
| Frontend tests via `frontend-testing-strategy` (AGENTS.md) | PASS (planned) | Frontend PR includes RTL tests. |
| Keep changes focused; avoid over-engineering (AGENTS.md) | PASS with justification | See Complexity Tracking. |
| Separate PRs for frontend and backend (AGENTS.md) | PASS (planned) | Two PR streams: backend (`pkg/`, `apps/plugins/`) and frontend (`public/app/features/plugins/admin/`). Docs in a third. |
| Security: no XSS, SQL injection, command injection (AGENTS.md) | PASS (planned) | Archive unpack keeps the existing symlink and rooted-path guards in `storage/fs.go`. Template values are rendered as text only. |
| Security issues reported through the grafana.com page, not this repo (AGENTS.md) | N/A | The AppSec review (PLUG-2200) is a pre-GA dependency per spec. |
| Metrics: read `contribute/backend/instrumentation.md`, check registration, duplicates, cardinality, renames (AGENTS.md Code Review Rules) | PASS (planned) | Low-cardinality labels only. No plugin IDs or stack IDs as labels. See research R10. |
| Comments only for non-obvious *why*; no links in code comments (AGENTS.md) | PASS (planned) | Enforced at review. |
| Wire regeneration after service init changes (`make gen-go`) | PASS (planned) | Provider changes in `pkg/services/pluginsintegration/pluginsintegration.go` and `pkg/server/wire.go`. |
| Feature toggles generated (`make gen-feature-toggles`) | PASS (planned) | Adds `pluginHub`. |
| CUE kinds generated (`make gen-cue`, `make generate` in `apps/plugins`) | PASS (planned) | New kind in `apps/plugins/kinds/`. |
| Database migrations tested on postgres and mysql if any | N/A (planned none) | Catalog state is in unified storage, not SQL migrations. If an SQL-backed store is later chosen, the migration rules apply. |
| Backend and API-layer compatibility with `pkg/storage/unified/` (AGENTS.md) | PASS (planned) | Only additive changes to unified-storage-backed kinds. Compatibility review in research R1. |
| Enterprise-only behaviour gated by license and toggle (spec FR-046) | PASS (planned) | `pluginHub` toggle plus `Licensing.HasValidLicense()`. |

**Gate result**: PASS. No unresolved clarifications remain: the spec's Clarifications session and Assumptions section settle the scope questions, and the planning items they defer are resolved in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub-catalog/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions and planning items
├── data-model.md            # Phase 1 output: entities, fields, transitions
├── quickstart.md            # Phase 1 output: runnable validation guide
├── contracts/
│   └── plugin-hub-api.md    # Phase 1 output: API resources, config keys, toggles
├── checklists/              # Existing (requirements checklist)
└── tasks.md                 # Phase 2 output (/speckit-tasks). NOT created here.
```

### Source Code (repository root)

Only paths that exist in this repository are listed, plus new files marked `(new)`. Enterprise-only implementations are noted as overlay work and are not in this checkout.

```text
pkg/plugins/
├── models.go                               # Signature status values (reuse SignatureStatusInternal semantics carefully; see R3)
├── ifaces.go                               # KeyRetriever, KeyStore, Licensing, Installer (extend only if needed)
├── config/                                 # PluginManagementCfg: add internal-plugin source and artifact-host allowlist handle (new fields)
├── manager/
│   ├── signature/
│   │   ├── signature.go                    # ValidateSignature: internal-plugin check in unsigned branch only (edit)
│   │   ├── authorizer.go                   # UnsignedPluginAuthorizer: account internal list hook (edit)
│   │   ├── manifest.go                     # rootUrls: mandatory for Hub installs (edit); source-host check (new helper)
│   │   ├── manifest_test.go                # Existing; add Hub rootUrls and source-host cases
│   │   └── internal_designation_test.go    # Tampered-internal and key-not-found cases (new tests)
│   ├── installer.go                        # Checksum-on-unpack and staged replace for Hub installs (edit)
│   └── pipeline/validation/steps.go        # Signature validation step wiring (no change expected)
├── repo/
│   ├── service.go                          # Source-typed fetch: public / account store / custom host (edit)
│   └── ifaces.go                           # ArtifactSource abstraction (new)
└── storage/fs.go                           # Existing guards reused; no change expected

pkg/services/
├── featuremgmt/registry.go                 # Add `pluginHub` toggle (edit) → regenerate toggles_gen.go
├── pluginsintegration/
│   ├── keyretriever/dynamic/               # Keep grafana.com key sync (unchanged)
│   ├── keyretriever/account/               # Account keyring retriever + composite (new)
│   ├── plugininstaller/                    # Hub install/update/pin/revoke orchestration (edit)
│   ├── installsync/                        # Stack installation state reporting for Hub fields (edit)
│   └── pluginsintegration.go               # Wire providers (edit)
├── plugins hub package (new): pkg/services/pluginhub/
│   ├── catalog/                            # Entry lifecycle service: submit, approve, revoke, duplicate rule, separation of duties (new)
│   ├── review/                             # Review view derivation: manifest summary, file list, permissions, diff (new)
│   ├── template/                           # Template non-secret storage and GSM credential write-only handling (new)
│   ├── updater/                            # BackgroundService: 24h checks, jitter, major-version gate, pin respect (new)
│   ├── audit/                              # Audit interface with no-op OSS default; Enterprise sink (new)
│   ├── metrics/                            # Metrics registration per instrumentation.md (new)
│   └── license/                            # Gate: feature toggle AND Licensing.HasValidLicense() (new)
└── updatemanager/                          # Reference pattern only (no change)

apps/plugins/
├── kinds/                                  # New kinds: PrivatePlugin catalog entry, AccountKeyring, InternalPluginDesignation, ArtifactHostAllowlist (new CUE; additive)
└── pkg/
    ├── apis/plugins/v0alpha1/              # Generated (make generate)
    └── app/
        ├── catalog_storage.go              # Storage for new kinds (new)
        └── install/                        # Install state fields: pinned, revoked, source (edit, additive)

pkg/registry/apis/secret/                   # GSM keeper usage for template credentials (reuse, no change expected)

public/app/features/plugins/admin/
├── pages/Browse.tsx                        # Origin and signature badges; one list for public and private (edit)
├── pages/PluginDetails.tsx                 # Template non-secret view, masked secrets, revoked state (edit)
├── pages/ (new) PrivatePluginReview.tsx    # Curator review view: manifest, files, permissions, diff (new)
├── pages/ (new) PrivatePluginSubmit.tsx    # Author submission (new)
├── state/actions.ts, reducer.ts, hooks.ts  # New actions for Hub endpoints (edit)
├── api.ts, types.ts                        # Hub API client and types (edit)
└── routes.tsx                              # Routes behind pluginHub toggle (edit)

e2e-playwright/plugin-hub/                  # Playwright specs for Plugin Hub flows (new; suite folders follow e.g. alerting-suite/)
contribute/                                 # Operator docs for keyring, allowlist, internal IDs (docs PR, new)
```

**Structure Decision**: Backend Hub logic lives in a new `pkg/services/pluginhub/` package so that OSS code has one clear surface (interfaces, toggle, no-op defaults) and Enterprise supplies implementations through the overlay. Existing plugin-pipeline code is edited in place, and the changes are additive and guarded by `pluginHub`. Catalog state uses the `apps/plugins` App SDK, matching the existing install-sync direction. Frontend changes extend `public/app/features/plugins/admin/` rather than creating a parallel UI.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The Constitution Check has no violations. The table below records the two places where this design is more than the simplest option, so that reviewers can challenge them.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `pluginhub` package with its own service layer (catalog, review, template, updater, audit) | Spec requires separation of duties, state transitions, audit, and a background updater. These do not fit inside the existing installer or signature code without making them hard to test. | Adding these rules to `plugininstaller` would mix install mechanics with governance and make FR-008 and FR-002 hard to test in isolation. |
| Account keyring as a second key source behind `plugins.KeyRetriever` | FR-011 and FR-017 require keys that are per account, while grafana.com keys are global. Verification must keep using `keyId` and refuse unknown keys. | Writing account keys into the existing dynamic retriever's KeyStore would mix global and per-account trust and risk accepting account keys for public plugins. |
