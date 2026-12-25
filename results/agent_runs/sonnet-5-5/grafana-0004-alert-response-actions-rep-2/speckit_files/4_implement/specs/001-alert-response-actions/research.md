# Research: Alert Response Actions

All items were decided without human input. No NEEDS CLARIFICATION remain.

## R1. Exactly-once run per firing episode across replicas (FR-010, SC-001)

- **Decision**: Table `alert_response_episode`, primary key `(org_id, rule_uid, instance_fp)`, columns `status` (`firing`|`normal`), `episode_seq`, `transitioned_at`. On a Normal→Alerting transition, in one DB transaction: `UPDATE ... SET status='firing', episode_seq=episode_seq+1, transitioned_at=? WHERE key=? AND status<>'firing' AND transitioned_at<=?`. If the row does not exist, insert it with `episode_seq=1` and treat a duplicate-key error as "lost". Exactly one affected row means this replica won. The winner then inserts the run rows in the same transaction. Run rows carry a unique key `(org_id, rule_uid, instance_fp, episode_seq, action_uid, phase)` as a second line of defence. Resolve is claimed the same way (`status='normal'`, same `episode_seq`, `phase='resolved'`).
- **Rationale**: Works on SQLite, MySQL and Postgres with plain SQL. Replicas compute `StartsAt` from their own evaluation time, so a start timestamp is not a safe episode identity. A shared sequence is. The `transitioned_at` guard stops a delayed replica from replaying an older transition. Claim and run insert share a transaction, so a crash cannot claim without creating the run.
- **Alternatives**: unique key on `StartsAt` (rejected: replicas disagree); advisory locks (not portable); Redis/HA lock (new infrastructure, forbidden by FR-010); check-then-insert (the PRD's flow, racy).

## R2. Where to trigger from

- **Decision**: Hook the transitions returned by `state.Manager.ProcessEvalResults` (`pkg/services/ngalert/state/manager.go`) in the scheduler (`schedule/alert_rule.go`). Only transitions into Alerting (and, for run-on-resolve, to Normal/resolved) for rules with attachments reach `responseactions.Trigger`, which does the claim and returns quickly. Execution is asynchronous in a worker.
- **Rationale**: The scheduler already receives the transition list for sending to the Alertmanager. Evaluation latency is unaffected because only the claim write is synchronous.
- **Alternatives**: listening to state history (async, lossy, optional backend); Alertmanager webhook loopback (the exact unreliable pattern this feature replaces).

## R3. Run execution model and crash safety

- **Decision**: Runs are rows in states `pending_approval → queued → running → succeeded|failed|rejected|expired`. A worker on each replica claims `queued` rows with `UPDATE ... SET state='running', lease_until=? WHERE id=? AND state='queued'` (affected rows = 1). A run found `running` past its lease is marked `failed` ("interrupted") and never re-sent. Retries (2 more, backoff 2 s/10 s) are inside the worker for the same row, with each attempt appended to `attempts`.
- **Rationale**: At-most-once sending, no duplicates after a crash (Assumption 17 says unsafe jobs must be idempotent or approved). Guarantees a visible final state (FR-032).
- **Alternatives**: re-run after lease expiry (risks duplicate request, rejected).

## R4. Approvals and concurrency (FR-012..016, SC-004)

- **Decision**: Table `alert_response_approval` with unique `(run_id, approver_key)`. Approve: transaction that (1) loads the run `FOR UPDATE`-equivalent via conditional update of `version`, (2) rejects if state is not `pending_approval` or the run has expired, (3) inserts the approval; a duplicate-key error returns "Already approved by you", (4) counts approvals excluding the requester, (5) if count ≥ quorum, runs `UPDATE state='queued' WHERE state='pending_approval'`. Only the transaction whose update affects one row enqueues the run. Reject is a state-conditional update to `rejected`. A sweeper marks runs `expired` after 2 h (`expires_at`).
- **Rationale**: Portable SQL, no row locks needed; two simultaneous final approvals result in one winning update.
- **Frozen request**: at run creation the full rendered request is stored. Secure header values are stored in a separate encrypted blob (`secure_snapshot`) and masked in the visible request. Executing uses the snapshot, not the current action.
- **Alternatives**: re-render at approval time (rejected: violates FR-016).

## R5. Secrets and masking (FR-004, FR-028, SC-006)

- **Decision**: Secure header values are encrypted with `secrets.Service` (same wrapper style as `ngalert/notifier/crypto.go`) in `secure_settings`. API models never carry them; they carry `secure: true` and `hasValue`. Run records store the request with `{{secure}}`-style placeholders (`<secure:Header-Name>`). Curl output uses the same placeholders (`$SECRET_HEADER_NAME`).
- **Host pinning**: validation refuses a template expression in the host portion when any secure header exists (FR-031). The HTTP client's redirect handler drops secure headers if the redirect host differs from the original. Only `http`/`https` rendered URLs are accepted.
- **Alternatives**: store full request and mask on read (rejected: one missed read path leaks).

## R6. Response links (FR-018..024, SC-003, SC-005)

- **Decision**: Token = `base64url(payload) "." base64url(HMAC-SHA256(key, payload))`. Payload JSON holds `v, org, rule_uid, fp (instance fingerprint), labels hash, op, params{duration,scope,matchers,comment,action_uid}`. Nothing else in the URL is trusted. The key is HKDF-derived from the server secret key with the purpose `alert-response-links`. No expiry (Assumption 9). Page route `/alerting/response/:token` (SPA, `reqNoAuth`). Page calls `GET /api/alerting/response-links/:token` (read-only description) and `POST .../confirm`. Run links are rejected for anonymous confirm and redirect to login with `redirectTo`.
- **Checks on confirm**: signature; feature and org setting on; rule exists and is Grafana-managed in that org; for acknowledge/run, the instance exists (for run, it must currently be firing); silence duration ≤ `max_silence_duration` (default 7d); scope `rule`/`labels` still only for that rule's org. Silences created with comment `Silenced via response link by <name> (unverified)` and a `__alert_rule_uid__` matcher for `rule` scope so the link cannot silence other rules.
- **Silence duplicates**: before creating, look for an active silence with the same matchers and an end time at least as late; return it instead of creating a new one.
- **Alternatives**: store links in DB (state to manage, unneeded); signing only org/rule/instance/op (PRD, tamperable).

## R7. Buttons and `responseLink` template function (FR-018, FR-021)

- **Finding**: Notification templating and the Slack/Teams/email/webhook integrations are implemented in the external module `github.com/grafana/alerting` (pinned in `go.mod`), with Grafana wiring in `pkg/services/ngalert/notifier`. Grafana alone cannot change the payload shape of those receivers.
- **Decision**: Introduce a small interface in the `alerting` module, carried via the receiver factory/template options: `ResponseLinkProvider{ Link(op string, params map[string]string, alert) string; ManualActions(alert) []Action }`. Grafana implements it with `responseactions/links.go`. The module renders buttons in each receiver and adds the `responseLink` template function and `responseLinks` webhook object. The Grafana PR (BE-5) bumps the module after that change lands. When the provider is nil (feature off) the receivers behave exactly as today (SC-010).
- **Risk**: cross-repo sequencing. Everything except buttons and the template function (BE-1..BE-4, all FE except template preview) is independent. Template preview in `ngalert/notifier/templates.go` must use a sample-data provider (FR-021).
- **Alternatives**: rewrite messages in Grafana before handing to the module (receivers are built inside the module; no hook), a Grafana-only fork of receivers (rejected: maintenance).

## R8. Grafana actions identity (FR-035..037, SC-012)

- **Decision**: One service account per org named `grafana-alerting-actions`, created lazily via the serviceaccounts service, basic role *None*. The executor builds, per run, an in-process requester for that account with only these permissions, scoped to the rule's folder UID: `alert.silences:create/read/write`, `annotations:create` (scope `annotations:type:*` limited to the rule's instances), `alert.rules:write` for `pause rule` on that rule only, `alert.rules:read`. Operations call ngalert services directly with this requester, so folder authorization is enforced by the existing authorizers.
- **Grafana API request** (Admin-authored, approval mandatory): sent as a loopback HTTP request authenticated with a short-lived token for the same service account, so it is bounded by that account's permissions, not Admin. Admins who need more grant the account roles explicitly. This is stricter than the spec's "can reach beyond a rule's resources" but still satisfies FR-036; recorded as a deliberate limit.
- **Rationale**: survives author deletion; no escalation through Editor-authored actions.
- **Alternatives**: run as Admin SA (PRD; escalation), run as author (breaks SC-012).

## R9. Permissions (FR-038..041)

- **Decision**: New actions in `pkg/services/accesscontrol/models.go`: `alert.response.actions:read`, `:write`, `:approve` (no resource scope). Fixed roles `fixed:alerting.response.actions:reader|writer|approver` registered in `ngalert/accesscontrol/roles.go` and added to the basic Viewer/Editor/Admin role mappings as the spec lists (approve: Admin only). Starting a manual run also requires `alert.rules:write` on the rule's folder via the existing rule authorizer, plus `alert.rules:read`. Runs are read with `alert.rules:read` on the folder, evaluated by filtering run queries with the same folder-access helper that the rule list uses.

## R10. Rule attachment storage and API

- **Decision**: `ResponseActions []ResponseActionAttachment` on `models.AlertRule`, persisted as JSON text columns `response_actions` on `alert_rule` and `alert_rule_version` (same pattern as `notification_settings`). Surfaced in `apimodels.PostableGrafanaRule`/`GettableGrafanaRule`, provisioning models, export (YAML/JSON/HCL), the k8s `AlertRule` kind in `apps/alerting/rules` (CUE → `make gen-apps`), and rule diffing (`models/alert_rule.go` `Diff`, `store/rules/deltas.go`). Validation (inputs, mode, approval presence of actions) is in `models` validation next to notification-settings validation. Data-source-managed rules are rejected by the existing ruler routing (no field exists there).
- **Alternatives**: separate attachment table (extra joins, versioning problem; rejected).

## R11. Template engine reuse (FR-003)

- **Decision**: Reuse `pkg/services/ngalert/state/template` (as used for annotation templates) for rendering with a data model of `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs`, `.ExternalURL`. A render error fails the run/test. Missing labels use `missingkey=zero`, and Test reports empty-value warnings by walking template field references.
- **Alternatives**: the notification template engine (different data model, lives in the external module).

## R12. History, retention, rate cap, timeline

- **Decision**: Retention is a new step in `pkg/services/cleanup` deleting runs (and their approvals) older than `run_retention` (default 30d). Rate cap: count runs created for the org in the last minute at enqueue time (indexed on `(org_id, created_at)`); above the cap, the run is inserted as `failed` with `rate limited`. The cap is approximate across replicas by at most one in-flight batch. Test runs are stored with trigger `test`, excluded from the cap, from timelines and from episode logic. The instance timeline fetches runs and acks from `GET .../runs?rule_uid=&fingerprint=` and merges them with state history in the UI, so no state-history backend change is needed.
- **Alternatives**: writing run events into state history (Loki/annotation backends differ; some are off by default).

## R13. Observability (FR-044/045)

- **Decision**: `metrics/response_actions.go` with counters `grafana_alerting_response_actions_runs_total{type,trigger,state}`, histogram `..._run_duration_seconds{type}`, counter `..._approvals_total{decision}`, counter `..._link_uses_total{operation}`. One info log per run. Usage stats are added in the ngalert usage-stats reporter. Labels are enumerations only.

## R14. Frontend approach

- **Decision**: RTK Query slice `responseActionsApi.ts` in `unified/api`, pages under `response-actions/` and a new rule-form step wired via the existing rule form step pattern. The public confirmation page lives at `/alerting/response/:token`, registered with `allowAnonymous` and using plain fetch calls to the public endpoints, with no dependence on user state. Follows `public/app/features/alerting/unified/AGENTS.md`. i18n strings through `make i18n-extract`.
