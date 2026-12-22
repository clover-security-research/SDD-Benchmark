# Research: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each section below settles one unknown or integration point from the plan's Technical Context. Nobody was available to answer questions, so every choice is an informed decision made during planning. Decisions that need confirmation from the Alerting or Access Control owners are marked **(confirm)**.

---

## R1. Where response actions hook into rule evaluation

**Decision**: Add a `responseactions.Dispatcher` that consumes the `state.StateTransitions` that `state.Manager.ProcessEvalResults` returns. The scheduler (`pkg/services/ngalert/schedule/alert_rule.go`, around line 476) discards that return value today. It will pass the value to `Dispatcher.OnTransitions(ctx, rule, transitions)`. `OnTransitions` does not block: it filters transitions for rules that have automatic attachments, builds `RunRequest`s and hands them to a bounded worker pool.

**Rationale**:
- The state manager already computes the exact transitions needed: `PreviousState` → `State`, with `FiredAt` and `ResolvedAt`.
- Today's consumers (persister, historian, sender) are all invoked around the same call, so this keeps the integration point small and local.
- Returning transitions to the caller avoids adding another dependency to `state.ManagerCfg`.
- Rule-reset transitions (`ResetStateByRuleUID` when a rule is paused or updated) do not start firing episodes, so they don't need to reach the dispatcher.

**Alternatives considered**:
- *A new `ManagerCfg` hook, like the historian*: more invasive, and it would also fire for reset transitions, which don't need it.
- *Driving actions from Alertmanager notifications (a webhook-like receiver)*: notification grouping, repeat intervals and routing decide when that would fire. That cannot give "once per instance per episode" and repeats the webhook problem the PRD describes.

---

## R2. Exactly once per episode across HA replicas (FR-014, FR-015, SC-002)

**Facts found**:
- By default every replica evaluates every rule. Duplicate notifications are only removed downstream by Alertmanager gossip. `ha_single_node_evaluation` is optional and off by default.
- Scheduler ticks are aligned to wall-clock time (`ticker.GetStartTick` truncates to the interval), and jitter is deterministic per rule. As a result, `scheduledAt`/`EvaluatedAt` is identical on every replica.
- `State.FiredAt` is set from the evaluation's `startsAt` in `SetAlerting` and is carried across evaluations. `State.ResolvedAt` is set on the transition to Normal. Both are persisted (`state_firedat_mig.go`, `state_resolvedat_mig.go`) and restored when the state cache warms.

**Decision**: A run is created with a single `INSERT` into `alert_action_run`, guarded by a **unique index on the episode key**:

```
(org_id, rule_uid, action_uid, instance_fingerprint, transition, episode_at)
```

- `transition` is `firing` or `resolved`.
- `episode_at` is `FiredAt` (for firing) or `ResolvedAt` (for resolve), in Unix milliseconds.

The replica whose insert succeeds owns the run and executes it. Every other replica gets a unique-constraint violation (`GetDialect().IsUniqueConstraintViolation(err)`, the pattern already used in `store/rules/alert_rule.go:673`) and does nothing. No lookup happens before the insert, so there is no race.

`ha_single_node_evaluation` works unchanged, because only one replica sees the transition.

**Residual risk**: `FiredAt` could differ between replicas if one replica's state diverges, for example after a missed evaluation during a restart. The state is restored from the database when the cache warms, which reduces this. The SC-002 test harness (1,000 episodes, 3 replicas, with restarts injected) must measure the risk.

If duplicates are seen, the fallback is to key on `FiredAt` truncated to the rule's evaluation interval. That is the same value on every replica that saw the same first firing tick. This is noted as a follow-up and is not implemented first.

**Alternatives considered**:
- *Look up, then insert* (the PRD's approach): races across replicas.
- *Leader election, or running only on the evaluation-coordinator node*: the spec forbids extra infrastructure, and many installs run all-replica evaluation.
- *Distributed lock via `serverlock`*: adds a lock row and a round-trip per run, with no benefit over a unique constraint.
- *Alertmanager gossip for deduplication*: eventually consistent and gives no guarantee.

---

## R3. Run execution, retries, crash recovery and the per-org rate cap

**Decision**:
- **Who executes**: the replica that created the run (automatic runs, manual runs, and runs that reach quorum) executes it in-process on a bounded worker pool. The pool size is set by `[unified_alerting.response_actions] max_concurrent_runs`, default 16.
- **State changes**: every state change is a conditional `UPDATE ... WHERE uid=? AND state=?` (compare-and-set). Only one actor can move a run from `approved` to `running`.
- **Retries** (FR-018): only automatic runs are retried, and only on a network error or 5xx. Up to 2 more attempts, with 2s and then 8s backoff plus jitter, in the same worker. Each attempt is appended to `attempts` in the run.
- **Crash recovery**: a run left in `running` or `approved` for longer than `timeout × 3 + 60s` is moved by the sweeper (R9) to `failed`, with reason `interrupted`. It is **not** re-executed. Re-executing an external remediation of unknown outcome is more dangerous than recording the failure, and the run page tells the user what happened.
- **Per-org rate cap** (FR-044): enforced cluster-wide with an atomic counter row in `alert_action_rate_window (org_id, window_start)`. The statement is `UPDATE ... SET count = count + 1 WHERE org_id=? AND window_start=? AND count < ?`, with an insert on first use (unique key, and losers retry the update). If no row is updated, the run is recorded as `failed` with reason `rate_limited` and nothing is sent. Old windows are deleted by the sweeper.

**Alternatives considered**:
- A per-replica in-memory limiter: the cap would scale with the number of replicas. Rejected.
- A separate queue or worker: forbidden by FR-015.

---

## R4. Approvals: atomic quorum (FR-019 – FR-025, SC-005)

**Decision**:
- `alert_action_approval` has a unique index on `(run_uid, user_uid)`. Approving twice violates the index. The service treats that violation as success and returns `alreadyApproved: true`, and the UI shows "Already approved by you" (FR-022).
- Approving runs in one transaction:
  1. Load the run, and check `state = pending_approval` and `expires_at > now`.
  2. Check that the approver is not the requester and holds `alert.actions:approve`. The check is evaluated at that moment through `accesscontrol.Evaluate`.
  3. Insert the approval row.
  4. Run `UPDATE alert_action_run SET state='approved', version=version+1 WHERE uid=? AND state='pending_approval' AND (SELECT COUNT(*) FROM alert_action_approval WHERE run_uid=? AND decision='approve') >= quorum`.
  5. Commit. If step 4 affected one row, this caller owns execution. It executes synchronously, bounded by the action timeout, so the approving user sees the outcome in the response (FR-023, acceptance scenario 3.7).
- Concurrent approvals on different replicas: only one conditional `UPDATE` matches `pending_approval`. The losing transaction sees 0 rows and returns the current run state.
- **Rejecting**: one rejection moves the run to `rejected` with a conditional update. The requester may withdraw their own run.
- **Expiry**: `expires_at = created_at + 2h`. The sweeper moves expired runs to `expired`, and approving checks `expires_at` itself, so a lagging sweeper never permits a late approval.

**Alternatives considered**: *Count, then execute* (the PRD): races. *Row locks (`SELECT ... FOR UPDATE`)*: SQLite has no such lock. The conditional update works on SQLite, MySQL and Postgres.

---

## R5. "Approve what you see": rendered request and cancellation on change (FR-020)

**Decision**:
- When an approval-required run is created, the request is rendered and stored in two places:
  - **redacted**, in `request` (JSON), and shown to approvers;
  - **unredacted secure parts**, encrypted with `secrets.Service.Encrypt(..., secrets.WithoutScope())`, in `request_secure` (never returned by any API).
- Execution sends exactly the stored request.
- The run also stores `action_version` and `attachment_hash` (SHA-256 of the attachment's canonical JSON).
- **Cancellation** happens through two mechanisms, either of which is sufficient:
  1. *Eager*: updating or deleting an action, and saving a rule whose attachment hash changed or was removed, call `CancelPending(org, actionUID | ruleUID)`. That moves matching `pending_approval` runs to `expired` with reason `action_changed` or `attachment_changed`.
  2. *Lazy*: before running the quorum update, approving re-checks that the action version and the rule's current attachment hash still match. If not, the run is cancelled the same way. This catches changes from paths that bypass the hook, such as file provisioning and rule-store writes from other replicas.
- The encrypted secure parts are deleted when a run reaches a final state.

---

## R6. Storage and API style: SQL tables plus ngalert REST API, not app-platform kinds

**Decision**:
- Store actions, runs, approvals, acknowledgements and rate windows in new SQL tables owned by ngalert. Migrations go in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, registered at the end of `migrations.go`.
- Expose them through REST endpoints declared in the ngalert swagger tooling (`pkg/services/ngalert/api/tooling/definitions/response_actions.go`). These generate `generated_base_api_response_actions.go`, and authorization is added in `api/authorization.go`.
- Attachments are **part of the rule** (FR-013). They are stored as a new nullable JSON TEXT column `response_actions` on `alert_rule` and `alert_rule_version`, the same pattern as `notification_settings` and `metadata`.

**Rationale**:
- Exactly-once creation, compare-and-set state changes, and quorum counting need SQL unique indexes and transactions in the same database as the rest of ngalert.
- Runs are high-volume operational records with retention, like state history, and are not desired-state resources.
- Putting attachments in the rule definition means every rule path (ruler API, provisioning API, file provisioning, export/HCL/Terraform, the rules app kind) carries them, and rule versioning records them.

**Alternatives considered**: *An app-platform `Action` kind in `apps/alerting/notifications`*. This fits the long-term direction for configuration resources and would give generated `@grafana/api-clients` hooks. It is deferred: it adds a resource definition, legacy storage adapter and conversion layer for preview, while runs would still need SQL. The REST API is shaped (UIDs, `spec`-like bodies, list filters) so that a legacy-storage-backed kind can wrap it later without data changes. **(confirm with the Alerting squad)**

---

## R7. Templating and position-aware escaping (FR-003, FR-004)

**Decision**: Render URL, header and body templates with the alerting notification template engine (the `templates` package of `github.com/grafana/alerting`, the same functions as notification templates).

Data available to templates: `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs`, `.ExternalURL`, `.Status`, `.StartsAt`.

Escaping uses **sentinel substitution**:

1. Wrap every string reachable from alert data or inputs in a unique opaque sentinel token (`\x00RA<n>\x00`, stored in a side table). Render the template with those tokens.
2. **URL**:
   - Parse the rendered URL with `net/url`.
   - If a sentinel appears in the scheme, userinfo, host or port, reject the URL unless the action has an `allowedHostPattern`.
   - Substitute sentinels per component: `url.PathEscape` in path segments, `url.QueryEscape` in query keys and values, and fragment escaping in the fragment.
   - Re-parse the final URL. It must be absolute `http`/`https`, and it must match `allowedHostPattern` if one is set.
   - An empty or invalid URL fails the run before sending.
3. **Headers**: substitute sentinels, then reject values that contain CR, LF or NUL. Header names are literal and not templated.
4. **Body**: if the action's `Content-Type` is JSON, substitute sentinels inside JSON string literals with JSON-escaped text (without the quotes), and outside strings with a quoted JSON string. Otherwise substitute raw text. A JSON body must still be valid JSON after rendering.

**Rationale**: `text/template` has no contextual escaping, and `html/template`'s contexts don't fit URLs, headers and JSON. Sentinels let the engine see the structure the author wrote before any untrusted bytes go in. Authors keep the familiar notification template language.

`allowedHostPattern` is a glob over the host, for example `*.svc.cluster.local` or `node-*.prod.internal`. It enables the in-cluster drain flow (PRD §4.2).

**Alternatives considered**:
- Requiring explicit `urlquery`/`json` pipes: easy to forget, and the spec requires escaping to happen by default.
- Separate structured URL fields (host, path, query map): clumsy compared with pasting a URL, and still needs body escaping.

---

## R8. Outbound HTTP safety (FR-005, edge cases)

**Decision**: Add a dedicated client in `pkg/services/ngalert/responseactions/httpexec/`:

- `net.Dialer` with a `Control` function that checks the **resolved IP at dial time** against the destination policy. This prevents DNS rebinding.
  - Default deny list: `169.254.0.0/16`, `fe80::/10`, `100.100.100.200/32`, `fd00:ec2::254/128` and `metadata.google.internal`.
  - Operators can add `allowed_destinations` / `denied_destinations` as CIDRs or host globs. If `allowed_destinations` is non-empty, only those destinations are allowed.
- Before dialing, the hostname is checked against host-glob rules, which also covers proxied requests where the dialer only sees the proxy.
- `CheckRedirect`: at most 3 redirects. Every hop is re-checked against the policy. Secure headers are dropped when the host changes. Redirects from `https` to `http` are refused.
- Timeout from the action (default 10s, maximum 60s). The response body is read through `io.LimitReader` to 4 KiB for storage, and the rest is drained up to 1 MiB, then the connection is closed.
- Proxy and TLS follow the environment (`http.ProxyFromEnvironment`), the same way notifier webhooks behave. Secure socks proxy is out of scope.

**Rationale**: `pkg/infra/httpclient` is built around data sources, and the OSS URL validator is a no-op. The provisioning webhook's `isPublicURL` checks only IP literals and would block in-cluster targets that the drain flow needs. So the default policy denies only link-local and metadata addresses, as the spec says. Private networks stay allowed by default because automation tools usually live there, and operators can tighten the policy.

---

## R9. Background jobs: sweeper and retention

**Decision**:
- A `responseactions.Sweeper` runs as an `errgroup` child in `AlertNG.Run`, on **every** replica (all its updates are idempotent compare-and-set), every 30s. It expires overdue pending runs, fails interrupted runs and deletes old rate windows.
- **Retention**: a cleanup job is added to `pkg/services/cleanup/cleanup.go`, next to "cleanup trash alert rules". It deletes runs older than `run_retention` (default 30d) together with their approvals, and acknowledgements older than retention, in batches of 1000.

---

## R10. Response links: format, signing and lifetime (FR-028, FR-029, SC-007)

**Decision**:
- **Token**: `base64url(JSON payload) + "." + base64url(HMAC-SHA256(key, payload))`.
  - Payload: `{v:1, o:orgID, r:ruleUID, f:fingerprint, op, p:{duration, scope, matchers, comment, action}, iat}`.
  - Key: HKDF-SHA256 over `cfg.SecretKey` with info `"grafana-alerting-response-links-v1"`, so the key is purpose-separated from other users of the secret key.
  - Verification uses `hmac.Equal`, with the same approach as `pkg/services/notifications/codes.go`.
- **Validity**: valid only if `now - iat <= link_lifetime` (default 30d), the org's `response_links_enabled` is true, the rule exists in that org, and the operation's parameters pass validation. These are checked again on **Confirm**, not only when the page is shown.
- **Fingerprint**: the Alertmanager label-set fingerprint of the notified alert, which is what the notification pipeline has.
  - On confirm, the server finds the instance by computing the same fingerprint over the postable labels of the rule's current states (`state.Manager.GetStatesForRuleUID`, or `StoreStateReader` in single-node mode).
  - If the instance is no longer known, `instance`- and `labels`-scoped silence links are refused with "This alert is no longer active; open it in Grafana". `rule`-scoped silences and Acknowledge still work.
  - Labels are not embedded in the link, to keep URLs under Slack's 3,000-character button limit.
- **Signing key rotation**: changing `secret_key` invalidates all links. This is documented.
- Links are not stored (FR, Key Entities).

**Alternatives considered**: JWTs from `signingkeys`, which is marked not production-ready and produces longer tokens. Random stored tokens, which need a table and a lookup and contradict "not stored".

---

## R11. Getting buttons into Slack, Teams, email and webhook notifications (FR-027, FR-035)

**Facts found**: payload builders and template data (`ExtendedAlert`, `SilenceURL`) live in the external module `github.com/grafana/alerting` (pinned in `go.mod`). Grafana passes `GrafanaAlertmanagerOpts` and has no hook for extra per-alert links or template functions.

**Decision**: this needs a change in **two repositories**, in order:

1. **`grafana/alerting` (upstream PR first)**:
   - Add an optional `ResponseLinkProvider` interface to `GrafanaAlertmanagerOpts`:
     ```
     Links(ctx, alert) []ResponseLink
     Sign(ctx, alert, op, params) (url, error)
     Preview() bool
     ```
   - Add `ResponseLinks` (a map from key to `{label, url}`) to `templates.ExtendedAlert`, filled from the provider.
   - Add a `responseLink` template function that calls `Sign` for the current alert. It returns an error marker such as `[invalid response link: <reason>]` when validation fails, for example a `labels` scope whose matchers don't cover the alert.
   - Slack (bot token and incoming webhook): add `actions` block buttons with URL actions. Teams: add `Action.OpenUrl` actions. Email: add a button row in `ng_alert_notification`. Webhook: add a `responseLinks` object per alert.
   - If no provider is set, or it returns no links, output is unchanged.
2. **Grafana**:
   - Implement the provider in `pkg/services/ngalert/responseactions/links/`, pass it in `notifier/alertmanager.go` (`GrafanaAlertmanagerOpts`) and bump `go.mod`.
   - The provider returns links only when the feature is on, the org has links enabled, and the alert's rule (from `__alert_rule_uid__`) has at least one attachment. It reads that from a small per-org in-memory cache of `ruleUID → manual attachments` filled from the rule store and invalidated on rule changes.
   - Template **preview** uses a provider in preview mode that marks links `preview=1` and leaves them unsigned. The respond endpoint refuses preview links.

**Alternatives considered**: putting links into a reserved `__responseLinks__` annotation in `StateToPostableAlert`. This cannot support `responseLink` with custom parameters and would freeze `iat` at state time, so it was rejected. Teams `Action.Execute` is out of scope (spec decision).

**Risk**: the feature is blocked on the upstream module change. The tasks phase must schedule it first. Grafana-side work can proceed behind the feature toggle against a module `replace` while the upstream PR is in review.

---

## R12. Unauthenticated respond endpoint (FR-030, FR-031, FR-036)

**Decision**:
- **HTML route**: `GET /alerting/respond` is registered in `pkg/api/api.go` **without** `reqSignedIn`. `/alerting/*` requires sign-in today, so this route must be registered before the wildcard. It is served by the same index handler. The frontend route has `allowAnonymous: true, chromeless: true`.
- **API**:
  - `GET /api/alerting/respond?token=…` (`reqNoAuth`) returns a description only. It **changes nothing**, so chat link previews are safe.
  - `POST /api/alerting/respond` with body `{token, name?}` performs Acknowledge or Silence.
  - Run and Approve tokens are never confirmed here. They return a `redirect` to the logged-in page (`/alerting/runs/new?...` or `/alerting/runs/:uid`), where normal login and the user's own permissions apply (FR-032).
- **Rate limiting**: an in-memory token bucket per org (default 30 confirmations/min) and per client IP (default 10/min), modeled on `pkg/registry/apis/provisioning/webhooks/ratelimit.go` (an LRU with TTL). The limiter is per replica, which is acceptable for abuse prevention.
- **Silences**:
  - Created with `MultiOrgAlertmanager.CreateSilence` (no user authorization; the signature is the authorization). Limits from `validateSilenceLimits` still apply.
  - `createdBy` is `"via response link"`, or `"via response link: <name> (unverified)"`.
  - The comment includes the rule title and the link operation.
  - **No duplicates** (FR-034): before creating, look for an **active** silence in the org whose comment carries the link's idempotency tag (`[ra:<sha256(token)[:16]>]`) and return it if found. This is a find-then-create check. Two exactly simultaneous confirmations of the same link could create two identical silences, which is harmless and accepted.
- **Acknowledgements** are written to `alert_acknowledgement`.
- **CSRF**: the POST carries no cookies-based authority (anonymous) and requires a JSON body, and Grafana's CSRF middleware already checks Origin for state-changing requests.

---

## R13. Alerting actions identity and Grafana actions (FR-007 – FR-009, story 5)

**Decision**:
- **Identity**: a per-org service account named `grafana-alerting-actions` is created lazily on the first Grafana action run in the org, with `serviceaccounts.Service.CreateServiceAccount(..., Role: org.RoleNone)`. Its ID is cached in `alert_action_identity (org_id, service_account_id)`, with a unique key on org. Losers of a creation race re-read the row.
- **Built-in operations** (Create silence, Add annotation, Pause rule) **do not use the account's RBAC permissions**. They call internal services directly and are limited in code to the triggering instance or rule:
  - *Create silence*: `MultiOrgAlertmanager.CreateSilence` with `__alert_rule_uid__=<uid>` plus, for instance scope, the instance labels.
  - *Add annotation*: `annotations.Repository.Save`, with the rule's dashboard/panel when set.
  - *Pause rule*: a rule-store update of `is_paused` on the triggering rule only.

  They are attributed to the service account's identity (`createdBy`, annotation `UserID`, rule `updated_by`). This meets "minimal permissions": the account holds no RBAC grants at all for built-in operations.
- ***Grafana API request***:
  - Runs as a loopback HTTP call to Grafana's own server (`cfg.AppURL` origin, overridable via `[unified_alerting.response_actions] grafana_api_url`).
  - Uses a service-account token created and rotated by the service. Each token has a 1-hour TTL and is stored encrypted in `alert_action_identity.token_encrypted`.
  - The request therefore has **only the permissions an org admin has granted to the service account** on the normal Service accounts page. The account starts with basic role *None*.
  - Path must start with `/api/` and may not be templated outside path/query values (R7 rules apply). Host is fixed.
  - Only org admins may create, edit or delete these actions (checked through `identity.GetOrgRole() == Admin` in the service).
- Deleting a user who authored an action does not affect execution, because no user credentials are involved (acceptance scenario 5.4).

**Alternatives considered**:
- The PRD's Admin-role account: rejected (privilege escalation, as recorded in the spec).
- `extsvcaccounts.ManageExtSvcAccount`: needs `ManagedServiceAccountsEnabled` and the `externalServiceAccounts` flag, which are off by default.
- `identity.WithServiceIdentity`: wildcard permissions. Rejected.

**(confirm with Access Control reviewers)**

---

## R14. RBAC model (FR-011, FR-017, FR-021, FR-040, FR-047)

**Decision**: add new actions in `pkg/services/accesscontrol/models.go`. All are org-wide (unscoped) in this release:

- `alert.actions:read`
- `alert.actions:write`
- `alert.actions:approve`

Add new fixed roles in `pkg/services/ngalert/accesscontrol/roles.go`:

| Fixed role | Permissions | Granted to |
|---|---|---|
| `fixed:alerting.actions:reader` | `alert.actions:read` | Viewer |
| `fixed:alerting.actions:writer` | reader + `alert.actions:write` | Editor |
| `fixed:alerting.actions:approver` | `alert.actions:approve` | Admin |

Reader and writer are also added to the composite `fixed:alerting:reader` and `fixed:alerting:writer`.

Permissions that **reuse rule and folder scopes**:

- Reading runs needs `alert.rules:read` on the rule's folder. List queries filter by the folders the user can read, through the same folder-filter helper the ruler API uses.
- Starting a manual run needs `alert.instances:create` on the rule's folder (Editor by default). This is the same evaluator that allows a rule-specific silence (`createRuleSilenceEvaluator`) and matches "act on alert instances" in the spec.
- Acknowledging inside Grafana needs the same permission.

Attachments are edited through the rule, so the rule's existing `alert.rules:write` scope applies. In addition, `alert.actions:read` is needed to pick an action from the library.

---

## R15. Org admin switch for response links (FR-037)

**Decision**:
- Add a nullable boolean column `response_links_enabled` (NULL means enabled) to `ngalert_configuration`.
- Expose it in `PostableNGalertConfig` and `GettableNGalertConfig` (`/api/v1/ngalert/admin_config`, which is already `ReqOrgAdmin`).
- Show it in the Alerting settings page.
- The link provider and the respond endpoint read it through a 30s cached getter.

---

## R16. Approval notifications (FR-026)

**Decision**: When a run becomes pending, post a **synthetic alert** for the org through the existing `AlertsRouter` (`sender`):

- **Labels**: the instance's labels plus `__alert_rule_uid__`, `grafana_response_action_run=<runUID>` and `alertname="<rule title> – approval needed"`.
- **Annotations**:
  - a summary with the action name, the requester and the redacted request;
  - `__responseActionRun__=<runUID>`, which the link provider turns into **Approve** / **Reject** links (signed tokens with `op=approve|reject`, redirected to the logged-in run page).
- **Timing**: `EndsAt` is the run's `expires_at`. When the run leaves `pending_approval`, a resolved copy is sent.

This follows the rule's existing routing without a new configuration surface, as the spec's assumption requires.

**Trade-off**: with default `group_by`, the approval alert can be grouped into the same notification as the firing alert. That is acceptable for preview and is documented. Teams can route on the `grafana_response_action_run` label.

**Alternative**: resolving the rule's contact points and calling integrations directly. Rejected: it duplicates routing logic and bypasses the notification pipeline.

---

## R17. Configuration (FR-043)

**Decision**: add a new section `[unified_alerting.response_actions]`. It is parsed in `pkg/setting/setting_unified_alerting.go` with the same pattern as `unified_alerting.state_history`, and documented in `conf/defaults.ini` and `conf/sample.ini`.

| Key | Default |
|---|---|
| `enabled` | `true` |
| `run_retention` | `720h` |
| `max_executions_per_minute` | `60` |
| `max_concurrent_runs` | `16` |
| `link_lifetime` | `720h` |
| `max_link_silence_duration` | `168h` |
| `allowed_destinations` | (empty) |
| `denied_destinations` | (empty; added to the built-in deny list) |
| `respond_rate_limit_per_org` | `30` |
| `respond_rate_limit_per_ip` | `10` |
| `grafana_api_url` | (empty) |

The feature is active only when the `alertingResponseActions` toggle is on **and** `enabled = true`.

The toggle entry goes in `pkg/services/featuremgmt/registry.go`: `Stage: FeatureStagePublicPreview`, `Owner: grafanaAlertingSquad`, `Expression: "false"`, `FrontendOnly: false`. Then run `make gen-feature-toggles`.

---

## R18. Observability (FR-045, FR-046)

**Decision**:
- **Metrics**: add `metrics/response_actions.go` in the `NGAlert` metrics struct, following the `historian.go` pattern. Namespace `grafana`, subsystem `alerting`:
  - `response_action_runs_total{type, trigger, state}`
  - `response_action_run_duration_seconds{type}` (histogram)
  - `response_action_approvals_total{decision}`
  - `response_link_uses_total{operation}`

  All labels are bounded enums. There are no org, rule or action labels, which keeps cardinality low as `contribute/backend/instrumentation.md` requires.
- **Logs**: one `Info` line per finished run, with `org`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state` and `duration`. Rendered headers, bodies and secure values are never logged.
- **Usage statistics**: register through `usagestats.Service.RegisterMetricsFunc`. The exact keys are listed in [contracts/configuration-rbac-observability.md §6](./contracts/configuration-rbac-observability.md). The share of runs from links is derived from `runs.link.count` and `runs.total.count`.

---

## R19. Frontend structure and data fetching

**Decision**:
- **Feature folder**: `public/app/features/alerting/unified/response-actions/`. It holds pages, components and the API slice `responseActionsApi.ts`, built with `alertingApi.injectEndpoints`, the same as `templateApi.ts` and `stateHistoryApi.ts`. No generated client exists for these legacy ngalert endpoints.
- **Routes** are added in `public/app/features/alerting/routes.tsx` and gated by a `responseActionsEnabled()` helper in `featureToggles.ts`. Nav entries go in `navtree.go` `buildAlertNavLinks`: "Actions" and "Runs".
- **Rule editor**: a new `ResponseActionsStep` comes after `NotificationsStep`, only for Grafana-managed alerting (not recording) rules. `RuleFormValues.responseActions` is mapped in `utils/rule-form.ts` and `formValuesToAppPlatform.ts`.
- **Rule viewer**: a new `ActiveTab.Runs` tab.
- **Instances**: a new `AlertInstanceRunAction` next to `AlertInstanceSilenceAction` in `AlertInstancesTable.tsx` and in the triage `InstanceDetailsDrawer`.
- **Respond page**: `/alerting/respond`, with `allowAnonymous: true, chromeless: true`.
- **Settings**: a "Response links" switch in Alerting settings, through the existing settings extension registry (`settings/extensions.ts`).
- **Copy as curl**: built on the client from the recorded (already redacted) request, so secure values cannot appear in it.
- **Tests**: Jest, React Testing Library and MSW handlers under `mocks/server/handlers/responseActions.ts`, following `TESTING.md` and the `frontend-testing-strategy` skill. E2E coverage uses Playwright specs under `e2e-playwright/alerting-suite/`.

---

## R20. Delivery split

**Decision**: following AGENTS.md ("separate PRs for frontend and backend"), deliver in this order:

1. `grafana/alerting`: the module PR for links and buttons.
2. Backend PRs:
   - schema, models and store;
   - engine, dispatcher and HTTP executor;
   - approvals and sweeper;
   - links, respond endpoint and admin switch;
   - Grafana actions and identity;
   - rule paths (ruler, provisioning, file, export, rules app kind);
   - metrics and usage statistics.
3. Frontend PRs: library, editor step, runs and run page, instance menu, respond page, settings.

Everything is behind `alertingResponseActions`.
