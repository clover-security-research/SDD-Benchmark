# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-private-plugin-hub` | **Date**: 2026-11-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-private-plugin-hub/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-wide private plugin catalog to Grafana. It covers submit, review, approve, and install. Plugins are signed with a key the account owns and stored in a trust set kept separate from Grafana's public keys. Installs are per stack, with pinning, auto-updates within the same major version, opt-in auto-provisioning, and data-source templates whose secrets are never shown.

The technical approach:

- A new **Grafana App SDK app**, `apps/pluginhub` (`pluginhub.grafana.app/v0alpha1`). Account-level kinds are cluster-scoped: `CatalogEntry`, `ConfigTemplate`, `SigningKey`, `HubSettings`. Stack-level kinds are namespaced: `Installation`, `StackSettings`.
- Custom routes handle submission and the state transitions on the server, so users never write status directly.
- Reconcilers handle install, update, and revocation.
- Targeted hardening of the shared plugin code in `pkg/plugins`:
  - a **level-aware signature verifier** that derives the level from which key verified the signature,
  - an **SSRF-safe fetcher** with exact-origin allowlisting and resolved-IP checks,
  - **extraction limits** on archive size and file count,
  - a **dedicated Hub plugin source** that never goes through the unsigned-plugin bypass.

The UI extends the existing catalog in `public/app/features/plugins/admin` and adds Hub management pages in `public/app/features/plugins/hub`. Everything is behind the `pluginHub` toggle and an Enterprise or Cloud license check. Design decisions R-1 to R-17 are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend and apps. TypeScript and React 19 (Node v26.13.0 per `.nvmrc`) for the frontend.

**Primary Dependencies**:

- Grafana App SDK: CUE kinds, codegen, operator and reconcilers, custom routes, admission.
- `github.com/ProtonMail/go-crypto/openpgp`, already used by `pkg/plugins/manager/signature`.
- `apps/secret` inline secure values.
- The existing `pkg/plugins` loader, installer, and repo client.
- Wire DI.
- Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query (generated client), Emotion via `useStyles2`.

**Storage**: Unified storage through the App Platform for all Hub kinds. No new legacy SQL migrations. Secrets go through `apps/secret` (envelope encryption). Plugin files go on the filesystem under `[plugin_hub] install_path` (default `<paths.plugins>/.pluginhub`), plus a cache of public keys only in `<install_path>/.keyring.json`.

**Testing**:

- Go `testing`, using `testing/synctest` for throttling and backoff and `httptest.NewTLSServer` for fetching.
- `TestIntegrationPluginHub*` in `pkg/tests/apis/pluginhub/`.
- Jest with React Testing Library, following the `frontend-testing-strategy` skill.
- Playwright in `e2e-playwright/plugin-hub/`.

**Target Platform**: Grafana server on Linux, macOS, and Windows (Enterprise self-managed and Cloud). Modern browsers.

**Project Type**: Web application (Go backend, App Platform API, React frontend) inside the Grafana monorepo.

**Performance Goals**: Approval to installed on all opted-in stacks has a median under 10 minutes (SC-002). Update lag p90 is under 48 hours (SC-004). Install takes one action and completes in under 2 minutes for the user (SC-005). Submission verification of a 256 MiB archive finishes in under 60 seconds.

**Constraints**:

- Only signed, verified plugins load. There is no unsigned bypass (SC-006).
- Secret values never reach any client, log, or audit event (SC-007).
- Air-gapped accounts make no egress except to registered sources (SC-009).
- Throttling per account. The defaults are `rollout_concurrency` = 10 and `rollout_rps` = 5.
- Archive limits: 256 MiB compressed, 1 GiB uncompressed, 10 000 files.
- The public plugin path behaves exactly as before.

**Scale/Scope**: Up to roughly 1 000 stacks per account and roughly 500 private entries (all versions) per account. 6 kinds, about 10 custom routes, about 6 UI pages. 7 user stories, delivered in phases P0 to P5 (R-17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: it has no ratified principles. Following the instruction to decide autonomously, the gates below come from the repository's binding guidance in `AGENTS.md`, which `CLAUDE.md` includes, together with the spec's security posture. This substitution is recorded here. Ratifying a constitution is left to `/speckit-constitution`.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md "Principles") | PASS | PASS | App SDK app modelled on `apps/plugins` and `apps/provisioning`. RBAC on `pkg/registry/apps/plugins/accesscontrol.go`. UI in `features/plugins`. Generated RTK client (R-1, R-15). |
| G2 | Tests for new functionality. Go uses `testing/synctest` rather than sleeps. Frontend follows the testing-strategy skill | PASS | PASS | R-16, quickstart suites, named security regression tests. |
| G3 | Keep changes focused, no over-engineering | PASS | PASS | Reuses the loader, installer, `repo.Client`, `os.Root` extraction, secrets, and audit logger. Existing code changes are opt-in options with zero-value defaults (R-3, R-4, R-5). |
| G4 | Separate frontend and backend PRs (AGENTS.md) | PASS | PASS | Delivery split R-17. |
| G5 | Security: no XSS, SQLi, command injection, plus the spec's §6.9 goals | PASS | PASS | SSRF-safe fetcher (R-4), level-derived trust (R-3), no unsigned bypass (R-3, R-6), separation of duties (R-7, R-8), secrets kept in `apps/secret` (R-9, R-10), redaction tests. Review markdown and README content are rendered with the existing sanitised renderer. |
| G6 | Metrics follow `contribute/backend/instrumentation.md`: no duplicate registration, bounded label cardinality | PASS | PASS | R-13: `grafana_pluginhub_*` metrics, no plugin or account labels, registered once. |
| G7 | Feature toggles defined in `featuremgmt`, regenerated with `make gen-feature-toggles`. Wire with `make gen-go`. Apps with `make gen-apps` | PASS | PASS | R-14. Codegen steps are listed in the Project Structure section. |
| G8 | Comments explain *why* and contain no links | N/A (planning) | N/A | Applies during implementation. |
| G9 | Human review gate before `git push` | N/A | N/A | This step does not push. |
| G10 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | PASS | PASS | No changes to `pkg/storage/unified/`. The Hub only uses it as a client through the App SDK. |

There are no violations, so the Complexity Tracking table is empty. One item is still noted for reviewers: the **new app and module** (`apps/pluginhub`). It is the standard pattern for a new API group, not added complexity.

## Project Structure

### Documentation (this feature)

```text
specs/001-private-plugin-hub/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R-1..R-17
├── data-model.md        # Phase 1: kinds, fields, state machines
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── pluginhub-api.md # REST/App Platform endpoints & error reasons
│   ├── rbac.md          # actions, fixed roles, invariants
│   ├── audit-events.md  # audit record schema & action list
│   └── ui.md            # routes, pages, visibility rules
├── checklists/requirements.md   # (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
# Feature toggle & codegen
pkg/services/featuremgmt/registry.go              # + pluginHub toggle (then make gen-feature-toggles)
conf/defaults.ini                                 # + [plugin_hub] section (install_path, artifact_store_url,
                                                  #   max_archive_bytes, max_archive_uncompressed_bytes,
                                                  #   max_archive_files, rollout_concurrency, rollout_rps, air_gapped)
pkg/setting/setting_plugin_hub.go                 # parse [plugin_hub]

# Shared plugin hardening (opt-in, zero-value = current behaviour)
pkg/plugins/manager/signature/
├── keyset.go                                     # TrustedKeySet iface; GrafanaKeySet; level derivation
├── manifest.go                                   # Calculate(..., WithKeySet, WithDerivedLevel, WithStrictRootURLs)
└── manifest_hub_test.go                          # spoofed keyId, level mismatch, internal w/o signature
pkg/plugins/repo/client.go                        # accept injected *http.Client
pkg/plugins/storage/fs.go                         # ExtractOpts{MaxTotalBytes, MaxFiles, MaxFileBytes}
pkg/services/pluginsintegration/
├── pluginhub/fetch/                              # SSRF-safe client: exact origins, redirect & dial checks
├── pluginhub/keyset/                             # AccountKeySet (SigningKey-backed, disk public-key cache)
├── pluginsources/                                # + PluginHub source (read-only when toggle off); external source skips install_path
└── pluginsintegration.go                         # wire providers (then make gen-go)

# The app
apps/pluginhub/
├── Makefile, go.mod, go.sum                      # (then make update-workspace)
├── kinds/
│   ├── manifest.cue                              # group pluginhub.grafana.app, v0alpha1, routes
│   ├── catalogentry.cue  configtemplate.cue  signingkey.cue
│   ├── hubsettings.cue   installation.cue    stacksettings.cue
└── pkg/
    ├── apis/pluginhub/v0alpha1/                  # generated (make gen-apps)
    ├── app/app.go                                # app wiring, admission, authorizer
    ├── account/                                  # AccountResolver iface + single-instance impl
    ├── submit/                                   # POST /submissions pipeline
    ├── verify/                                   # extraction + review payload + verifier glue
    ├── lifecycle/                                # approve/reject/revoke, template approve, key rotate/retire/sign
    ├── reconcile/                                # entry, installation, revocation reconcilers; throttle
    ├── audit/                                    # Emitter + OSS sink
    └── metrics/                                  # grafana_pluginhub_* collectors
pkg/registry/apps/pluginhub/
├── register.go                                   # gated by toggle + licensing.FeatureEnabled("pluginHub")
└── accesscontrol.go                              # actions & fixed roles (contracts/rbac.md)
pkg/registry/apps/apps.go, wireset.go             # register installer
pkg/tests/apis/pluginhub/                         # TestIntegrationPluginHub*

# Frontend
public/app/api/clients/pluginhub/v0alpha1/        # generated RTK Query client
public/app/features/plugins/admin/
├── pages/Browse.tsx, PluginDetails.tsx           # merged catalog, badges, Hub tab
├── components/PluginHubTab/                      # template preview, pin, banners, replace modal
└── routes.tsx                                    # + hub routes behind toggle
public/app/features/plugins/hub/
├── pages/{Submissions,ReviewQueue,ReviewDetail,HubSettings,StackSettings}.tsx
├── components/{FileDiffTable,PermissionsDiff,BackendCodeWarning,SigningKeys,AllowedSources}.tsx
└── __tests__/
packages/grafana-e2e-selectors/src/selectors/pages.ts   # PluginHub selectors
public/locales/en-US/grafana.json                 # make i18n-extract
e2e-playwright/plugin-hub/                        # submit → approve → install
```

**Structure Decision**: Grafana monorepo layout. The backend is a new App SDK app (`apps/pluginhub`) registered through `pkg/registry/apps/pluginhub`, with small opt-in extensions to `pkg/plugins` and `pkg/services/pluginsintegration`. The frontend extends `public/app/features/plugins/admin` and adds `public/app/features/plugins/hub`. Backend and frontend changes ship as separate PRs (R-17).

## Phase summary

- **Phase 0 (research)**: complete. See [research.md](./research.md). It resolves tenancy mapping (R-2), trust sets (R-3), fetch safety (R-4), extraction limits (R-5), loading and toggle-off behaviour (R-6), state machine (R-7), RBAC including the signing path (R-8, R-8a), key custody (R-9), template secrets (R-10), reconciliation and throttling (R-11), audit (R-12), metrics (R-13), gating (R-14), UI (R-15), tests (R-16), and delivery (R-17). No NEEDS CLARIFICATION remains.
- **Phase 1 (design)**: complete. See [data-model.md](./data-model.md), [contracts/](./contracts/), and [quickstart.md](./quickstart.md).
- **Post-design Constitution re-check**: all gates pass (see the table above).

## Decisions made autonomously (for the AppSec review)

These were made during planning without a human, in addition to spec D-1 to D-12:

1. The constitution is an unfilled template, so the gates come from AGENTS.md (see Constitution Check).
2. Account maps to cluster scope (one instance on self-managed) and stack maps to namespace (R-2). On Cloud, a remote `AccountCatalog` is used, and it is outside this repository.
3. Private Hub manifests **must** include `rootUrls`, and `private-glob` is not accepted for Hub entries (R-3).
4. The signing route requires `signingkeys:sign`, which only account admins have by default. Signing never creates or approves an entry (R-8a).
5. Curator and author fixed roles are not granted to any basic role by default (R-8).
6. Signing keys are generated on the server only. Importing keys is deferred (R-9).
7. The Hub plugin source stays registered in read-only mode when the toggle is off, so existing installs keep loading with verification (R-6).
8. Security-critical revocation unloads the plugin but keeps its files (R-11).
9. The tunable defaults are listed in research "Resolved unknowns".

## Complexity Tracking

No Constitution Check violations, so nothing to justify.
