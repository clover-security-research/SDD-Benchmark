# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Teams define actions once in an org library, attach them to Grafana-managed alert rules, and run them automatically or on demand, with optional approval and a full record. Chat and email messages get buttons to acknowledge, silence or run.

The backend is a new package inside `ngalert`. All guarantees across replicas come from the Grafana database: firing episodes, runs, approvals and the run cap change only through conditional updates and unique indexes, with no leader or extra infrastructure. HTTP actions use a new client that checks the address actually connected to. Links are single signed tokens carried in the URL fragment.

Two points deserve attention before work starts:

1. **Buttons in Slack, Teams and webhook messages need a change in `github.com/grafana/alerting`**, which builds those messages. Everything else can be finished first ([R13](./research.md#r13-buttons-in-notifications-need-a-change-in-another-repository)).
2. **Some decisions need confirmation**, among them metric names from a PRD section not in this repository, and no support for forward proxies ([list](./research.md#confirmations-wanted)).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`); TypeScript and React on the Node version in `.nvmrc`

**Primary Dependencies**: Existing only. Backend: `ngalert`, `grafana/alerting` (version update), `secrets.Service`, `accesscontrol`, `authn`, `serviceaccounts`, `golang.org/x/time/rate`. Frontend: `@grafana/ui`, `@grafana/alerting`, `@grafana/api-clients` (RTK Query), `react-hook-form`

**Storage**: Grafana database (SQLite, MySQL, PostgreSQL) through `sqlstore`: 8 new tables and 3 new columns. See [data-model.md](./data-model.md)

**Testing**: Go unit tests with `testing/synctest`; `TestIntegration*` on all three databases for concurrency; Jest, React Testing Library and MSW; Playwright

**Target Platform**: Grafana server on Linux, macOS and Windows, single instance and HA; OSS and Enterprise

**Project Type**: Web application, Go backend and React frontend in one repository

**Performance Goals**: 95% of automatic runs start within 10 seconds of firing (SC-002). Evaluation and notification times within 5% of today with all destinations hanging (SC-008)

**Constraints**: One execution per episode and transition across replicas. No new infrastructure. Clients that do not know about attachments keep working. No secret in any output. Backend and frontend in separate pull requests

**Scale/Scope**: 60 runs per org per minute by default; bursts of thousands of alert instances; up to 20 attachments per rule; 69 functional requirements in 8 stories

There are no open `NEEDS CLARIFICATION` items. Decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from the repository's own binding rules, in `AGENTS.md` and `public/app/features/alerting/unified/AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass. Attachments copy `notification_settings`; API, migrations, roles and settings use the existing mechanisms |
| Keep changes focused, avoid over-engineering | Pass | Pass, with the items under [Complexity Tracking](#complexity-tracking) |
| Test new functionality; `synctest` instead of sleeps | Pass | Pass. See [Testing](#testing) |
| Separate frontend and backend pull requests | Pass | Pass. See [Delivery order](#delivery-order) |
| Security: XSS, SQL and command injection | Pass | Pass. Contextual escaping, parameterised SQL, inert text, shell-safe curl |
| Metrics follow `instrumentation.md` | Pass | Pass. Full names, fixed label values, `promauto.With(reg)` |
| Generated API clients, RTK Query, OpenFeature flags | Pass | Pass |
| No new dependencies without approval | Pass | Pass. None added; one existing module is updated |
| New feature flag naming | Deviation | Justified. The specification fixes the name ([R20](./research.md#r20-feature-toggle-settings-and-versions)) |

**Result**: no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md                     # This file
├── research.md                 # Decisions R1 to R22
├── data-model.md               # Tables, validation, state transitions
├── quickstart.md               # How to validate the feature
├── contracts/
│   ├── http-api.md             # REST endpoints
│   ├── alerting-library.md     # Change in github.com/grafana/alerting
│   ├── configuration.md        # Settings, permissions, provisioning, metrics
│   └── ui.md                   # Routes, screens and behaviour
└── tasks.md                    # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── responseactions/                    # NEW
│   ├── service.go                      # Library: validation, FR-007, FR-034 and FR-040 checks
│   ├── observer.go                     # Transitions to episodes and runs; never blocks
│   ├── runs.go                         # Create, preview, authorize, cancel, read
│   ├── approvals.go
│   ├── executor.go                     # Claim, heartbeat, retries, recovery, cap
│   ├── maintenance.go                  # Expiry, interrupted runs, retention
│   ├── notify.go                       # Approver notifications, thread replies
│   ├── render/                         # Contextual template escaping
│   ├── httpaction/                     # Client, destination policy, redirects, redaction, curl
│   ├── grafanaaction/                  # Service account, built-in operations, API request
│   └── links/                          # Tokens, keys, provider, confirmation, page template
├── models/response_actions.go          # NEW; alert_rule.go gains ResponseActions
├── store/response_actions*.go          # NEW: actions, episodes, runs, events, keys
├── store/rules/                        # Column, converters, EqualSpec, find rules by action
├── accesscontrol/                      # Roles; run authorization
├── api/                                # Definitions, stubs, handlers, authorization, rule types, HCL
├── provisioning/, rules/legacy/        # Attachment validation; absent means unchanged
├── schedule/                           # Calls the observer; fingerprint unchanged
├── state/compat.go                     # Instance reference annotation
├── notifier/                           # Passes the link provider to the library
├── metrics/response_actions.go         # NEW
└── ngalert.go                          # Construction and Run

pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # NEW
pkg/services/secrets/migrator/migrator.go                         # Encrypted columns
pkg/services/authn/clients/, authnimpl/registration.go            # In-process client
pkg/services/accesscontrol/models.go, pkg/services/authz/rbac/mapper.go
pkg/services/provisioning/alerting/                               # responseActions files
pkg/services/featuremgmt/, pkg/setting/, conf/                    # Toggle and settings
pkg/services/navtree/navtreeimpl/
pkg/api/http_server.go                                            # Handler for in-process requests
pkg/registry/apps/alerting/rules/, apps/alerting/rules/kinds/     # responseActions on AlertRule
emails/templates/ng_alert_notification.*, public/emails/

public/app/features/alerting/
├── routes.tsx
└── unified/
    ├── response-actions/               # NEW: library, editor, runs, run page, confirm page
    ├── api/responseActionsApi.ts       # NEW: wraps the generated client
    ├── components/rule-editor/         # Response actions step, form values
    ├── components/rule-viewer/         # Runs tab, last run status
    ├── components/rules/               # Run action menu, timeline entries
    ├── components/settings/            # Response links switch
    ├── hooks/abilities/, utils/pageAccess.ts
    └── mocks/                          # MSW handlers and factories

e2e-playwright/alerting-suite/response-actions.spec.ts            # NEW
docs/sources/alerting/                                            # Guide, recipes, RBAC, settings
```

**Structure Decision**: Extend the existing alerting backend and frontend in place. The new backend package keeps rendering, sending, Grafana operations and links apart, so that each security boundary can be tested alone.

## Design

### Automatic run, from firing to result

1. After `ProcessEvalResults`, the scheduler passes the returned transitions and the tick to `Observe()`, which only updates memory.
2. A worker renders the requests, then opens or closes the episode by conditional update. If it wins, it inserts the runs in the same transaction, as `approved`, `pending_approval`, or `failed` if rendering failed.
3. An executor claims the run, takes a slot from the run cap, and checks that the feature is on, the rule exists and the destination is unchanged.
4. It sends the request, retries if allowed, redacts, and stores the outcome.
5. It writes the metrics and the log line, and posts the thread reply if there is one.

Manual, link and test runs join at step 2 with their own `dedup_key`. There is no separate way to send anything, which is how FR-008 and FR-027 are guaranteed.

### Where each risk is controlled

| Risk | Control | Details |
|---|---|---|
| Double execution | Episode, run and claim are each a conditional update | [R4](./research.md#r4-what-an-episode-is-and-running-once-per-episode), [R6](./research.md#r6-executing-exactly-once-retries-and-crashes) |
| One person approving twice, or two final approvals | Row lock plus unique key in one transaction | [R7](./research.md#r7-approvals-under-concurrency) |
| Approved request differs from the one sent | Sealed copy and destination hash | [R8](./research.md#r8-fixing-the-reviewed-request) |
| Injection through labels | Escaping by position, checked at save | [R9](./research.md#r9-templates-and-untrusted-values) |
| SSRF and leaked tokens | Check at connect time and on every redirect | [R10](./research.md#r10-sending-http-safely) |
| Forged or leaked links | One signed token, in the fragment, dedicated keys | [R11](./research.md#r11-response-links-format-and-key), [R12](./research.md#r12-confirmation-page) |
| Editors gaining admin rights | Least-privilege account and permission allow-list | [R17](./research.md#r17-grafana-actions-and-their-identity) |
| Slower alerting | Separate queue and pool | [R5](./research.md#r5-keeping-evaluation-and-notifications-unaffected) |

### Rule attachments on every surface

FR-019 is easy to break by missing one path. Each needs the field, the shared validator, "absent means unchanged", and a test:

- ruler API: group update, export, versions and restore from trash
- provisioning API: single rule, group, and YAML, JSON and HCL export
- file provisioning
- `rules.alerting.grafana.app` `v0alpha1` and `v1beta1`, legacy storage and version conversion
- Prometheus conversion and the external ruler sync, which must keep existing attachments
- cloud migration snapshots, where actions are not migrated: attachments are left out and this is reported
- rule form, duplicate, modify-export and version comparison in the frontend

The validator is called wherever rules are validated before storage, and gets the action library as a dependency.

### Requirements coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-011 Library | `responseactions/service.go`, `render/`, `httpaction/` |
| FR-012 to FR-016 Sending | `httpaction/`, `executor.go` |
| FR-017 to FR-026 Attaching and triggering | Rule surfaces, `observer.go`, `runs.go`, `executor.go` |
| FR-027 to FR-035 Approvals | `approvals.go`, `notify.go` |
| FR-036 to FR-041 Grafana actions | `grafanaaction/` |
| FR-042 to FR-055 Buttons and links | `links/`, `grafana/alerting`, email templates |
| FR-056 to FR-062 History | `runs.go`, `maintenance.go`, UI |
| FR-063 to FR-069 Permissions and operations | `accesscontrol/`, settings, toggle, metrics, usage statistics, docs |

## Testing

| Level | What must be proven |
|---|---|
| Unit, Go | Every row of the escaping table, with fuzz tests that hostile values never change URL, header or JSON structure. Destination policy, including mapped addresses, DNS changes between lookups and redirects. Redaction of all encodings and across the 4 KiB limit. Any change to a token is refused. Scheduler fingerprint ignores attachments. `synctest` for expiry, heartbeat, retries and coalescing |
| Integration, 3 databases | 1,000 episodes with 3 competing observers give 1,000 runs. 1,000 trials of simultaneous approvals give one execution each. Late and restarted replicas. Pause, edit and delete. Run cap. Key creation race. Link confirmed twice at once. Migrations |
| API | Each endpoint as Viewer, Editor, Admin, approver, service account, anonymous, and user from another org. Every rule surface with the field absent, empty and set |
| Secret leakage | One marked secret goes through all flows, including an echoing destination. It must not appear in any response, export, log at debug level, or database column that is not encrypted (SC-006) |
| Frontend | Editor validation, disabled reasons, run page states, inert text, permissions |
| End to end | Create, test, attach, fire, inspect; silence from a link without a session; approve with two users |
| Load | Scenario 9 in [quickstart.md](./quickstart.md) |

## Delivery order

Everything is behind the toggle, so each step can be merged on its own. B: backend, F: frontend, L: `grafana/alerting`.

| Step | Content | Stories |
|---|---|---|
| B1 | Toggle, settings, permissions, migrations, models | Foundation |
| B2 | Rendering, HTTP client, redaction | 1 |
| B3 | Library API, attachments on all rule surfaces | 1 |
| B4 | Observer, executor, maintenance, run API, metrics | 1, 2 |
| F1 | Library, editor, test, rule editor step, run pages, timeline | 1, 2 |
| L1 | Link provider in `grafana/alerting`; start at the same time as B1 | 3, 7 |
| B5 | Link keys, tokens, confirmation page and endpoints, org switch | 3 |
| B6 | Update the library, provider, email buttons, thread replies | 3, 7 |
| F2 | Settings switch, link events on the timeline, template editor | 3, 7 |
| B7, F3 | Manual runs, then approvals | 4, 5 |
| B8, F4 | Grafana actions | 6 |
| B9 | File provisioning, export, usage statistics | 8 |
| D1 | Documentation and recipes | All |

**Gate for enabling the toggle in any shared environment**: B7 is merged. Until then the API must refuse to save actions that require approval, so that the setting is never accepted without being enforced.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Episode table next to existing alert state | Replicas must agree on what one incident is (FR-020) | `FiredAt` differs between replicas and changes on *Recovering* → *Alerting* |
| Own HTTP client | Response, methods, timeouts and connect-time checks (FR-002, FR-013) | The webhook sender supports none of them |
| Template escaping by position | Labels are untrusted (FR-004) | `text/template` does not escape; `html/template` produces invalid JSON |
| Dedicated link keys | Links must outlive monthly keys (FR-047) | Existing signing keys expire after 33 days |
| Server-rendered confirmation page | Token must not reach third-party scripts (FR-055) | The app loads plugins and analytics |
| In-process request dispatch | Normal authorization without a stored token (FR-041) | Loopback HTTP depends on listener setup and needs credentials |
| Change in a second repository | Messages are built there (FR-042) | No extension point exists here ([R13](./research.md#r13-buttons-in-notifications-need-a-change-in-another-repository)) |
| Legacy-style toggle name | Fixed by the specification (FR-065) | A dotted name would differ from the published one |
