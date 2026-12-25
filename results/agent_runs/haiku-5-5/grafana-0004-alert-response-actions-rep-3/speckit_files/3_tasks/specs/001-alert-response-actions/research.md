# Research: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` markers remained in the Technical Context. The spec's Assumptions already decide the product questions (preset gallery, Teams open-URL links only, run-on-resolve off by default, rule-detail last status). The decisions below cover technical choices. Each one was made without a human reviewer, as the operator asked, and is recorded here so it can be overridden.

Repository facts used below were checked in the working tree: `go.mod` (Go 1.27), `.nvmrc` (Node v26.13.0), `pkg/services/ngalert/schedule/alert_rule.go` (`ProcessEvalResults` call and send callback), `pkg/services/ngalert/state/manager.go` (`Sender`, `StateTransitions`), `pkg/services/ngalert/state/state.go` (`transition`, Normal-from-Alerting rule), `pkg/services/ngalert/models/instance.go` (`FiredAt`), `pkg/services/sqlstore/migrations/ualert/` (migrations), `pkg/services/ngalert/notifier/silence_svc.go` (`SilenceService`), `pkg/services/ngalert/notifier/crypto.go` (`Encrypt`), `pkg/services/ngalert/notifier/templates.go`, `pkg/services/featuremgmt/toggles_gen.csv`, `pkg/setting/setting.go` (`SecretKey`), `pkg/services/accesscontrol/fixedrolesloader.go`, `e2e-playwright/alerting-suite/`.

Not yet verified in code (they are tasks for the first implementation phase, not assumptions the plan relies on): the exact location of the webhook integration's HTTP client (it sits in the Alertmanager integrations; `contact_points.go` defines its settings), the exact registration point for the alerting fixed roles, and the Playwright fixture for an unauthenticated visitor.

---

## Decision 1: Trigger automatic runs from the existing state transition path

- **Decision**: Call the response-actions engine from the `ProcessEvalResults` callback in `pkg/services/ngalert/schedule/alert_rule.go`, once per state change. Use `StateTransitions` to detect "Normal to Alerting" (start of a firing episode) and, for Run on resolve, "Alerting to Normal".
- **Rationale**: The transition is already computed once per evaluation on each instance, and the spec says the feature depends on transitions and does not change their semantics. Hooking there reuses the existing evaluation pipeline with no new scheduler.
- **Alternatives considered**: Hook the notification sender (`a.send`). Rejected because the sender only runs for states that send notifications, so it would miss Run on resolve and silenced alerts. A separate poller over `alert_instance`. Rejected because it adds a second source of truth and a delay.

## Decision 2: Dedupe automatic runs with a unique key in the database

- **Decision**: Each automatic run has the key (`org_id`, `attachment_id`, `instance_labels_hash`, `episode_started_at`), where `episode_started_at` is the instance's `alert_instance.fired_at` at the Normal-to-Alerting transition. A unique index on that key makes the insert idempotent. The first instance to insert wins, and the others get a conflict and do nothing.
- **Rationale**: Gives FR-008 and SC-002 (exactly one run per firing episode, across instances and evaluations) with no leader and no cache (FR-044, FR-045). `fired_at` already exists (migration `state_firedat_mig.go`), so a new firing episode gets a new key, as FR-008 requires.
- **Alternatives considered**: Timestamp of evaluation. Rejected because each instance sees a different one. A random episode UUID stored in memory. Rejected because it is not shared across instances.

## Decision 3: Runs are a durable queue claimed by every instance

- **Decision**: New runs start in state `queued` (automatic) or `pending_approval` (approval required). Every Grafana instance runs one dispatcher loop, on a fixed interval, that claims due runs with a conditional `UPDATE ... WHERE state = 'queued' AND (claimed_until IS NULL OR claimed_until < now)`, and sets a lease (`claimed_until = now + 2 minutes`). Only the instance that updates the row executes it. Retries are scheduled through `next_attempt_at`.
- **Rationale**: Gives retry (FR-028) and on-demand dispatch without a separate worker or leader (FR-044). Conditional updates work the same on SQLite, MySQL and PostgreSQL.
- **Alternatives considered**: Execute synchronously in the evaluation goroutine. Rejected because a slow target would delay rule evaluation. In-memory queue. Rejected because it loses runs on restart. Leader-only dispatcher. Rejected by FR-044.

## Decision 4: Approval expiry is checked lazily and by the dispatcher

- **Decision**: A pending run has `expires_at = requested_at + 2h`. Any approve attempt after `expires_at` moves the run to `expired` and refuses the approval (spec Story 4, scenario 8). The dispatcher also sweeps pending runs past `expires_at` into `expired` so that lists are accurate.
- **Rationale**: Satisfies "MUST NOT execute after it expires" without relying on the sweep's timing. Timing tests use `testing/synctest`.
- **Alternatives considered**: A timer per run. Rejected because timers are lost on restart and do not work across instances.

## Decision 5: Quorum and double-approval correctness

- **Decision**: Each approval is one row with a unique key (`run_id`, `approver_key`). Quorum is checked after insert inside the same transaction by counting approvals, and the transition to `queued` is a conditional update (`WHERE state = 'pending_approval'`). A second approval attempt by the same approver returns "Already approved by you" with no error (FR-014). Approvals from Slack and then Grafana share `approver_key` when they refer to the same user, so they are treated as the same approval.
- **Rationale**: Handles the spec edge case of two simultaneous approvals: the quorum is counted correctly and the action runs once, because only one conditional update succeeds.
- **Alternatives considered**: Count in a row column with `UPDATE count = count + 1`. Rejected because it cannot tell apart repeated approvals by the same person.

## Decision 6: Response links are HMAC-SHA256 signed with the instance secret key

- **Decision**: A link carries `org`, `rule_uid`, `instance_key` (hash of the labels), `operation` (acknowledge, silence, run, approve), the operation parameters (duration, scope, matchers, comment, action, run id) and a signature. The signature is HMAC-SHA256 over a canonical encoding, using a key derived from `cfg.SecretKey` with a fixed purpose label. Verification uses `hmac.Equal`. Links have no expiry, because the spec says they stay usable while the rule exists. Organisation admins can disable response buttons (FR-025), which makes every link return a "disabled" message.
- **Rationale**: Gives FR-018 (tamper-evident) without a new secret. The spec's Assumptions say the instance signing key is reused. A GET only shows the confirmation page, and a state change needs a POST with the same signature (FR-019, Story 1 scenario 5, so link previews cannot change state).
- **Alternatives considered**: A per-link random token stored in the database. Rejected because it adds a lookup and a table without making the link any more tamper-evident. JWT. Rejected as a new dependency for no gain.

## Decision 7: Grafana API request runs as the dedicated Alerting actions identity (open risk)

- **Decision**: For preview, implement the PRD behaviour (FR-030): a dedicated service account per organisation, named for alerting actions, with the Admin role, created on first use. Grafana API requests are sent through the internal router with that identity, not the requester's token. The spec's Assumptions flag that any Editor can author such a request. This plan does not narrow it.
- **Rationale**: The spec and PRD require it, and changing it would contradict FR-030. The preview is opt-in behind the toggle.
- **GA gate**: An Access Control review must confirm or narrow this before the toggle defaults to on in 13.5. The options are (a) restrict Grafana API request operations to a fixed-role approver, or (b) limit allowed paths. This plan does not choose between them.
- **Alternatives considered**: Run as the requester. Rejected by FR-030. Narrow it now. Rejected because it contradicts the PRD and would need a product decision the spec leaves open.

## Decision 8: Secure values use the existing alerting secret encryption

- **Decision**: Secure header values are encrypted with the existing alerting crypto service (`pkg/services/ngalert/notifier/crypto.go`, `Encrypt`), the same mechanism used for contact point secure settings. Only a "set" marker is returned by any interface (FR-004). Values are masked in run records and curl output (FR-038).
- **Rationale**: Reuses existing encryption and key management (Assumptions: "encrypted secure-value storage is reused").
- **Alternatives considered**: New encryption envelope. Rejected as duplicated effort.

## Decision 9: HTTP targets reuse the webhook client's settings, with no shell execution

- **Decision**: HTTP actions use an outbound client configured like the webhook contact point client (proxy, TLS settings, default redirect limit), with a per-action timeout capped at 60 seconds (FR-002). Redirects are followed and the final URL is recorded (spec edge case). Templates are rendered with `text/template` using `missingkey=error`; a missing value fails the run before any request is sent (FR-031). No command, shell or process is started (FR-033).
- **Rationale**: Matches the Assumptions ("webhook client's proxy, TLS and timeout behaviour are reused") and FR-033.
- **Alternatives considered**: A new HTTP client. Rejected because it would not inherit the operator's proxy and TLS settings.

## Decision 10: Rate limit is counted in the database

- **Decision**: The per-organisation limit (default 60 executions per minute) counts runs whose `started_at` is within the last 60 seconds for that organisation, using an index on (`org_id`, `started_at`). Runs above the limit are recorded as `failed` with error "rate limited" (FR-032).
- **Rationale**: Works across instances without a shared cache (FR-044). One indexed count per dispatch is cheap at this limit.
- **Alternatives considered**: An in-process token bucket per instance. Rejected because a cluster would exceed the limit by a factor of the instance count, and the spec requires the limit to apply across all instances (edge case "many instances fire at once").

## Decision 11: Acknowledgements and silences are recorded on the existing alert timeline

- **Decision**: An acknowledgement is stored once per (instance, actor) in `alert_response_ack` and also written as a state-history annotation through the existing annotation historian (`pkg/services/ngalert/state/historian/annotation_store.go`), so it appears on the alert instance timeline. Silences are created with the existing `SilenceService`. Chat-only actors get a synthetic identity that carries the chat display name (Assumptions: "chat-only actors are recorded by chat display name").
- **Rationale**: Reuses the existing timeline and silence code (FR-022, Story 1 scenario 4). The silence service already enforces limits and access control, which the link flow needs.
- **Alternatives considered**: Store acknowledgements only in the new table. Rejected because the timeline would not show them.

## Decision 12: Feature toggle and rollout

- **Decision**: Add `alertingResponseActions` to `pkg/services/featuremgmt/toggles_gen.csv` with stage `preview`, owner `@grafana/alerting-squad`, `requiresDevMode=false`, `RequiresRestart=false`, `FrontendOnly=false`, and run `make gen-feature-toggles`. Default is off in 13.3 and on in 13.5 (FR-046). All backend entry points check the toggle, and the frontend hides the feature when it is off.
- **Rationale**: Matches FR-046 and the repository's toggle process.
- **Alternatives considered**: A separate `unified_alerting` config switch. Rejected because the spec names the toggle.

## Decision 13: Notification template helper and webhook payload

- **Decision**: Add a `responseLink` function to the notification template function map (`pkg/services/ngalert/notifier/templates.go`), taking an operation and named parameters (duration, scope, matchers, comment). Built-in Slack, Teams and email templates call the same helper. Webhook payloads gain a `responseLinks` object with the keys in FR-023. Template preview renders links against sample data (FR-024).
- **Rationale**: Reuses the existing notification template pipeline, so custom templates get the same links (FR-020).
- **Alternatives considered**: Link strings built in each integration. Rejected because custom templates could not reuse them.

## Decision 14: Attachments through the existing rule APIs

- **Decision**: Expose attachments in the legacy ruler API (`pkg/services/ngalert/api/api_ruler.go`, `lotex_ruler.go`) and in the Grafana-managed rule resource (`apps/alerting/rules`) as a follow-up. The first PR set uses the ruler path (FR-048). Attachment rows follow the rule version so that a rule edit keeps the attachment and a deleted rule stops its future runs (edge case).
- **Rationale**: Provisioning and IaC tools already use these paths (FR-048). Keeping the `apps/alerting/rules` change out of the first PR set limits its size.
- **Alternatives considered**: New dedicated attachments API only. Rejected because it breaks FR-048.

## Decision 15: Metrics and logs

- **Decision**: Register metrics once in `pkg/services/ngalert/metrics` (or the `responseactions` package if the package-local pattern is used there). Labels: `type`, `trigger`, `state`, `decision`, `operation`. Do not label by organisation, rule or action, to keep cardinality low (per `contribute/backend/instrumentation.md`). Each completed run writes one structured log line with organisation, rule, action, run, trigger, state and duration (FR-050).
- **Rationale**: Meets FR-049 and FR-050 and the repository's metric rules.
- **Alternatives considered**: Per-rule labels. Rejected for cardinality.

## Decision 16: Retention

- **Decision**: The dispatcher also runs a retention pass that deletes runs (and their approvals and acks) older than the configured retention (default 30 days, FR-037), in batches, once per hour per instance. Deletes are idempotent, so running on several instances is safe.
- **Rationale**: No extra worker (FR-044).
- **Alternatives considered**: A database job. Rejected because it is not portable across the three supported databases.

---

## Summary of open items

| Item | Owner | Blocks |
|------|-------|--------|
| Elevated Grafana API request identity (Decision 7) | Access Control review | GA (13.5), not the preview |
| Locate webhook HTTP client and fixed-role registration (Research notes above) | Implementation | First backend PR |
| Playwright fixture for an unauthenticated visitor on the confirmation page | Implementation | First E2E PR |
