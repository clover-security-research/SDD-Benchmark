# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams define actions (an HTTP request or a Grafana operation) once in an org library, attach them to Grafana-managed alert rules, and run them automatically when an alert instance starts firing or on demand. Runs can require approval by a quorum, notifications carry Acknowledge, Silence and Run buttons, and every run is recorded.

Technical approach:

- A new package tree `pkg/services/ngalert/responseactions/` inside the alerting service, with SQL tables in the main database and a REST API under `/api/v1/response-actions`.
- Attachments are stored on the alert rule, so they travel with the rule through the editor, the APIs, provisioning and export.
- "Exactly once" for automatic runs and for execution at quorum is built on single-row conditional updates and unique indexes in the shared database. No new infrastructure is needed.
- Outgoing requests go through a dedicated HTTP client that checks the address actually connected to, and through templates that escape every inserted value for the place it lands in.
- Acknowledge and Silence links are signed, expiring tokens confirmed on a public page. Run, Approve and Reject links are plain links to authenticated pages.
- The UI is added to `public/app/features/alerting/unified/`.

The decisions behind each point are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, from `go.mod`); TypeScript with React (frontend), Node.js v26.13.0 (from `.nvmrc`)

**Primary Dependencies**: Backend — existing `ngalert` services (state manager, scheduler, rule store, silence service, multi-org Alertmanager), `github.com/grafana/alerting` (notifiers and templates), `prometheus/alertmanager` template functions, Grafana access control, secrets service, Wire. Frontend — `@grafana/ui`, `@grafana/runtime`, `@grafana/alerting`, RTK Query, Emotion, `react-hook-form` as used by the rule editor.

**Storage**: Main Grafana SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore`; migration in `pkg/services/sqlstore/migrations/ualert/`. Eight new tables and one new column on `alert_rule` and `alert_rule_version`; see [data-model.md](./data-model.md).

**Testing**: Go `testing` with `testing/synctest` for time-based behaviour; `TestIntegration*` against the database matrix; API tests in `pkg/tests/api/alerting/`; Go fuzz tests for escaping and link tokens. Frontend: Jest, React Testing Library and MSW per the `frontend-testing-strategy` skill; Playwright for the public confirmation page.

**Target Platform**: Grafana server on Linux, single node or several replicas behind a load balancer sharing one database; modern browsers.

**Project Type**: Web application in a monorepo (Go backend in `pkg/`, React frontend in `public/app/`).

**Performance Goals**: 1,000 firing episodes on three replicas give exactly 1,000 requests (SC-001). A run is visible on the timeline within 10 s of finishing (SC-008). Rule evaluation timing is not measurably changed (SC-011): the evaluation path only hands transitions to a queue.

**Constraints**: No new services or coordination infrastructure (FR-058). Secure values never leave the server (SC-005). Loopback and link-local destinations are always refused. Request timeout at most 60 s; 4 KiB of response body kept; 3 redirects; 2 retries. Backend and frontend ship in separate pull requests.

**Scale/Scope**: Default cap of 60 executions per org per minute; 30 days of run history; up to 10 attachments per rule. About 15 REST routes, 2 public routes, 8 tables, 4 permissions, 1 feature toggle, 6 new UI surfaces (library, action editor, rule editor step, runs page and detail, public confirmation page, settings switch) plus changes to the rule viewer, instance menu and silence list.

No item is left as NEEDS CLARIFICATION. Two findings could not be verified in this checkout and are listed under Risks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles and no gates. There is therefore nothing in it to violate. The repository's own rules in `AGENTS.md` are used as the gates instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Follow existing patterns in the surrounding code | Pass | Pass — new code sits in `ngalert`; the API uses the existing definitions and code generation; attachments follow the `notification_settings` column; secrets follow contact-point secure settings; roles sit beside the existing alerting roles |
| Tests for new functionality; `testing/synctest` over sleeps; frontend testing skill | Pass | Pass — see Testing above and [research R17](./research.md) |
| Keep changes focused; avoid over-engineering | Pass | Pass with justification — see Complexity Tracking |
| Separate pull requests for frontend and backend | Pass | Pass — see Delivery increments |
| Security: prevent XSS, SQL injection, command injection | Pass | Pass — parameterised queries only; response bodies and link descriptions rendered as text; Copy as curl quotes every argument; request-shape and destination rules in research R7 and R8 |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass — four collectors, fixed low-cardinality labels, registered once in `ngalert/metrics` |
| Comments explain why only; no links in code comments | Pass | Pass — carried into implementation |
| No `git push` without human approval | Pass | Pass — this step pushes nothing |
| Unified storage compatibility rules | Not applicable | Not applicable — no change under `pkg/storage/unified/` |

**Result**: no gate fails. The spec's own request for review of its departures from the PRD is still open and is listed in [research.md](./research.md) with six further points raised by this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── response-links.md
│   ├── rule-attachments.md
│   └── permissions-and-config.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── responseactions/                 # NEW
│   ├── models.go                    # Action, Attachment, Run, Decision, Ack, settings, errors
│   ├── service.go                   # library CRUD, validation, in-use check, test
│   ├── attachments.go               # attachment validator injected into the rule store
│   ├── trigger.go                   # episode detection from state transitions, reconciler
│   ├── runs.go                      # request, claim, retry, lease expiry, retention
│   ├── approvals.go                 # decision transaction, expiry sweeper, approver notification
│   ├── identity.go                  # the actions identity and its fixed permissions
│   ├── executor/
│   │   ├── template.go              # template set with per-field output escaping
│   │   ├── httpclient.go            # destination guard, redirects, limits
│   │   ├── http.go                  # HTTP action
│   │   ├── grafana.go               # create silence, add annotation, pause rule, API request
│   │   └── redact.go                # secure values in requests, responses and errors
│   ├── links/
│   │   ├── token.go                 # sign and verify
│   │   ├── linker.go                # default links and the responseLink function
│   │   └── confirm.go               # describe and confirm, idempotency, rate limit
│   └── store/                       # SQL access for all tables
├── api/
│   ├── api_response_actions.go      # NEW handlers
│   ├── api_response_links.go        # NEW public handlers
│   ├── authorization.go             # route permissions
│   └── tooling/definitions/response_actions.go   # NEW API models
├── accesscontrol/roles.go           # four actions, four fixed roles
├── metrics/response_actions.go      # NEW
├── models/alert_rule.go             # ResponseActions field
├── store/rules/                     # response_actions column, validator hook, in-use query
├── schedule/alert_rule.go           # hand transitions to the trigger
├── state/                           # helper to tell episode start and end from a transition
├── notifier/                        # give the linker to each org's Alertmanager
├── provisioning/                    # responseActions on provisioned rules
└── ngalert.go                       # wiring, background jobs

pkg/services/accesscontrol/models.go                 # action constants
pkg/services/featuremgmt/registry.go                 # alertingResponseActions
pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # NEW
pkg/services/provisioning/alerting/                  # file provisioning types
pkg/services/navtree/navtreeimpl/                    # navigation entries
pkg/services/authn/clients/                          # in-process client for the actions identity
pkg/setting/setting_unified_alerting.go              # [unified_alerting.response_actions]
pkg/api/api.go                                       # public page and public API routes
pkg/tests/api/alerting/api_response_actions_test.go  # NEW
conf/defaults.ini, conf/sample.ini
emails/templates/ng_alert_notification.mjml, .txt    # buttons in email
apps/alerting/rules/kinds/                           # responseActions on the alert rule kind

public/app/features/alerting/unified/
├── api/responseActionsApi.ts                        # NEW RTK Query slice
├── components/response-actions/                     # NEW: library, editor, test panel,
│                                                    #      runs list, run detail, approval, curl
├── components/rule-editor/ResponseActionsStep.tsx   # NEW
├── components/rule-viewer/tabs/Runs.tsx             # NEW
├── components/rule-viewer/tabs/Instances.tsx        # Run action menu, timeline entries
├── components/silences/                             # "via response link" badge and filter
├── components/settings/                             # org switch
├── components/receivers/                            # responseLink in the template editor help and preview
└── response-links/RespondPage.tsx                   # NEW public confirmation page
public/app/features/alerting/routes.tsx              # routes
public/locales/                                      # extracted strings

docs/sources/alerting/                               # feature docs, access model, recipes (FR-061)
```

Outside this repository: `github.com/grafana/alerting` (buttons in the Slack, Teams and webhook notifiers, template function injection) and the Terraform provider (resources). See Risks.

**Structure Decision**: The existing monorepo layout is kept. Backend logic goes in a new `responseactions` package tree under `pkg/services/ngalert/`, with handlers in `pkg/services/ngalert/api/`. The frontend goes in the alerting feature directory `public/app/features/alerting/unified/`. No new Go module, app or workspace package is created.

## Design overview

Details are in the linked documents; this section shows how the parts meet the requirements that are hardest to get right.

| Requirement | Mechanism | Detail |
|---|---|---|
| Once per firing episode on any number of replicas (FR-018, FR-019) | Episode register with conditional updates; unique `dedup_key` on runs; reconciler | research R3, R4 |
| One sender per run; bounded retries (FR-020) | Conditional claim to `running` with a lease; interrupted runs fail and are not sent again | research R5 |
| Execute once at quorum, never before (FR-026 to FR-034) | Lock the run row, insert the decision under a unique index, count, then move to `approved`; request, quorum and requester fixed at request time | research R6 |
| Alert data cannot reshape the request (FR-004) | Escaping appended to every template output, by field | research R7 |
| Destinations (FR-005 to FR-007) | Check at connect time; allowed hosts; guarded redirects | research R8 |
| Secure values never shown (FR-008, FR-009, FR-050, FR-053) | Encrypted at rest; redacted before the run is stored; response scanned | research R9 |
| Non-personal, limited identity (FR-011 to FR-013) | In-process identity with a fixed permission list; built-ins take their target from the run | research R10 |
| Tamper-proof, expiring links that do nothing when opened (FR-037 to FR-043) | Signed token in the URL fragment; describe then confirm; unique link use | research R11, contracts/response-links.md |
| Same attachment rules on every channel (FR-017) | Validator in the rule store | research R14, contracts/rule-attachments.md |
| Run visibility follows the rule's folder (FR-052) | Rule read permission checked per run against the current folder | research R13 |

## Delivery increments

Each increment is usable and testable on its own and stays behind the feature toggle. Backend and frontend parts are separate pull requests.

1. **Foundation** — feature toggle, settings, migration, permissions and roles, action library API, secrets handling, metrics skeleton.
2. **Story 1 (P1)** — templates and executor with destination rules, attachments on rules through every channel, episode trigger, automatic runs with retries and the cap, Test, run records; UI for the library, the editor, the rule editor step and the Runs tab.
3. **Story 2 (P1)** — link keys and tokens, public page and endpoints, acknowledgements, org switch, default buttons (needs the `grafana/alerting` change), silence badge.
4. **Story 3 (P2)** — manual runs, Run action menu, Run button on notifications.
5. **Story 4 (P2)** — approvals, approver notification, expiry, cancellation on change.
6. **Story 5 (P2)** — org-wide Runs page, run detail, Copy as curl, timeline entries, retention job.
7. **Story 6 (P3)** — Grafana actions and the actions identity.
8. **Story 7 (P3)** — `responseLink` in custom templates and in the preview.
9. **Documentation and operations** — user docs with the access model and recipes, usage statistics, thread follow-up for Slack bot tokens.

## Risks

| Risk | Effect | Handling |
|---|---|---|
| Buttons and `responseLink` need a change in `github.com/grafana/alerting`. The pinned version was not in the local module cache, so its extension points were **not verified**. | Increments 3, 4 and 8 depend on another repository's release | Start the companion change first; everything except notification rendering can be built and tested without it |
| In-process dispatch of *Grafana API request* with a context-carried identity was **not verified** against the HTTP middleware chain | Story 6 may need the fallback in research R10 | Prove it with a spike at the start of increment 7 |
| Private network destinations are allowed by default | Editors can reach internal services and read part of the answer | Operator setting exists; default awaits Access Control review |
| Remote Alertmanager mode renders notifications elsewhere | No buttons in that mode during the preview | Documented limit; runs, approvals and history are unaffected |
| The spec's departures from the PRD have not been reviewed | Defaults may change after the 2027-01-12 walkthrough | Defaults are settings or constants in one place |
| Editing a rule resets its state | Could re-run automatic actions | Episodes stay open across edits (research R3); covered by a dedicated test |

## Complexity Tracking

The constitution defines no gates, so there are no constitution violations. The items below are where the design is more involved than the simplest option, measured against the repository rule "avoid over-engineering".

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Episode register table plus a reconciler | FR-018 and SC-001 demand exactly one run per episode across replicas, with none missing | "Look for a run, then insert" can run twice when replicas evaluate together; the spec forbids that |
| Lease and poller for runs | A replica can stop between creating and sending a run | Executing only in the creating process would lose runs silently |
| Escaping step added to the template tree | FR-004 must hold even when values pass through template functions | Escaping the input data can be undone by a function |
| Own HTTP client with a connect-time check | FR-006 requires checking the address actually connected to | Checking the host name before the request does not cover DNS changes or redirects |
| Per-org link signing key | Links work without a login, so they must not be forgeable | The instance `secret_key` has a published default value |
