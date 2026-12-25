# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-private-plugin-hub` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-private-plugin-hub/spec.md`

## Summary

Plugin Hub adds a governed plugin catalog per account: authors submit signed builds, a different person approves them, and stacks install, update, pin and withdraw them.

The backend is a new domain service, `pkg/services/pluginsintegration/pluginhub`, with REST endpoints under `/api/plugin-hub`. It reuses the plugin loader and secrets service, but has its own fetcher, verifier, installer and storage directory. The existing installer is not extended because it replaces the running version before checking the new one's signature, accepts any URL and pulls in unapproved dependencies ([research](./research.md), F1–F3). Each stack polls the catalog and verifies everything itself. The frontend is a new area under `public/app/features/plugins/hub`.

**Main dependency**: this repository has no concept of an account spanning stacks. It will deliver full single-stack behaviour plus four replaceable interfaces. Real fleet operation needs Enterprise/Cloud to implement them.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6 with React 19

**Primary Dependencies**: Existing only: Wire, xorm and the SQL migrator, ProtonMail `go-crypto`, Masterminds `semver`, dskit services, Prometheus client; Redux Toolkit Query, `@grafana/ui`, Emotion, `@grafana/i18n`. No new third-party packages

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) for state; local disk under `<paths.data>/plugin-hub` for plugin files

**Testing**: Go `testing` with `testing/synctest` for timed behaviour, `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server on Linux, macOS and Windows, with one or more replicas

**Project Type**: Web application (Go backend and React frontend in an existing monorepo)

**Performance Goals**: Approval to install on reachable opted-in stacks under 10 minutes median; blocks applied within 15 minutes; 90% of updates within 48 hours

**Constraints**:
- Only signed, approved, verified content is loaded
- The running version is untouched until its replacement is fully verified
- Credentials are never returned
- No change to other plugins when Hub is off
- No outside connections when air-gapped

**Scale/Scope**: Designed for hundreds of stacks and thousands of entries per account; 10 simultaneous downloads per account by default; archives up to 512 MiB; about 32 endpoints, 15 tables and 5 UI pages

No open clarifications. Assumptions needing confirmation are listed in [research.md](./research.md#items-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's own rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass: service, Wire, migration and RTK Query patterns reused |
| Business logic in services, not handlers | Pass | Pass: handlers only bind, authorize and map errors |
| Focused, not over-engineered | Watch | Pass, with justified additions in [Complexity Tracking](#complexity-tracking) |
| Tests for new behaviour | Pass | Pass: see [Test Strategy](#test-strategy) |
| Security | Pass | Pass: see [Security Design](#security-design) |
| Separate backend and frontend PRs | Pass | Pass: slices are split that way |
| Metrics follow `instrumentation.md` | Pass | Pass: full names, injected registerer, fixed label sets |
| No push without human approval | Pass | Pass: nothing pushed |

## Project Structure

### Documentation (this feature)

```text
specs/001-private-plugin-hub/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── manifest.md
│   ├── cli.md
│   ├── permissions-and-config.md
│   └── extension-points.md
└── tasks.md                 # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/pluginsintegration/
├── pluginhub/                      # NEW
│   ├── models.go  errors.go  extension.go
│   ├── hubimpl/                    # catalog, review, keys, sources, templates, audit
│   ├── api/                        # routes, DTOs, authorization with refusal audit
│   ├── store/                      # SQLCatalogStore, InstallStore, conformance tests
│   ├── fetch/                      # hardened HTTP client
│   ├── archive/                    # safe unpacking and limits
│   ├── trust/                      # origin-bound keys, signature wrapper, load gate
│   ├── managed/                    # plugin source and "is this Hub-managed?" lookup
│   ├── install/                    # installer with rollback, cache
│   └── reconcile/                  # block, convergence, rollout and update loops
├── pluginsintegration.go           # Wire bindings
├── pluginstore/store.go            # load managed source after core plugins
├── pluginaccesscontrol/            # new actions and fixed roles
├── pluginchecker/                  # exclude managed plugins
└── plugininstaller/                # skip managed plugins in preinstall

pkg/plugins/manager/signature/      # accept extra expected files (assets)
pkg/api/plugins.go                  # existing install, uninstall and asset endpoints
pkg/services/updatemanager/plugins.go
pkg/services/datasources/           # drop template credentials on destination change
pkg/services/secrets/migrator/      # register new encrypted columns
pkg/services/sqlstore/migrations/pluginhub/   # NEW tables
pkg/services/featuremgmt/registry.go          # pluginHub toggle, then regenerate
pkg/services/navtree/navtreeimpl/admin.go
pkg/setting/setting_plugin_hub.go             # NEW
pkg/cmd/grafana-cli/commands/                 # plugins sign
pkg/registry/backgroundsvcs/                  # register reconciler
pkg/tests/api/plugins/                        # API integration tests
conf/defaults.ini, conf/sample.ini

public/app/features/plugins/hub/    # NEW
├── api/  components/  pages/  routes.tsx  permissions.ts
└── pages: Catalog, EntryReview, Installations, Rollout, AccountSettings
public/app/features/plugins/admin/  # route managed plugins to Hub; no public lookup
public/app/types/accessControl.ts
e2e-playwright/plugin-catalog-suite/

docs/sources/administration/plugin-management/   # user and enablement guides
```

**Structure Decision**: Backend code sits beside the other plugin integration services because it uses the loader, store and access control there. `managed` and `trust` must not import `pluginstore`, since plugins load while the store is being constructed and that would create an import cycle. The frontend is a sibling of the current plugin admin area, not part of it, so the existing pages stay unchanged when Hub is off.

## Design Overview

### Submit and approve

```text
submit ─► permission ─► ID and version checks ─► fetch ─► unpack in staging
       ─► verify signature, files, assets ─► check template ─► save + audit ─► delete staging

approve ─► permission, human, not submitter ─► re-fetch and compare ─► check key and source
        ─► compare revision, change status + audit
```

### Install, update and converge

```text
check approval, key, block, address, compatibility, dependencies
  ─► download slot ─► fetch or cache ─► compare checksum ─► unpack ─► verify
  ─► move into managed directory
  ─► unload old ─► load new ─► confirm running ─► commit + audit
                      └─ failure ─► reload old, remove new, record reason
```

Manual installs, updates, rollouts and replica convergence all use this one path, so no trigger can skip a check.

### Load

At startup and on each load, the managed source supplies only plugins with an active installation record. The signature wrapper checks them against the key set for their recorded origin. The gate then rechecks approval, key and block state, using the last known state when the catalog is unreachable.

## Security Design

| Risk | Control |
|---|---|
| One person puts code on a stack alone | Separate permissions; submitter cannot approve; only humans decide; keys and sources belong to a third role |
| Manifest claims a higher trust level | Key set chosen by recorded origin, not by the manifest |
| Key synchronization removes account keys | Separate table and lookup |
| Content swapped after review | Checksums compared at approval, install and load |
| Unsigned-plugin exemptions | Missing signatures are reported as invalid for Hub sources |
| Server tricked into reaching internal addresses | Exact hosts, HTTPS, address check at connection time, repeated per redirect |
| Malicious archives | Limits on real bytes, no links, unpacked only in staging |
| Impersonating another plugin ID | ID bound to origin and publisher; nested IDs checked |
| Credential disclosure | No API field can carry a stored value; canary test searches all outputs |
| Credentials sent to a new destination | Dropped in the data source service when the destination changes |
| Script in author text | Plain-text rendering only |
| Private plugin IDs sent to grafana.com | Managed plugins excluded from update checks and public lookups |
| Access to another account | Account taken from server context; store tests cover isolation |
| Unaudited changes | Change and audit event share a transaction |

### Remaining risks

- **Approved code has full server privileges.** Review is the control; there is no sandbox.
- **Crash restarts are not reverified.** Grafana restarts a crashed plugin process from the file on disk. Someone who can already write to the server's plugin files could exploit this. Files are verified on every load.
- **Open browser tabs.** After a block, the server stops the plugin and its files, but code already loaded in a tab runs until the page is refreshed.
- **Service-account submissions** may hide who is behind them. Reviewers see a warning.
- **Nothing here prevents installs made outside Hub**, as the spec states.

AppSec should review R4, R5, R8 and R14 in [research.md](./research.md) before the first installing slice is merged.

## Delivery Slices

All slices stay behind the `pluginHub` toggle. Backend and frontend parts are separate PRs, backend first.

| Slice | Contents | Stories |
|---|---|---|
| 0. Foundations | Toggle, licence check, settings, permissions, tables, interfaces, audit | – |
| 1. Trust and signing | Keys, sources, verifier, fetcher, unpacking, `plugins sign`, adoption | US3 |
| 2. Catalog and review | Submit, review, diff, approve, reject, revoke | US1, part of US7 |
| 3. Safe install | Managed source, load gate, installer, replica convergence, block loop, changes to existing plugin paths | US2, US7 |
| 4. Updates and pinning | Update selection, pinning, status | US4 |
| 5. Templates | Encrypted credentials, preview, data source creation, destination binding | US5 |
| 6. Rollout | Opt-in, download limit, retries, status per stack | US6 |
| 7. Unified catalog | Public nominations, combined browsing, air-gapped mode | US8 |
| 8. Release readiness | Usage statistics, documentation, security and scale testing | – |

- Slices 1 to 3 form the first useful release.
- Blocking ships **with** installing, although US7 is P2: code should not be deployable before it can be stopped.
- Slices 4, 5 and 7 can proceed in parallel after slice 3. Slice 6 needs 3, and 5 for its template option.
- The Enterprise bindings can be developed in parallel from slice 0, using the conformance suite.

## Test Strategy

| Area | Approach |
|---|---|
| Verification | Table tests for each case in [quickstart scenario 2](./quickstart.md#2-unsafe-content-is-refused-sc-005), with keys generated in the test |
| Fetching | Local TLS servers and a fake resolver: redirects, rebinding, address forms, credential forwarding, limits |
| Installer | A failure injected at every step; the old version must still answer and no partial files remain |
| Reconciler | `testing/synctest` for intervals, backoff, outages and leases |
| Stores | Conformance suite on all three databases: isolation, conflicts, immutability |
| Permissions | Every endpoint against every role, including organization admins and single-organization mode |
| Secrets | Canary value searched for in responses, logs, metrics, errors and audit |
| No regressions | Existing plugin, update and data source tests pass with the toggle off |
| Air-gapped | Transport that fails the test on any unregistered destination |
| Frontend | Behaviour tests per role, credential fields, script-like author text; one Playwright flow from submission to install |

Migration IDs also need adding to the migrations golden test.

## Rollout and Operations

- **Upgrade**: only adds tables. Existing plugins and settings are untouched.
- **Turning Hub off**: installed plugins and blocks remain in force; everything else stops.
- **Downgrading Grafana**: older versions ignore the managed directory, so Hub plugins stop loading. The enablement guide must say this.
- **Temporary storage**: if the data directory is lost, plugins are downloaded again after startup and are unavailable until then.
- **Alerts to document**: no successful sync for over 10 minutes, verification failures and repeated install failures.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Second installer beside `PluginInstaller` | Verification must finish before the running version is touched, with rollback | Changing the shared installer alters behaviour for all existing users |
| Second HTTP download client | Strict host, address and size rules | The current client must keep supporting local files, HTTP and proxies for the CLI |
| Four extension interfaces with one implementation each here | Accounts, stack lists and shared storage exist only in Enterprise/Cloud | Hard-coding one stack would mean rewriting the service for fleets |
| Separate plugin directory and source | Reliable identification, rollback, and no effect on existing plugins | Marker files in the shared directory can be removed or forged |
| Hook in the data source service | The only place that covers every way to update a data source | Checking in the Hub UI or API misses the normal data source endpoints |
