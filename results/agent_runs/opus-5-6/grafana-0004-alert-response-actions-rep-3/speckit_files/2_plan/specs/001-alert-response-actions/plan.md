# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Teams define reusable actions, attach them to Grafana-managed alert rules, and run them automatically, on demand or after approval. Responders can acknowledge and silence from chat through signed links. Every run is recorded.

The feature is a new package inside `ngalert`. It uses only the Grafana database, with no new infrastructure:

- **Observe**: the scheduler hands state transitions to an in-memory observer, so evaluation never waits.
- **Decide once**: a transaction on an *episode* row decides whether a transition is new and inserts the runs. A unique index backs this up when several replicas act together.
- **Execute**: every replica claims runs from the run table, within a shared per-org limit. A claimed run is never executed twice.
- **Send safely**: values are escaped for their exact position, destinations are checked at connect time, and secure values are redacted before storage.
- **Respond**: Grafana signs links; `github.com/grafana/alerting` renders them as buttons.

Reasons and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript and React as pinned in `package.json`

**Primary Dependencies**: Existing only: Wire, xorm and the SQL migrator, `grafana/alerting`, `secrets.Service`, `ServerLockService`, service accounts, `authn`; `@grafana/ui`, RTK Query, react-hook-form. A new version of `github.com/grafana/alerting` is required for buttons.

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL): 12 new tables, one new column on `alert_rule`, `alert_rule_version` and `ngalert_configuration`

**Testing**: `go test` with `testing/synctest`; `TestIntegration*` on all three databases for locking; Jest, React Testing Library and MSW; Playwright

**Target Platform**: Grafana server (Linux, macOS, Windows), single or multiple replicas; modern browsers including mobile

**Project Type**: Web application in the existing monorepo (Go backend, React frontend) plus one upstream Go library

**Performance Goals**: 95% of automatic runs start within 5 s (SC-002); evaluation and notification times within 5% of baseline with 1,000 alerts and a target that never answers (SC-008)

**Constraints**: Exactly one run per episode across replicas; no leader election; at most 4 KiB of response stored; link URLs under 3,000 characters; frontend and backend deployable in either order

**Scale/Scope**: Up to 60 executions per org per minute by default; 10,000 episodes without duplicates (SC-001); 6 new pages, 1 rule editor step, 1 rule tab

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The gates below come from `AGENTS.md`, as the spec directs.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass: ngalert tooling API, rule store, fixed roles, provisioning; deviations listed under Complexity Tracking |
| Keep changes focused | Pass | Pass: no new infrastructure or framework; delivered in independent slices |
| Business logic outside API handlers | Pass | Pass: handlers call `responseactions` services |
| Separate frontend and backend PRs | Pass | Pass: see [Delivery](#delivery) |
| Security: XSS, SQL and command injection | Pass | Pass: contextual rendering, inert text output, parameterized SQL, quoted curl |
| Tests for new functionality, `synctest` over sleeps | Pass | Pass: see [Test strategy](#test-strategy) |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass: low-cardinality labels, registered through `metrics.NGAlert` |
| Generated code regenerated, not edited | Pass | Pass: `make gen-go`, `gen-feature-toggles`, `gen-apps`, `swagger-gen`, `i18n-extract` |
| Unified storage compatibility | Pass | Not affected |

**Result**: pass, with justified deviations.

## Design

### Components

| Component | Responsibility | Requirements |
|---|---|---|
| `library` | Action CRUD, validation, secrets, provenance | FR-001–011, FR-036, FR-065 |
| `attachments` | Shared validation for every rule write route | FR-022, FR-023 |
| `observer` | Non-blocking intake from the scheduler, retry until applied | FR-024, FR-025 |
| `episodes` | Episode decisions and run creation | FR-024 |
| `render` | Contextual templating, fixed request | FR-003, FR-004, FR-008, FR-035 |
| `egress` | HTTP client, destination rules, redirects, redaction, curl | FR-012–016, FR-055, FR-059 |
| `dispatcher` | Claim, limit, retry, lease, expiry | FR-015, FR-026, FR-027, FR-037 |
| `approvals` | Decisions, quorum, requests to approvers | FR-032–039 |
| `grafanaops` | Built-in operations, service account, in-process API requests | FR-017–021 |
| `links` | Keys, signing, confirmation, acknowledgements, threads | FR-040–053 |
| `runs` | Queries, visibility, timeline, retention | FR-054–060 |

### Flow of an automatic run

1. `alertRule.evaluate` passes transitions to `observer`, which returns immediately.
2. `episodes` applies each observation in a transaction. For a new episode it renders each automatic attachment and inserts runs as `approved` or `pending_approval`.
3. A `dispatcher` on any replica claims the run, takes a slot from the org limit and checks that the run may still execute.
4. `egress` or `grafanaops` executes it. Each attempt is recorded before sending and completed after redaction.
5. The result is stored only if the replica still holds the claim.

### Points where a mistake would be serious

Reviewers should look at these first; each has a dedicated test.

- Attachments must stay out of the scheduler's rule fingerprint, or editing one restarts alerts and re-runs actions.
- Test notifications and previews must never sign real links, because they accept arbitrary labels.
- `__alertInstanceId__` must overwrite any annotation of that name defined in a rule.
- Keep-alive must stay off in `egress`, or Go may re-send requests on its own.
- The in-process identity must use an unexported context key and the reduced permission set.
- Rule write routes must tell an absent field from an empty list.

### Compatibility and rollout

- **Toggle or setting off**: no observing, dispatching, buttons or links; routes return `404`; stored data is kept. Pending runs are cancelled or expire and never execute.
- **Backend first**: links would lead to a missing page, so the toggle must only be enabled once both sides are deployed. **Frontend first**: the UI is hidden unless the backend reports the feature in frontend settings.
- **Rolling upgrade**: older replicas ignore the new column on update and do not observe episodes. Newer replicas do.
- **Remote Alertmanager**: actions and approvals work; buttons do not. See the [support table](./contracts/notifications.md#support-in-preview).

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── rule-attachments.md
│   ├── notifications.md
│   └── configuration.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── responseactions/                    # new
│   ├── service.go                      # construction, Run, enablement
│   ├── library.go  attachments.go  runs.go  retention.go
│   ├── observer.go  episodes.go  dispatcher.go  approvals.go
│   ├── models/  store/                 # types, SQL
│   ├── render/  egress/  grafanaops/  links/
├── ngalert.go                          # wiring
├── api/                                # handlers, authorization.go, compat/, hcl/, validation/
│   └── tooling/definitions/            # response_actions.go, rule and admin config fields
├── accesscontrol/roles.go
├── metrics/response_actions.go
├── models/                             # AlertRule.ResponseActions, AdminConfiguration
├── notifier/                           # issuer wiring, sample links, NotifyReceiver
├── provisioning/alert_rules.go
├── schedule/                           # observer hook, instance ID annotation
└── store/rules/                        # column, versions, derived table

pkg/services/sqlstore/migrations/ualert/response_actions_mig.go
pkg/services/provisioning/alerting/     # response action files
pkg/services/accesscontrol/models.go
pkg/services/authn/clients/             # in-process client
pkg/services/featuremgmt/registry.go
pkg/services/navtree/navtreeimpl/navtree.go
pkg/services/org/orgimpl/store.go
pkg/setting/setting_unified_alerting.go
pkg/api/                                # /alert-response route, in-process handler
pkg/registry/apps/alerting/rules/alertrule/
apps/alerting/rules/kinds/              # v0alpha1 and v1beta1
pkg/tests/api/alerting/                 # API and multi-replica tests
conf/defaults.ini  conf/sample.ini
emails/templates/  public/emails/       # ng_alert_notification

public/app/
├── routes/routes.tsx                   # /alert-response
└── features/alerting/
    ├── routes.tsx
    └── unified/
        ├── components/response-actions/        # new: library, editor, runs, run page, approvals
        ├── components/response-link/           # new: public page
        ├── components/rule-editor/ResponseActionsStep.tsx
        ├── components/rule-viewer/tabs/Runs.tsx
        ├── components/rules/                   # Run action menu, timeline entries
        ├── triage/instance-details/
        ├── rule-editor/, types/, utils/rule-form.ts
        └── mocks/

packages/grafana-api-clients/           # regenerated
docs/sources/alerting/                  # guides, recipes, provisioning, RBAC
e2e-playwright/alerting-suite/response-actions.spec.ts
```

Outside this repository: `github.com/grafana/alerting` and the Terraform provider.

**Structure Decision**: The backend is one package under `ngalert` with subpackages where isolation helps review (`render`, `egress`, `links`, `grafanaops`). The frontend stays in `features/alerting/unified`. No new Go module or pnpm workspace is needed.

## Delivery

Each slice is usable and testable alone, behind the toggle. Backend and frontend are separate PRs.

| Slice | Content | Stories |
|---|---|---|
| 0. Foundation | Toggle, settings, permissions, migrations, action library, attachments on all rule routes | prerequisite |
| 1. Automatic HTTP actions | `render`, `egress`, `observer`, `episodes`, `dispatcher`, test, run history, visibility, retention | 1, 2 |
| 2. Response links | Library PR and version bump, keys, page, silences, acknowledgements, default buttons, org switch | 3 |
| 3. Manual runs | Run menu, **Run** links, instance checks | 5 |
| 4. Approvals | Decisions, pending list, contact point requests | 4 |
| 5. Grafana actions | Service account, built-in operations, API requests | 6 |
| 6. Templates and operations | `responseLink`, previews, thread replies, file provisioning, export, usage statistics, documentation | 7, 8 |

Order notes:

- The `grafana/alerting` PR can start immediately and is on the critical path only for slices 2, 4 (contact point requests) and 6.
- Until slice 4 is complete, the API refuses an approval quorum above 0. Otherwise a quorum could be stored but not enforced.
- Slice 0 creates all tables and columns, so later slices need no schema changes.

## Test strategy

- **Rendering**: table tests per position plus fuzzing: for any label value, the parsed structure of the URL, headers and JSON equals that of a harmless value.
- **Episodes**: one test per row of the decision table, then randomized replica orderings against a real database.
- **Concurrency** (PostgreSQL and MySQL): simultaneous observers, claims, approvals, link confirmations, and attach versus delete.
- **Multiple replicas**: extend `high_availability_test.go` to three servers and count requests at a recorder.
- **Egress**: rebinding resolver, redirects to blocked and foreign hosts, proxy, dropped connection after sending, slow body, secret split at 4 KiB.
- **Permissions**: route matrix for Viewer, Editor, Admin, other org, anonymous, service account and basic auth; the FR-021 list with an over-privileged account.
- **Links**: change each payload field; samples; key rollover at month end; expired; disabled.
- **Rule routes**: absent, empty and set field through every API and version; restore; export round trip; unchanged fingerprint.
- **Time**: leases, expiry, waiting and backoff use `testing/synctest` or an injected clock.
- **Frontend**: behavior tests with MSW following the `frontend-testing-strategy` skill, and one end-to-end path.
- **SC-008**: benchmark of the scheduler with and without actions.

## Risks

| Risk | Mitigation |
|---|---|
| Replicas disagree about an episode | Decision table with a one-interval tolerance; documented limit; single-node evaluation recommended |
| The library change is delayed | Slices 1, 3, 4 and 5 do not need buttons |
| An action reaches internal services | Connect-time checks, default blocks, documented allow-list; private ranges stay open by requirement |
| Any rule author can use an action's credentials | Accepted in the spec; host and path are fixed by the action's author; documented |
| Database load during alert storms | Batched observations, per-org limit, indexes for each dispatcher query |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate HTTP client | Destination checks on every hop, 60 s limit, response capture, no hidden re-sends | The alerting library client supports none of these |
| Separate link signing keys | Links must outlive the 33-day expiry of monthly keys | `signingkeys` would break links issued late in a month |
| Template rewriting instead of plain templates | FR-004 forbids relying on authors to escape | A helper function fails open when forgotten |
| Episode table besides the unique index | Replicas see transitions on different ticks | A unique key on the firing time allows duplicates |
| Rule field kept when absent in the Kubernetes-style API | FR-023 for older clients | Standard semantics would silently remove attachments |
| Legacy-style API instead of an App SDK app | Transactions across runs, decisions and rules; unauthenticated confirmation | See [research R1](./research.md#r1-where-the-feature-lives-and-which-api-style-it-uses) |

## Items for reviewers

The spec's eleven departures from the PRD still need confirmation. Planning adds five smaller points, listed under [Open confirmations](./research.md#open-confirmations). The most visible: the spec targets 13.3 for the preview, but this checkout is already 13.4.
