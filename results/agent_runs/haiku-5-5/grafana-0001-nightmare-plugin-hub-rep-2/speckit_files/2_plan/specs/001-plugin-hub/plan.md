# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-plugin-hub` (directory name; no git branch was created by this command) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-scoped private plugin catalog with a `submitted → approved → revoked` lifecycle, stack-level install, auto-provisioning, pinning and major-version-safe updates, behind the `pluginHub` feature toggle and an Enterprise/Cloud license gate.

Technical approach (details in [research.md](./research.md)):

- **Catalog state is stored as App SDK kinds in the existing `apps/plugins` app** (unified storage). No SQL migrations are needed. This follows the precedent of the `Plugin` and `Meta` kinds already there.
- **Verification reuses the existing signature pipeline** (`pkg/plugins/manager/signature`: `keyId`, `rootUrls`, `files` checksums, `private` / `private-glob` types). The change is a per-account key source for `private` plugins and an account-scoped internal-ID allowance for unsigned plugins. Invalid or modified signatures are never allowed through.
- **Install reuses `PluginInstaller` and `pkg/plugins/repo`**. A new allowed-source check wraps the repo before any download. Checksum failures discard the staged archive.
- **Auto-provisioning, auto-update and pinning run in one new reconciler** in a new package. The existing `updatemanager` (grafana.com update check, `pluginsAutoUpdate`) is left untouched for public plugins.
- **Secrets** go through `pkg/services/secrets` (envelope encryption). Datasource secret fields stay write-only, consistent with the existing `secureJsonFields` response shape.
- **Authorization** adds three plugin actions (`plugins.catalog:read`, `plugins.catalog:submit`, `plugins.catalog:curate`) and reuses `plugins:install`. Separation of duties (FR-004) is enforced in the service layer, not only by RBAC.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend; TypeScript 6 (`@typescript/typescript6`) and React 19.2.8 for the frontend; Node v26.13.0 (`.nvmrc`).

**Primary Dependencies**: Grafana App SDK (`apps/plugins`; kinds defined in CUE under `apps/plugins/kinds/`, Go and TypeScript code generated with `make gen-apps`); existing `pkg/plugins` (manager, signature, repo, storage, loader); `pkg/services/secrets`; `pkg/services/featuremgmt` (OpenFeature); `pkg/services/licensing`; `pkg/services/accesscontrol` (plugin action sets in `pkg/services/pluginsintegration/pluginaccesscontrol`); Prometheus metrics via `pkg/infra/metrics`; `@grafana/runtime`, `@grafana/ui`, `@grafana/data` on the frontend.

**Storage**: Unified storage through the `apps/plugins` App SDK kinds (new kinds for catalog entries, account plugin policy, account keyring, stack installations). Private signing key material is stored encrypted through `pkg/services/secrets`. No new SQL tables or migrations.

**Testing**: Go `testing` with `testing/synctest` for every time-based behavior (reconciler cadence, update lag, polling); `TestIntegration*` for anything that needs the SQL matrix or the apiserver; Jest + React Testing Library (`pnpm exec jest --no-watch`) for frontend components; Playwright E2E (`pnpm e2e:playwright`) for the approve → install journey. Test layout follows `frontend-testing-strategy` and the backend testing guidelines in `contribute/backend/style-guide.md`.

**Target Platform**: Grafana server (Linux, all supported OS/arch), Enterprise and Cloud builds (`enterprise` build tag for the license implementation; OSS build has the feature disabled).

**Project Type**: Web application (Grafana server backend + React frontend) with a new feature area in an existing App SDK app.

**Performance Goals**: SC-001 median install across opted-in stacks under 10 min from approval (reconciler interval ≤ 2 min, see R-07). SC-005 update lag p90 under 48 h (reconciler runs at least hourly). Catalog list call p95 under 300 ms for an account with 500 entries (paginated).

**Constraints**: Accounts are fully isolated (FR-008), so every read and write is scoped by account. Installs never fetch from a source that is not on the allowed list (FR-012). Plugin content, metadata and telemetry must not go to any external service for custom sources (FR-039). Backend plugins keep running as today (no new sandbox). The unified-storage constraints in `pkg/storage/unified/AGENTS.md` apply to any change touching unified storage contracts, and the Plugin Hub kinds are API-layer callers of it, so changes must stay backward-compatible in both directions.

**Scale/Scope**: Per account: up to a few hundred catalog entries and a few thousand stacks (sizing assumption, not validated; the per-account concurrency limit is out of scope per the spec). Three allowed-source classes (public, private artifact store, custom hosts).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders `[PRINCIPLE_1_NAME]` … `[GOVERNANCE_RULES]`). It defines no principles, so no constitution gate can be evaluated. Decision: the gates below are taken from the repository's `AGENTS.md`, which is the enforced project standard. The constitution should be filled in separately (`/speckit-constitution`).

| Gate (source: AGENTS.md) | Status | Notes |
|---|---|---|
| Follow existing patterns in surrounding code | PASS | Reuses installer, signature, repo, secrets, featuremgmt, App SDK patterns |
| Tests for new functionality; `synctest` over sleeps for Go | PASS (planned) | Test plan in Testing and Phase 1 |
| Keep changes focused, avoid over-engineering | PASS with note | New reconciler and new kinds are justified in Complexity Tracking |
| Separate PRs for frontend and backend | PASS (planned) | PR split in Structure Decision |
| Security: XSS, SQL injection, command injection | PASS (planned) | Template/secret rendering is masked; no raw HTML; no shell calls for archive handling |
| Security issues reported via the Grafana security page | N/A | No security issue is being reported here |
| Metrics reviewed against `contribute/backend/instrumentation.md` | PASS (planned) | Metric names and label set in R-10 |
| No links in code comments | PASS (planned) | Applies to all new code |
| Wire regeneration after service init changes | PLANNED | `make gen-go` |
| Feature toggles regenerated after registry changes | PLANNED | `make gen-feature-toggles` |
| Unified storage / API-layer compatibility (`pkg/storage/unified/AGENTS.md`) | PASS (planned) | New kinds are additive; no change to existing kinds' schema |
| Human review before `git push` | PASS | No push is part of this step |

**Result**: PASS. No gate violations. Re-checked after Phase 1 design: still PASS. Open dependency: the audit event mechanism (FR-037) is not present in the OSS tree (see R-09).

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── plugin-hub-api.md
├── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
└── checklists/requirements.md
```

### Source Code (repository root)

The feature spans existing areas of the monorepo. New code is placed next to the code it extends.

```text
apps/plugins/                                  # App SDK app: plugins.grafana.app
├── kinds/
│   ├── catalog_entry.cue                      # NEW kind: CatalogEntry (account-scoped, versioned, lifecycle status)
│   ├── account_policy.cue                     # NEW kind: AccountPluginPolicy (internal IDs, allowed sources, auto-provisioning opt-in is per stack)
│   ├── account_keyring.cue                    # NEW kind: AccountKeyring (public keys; signing key ref only, never secret value)
│   └── stack_installation.cue                 # NEW kind: StackInstallation (per stack: installed version, pin, status)
└── pkg/
    ├── apis/plugins/v0alpha1/                 # generated (make gen-apps)
    └── app/
        ├── catalog/                           # NEW: lifecycle service (submit, approve, revoke), separation of duties, duplicate version check
        ├── install/                           # existing install registrar (extended for Hub install hooks, if needed)
        └── ...

pkg/plugins/
├── manager/signature/                         # EXTEND: account-scoped key source for `private`; internal-unsigned allowance
├── manager/installer.go                       # EXTEND: AddOpts carry verification context; checksum-failure cleanup path
├── repo/                                      # WRAP: allowed-source check before any download (new decorator)
└── ifaces.go                                  # EXTEND: AddOpts fields only (no change to Installer interface)

pkg/services/pluginsintegration/
├── pluginhub/                                 # NEW: reconciler (auto-provisioning, updates, pinning), account keyring adapter,
│                                              #      allowed-source resolver, install orchestration over plugininstaller
├── pluginaccesscontrol/                       # EXTEND: plugins.catalog:read / submit / curate action sets
└── plugininstaller/                           # reused; no behavioral change for existing startup installs

pkg/services/featuremgmt/registry.go           # ADD: pluginHub flag (then make gen-feature-toggles)
pkg/services/licensing/                        # reused: Enterprise feature check
pkg/services/secrets/                          # reused: EncryptJsonData for template secrets and signing key
pkg/api/                                       # ADD: thin HTTP routes that call the service (per contracts/plugin-hub-api.md)
pkg/infra/metrics/                             # ADD: plugin hub counters/histograms (see R-10)

public/app/features/plugins/hub/               # NEW: catalog list, entry detail, submit/approve/install/pin UI
                                               #      (sits beside public/app/features/plugins/admin)
public/app/features/plugins/hub/*.test.tsx     # NEW: component tests
e2e-playwright/                                # NEW: Playwright journey (approve → auto-provision)
```

**Structure Decision**: Plugin Hub state lives in the existing `apps/plugins` App SDK app, because that app already owns the `plugins` API group and its persistence model (unified storage, no SQL). Backend orchestration lives in a new `pkg/services/pluginsintegration/pluginhub` package, next to the installer and loader it drives. The signature and installer changes are small extensions of existing packages. Frontend lives under `public/app/features/plugins/hub`.

**PR split** (per `AGENTS.md`):

1. PR A (backend): feature toggle, RBAC actions, `apps/plugins` kinds and generated code, signature/installer extensions, reconciler, metrics, API routes. Backend and API-layer changes land together and are backward-compatible for existing kinds.
2. PR B (frontend): Hub UI under `public/app/features/plugins/hub`, behind `pluginHub`. Depends on PR A's API shape (see contracts).
3. PR C (e2e): Playwright journey, after A and B.

Each PR is gated on `pluginHub` being off by default, so merges do not change behavior for existing users.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unfilled; see Constitution Check). The following deliberate additions are recorded because they add structure beyond the minimum:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new App SDK kinds in `apps/plugins` | Catalog entries, account policy, account keyring and per-stack installs have different owners, scopes and write patterns. Stack installs are written by reconciler and installer, not by curators. | One combined kind would couple curator writes to stack-level status writes and make optimistic concurrency and RBAC harder to reason about. |
| Separate reconciler package (`pluginhub`) instead of extending `updatemanager` | `updatemanager` checks grafana.com for public plugins and is gated by `pluginsAutoUpdate`. Plugin Hub needs account-scoped, pin-aware, major-aware updates and auto-provisioning on one loop, with a different trust model. | Extending `updatemanager` would mix public-catalog update semantics with private rules, and its feature flag does not match `pluginHub` availability. |
| Per-account key source wrapper in the signature path | Private plugins must verify against the account keyring (FR-018), but the existing keystore is instance-wide. | Adding private keys to the instance keystore would break account isolation (FR-008). |
| Repo decorator for allowed-source checks | FR-012 requires refusal before download, for every install path. | Checking inside each caller would let one path skip the rule. |

## Phase 0 Output

See [research.md](./research.md). All NEEDS CLARIFICATION items in Technical Context are resolved there (none remain unresolved in this plan).

## Phase 1 Output

- [data-model.md](./data-model.md): entities, fields, validation rules, state transitions.
- [contracts/plugin-hub-api.md](./contracts/plugin-hub-api.md): API contract (App SDK kinds, custom routes, error mapping).
- [quickstart.md](./quickstart.md): runnable validation scenarios.

**Post-design Constitution Check**: PASS (no change from the pre-design check; the design adds no new external services and no unsigned load path beyond the internal list).
