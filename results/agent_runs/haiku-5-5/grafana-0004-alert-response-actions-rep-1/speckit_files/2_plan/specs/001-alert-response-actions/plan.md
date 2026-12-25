# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` (spec directory only; no git branch was created by the planning step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Alert Response Actions lets rule authors attach reusable actions (HTTP requests or Grafana operations) to Grafana-managed alert rules. Automatic actions run once per firing episode of an alert instance, manual actions run from the alert or from notification buttons, and risky actions wait for a quorum of approvals. Responders can acknowledge or silence an alert from Slack, Teams or email through signed links that need no Grafana login. Every run, with its request as sent and its response, is recorded and visible to anyone who can read the rule.

Technical approach (details in [research.md](./research.md)):

- **Backend** in the existing alerting domain: a new package `pkg/services/ngalert/responseactions/` owns the models, store, dispatcher, executor, approvals, link signing, rate cap and retention. The schedule loop hands state transitions to the dispatcher. A database unique index on `(org_id, dedupe_key)` makes the once-per-episode rule hold across replicas (R2).
- **Storage**: five new `ngalert_*` tables created by a migration in `pkg/services/sqlstore/migrations/ualert/` (see [data-model.md](./data-model.md)).
- **HTTP**: a `/api/alerting/response-actions` route group and extra fields on rule payloads (see [contracts/rest-api.md](./contracts/rest-api.md)). Chat-facing confirmation pages are server-rendered HTML at `/alerting/respond/{token}`, so the no-login path does not need the SPA ([contracts/response-links.md](./contracts/response-links.md)).
- **Notifications**: buttons and `responseLinks` added to Slack, Teams, email and webhook payloads, plus a `responseLink` template function ([contracts/notification-payload.md](./contracts/notification-payload.md)).
- **Frontend**: the action library, the rule editor's **Response actions** step, the rule **Runs** tab, the cross-rule **Runs** page and the instance **Run action** menu, in `public/app/features/alerting/unified/`.
- **Rollout**: behind the `alertingResponseActions` toggle, experimental in 13.3 and GA in 13.5. Frontend and backend ship as separate PRs.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend; TypeScript with React for the frontend. Node per `.nvmrc` (v26.13.0); `package.json` engines `>= 22 <27`.

**Primary Dependencies**: Backend: `pkg/services/ngalert` (schedule, state, store, notifier, api, metrics), `github.com/grafana/alerting` (notifier integrations and template helpers, pinned in `go.mod`), `pkg/services/sqlstore` migrations, `pkg/services/secrets` (secure-value encryption), `pkg/services/signingkeys` (link signing key), `pkg/services/accesscontrol` (permissions and fixed roles), `pkg/services/serviceaccounts` (**Alerting actions** identity), Wire DI. Frontend: React, Redux Toolkit with RTK Query (`alertingApi`), Emotion via `useStyles2`, `@grafana/ui`, `@grafana/alerting`, `@grafana/api-clients` where a generated client exists, MSW for tests.

**Storage**: SQL through `sqlstore` and migrations in `pkg/services/sqlstore/migrations/ualert/`. The integration matrix covers SQLite (default), MySQL and Postgres. No new storage system.

**Testing**: Go `testing` with `testing/synctest` for backoff, expiry, retention and rate-window timing (no sleeps), `TestIntegration*` for database-dependent rules (unique dedupe, conditional quorum update, attachment preservation, multi-replica dedupe) per `contribute/backend/style-guide.md`. Frontend Jest with React Testing Library and MSW per `public/app/features/alerting/unified/TESTING.md` and the `frontend-testing-strategy` skill. Playwright E2E for the Viewer and chat-only confirmation paths.

**Target Platform**: Linux Grafana server (`oss` build tag, with enterprise parity through the same packages) and the browser SPA. Notification consumers: Slack, Microsoft Teams, email and webhook receivers.

**Project Type**: Web application feature spanning a Go backend and a React frontend, delivered as two PRs (AGENTS.md: separate PRs for frontend and backend).

**Performance Goals**: Evaluation never waits on action execution; executions run asynchronously. Target HTTP timeout is 10 s by default and 60 s at most. Response body preview is 4 KiB. Chat-only silence completes in under 30 seconds and three taps (SC-002). Manual run from a notification completes in under 60 seconds including login (SC-003).

**Constraints**: GET on a response link never changes state (FR-023). Secure header values are never returned and never stored in plaintext in run records (FR-004, FR-031). Exactly one automatic run per firing episode across replicas (FR-036, SC-001). Action executions are capped at 60 per minute per organization by default (FR-047). Links remain valid while the rule exists (FR-025). Behind the `alertingResponseActions` toggle (FR-046). Run records retained for 30 days by default (FR-034). Only Grafana-managed rules (FR-042).

**Scale/Scope**: Per-organization action libraries; typically tens of actions per org. Up to three approvers per run (quorum 1–3). Run volume bounded by the rate cap. Two-hour approval window. Scope excludes data-source-managed rules, escalation, schedules, paging, shell actions and AI-suggested actions (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It has no ratified principles and no gates. The gates below are therefore taken from the repository's `AGENTS.md` principles and the directory-scoped rules that apply to this work. The gate status is re-checked after Phase 1 design.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Follow existing patterns in surrounding code (AGENTS.md Principles) | PASS | Reuses ngalert store, secrets, state, Alertmanager silence service, rule API and feature-toggle registry. No new storage system |
| Write tests for new functionality; synctest for time-based Go tests (AGENTS.md) | PASS | Test plan in research R10 and quickstart; synctest for backoff, expiry, retention and rate window |
| Keep changes focused; avoid over-engineering (AGENTS.md) | PASS with noted trade-offs | Scope limited to spec; App SDK migration and dedicated permission rework are deferred and recorded (Complexity Tracking) |
| Separate PRs for frontend and backend (AGENTS.md) | PASS | Two PRs planned; API contract in [contracts/rest-api.md](./contracts/rest-api.md) is the seam |
| Security: prevent XSS, SQL injection, command injection (AGENTS.md) | PASS | `html/template` for confirmation pages; parameterized SQL through sqlstore; no shell execution; templates rendered with escaping; HMAC verification in constant time |
| Security issues reported through the public page, not in the repo (AGENTS.md) | PASS | Not applicable to this change; no vulnerability is being disclosed here |
| Metrics reviewed against `contribute/backend/instrumentation.md` (AGENTS.md Code Review Rules) | PASS | Registration once in `pkg/services/ngalert/metrics/`; bounded labels only (research R11) |
| Comments only explain why (AGENTS.md Comments) | PASS | Code comments reserved for non-obvious rules (dedupe key, conditional update) |
| No links in code comments (AGENTS.md Comments) | PASS | Spec links stay in docs |
| Human review gate before `git push` (AGENTS.md Human Review Gates) | PASS | Planning step does not push; implementation stops for approval |
| Backwards compatibility for unified storage/search if touched (AGENTS.md Key Notes) | PASS (not touched) | `pkg/storage/unified/` is not changed; revisit if the rule resource in `apps/alerting/rules` needs storage changes (research R8) |
| Feature toggle for new surfaces (spec FR-046) | PASS | Toggle `alertingResponseActions` in `pkg/services/featuremgmt/registry.go` |

**Result**: No gate fails. Items marked open in research (App SDK vs HTTP routes, cross-repo `grafana/alerting` change, verification of `StartsAt` consistency across replicas, public route group for no-login pages) are tracked as tasks, not as violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions R1–R13
├── data-model.md                 # Phase 1 output: tables, state machine, retention
├── quickstart.md                 # Phase 1 output: end-to-end validation guide
├── contracts/                    # Phase 1 output
│   ├── rest-api.md               # /api/alerting/response-actions and rule attachments
│   ├── response-links.md         # Signed links and confirmation pages
│   └── notification-payload.md   # Chat/email buttons, webhook responseLinks, responseLink template function
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

Backend (Go). New code is marked **new**; existing files that change are marked **change**.

```text
pkg/services/featuremgmt/
└── registry.go                                  change: add alertingResponseActions toggle (+ generated files)

pkg/services/sqlstore/migrations/ualert/
├── ualert.go                                    change: register migrations
└── response_actions.go                          new: create five ngalert_* tables and indexes

pkg/services/ngalert/
├── responseactions/                             new domain package
│   ├── model.go                                 Action, Attachment, Run, Approval, states, failure reasons
│   ├── store.go                                 sqlstore queries; conditional state transitions
│   ├── service.go                               CRUD, attach/detach, delete guard, test, manual run
│   ├── dispatcher.go                            transitions in, dedupe insert, async execute
│   ├── executor.go                              HTTP executor (redirects, timeouts, 4 KiB capture, masking)
│   ├── grafana_ops.go                           silence, annotation, pause rule, Grafana API request
│   ├── approvals.go                             quorum, requester rule, expiry, reject
│   ├── links.go                                 token sign/verify (HKDF subkey, HMAC), payload types
│   ├── links_handler.go                         confirmation pages (html/template), POST confirm
│   ├── ratelimit.go                             org cap counted from runs table
│   ├── retention.go                             periodic delete past retention
│   ├── identity.go                              "Alerting actions" service account, idempotent create
│   └── *_test.go                                unit tests (synctest), store integration tests (TestIntegration*)
├── api/
│   ├── api_response_actions.go                  new: thin handlers for /api/alerting/response-actions
│   ├── api_response_actions_test.go             new
│   ├── api.go                                   change: register route group under toggle
│   └── tooling/definitions/                     change: OpenAPI definitions for new routes (make swagger-gen)
├── api/ (ruler)                                 change: responseActions field in rule create/update/read conversion
├── schedule/schedule.go                         change: pass transitions to dispatcher after state processing
├── schedule/                                    change: wire dispatcher in schedule options
├── state/template/funcs.go                      change: register responseLink template function (toggle-gated)
├── notifier/                                    change: add responseLinks and buttons to notification context
├── metrics/                                     change: register grafana_alerting_response_action_* and _link_* metrics
├── ngalert.go                                   change: construct responseactions services, route, retention and sweeps
└── store/rules/                                 change: attachment persistence alongside rule writes

apps/alerting/rules/pkg/apis/                    change: responseActions in rule resource conversion (toggle-gated)

pkg/api/ (route registration for /alerting/respond/{token})   change: public route group without session auth
                                                                for acknowledge and silence; login for run and approve
```

Frontend (TypeScript/React). Separate PR.

```text
public/app/features/alerting/unified/
├── api/responseActionsApi.ts                    new: RTK Query endpoints on alertingApi (see research R7 exception)
├── response-actions/                            new feature folder
│   ├── ActionLibraryPage.tsx                    list actions; read-only for Viewer (FR-007)
│   ├── ActionEditor.tsx                         HTTP and Grafana forms; secure headers; Test (FR-006)
│   ├── ActionTestPanel.tsx                      sample or real instance picker; response view
│   ├── RunsPage.tsx                             cross-rule runs (FR-032)
│   ├── RunDetail.tsx                            request as sent, response, approvals, Copy as curl (FR-033)
│   ├── RuleRunsTab.tsx                          rule's Runs tab (FR-032)
│   ├── RunActionMenu.tsx                        instance "Run action" menu (FR-011)
│   └── *.test.tsx                               Jest + RTL + MSW
├── rule-editor/
│   ├── ResponseActionsStep.tsx                  new step: pick action, inputs, mode, run-on-resolve (FR-008)
│   └── formDefaults.ts, formProcessing.ts       change: attachment fields preserved on update (FR-041)
├── rule-list/ or RuleViewer.tsx                 change: add Runs tab
├── navigation/                                  change: Response actions → Library and Runs entries (toggle-gated)
└── featureToggles.ts                            change: read alertingResponseActions
```

e2e:

```text
e2e/ or public/e2e/ (Playwright)                 new: Viewer read-only path; chat-only confirmation page
```

**Structure Decision**: Backend logic lives in a new sub-package of the existing `pkg/services/ngalert/` domain. HTTP handlers stay thin and in `api/`. Storage is in the existing `ualert` migrations and `ngalert` store. The frontend adds a feature folder under `public/app/features/alerting/unified/` and integrates into existing rule-editor, rule viewer and navigation code. No new top-level app or service is created. The App SDK question (library as a kind in `apps/alerting/notifications`) is open and is decided in research R7 after verification.

## Phases

### Phase 0: Research (complete in this plan)

Output: [research.md](./research.md). Resolved decisions:

- R1 backend package location; R2 once-per-episode dedupe via unique index on episode key; R3 async execution, retry only on network and 5xx, interrupted runs fail on restart; R4 secure values encrypted and masked at write time; R5 HMAC-signed links with HKDF subkey and server-rendered confirmation; R6 quorum via conditional update and unique approval key; R7 library storage and App SDK question (open, verify); R8 attachments on rules; R9 permissions, fixed roles and the Admin-role service identity; R10 test strategy; R11 metrics and logs; R12 toggle stages and cluster-wide rate cap; R13 Grafana API request via loopback call.

**Open items carried into tasks (must be verified first):**

1. App SDK can model the library as a kind with the needed operations (R7).
2. `StartsAt` is identical across replicas for the same firing episode (R2).
3. The public route group in `pkg/api/api.go` for no-login POSTs and the CSRF handling (R5).
4. Which `grafana/alerting` package builds webhook payloads and whether it accepts `responseLinks` (Findings, Notifications).
5. Whether the state history timeline is annotation-based, so acknowledgements and run events can be added as a kind (data-model, Acknowledgement).
6. The HTTP transport settings to match the webhook integration (R3).
7. The usage-stats collector file (R11).

### Phase 1: Design & Contracts (complete in this plan)

Outputs:

- [data-model.md](./data-model.md): five tables (`ngalert_response_action`, `ngalert_rule_response_action`, `ngalert_response_action_run`, `ngalert_response_action_approval`, plus the link-token payload), run state machine, approval outcome rules, retention.
- [contracts/rest-api.md](./contracts/rest-api.md): library CRUD, test, rule attachments, runs, manual run and approval, operator settings, error conventions.
- [contracts/response-links.md](./contracts/response-links.md): link format, operations, endpoints, outcome pages, security rules, lifetime.
- [contracts/notification-payload.md](./contracts/notification-payload.md): chat and email buttons, webhook `responseLinks` keys, `responseLink` template function and its errors.
- [quickstart.md](./quickstart.md): scenarios mapped to user stories and success criteria, plus automated check commands.

**Post-design Constitution Check**: re-evaluated against the table above. The design adds no violation. The only deliberate complexity is the Admin-role service identity, which is recorded in the spec and below.

### Phase 2: Tasks (not part of this step)

`/speckit-tasks` will turn this plan into `tasks.md`. Suggested order: verify open items 1–7; feature toggle and migrations; `responseactions` store and model; executor and masking; dispatcher and dedupe with schedule wiring; approvals and expiry; links and confirmation pages; notifications and template function; rule attachments; API routes and OpenAPI; metrics and logs; permissions and identity; retention and rate cap; frontend library and editor; runs pages and tab; frontend E2E; docs under `docs/`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate fails. The following deliberate complexities are recorded for review.

| Violation / Complexity | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Grafana actions run as a service account with the **Admin** role (spec FR-039, Assumptions) | Built-in operations (silence, annotation, pause rule) must work in every folder regardless of the author's access. The spec makes this a deliberate, recorded trade-off | Running as the triggering user depends on personal access and fails for chat-only silences. Narrowing the role now would change the PRD decision; the Access Control review can narrow it without rewriting the design (the operation list is already configurable) |
| "Grafana API request" operation calls Grafana through a loopback HTTP request with a service-account token (research R13) | Keeps the same permission checks as any API client and covers any Grafana change, as FR-005 requires | Invoking the router in-process has no supported entry point. A fixed allow-list would drop the spec requirement for any other Grafana change |
| Hand-written RTK Query slice for the new routes (research R7), if the App SDK check fails | `public/app/features/alerting/unified/AGENTS.md` prefers generated clients; no generated client covers these routes yet | An App SDK kind for runs, approvals, test and links would add code generation and new kinds for a preview feature. Decision deferred until verification (open item 1) |
| Cross-repo change in `github.com/grafana/alerting` for `responseLinks` and buttons (open item 4) | Notification payloads are produced by that module | Forking the payload logic into this repo would duplicate the integration code |
| Rate cap counted from the runs table (research R12) | A cluster-wide cap with no in-memory state across replicas | An in-memory per-replica limiter would multiply the effective cap by the replica count |
