# Research: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical choice in the plan. Each entry gives the decision, the rationale, and the alternatives considered. Items marked **Open (verify)** were not confirmed against code during this step and must be checked as the first task of their area.

## Findings from the codebase

These facts were confirmed by reading the repository on 2026-12-24.

- Backend alerting lives in `pkg/services/ngalert/`. Its sub-packages include `api/` (HTTP handlers and generated base API), `notifier/` (Alertmanager, contact points, secure settings in `crypto.go`), `schedule/` (rule evaluation loop, `AlertsSender` interface), `state/` (state manager, `historian/`, template functions in `state/template/funcs.go`), `store/` (`database.go`, `rules/`, `alertmanager.go`), and `metrics/`.
- The webhook and other integrations come from the external module `github.com/grafana/alerting` (pinned in `go.mod`, owned by `@grafana/alerting-backend`). Changes to notification payloads may need a change in that module as well as in this repo. **Open (verify)**: which package builds the webhook payload and whether it accepts extra fields.
- Schema migrations live in `pkg/services/sqlstore/migrations/ualert/`, registered from `ualert.go`, with table definitions in `tables.go`.
- Feature toggles are declared in `pkg/services/featuremgmt/registry.go` with `Name`, `Stage`, `Owner: grafanaAlertingSquad`, `Expression`, and `Generate` flags. `make gen-feature-toggles` generates code from them. Alerting toggles already follow this pattern (for example `alerting.ruleQualityFix`).
- Alerting metrics follow `contribute/backend/instrumentation.md` (naming, registration, duplicate registration, label cardinality).
- App SDK apps live under `apps/alerting/` (`notifications`, `rules`, `alertenrichment`). Each has `kinds/` (CUE), `definitions/`, and a Makefile target `make gen-apps`.
- The frontend alerting code lives in `public/app/features/alerting/unified/`. RTK Query base is `api/alertingApi.ts`, with `alertRuleApi.ts` injecting endpoints. `public/app/features/alerting/unified/AGENTS.md` says to prefer generated `@grafana/api-clients` clients over hand-written RTK Query endpoints.
- Secrets use `pkg/services/secrets`. Signing keys use `pkg/services/signingkeys`. Access control lives in `pkg/services/accesscontrol/` (with `fixedrolesloader.go` and `roles.go`).
- `.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles or gates. The repository's `AGENTS.md` principles are used as the gate source instead (see the plan's Constitution Check).

## R1. Where the feature's backend logic lives

- **Decision**: New domain package `pkg/services/ngalert/responseactions/` holds the models, store, dispatcher, executor, approval logic, link signing and verification, rate limiter and retention job. HTTP handlers go in `pkg/services/ngalert/api/api_response_actions.go` and stay thin.
- **Rationale**: `AGENTS.md` says business logic belongs in `pkg/services/<domain>/`, not in API handlers. Keeping it inside `ngalert` keeps the alerting domain together and reuses the existing Alertmanager, rule store and state services.
- **Alternatives considered**: a new top-level service under `pkg/services/responseactions/` (rejected: it would need its own Wire wiring for every dependency that ngalert already has); a new app under `apps/` (rejected for backend logic, since the feature is tightly coupled to rule evaluation).

## R2. How automatic runs are triggered (once per firing episode, multi-replica safe)

- **Decision**: The schedule loop passes each state transition (`Normal→Alerting`, and `Alerting→Normal` when run-on-resolve is set) to the `responseactions` dispatcher after the state manager has processed the evaluation. The dispatcher computes a **dedupe key** `org_id | rule_uid | fingerprint | episode_start | attachment_uid`, where `episode_start` is the `StartsAt` of the Alerting state. It inserts a run row guarded by a unique index on `(org_id, dedupe_key)`. Only the replica whose insert succeeds executes the action. Duplicate inserts are ignored.
- **Rationale**: The database unique index is the only coordination point that survives replica restarts and works on SQLite, MySQL and Postgres. Using the episode start time (rather than an evaluation counter) makes re-evaluations within one firing episode a no-op, and a re-fire after resolve creates a new episode (FR-009, FR-010, FR-036, SC-001).
- **Alternatives considered**: in-memory dedupe per replica (rejected: fails the three-replica requirement); distributed lock (rejected: more moving parts and lock expiry problems; a unique insert is enough); dedupe on fingerprint alone (rejected: a fingerprint re-fire would be suppressed forever).
- **Open (verify)**: `StartsAt` is identical on all replicas. This depends on state being shared through the persisted state path (`alertingSaveStatePeriodic` and state persistence). An explicit multi-replica test (R10) must prove it.

## R3. Execution, retries and restarts

- **Decision**: Executions run asynchronously so rule evaluation is not blocked. Automatic runs retry twice with exponential backoff (1 s, then 4 s, with jitter) on network errors and 5xx responses only (FR-013). Other failures are final. The final state (`succeeded` or `failed`) and the attempt count are written to the run record. If a replica restarts while a run is `running`, a recovery sweep marks it `failed` with reason `interrupted`. Automatic runs are not re-executed after a restart.
- **Rationale**: Re-executing after a restart could call a non-idempotent target twice, which is the exact problem this feature exists to fix. Failing the run visibly is safer and auditable.
- **Alternatives considered**: resume the retry after restart (rejected: risks duplicate side effects); queue in an external broker (rejected: new infrastructure).
- **Open (verify)**: the outbound HTTP timeout and proxy behaviour must match the webhook contact point (spec Dependencies). Reuse the same HTTP transport configuration as the webhook integration if it is exposed by `grafana/alerting`, otherwise use `pkg/infra/httpclient` with the same settings.

## R4. Secure header storage and masking

- **Decision**: Secure header values are encrypted with the same secrets service used for contact-point secure settings (`pkg/services/ngalert/notifier/crypto.go` pattern), stored in an encrypted JSON column. API reads replace them with a `secure` marker (FR-004). Run records store the request headers with secure values replaced by the placeholder `<secure>` at record time, so plaintext never enters the run table (FR-031).
- **Rationale**: Masking at write time means no read path can leak the value by mistake, which is stronger than masking only in the API layer (SC-006).
- **Alternatives considered**: mask only at read time (rejected: plaintext stays in run rows and in backups); drop secure headers from run records (rejected: loses the "request as sent" audit value).
- **Consequence**: **Copy as curl** emits `<secure>` where a secure header was sent. This is the only documented deviation from "reproduces the request as sent" and must be called out in the UI help text and in `contracts/rest-api.md`.

## R5. Response links: signing, confirmation, and no-login access

- **Decision**: A link token is `base64url(payload) "." base64url(HMAC-SHA256(key, payload))`. The payload contains version, org ID, rule UID, fingerprint, operation, parameters (duration, scope, matchers, comment) and issue time. The HMAC key is a purpose-specific subkey derived with HKDF from the instance signing key (`pkg/services/signingkeys`), with the label `alerting.response-links.v1`. Verification uses constant-time comparison. Links are valid while the rule exists (FR-025), so the payload does not carry a rule version.
- **Confirmation flow**: `GET /alerting/respond/{token}` renders a server-side HTML confirmation page and changes no state (FR-023). `POST /alerting/respond/{token}` (with a CSRF-safe form token bound to the signed link) performs the operation. Acknowledge and silence routes are mounted without Grafana session auth. Run and approve routes require a normal Grafana login and redirect to login when unauthenticated (FR-022).
- **Rationale**: Server-rendered HTML lets a phone user with no Grafana account act without loading the SPA or needing a session. Using `html/template` for the page and escaping all values avoids XSS (`AGENTS.md` security rule). The signature binds operation and parameters, so a parameter tampered with in the URL fails verification (FR-024).
- **Alternatives considered**: a React confirmation page (rejected: requires a Grafana session or a bootstrapped public SPA route, which fails SC-002 for chat-only users); signed JWT (rejected: a custom compact token is simpler and has no library surface to misuse).
- **Open (verify)**: the exact public route group that bypasses auth in `pkg/api/api.go`, and how the existing CSRF and `X-Grafana-Org-Id` handling applies to unauthenticated POSTs.

## R6. Approvals

- **Decision**: An approval is a row in `ngalert_response_action_approval` with unique `(run_uid, approver_key)`. The approver key is the Grafana user UID, or the chat display name with its source (`slack`/`teams`) for chat-sourced decisions, which the spec allows as informational only. Quorum is met when `count(approve) >= quorum`. The state change `pending_approval → running` is a conditional `UPDATE ... WHERE state = 'pending_approval'`, so exactly one concurrent approver triggers execution. Expiry is two hours from request; expiry is checked on every approve call and by a periodic sweep that marks overdue pending runs `expired`.
- **Rule for the requester**: applies to manual runs only; the requester is the user who requested the run (FR-015). Automatic runs accept any approver with the approve permission (spec Assumptions).
- **Rejection**: any rejection ends the run as `rejected` and the target is never called (FR-019).
- **Alternatives considered**: a separate approval-workflow service (rejected: out of scope); allow approvals to be counted without the unique key (rejected: fails FR-018).

## R7. Action library storage and the App SDK question

- **Decision**: The action library (`ResponseAction` resource) is stored in SQL tables owned by `ngalert`. Its public API is served by HTTP routes under `/api/alerting/response-actions` (documented in `contracts/rest-api.md`). Runs, approvals, test and attachment routes use the same group.
- **Conflict flagged**: `public/app/features/alerting/unified/AGENTS.md` says new RTK Query endpoints should not be hand-written when a generated client exists. No generated client exists for these routes. **Open (verify)**: whether the App SDK in `apps/alerting/notifications` can model the library as a kind with the needed operations (create, update, delete, list, plus test and runs as subresources). If it can, the library should move there and use `make gen-apps`. If not, the frontend uses a small, reviewed RTK Query slice and this is recorded as an accepted exception.
- **Rationale**: Choosing the HTTP route group keeps the backend change self-contained and avoids a new App SDK kind for a feature still in preview. The open question is recorded rather than decided silently.
- **Alternatives considered**: App SDK kind now (preferred long term, if verification passes; more generation work); a new separate service (rejected).

## R8. Attachments on rules and provisioning

- **Decision**: Attachments are rows in `ngalert_rule_response_action` keyed by `(org_id, rule_uid, attachment_uid)`, referencing the action, holding mode (`automatic|manual`), run-on-resolve flag and input values (JSON). Rule create and update read attachments when the request includes them and preserve existing ones when the request omits the field (FR-041). Attachments are added to the rule conversion in the existing ruler API and to the Grafana rule resource in `apps/alerting/rules/pkg/apis/` (conversion.go).
- **Rule versioning**: attachments are not versioned in rule history in this release. The rule history API will not show attachment changes. Recorded as a limitation.
- **Open (verify)**: whether the rule resource conversion in `apps/alerting/rules` must change together with `pkg/storage/unified` compatibility rules. This plan does not change `pkg/storage/unified`. If the implementation does, the `pkg/storage/unified/AGENTS.md` rules apply.

## R9. Permissions and the service identity

- **Decision**: Five permission scopes map to the PRD matrix: read (Viewer), write (Editor), run (Editor), approve (Admin, grantable), and the implicit read of run details through folder read. Three fixed roles are added for custom role setups: `reader`, `writer` and `approver` (FR-037). Approve is granted to users and teams through role assignment, as other fixed roles are.
- **Service identity**: Grafana actions run as the org service account **Alerting actions** with the Admin role, created idempotently on first use under a unique `(org_id, name)` constraint (FR-039). The privilege is recorded as a risk in the spec's Assumptions and needs Access Control review before public preview. The plan implements the spec as written and makes the operation list configurable so the review can narrow it without a rewrite.
- **Alternatives considered**: run Grafana actions as the triggering user (rejected by the spec: depends on personal access); a narrow custom role (deferred to the Access Control review, as the spec allows).

## R10. Testing approach for the time- and concurrency-sensitive requirements

- **Decision**: Use `testing/synctest` for backoff timing, two-hour expiry, retention and rate-window behaviour (AGENTS.md: prefer synctest over sleeps). Use `TestIntegration*` tests against the SQL matrix (SQLite, MySQL, Postgres) for the unique dedupe index, the conditional quorum update, and the attachment preservation rules. Add a multi-replica test that runs several dispatchers against one database with the same transition and asserts exactly one run (SC-001).
- **Frontend**: Jest with React Testing Library and MSW (`TESTING.md`), following `frontend-testing-strategy`. Playwright E2E covers the Viewer read-only path and the chat-only confirmation page through the browser (SC-002, SC-007).

## R11. Observability

- **Decision**: Metrics are registered once in `pkg/services/ngalert/metrics/` with names under the `grafana_alerting_response_action_*` and `grafana_alerting_response_link_*` prefixes. Labels are limited to bounded values: action type (`http|grafana`), trigger (`automatic|manual|link|test`), state, operation for links, and decision for approvals. Action names, rule UIDs and fingerprints are never metric labels (cardinality rule in `contribute/backend/instrumentation.md`). One server log line per run carries org, rule, action, run, trigger, state and duration (FR-044).
- **Usage statistics**: counts of actions by type, attachments by mode and the share of link-initiated runs are emitted through the existing alerting usage-stats collector. **Open (verify)**: the exact collector file under `pkg/services/ngalert/`.

## R12. Rollout toggle

- **Decision**: Add `alertingResponseActions` to `pkg/services/featuremgmt/registry.go` with `Stage: FeatureStageExperimental` and `Expression: "false"` for the 13.3 public preview, owner `grafanaAlertingSquad`. Flip to `FeatureStageGeneralAvailability` with `Expression: "true"` for 13.5 GA. Generate with `make gen-feature-toggles`. The frontend reads it through the existing `featureToggles.ts` helper.
- **Rate cap**: per-organization, counted in the database as executed runs in the last 60 seconds (`ngalert_response_action_run`), so the cap is cluster-wide rather than per replica. Capped executions are recorded as `failed` with reason `rate_limited` (FR-047).

## R13. Grafana API request and in-process calls

- **Decision**: The **Grafana API request** operation calls Grafana's own HTTP API through a loopback request to the configured Grafana URL, authenticated with a token for the **Alerting actions** service account. Built-in operations (silence, annotation, pause rule) call the internal services directly.
- **Rationale**: The HTTP router is not reusable in-process with the same middleware, so loopback keeps permission checks identical to any API client. It adds latency and requires the instance to reach its own external URL. Recorded in the plan's Complexity Tracking.
- **Alternatives considered**: invoke the router in-process (rejected: no supported entry point); restrict the operation to a fixed allow-list (deferred to the Access Control review, see R9).

## Resolved clarifications

| Clarification | Resolution |
|---|---|
| Language and version | Go 1.27.4 (`go.mod`), TypeScript with React; Node per `.nvmrc` (v26.13.0) |
| Storage | SQL via migrations in `ualert/` (SQLite default; MySQL and Postgres in the integration matrix) |
| Testing | Go `testing` with `testing/synctest`; `TestIntegration*` for the DB matrix; Jest, RTL and MSW; Playwright E2E |
| Target platform | Linux Grafana server and the browser SPA |
| Project type | Web application feature across backend (Go) and frontend (React), delivered as two PRs |
| Performance | Evaluation never blocks on action execution; target timeout ≤ 60 s; response body capture 4 KiB; rate cap 60 executions/min/org |
| Constraints | GET never changes state; secure values never returned or stored in plaintext; dedupe guaranteed across replicas; feature toggle off in preview |
| Scale | Per-org libraries; up to 3 approvers per run; 30-day default run retention |
