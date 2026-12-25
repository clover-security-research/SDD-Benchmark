# Research: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records a **Decision**, its **Rationale**, the **Alternatives considered**, and where it depends on code that was not verified in this checkout (**Verify**). No technical question is left open. Entries marked *Verify* are decided now, and the named check is scheduled in the tasks step.

Key repository facts these decisions rest on (all verified in this checkout):

- Only the cluster position-0 node evaluates rules (`pkg/services/ngalert/cluster/evaluation_coordinator.go`). Failover can briefly overlap two nodes, so the design cannot rely on leadership alone.
- The rule state machine produces `StateTransition` values whose `State.StartsAt` is set on entry to the state (`pkg/services/ngalert/state/state.go`). The scheduler sends them on in `alertRule.send` (`pkg/services/ngalert/schedule/alert_rule.go`).
- A Grafana-operated scheduler identity with the Admin role already exists (`SchedulerUserFor` in `pkg/services/ngalert/schedule/alert_rule.go`).
- Contact-point secure settings are encrypted with `pkg/services/secrets` (`pkg/services/ngalert/notifier/crypto.go`).
- `[security] secret_key` exists in `conf/defaults.ini` and is available to derive keys without new configuration.
- Notification integrations (webhook, Slack, Teams, email) come from the external module `github.com/grafana/alerting` (pinned in `go.mod`). That module is **not present** in the local Go module cache, so its payload code could not be read here.
- Metrics must follow `contribute/backend/instrumentation.md`: bounded label values and a single registration per collector.

---

## R-01 Exactly-once automatic runs across replicas

**Decision**: Make the database the arbiter. Before any request is sent, the dispatcher inserts a run row whose unique key is `(org_id, rule_uid, instance_fingerprint, attachment_uid, episode_started_at)`, with trigger `automatic`. Only the process whose insert succeeds executes the action. A unique-key violation means another replica (or an earlier evaluation) already claimed the episode, so the call returns silently.

**Rationale**: Satisfies FR-012 and SC-001 without leader election, a queue or a lock service (FR-054). Correctness depends on a constraint that every supported database enforces, not on timing. It also covers the failover overlap that the evaluation coordinator allows.

**Alternatives considered**:
- *Only the position-0 evaluator dispatches*: rejected alone, because the coordinator's position-0 role can briefly overlap during failover, and that would let a second node fire the same episode.
- *Distributed lock through `serverlock`* (`pkg/services/serverlock`): rejected. It serialises but does not identify the episode, so a second firing after a lock expiry could still duplicate it. It also adds lock-lease timing that synctest cannot exercise.
- *In-memory set per process*: rejected, because it is per replica and does not meet the multi-replica requirement.

---

## R-02 Firing-episode identity and trigger rule

**Decision**: An automatic trigger fires on a state transition whose new state is `Alerting` and whose previous state is `Normal`, `Pending`, `NoData` or `Error`. Transitions from `Recovering` back to `Alerting` are the same episode (the rule is still inside `keep_firing_for`) and do not trigger. The episode identity is the `StartsAt` value of the new `Alerting` state, which the existing state manager sets once when the episode starts. That timestamp goes into the unique key from R-01.

**Rationale**: The state manager already defines an episode through `StartsAt`, so reusing it keeps the identity consistent with what users see on the instance. Treating `Pending` as a trigger source covers rules with `for`, which is the common path. Treating `Recovering` as the same episode matches the spec's "flapping" edge case, which says each new firing episode is a new trigger.

**Alternatives considered**:
- *Trigger on every `Alerting` evaluation and deduplicate afterwards*: rejected. It creates write load on every evaluation (SC-001 mentions more than 100 evaluations per episode).
- *Use the rule's evaluation timestamp as the episode key*: rejected, because it changes on every evaluation.

**Verify**: Unit test on `state` transitions covering Normal→Alerting, Pending→Alerting, Recovering→Alerting and Alerting→Recovering→Normal→Alerting (synctest clock).

---

## R-03 Execution, retries and crash recovery

**Decision**:
- A claimed run is executed on a bounded in-process worker pool, so evaluation never waits on a target. Each run row carries `lease_expires_at`, renewed while the attempt is in flight.
- Automatic runs are retried twice on a network error or 5xx, with increasing backoff (for example 2 s, then 8 s). Manual, link and test runs are not retried (FR-018).
- If a process dies while a run is `running`, no other instance re-sends the request. A periodic sweep moves runs whose lease has expired to `failed` with the error "interrupted; not retried", and the state is visible on the timeline.

**Rationale**: Re-executing a run after a crash could send the request twice, which is the exact problem the feature removes. Failing closed on crash is visible and auditable, and the author can run the action manually. The spec already accepts that retries can duplicate an effect and requires idempotent targets (spec edge cases; Assumptions "Retry risk"). A crash is a different failure mode, so the plan does not retry it.

**Alternatives considered**:
- *Persistent job queue with retry*: rejected because it adds infrastructure (FR-054).
- *Re-run any run whose lease expired*: rejected, because the target may already have acted.

---

## R-04 Approval quorum, rejection and expiry

**Decision**: An approval is a row in `response_action_approval` with unique key `(run_id, approver_user_id)`. The approval service checks the rules in FR-021 (approver has the approve permission; approver is not the requester; not already counted), inserts the decision, then counts decisions. When the count reaches the quorum, a single conditional update moves the run from `pending_approval` to `approved` only if it is still `pending_approval` and `expires_at > now`. Only the process whose update changes a row executes the run. Expiry is evaluated both lazily (on every approve, reject or read) and by the periodic sweep, which sets `expired`. A rejection moves the run to `rejected` with the same conditional update.

**Rationale**: The database enforces "executes at most once, and only after quorum" (SC-004) even when two approvals arrive at two replicas at the same moment. Repeated presses hit the unique key and return "Already approved by you" (FR-024) without an error. Lazy expiry closes the window in the spec edge case where an approver is reviewing when the run expires.

**Alternatives considered**:
- *Count approvals in application memory and execute when the count is reached*: rejected. Two replicas could each see the threshold and execute twice.
- *Row lock with `SELECT ... FOR UPDATE`*: rejected as the main mechanism, because SQLite and MySQL behave differently. The compare-and-set update works identically on all three databases.

---

## R-05 Per-organisation execution rate limit across replicas

**Decision**: Count run rows created in the last minute for the organisation (indexed on `(org_id, created_at)`) before creating a run for any execution-triggering request (automatic, manual, link, test). Runs above the limit are recorded with state `not_executed` and the message "rate limit exceeded" (FR-053, User Story 7).

**Rationale**: The count is shared by all replicas, so the limit is correct cluster-wide (an in-process token bucket would allow up to N times the limit). The check is one indexed query per execution, which is small compared with an HTTP call. Test runs count too, as the spec assumption states.

**Alternatives considered**:
- *Per-process token bucket*: rejected, because the limit would multiply by the replica count.
- *Shared counter in the kvstore*: rejected as a second source of truth.

---

## R-06 Secure header values, encryption and redaction

**Decision**:
- Secure header values (FR-004) are stored in an encrypted column of the action, using the same envelope encryption as contact-point secure settings (`pkg/services/secrets`). Plaintext never reaches the database.
- Read models expose only `{name, secure: true}`. A single redaction function is the only way run, action and curl DTOs produce header values, so SC-005 can be verified by inspecting one place.
- Run records store the request as sent, with secure header values replaced by a fixed placeholder at write time, so the plaintext is never persisted in run history. Copy as curl uses the same placeholder (FR-042).
- Secure header values are never sent to a different host. When a redirect goes to another host, secure headers are removed from the retried request and the run notes that they were dropped. Go's HTTP client strips only `Authorization` and `Cookie` on cross-host redirects, so custom secure headers need explicit handling.

**Rationale**: Reuses an existing, audited encryption path and avoids a new key store. Writing the placeholder into the run record at write time means no read path can leak the value by mistake. The redirect rule prevents a secret header from leaking to a host the author did not name.

**Alternatives considered**:
- *Encrypt the whole action settings blob*: rejected, because non-secret fields then need decryption for listing and filtering.
- *Store plaintext and redact on read*: rejected, because a database read would expose secrets.

**Verify**: A secret-redaction test over every read path (action read, action list, run list, run detail, curl), plus a redirect test with a cross-host hop.

---

## R-07 Response link signing and confirmation flow

**Decision**: A response link is `https://<external-url>/alerting/response/<token>`. The token is `base64url(payload) "." base64url(HMAC-SHA256(key, payload))`. The payload is canonical JSON containing `v` (format version), `org`, `rule` (UID), `inst` (alert instance fingerprint), `op` (operation: `ack`, `silence`, `run`), `params` (duration, scope, matchers, comment or attachment UID) and `iat`. The key is `HMAC-SHA256(secret_key, "alerting-response-links/v1")`, derived from the existing `[security] secret_key` so no new configuration is needed. The signature is compared with `hmac.Equal`.

Flow:
- `GET /alerting/response/<token>` validates the signature, the org, the rule, the instance and the org-level switch, then renders a confirmation page (`html/template`) that describes the operation. It changes no state (FR-031).
- `POST /alerting/response/<token>` with the confirmation form performs the operation. Acknowledge and Silence are allowed without a session (FR-029). Run and Approve redirect to login and then to the run page (FR-025, FR-029).
- Rule missing or org disabled: refused (spec edge case; FR-038).

**Rationale**: HMAC binds all the fields the spec lists, so changing any one of them fails verification (FR-030). The GET-only preview defence (FR-031) follows directly from the GET/POST split. Server-rendered HTML works without the React bootstrap, which needs a session.

**Alternatives considered**:
- *Random tokens stored in the database*: rejected. It adds a table and a lookup, and the spec says links are "not stored as a secret; integrity is proven by its signature" (spec Key Entities).
- *Sign with a new dedicated key stored in the secrets service*: deferred. It would be the better long-term choice, but it needs key rotation design. Deriving from `secret_key` is the smallest safe start and is recorded as a consequence: rotating `secret_key` invalidates existing links, which is the refusal the spec expects.
- *Single-page React confirmation*: rejected, because unauthenticated users would need the SPA bootstrap, which assumes a session.

**Verify**: Tests for signature mismatch, altered org, rule, instance or operation, GET changes no state, and the replay accepted until the rule is deleted (spec Assumptions "Chat link lifetime").

---

## R-08 Notification surfaces: template functions, default buttons and `responseLinks`

**Decision**:
- In this repository, add template functions to `pkg/services/ngalert/state/template/funcs.go`: `responseAck`, `responseSilence "4h"` and `responseRun "<attachment-uid>"`, with named parameters for scope, matchers and comment (exact signatures in [contracts/notification-surfaces.md](./contracts/notification-surfaces.md)). Each call builds a token from the current alert's `__alert_rule_uid__`, `__alert_rule_namespace_uid__` (or equivalent reserved label) and its label fingerprint, plus the org, at render time. Preview (FR-037) uses the same function against sample data.
- Validation of template calls happens when a template is saved or previewed (FR-036), in `pkg/services/ngalert/notifier/templates.go`. An unknown operation or parameter returns a message naming the bad part.
- Default Slack, Teams and email buttons, and the webhook `responseLinks` object, are produced by the integration payload code, which lives in the external `github.com/grafana/alerting` module.

**Rationale**: Rendering links at template time keeps links out of annotations and labels, so they do not leak into state history or other integrations. It also gives the template preview the same behaviour as delivery. Keeping the default button set in the integration templates matches how the existing notification defaults work.

**Alternatives considered**:
- *Store links as annotations computed at evaluation time*: rejected. Links would then appear in every template, in state history and in query output, and they would be stale if a rule changes.
- *Build all chat payloads in Grafana*: rejected for this release, because it would duplicate the integration code the external module owns.

**Verify (blocking for the notification PR)**: Confirm that the pinned `github.com/grafana/alerting` version exposes a template-data hook or a default-template override that can add the four default buttons and `responseLinks`. The module source is not in the local module cache, so this must be checked against the module source (for example by fetching it with `go mod download github.com/grafana/alerting`). If the module needs a change, that change is a cross-repository dependency, and the notification PR waits for it. Template functions in this repository do not depend on it.

---

## R-09 Alert timeline entries for runs and acknowledgements

**Decision**: Write one annotation-backed history entry for each run state change and each acknowledgement, using the existing annotation backend (`pkg/services/ngalert/state/historian/annotation*.go`) with a dedicated type and tags (rule UID, instance fingerprint, action UID, run UID, trigger, state). The alert instance timeline and the rule history read path already query these annotations, so the timeline shows them without a new query path.

**Rationale**: The timeline is already served from annotations (`AnnotationBackend`). A parallel table merged at read time would duplicate the query logic and the pagination. Entries are small and bounded by the run count, which is already limited by R-05 and R-16.

**Alternatives considered**:
- *Separate timeline table merged at read time*: rejected for the duplicate query path.
- *Only show runs on the Runs tab*: rejected, because FR-041 requires the alert instance timeline.

**Verify**: Check that the history query filters accept a new annotation type and that the frontend history renderer can show a new entry kind without a state change. Both checks run during the timeline task.

---

## R-10 Identity for Grafana operations and the general Grafana API request

**Decision**:
- Built-in operations (create silence, add annotation, pause rule) run through the existing internal services (`SilenceService`, annotation service, rule service) under a dedicated organisation-level service identity `grafana_response_actions`. The identity mirrors `SchedulerUserFor` (`IsServiceAccount: true`, `OrgRole: Admin`) and is created per organisation on demand (FR-008). The identity is independent of the author.
- The general Grafana API request operation sends an HTTP request through the same engine as HTTP actions (R-11) to the Grafana external address, authenticated with a service-account token created for the same identity. The token is stored as a secure header value (R-06) and rotated by the feature.

**Rationale**: Reusing `SchedulerUserFor` keeps the privilege model consistent with what the codebase already grants the scheduler, and it is the approach the spec records (Assumptions, "Privilege of Grafana operations"). Sending the API request through the engine gives the same retry, redaction and recording behaviour as other actions (SC-006). Routing through the engine avoids injecting an identity into the router middleware.

**Alternatives considered**:
- *Call the HTTP router in-process with an injected identity*: rejected. It would bypass the middleware that every real request passes through, and it is harder to reason about.
- *Least-privilege identity per operation*: rejected for this release. It would contradict FR-008 and the approved PRD design. The spec flags it for Access Control review.

**Verify**: Confirm that service-account token creation is available to an internal caller (`pkg/services/serviceaccounts`) and that the token can be rotated without a restart.

---

## R-11 HTTP engine: templates, client, redirects and body capture

**Decision**:
- Templates use Go `text/template` with `missingkey=zero`, so a missing label renders as an empty string and the recorded request shows the empty value (spec edge case). Template functions: `urlPathEscape`, `urlQueryEscape`, `jsonString`. Targets, headers and bodies are rendered separately. Rendering happens after input validation, and template parse errors are refused when the action is saved (FR-036 for silences; same mechanism for HTTP actions).
- The client is built from the same settings as the webhook contact point (proxy, TLS, timeout) (FR-056). Timeout defaults to 10 s, maximum 60 s (FR-003). Redirects are followed; the final address is recorded (FR-017).
- The response body is read through a limit reader of 4 KiB plus one byte, so truncation is detected without reading the whole body. The run stores the first 4 KiB and a truncation note (spec User Story 4).
- Accepted status codes default to 2xx. Anything else is recorded as `failed` (FR-019).
- Commands are never executed (FR-055). The only transport is HTTP.

**Rationale**: `text/template` is the language the notification templates already use, so authors learn one syntax. Limit-reader capture bounds memory per run. Reusing the webhook client satisfies FR-056 without new network configuration.

**Alternatives considered**:
- *Expression language such as CEL*: rejected. It is a new dependency for little gain.
- *Read the whole body then truncate*: rejected, because large responses would be buffered in memory.

**Verify**: Confirm the webhook client factory in the external module (R-08) so the engine calls the same constructor. If the constructor is not exported, the engine builds an equivalent client from the same settings and a test asserts identical proxy and TLS behaviour.

---

## R-12 Attachments, rule API and rule resource

**Decision**:
- Attachments live in their own table (`response_action_attachment`), keyed by rule UID and an attachment UID, with the action UID, mode, run-on-resolve flag and the supplied inputs. A rule save, delete or group update writes attachments in the same transaction (`pkg/services/ngalert/store/rules/`).
- The existing rule API (`api_ruler.go`), file provisioning (`provisioning/alert_rules.go`) and the rule resource (`apps/alerting/rules`, `v1beta1` spec, new `responseActions` field) all accept and return attachments, mapped to the same model. The resource field is added to the CUE kind and regenerated with `make gen-cue`.
- Deleting a rule removes its attachments and keeps its run records, so later links for that rule are refused (spec edge case) and history remains.
- Deleting an action leaves attachments in place. Each attachment read computes `broken: true` when the action is missing, and a broken attachment cannot run (spec User Story 5).
- Attachment changes are not part of rule version history in this release (the spec does not require it).

**Rationale**: A separate table keeps the rule's core model and its version history unchanged, which matters because `AlertRule` is shared widely. Writing in the same transaction keeps rule and attachments consistent. The resource field satisfies FR-015 with the same model as the API.

**Alternatives considered**:
- *Store attachments inside the rule JSON*: rejected, because it would change the rule version payload and every consumer of it.
- *Block action deletion while referenced*: rejected by the spec (Assumptions, "Action deletion").

---

## R-13 Configuration, feature toggle and organisation switch

**Decision**:
- Feature toggle `alertingResponseActions` in `pkg/services/featuremgmt/registry.go`, stage public preview, default off. GA sets it on by default (FR-052). Generated code is updated with `make gen-feature-toggles`.
- Instance settings in a new `[unified_alerting.response_actions]` section of `conf/defaults.ini`, loaded in the unified alerting settings: `enabled` (default `false`), `run_retention = 720h` (30 days; FR-043), `executions_per_minute = 60` (FR-053), `link_base_url` (empty means the Grafana external address).
- Organisation switch "response buttons" is a new column on the per-organisation admin configuration (`pkg/services/ngalert/models/admin_configuration.go`, store in `admin_configuration.go`). It defaults to on. The link handler reads it on every request, so a change takes effect at the next use (SC-009).

**Rationale**: Follows the way other alerting features are switched (toggle plus setting). The per-organisation column keeps the switch in the existing per-org configuration, so an administrator controls it with the same API that already manages alertmanager choice.

**Alternatives considered**:
- *A separate organisation settings table*: rejected as a duplicate of the admin configuration.
- *Cache the switch for a minute*: rejected, because it would break SC-009's bound under unlucky timing. A direct read is cheap.

---

## R-14 Metrics and logging

**Decision**: Register in `pkg/services/ngalert/metrics/response_actions.go` (registered once, no prefix wrapper, per `contribute/backend/instrumentation.md`):
- Counter `runs_total` with labels `type` (http, grafana_operation), `trigger` (automatic, manual, link, test) and `state` (fixed set from FR-044 plus `not_executed`).
- Histogram `run_duration_seconds` with label `type`.
- Counter `approval_decisions_total` with labels `decision` (approve, reject) and `source` (grafana, slack, teams).
- Counter `link_uses_total` with label `operation` (ack, silence, run, approve).

Label values come only from fixed sets. Rule UIDs, action names, organisation IDs and label values are never labels. Logs: one info line per run with organisation, rule, action, run identifier, trigger, state and duration (FR-058). Action names are free text and are logged as values, not keys.

**Rationale**: Matches FR-057 and FR-058, keeps cardinality bounded, and follows the instrumentation guide. The fixed label sets mean dashboards survive new actions without change.

**Alternatives considered**:
- *Per-action labels*: rejected as high cardinality.

---

## R-15 REST surface, generated clients and frontend data layer

**Decision**:
- Backend REST under `/api/v1/response-actions/...` for the library (`actions`), attachments (under rules), runs, approvals and tests. Definitions go in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, and `make swagger-gen` produces the OpenAPI output. Public link routes are registered in `api.go` without the session middleware. Contracts are in [contracts/http-api.md](./contracts/http-api.md).
- Frontend data access uses the generated clients under `@grafana/api-clients` when the generator covers the group. Where it does not, use `enhanceEndpoints` on the generated base, following the Alerting AGENTS.md rule against hand-written RTK endpoints.

**Rationale**: Keeps the API definition in one place and matches how other ngalert endpoints are documented. The frontend follows the repository's stated preference.

**Alternatives considered**:
- *A new app under `apps/`*: rejected for this release, because it would need a new app manifest and a separate deploy cadence. The ngalert package keeps the feature in the existing service.

**Verify**: Check whether `@grafana/api-clients` can generate the new group from the swagger output during the frontend PR. If not, use `enhanceEndpoints`.

---

## R-16 Retention and cleanup

**Decision**: A periodic job in the ngalert background loop deletes run rows (and their approvals and attachment links) older than `run_retention`, in batches of at most 500, ordered by `created_at` on the index. It is idempotent, so every replica can run it. The sweeper from R-03 and R-04 runs in the same loop.

**Rationale**: Batched deletes keep transactions short on SQLite and MySQL. Idempotence means no leader is needed (FR-054). The 30-day default is from FR-043.

**Alternatives considered**:
- *Database-side scheduled jobs*: not portable across SQLite, MySQL and PostgreSQL.
- *Archive to another table*: the spec says records are removed, not archived (Assumptions, "Run record retention").

---

## Resolved unknowns summary

| Topic | Resolution |
| ------------------------------------------- | ----------------------------------------------------------------- |
| Exactly-once across replicas | Unique-key claim in the database (R-01) |
| Firing-episode identity | `StartsAt` of the new `Alerting` state; trigger from Normal, Pending, NoData, Error (R-02) |
| Crash and retry semantics | Lease plus sweeper; crashed runs fail, never re-sent (R-03) |
| Quorum and expiry | Compare-and-set on the run row; lazy and periodic expiry (R-04) |
| Rate limit | Shared per-minute count from the run table (R-05) |
| Secure values | Existing secrets service; placeholder written into records; no cross-host secure headers (R-06) |
| Link signing and confirmation | HMAC from `secret_key`; GET preview, POST confirm (R-07) |
| Notification buttons and webhook payload | Template functions here; payload depends on external module, verification blocks the notification PR (R-08) |
| Timeline entries | Annotation backend (R-09) |
| Grafana operation identity | Service identity mirroring `SchedulerUserFor`; API request through the engine (R-10) |
| HTTP engine | `text/template` with `missingkey=zero`; webhook-equivalent client; 4 KiB capture (R-11) |
| Attachments and rule API | Own table, same transaction; mirrored in rule API, provisioning and rule resource (R-12) |
| Configuration and toggle | Toggle, `[unified_alerting.response_actions]`, per-org column (R-13) |
| Metrics and logs | Fixed label sets; registered once (R-14) |
| API and frontend data | Swagger definitions; generated clients with `enhanceEndpoints` fallback (R-15) |
| Retention | Batched idempotent deletes in the background loop (R-16) |
