# Implementation Plan: Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

**Branch**: `001-private-plugin-hub` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-private-plugin-hub/spec.md`

## Summary

Plugin Hub gives an account a governed plugin catalog: authors submit, a different person approves, and stacks install exactly what was approved.

The backend is a new service, `pkg/services/pluginsintegration/pluginhub`, and the frontend is a new feature, `public/app/features/plugin-hub`. The design rests on four choices:

1. **Separate path to loading.** Hub plugins have their own directory, plugin source and strict verifier. The existing unsigned-plugin and development exemptions cannot reach them, and existing plugins load as before.
2. **Separate trust.** Account keys and Grafana's public keys are never combined. The catalog entry's source decides which set applies.
3. **Desired state.** Install, update, pin and revoke change a database row. Each replica then brings its own disk and processes into line, restoring the previous version on failure.
4. **Stacks pull.** Member stacks poll their account's hub. Changes to a stack are authorized only by that stack.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6.0 with React 19.2; Node 26.13

**Primary Dependencies**: Wire, `grafana-plugin-sdk-go`, `ProtonMail/go-crypto`, `Masterminds/semver/v3`; Redux Toolkit 2.12 (RTK Query), `@grafana/ui`, `@grafana/i18n`. No new third-party dependency

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) in 11 new tables; `SecretsKVStore` for secrets; local disk for plugin files

**Testing**: `go test` with testify and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server on Linux, macOS and Windows; Enterprise or Cloud entitlement required

**Project Type**: Web application (Go backend, React frontend) in the existing monorepo

**Performance Goals**: Approval to installed on reachable opted-in stacks: median under 10 minutes. Revoked copies stopped on 95% of reachable stacks within 10 minutes. Stack sync every 60 seconds

**Constraints**: No change to existing plugin loading; usable without internet access; no outbound connection to an unconfigured host; no secret in any output; correct with several replicas and separate disks

**Scale/Scope**: Designed for about 200 stacks per account, 500 plugins and 5,000 entries; archives up to 500 MiB; 8 user stories and 46 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no principles. The repository's `AGENTS.md` rules are used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns; avoid over-engineering | Pass | Pass. Reuses the loader pipeline, RBAC, secrets, data-source service and extraction code; exceptions are justified below |
| Tests for new functionality | Pass | Pass. See [Test strategy](#test-strategy) |
| Separate frontend and backend PRs | Pass | Pass. Each phase splits them |
| Security: XSS, SQL and command injection | Pass | Pass. See [Security design](#security-design) |
| Metrics follow `instrumentation.md` | Pass | Pass. Full names, injected registerer, bounded labels |
| Avoid new database migrations | **Violation** | Justified in [Complexity Tracking](#complexity-tracking); needs human approval |
| Human approval before `git push` | Pass | Pass. Applies to every PR |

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
│   ├── stack-sync.md
│   └── configuration.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/pluginsintegration/pluginhub/
├── pluginhub.go          # Service interface, availability check, models, errors
├── accesscontrol.go      # Actions and fixed roles
├── api/                  # REST and sync handlers, response types, visibility rules
├── store/                # SQL; every method takes the account
├── trust/                # Leaf package: account keys, strict verifier, load decision
├── hubsource/            # Leaf package: plugin source and on-disk layout
├── fetch/                # Restricted HTTP client, limits, cache
├── catalog/              # Submission worker, review, diff, approval, revocation
├── signing/              # Key management, manifest signing
├── template/             # Validation, secret handling, data-source creation
├── installer/            # Desired state, reconciler, activator, update selection
├── fleet/                # Hub client, in-process equivalent, stack registry
├── publicsource/         # Official listing, versions and archives
└── audit/                # Audit writer

pkg/plugins/
├── ifaces.go                             # Ownership check interface
├── storage/fs.go                         # Optional extraction limits and strict mode
├── manager/installer.go                  # Refuse IDs managed by the Hub
└── manager/signature/                    # additionalAssets field, manifest builder and signer

# Existing files changed
pkg/services/pluginsintegration/pluginsintegration.go     # Wire providers, verifier decorator
pkg/services/pluginsintegration/pluginsources/            # List Hub source; skip managed IDs
pkg/services/pluginsintegration/keyretriever/dynamic/     # HTTPS-only refresh, air-gapped mode
pkg/plugins/pluginscdn/                                   # Never use the CDN for Hub plugins
pkg/services/updatemanager/plugins.go                     # Exclude managed plugins
apps/advisor/pkg/app/checks/                              # Exclude private IDs
pkg/infra/usagestats/validator/                           # Report private Hub types as other
pkg/services/sqlstore/migrations/plugin_hub_mig.go        # New tables
pkg/services/featuremgmt/registry.go                      # pluginHub toggle
pkg/setting/setting_plugin_hub.go                         # [plugin_hub]
pkg/registry/backgroundsvcs/, pkg/api/, pkg/services/navtree/
conf/defaults.ini, conf/sample.ini

public/app/features/plugin-hub/
├── routes.tsx, permissions.ts
├── api/                  # RTK Query endpoints
├── pages/                # Catalog, entry, review, submit, installed, settings
└── components/           # Badges, diff, install confirmation, template summary
public/app/features/plugins/admin/                        # Managed-by-Hub state; no private IDs to grafana.com

pkg/tests/api/pluginhub/                                  # Integration tests
e2e-playwright/plugin-hub-suite/                          # Browser tests
docs/sources/administration/                              # User documentation
```

**Structure Decision**: Extend the existing backend and frontend. The service sits beside the other plugin integration services. `trust` and `hubsource` import neither the loader nor the installer; the loader depends on them, so any other arrangement creates a Wire cycle.

The UI uses `/plugin-hub` rather than `/plugins/...`, whose routes require plugin administration rights that ordinary members lack, and whose second segment is a plugin ID.

## Key Flows

**Submit**: Check permission and human identity → store secrets separately → `202` → claim a fetch slot → download with limits → extract to staging → check ID, version, nested IDs and aliases → verify signature, or check the internal list if there is no manifest → fetch and hash assets → create the entry → delete staging.

**Approve**: Check permission, human identity, not the submitter, and `reviewDigest` → sign the stored file hashes if unsigned → in one transaction, change status, increase the revision and write the audit row.

**Install**: Check permission in the global organization → write desired state → each replica downloads or uses its cache → checks the archive digest → adds the Hub-signed manifest if there is one → strict verification in staging → confirms approval with the catalog → activates → creates the data source if needed → reports status.

**Load at startup**: List active directories → strict verification against local database state → load. No network is used.

**Revoke**: Change status, delete template secrets → stacks see it at the next sync → block installs and warn → if "stop" was chosen, unload and record `stopped`, which the verifier also enforces at every restart.

## Security Design

| Threat | Control | Requirements |
|---|---|---|
| Unsigned or altered plugin loads | Strict verifier never returns `unsigned`; approved manifest digest checked at each load | FR-014, FR-025 |
| One kind of key vouches for the other | Keyring chosen by recorded source; allowed types per source | FR-015 |
| Server made to call internal services | Exact hosts, connection-time address check, redirect checks, no proxy | FR-021, FR-022 |
| Artifact replaced after review | SHA-256 recorded at submission and compared at every fetch | FR-007 |
| Self-approval, including through a second identity | Human users only; submitter and reviewer UIDs compared | FR-011 |
| Curator approves something other than what they saw | `reviewDigest` | FR-007, FR-010 |
| Two curators decide at once | Conditional update on status | FR-012 |
| Organization admin changes the whole instance | Permissions evaluated globally | FR-028 |
| Access to another account | Account taken from server or stack credential; every query filters on it; identical `404` | FR-003 |
| Template credential disclosed | Separate storage, redacting types, no read endpoint, stack-only release | FR-035 |
| Credential sent to a changed address | Reuse requires every other setting to match | FR-037 |
| Impersonating a built-in or public plugin | ID, nested-ID and alias checks; source fixed per installation | FR-008 |
| Hostile archive | Confined extraction, limits counted on real bytes | FR-024 |
| Hostile text | React escaping; no HTML or Markdown from submissions; links limited to `https` | Edge cases |
| Rolled-back sync feed | Revision only increases; revocations are permanent on the member | FR-043 |

**Remaining risks**

- An approved backend plugin runs with the same access as any plugin today. Review is the control (the spec puts a sandbox out of scope).
- Someone with a stack's credential, normally its server operator, can read approved template and artifact-store secrets for that account. Those values are needed on the stack in any case. Credentials can be replaced or disabled, and each release is audited.
- Plugin frontend files are served without login, as they are today. Authors must not put secrets in them; the review page says so.
- The pre-GA security review required by the spec is still needed.

## Requirement Coverage

| Requirements | Component | Design reference |
|---|---|---|
| FR-001–FR-003 | `pluginhub`, `store`, `api` | [R11](./research.md#r11-entitlement), [REST rules](./contracts/rest-api.md#common-rules) |
| FR-004–FR-009 | `catalog`, `api` | [R8](./research.md#r8-submission-is-asynchronous), [visibility](./contracts/rest-api.md#visibility-of-an-entry) |
| FR-010–FR-013 | `catalog`, `accesscontrol.go` | [R9](./research.md#r9-separation-of-duties), [R10](./research.md#r10-permissions) |
| FR-014–FR-017 | `trust`, `hubsource` | [R3](./research.md#r3-where-hub-plugins-live-on-disk), [R4](./research.md#r4-signature-verification), [R5](./research.md#r5-public-keys) |
| FR-018–FR-020 | `signing` | [R6](./research.md#r6-account-keys-and-signing), [key states](./data-model.md#plugin_hub_key-c-public-fields-copied-to-s) |
| FR-021–FR-024 | `fetch`, `storage/fs.go` | [R7](./research.md#r7-fetching) |
| FR-025, FR-028–FR-030 | `installer`, `api` | [R12](./research.md#r12-installation-model-and-high-availability), [R13](./research.md#r13-ownership-of-a-plugin-id) |
| FR-026, FR-027 | `fetch`, `trust`, `installer` | [Manifest extension](./contracts/configuration.md#manifest-extension) |
| FR-031–FR-033 | `fleet`, `installer` | [Stack sync](./contracts/stack-sync.md), [R20](./research.md#r20-fetch-concurrency-across-a-fleet) |
| FR-034–FR-038 | `template` | [R16](./research.md#r16-templates) |
| FR-039–FR-042 | `installer` | [R17](./research.md#r17-updates) |
| FR-043 | `catalog`, `installer`, `trust` | [Key Flows](#key-flows) |
| FR-044–FR-046 | `audit`, metrics, `publicsource` | [R18](./research.md#r18-audit), [R19](./research.md#r19-keeping-private-plugin-names-on-the-instance) |

## Delivery Phases

Backend and frontend are separate PRs in every phase. The toggle stays off until phase 4 is complete.

| Phase | Scope | Stories |
|---|---|---|
| 1. Foundation | Toggle, settings, permissions, migration, store, audit, availability check | — |
| 2. Trust | Fetching, extraction limits, account keys, strict verifier, internal list, trusted hosts | US3 |
| 3. Catalog | Submission, review, diff, approval, rejection | US1 |
| 4. Install and revoke | Hub source, reconciler, activation, rollback, ownership, revocation | US2, US8 |
| 5. Updates | Update selection, pinning, major-version prompts | US5 |
| 6. Templates | Settings and secrets, data-source creation | US4 |
| 7. Fleet | Hub and member modes, stack registry, opt-in, rollout status | US6 |
| 8. Public plugins | Listing, submission, unified list | US7 |
| 9. Release readiness | Air-gapped mode, telemetry, private-ID leak checks, documentation, scale test | — |

Phases 1–4 form the first usable release. Revocation moves ahead of its P2 priority because the spec forbids shipping automatic distribution without it.

## Test Strategy

| Level | Coverage |
|---|---|
| Unit | Verifier decision table; key states; address and redirect rules; archive limits with a crafted corpus; update selection; visibility by role |
| Concurrency (`testing/synctest`) | Competing curators, overlapping installs, slot expiry, retry and backoff |
| Integration (`TestIntegration*`) | Migration and store on all three databases; account isolation run against every store method |
| API | Each route against each role; service accounts refused; OSS build returns `404` |
| Loader | Real signed fixtures: valid, unsigned, altered, extra file, wrong key type, wrong address, revoked; repeated with development mode on and the ID on the unsigned allowlist |
| Failure injection | Stop after each activation step, restart, and confirm that one complete version runs |
| Secrets | Unique marker values in every secret; search all responses, logs, metrics and audit rows for them |
| Air-gapped | Transport that fails the test on any unconfigured host |
| Frontend | RTL for review, install confirmation, permissions and hostile text; Playwright for submit → approve → install |
| Regression | Existing `pkg/plugins` and `pluginsintegration` suites pass unchanged |

SC-001, SC-004 and SC-008 are product measures. They need adoption data or usability sessions and cannot be proven by these tests.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New SQL migration (11 tables) | Keys and revocations must be readable when plugins load, before the API server starts; approval needs atomic updates and uniqueness | Unified storage is unavailable at that point; `kv_store` has neither guarantee ([R2](./research.md#r2-storage)) |
| Second install path beside `PluginInstaller` | The Hub must verify before placing files, restore the old version and never fetch unapproved dependencies | Changing the existing installer would alter behaviour that FR-002 protects ([R3](./research.md#r3-where-hub-plugins-live-on-disk)) |
| New HTTP client | Every fetch needs host, address, redirect and size checks | `repo.Client` reads local paths, has no size limit and follows any redirect ([R7](./research.md#r7-fetching)) |
| Three instance modes | US6 needs several stacks, and the repository has no account-to-stack mapping | A single-stack version cannot meet FR-031, FR-032 or SC-011 ([R1](./research.md#r1-who-owns-the-account-catalog-and-how-stacks-are-reached)) |
| Audit table beside `auditing.Logger` | SC-010 needs a complete history that can be queried | The OSS logger discards events ([R18](./research.md#r18-audit)) |

## Open Items

Seven assumptions need confirmation and are listed in [research.md](./research.md#needs-confirmation). Two should be settled first: the **PRD's API routes** before the API is published, and **approval of the database migration** before phase 1 merges.
