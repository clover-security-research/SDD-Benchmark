# Implementation Plan: Alert Response Actions

**Branch**: `001-alert-response-actions` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-alert-response-actions/spec.md`

## Summary

Teams define actions once per organization, attach them to Grafana-managed alert rules, and run them automatically or on request, with optional approval and a full record. People can also acknowledge or silence an alert from its notification without logging in.

**Approach**: a new package tree, `pkg/services/ngalert/actions`, inside Grafana's alerting service.

- The scheduler passes state transitions to a non-blocking observer, so evaluation never waits.
- Firing episodes and runs are database rows. Unique keys and conditional updates let any replica do the work, with only one executing each run. No leader or extra service is needed.
- Response links are signed with a key limited to one alert, so a remote Alertmanager can build them without holding Grafana's secret.
- Outbound requests use a dedicated client with address rules. Alert values are escaped for the position they appear in.

**Main dependency**: buttons in Slack, Teams and email, and links in webhooks, need a change in the separate `github.com/grafana/alerting` repository. Everything else can be built and merged without it. See [Risks](#risks-and-open-items).

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6 with React 19.2; Node 26.13

**Primary Dependencies**: Existing only. Backend: `github.com/grafana/alerting`, xorm through `db.DB`, Wire, Grafana App SDK with CUE, `secrets.Service`. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query generated clients, React Hook Form. No new third-party dependency.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL). Eight new tables and one new column on `alert_rule` and `alert_rule_version`. See [data-model.md](./data-model.md).

**Testing**: `go test` with `testing/synctest`; `TestIntegration*` on all three databases; API tests in `pkg/tests/api/alerting`; Jest with React Testing Library and MSW; Playwright in `e2e-playwright/alerting-suite`

**Target Platform**: Grafana server on its supported platforms, single instance or high availability; Grafana Cloud; modern browsers including mobile for the response page

**Project Type**: Web application: Go backend and React frontend in one monorepo

**Performance Goals**: 95% of automatic runs start within 10 seconds of firing (SC-002). A finished run is visible within 5 seconds (SC-009). No measurable change in evaluation or notification timing with 60 unresponsive targets (SC-010).

**Constraints**: At most one run per action, instance and episode across replicas. No new infrastructure or leader election. Off by default, and no behavior change when off. Secure values never leave the server except in the request itself.

**Scale/Scope**: 60 runs per minute per organization by default; 100 concurrent runs per replica; 10 attachments per rule; 30 days of history; 60 functional requirements, 7 user stories; about 5 new or substantially changed screens

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The gates below come from the repository's `AGENTS.md` files, as the spec's assumptions state.

| Gate | Before research | After design | Evidence |
|---|---|---|---|
| Follow existing patterns | Pass | Pass | Same storage, API tooling, provisioning and RBAC patterns as other alerting resources (R1, R13, R14) |
| Keep changes focused | Pass | Pass, with justification | See [Complexity Tracking](#complexity-tracking) |
| Tests for new functionality; `testing/synctest` instead of sleeps | Pass | Pass | [quickstart.md](./quickstart.md#automated-checks) |
| Separate backend and frontend PRs | Pass | Pass | [Delivery order](#delivery-order) |
| Prevent XSS, SQL injection and command injection | Pass | Pass | Contextual escaping (R11), parameterized queries, plain-text rendering, shell-safe curl |
| Metrics follow `instrumentation.md` | Pass | Pass | No organization, rule or action labels (R18) |
| Integration tests classified for the SQL matrix | Pass | Pass | `TestIntegration*` only where the database matters |
| Alerting frontend conventions | Pass | Pass | RTK Query clients, `useStyles2`, `t()`/`<Trans>`, ability hooks |
| Human approval before `git push` | Pass | Pass | Nothing is committed or pushed by this step |

No gate fails and no clarification is outstanding.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-response-actions/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R20
├── data-model.md
├── quickstart.md              # Validation scenarios
├── contracts/
│   ├── http-api.md
│   ├── response-links.md      # Annotation, link format, responseLink, page
│   ├── alerting-library.md    # Change needed in grafana/alerting
│   └── configuration.md       # Settings, permissions, provisioning, telemetry
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`. The rest are changed.

```text
pkg/services/ngalert/
├── ngalert.go                            # Construct and run the service
├── actions/                              # +
│   ├── service.go  library.go            # + Feature gate, action CRUD and validation
│   ├── settings.go  cleanup.go           # + Organization settings, retention
│   ├── observer/                         # + Queue, episodes, automatic runs
│   ├── runs/                             # + Create, approve, claim, lease, retry, poll
│   ├── render/                           # + Contextual escaping, preview
│   ├── outbound/                         # + HTTP client, address rules, masking
│   ├── builtin/                          # + Silence, annotation, pause, Grafana API
│   └── links/                            # + Keys, annotation, verify, confirm, Slack follow-up
│       └── testdata/vectors.json         # + Shared with grafana/alerting
├── accesscontrol/{actions.go +, roles.go, testdata/}
├── api/
│   ├── api_response_actions.go           # +
│   ├── api_response_links.go             # + Registered by hand; no login
│   ├── api.go  authorization.go  api_alertmanager.go
│   ├── compat/  validation/
│   └── tooling/definitions/{response_actions.go +, cortex-ruler.go, provisioning_alert_rules.go}
├── metrics/response_actions.go           # +
├── models/{response_actions.go +, alert_rule.go}
├── provisioning/  prom/                  # Keep attachments when the field is absent
├── schedule/{schedule.go, registry.go, alert_rule.go}
├── sender/  state/compat.go              # Add the annotation; strip it for external Alertmanagers
└── store/{response_actions*.go +, rules/}

pkg/services/sqlstore/migrations/ualert/response_actions_mig.go   # + Called from migrations.go
pkg/services/authn/clients/               # + Client for the in-process identity
pkg/services/provisioning/alerting/       # Actions, and attachments on rules
pkg/services/{cleanup,featuremgmt,navtree}/
pkg/services/accesscontrol/models.go
pkg/registry/apps/alerting/rules/alertrule/
apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue
pkg/setting/setting_unified_alerting.go
pkg/api/api.go                            # /alerting/respond without login
conf/{defaults.ini,sample.ini}
emails/templates/ng_alert_notification.{mjml,txt}, public/emails/   # With the library bump

public/app/
├── app.ts                                # Remove the link token before initEchoSrv()
├── types/{accessControl.ts,unified-alerting-dto.ts}
└── features/alerting/
    ├── routes.tsx
    └── unified/
        ├── response-actions/             # +
        │   ├── library/  editor/  runs/  approval/  settings/
        │   ├── respond/                  # + Public confirmation page
        │   └── curl.ts                   # + Shell-safe copy
        ├── api/  navigation/  hooks/     # Endpoints, tabs, abilities
        ├── components/rule-editor/       # Attachments section
        ├── components/rule-viewer/tabs/  # Runs tab, Run action
        ├── components/rules/state-history/   # Merge runs and responses into the timeline
        └── components/silences/          # Show the origin of link silences

packages/grafana-api-clients/             # Regenerated
pkg/tests/api/alerting/                   # + API, permission and multi-replica tests
e2e-playwright/alerting-suite/response-actions.spec.ts   # +
docs/sources/alerting/                    # Feature, permissions, links and five recipes
```

**Structure Decision**: Backend code stays inside `pkg/services/ngalert`, because it needs the scheduler, the rule store and shared transactions. Frontend code stays in the alerting feature folder. `actions` never imports `api` or `schedule`: the scheduler defines the observer interface and `ngalert.go` connects them, which avoids import and Wire cycles.

## Delivery order

Each item is one or more PRs, all behind the toggle. "BE" and "FE" are separate PRs.

| # | Content | Story | Depends on |
|---|---|---|---|
| 0 | **Library**: `grafana/alerting` change, started first because it has its own review and release | 2 | Link contract agreed |
| 1 | **BE** foundation: toggle, settings, migrations, permissions, models, metrics | all | |
| 2 | **BE** library, rendering, outbound client, masking, Test | 1 | 1 |
| 3 | **BE** attachments on every rule write path | 1, 7 | 1 |
| 4 | **BE** observer, episodes, execution, retention, run reads | 1, 5 | 2, 3 |
| 5 | **FE** library, editor, attachments, basic Runs tab | 1 | API of 2 to 4 deployed |
| 6 | **BE** link keys, annotation, stripping, confirm endpoints, silences, acknowledgements | 2 | 1, 3 |
| 7 | **FE** response page and timeline entries | 2 | 6 |
| 8 | **BE** module bump, email template, Slack follow-up | 2 | 0, 6 |
| 9 | **BE**, then **FE**: manual runs | 3 | 4, 5; links need 6 to 8 |
| 10 | **BE**, then **FE**: approvals | 4 | 4, 5 |
| 11 | **FE** run detail, organization-wide Runs page, copy as curl | 5 | 5 |
| 12 | **BE**, then **FE**: Grafana actions and identity | 6 | 4 |
| 13 | **BE** action provisioning, export, usage statistics; documentation | 7 | 2, 3 |

**Safety rules**
- Item 3 is complete only when *every* rule write path keeps attachments that a request omits. A missed path silently deletes automation, so one test covers all of them.
- Removal of `__alert_response_ref__` from API responses, history and external Alertmanagers (item 6) merges before or with the code that adds it.
- The check that a stored action requires approval is in the first version of item 2. Until item 10 merges, saving an action with approval required is refused, so approval can never be configured but unenforced.

## Requirement coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-009 library, HTTP, secrets | R10 to R12; [HTTP API](./contracts/http-api.md#library) |
| FR-010 to FR-013 Grafana actions | R9 |
| FR-014 to FR-020 attachments, triggering, manual runs | R2 to R4, R13 |
| FR-021 to FR-023 outbound requests | R10 |
| FR-024 to FR-030 approvals | R5 |
| FR-031 to FR-044 buttons and links | R6 to R8, R15, R16; [links](./contracts/response-links.md), [library](./contracts/alerting-library.md) |
| FR-045 to FR-050 history | R12, R17, R20 |
| FR-051 to FR-060 permissions and operations | R13 to R15, R18, R19; [configuration](./contracts/configuration.md) |

SC-003, SC-009 (usability part), SC-011 and SC-012 are measured with people after delivery. The others are covered in [quickstart.md](./quickstart.md).

## Risks and open items

| Risk | Effect | Handling |
|---|---|---|
| **The library change is late or not accepted** | Story 2 has no buttons; Stories 3 and 4 work from Grafana only | Start it first. Everything else is independent. |
| **Remote Alertmanager uses an older library** | Cloud notifications arrive without buttons | Agree the Mimir upgrade date with its owners before the 2027-04-07 Cloud rollout |
| **The checkout reports `13.4.0-pre`, but the spec targets preview in 13.3** | The preview may need a backport or a later release | Product owner to confirm the target version. The design does not depend on it. |
| Link keys are sent to the Alertmanager (R7) | Someone who can read one alert's annotation can build links for that alert | Limited to one alert and to the link's lifetime; stripped elsewhere. **Security review required.** |
| New internal identity (R9) | A mistake could grant excess access | Permanent denials checked twice. If `/apis/*` does not honor its limits, refuse those paths. **Access Control review required.** |
| HTTP proxy resolves names itself (R10) | Address rules can be bypassed through the proxy | Document that operators must restrict the proxy too |
| Source address headers can be forged (R15) | Per-source limit evaded | Signatures protect links; failed attempts never write to the database |
| Mail gateways may drop the URL fragment (R7) | Email buttons open an "incomplete link" page | Test with design partners early in preview |
| Scheduler ticks lag behind the clock (R3) | An attachment saved just before the alert fires could look newer than the episode, and its first run be missed | Test with a delayed ticker; compare against the tick of the first evaluation that includes the attachment if needed |
| Replicas disagree about a brief resolve (R3) | A second run for what one replica saw as a single episode | Rare and documented; `ha_single_node_evaluation` avoids it |

The spec's decisions D1 to D11 still need confirmation from the PRD owner. This plan implements them as written.

## Complexity Tracking

The constitution has no limits to violate. These items go against "keep changes focused" and are justified here.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Eight new tables | Episodes, runs, approvals, link responses, message references, settings, rate limits and actions differ in lifetime and uniqueness | Fewer tables would lose the unique keys that prevent duplicate runs, votes and silences |
| Episode table separate from alert state | Replicas report different firing times for the same episode | Deduplicating by firing time creates duplicate runs (R3) |
| Rewriting templates to escape values | FR-004 requires plain `{{ .Labels.host }}` to be safe | Asking authors to escape leaves injection as the default (R11) |
| In-process identity and authn client | FR-011 forbids an identity that can log in or hold tokens | A service account can be given a token by any admin (R9) |
| Three-level link keys | A remote Alertmanager must sign links | Sharing Grafana's secret, or storing every possible link, is worse (R7) |
| Change in another repository | Receivers and template functions live there | Overriding its globals or copying receivers does not work remotely (R6) |
