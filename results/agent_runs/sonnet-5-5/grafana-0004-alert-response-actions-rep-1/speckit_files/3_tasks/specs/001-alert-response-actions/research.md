# Phase 0 Research: Alert Response Actions

No `NEEDS CLARIFICATION` markers remained in the spec. The decisions below were made without stakeholder input.

## R1 Hook point for automatic runs
- **Decision**: Enqueue from the state manager's post-`ProcessEvalResults` callback (`schedule/alert_rule.go`, next to `a.send`). It already receives `StateTransitions`. Enqueue only on transitions into Alerting (and into Normal when run-on-resolve is set), and only for rules with attachments. Enqueue is a DB insert (cheap) and the execution is async.
- **Rationale**: One place sees every transition, and it is off the evaluation hot path (SC-009). Pending→Alerting counts as firing.
- **Alternatives**: Alertmanager notification hook (rejected: depends on grouping/repeat intervals, so it is not per-episode); polling the state table (rejected: latency and races).

## R2 Exactly-once across replicas
- **Decision**: `dedupe_key = sha256(org|rule_uid|instance_fingerprint|episode_start_unix_nano|kind)` with a UNIQUE index. Creation is a plain insert, and a unique-violation means another replica won, so skip. The episode start is the state's `StartsAt` for the firing transition. Execution is claimed with a conditional update (`state='queued'→'running'`, lease expiry column); a reaper requeues expired leases.
- **Rationale**: Relies on DB guarantees (spec assumption f). No new infrastructure. Each replica computes an identical key, as long as `StartsAt` is identical. Where replicas' `StartsAt` could differ, the key falls back to the firing-episode counter. **Risk**: this must be verified in an integration test with 3 simulated replicas (SC-001).
- **Alternatives**: Redis lock or HA-peer broadcast (rejected: new dependency, not atomic); leader election (rejected: not in scope).

## R3 Approval concurrency
- **Decision**: `response_action_approval` has UNIQUE(run_id, approver_id). Approve inserts (ignoring a duplicate and returning "already approved"), then counts distinct approvals and runs `UPDATE run SET state='approved' WHERE id=? AND state='pending' AND expires_at>now`. Only the caller whose update affected 1 row executes. Rejection uses the same conditional update to `rejected`. The expiry check is in the same statement.
- **Rationale**: Gives exactly-once execution and no over-counting on all three DB engines.
- **Alternatives**: Row locks `SELECT FOR UPDATE` (rejected: SQLite lacks it).

## R4 Signed response links
- **Decision**: Token = base64url(payload JSON) + HMAC-SHA256. The key is derived (HKDF) from `security.secret_key` with the purpose `response-links`, and the payload holds org, rule UID, instance fingerprint, operation, scope, matchers, duration, comment hash, expiry and a nonce. `GET` renders a confirmation page (CSRF token, no side effects, `Cache-Control: no-store`, `X-Frame-Options: DENY`). `POST` performs the effect and is rate-limited per token and source address. Unauthenticated operations are limited to ack/silence. Silence duration is capped by `max_unauthenticated_silence_duration`. Matchers that match everything or are malformed are rejected. Run/approve links only deep-link to the UI.
- **Rationale**: Satisfies FR-016/019/020 and the edge cases. A full-effect signature prevents widening.
- **Alternatives**: Server-stored link rows (rejected for webhook/template links, which are rendered in bulk and need no state); unsigned params (the PRD design, rejected).

## R5 SSRF protection
- **Decision**: A dedicated `http.Client` whose `net.Dialer.Control` checks the resolved IP against the policy (deny loopback, link-local incl. 169.254.169.254, metadata hosts, and private ranges unless allowed). `CheckRedirect` re-validates scheme and host per hop (max 5 hops, https→http downgrade denied). A host allow/deny list is configurable (`destination_allow`, `destination_deny`). A templated host is permitted only when the rendered host passes the policy, and the policy applies to Test as well.
- **Rationale**: Dial-time checks defeat DNS rebinding and redirect tricks (FR-009).
- **Alternatives**: Validate only the URL string (rejected: rebinding, redirects).

## R6 Service identity and least privilege
- **Decision**: On first use, create a per-org service account (`grafana-response-actions`) through the existing service-account service, with a dedicated fixed role: silences create, annotations create, rules pause in specified folders. *Grafana API request* is restricted to a static allow-list of (method, path-pattern) and routed in-process with the identity. Saving or editing such an action requires the saver to hold the equivalent permission (FR-027). Manual runs execute with the identity but are gated by the intersection of the runner's permission and the action's grant. Attaching a Grafana action requires the rule author to hold the equivalent permission, or the action is flagged `shareable`.
- **Alternatives**: Run as author (breaks on departure); Admin identity (rejected by FR-027).

## R7 Secrets and redaction
- **Decision**: Secure header values are stored through `secrets.Service` (encrypted JSON in `secure_headers`). They are decrypted only inside the executor. The run request snapshot is built from the *template* with secrets replaced by a `[REDACTED]` marker, so the secrets never reach the DB, logs or curl. Rendered values interpolated into a secure header are also redacted.
- **Rationale**: SC-004 by construction rather than by filtering at read time.

## R8 Run snapshot and invalidation (FR-021)
- **Decision**: The run stores the definition (minus secrets) and the inputs at request time, plus a `destination_hash` and an `action_version`. The action row has an incrementing `version`. When an edit changes the URL/method/body/operation/headers names, pending runs for it are set to `invalidated` in the same transaction. Execution uses the snapshot, with secrets read at execution time.

## R9 Permissions
- **Decision**: New actions `alert.actions:read|write|approve|run`, with scope `folders:uid:<uid>` for run/approve resolution through the rule folder. Fixed roles `fixed:alerting.actions:reader|writer|approver|runner`, wired into the Viewer/Editor/Admin basic-role mapping. The library is org-wide, so read/write/approve have no resource scope.
- **Alternatives**: Reuse `alert.instances:read` (rejected: lets Viewers run actions, spec D).

## R10 Delivery of buttons
- **Decision**: A `responseLink` template function is registered in the notifier template set. Default Slack/Teams/email templates include the buttons when the rule has attachments (link rendering is gated by the toggle and the org's `response_buttons_enabled`). The webhook payload gains `responseLinks`. Slack and Teams use link buttons (no interactivity).

## R11 Rule model and API
- **Decision**: Add `ResponseActions []ResponseActionAttachment` to `models.AlertRule`, stored as JSON, and expose it in the ruler API, provisioning API and the `rules.alerting.grafana.app` rule spec. Library CRUD lives in a new `/api/alerting/response-actions` route group (the k8s-style resource is out of scope this release).

## R12 Observability, retention, limits
- **Decision**: Prometheus metrics with the `grafana_alerting_response_actions_` prefix (low-cardinality labels). A `usagestats` collector. A ticker-driven cleanup deletes runs older than `run_history_retention` and expires pending runs. A per-org token bucket (default 60/min, in memory per replica plus DB count check) marks excess runs `failed` with the reason `throttled`.
