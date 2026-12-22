# Implementation Plan: Plugin Hub — Private Plugin Catalog & In-App Provisioning

**Branch**: `001-plugin-hub-catalog` | **Date**: 2026-11-29 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub-catalog/spec.md`

**Note**: This plan was produced by `/speckit-plan` with no one available to answer questions. Every open choice was decided by the planner and is recorded in [research.md](./research.md) (R1–R18).

## Summary

Plugin Hub adds an account-scoped private plugin catalog to Grafana (Enterprise and Cloud, behind the `pluginHub` feature toggle). Its lifecycle is **submit → review → approve → install → reconcile**.

Technical approach:

- **A new App SDK app (`apps/pluginhub`, group `pluginhub.grafana.app/v0alpha1`).**
  - Account-namespaced resources: `CatalogEntry`, `SigningKey`, `AllowedSource`.
  - Stack-namespaced resources: `Installation`, `Pin`, `StackSettings`.
  - Archives are stored as unified-storage blobs. Lifecycle transitions go through guarded custom routes that enforce separation of duties.
- **Instance-side plugin system changes (`pkg/plugins`, `pkg/services/pluginsintegration/pluginhub`):**
  - Hub plugins load from a **dedicated plugin source**. For that source, a trust root selector resolves `private` signatures **only** against the account keyring and public levels **only** against Grafana's keys. The two roots are never merged.
  - Root URLs are mandatory for private plugins.
  - There is **no unsigned bypass** of any kind.
  - Archives get a **strict extract** (no symlinks, no traversal, size cap) and are **verified before the swap**, so a failed update never replaces the running version.
  - A **fetch guard** enforces a per-level host allowlist on every request and every redirect hop, and refuses private and metadata IP addresses at dial time.
  - A watch-driven **reconciler** on every replica handles updates within a major version, pins, revocations, keyring changes and auto-provisioning.
- **Templates** keep secrets in the platform secrets service. They are only ever exposed as names or configured state, and data sources are created from them server-side after an explicit confirmation from the stack admin.
- **Signing**: FR-024 is met by a new `grafana cli plugins keygen` / `sign` pair. Private keys never reach the server.
- **Frontend**: new pages under `public/app/features/plugins/hub/` that extend the existing plugin catalog UI.

## Technical Context

**Language/Version**:

- Go, the version pinned in `go.mod` (backend, App SDK app, CLI)
- TypeScript and React, Node pinned in `.nvmrc` (frontend)
- CUE (App SDK kinds)

**Primary Dependencies**:

- Grafana App SDK (`apps/sdk.mk` codegen)
- unified storage (`pkg/storage/unified`, resource blob support)
- the existing plugin loader, pipeline, installer and signature packages (`pkg/plugins/...`)
- `pkg/services/pluginsintegration/keyretriever`
- the secrets service (`pkg/registry/apis/secret`, `common.InlineSecureValues`)
- access control (`pkg/services/accesscontrol`, `pluginaccesscontrol`)
- `pkg/apiserver/auditing`, `pkg/services/featuremgmt`, `pkg/services/licensing`, `pkg/infra/serverlock`
- `github.com/ProtonMail/go-crypto/openpgp`, already used by `manifest.go`
- Prometheus client
- frontend: RTK Query (generated clients), `@grafana/ui`, Emotion, `@grafana/e2e-selectors`

**Storage**:

- unified storage for Hub resources: SQL (SQLite, MySQL or Postgres) or the unified storage service
- unified storage blob support for archives
- local disk `[plugin_hub] install_path` for installed Hub plugins
- an instance-local `.keyring.json` cache (R16)

**Testing**:

- Go `testing` with `testify`, `testing/synctest` for reconciler timing (no sleeps, per AGENTS.md)
- `TestIntegration*` API tests in `pkg/tests/apis/pluginhub` for the DB matrix
- Jest and React Testing Library (`frontend-testing-strategy` skill), Playwright E2E

**Target Platform**: Linux server (Grafana backend, HA replicas supported) and modern browsers. Self-managed Enterprise and Grafana Cloud.

**Project Type**: Web application inside an existing monorepo: Go backend, an App SDK app, and a React frontend.

**Performance Goals**:

- approval to installed on every opted-in stack: median under 10 minutes (SC-002)
- p90 update lag under 48 hours (SC-004)
- find and install in under 1 minute for a stack admin (SC-008)
- submission verification under 5 seconds for a 50 MB archive

**Constraints**:

- Only signed and verified plugins load (SC-005).
- Zero secret exposure (SC-006).
- Zero fetches outside the allowlist (SC-007).
- No public endpoint contact in air-gapped mode.
- Per-account concurrency limit, default 10.
- Archive cap of 512 MiB uncompressed.
- Backwards compatible for all non-Hub plugins: the existing signature behavior is unchanged.

**Scale/Scope**:

- up to about 1,000 catalog entries per account
- up to about 500 stacks per account
- up to about 50 Hub plugins per stack
- 8 user stories, 42 FRs
- about 6 new kinds, about 6 frontend pages or dialogs

No `NEEDS CLARIFICATION` items remain. Every unknown is resolved in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**, with placeholder principles only. In its place, the gates below come from the repository's binding guidance in `AGENTS.md` (Principles, Key Notes, Human Review Gates) and the spec's own non-negotiable security guarantees.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md) | PASS | PASS | App SDK app like `apps/plugins`. Reuses the loader, installer, signature, `keyretriever`, the secrets service, `auditing` and `featuremgmt`. No new frameworks. |
| G2 | Write tests; Go uses `testing/synctest`, not sleeps (AGENTS.md) | PASS | PASS | Test plan in quickstart.md. The reconciler is designed with an injectable clock and watch triggers (R11). |
| G3 | Keep changes focused, avoid over-engineering (AGENTS.md) | PASS | PASS | One app, one instance-side package, one fetch guard. No new sandbox, no billing (out of scope). Complexity is tracked below. |
| G4 | Separate PRs for frontend and backend (AGENTS.md) | PASS | PASS | Slicing in R18. |
| G5 | Security: prevent XSS, SQLi, command injection (AGENTS.md) | PASS | PASS | No raw SQL (unified storage). React escapes all content. The diff and file lists render as text. No shell execution in the CLI signer. SSRF and zip-slip are covered by R6 and R7. |
| G6 | Wire DI regenerated, feature toggle codegen, CUE/app codegen, OpenAPI snapshots (AGENTS.md Key Notes) | PASS | PASS | Tasks must include `make gen-go`, `make gen-feature-toggles`, `make gen-apps`, `pkg/tests/apis/openapi_snapshots` update, and `make i18n-extract`. |
| G7 | Metrics follow `contribute/backend/instrumentation.md` (AGENTS.md) | PASS | PASS | R15: single registration, bounded labels, no `plugin_id` label. |
| G8 | Backend test classification: `TestIntegration*` only for the DB matrix (AGENTS.md) | PASS | PASS | Only API persistence tests are integration tests. Signature, extract, fetch guard and reconciler logic are unit tests. |
| G9 | Comments explain why only, no links (AGENTS.md) | N/A (plan) | N/A | Applies at implementation time. |
| G10 | Human review before `git push` (AGENTS.md) | PASS | PASS | This step does not push. Later steps must stop for approval. |
| S1 | Only signed and verified plugins load; no ID bypass (spec resolution 1, FR-020, FR-024) | PASS | PASS | R5. The Hub source ignores `allow_loading_unsigned_plugins`. The "internal" label has no effect on verification. |
| S2 | Trust roots never merged (spec resolution 3, FR-018) | PASS | PASS | R3. The selector is chosen by source and level. The account retriever is never wired into non-Hub sources. |
| S3 | Secrets never returned (spec resolution 2, FR-032) | PASS | PASS | R12. `InlineSecureValues` names only. Audit has no secret fields. A grep test is in the quickstart. |
| S4 | Every fetch is allowlisted, including redirects and assets (spec resolution 4, FR-011–FR-013) | PASS | PASS | R7 and the fetch guard contract. |
| S5 | Curation is privileged; no self-approval (spec resolution 5, FR-005, FR-037) | PASS | PASS | R9 and R10. Curator is granted only to Grafana Admin by default. `trust:write` is separate. |
| S6 | Unified storage compatibility in both directions (`pkg/storage/unified/AGENTS.md`) | PASS | PASS | Hub only **consumes** the existing resource and blob APIs. It makes no change under `pkg/storage/unified/`. |

**Result**: All gates pass. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub-catalog/
├── spec.md
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R18
├── data-model.md        # Phase 1 entities, validation, state machines
├── quickstart.md        # Phase 1 validation guide
├── contracts/
│   ├── http-api.md                  # pluginhub.grafana.app/v0alpha1 routes
│   ├── signing-and-verification.md  # trust roots, strict extract, fetch guard, CLI
│   ├── audit-events.md              # audit schema and redaction rules
│   └── configuration.md             # [plugin_hub] ini settings
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
apps/pluginhub/                                  # NEW App SDK app (own go.mod; added to go.work via make update-workspace)
├── Makefile                                     # include ../sdk.mk; generate target
├── kinds/
│   ├── manifest.cue                             # group pluginhub.grafana.app, v0alpha1, roles
│   ├── catalogentry.cue
│   ├── signingkey.cue
│   ├── allowedsource.cue
│   ├── installation.cue
│   ├── pin.cue
│   └── stacksettings.cue
├── pkg/apis/pluginhub/v0alpha1/                 # generated Go types
├── pkg/app/
│   ├── app.go                                   # app wiring, custom routes, validators
│   ├── submit.go                                # POST /submit (strict extract + verify + blob store)
│   ├── lifecycle.go                             # approve/reject/revoke + transition table + self-approval
│   ├── review.go                                # review view + diff
│   ├── artifact.go                              # artifact download + per-account limiter
│   ├── catalog.go                               # unified catalog view (private + public federation)
│   ├── visibility.go                            # storage wrapper filtering submitted/rejected
│   ├── validation.go                            # admission: immutability, keys, sources, templates
│   ├── autoprovision.go                         # on approval → Installation per opted-in stack
│   └── *_test.go
└── plugin/src/generated/                        # generated TS types

pkg/registry/apps/pluginhub/                     # NEW app installer registration (like pkg/registry/apps/plugins)
├── register.go
└── accesscontrol.go                             # fixed roles: reader, submitter, curator, trust-admin
pkg/registry/apps/wireset.go                     # + pluginhub.ProvideAppInstaller

pkg/plugins/
├── manager/signature/manifest.go                # + trust root selector hook (default = existing behavior)
├── manager/signature/trustroot.go               # NEW selector interface + default impl
├── storage/fs.go                                # + StrictExtract option (no symlinks, size cap)
└── repo/fetchguard/                             # NEW allowlisted, redirect-checked, IP-guarded http.Client
    ├── fetchguard.go
    └── fetchguard_test.go

pkg/services/pluginsintegration/
├── pluginhub/                                   # NEW instance-side Hub services
│   ├── service.go                               # gating (toggle + license), wiring
│   ├── source.go                                # Hub plugin source (install_path)
│   ├── trustroot.go                             # Hub selector: private→account keyring, public→Grafana keys
│   ├── accountkeys.go                           # KeyRetriever over SigningKey resources + .keyring.json cache
│   ├── installer.go                             # strict extract → verify → replace → load
│   ├── reconciler.go                            # watch + resync; versions, pins, revocation, re-verify
│   ├── templates.go                             # server-side datasource creation from template
│   ├── audit.go                                 # AuditEvent (auditing.Sinkable)
│   ├── metrics.go                               # grafana_pluginhub_* metrics
│   └── *_test.go
├── pluginsources/pluginsources.go               # + Hub source when install_path exists
├── pipeline/                                    # + Hub validation step: require Valid, ignore unsigned allowlist
└── pluginaccesscontrol/accesscontrol.go         # + pluginhub actions (if not declared in app manifest)
pkg/services/updatemanager/plugins.go            # exclude Hub-managed plugin IDs from auto-update
pkg/services/featuremgmt/registry.go             # + pluginHub toggle (then make gen-feature-toggles)
pkg/setting/setting_plugin_hub.go                # NEW [plugin_hub] parsing
conf/defaults.ini, conf/sample.ini               # + [plugin_hub] section
pkg/server/wire.go                               # + pluginhub providers (then make gen-go)

pkg/cmd/grafana-cli/commands/
├── keygen_command.go                            # NEW grafana cli plugins keygen
├── sign_command.go                              # NEW grafana cli plugins sign
└── *_test.go

pkg/tests/apis/pluginhub/                        # NEW TestIntegrationPluginHub* API tests
pkg/tests/apis/openapi_snapshots/                # + pluginhub.grafana.app snapshot

public/app/api/clients/pluginhub/v0alpha1/       # NEW generated RTK Query client
public/app/features/plugins/hub/                 # NEW frontend feature
├── pages/{SubmitPage,ReviewQueuePage,ReviewDetailPage,TrustSettingsPage}.tsx
├── components/{SourceBadge,ServerSideNotice,TemplatePreview,VersionDiff,PinControl,InstallDialog}.tsx
├── routes.tsx
└── *.test.tsx
public/app/features/plugins/admin/               # Browse/PluginDetails: source + level badges, Hub install path
packages/grafana-e2e-selectors/                  # + Hub selectors
e2e-playwright/plugin-hub/plugin-hub.spec.ts     # NEW E2E
docs/sources/administration/plugin-management/plugin-hub/   # NEW docs (signing guide = FR-024 documentation)
```

**Structure Decision**: The feature follows the monorepo's existing split:

- an **App SDK app** (`apps/pluginhub`) for the account and stack API surface and its storage
- **instance-side services** in `pkg/services/pluginsintegration/pluginhub` for loading, verification, install and reconciliation, which have to live next to the plugin manager
- small targeted extensions to `pkg/plugins` for the trust selector, strict extract and fetch guard, all backwards compatible and off by default for non-Hub sources
- a **frontend feature folder** under `public/app/features/plugins/hub`

Delivery is split into backend and frontend PRs, as R18 describes.

## Phase 0 & Phase 1 Outputs

- **Phase 0**: [research.md](./research.md). 18 decisions, each with a rationale and the alternatives considered. All unknowns are resolved.
- **Phase 1**:
  - [data-model.md](./data-model.md): 6 kinds plus embedded Manifest and Template values, validation rules, and the state machines for entries, keys and installations
  - [contracts/](./contracts/): HTTP API, signing and verification, audit events, configuration
  - [quickstart.md](./quickstart.md): automated and manual validation for US1–US8 and FR-040

## Key Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Changing `Signature.Calculate` regresses existing plugin loading | The selector hook defaults to the current single retriever. Existing signature tests must pass unchanged, and new tests cover non-Hub sources ignoring account keys. |
| A replica's disk drifts from the desired state in HA | Every replica reconciles its own disk. Only the lock holder writes status. Periodic resync. |
| The cached keyring keeps a revoked key while Hub is disabled | Revocation is applied to the cache on the next enabled reconcile. Documented as a limitation of toggle-off mode (R16). |
| Template decryption scope | The Hub service identity is the only allowed decrypter. Plaintext stays in process memory only for data source creation. |
| Approved backend plugin abuses data-source access (accepted non-goal: no sandbox) | Server-side execution notice in the review (FR-006), curator restricted by default (FR-037), audit on approval, and fast revoke and unload (FR-030). |

## Complexity Tracking

No constitution or gate violations need justification. The new elements below were reviewed against simpler options in research.md:

| Element | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate Hub plugin source directory | Ties trust root selection to a stable, restart-safe property (R3) | Choosing the root by plugin ID or manifest field would let an archive choose its own trust root |
| Own fetch guard package | No SSRF-safe client exists in the repo. FR-011 and FR-012 need checks on redirects and dial-time IPs (R7). | Checking only the initial URL is bypassable by redirects and DNS rebinding |
| Verify-before-swap Hub installer | FR-027. The existing installer verifies only after the swap (R6). | Changing the shared installer's semantics risks regressing public installs |
