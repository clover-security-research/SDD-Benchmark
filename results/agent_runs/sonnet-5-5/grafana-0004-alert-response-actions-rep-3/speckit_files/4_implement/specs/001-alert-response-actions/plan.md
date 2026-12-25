# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Let teams define reusable actions (HTTP request or Grafana operation) in an org library, attach them to Grafana-managed alert rules (Automatic / Manual, optional run-on-resolve), gate risky ones behind a 1–3 person approval quorum, respond from chat via signed no-login Acknowledge/Silence links, and keep a masked, readable run history.

Technical approach (details in [research.md](./research.md)):

- **Backend**: new package `pkg/services/ngalert/responseactions/` wired into `ngalert.go`. It owns the stores, the executor, the approval state machine, link signing and a maintenance sweeper. The state manager emits episode transitions to it through a small interface, so there are no import cycles and no cost when the toggle is off.
- **Exactly-once across replicas** comes from database uniqueness and compare-and-swap updates, not from in-memory state, caches or leader election. The run's identity key is a unique index, approvals are unique per `(run, user)`, and every state change is a conditional `UPDATE ... WHERE state = ?` whose rows-affected count decides who executes.
- **Storage**: four new tables (`alert_response_action`, `alert_response_run`, `alert_response_approval`, `alert_response_ack`) and one new JSON column `response_actions` on `alert_rule` and `alert_rule_version`, so attachments travel with the rule definition through the rule, provisioning and export APIs.
- **Notifications**: signed links are computed when alerts are sent and carried to the notifier. Webhook payloads get `responseLinks`. Slack, Teams and email buttons and the template function depend on a change in the `grafana/alerting` module (see Risks).
- **Frontend**: new feature folder `public/app/features/alerting/unified/response-actions/` (RTK Query, library, editor, run pages, rule-editor step, public confirmation page).
- **Gating**: feature toggle `alertingResponseActions` (public preview) plus `[unified_alerting.response_actions]` settings.

## Technical Context

**Language/Version**: Go (version in `go.mod`), TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: existing in-repo components only: xorm/`sqlstore` migrations, `secrets.Service`, `httpclient.Provider`, `serviceaccounts`, RBAC (`accesscontrol`), ngalert state manager and silence service, `github.com/grafana/alerting` (templates, receivers), RTK Query, `@grafana/ui`. No new third-party dependency.

**Storage**: Grafana SQL database (SQLite, MySQL, Postgres) through `sqlstore` migrations in `pkg/services/sqlstore/migrations/ualert/`. Secure headers are encrypted with `secrets.Service`, as for receiver secrets in `notifier/crypto.go`.

**Testing**: Go `testing` with `testing/synctest` for time; `TestIntegration*` for DB-backed concurrency tests (SQL matrix); Jest + React Testing Library with MSW for the frontend; Playwright for one end-to-end path.

**Target Platform**: Grafana server, multi-replica HA, OSS build tag (default).

**Project Type**: Web application (Go backend + React frontend in the existing monorepo). Backend and frontend ship as separate PRs (AGENTS.md).

**Performance Goals**: orgs not using the feature change by less than 5% in evaluation and notification time (SC-009). With the toggle off or no attachments, the hot path costs one nil/flag check. Dispatch runs off the evaluation goroutine.

**Constraints**: no new infrastructure (cache, queue, worker, leader election). Every replica evaluates. Secrets never appear in API output, run records, logs or metric labels. Metric labels are bounded (type, trigger, state, decision, operation). Public endpoints are unauthenticated and rate-limited.

**Scale/Scope**: per-org cap 60 runs/min by default; alert storms are capped and visible; retention 30 days by default. About 40 backend files and about 30 frontend files.

No NEEDS CLARIFICATION items remain; each was resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles or gates, so there is nothing to violate. In its place the plan follows the binding rules in `AGENTS.md`:

| Rule (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (Wire DI, services with interfaces, logic in `pkg/services/<domain>`, `sqlstore`) | Pass |
| Tests for new functionality; `synctest` over sleeps; frontend testing skill | Pass (see quickstart) |
| Keep changes focused; separate frontend and backend PRs | Pass: phased delivery below |
| Security: no XSS/SQLi/command injection | Pass: SSRF guard, masked secrets, escaped templates, signed links |
| Metrics follow `contribute/backend/instrumentation.md` | Pass: bounded labels, registered in ngalert metrics |
| Feature toggles via `make gen-feature-toggles` | Pass |
| Backend test classification (`TestIntegration*` for DB matrix) | Pass |
| No `git push` without human approval | N/A to planning |

**Post-design re-check**: still passes. No complexity violations (see Complexity Tracking).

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
│   ├── response-links.md
│   └── notification-payloads.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/featuremgmt/registry.go            # toggle alertingResponseActions (+ generated files)
pkg/setting/settings_unified_alerting.go        # [unified_alerting.response_actions] settings
conf/defaults.ini, conf/sample.ini              # new settings

pkg/services/sqlstore/migrations/ualert/
├── response_actions_mig.go                     # 4 tables + alert_rule(_version).response_actions
└── tables.go                                   # register migration

pkg/services/ngalert/models/
├── alert_rule.go                               # AlertRule.ResponseActions []ResponseActionAttachment, validation, diff
└── response_actions.go                         # Action, Run, Approval, Ack, Attachment types and states

pkg/services/ngalert/responseactions/
├── service.go                                  # lifecycle, wiring, toggle gate
├── store.go, store_sql.go                      # actions/runs/approvals/acks, CAS transitions
├── dispatcher.go                               # episode transitions -> runs (insert-unique)
├── executor.go                                 # state machine: approved -> running -> final, retries, cap
├── httpexec.go, ssrf.go, mask.go, curl.go      # rendering, outbound, redirects, masking
├── grafanaops.go, identity.go                  # silence/annotation/pause/API request; service identity
├── approvals.go                                # quorum, reject, expiry
├── links.go, respond.go                        # HMAC links, confirm flow, ack, silence scopes/caps
├── sweeper.go                                  # expiry, interrupted runs, retention (all replicas, CAS)
├── metrics.go, stats.go
└── *_test.go (+ *_integration_test.go)

pkg/services/ngalert/accesscontrol/             # actions, fixed roles
pkg/services/ngalert/api/                       # api_response_actions.go, api_response_respond.go, authz, swagger defs
pkg/services/ngalert/api/tooling/definitions/   # request/response types, rule payload extension
pkg/services/ngalert/provisioning/              # export + provisioning of attachments
pkg/services/ngalert/state/                     # emit episode transitions to the dispatcher hook
pkg/services/ngalert/schedule/, sender/         # attach signed links at send time
pkg/services/ngalert/notifier/templates*.go     # responseLink template func, preview data
pkg/api/api.go                                  # anonymous /alerting/respond routes + rate limit

public/app/features/alerting/unified/response-actions/
├── api/responseActionsApi.ts
├── components/ (ActionForm, InputsEditor, HeadersEditor, TestPanel, RunDetail, CurlButton, ApprovalBar, RunActionMenu)
├── rule-editor/ResponseActionsStep.tsx
├── pages/ (ActionsList, ActionEditor, Runs, RunPage, Respond)
├── hooks/, utils/, __mocks__/, *.test.tsx
public/app/features/alerting/unified/rule-editor/  # step + form types
public/app/features/alerting/unified/rule-viewer/  # Runs tab, timeline entries
public/app/routes/routes.tsx                       # incl. chromeless anonymous /alerting/respond
docs/sources/alerting/...                          # Response actions section + 5 recipes
```

**Structure Decision**: extend the existing ngalert Go services and alerting frontend feature folder. No new module, binary or service is added. The new package is small-interface and Wire-injected, like the existing `silence_svc` and `provisioning` services.

## Delivery Phasing

1. **Backend core** (PR 1): toggle, settings, migration, models, stores, dispatcher/executor, HTTP execution safety, run API, metrics. Delivers US1 and US3 on the API.
2. **Approvals + Grafana actions + identity** (PR 2): US4, US5.
3. **Links, respond endpoints, template function, notifier changes** (PR 3, plus the `grafana/alerting` dependency bump): US2, US6, US7.
4. **Frontend** (PR 4+): library, editor and Test, rule step, runs, respond page.
5. **Docs and provisioning docs** (PR last).

## Risks

- **Notifier buttons live in `github.com/grafana/alerting`.** Slack, Teams and email layouts are upstream. Mitigation: Grafana passes opaque signed links per alert, and the upstream change renders them. The Grafana-side work is gated until that version is vendored. Webhook `responseLinks` and the template function can ship first.
- **Episode identity across replicas.** Uses the firing `StartsAt` of the instance. This relies on evaluation timestamps being tick-aligned and on persisted state. Mitigated by the unique index plus the sweeper reconciling near-duplicates, and a 1,000-episode simulation test (SC-001).
- **Per-org cap across replicas** is enforced from a DB count and is approximate within one minute, which is acceptable for a protective limit.

## Complexity Tracking

No constitution violations to justify.
