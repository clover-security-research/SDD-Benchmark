# Phase 0 Research: Alert Response Actions

All items were decided without stakeholder input. Each lists Decision, Rationale, Alternatives.

## R1. Where the code lives
- **Decision**: new package `pkg/services/ngalert/responseactions/`, injected into `ngalert.go` and exposed to the API and state manager through narrow interfaces. Models go in `pkg/services/ngalert/models/`.
- **Rationale**: matches how silences, provisioning and receivers are structured. The feature depends on ngalert state, rules, silences and RBAC, so it belongs inside ngalert.
- **Alternatives**: a separate app under `apps/alerting/` (k8s-style API). Rejected: more infrastructure than needed for a preview, and attachments must travel with the legacy rule API.

## R2. Persistence
- **Decision**: tables `alert_response_action`, `alert_response_run`, `alert_response_approval`, `alert_response_ack`, plus a JSON column `response_actions` on `alert_rule` and `alert_rule_version`. Migrations go in `migrations/ualert/response_actions_mig.go` and must work on SQLite, MySQL and Postgres.
- **Rationale**: attachments are part of the rule definition (FR-010), so they ride existing rule versioning, export and provisioning. Runs and approvals need relational constraints for concurrency.
- **Alternatives**: a separate attachment table (extra joins, and rule-group updates become multi-table); the k8s unified storage (not used by the legacy rule path).

## R3. Exactly-once automatic runs (FR-008, SC-001)
- **Decision**: a run row has `identity_key` = `org|rule_uid|instance_fingerprint|episode|action_id|attachment_id|phase`, where `episode` is the unix seconds of the instance's firing `StartsAt` and `phase` is `fire` or `resolve`. A **unique index** on it plus INSERT-and-handle-conflict decides the winner. Only the winner proceeds. The loser does nothing.
- **Rationale**: the database is the only thing all replicas share, and a unique constraint is atomic on all three engines. A "look up then insert" check races.
- **Alternatives**: leader election or a distributed lock (new infrastructure, forbidden by the spec); in-memory dedupe (per replica, so it fails).
- **Note**: evaluation ticks are aligned, so `StartsAt` agrees across replicas. The sweeper also detects two runs for one instance and episode with `StartsAt` that differ by less than one evaluation interval and marks the later one failed ("duplicate") without sending, as a backstop. Both runs are only created when a replica restarts mid-episode with differing state, so the simulation test includes restarts.

## R4. Run state machine and single execution (FR-011, FR-012, SC-003)
- **Decision**: states `pending_approval → approved → running → succeeded|failed`, plus `rejected` and `expired`. Every transition is `UPDATE alert_response_run SET state=? WHERE id=? AND state=?` and the caller proceeds only if rows affected = 1. Whoever wins `approved → running` sends the request.
- **Rationale**: approve-vs-approve, approve-vs-expiry and approve-vs-reject races resolve in the database. Expiry is `pending_approval → expired` with the same guard.
- **Approvals**: unique index `(run_id, approver_user_id)`. A duplicate insert is mapped to "Already approved by you" (FR-013). Quorum is counted in the same transaction as the insert. The CAS to `approved` follows. Requester and permission are re-checked at approval time.
- **Restart mid-run**: a `running` run whose heartbeat is older than a threshold becomes `failed` with reason "interrupted". It is never re-sent.
- **Alternatives**: row locks with `SELECT FOR UPDATE` (not available on SQLite, so not portable).

## R5. Who executes
- **Decision**: the replica that wins the insert (automatic), receives the request (manual), or completes the quorum (approved) runs the request in a goroutine bounded by a worker semaphore. A sweeper on every replica handles expiry, interrupted runs and retention, using CAS so that overlapping sweepers are safe.
- **Rationale**: no leader needed; CAS makes extra sweepers harmless.

## R6. Dispatch hook
- **Decision**: after `ProcessEvalResults` computes state transitions (`state/manager.go`), the scheduler passes transitions with a rule that has attachments to a `Dispatcher` interface. Dispatch is asynchronous (bounded channel, non-blocking enqueue; on overflow the run is still inserted as `failed: queue full`). A nil dispatcher when the toggle is off means zero overhead.
- **Rationale**: keeps the state package free of the new package (interface defined by the consumer) and protects evaluation latency (SC-009).

## R7. Outbound HTTP and SSRF (FR-028, FR-029, FR-030)
- **Decision**: build the client from `httpclient.Provider`, using the same options as the webhook integration (proxy, TLS, timeout capped at 60 s). Add a dialer `Control` hook that checks the **resolved** IP, which also covers redirects and DNS rebinding. It always blocks cloud-metadata addresses (169.254.169.254, fd00:ec2::254, 100.100.100.200 and link-local ranges) and applies the instance's existing outbound allow/deny settings. Redirect policy: follow, and strip secure headers when the host changes (`CheckRedirect`).
- **URL templating guard**: render the URL from a parsed template. Label values are inserted only into path, query and fragment components, URL-escaped. A label cannot change scheme or host unless the author templated the host explicitly (detected on the raw template before rendering). The host is compared before and after rendering.
- **Body escaping**: for JSON bodies, expose a `json` function and render with the escape applied; reject output that does not parse as JSON when the content type is JSON (FR-032).
- **Retry**: automatic runs only, two retries at 1 s and 4 s on network error or 5xx. Retries update the same row's `attempts`.
- **Alternatives**: a plain `http.Client` (no resolved-IP check, bypassed by redirects and rebinding).
- **Open item for implementation**: confirm which existing outbound restriction setting webhook uses. If none applies, add `[unified_alerting.response_actions] outbound_allow_list` and document it.

## R8. Secrets and masking (FR-004, SC-004)
- **Decision**: secure header values are stored in an encrypted JSON blob using `secrets.Service`. The API returns `{"secure": true}` markers, and PUT accepts a marker meaning "keep". A single `Masker` is applied to the request snapshot at write time. Only the masked form is ever persisted in a run record, so no reader path can leak. The curl export uses the same masked form with `<SECRET:header-name>` placeholders. Logs and metrics never receive request headers. An automated scan test feeds a sentinel secret through every output.
- **Rationale**: masking at write time is safer than masking at read time (SC-004 is "zero occurrences").
- **Derived values**: a rendered header, URL or body containing a secure value is masked by substituting known secret values in the stored snapshot. Secure header values are also exposed to templates only as a placeholder in the snapshot.

## R9. Grafana actions and identity (FR-025, FR-026, FR-027)
- **Decision**: per-org service account `grafana-response-actions`, created lazily (idempotent `ensure`) via the `serviceaccounts` service. It gets a dedicated custom role holding only the permissions for the four operations (silence create, annotation create, rule update on the target rule's folder, plus read). Built-in operations call internal services directly under this identity, not the HTTP router. "Grafana API request" goes through the router with this identity's token-less internal context, so it is limited to the same permissions, and creating or editing it requires org Admin (checked in the API handler).
- **Silences from links** use the same identity. The comment records the responder per FR-023.
- **Alternatives**: running as the author (breaks when they leave); an Admin service account (privilege escalation, rejected in the spec).

## R10. Response links (FR-017–FR-024)
- **Decision**: link = base URL `<root>/alerting/respond` + query parameters `v, org, rule, fp, op, p (canonical-encoded parameters), exp, sig`. `sig` = HMAC-SHA256 over the canonical serialization of **all** fields except `sig`. The key is derived (HKDF) from the instance secret key under a dedicated purpose label. Expiry defaults to 7 days (configurable). Verification is constant-time.
- GET renders a SPA confirmation page only (no side effects, FR-018). POST `/api/alerting/respond/confirm` performs the operation. Run and Approve links are plain Grafana URLs behind the normal login.
- The server verifies on every request: signature, expiry, rule still exists, org setting for buttons, silence matcher safety (non-empty, not match-all, duration cap unless explicitly `long=1` inside the signature).
- Both endpoints are rate limited per IP and per link. Errors for unknown or invalid input are uniform to avoid existence oracle (FR-024).
- **Rationale**: the same key and algorithm approach exists in Grafana for other signed artifacts. A POST-only side effect defeats chat-app link preview bots.
- **Alternatives**: opaque stored tokens (requires storage, adds revocation but a new table); JWT (more surface, no need).

## R11. Acknowledgements (FR-037)
- **Decision**: `alert_response_ack` table. Timeline entries are merged into the instance's history view by the API. The actor is a user ID when logged in, or `unverified:<optional name>` when anonymous.

## R12. Notification integration (FR-016, FR-020)
- **Decision**: at send time the sender attaches per-alert signed links (ack, silence 1h/4h/24h, one run link per Manual action) under reserved hidden annotations (`__response_links__`, JSON). `ExtendedData` gains `ResponseLinks`. The webhook payload exposes `responseLinks`. A `responseLink` template function builds custom links. Buttons for Slack, Teams and email render from those links in `github.com/grafana/alerting`.
- **Rationale**: the receivers are owned by that module, so Grafana can only pass data to them; it cannot patch their layout.
- **Gating**: rules without attachments get no links (so existing notifications are byte-identical). Template preview supplies sample links.
- **Pending-approval notices** (FR-015) reuse the rule's contact points by sending a normal alert annotation payload with Approve/Reject login links.

## R13. Permissions (FR-021, FR-038)
- **Decision**: new RBAC actions `alert.response-actions:read|write|approve` and matching fixed roles; read for Viewer+, write for Editor+, approve for Admin by default. Manual run additionally requires rule read and Editor-level update access on the rule folder, evaluated through the existing ngalert authorization helpers. Run visibility follows the rule's current folder read access; runs for deleted rules are Admin-only. Test runs are visible only to the action author.

## R14. Settings and toggle
- **Decision**: toggle `alertingResponseActions` (`PublicPreview`, default false). Settings under `[unified_alerting.response_actions]`: `enabled`, `retention` (30d), `max_runs_per_minute` (60), `link_validity` (7d), `max_silence_duration` (24h), `worker_count`. The approval expiry is fixed at 2 h. Org-level "response buttons off" is stored in the org's alerting settings (existing admin configuration store) as a boolean.

## R15. Observability (FR-041)
- **Decision**: counters `grafana_alerting_response_runs_total{type,trigger,state}`, histogram `..._run_duration_seconds{type}`, `..._approvals_total{decision}`, `..._link_uses_total{operation}`. One structured log line per run, with no secrets and no header values. Usage stats are registered with `usagestats` (actions per type, attachments per mode, share of runs from links).

## R16. Frontend approach
- **Decision**: RTK Query slice in the feature folder. Editor and library are standard Grafana form components (`react-hook-form`, `@grafana/ui`). Rule editor gets a new step behind the toggle and only for Grafana-managed rules. The respond page is a chromeless public route that calls POST confirm. All strings go through `t()`. Selectors use `@grafana/e2e-selectors`.

## R17. Testing strategy
- Go unit tests for templating, masking, SSRF, signing and state machine. Integration tests (`TestIntegration*`, SQL matrix) for unique-key dispatch, concurrent approvals and expiry races, and a 1,000-episode three-replica simulation. Time handled with `synctest`. Frontend tests per the `frontend-testing-strategy` skill.
