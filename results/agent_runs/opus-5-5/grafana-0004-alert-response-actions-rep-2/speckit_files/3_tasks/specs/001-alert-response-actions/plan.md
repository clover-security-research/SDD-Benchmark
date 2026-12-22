# Implementation Plan: Alert Response Actions ("Fix it from the alert")

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams define remediation **actions** once, in an org-wide library. An action is either an *HTTP request* with context-safe templates and encrypted secure headers, or a *Grafana* operation run by a least-privilege per-org service identity. Actions are attached to Grafana-managed alert rules in **Automatic** or **Manual** mode. Actions can run:

- automatically, exactly once per alert instance per firing episode, even across HA replicas;
- on demand from Grafana;
- from signed, expiring response links that are rendered as buttons in Slack, Teams and email, and as `responseLinks` in webhook payloads.

An optional 1–3-person approval step applies to frozen requests. Every run is recorded with secrets masked, and the record is readable by anyone who can read the rule.

**Technical approach**:

- **Where it lives**: a new `pkg/services/ngalert/responseactions` package inside ngalert, with SQL tables added through the `ualert` migrations.
- **Exactly-once execution**: SQL unique constraints and conditional state updates. There is no coordinator.
- **Triggering**: a hook after `state.Manager.ProcessEvalResults` in the scheduler.
- **Outbound HTTP**: the alerting module's webhook HTTP client, with a dial-time destination policy.
- **Response links**: HMAC tokens whose key is protected by the secrets service.
- **Notification buttons**: a small generic `ResponseLinkProvider` hook contributed upstream to `github.com/grafana/alerting`.
- **Rule attachments**: a new `response_actions` column on alert rules, carried through every rule format.
- **API**: a REST API declared in ngalert's Swagger tooling, which also produces the generated frontend client.
- **UI**: under `public/app/features/alerting/unified`.

All design decisions are recorded in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (per `go.mod`) for the backend. TypeScript (`@typescript/typescript6`) and React 19.2 for the frontend. Node 26.13 (per `.nvmrc`).

**Primary Dependencies**:

- **Backend, existing Grafana services**:
  - ngalert: scheduler, state manager, notifier/MultiOrgAlertmanager, silence service, rule store, accesscontrol helpers, Swagger tooling.
  - `github.com/grafana/alerting`: templates, HTTP client, receivers. This module gets an upstream change and a version bump.
  - `secrets.Service`, `serviceaccounts.ExtSvcAccountsService`, `authn.Service`, `annotations.Repository`, `featuremgmt`, `sqlstore/migrator`, Wire DI.
  - `golang.org/x/time/rate`.
- **Frontend**: `@grafana/ui`, `@grafana/runtime`, `@grafana/alerting`, `@grafana/api-clients` (generated legacy RTKQ client), react-hook-form, Emotion (`useStyles2`), `@grafana/i18n`, `@grafana/e2e-selectors`.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) through `sqlstore` and xorm.

- New tables: `alert_response_action`, `alert_response_run`, `alert_response_approval`, `alert_response_ack`, `alert_response_link_key`, `alert_response_link_ref`, `alert_response_link_use`, `alert_response_org_settings`, `alert_response_rate`, `alert_response_audit`.
- New column `response_actions` on `alert_rule` and `alert_rule_version`.
- Secure values are encrypted with the secrets service.
- Details are in [data-model.md](./data-model.md).

**Testing**:

- **Go**: `testing` with testify; `testing/synctest` for time-based behaviour (AGENTS.md); `TestIntegration*` tests for the SQL-matrix uniqueness guarantees; API tests in `pkg/tests/api/alerting`.
- **Frontend**: Jest, React Testing Library and MSW, following `public/app/features/alerting/unified/TESTING.md` and the `frontend-testing-strategy` skill.
- **E2E**: Playwright (`e2e-playwright/alerting-suite`).

**Target Platform**: Grafana server on Linux, macOS or Windows, single-instance or HA (shared DB). Grafana Cloud and self-managed OSS and Enterprise. Modern evergreen browsers.

**Project Type**: Web application. The Go backend service and the TypeScript/React SPA live in one monorepo, plus one upstream Go module change.

**Performance Goals**:

- Median time from transition detection to sending the request is under 5s (SC-003). Run creation is a single INSERT, followed by in-process worker dispatch.
- The scheduler hook adds less than 1ms per evaluation (non-blocking enqueue).
- Link confirm p95 is under 500ms.
- Approval execution returns within the action timeout (≤ 60s).

**Constraints**:

- Exactly once per instance per episode across any number of replicas, with no new infrastructure (FR-011).
- Secure values are never readable on any surface (FR-006, FR-039, SC-006).
- The destination policy is enforced on every hop (FR-014).
- Unauthenticated endpoints are rate limited and state changes require a POST (FR-031, FR-036).
- The feature is inert when the toggle is off (FR-044).
- Frontend and backend ship in separate PRs (AGENTS.md).

**Scale/Scope**:

- Up to 60 executions per org per minute by default.
- Thousands of rules per org.
- Run retention of 30 days. At the cap this is about 2.6M runs per org at worst, so indexes are designed for `(org, rule, created_at)` and retention deletes in batches.
- Roughly 6 new pages or sections and 1 rule-editor step in the UI.
- About 25 new REST endpoints.

All Technical Context items are resolved. There are no remaining NEEDS CLARIFICATION markers; see [research.md](./research.md) R1–R20.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified. Its placeholders cannot be evaluated, so the gates below come from the repository's binding guidance: `AGENTS.md`, `public/app/features/alerting/unified/AGENTS.md` and `contribute/backend/instrumentation.md`. This is recorded as an informed decision because nobody was available to ratify a constitution.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns in the surrounding code (AGENTS.md) | PASS | PASS | Migrations in `ualert`. Rule field copies the `notification_settings` pattern. Swagger-generated ngalert API. Fixed roles in `ngalert/accesscontrol/roles.go`. Settings in `setting_unified_alerting.go`. UI under `alerting/unified` with RTKQ, `useStyles2` and `Stack`/`Box`. |
| G2 | Write tests for new functionality; Go uses `testing/synctest` over sleeps; frontend uses the testing-strategy skill (AGENTS.md) | PASS | PASS | Test plan in research R20 and [quickstart.md](./quickstart.md). Time-based logic (backoff, expiry, rate windows, link expiry) uses synctest. |
| G3 | Keep changes focused; avoid over-engineering (AGENTS.md) | PASS (with justification) | PASS (with justification) | Scope is fixed by the spec. App Platform kinds, preset gallery, Teams `Action.Execute` and Slack interactivity are deferred. Complexity items are listed below. |
| G4 | Separate PRs for frontend and backend (AGENTS.md) | PASS | PASS | PR slicing below: upstream alerting module PR, then backend PRs, then frontend PRs, then docs. |
| G5 | Security: prevent XSS, SQL injection, command injection (AGENTS.md) | PASS | PASS | Parameterized xorm queries only. Context-safe templates (R5). SSRF policy (R6). Secrets masked everywhere (R7). Signed and expiring links (R10). POST-only state changes with confirmation (R12). Least-privilege identity with deny lists (R13). React escaping; no `dangerouslySetInnerHTML` for response bodies (rendered in a code viewer). No shell actions (out of scope). |
| G6 | Comments only explain *why*; no links in comments (AGENTS.md) | PASS | PASS | Applies at implementation time and is noted for reviewers. |
| G7 | Metrics follow `contribute/backend/instrumentation.md`: registration, no duplicates, bounded cardinality (AGENTS.md Code Review Rules) | PASS | PASS | Metrics in [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md): ngalert registerer, bounded labels, no org, rule or action labels. |
| G8 | Wire DI, feature-toggle and Swagger codegen are regenerated (AGENTS.md Key Notes) | PASS | PASS | `make gen-feature-toggles`, `make gen-go` (if constructor signatures reachable from Wire change), `make swagger-gen`, `make gen-apps` (AlertRule CUE), `pnpm generate-apis`, `make i18n-extract`. |
| G9 | Backend test classification: `TestIntegration*` only for SQL-matrix tests (AGENTS.md) | PASS | PASS | Uniqueness, concurrency and migration tests are `TestIntegration*`. Renderer, policy, signer and masking tests are plain unit tests. |
| G10 | Human review before `git push` (AGENTS.md Human Review Gates) | N/A for planning | N/A | No push is performed by this step. |
| G11 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | N/A | The design does not touch `pkg/storage/unified/` (research R2). |

**Result**: all gates pass. The justified complexity is recorded below. There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── response-actions-api.md
│   ├── response-links.md
│   ├── rule-attachments.md
│   ├── notification-payloads.md
│   └── configuration-and-permissions.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# ── Backend ──────────────────────────────────────────────────────────────────
pkg/services/featuremgmt/registry.go                       # + alertingResponseActions (then make gen-feature-toggles)
pkg/setting/setting_unified_alerting.go                    # + [unified_alerting.response_actions] parsing/validation
conf/defaults.ini, conf/sample.ini                         # + settings section

pkg/services/accesscontrol/models.go                       # + alert.actions:{read,write,approve}
pkg/services/ngalert/accesscontrol/
├── roles.go                                               # + fixed:alerting.actions:{reader,writer,approver}
└── response_actions.go                                    # respond / run-visibility / approver authorization

pkg/services/sqlstore/migrations/
├── migrations.go                                          # register ualert.AddResponseActionsMigrations
└── ualert/response_actions_mig.go                         # tables + alert_rule(.version).response_actions

pkg/services/ngalert/models/
├── response_actions.go                                    # Action, ActionSpec, Attachment, Run, Approval, Ack, enums
└── alert_rule.go                                          # + ResponseActions, Diff/Copy, HasResponseActions patch flag

pkg/services/ngalert/store/
├── response_actions.go                                    # action library CRUD (DBstore)
├── response_action_runs.go                                # runs, dedup insert, conditional transitions, retention
├── response_action_approvals.go                           # approvals, quorum transaction
├── response_action_links.go                               # link keys/refs/uses, org settings, rate window, audit
└── rules/compat.go                                        # (de)serialize response_actions column

pkg/services/ngalert/responseactions/                      # NEW domain package
├── service.go                                             # Service facade, lifecycle (Run(ctx) for workers/sweeper)
├── library.go, validation.go, secure.go                   # CRUD rules, FR-005 origin binding, encryption, masking
├── render.go                                              # context-safe templating (parse-tree escaping)
├── executor.go, executor_http.go, executor_grafana.go     # execution, retries, capture, 4 KiB truncation
├── destination_policy.go                                  # dialer Control + CheckRedirect (≤5 hops, secure header drop)
├── trigger.go                                             # scheduler hook: fire/resolve detection, dedup key
├── runs.go, approvals.go, ratelimit.go                    # lifecycle, quorum, cluster-wide cap
├── identity.go                                            # ext service account management, deny lists
├── sweeper.go                                             # interrupted runs, approval expiry, retention
├── curl.go                                                # Copy-as-curl with placeholders
├── audit.go
└── links/
    ├── signer.go, keys.go                                 # HMAC token v1, key rotation
    ├── provider.go                                        # alerting.ResponseLinkProvider implementation
    ├── confirm.go                                         # inspect/confirm, replay, silence/ack creation
    └── limiter.go                                         # per-org / per-client token buckets

pkg/services/ngalert/metrics/response_actions.go           # metrics (ngalert registerer)
pkg/services/ngalert/ngalert.go                            # construct + wire service, scheduler hook, MOA provider, API
pkg/services/ngalert/schedule/{schedule.go,alert_rule.go}  # ResponseActionTrigger in SchedulerCfg; call after ProcessEvalResults
pkg/services/ngalert/state/compat.go                       # add __response_actions__ private annotation to postable alerts
pkg/services/ngalert/notifier/{alertmanager.go,multiorg_alertmanager.go}  # pass ResponseLinkProvider into alerting opts
pkg/services/ngalert/api/
├── tooling/definitions/response_actions.go                # Swagger definitions (→ generated_base_api_response_actions.go)
├── tooling/definitions/{cortex-ruler.go,provisioning_alert_rules.go}  # + response_actions fields
├── api_response_actions.go, api_response_links.go         # handlers
├── authorization.go                                       # route → permission mapping
├── compat.go, api_ruler_export.go, hcl/                   # rule format conversions incl. HCL
└── api.go                                                 # register new routes
pkg/services/provisioning/alerting/rules_types.go          # file provisioning field
pkg/services/navtree/navtreeimpl/navtree.go                # nav items (toggle + permission gated)
pkg/api/api.go                                             # unauthenticated index route /alerting/respond
apps/alerting/rules/kinds/alertRule.cue                    # spec.responseActions (then make gen-apps)
pkg/registry/apps/alerting/rules/alertrule/                # k8s ↔ model conversion
emails/templates/ng_alert_notification.{mjml,txt}          # response buttons (+ regenerate public/emails)
pkg/tests/api/alerting/api_response_actions_test.go        # API permission/redaction/flow tests

# ── Upstream module (separate repository, then go.mod bump) ──────────────────
github.com/grafana/alerting
├── templates/ (ResponseLinkProvider, ExtendedAlert.ResponseLinks/Buttons, responseLink func)
├── notify/ (GrafanaAlertmanagerOpts.ResponseLinkProvider plumbing)
└── receivers/{webhook,slack,teams}/v1 (payload field / buttons)

# ── Frontend ─────────────────────────────────────────────────────────────────
packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts   # regenerated (pnpm generate-apis)
public/app/features/alerting/unified/
├── routes.tsx                                             # library, editor, runs, run details, /alerting/respond (allowAnonymous)
├── api/responseActionsApi.ts                              # enhanceEndpoints over generated client (tags/invalidation)
├── components/response-actions/
│   ├── ActionLibraryPage.tsx, ActionEditorPage.tsx
│   ├── HttpActionForm.tsx, GrafanaActionForm.tsx, SecureHeaderField.tsx, InputsEditor.tsx
│   ├── TestActionDrawer.tsx
│   ├── RunsPage.tsx, RunDetailsPage.tsx, RunStateBadge.tsx, CopyAsCurlButton.tsx, ApprovalPanel.tsx
│   ├── RunActionMenu.tsx                                  # used by instance rows & alert list
│   ├── ResponseLinkConfirmPage.tsx                        # public confirmation page
│   └── settings/ResponseActionsSettings.tsx               # org admin: links toggle, identity permissions
├── components/rule-editor/ResponseActionsStep.tsx         # + wiring in alert-rule-form
├── components/rule-viewer/tabs/Runs.tsx                   # + RuleViewer tab registration
├── components/rule-viewer/tabs/Instances.tsx              # Run action menu, timeline entries
├── types/responseActions.ts                               # form ↔ DTO mapping types
└── mocks/server/handlers/responseActions.ts               # MSW handlers for tests
public/locales/en-US/grafana.json                          # i18n (make i18n-extract)
e2e-playwright/alerting-suite/response-actions.spec.ts      # E2E

# ── Docs ─────────────────────────────────────────────────────────────────────
docs/sources/alerting/configure-notifications/response-actions/   # user docs (follow docs/AGENTS.md)
```

**Structure Decision**: Grafana's existing web-application layout is used. Backend code goes in `pkg/` under ngalert, with one new domain package (`pkg/services/ngalert/responseactions`). Frontend code goes in `public/app/features/alerting/unified/` with one new component domain (`components/response-actions`). There is no new top-level project or Go module. One small, generic extension is contributed to the external `github.com/grafana/alerting` module, because that is where every notifier's payload is built.

### Delivery slices (PRs) and order

Frontend and backend ship separately, per AGENTS.md. Everything is behind `alertingResponseActions`.

1. **Upstream `grafana/alerting`**: `ResponseLinkProvider` hook, `ExtendedAlert` fields, `responseLink` func, webhook, Slack and Teams buttons. Nil provider means no behaviour change.
2. **BE-1 Foundation**: toggle, settings, permissions and roles, migrations, models, store, the rule `response_actions` field through ruler, provisioning, export, HCL, file provisioning and the k8s kind (stored and inert).
3. **BE-2 Library and execution**: action CRUD API, validation, secure values, renderer, HTTP executor, destination policy, Test, run records, curl export, metrics, logging, audit.
4. **BE-3 Triggers and approvals**: scheduler hook, dedup, worker pool, rate cap, retries, sweeper, manual runs, approvals and quorum, approval notifications, retention.
5. **BE-4 Links and notifications**: `go.mod` bump, link keys and signer, provider, private annotation, inspect and confirm endpoints, rate limiting, org settings, unauthenticated index route, email template.
6. **BE-5 Grafana actions**: identity management, built-in operations, API request with deny lists, identity permissions API.
7. **FE-1**: library, editor, Test drawer, nav.
8. **FE-2**: rule-editor step, Runs tab, runs page, run details, Run action menu, approvals UI, timeline.
9. **FE-3**: public confirmation page and org settings.
10. **Docs**, plus the external Terraform provider follow-up.

## Post-Design Constitution Re-check

The Phase 1 artifacts ([data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)) were re-evaluated against G1–G11. They introduce no new violations:

- Every unique constraint that the exactly-once guarantees depend on is explicit in the data model (G5, spec deviation "storage-level uniqueness").
- Metrics have bounded labels (G7).
- All time-dependent behaviour has synctest-based verification in the quickstart (G2).
- Rule-format round-trips are covered by tests (G1, FR-010).

**Gate status: PASS.**

## Open follow-ups (outside this plan's scope, recorded for later phases)

- Terraform provider support: a `response_actions` block and a `grafana_alerting_response_action` resource, in an external repository.
- File provisioning of the action library itself, and an App Platform `Action` kind. Both are GA candidates (research R2).
- Preset gallery, Teams `Action.Execute` and Slack interactive callbacks (spec Assumptions).
- A faster path for approval notifications than the route `group_interval` (research R9 trade-off), to be evaluated with preview feedback.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Change to an external module (`github.com/grafana/alerting`) plus a version bump | Slack, Teams and webhook payloads are built inside that module. FR-028 requires default buttons with no contact-point changes | Template-only links cannot satisfy default buttons. Forking or re-implementing notifiers in Grafana would duplicate every integration |
| A new unauthenticated endpoint pair (`/api/alerting/response-links/inspect|confirm`) | FR-032 requires acknowledge and silence without a Grafana account | Requiring login contradicts US2 and SC-002. Mitigations: signed full-parameter tokens with expiry, POST-only confirmation, a duration cap, replay protection, rate limits and an org kill switch |
| Ten new SQL tables | Exactly-once, quorum, rate cap, replay protection and audit each need storage-level uniqueness or durable state (FR-011, FR-017, FR-023, FR-024, FR-046) | In-memory or per-replica state breaks under HA. Folding them into fewer generic tables would lose the unique constraints that provide the guarantees |
| Legacy REST API rather than an App Platform kind | Transactional guarantees and high-volume run records (research R2) | An App Platform kind is planned for GA. Doing it now adds a storage adapter and secure-value plumbing to an already large preview |
| In-process parse-tree escaping for templates | FR-004 context safety for label-controlled values | Escaping after rendering is impossible, and manual escaping by authors is unsafe by default |
