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
| Webhook HTTP client (T006, located): `github.com/grafana/alerting/receivers/webhook/v1/webhook.go` in the `github.com/grafana/alerting` module (Grafana side: `pkg/services/ngalert/api/tooling/definitions/contact_points.go`, `WebhookIntegration`) | Implementation | Resolved |
| Fixed-role registration (T006, located): role declarations and `FixedRoleRegistrations()` in `pkg/services/ngalert/accesscontrol/roles.go`, declared through `DeclareFixedRoles` in `pkg/services/ngalert/ngalert.go`. `pkg/services/accesscontrol/fixedrolesloader.go` only loads the registrations and declares none | Implementation | Resolved |
| Default notification templates (T006, located): `github.com/grafana/alerting/templates/default_template.go` (`DefaultTemplate`). Grafana consumer: `pkg/registry/apps/alerting/notifications/templategroup/legacy_storage.go`. No default template file exists under `pkg/services/ngalert/notifier/` | Implementation | Resolved |
| Playwright unauthenticated project (T006, located): `playwright.config.ts` project `unauthenticated` (testDir `e2e-playwright/unauthenticated`). The authenticated default fixture is `e2e-playwright/alerting-suite/fixtures.ts` | Implementation | Resolved |
| Playwright fixture for an unauthenticated visitor on the confirmation page | Implementation | First E2E PR |

## Implementation decisions

Recorded by the implementer of Phase 1 and Phase 2 (tasks T001 to T022). Each one overrides the text above where they differ. Open them for review before the backend PR.

- **Toggle name (T001).** The flag is `alerting.responseActions`, not `alertingResponseActions`. The registry test `verifyFlagName` requires `component.flagName` for every flag that is not a legacy flag, and the repo convention for new flags is the same. Spec text, quickstart and the frontend use the name `alerting.responseActions`. The flag is `preview`, owner `@grafana/alerting-squad`, default `false`, with Go and React generation. Generated by `make gen-feature-toggles`.
- **Settings reader (T002, T003).** `[unified_alerting.response_actions]` is read into `setting.UnifiedAlertingResponseActionsSettings` (field `ResponseActions`). Validation refuses a non-positive `dispatch_interval`, `lease_duration` or `rate_limit_per_minute`, because a zero interval would stop the dispatcher or the limit would block every run.
- **Frontend folders (T005) not created.** This phase excludes `public/app/`, so T005 is left open for the frontend PR.
- **Service wiring (T020).** `responseactions.NewService` is called from `ngalert` init, right after `MultiOrgAlertmanager` is built, because the crypto service that secure values need is created there. This follows the existing pattern for ngalert sub-services. `ngalert.ProvideService` keeps its signature, so `pkg/server/wire.go` and `make gen-go` are not needed. The API reads the service from the new `API.ResponseActions` field.
- **Roles (T018).** The three fixed roles (`alerting.response-actions:reader`, `:writer`, `:approver`) are declared in `pkg/services/ngalert/accesscontrol/roles.go` and added to `FixedRoleRegistrations()`, following the other alerting roles. The actions `alert.response-actions:read|write|approve` are in `pkg/services/accesscontrol/models.go`. Reader is granted to Viewer, writer to Editor, and approver has no default grant. The two snapshot files under `pkg/services/ngalert/accesscontrol/testdata/` were regenerated by the test's update path. The diff is additions only.
- **Migrations (T007, T008).** Tables are created by `ualert.AddResponseActionsTables`, registered last in `migrations.go`. Deviations from data-model.md, all to keep the schema portable:
  - The `trigger` column is named `trigger_type`, because TRIGGER is a reserved word in MySQL.
  - The unique index on `alert_response_run(org_id, attachment_id, instance_key, episode_started_at, phase)` and on the ack table is named explicitly (`episode`, `episode_actor`), because the generated names exceed MySQL's 64-character identifier limit.
  - `alert_response_attachment(org_id, rule_uid, action_id, mode)` is a plain index, not unique. Soft-deleted rows would otherwise block re-attaching. The store must enforce uniqueness for rows with `deleted_at IS NULL` (later story).
  - The golden file `testdata/migration_ids.txt` was regenerated with the documented `-update-golden` command. The file has the git skip-worktree bit set in this checkout (`git ls-files -v` shows `S`), so `git status` does not show it. Clear that bit before committing, or the new IDs are not committed.
- **Foreign keys.** None are created, matching the other ualert tables. Deletion cascades are done in the store.
- **Store (T011, T012).** `responseactions.Store` uses `db.DB` with `InTransaction` and `WithDbSession`. Secure values are encrypted with `secrets.WithoutScope()` through the `SecureValueEncrypter` interface, which `notifier.Crypto` satisfies. Read paths return only header names. `UpdateActionCommand.SecureHeaders`: nil keeps the stored values, a non-nil map replaces all of them, and an empty map removes them.
- **Deleted names stay reserved.** The unique indexes cover soft-deleted rows, so a deleted action keeps its name and UID. Run records reference the action UID, so history stays valid.
- **Optimistic version.** Update and delete compare `version`, and the UPDATE includes `WHERE version = ?`. A zero-row result is `ErrActionVersionConflict`.
- **Links (T015).** Link format is as in contracts/response-links.md, with the key derived as `HMAC-SHA256(security.secret_key, "alerting.response-links.v1")`. Payloads and signatures are unpadded base64url. Verification order: decode, `hmac.Equal` over the exact payload bytes, key-set check against the allowed fields for the operation, then the canonical re-encode must match the bytes.
- **Contract addition: `op` in the signed payload.** Every link carries `op` (the operation) in `p`. Without it, an acknowledge link could be replayed on the silence path, because both require `instance` and `episode`. `contracts/response-links.md` has the new row.
- **Gates (T017).** `responseactions.Enabled(ctx, features, cfg)` checks `cfg.Enabled` and `features.IsEnabled(ctx, featuremgmt.FlagAlertingResponseActions)`. The deprecated `IsEnabledGlobally` is not used.
- **Organisation buttons override.** `data-model.md` defines only the operator default. Persistence of the per-organisation override is deferred to the org-settings story. `ButtonsEnabled(operatorDefault, orgOverride *bool)` is the gate and already has the override semantics.
- **Route gate (T021).** The `/api/alerting/response-actions` group has a gate middleware registered before `ReqSignedIn`, so every route answers 404 while the feature is off, without an auth response. A middleware that writes a response ends the chain in `pkg/web`. The GET and POST stubs return 501 until the library handlers land.
- **Metrics (T019).** Four metrics in `pkg/services/ngalert/metrics/response_actions.go`, with full names in the `Name` field as `contribute/backend/instrumentation.md` asks: `grafana_alerting_response_action_runs_total{type,trigger,state}`, `grafana_alerting_response_action_run_duration_seconds{type}`, `grafana_alerting_response_action_approval_decisions_total{decision}`, `grafana_alerting_response_link_uses_total{operation}`. None carries an organisation, rule or action label.
- **Tests.** The state-machine test checks every pair of states, so each documented transition and every other pair is covered. `TestIntegrationResponseActionsStore` runs on SQLite here. MySQL and PostgreSQL runs are still needed in CI, with `make test-go-integration-postgres`, before merge.

Recorded by the implementer of Phase 3 and 4 (US1 and US2, backend only; tasks T023 to T062). Each one overrides the text above where they differ.

- **Transition source (T050, T051).** The engine is called from `alertRule.queueResponseActions` in `pkg/services/ngalert/schedule/alert_rule.go`, using the transitions that `ProcessEvalResults` returns, not the send callback. The send callback runs only for states that are sent, so it would miss resolves. Fire is an instance entering Alerting from any other state. Resolve is Alerting to Normal. The episode start is `State.FiredAt`, which the state keeps after resolve. `pkg/services/ngalert/state/manager.go` is unchanged, so the detection lives in the scheduler, not in the state manager as T050 says.
- **Hook plumbing.** `responseactions.Service` reaches the scheduler through `SchedulerCfg.ResponseActions`, then `newRuleFactory` and `newAlertRule` (one trailing parameter each). Tests pass nil. The collaborators that are built after the crypto service are set in `ngalert.go`: `Silences` (the MultiOrgAlertmanager), `Timeline` (the annotation repository) and `SetExternalURL`. No Wire provider changed, so `make gen-go` was not needed.
- **Dispatcher (T052).** Every instance runs `Service.Run` on `dispatch_interval`, from the `ngalert` errgroup. A pass fails stale running runs, then claims due queued runs with a conditional update (`state = 'queued' AND (claimed_until IS NULL OR claimed_until < now)`). Only the winner executes. Deviation: a running run whose lease expired is failed, not re-queued, because the request may already have reached the target. The state machine has no route from running back to running.
- **Retry (T058).** Only automatic runs, only on a network error or 5xx, while `attempts < 3`. The backoff is 5 s, then 10 s (`retryBaseBackoff * 2^(attempt-1)`). `attempts` is incremented on claim.
- **Rate limit (T059).** Checked per due run before the claim, counting runs with `started_at` in the last 60 s for that organisation. An excess run moves from queued to failed with "rate limited" and is never started.
- **Dedupe (T038, FR-008).** `InsertRun` returns the existing run, with no error, when the automatic key already exists, found by the same five columns. Manual runs have NULL key columns and are not deduped.
- **Action version and definition.** The run records the action version at request time. Execution uses the action's current definition at dispatch time. The version used at execution is not stored separately.
- **Grafana operation runs (T096, T102).** An action of type `grafana_operation` fails at dispatch with "no executor is available" until the US6 executors exist.
- **Approval-required automatic runs.** They are inserted as `pending_approval` with `expires_at`. The dispatcher ignores them. Approval, quorum and the expiry sweep are US4 (T079 to T081) and are not implemented.
- **Execution context (T053).** The template data (labels, annotations, values, rule UID and title, inputs, external URL) is captured in `alert_response_run.context` when the run is requested. Execution renders from that copy with `missingkey=error`, so a resolved instance does not change a queued run.
- **Snapshot before send (T055).** The masked request snapshot is written before `Do` is called. If the write fails, nothing is sent.
- **HTTP client (T054, not complete).** The executor uses a clone of `http.DefaultTransport`, which honours the environment proxy and the default TLS settings, follows redirects, and caps the timeout at 60 s (default 10 s). It does not reuse the alerting module's HTTP client (`github.com/grafana/alerting/http`), because that client needs config wiring that is not in this phase. T054 stays open for that reason.
- **Timeline writes (T029, T062).** Acknowledgements and run outcomes are written with `annotations.Repository.SaveMany`, with `AlertUID`, `OrgID`, `Epoch`, a `response-action` tag and `data.responseAction`. Run annotations are written only for runs that carry instance labels.
- **Link pages (T031 to T033).** They are served at `/alerting/response/{operation}`, outside `/api`, behind the same feature gate and with no login. GET renders the page and changes nothing. POST confirms and re-verifies the signature. `html/template` escapes every value. `run` and `approve` links answer 404 on this route until US3 and US4.
- **Silence creation (T030).** Link silences call `MultiOrgAlertmanager.CreateSilence` directly, not `SilenceService`. `SilenceService` needs a user with folder access, and an anonymous visitor has none. The signed link is the authorisation (FR-018). `CreatedBy` is the actor's name. Length limits from `SilenceService.validateSilenceLimits` are not applied here, and that needs review. Any positive Go duration is accepted, and the default is 1 h.
- **Unauthenticated actor (T031, T028).** A visitor with no session types a name (required, at most 190 characters). The actor key is `link:<name>` and the channel is `link`. The link does not say which chat channel it came from. `link` is added to `ValidAckChannel`, which the data model does not list. Signed-in users are recorded by Grafana UID on channel `grafana`.
- **Instance lookup (T033).** The link carries the hash of the labels. It is matched against the rule's current instances in the state cache. If no instance matches, the page answers 404 "The alert instance for this link was not found. Nothing was changed." This message is not in the contract's error table.
- **Acknowledgement idempotency (T024).** `InsertAcknowledgement` returns `inserted = false` on a repeat. The second press returns success with "You already acknowledged this alert" and writes no timeline entry.
- **Buttons gate.** Only the operator default is read (`ButtonsEnabled(default, nil)`). The per-organisation override is still not persisted, as decided above.
- **Link metric (T036).** `grafana_alerting_response_link_uses_total{operation}` is incremented on each successful POST, including a repeat acknowledgement. Refusals are not counted.
- **ResponseLinks and templates (T034, T035, T110 to T112).** `notifier.BuildResponseLinks` builds the signed links. The template data type and the default Slack, Teams and email templates live in `github.com/grafana/alerting`, not in this repository. The template buttons (T035) and the `responseLink` helper (T110, T111) cannot be added here, so they stay open. T034 is done as a builder with a test, and nothing calls it yet.
- **Rule deletion (T048).** `store/rules` `DeleteAlertRulesByUID` soft-deletes the rule's attachments in the same transaction, through `responseactions.SoftDeleteRuleAttachments`. Restoring a rule from the trash does not restore its attachments. Rule edits keep attachments because the attachment rows are keyed by rule UID, not by rule version.
- **Test clock (T037, T039, T042).** The DB-backed engine, retry and rate-limit tests use an injected fake clock, not `testing/synctest`. A synctest bubble does not fit the SQL connection pool. `synctest` is used where it fits: the retry backoff function, and the silence duration checks (T025), which the task asks for explicitly.
- **Lotex ruler (T047).** `lotex_ruler.go` proxies data-source-managed rules and has no Grafana-managed fields, so it is unchanged.
- **Ruler attachments (T043, T047).** The ruler field is `grafana_alert.response_actions` (`response_actions` in JSON). Each attachment uses the keys `uid`, `action`, `mode`, `runOnResolve` and `inputs`. Write path: `RoutePostNameRulesConfig` validates every list before save, and `updateAlertRulesInGroup` writes the lists after save. Read path: the three Grafana group GET handlers fill the field, one store query per rule.
- **Ruler feature gate.** A list sent while the feature is off returns 400 "response actions are not enabled". An absent list changes nothing. Reads omit the field when the feature is off or the rule has no attachments.
- **Ruler list semantics.** An absent list leaves attachments unchanged. An empty list removes them all. A `uid` that is not on the rule is refused before save.
- **New-rule UIDs in the ruler write.** The attachment write maps saved rules by index, relying on `ValidateRuleGroup` keeping one entry per posted rule and the insert writing the generated UID back through the same pointer. A mismatch returns 500 after the rules are saved. A test that posts a group over HTTP would confirm this and is not yet written.
- **Ruler write is not atomic (risk).** Attachments are written after the rule save, in a separate transaction. Pre-save validation makes a failure unlikely, but a failure would leave the rules saved without their attachments. Moving the write into `performUpdateAlertRules` would fix this.
- **Ruler read cost.** One `ListRuleAttachments` call per rule. A batched store method would reduce this.
- **Not covered by the ruler.** `RouteGetRuleByUID`, the deleted-rule listing and generated swagger (`tooling/api.json` and `spec.json`) do not carry `response_actions` yet. Swagger regeneration is part of T119.

### Phases 5 to 9 (US3 to US7), backend

- **Manual and link runs need writer rights and instance read (FR-041).** A manual run requires the action write permission plus read on the rule's folder instances. FR-039 restricts viewers as specified.
- **Run and approve links.** A signed-out GET redirects to login. A signed-in GET renders a confirmation page and changes no state. Only a POST performs the action. The `op` is part of the signed payload, so changing it invalidates the link.
- **Quorum by conditional transitions.** Approval moves pending to approved, then approved to queued, each as a conditional update. A crash between steps can leave a run in `approved` (risk). Approvals count distinct approvers; the requester is refused; a repeated approval returns "Already approved by you" with no error and the current count.
- **Approver channel.** Only the `grafana` channel is recorded. The repo has no chat identity store, so the chat mapping in T083 is vacuous for now.
- **Expiry boundary tested with synctest.** The approval expiry boundary test uses `testing/synctest`. Expired runs are never executed.
- **Retention test uses an injected clock.** The DB pool does not fit a synctest bubble (see Decision 16), so `retention_test.go` uses a fake clock instead.
- **Test endpoint.** The test-trigger run bypasses approval and the request rate limit.
- **Rate limit.** The API-level limit counts requested runs on `requested_at`, which has no index (risk). Dispatch counts started runs on `started_at`.
- **Timeout.** A timeout of 0 means the default of 10 seconds. Negative values or values over 60 are refused.
- **Buttons override.** The org-level buttons setting is stored in kvstore (namespace `alerting.response-actions`, key `buttons-enabled`), not in a migration. It gates link handling.
- **Deleting an action** marks its queued and pending runs `failed` with `ErrorActionDeleted` (T084).
- **pause_rule** updates through `ng.ruleStore` directly, following the existing pattern for rule writes from within ngalert.
- **grafana_api_request (open, T102 partial).** The executor takes an injected `GrafanaAPIRequester`. Production does not wire it yet, because the dedicated Alerting actions identity (Decision 7) is not created. The GA access-control gate (T123) stays open.
- **Response link helper.** `ResponseLinkFunc` is implemented and tested, but it is not yet registered in the external template FuncMap. Notification templates live in `github.com/grafana/alerting`.
- **Blocked on external templates and webhook (T035, T108 to T113).** These need changes in `github.com/grafana/alerting`, which this repo does not contain.
- **Not verified:** the DB matrix (T114), swagger (T119), lint (T121), quickstart e2e (T122).

### Frontend (T005, T044, T063, T064, T067, T073, T078, T085, T089, T098, T105, T106)

Recorded by the implementer of the frontend tasks. Each one overrides the text above where they differ.

- **Hand-written RTK endpoints (T063).** `api/responseActionsApi.ts` injects endpoints into `alertingApi`. `@grafana/api-clients` has no client for `/api/alerting/response-actions`, so AGENTS.md's generated-client rule cannot be followed yet. Replace the file with the generated client when one exists.
- **Cache tags.** `ResponseActions` and `ResponseActionRuns` are added to the shared `alertingApi` tag types.
- **Feature gate (T064).** The rule form reads `useFlagAlertingResponseActions()` from `@grafana/runtime/internal` and mounts the step only when it is on, for Grafana-managed alerting rules. `config.featureToggles` is not read (lint rule `no-config-feature-toggles`).
- **Attachment payload (T064).** `response_actions` is sent only when `RuleFormValues.responseActions` is defined. The parser sets it only when the ruler response has the field, so a flag-off form never sends it (the backend refuses a list while the flag is off). An empty array is sent when the user removes every attachment, which clears them. The payload builder does not read the flag.
- **Step number.** The step is numbered 7, after Notifications (5) and Annotations (6).
- **Run on resolve** is off for new attachments. Mode defaults to Automatic. A required action input blocks submit with "<name> is required".
- **Permissions (T067, T085, T105).** `response-actions/usePermissions.ts` reads `contextSrv.hasPermission` directly. `useAbilities` is kept for rule abilities. Manual runs need action write and instance read, matching the backend (FR-041). Approve needs the approve permission, and the approver is not checked against the requester in the UI (the backend refuses it, 403).
- **Secure headers (T105).** Stored headers show the `<secure>` marker and never a value. Changing any secure header (add, remove, or re-enter) sends the whole map, so every remaining value must be entered again. An unchanged form sends no `secureHeaders`, which keeps the stored values (contract: nil keeps).
- **Action editor scope.** The editor edits name, description, method, URL, body, timeout, approval and secure headers. Action inputs and plain headers are not editable yet. They round-trip unchanged, so a save does not erase them.
- **Delete flow (T106).** The first delete is sent without `confirmAttachedRules`. A 409 opens a dialog with the attached rule count, and only its confirm button sends `confirmAttachedRules=true`. The default error toast is off for this mutation, so the dialog is the only message.
- **Pending approval.** The quorum comes from the action, because the run summary does not carry it. After an approve or reject the response's state, count and message replace the fetched run, so "Already approved by you" shows with the unchanged count.
- **Copy as curl (T089).** The curl text is fetched with the run and copied from the button, which stays disabled until the text loads.
- **Barrel files (T005).** The four `index.ts` entry points disable `no-barrel-files` at file level. T005 asks for them, and the rule is otherwise a lint failure.
- **i18n.** Every user-visible string uses `t()` with a `alerting.response-actions.*` key. Count-based plurals avoid the `count` key (rule `t-plural-defaults`). The locale JSON is not regenerated here, so `make i18n-extract` is still needed before merge.
- **Not routed.** `ActionsLibrary`, `RunConfirm` and `RunDetail` are components without a page route or navigation entry. The run-link redirect target (T073) and the library page need a route, which is not added here.
- **Open frontend tasks.** T072 (run action menu on the alert list and instance view), T073 (run-link confirmation page route), T093 (rule Runs tab and library-wide run list), T094 (run records on the instance timeline) are not built. The first three need a route or a view change in components outside this slice.
- **No new mock helpers.** Handlers are declared in each test with MSW, not added to `mockApi.ts`. TESTING.md asks for helpers when several tests share a mock. Shared helpers are the next step if a second suite needs them.
- **Preset gallery and recipes (T120).** No preset gallery ships in the public preview, as the spec's Assumptions record. The integration recipes for AWX, Rundeck, Jenkins, GitHub dispatch, Kubernetes and Argo Workflows are documentation only, in `docs/sources/alerting/guides/response-action-recipes.md`. No existing alerting page covers response actions, so a new page was added to the existing Guides section, using its auto-listed `weight` pattern. Each recipe uses only HTTP fields that the executor supports (method, URL, headers, secure headers, body, accepted codes, timeout), with `<secure>` placeholders for credentials and no shell commands (FR-033).
- **Template escaping in recipes (T120).** The executor's `text/template` has no JSON encoder, so the page warns that label values with quotes or backslashes break JSON bodies and recommends `urlquery` for URL parameters. A fix (a JSON-escape template function) is a backend change and is not made here.

### E2E for response links (T027)

- **Unauthenticated fixture.** The `alerting` project is `withAuth`, so its default context carries the admin storage state. The spec clears it with `test.use({ storageState: { cookies: [], origins: [] } })`, the pattern `dashboards-suite/dashboard-timepicker.spec.ts` uses. The separate `unauthenticated` project in `playwright.config.ts` was not used, because the spec belongs in `alerting-suite/` as T027 says. The alerting fixtures in `alerting-suite/fixtures.ts` are not needed, since the spec seeds nothing.
- **Seeded link, not a fake signature.** No endpoint returns a signed link. `notifier.BuildResponseLinks` has no production caller yet (only its own test), so an API-created rule cannot yield a link. The spec reads `E2E_RESPONSE_SILENCE_LINK` and skips with a reason when it is unset. The link must be a 4h, instance-scope silence for a firing instance. The spec does not compute the HMAC, because that would duplicate the signing key in the test.
- **Silence verification.** The silence is checked through the admin Alertmanager API (`/api/alertmanager/grafana/api/v2/silences`), filtered by `createdBy` set to a per-test visitor name. The test deletes the silence it created. The GET test expects no silence under that name.
- **Feature flag.** The spec sets `openFeature.flags['alerting.responseActions']`, the registry name from `featuremgmt/registry.go`.
- **Not covered.** Acknowledge (Story 1 scenario 4), the chat-link preview check (scenario 5) and the validity of the link itself. Each needs its own seeded link.
- **Not run.** The spec was linted (eslint and prettier clean) and not run against a Grafana instance.

### Frontend, run surfaces (T072, T073, T093, T094)

Recorded by the implementer of the run-surface frontend tasks. Each one overrides the text above where they differ.

- **Run-link redirect target (T073, open).** `responseactions_links.go` does not redirect a signed-out GET to a React route. It redirects to `/login?redirectTo=<the link path>`, and after sign-in the same `/alerting/response/run` link is served by the backend as HTML (confirmation page, then the POST creates the run). The React `RunConfirmPage` is therefore not the link target. Changing the link to redirect into Grafana's UI needs a backend change, which is out of scope here. T073 stays open for that part. The menu path is built.
- **Run confirmation route.** `/alerting/response-actions/run?ruleUid=&attachmentUid=&labels=<JSON>` renders `RunConfirmPage`. It loads the rule and the library itself, so the URL holds only the attachment and the instance labels. Registered in `public/app/features/alerting/routes.tsx` only while `alerting.responseActions` is on, with the Write permission. Cancel goes back in history.
- **Run action menu navigates (T072).** `RunActionMenu` pushes the confirmation route instead of opening a modal. `RunConfirm` is now an inline form with no `Modal`, so the page and any other caller share it.
- **Feature flag read without a hook at mount points.** `isResponseActionsEnabled()` (`unified/featureToggles.ts`, the same `getFeatureFlagClient()` read the routes use) gates `RunActionMenu`, `AlertInstancesTable` and the timeline. The existing filter tests in `RuleDetailsMatchingInstances.test.tsx` render with no OpenFeature provider, so a hook there would throw. `AlertRuleForm` keeps its hook.
- **Mount points (T072).** `AlertInstancesTable` (the rule Instances tab and the matching-instances list) adds a "Response actions" column only when the flag is on and the rule has manual attachments. `InstanceDetailsDrawer` shows the menu next to the time range picker. The triage page's `InstanceRow` list is not mounted (see gaps).
- **Runs tab (T093).** `ActiveTab.Runs = 'runs'`, shown for Grafana-managed rules when the flag is on. It shows the last run (first item of a `limit=1` query) and `RunHistory` for the rule.
- **Library-wide run list (T093).** `/alerting/response-actions/runs` renders `RunsPage` with `RunHistory` and no rule filter. `RunHistory` has a state filter (`MultiSelect`, repeated `state` query parameters, which `backendSrv` serialises) and an action filter, capped at 50 runs. A row's Details button opens `RunDetail` in a drawer, so Copy as curl is the existing component.
- **Timeline run records (T094).** `InstanceTimelineSection` fetches the rule's runs for the drawer's time range (limit 200) and keeps the runs whose instance labels equal the instance's labels exactly. The list endpoint has no label filter, so an instance can miss runs when a rule has more than 200 in the range (risk). Runs merge into the timeline by time, and a new `actions` filter option appears when the flag is on.
- **Locales.** `make i18n-extract` ran locally with no network. Only `public/locales/en-US/grafana.json` changed (109 insertions, no deletions). The plugin extract step reports no targets, as before.
- **Gaps.** The triage page's `InstanceRow` list does not show the menu. The run list and timeline have no pagination. The run page has no rule-level permission check of its own; the backend refuses the run and the page shows the error.
