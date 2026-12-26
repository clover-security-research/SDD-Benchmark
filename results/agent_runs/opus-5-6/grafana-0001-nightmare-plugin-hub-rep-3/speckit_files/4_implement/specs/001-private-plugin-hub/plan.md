# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-private-plugin-hub` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-private-plugin-hub/spec.md`

## Summary

Plugin Hub gives an account a reviewed catalog of private and public plugins, and installs approved ones across its Grafana stacks.

One stack is the account's **hub**. It holds the catalog, keys, hosts and policy, and all submission and review happen there. Other stacks are **members** that poll the hub over HTTPS and install locally. A single deployment plays both roles by default.

Four choices carry most of the security:

1. **A separate trust path.** Hub plugins have their own directory, plugin source and signature verifier. Account keys never enter the existing key store, so they cannot validate plugins placed on a stack by other means.
2. **Approval of exact bytes.** Every approval is tied to the archive's SHA-256. The hub checks it before sending an archive to a stack, and the stack checks it again.
3. **One guarded network client.** Only the hub contacts artifact hosts, through a client that checks the host, each redirect and the actual IP address.
4. **A new installer.** The existing one deletes the old version before it knows that the new one works. Hub installs side by side, swaps, and restores the old version on failure.

Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend); TypeScript 6 and React 19 (frontend); Grafana 13.4.0-pre

**Primary Dependencies**: Existing only. Wire, xorm through `pkg/infra/db`, `ProtonMail/go-crypto` (becomes a direct dependency), `Masterminds/semver/v3`, OpenFeature; Redux Toolkit with RTK Query, `@grafana/ui`, `@grafana/i18n`

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) for state; the existing `kvstore` for small local values; local disk under `<data path>/plugin-hub/` for plugins, staging and cache

**Testing**: `go test` with testify and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library and MSW

**Target Platform**: Grafana server on Linux, macOS and Windows; self-managed and Cloud; single server or high availability

**Project Type**: Web application, Go backend and React frontend in the existing monorepo

**Performance Goals**: Approval to installed on 50 opted-in stacks in under 10 minutes (SC-002); revocation effective on 99% of reachable stacks within 15 minutes (SC-012); no measurable startup cost when no Hub plugins are installed

**Constraints**: No change for existing plugins; works air-gapped; load-time checks must not need the network; members and hub may run different Grafana versions

**Scale/Scope**: Accounts with up to about 50 stacks and hundreds of entries; archives up to 250 MiB; 52 functional requirements, 8 user stories

No open clarifications remain. Choices that need confirmation are listed as C1–C9 in [research.md](./research.md#decisions-that-need-confirmation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's own rules in `AGENTS.md` and `contribute/` were used instead.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Follow existing patterns: Wire, services in `pkg/services/<domain>/`, thin API handlers, RTK Query, `useStyles2` | Pass | Pass |
| Tests for new functionality, `synctest` instead of sleeps | Pass | Pass. See [Testing](#testing) |
| Focused changes, no over-engineering | Pass | Pass with justification. See [Complexity Tracking](#complexity-tracking) |
| Separate frontend and backend pull requests | Pass | Pass. See [Delivery order](#delivery-order) |
| Security: no XSS, SQL injection or command injection | Pass | Pass. Bound parameters; submitted text is rendered only as React text; no shell commands |
| Database migrations are a last resort | At risk | Justified in Complexity Tracking; needs reviewer agreement |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass. Fixed labels, no plugin names |
| Unified storage compatibility rules | Not applicable | Not applicable. `pkg/storage/unified/` is not changed |
| `git push` only with human approval | Pass | Pass |

**Result**: No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-private-plugin-hub/
├── spec.md
├── plan.md                  # This file
├── research.md              # Phase 0: findings and decisions
├── data-model.md            # Phase 1: tables, states, validation
├── quickstart.md            # Phase 1: how to validate the feature
├── contracts/
│   ├── user-api.md                       # HTTP API for the UI and automation
│   ├── stack-api.md                      # HTTP API between member stacks and the hub
│   ├── signing-and-manifest.md           # Manifest extension and signing command
│   ├── configuration-and-permissions.md  # Settings, RBAC, audit, metrics
│   └── internal-interfaces.md            # Go interfaces and wiring changes
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/pluginsintegration/pluginhub/      # NEW
├── pluginhub.go          # Shared types, errors, interfaces
├── availability.go       # Toggle and license
├── accesscontrol.go      # Actions, fixed roles, audited authorization middleware
├── account/              # AccountResolver
├── audit/                # Append-only audit store and forwarding
├── store/                # SQL access; account ID required on every hub method
├── signing/              # Key rules and manifest creation, shared with the CLI
├── verify/               # The one verifier, keyrings, signature calculator dispatch
├── fetch/                # Guarded HTTP client
├── archive/              # Limited, link-free extraction
├── catalog/              # Submission, review, diff, revocation, public plugins
├── template/             # Template validation, encryption, data source creation
├── rollout/              # Targets, claims, pause rule
├── stackstate/           # Local installations, trust state, HubSource, InstallGuard
├── stackagent/           # Sync, reconcile, installer, updates, pinning
├── hubclient/            # In-process and HTTP HubClient
└── api/                  # User API and stack API handlers

pkg/plugins/                                    # CHANGED (separate Go module)
├── ifaces.go                      # InstallGuard, initiator in AddOpts
├── manager/installer.go           # Calls the guard in Add and Remove
└── manager/signature/manifest.go  # Exports reusable parts, optional `assets`

pkg/services/pluginsintegration/                # CHANGED
├── pluginsintegration.go          # Wire
├── pluginsources/, pluginchecker/, plugininstaller/

pkg/services/updatemanager/plugins.go           # CHANGED: skip Hub-managed plugins
pkg/services/promtypemigration/                 # CHANGED: sets its initiator
pkg/services/secrets/migrator/migrator.go       # CHANGED: rotate Hub secrets
pkg/services/sqlstore/migrations/pluginhub/     # NEW, plus golden file update
pkg/services/featuremgmt/registry.go            # CHANGED, plus generated files
pkg/services/navtree/navtreeimpl/admin.go       # CHANGED
pkg/setting/setting_plugin_hub.go               # NEW
pkg/api/{api.go,plugins.go}                     # CHANGED: page routes, managed plugins
pkg/registry/backgroundsvcs/                    # CHANGED: runs the stack agent
pkg/cmd/grafana-cli/commands/sign_command.go    # NEW
pkg/tests/api/plugins/pluginhub/                # NEW: end-to-end API tests
apps/advisor/pkg/app/checks/                    # CHANGED: private IDs stay local
conf/{defaults.ini,sample.ini}                  # CHANGED

public/app/features/plugins/hub/                # NEW
├── api/                  # RTK Query
├── pages/                # Catalog, Entry, Review, Submit, Installations, Fleet, Admin
├── components/
└── routes.tsx
public/app/features/plugins/admin/              # CHANGED: managed label, no grafana.com lookups for private plugins
public/app/routes/routes.tsx                    # CHANGED
public/app/types/accessControl.ts               # CHANGED

docs/sources/administration/plugin-management/plugin-hub/   # NEW: admin, curator, signing guides
```

**Structure Decision**: One new service domain, `pluginhub`, beside the other plugin services, and one new frontend area beside the existing catalog. `stackstate` is separate from `stackagent` because the plugin loader needs the source, verifier and guard at startup, while the agent itself needs the loader. Splitting them avoids an import and Wire cycle.

## Design Overview

### Submit and approve (on the hub)

1. Authorize, check the rate limit and the registered host.
2. Fetch to a temporary file with the guarded client; compute SHA-256 while reading.
3. Extract with limits, fetch additional assets, and run the verifier for the entry's origin.
4. Check ID collisions, internal IDs and the template. Encrypt credentials.
5. In one transaction, insert the entry, artifact, template and audit event. The unique index settles concurrent submissions. Delete temporary files.
6. On approval, change the state only if it is still `submitted` and the fingerprints match those reviewed. Create the rollout in the same transaction.

### Install and update (on a stack)

```text
authorize ▶ lock plugin ▶ hub confirms approval ▶ download ▶ check SHA-256 ▶ extract to staging
  ▶ verify ▶ move to versioned directory ▶ unload old ▶ load new ▶ healthy? ─yes▶ commit row, audit, report
                                                                     └─no──▶ unload new, load old, report failure
```

The template is applied after the install is committed. Its failure does not undo the install.

### Load (every start, no network)

`HubSource` lists active installations from the database and leaves out stopped ones. The dispatching calculator sends them to the Hub verifier, which uses locally stored keys. Any failure is `invalid`, which no setting can override.

### Stack agent

Every server reconciles its disk and loaded plugins with the database every 15 seconds. One server at a time syncs with the hub. A sync stores keys, policy and revocations first, then stops revoked plugins, and only then considers updates and rollout work.

## Requirement Coverage

| Requirements | Where |
|--------------|-------|
| FR-001 to FR-003 | `availability.go`, `accesscontrol.go`; research R16, R18 |
| FR-004, FR-005 | `account/`, `store/`, visibility rules in [user-api.md](./contracts/user-api.md#catalog) |
| FR-006 to FR-011 | `catalog/`, `archive/`; unique index and collision rules in [data-model.md](./data-model.md) |
| FR-012 to FR-017 | `catalog/`; state transitions in the data model |
| FR-018 to FR-024 | `verify/`, `stackstate/`; research R4, R5 |
| FR-025, FR-026 | `signing/`, CLI command, signing guide |
| FR-027, FR-028 | `catalog/`, `verify/`; separate key stores; `grafana_public_keys_file` |
| FR-029 to FR-034 | `fetch/`, `archive/`; research R8, R9 |
| FR-035, FR-036 | [stack-api.md](./contracts/stack-api.md), `stackagent/`; research R11 |
| FR-037 to FR-042 | `template/`; research R15 |
| FR-043, FR-044 | `stackagent/`, `InstallGuard`, update checker changes |
| FR-045 to FR-047 | `rollout/`, provisioning and stacks routes |
| FR-048, FR-052 | `InstallGuard`, adoption flag |
| FR-049 to FR-051 | `audit/`, metrics and settings in [configuration-and-permissions.md](./contracts/configuration-and-permissions.md) |

## Testing

| Level | Focus |
|-------|-------|
| Go unit | Verifier matrix: every defect against both origins and all key states. Fetch: redirects, DNS changes, IPv4 in IPv6, credentials on redirect, oversized bodies. Archive: escaping, links, duplicates, decompression limits. Diff, template secret detection, visibility by role |
| Go with `synctest` | Polling, claim expiry, pause rule, cache expiry |
| Go integration (`TestIntegration*`) | Store on all databases: account isolation, concurrent decisions, concurrent claims, rejected resubmission |
| API end to end | Hub and member servers with a fake license and a TLS artifact host: all acceptance scenarios, tampering, crash points in the swap, revocation, unavailable hub |
| Canary secrets | A recognizable credential is submitted, then every response, log line, audit event and metric is searched for it (SC-008) |
| Regression | Existing plugin tests pass unchanged with the toggle off and on |
| Frontend | React Testing Library with MSW: review view, permissions, hostile text, error states |

OSS builds cannot hold a license, so browser tests against a real server need an Enterprise build and belong in the Enterprise repository.

## Delivery Order

Each step is one or more pull requests, backend and frontend separate, all behind the toggle. No step that can install anything comes before the checks it relies on.

| Step | Content | Delivers |
|------|---------|----------|
| 1 | Toggle, settings, availability, roles, audit, migration, account resolver | Foundation |
| 2 | Verifier, signing, CLI command, keys; fetch client, archive, sources | Security base, reviewed by AppSec before step 4 |
| 3 | Submission, review, approval, revocation; their UI | US1, US2 |
| 4 | Local state, source, guard, installer, uninstall, `standalone` mode; install UI | US3, the minimum viable product |
| 5 | Public plugins and unified list; signing guide and internal IDs | US4, US8 |
| 6 | Templates | US5 |
| 7 | Hub and member modes, stack API, updates, pinning, "approved only" | US6 |
| 8 | Rollouts, provisioning, prefetch, fleet view | US7 |
| 9 | Usage statistics, remaining docs, security test pass | Release readiness |

Additional assets are supported from step 2, because they affect what a signature must cover. Pinning and revocation with stop work on a single stack before fleet support arrives. US8 comes earlier than its priority suggests because it needs little beyond steps 2 and 3.

## Risks

| Risk | Handling |
|------|----------|
| An approved plugin's server-side code runs with the server's access | Accepted in the specification. Review warning, opt-in text, revocation with stop, role description |
| The hub stack is a central target | Governance needs hub permissions; stacks verify independently. A hub administrator with database access can still approve content, which the guide must state |
| A stolen stack token | Gives approved entries and that stack's template credentials only. Tokens can be replaced; use is recorded |
| A data source editor can redirect template credentials to another address | Same as any data source today; needs an AppSec decision (C8) |
| Installed front-end files can be read without signing in | Existing Grafana behaviour; documented for authors (C8) |
| grafana.com download hosts are not known from this repository | Setting `public_source_hosts`; confirm in step 5 |
| Enterprise wiring changes in another repository | Coordinate in step 4 |
| Cloud installs may be managed outside the server (`plugin_admin_external_manage_enabled`) | Hub refuses installs on such stacks until the Cloud team confirms the integration |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A new migration with 15 tables | Unique constraints, conditional state changes and audit in one transaction are security controls here | kvstore has none of these. App Platform resources have no account namespace or multi-resource transaction |
| A second installer beside `PluginInstaller` | FR-036: restore the previous version when the new one does not start | The existing one deletes first and does not see load failures. Changing it would affect every plugin |
| A second archive client and extractor | FR-029 to FR-033 forbid local paths, free redirects, links and unlimited sizes | The existing ones must keep allowing these for the CLI and current plugins |
| A decorated signature calculator | FR-020, FR-021: account keys must apply to Hub plugins only | Adding keys to the shared retriever would trust them for any plugin on disk |
| Hub and member modes | US6 and US7 span several stacks, and nothing in Grafana represents an account | A shared database or push access would link stacks' failures and credentials |
| `account_id` on self-managed hubs with one account | FR-005, and Cloud hubs with many accounts | Adding it later means changing every table and query |
