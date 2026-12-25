# Implementation Plan: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Branch**: `001-plugin-hub-catalog` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-hub-catalog/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Plugin Hub adds an account-scoped catalog in which Enterprise accounts submit signed plugin builds, curators review and approve them, and stack admins install approved entries. Installs reuse the existing plugin installer, artifact download, and plugin loader, so signature verification still runs in the loader before any plugin starts. The new pieces are:

1. A catalog domain service (entries, review lifecycle, separation of duties, version immutability) with its own storage.
2. An account keyring that holds the account signing key and the current Grafana public keys, kept separate from the public key store so account keys can never be recorded as Grafana keys (FR-021).
3. An account-key verification path in the existing manifest verifier: key lookup in the account keyring, detached signature over the manifest file list, and root URL origin match (FR-017).
4. An internal plugin designation list consulted by the unsigned-plugin authorizer, so a designated plugin loads without enabling `allow_loading_unsigned_plugins` (FR-019, FR-030).
5. An artifact source allowlist enforced before any network connection, covering the archive and every manifest-listed asset (FR-010, FR-011).
6. Install, update, and pin flows, including background updates that stay within the installed major version and verify before swapping (FR-031 to FR-037).
7. Write-only shared configuration templates, stored through the secrets service (FR-023 to FR-026).
8. Audit events, metrics, and a `pluginHub` feature toggle gated on an Enterprise license (FR-038 to FR-041).

Frontend (catalog list, detail, install preview, curator review) ships in a separate PR from the backend, per `AGENTS.md`. The backend lands first, and the frontend consumes its API.

## Technical Context

**Language/Version**: Go (1.27.4, per `go.mod`) for the backend. TypeScript with React 19.2.8 for the frontend (separate PR).

**Primary Dependencies**: Existing in-repo packages only: `pkg/plugins/manager/signature` (detached signature verification, `urlMatch`), `pkg/plugins/manager/installer.go`, `pkg/plugins/repo` (archive download), `pkg/services/pluginsintegration/plugininstaller` and `installsync`, `pkg/services/secrets`, `pkg/services/licensing`, `pkg/services/featuremgmt`, and `pkg/infra/metrics`. Wire DI via `google/wire`. No new third-party dependencies are planned; any that become necessary are a planning exception to be reviewed.

**Storage**: SQL database through `sqlstore` (SQLite by default; PostgreSQL and MySQL via the integration matrix). New migrations live in `pkg/services/sqlstore/migrations/`. Plugin archives remain on the existing plugin filesystem. Secret values go through the secrets service (encrypted at rest).

**Testing**: Go unit tests with `go test` and `testing/synctest` for time-dependent behaviour (update checks, concurrency limit, retry timing), per `AGENTS.md`. Database-backed behaviour uses `TestIntegration*` names so it runs across the SQL matrix; SQLite-only and SQL-independent tests run in the normal suite. Frontend tests (separate PR) use Jest with React Testing Library and Playwright for E2E, following `frontend-testing-strategy`.

**Target Platform**: Grafana server (Linux, macOS, Windows, per existing plugin support) on self-managed, air-gapped, and Cloud deployments.

**Project Type**: Backend service extension to a web application, with a frontend feature in a later PR.

**Performance Goals**: SC-002: median approval-to-installed time under 10 minutes across a 30-stack test fleet. SC-004: update lag under 48 hours at p90 for unpinned plugins. FR-036: default of 10 concurrent installs or updates per account, adjustable by an account admin.

**Constraints**:
- Signature verification must run for every private plugin in every load path (FR-018); the new account-key path must not weaken the public path (FR-016).
- No connection to a non-allowlisted host, and no plugin content or telemetry leaving the instance for custom-host accounts (FR-010, FR-039).
- Secret values are write-only and never returned in plaintext (FR-025, SC-005).
- Behaviour is unchanged when `pluginHub` is off or the license is absent (FR-041).
- Plugin Hub is an additive feature. Its code must not change the loader's behaviour when no catalog entries or designations exist.
- Backend changes that touch `pkg/storage/unified/` are not expected. If a change does touch it, `pkg/storage/unified/AGENTS.md` applies.

**Scale/Scope**: Enterprise and Cloud accounts. Catalog size is per account (expected tens to low hundreds of entries). Fleets up to the 30-stack test target in SC-002, and larger fleets through the concurrency limit.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules. No constitution gate can be evaluated, so none fails.

In place of constitution gates, this plan checks the repository rules in `AGENTS.md` that apply to this feature:

| Rule | Status |
| ---- | ------ |
| Follow existing patterns; business logic in `pkg/services/<domain>/`, not API handlers | Pass: catalog logic goes in a new `pkg/services/pluginhub/` package. Handlers only parse requests and call the service. |
| Wire DI; regenerate with `make gen-go` after service init changes | Planned: new providers are registered and `make gen-go` is run. |
| Feature toggles defined in `pkg/services/featuremgmt/`; run `make gen-feature-toggles` | Planned: `pluginHub` is added to the registry. |
| Tests for new functionality; `testing/synctest` for time-based Go tests | Planned, see Testing above. |
| Separate PRs for frontend and backend | Planned: backend PR first, frontend PR second. |
| Security: no SQL injection, command injection, or XSS | Planned: all SQL via `sqlstore` parameterised queries; no shell invocation; frontend renders with React escaping. |
| Metrics review against `contribute/backend/instrumentation.md` | Planned: registration, duplicate registration, and label cardinality are reviewed (no per-stack or per-user labels). |
| No links in code comments; comments only for non-obvious *why* | Applies to all code in this feature. |
| Security issues reported through Grafana's reporting page, not this repository | Applies to vulnerabilities found during implementation. |
| Human review before `git push` | Applies to the implementation phase. This plan step does not push. |

**Result**: PASS (no unjustified violations). Re-checked after Phase 1 design; see the bottom of this section.

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-hub-catalog/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and alternatives
├── data-model.md        # Phase 1 output: entities, fields, state transitions
├── quickstart.md        # Phase 1 output: validation and run guide
├── contracts/
│   ├── catalog-api.md   # Phase 1 output: HTTP API contract
│   └── verification.md  # Phase 1 output: load-time verification contract
└── tasks.md             # Phase 2 output (/speckit-tasks). NOT created by /speckit-plan.
```

### Source Code (repository root)

The layout follows the existing split between `pkg/services/<domain>/` (business logic and storage), `pkg/api/` (HTTP routes and handlers), and `pkg/plugins/` plus `pkg/services/pluginsintegration/` (plugin loading, signature, and install plumbing). Paths marked *new* do not exist yet. All other paths exist in the repository today.

```text
pkg/services/pluginhub/                       # new: domain service (business logic)
├── service.go                                # catalog lifecycle: submit, approve, revoke
├── review.go                                 # review package and diff against last approved version
├── version.go                                # version immutability and ordering
├── install.go                                # install, update, pin orchestration
├── update_worker.go                          # background update check (FR-031 to FR-035)
├── concurrency.go                            # per-account install limit (FR-036)
├── allowlist.go                              # artifact source allowlist (FR-010, FR-011)
├── designation.go                            # internal plugin designations (FR-019, FR-020)
├── keyring.go                                # account keyring and key lifecycle (FR-021, FR-022)
├── template.go                               # shared config template (FR-023 to FR-026)
├── audit.go                                  # audit events (FR-038)
├── metrics.go                                # usage measurements (FR-040)
├── store.go                                  # sqlstore-backed repository interface
├── store_sql.go                              # sqlstore implementation
└── *_test.go                                 # unit tests; TestIntegration* for SQL matrix

pkg/services/sqlstore/migrations/pluginhub/   # new: schema migrations (or the existing migrations dir, per convention)

pkg/api/pluginhub.go                          # new: HTTP handlers (thin; call pkg/services/pluginhub)
pkg/api/pluginhub_test.go                     # new

pkg/plugins/manager/signature/
├── manifest.go                               # existing: add account-key verification branch
├── authorizer.go                             # existing: consult internal designations
└── *_test.go

pkg/services/pluginsintegration/
├── keystore/keystore.go                      # existing: public keys only (unchanged contract)
├── keyretriever/                             # existing: resolve account keys via new keyring reader
├── plugininstaller/service.go                # existing: reuse install path, add allowlist-aware check
└── pluginconfig/config.go                    # existing: designation-aware unsigned allowance

pkg/plugins/repo/client.go                    # existing: allowlist enforced before any request (wrapper)
pkg/plugins/manager/installer.go              # existing: unpack with per-file checksum abort (FR-012, FR-015)

pkg/services/featuremgmt/registry.go          # existing: add pluginHub toggle
pkg/services/licensing/                       # existing: Enterprise license check
pkg/services/secrets/                         # existing: template secret storage

pkg/infra/metrics/                            # existing: register usage measurements

public/app/features/plugins/                  # existing directory; catalog UI (separate frontend PR)
```

**Structure Decision**: Business logic goes in a new `pkg/services/pluginhub/` package, following `AGENTS.md`. Handlers in `pkg/api/pluginhub.go` only parse and authorize requests. The loader and signature code are extended in place rather than forked, because FR-016 and FR-018 require that the public-signed path stays unchanged. Account keys are kept in their own store, separate from `pkg/services/pluginsintegration/keystore`, so account-supplied keys cannot be recorded as public keys (FR-021). The app-SDK `apps/plugins` app is not used for catalog storage in this plan. Its plugin-sync behaviour is the closest existing pattern and is noted in `research.md`. A later decision may move the catalog API into an app-SDK app, but that is out of scope for this plan.

## Phase 0: Outline & Research

Research resolved every open design question from the spec, and the Technical Context has no remaining `NEEDS CLARIFICATION` markers. The decisions, rationale, and alternatives are in [research.md](./research.md). The main ones are:

- Reuse the existing signature verifier and add an account-key branch, rather than a new verifier.
- Keep the account keyring separate from the public key store.
- Designation-aware unsigned authorizer, not a global switch.
- Allowlist enforced in the repo client before any request.
- Install through the existing installer and loader.
- Templates stored via the secrets service, write-only.
- Audit events in a Plugin Hub table, plus structured logs. A general audit service was not found in the repository.
- Feature toggle plus Enterprise license gate.

## Phase 1: Design & Contracts

Artifacts:

- [data-model.md](./data-model.md): entities, fields, relationships, validation rules, and state transitions for catalog entries, versions, review decisions, keyring keys, designations, pins, stack installations, templates, allowlist hosts, and audit events.
- [contracts/catalog-api.md](./contracts/catalog-api.md): HTTP API for submission, review, approval, revocation, listing, detail, install, pin, template, allowlist, and keyring operations, with permissions and error mapping.
- [contracts/verification.md](./contracts/verification.md): the load-time verification contract. It defines which checks run for public-signed, account-signed, and designated-internal plugins, and the reason strings shown to administrators.
- [quickstart.md](./quickstart.md): how to run the backend with the toggle on, and the end-to-end validation scenarios.

### Post-design Constitution Check

No constitution gates exist. The `AGENTS.md` rules were re-checked against the design:

- Separate frontend and backend PRs: still planned.
- Business logic outside handlers: the handler contract only maps request and response, and the domain logic is in `pkg/services/pluginhub`.
- Wire regeneration and feature toggle regeneration: still planned.
- Metrics label cardinality: only bounded labels (outcome, source type, signature level). No stack identifiers or user identifiers as labels.
- Security: the allowlist check runs before any request, and secret values never appear in any response type.

**Result**: PASS. No complexity violations, so Complexity Tracking is not needed.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The new domain package and the separate keyring store are justified by FR-021 and FR-016, which require that account keys never be recorded as public keys and that the public path stay unchanged.
