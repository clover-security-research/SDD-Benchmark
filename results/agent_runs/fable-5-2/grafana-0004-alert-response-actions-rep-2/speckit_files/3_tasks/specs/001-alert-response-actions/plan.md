# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams define reusable actions (HTTP requests or Grafana operations) in an organisation library, attach them to Grafana-managed alert rules, and run them automatically when an instance starts firing or manually with one click, optionally behind an approval quorum, with a record of every run. Notifications gain Acknowledge and Silence buttons that work without login through signed, time-bounded links.

Technical approach: a new backend package `pkg/services/ngalert/actions/` inside unified alerting, backed by new SQL tables and exposed through the existing alerting REST API pattern. Attachments are a new JSON field on the alert rule. The rule evaluation routine hands state transitions to a trigger that claims each firing episode with a conditional database write and enqueues runs in the same transaction; replicas execute queued runs through compare-and-set claims, which gives exactly-once behaviour with only the shared database. Requests are rendered with a "skeleton then fill" renderer that keeps alert values as data, and sent through an HTTP client that enforces destination rules on the address actually connected to. Approvals use a unique decision per person and a single conditional state change. Response links are HMAC-signed payloads under a per-organisation random key. The frontend adds library, run, rule-editor and settings UI under the alerting feature area. Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (per `go.mod`) for the backend; TypeScript with React for the frontend, Node 26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Backend — Grafana unified alerting (`pkg/services/ngalert`), `github.com/grafana/alerting` (notification integrations and templates), Grafana access control, `secrets.Service`, xorm-based `sqlstore` with `migrator`, Go `text/template`, `net/http`, `crypto/hmac`, `golang.org/x/time/rate`. Frontend — `@grafana/ui`, `@grafana/data`, `@grafana/runtime`, RTK Query, react-hook-form (rule editor), Emotion

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) — seven new tables and one new JSON column on `alert_rule` and `alert_rule_version`; see [data-model.md](./data-model.md). No new infrastructure

**Testing**: Go `testing` with `testify`, `testing/synctest` for time-dependent logic (retries, expiry, heartbeats), `TestIntegration*` tests for store behaviour across the database matrix; Jest + React Testing Library + MSW for the frontend (per the `frontend-testing-strategy` skill and `public/app/features/alerting/unified/TESTING.md`); Playwright for a small end-to-end path

**Target Platform**: Grafana server on Linux/macOS/Windows, single node or highly available with several replicas sharing one database; modern browsers for the UI; the link confirmation page works without scripts

**Project Type**: Web application — Go backend and React frontend in one monorepo, shipped as separate changes

**Performance Goals**: No measurable cost for rules without attachments (no database access in the evaluation path). For rules with attachments, database writes only on firing/resolve transitions, not on every evaluation. 10,000 firing episodes on three replicas produce exactly 10,000 executions (SC-002). Run list pages answer from indexed queries

**Constraints**: Exactly-once automatic runs and approvals under concurrency on any replica (FR-018, FR-025, FR-026); secure values never leave the server (FR-005, SC-006); destination checks applied at connection time (FR-010); action timeout ≤ 60 s; response body kept ≤ 4 KiB; unauthenticated surface limited to two routes that only acknowledge or silence; behaviour identical to the previous release when the toggle is off (SC-011); every permission enforced on the server (FR-050)

**Scale/Scope**: Default cap of 60 executions per organisation per minute; 30 days of run records; up to 10 attachments per rule. Roughly 16 REST routes, 2 public routes, 6 permissions, 1 feature toggle, 1 configuration section, 5 frontend views plus rule-editor step, rule-viewer tab and instance menu; a companion change in `github.com/grafana/alerting`; documentation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The repository's `AGENTS.md` (and the alerting squad's `public/app/features/alerting/unified/AGENTS.md`) is the binding guidance and is used as the gate list instead.

| Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|
| Follow existing patterns in surrounding code | PASS | PASS — alerting API definition/generation pattern, `ualert` migrations, JSON rule column like `notification_settings`, fixed roles in `ngalert/accesscontrol`, RTK Query slice on `alertingApi` |
| Tests for new functionality; `testing/synctest` over sleeps; frontend testing skill | PASS | PASS — test approach fixed in Technical Context and [quickstart.md](./quickstart.md) |
| Keep changes focused, avoid over-engineering | PASS | PASS with justification — see Complexity Tracking |
| Separate changes for frontend and backend | PASS | PASS — delivery order in [research.md](./research.md) R17 |
| Security: prevent XSS, SQL injection, command injection | PASS | PASS — parameterised queries only; confirmation page uses `html/template` with a no-script content security policy; value-safe rendering (R5); destination rules (R6); no command execution anywhere |
| Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS — fixed-value labels only ([contracts/permissions-and-config.md](./contracts/permissions-and-config.md)) |
| Comments only where they explain why; no links in comments | PASS | PASS — implementation rule, nothing in the design conflicts |
| Feature toggles and generated code via the repository commands | PASS | PASS — `make gen-feature-toggles`, `make gen-go`, `make gen-cue`/`make gen-apps`, `make swagger-gen`, `make i18n-extract` |
| No `git push` without human approval | PASS | PASS — this step creates only documents under `specs/` |

No unjustified violations. No unresolved clarification.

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
│   └── permissions-and-config.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/ngalert/
├── actions/                              # NEW — the feature's backend
│   ├── models.go                         # Action, Attachment helpers, Run, Decision, settings, errors
│   ├── service.go                        # library CRUD, validation, secure-value handling
│   ├── trigger.go                        # state transitions → episode claim → runs
│   ├── dispatcher.go                     # queued-run claiming, heartbeat, retries, stale-run sweep
│   ├── executor.go                       # one execution path for all triggers; masking; run record
│   ├── approvals.go                      # request snapshot, approve/reject/cancel/expire
│   ├── ratelimit.go                      # per-organisation minute window
│   ├── retention.go                      # hourly clean-up
│   ├── identity.go                       # per-run actions identity
│   ├── render/                           # skeleton-then-fill template rendering
│   ├── httpclient/                       # dialer control, redirect policy, destination rules
│   ├── grafanaops/                       # create silence, add annotation, pause rule, API request
│   ├── links/                            # token signing/verification, confirm handlers, page template
│   └── store/                            # SQL access for all new tables
├── models/alert_rule.go                  # + ResponseActions field, reserved annotation
├── store/rules/                          # + response_actions column mapping, lookup by action, deltas
├── schedule/alert_rule.go                # + trigger call after ProcessEvalResults (only if attachments)
├── state/compat.go                       # + __responseLinks__ annotation
├── sender/                               # strip the annotation for external Alertmanagers
├── notifier/alertmanager.go              # + link-signing callback for the template function
├── api/
│   ├── tooling/definitions/response_actions.go   # NEW — API types and route declarations
│   ├── tooling/definitions/{cortex-ruler,provisioning_alert_rules}.go  # + attachments
│   ├── generated_base_api_response_actions.go    # NEW — generated
│   ├── api_response_actions.go           # NEW — handlers
│   ├── authorization.go                  # + route evaluators
│   ├── api.go                            # + registration
│   └── hcl/                              # + attachments in export
├── accesscontrol/roles.go                # + fixed roles
├── metrics/response_actions.go           # NEW
└── ngalert.go                            # wiring, background loops, usage stats

pkg/services/accesscontrol/models.go                 # + permission constants
pkg/services/accesscontrol/ossaccesscontrol/folder.go # + run permission in folder levels
pkg/services/authn/clients/                          # + context-identity client (API-request operation)
pkg/services/featuremgmt/registry.go                 # + alertingResponseActions
pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # NEW
pkg/services/sqlstore/migrations/migrations.go       # + registration
pkg/services/provisioning/alerting/rules_types.go    # + attachments in file provisioning
pkg/services/navtree/navtreeimpl/navtree.go          # + Actions entry
pkg/setting/setting_unified_alerting.go              # + [unified_alerting.response_actions]
pkg/api/api.go                                       # + public /alerting/respond/* routes and SPA routes
pkg/registry/apps/alerting/rules/conversion.go       # + attachments
apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue   # + responseActions
conf/defaults.ini, conf/sample.ini                   # + settings

public/app/features/alerting/
├── routes.tsx                                       # + /alerting/actions, /alerting/actions/runs, …
└── unified/
    ├── api/responseActionsApi.ts                    # NEW — RTK Query slice
    ├── components/response-actions/                 # NEW — library list, action form, test panel,
    │                                                #       runs list, run detail, approval panel
    ├── components/rule-editor/ResponseActionsStep.tsx   # NEW
    ├── components/rule-viewer/tabs/Runs.tsx         # NEW
    ├── components/rules/…                           # + Run action menu on instances
    ├── components/settings/…                        # + response link settings
    ├── triage/instance-details/                     # + response events in the timeline
    ├── types/, utils/                               # + attachment types, form ↔ API conversion
    └── mocks/                                       # + MSW handlers

docs/sources/alerting/                               # user documentation (FR-054)

External: github.com/grafana/alerting                # buttons in Slack/Teams/email, webhook field,
                                                     # responseLink function hook — separate change
```

**Structure Decision**: Web application inside the existing monorepo. Backend code lives in a new `actions` package under `pkg/services/ngalert/` with small, existing-pattern edits to the rule model, scheduler, API, access control, settings and migrations. Frontend code lives under `public/app/features/alerting/unified/`. No new Go module, app or workspace is added.

## Design Overview

Each item points at the research entry that holds the reasoning.

1. **Gating** (R2): feature toggle plus operator switch. With either off, the trigger is not installed and routes are absent.
2. **Library and secure values** (R7): CRUD with optimistic versioning; secure headers encrypted like contact-point secrets, write-only, bound to the destination.
3. **Attachments** (R3): JSON field on the rule, validated on every write path, present in every read/export path.
4. **Automatic runs** (R4): episode ledger claim and run insertion in one transaction; database-backed queue; compare-and-set claim by any replica; stale runs fail rather than re-send.
5. **Rendering** (R5): values are escaped for the place they land in, and the rendered URL must keep the author's structure.
6. **Destinations** (R6): author allow-list for variable origins; operator deny/allow lists and built-in denials enforced in the dialer; bounded, checked redirects that drop secure headers across origins.
7. **Execution** (R8): one executor for all triggers; retries only for automatic runs on network/5xx; per-organisation cap in a shared counter; retention job.
8. **Manual runs** ([contracts/http-api.md](./contracts/http-api.md)): folder-scoped run permission; action must be attached in manual mode; instance must exist; only declared run-time inputs accepted. A run started from a notification's **Run** deep link is recorded with trigger `link`.
9. **Approvals** (R9): snapshot at request; unique decision per person; single conditional state change at quorum; reject, cancel, expire are final.
10. **Grafana actions** (R10): per-run synthetic identity with only the needed folder-scoped permissions; built-ins call services in-process; API-request operation is admin-authored, admin-granted, deny-listed and dispatched in-process.
11. **Response links** (R11, [contracts/response-links.md](./contracts/response-links.md)): fully signed payload, per-organisation key, expiry, confirm-on-POST page, idempotent, rate-limited; only acknowledge and silence carry a capability.
12. **Notification buttons** (R12): links travel in a reserved annotation; rendering and the `responseLink` function need the companion change in `github.com/grafana/alerting`.
13. **Permissions** (R13, [contracts/permissions-and-config.md](./contracts/permissions-and-config.md)).
14. **History and timeline** (R14); **observability** (R15); **frontend** (R16); **delivery order** (R17).

## Requirement Coverage

| Requirements | Where addressed |
|---|---|
| FR-001 – FR-008 library, templates, secure values, test | R5, R7; data-model *Action*; http-api *Actions* |
| FR-009 – FR-012 destinations | R6 |
| FR-013 – FR-015 Grafana actions | R10 |
| FR-016 – FR-020 attachments, exactly-once, retries, delete guard | R3, R4, R8; data-model *Attachment*, *Episode ledger* |
| FR-021 – FR-023 manual runs | R13; http-api *Runs* |
| FR-024 – FR-030 approvals | R9; data-model *Run*, *Approval decision* |
| FR-031 – FR-041 buttons and links | R11, R12; contracts/response-links |
| FR-042 – FR-047 run history | R7, R8, R14; data-model *Run* |
| FR-048 – FR-050 permissions | R13; contracts/permissions-and-config |
| FR-051 – FR-053 rollout, configuration, observability | R2, R8, R15; contracts/permissions-and-config |
| FR-054 documentation | R17 |

## Open Items Carried Forward

None blocks task generation. Each is marked **Confirm** in [research.md](./research.md).

1. **`github.com/grafana/alerting` extension points** (R5, R12): the module's source was not available locally, so the function-map entry point and the way to add buttons and a signing callback are unverified. Until the companion change lands, links exist in the annotation and webhook-style consumers but default Slack/Teams/email templates show no buttons.
2. **Access Control review** (R10, R11): deny-lists for the API-request operation, the context-carried identity client, and whether `labels`-scoped links should require a silence-related permission of the template author.
3. **Egress proxies** (R6): the actions HTTP client ignores environment proxy settings so that destination checks apply to the real target.
4. **Remote Alertmanager** (R12): custom `responseLink` calls cannot be signed when a remote Alertmanager renders templates; default buttons still work.
5. The spec's nine departures from the PRD still await confirmation by the PRD author; this plan implements the spec as written.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution principles exist to violate. The entries below justify complexity against the repository principle "keep changes focused — avoid over-engineering".

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Episode ledger table and database run queue | FR-018 / SC-002: zero duplicates and zero omissions across replicas without new infrastructure | De-duplicating on `FiredAt` fails when replicas disagree on the timestamp; in-memory or gossip coordination loses runs on restart and leaves no record |
| Skeleton-then-fill renderer instead of plain `text/template` output | FR-004 / FR-009: alert labels are attacker-influenced and must not change the URL, headers or body structure | Author-applied escaping functions are opt-in; one forgotten call sends credentials to a host chosen by a label value |
| Dedicated HTTP client with dialer-level checks | FR-010 / FR-011: restriction must apply to the address actually connected to, on every hop | Checking the host name before the request can be bypassed by DNS changes and redirects; no reusable guard exists in the repository |
| Per-organisation random link key in a settings table | FR-033: nobody but Grafana may produce a valid link | `security.secret_key` is at its published default on many installations |
| Run snapshot with an encrypted copy of secure values | FR-029: what executes is exactly what approvers saw | Re-reading the action at execution lets an edit after approval change what is sent |
| In-process dispatch with a context-carried identity for the API-request operation | FR-014 / FR-015: identity must not be usable for login or hold tokens | A service account or loopback token is a stored credential that can be reused outside actions |
