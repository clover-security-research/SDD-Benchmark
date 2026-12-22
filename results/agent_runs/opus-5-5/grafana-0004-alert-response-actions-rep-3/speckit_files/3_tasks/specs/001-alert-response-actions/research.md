# Phase 0 Research: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Each section records a decision made while resolving the Technical Context unknowns. Nobody was available to answer questions, so every choice below was made autonomously. Choices that change product behaviour are flagged **(review)**.

Paths are repository-relative. `grafana/alerting` means the external Go module `github.com/grafana/alerting`, which `go.mod` pins at `v0.0.0-20261113222548-56ba26dfa050`.

---

## R1. Where the feature lives in the backend

- **Decision**: Add a new sub-package tree, `pkg/services/ngalert/responseactions/`, with these packages:
  - `models` (domain types)
  - `store` (SQL)
  - `executor` (HTTP and Grafana execution)
  - `dispatcher` (state-transition hook)
  - `approvals`
  - `links` (signing and confirmation)
  - `service` (orchestration, RBAC checks)

  The HTTP handlers live in `pkg/services/ngalert/api` (`api_response_actions.go`, `api_response_links.go`). The service is constructed inside `AlertNG.init()` (`pkg/services/ngalert/ngalert.go`), the same way the state manager, historian and provisioning services are.
- **Rationale**:
  - The feature depends on ngalert internals: the state manager transitions, the rule store, the silence service, the multi-org Alertmanager, ngalert RBAC and alerting settings.
  - Keeping it inside ngalert avoids new Wire providers. Wire changes are only needed if a dependency not already passed into `ngalert.ProvideService` is required. The service-account service and signing keys are the expected additions.
  - The business logic stays in `pkg/services/`, and the API handlers stay thin, as the AGENTS.md architecture rules require.
- **Alternatives considered**:
  - A standalone `pkg/services/alertactions` package wired separately. This would need ngalert to export many internals.
  - An App SDK app under `apps/alerting/`. See R2.

## R2. API style: legacy ngalert REST and not a new app-platform API group **(review)**

- **Decision**: Expose the action library, runs, approvals, acknowledgements and org settings as REST endpoints under `/api/v1/alerting/response-actions/...`. They are defined in the ngalert Swagger tooling (`pkg/services/ngalert/api/tooling/definitions/response_actions.go` plus a generated base API).

  Rule attachments are an exception. They go through every existing rule surface (ruler API, provisioning API, export/HCL, file provisioning and the `rules.alerting.grafana.app` k8s resource), because FR-011 requires them to be part of the rule.

  The unauthenticated link endpoints are plain routes registered with `middleware.NoAuth()`.
- **Rationale**:
  - Approvals need a conditional state transition in the same transaction as the quorum count (FR-025).
  - Runs need an atomic unique insert (FR-021).
  - Test and link confirmation are RPC-style operations.
  - All of these map directly onto ngalert's SQL store. Building them as app-platform resources would need custom subresources for almost every call, plus legacy-storage adapters (like `pkg/registry/apps/alerting/notifications/receiver`), roughly doubling the backend work for the public preview.
  - Terraform can target the REST API, as it already does for provisioning endpoints.
- **Consequence**: `public/app/features/alerting/unified/AGENTS.md` asks new frontend data fetching to start from generated `@grafana/api-clients` RTKQ clients. Those clients exist only for app-platform groups. This feature therefore adds a hand-written RTK Query slice in `public/app/features/alerting/unified/api/responseActionsApi.ts` that injects endpoints into `alertingApi`, like `alertRuleApi.ts`. This deviation is tracked in the plan's Complexity Tracking table.
- **Alternatives considered**:
  - A new `actions.alerting.grafana.app/v0alpha1` app with `ResponseAction` and `ResponseActionRun` kinds. Deferred to GA, once the REST semantics have settled. The REST handlers are thin, so they can sit behind k8s storage later.

## R3. Storing attachments on the rule

- **Decision**: Add `ResponseActions []ResponseActionAttachment` to `models.AlertRule`. It is persisted as JSON in a new `response_actions` `MEDIUMTEXT` (nullable) column on both `alert_rule` and `alert_rule_version`, mirroring `notification_settings` and `metadata` (`pkg/services/ngalert/store/rules/models.go`, `compat.go`).

  A migration `AddRuleResponseActionsColumns` goes in `pkg/services/sqlstore/migrations/ualert/rule_response_actions_mig.go` and is registered in `pkg/services/sqlstore/migrations/migrations.go`, after the current last ualert call.

  The new field must be added to every place that copies, compares, converts or fingerprints a rule:
  - `AlertRule.Copy()`
  - `alertRuleVersion.EqualSpec()`
  - the rule ↔ version converters
  - `schedule/registry.go` `ruleWithFolder.Fingerprint()`, so that edits restart evaluation
  - the ruler API definitions and compat (`definitions/cortex-ruler.go`, `api/compat/compat.go`, `api/api_ruler.go` `toGettableExtendedRuleNode`)
  - validation (`api/validation/api_ruler_validation.go`)
  - provisioning and export models (`definitions/provisioning_alert_rules.go`, HCL in `api/api_provisioning.go`)
  - file provisioning (`pkg/services/provisioning/alerting/rules_types.go`)
  - the k8s resource: CUE `apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue`, regenerated with `make gen-apps`, and conversion in `pkg/registry/apps/alerting/rules/alertrule/compat.go`. Both versions must keep the same memory layout because of `TestListItemLayoutsMatch`.
  - the cloud-migration snapshot (`pkg/services/cloudmigration/cloudmigrationimpl/snapshot_mgmt_alerts.go`)
- **Rationale**: This follows the established pattern for `notification_settings`. Rule versions, export, provisioning and Terraform then carry attachments with no extra plumbing (FR-011, US6-AS4).
- **Validation**:
  - Only Grafana-managed alerting rules may have attachments. Recording rules may not (FR-015).
  - Each `actionUID` must exist in the org.
  - Required inputs must be present.
  - `mode` must be `automatic` or `manual`.
  - There can be at most 10 attachments per rule.
  - The same action may not be attached twice.

  Referential checks happen in the rule service (ruler and provisioning paths), not in the model. A missing action at evaluation time causes the run to be recorded as failed with reason `action_not_found`, not a panic.
- **Alternatives considered**:
  - A separate `alert_rule_response_action` join table. Rejected because it would not round-trip through rule versions, export or the k8s resource, and it would break FR-011.

## R4. Action library storage and secure values

- **Decision**: Add a new table `alert_response_action`. Type-specific settings go in a JSON `settings` column. Secure header values go in a separate `secure_settings` column: a JSON map from header name to a base64 ciphertext, produced with `secrets.Service.Encrypt(ctx, value, secrets.WithoutScope())`.

  That is the same envelope encryption that contact-point secure settings use (`pkg/services/ngalert/notifier/crypto.go`).

  Values are decrypted only inside the executor, just before sending. API responses are built from `settings` plus the list of secure keys, never from decrypted values (FR-005).
- **Rationale**: This reuses the contact-point mechanism, as FR-005 requires ("the same way contact-point secure settings are"), and supports key rotation through the existing secrets re-encryption.
- **Secret re-entry (FR-006)**: On update, the service compares the normalized `url` template and the `allowedDestinations` list with the stored values. If either changed, every stored secure header must arrive with a new `value` in the same request, or the service returns `400`. The same check applies to the unsaved `spec` passed to Test.
- **Alternatives considered**:
  - The new `secret.grafana.app` secure value service. It is not used by alerting today, and it would add a cross-service dependency for the public preview.

## R5. Exactly-once automatic runs across HA replicas **(review)**

What the code does today:

- By default every HA replica evaluates every rule and runs its own state manager (`pkg/setting/setting_unified_alerting.go`, `HASingleNodeEvaluation` defaults to false).
- `State.FiredAt` is set to the evaluation tick when an instance enters Alerting (`state.go` `SetAlerting`), and it is preserved while the instance stays in the episode (`patch()`).
- Ticks are aligned to the base interval, and jitter is deterministic per rule (`schedule/ticker`, `schedule/jitter.go`). Replicas that evaluate the same tick therefore compute the same `FiredAt`.
- Nothing guarantees that every replica evaluates every tick.

- **Decision**: Combine two mechanisms.
  1. **Atomic uniqueness.** `alert_response_run` has a UNIQUE index on `(org_id, dedupe_key)`. For automatic runs:

     `dedupe_key = sha256(rule_uid | action_uid | instance_fingerprint(CacheID) | transition | episode_ts)`

     `episode_ts` is `FiredAt` (unix ms) for `firing` and `ResolvedAt` for `resolved`. Every replica tries to insert. The insert that loses fails on the unique constraint, which is treated as "already handled" and logged at debug level. Only the replica whose insert succeeded executes the run. For manual, link and test runs, `dedupe_key = run uid`. This covers same-tick races (FR-021, SC-002).
  2. **Lookback guard for skewed ticks.** The insert is an `INSERT ... SELECT ... WHERE NOT EXISTS`. The `NOT EXISTS` subquery looks for an automatic run with the same `(org_id, rule_uid, action_uid, instance_fingerprint, transition)` and `episode_ts` in `[episode_ts − 2 × rule interval, episode_ts]`. This covers a replica that missed the transition tick and computes a later `FiredAt`. Such inserts happen at least one interval apart, so this check-then-insert does not race in practice. Same-moment races are still covered by (1).
- **Trigger conditions**:
  - **Firing**: current state is `Alerting` and the previous state is `Normal` or `Pending`. `Recovering → Alerting` continues the same episode. `NoData` and `Error` states never trigger.
  - **Resolve**: current state is `Normal` and the previous state is `Alerting` or `Recovering`. Transitions with reasons `Paused`, `Updated` or `RuleDeleted` (from `ResetStateByRuleUID` and `DeleteStateByRuleUID`) never trigger, so pausing or editing a rule runs nothing.
- **Hook point**: In `pkg/services/ngalert/schedule/alert_rule.go` `(*alertRule).evaluate`, the transitions returned by `ProcessEvalResults` are currently discarded. They will be passed to `dispatcher.OnTransitions(ctx, rule, transitions)`. The dispatcher filters quickly when the rule has no attachments (zero allocations on the hot path), does the inserts synchronously in one batch, and hands execution to a bounded worker pool. The default pool size is 8 per replica, and it is configurable.
- **Rationale**: The spec requires uniqueness at storage and no coordination service beyond the shared DB. `ha_single_node_evaluation` is recommended in the docs, but correctness does not depend on it.
- **Alternatives considered**:
  - A Redis or gossip lock. This would add a dependency, and FR-021 forbids it.
  - Check-then-insert alone. It races, as the spec's Assumptions point out.
  - Executing only on the Alertmanager-cluster leader. There is no such leader concept in the HA gossip mesh.

## R6. HTTP execution path and network safety

`grafana/alerting/http.Client.SendWebhook` does not return response bodies or headers, so it cannot record the response. The executor therefore builds its own `*http.Client`:

- **Transport**: from `alertinghttp.TransportConfig`, the same connection-pool and drain configuration passed to Alertmanager integrations (`GrafanaAlertmanagerOpts.HTTPTransportConfig`). It uses `http.ProxyFromEnvironment`, Grafana's default TLS root CAs, and the `User-Agent` `Grafana/<version> AlertingResponseActions`. "Same outgoing HTTP settings as webhook contact points" (FR-016) is read as the same proxy, TLS and transport defaults.
- **Dialer guard**: `net.Dialer.Control` rejects any resolved IP inside the operator's blocked CIDRs. It checks at connect time, after DNS resolution, so DNS rebinding cannot bypass it.
- **Blocked networks (review)**: Today there is no blocked-network setting for notifications. The `[unified_alerting]` section has only `allowed_integrations` and `disabled_orgs`. A new setting, `[unified_alerting.response_actions] blocked_networks`, is introduced. Its default is the cloud metadata and link-local ranges: `169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254/128` and `100.100.100.200/32`. Operators can add private ranges. The spec's "blocked for outgoing notification traffic" is read as this setting, so that the Edge Case still holds.
- **Allowed destinations (FR-004)**: After the URL template is rendered and parsed:
  - The scheme must be `http` or `https`.
  - The host and port must match one of the action's `allowedDestinations` patterns. A pattern is either an exact host or a `*.`-prefixed suffix, with an optional `:port`. If the port is omitted, it means 80 or 443 according to the scheme.
  - IP-literal hosts must match exactly.

  The same check runs in `CheckRedirect` for every hop, with at most 5 redirects. Secure headers are removed whenever the redirect target's scheme, host or port differs from the original (FR-016).
- **Template injection (FR-020)**:
  - The URL template is rendered with a funcmap where `.Labels`, `.Annotations` and `.Inputs` values are wrapped. Inside the URL template they are auto-escaped per component. This is done by rendering the URL template twice, first with placeholder tokens, and then substituting `url.PathEscape` or `url.QueryEscape` values according to where each token falls in the parsed URL. The final host must come from literal template text or from an input of type `host`, never from a label alone.
  - Header values containing `\r` or `\n` after rendering are refused.
  - Body templates are not escaped. The author picks the format, and the helpers `json` and `urlquery` are available.
- **Template language**: Use the Grafana notification template engine from `grafana/alerting/templates` (`templates.NewFactory` with `GrafanaKind`), with the same funcs, plus a data object:

  ```
  {Labels, Annotations, Values, RuleUID, RuleTitle, Inputs, ExternalURL, Fingerprint, StartsAt}
  ```

  The data object is built from the state-cache entry (FR-003). A missing key renders as an empty string, and Test reports it as a warning.
- **Limits**:
  - The timeout is enforced with a per-request context, default 10 s, maximum 60 s.
  - Response bodies are read with a 4 KiB `io.LimitReader` for storage. The rest is drained up to 64 KiB, then the connection is closed.
  - Retries apply to automatic runs only: up to 2 extra attempts on network errors or 5xx responses, with backoff of 2 s and then 8 s plus jitter (FR-018).
- **Alternatives considered**:
  - Patching `grafana/alerting/http` to return responses. That would be a cross-repo change for something Grafana can own locally.

## R7. Grafana actions and the "Alerting actions" service account **(review)**

- **Decision**: On first use per org, create a service account named `alerting-actions` (display name "Alerting actions") with basic role `None`, through `serviceaccounts.Service.CreateServiceAccount`.

  It is granted a new fixed role, `fixed:alerting.actions:executor`, which is not granted to any basic role. It holds `alert.silences:create`/`write`, `alert.instances:create`, `annotations:write`/`create` (scope `annotations:type:*`) and `alert.rules:write` (scope `folders:*`, needed for Pause rule). Org admins can add more roles through the normal service-account UI (FR-040).

  The account is identified by name plus a row in `alert_response_service_account(org_id, sa_id, token_encrypted)`. The table prevents duplicates during concurrent first use (unique on `org_id`; the loser re-reads).
- **Built-in operations** call ngalert services in-process:
  - *Create silence* uses the multi-org Alertmanager `CreateSilence`.
  - *Add annotation* uses `annotations.Repository.Save`.
  - *Pause rule* uses the rule store update with `IsPaused=true`.

  Each call uses an `identity.Requester` for the service account, loaded via `user.Service.GetSignedInUser` plus `accesscontrol.Service` permissions. The calls are therefore authorized like any other caller, and FR-040's minimal permissions apply.
- **Grafana API request**:
  - The executor sends a loopback HTTP request to Grafana's own listener. The address is built from `cfg.Protocol`, `cfg.HTTPPort` and `127.0.0.1` (or `cfg.HTTPAddr` when it is not a wildcard), plus `cfg.AppSubURL`, and TLS verification is skipped only for that loopback address.
  - It authenticates with a service-account token that is created once per org, stored encrypted in `alert_response_service_account`, and rotated when the account is recreated.
  - Paths must match `^/api/`. Scheme, host, `..` segments and `/api/serviceaccounts`, `/api/auth/keys` and `/api/user/auth-tokens` are rejected at validation time.
  - Authorization is done by Grafana's normal middleware for that token. A missing permission therefore results in `403`, which is recorded as an authorization error (US5-AS3).
- **Author privileges**: Creating or editing `api_request` actions requires the org admin role (FR-041). Built-in operations need only `alert.actions:write`.
- **Alternatives considered**:
  - The external-service account (`ManageExtSvcAccount`). Its permissions are managed by the plugin/extsvc flow and are not editable by org admins in the UI, which conflicts with "only org admins can grant it more".
  - An in-process HTTP router invocation. That would need new plumbing in `pkg/api`, which is too invasive.

## R8. Response link signing **(review)**

- **Decision**: Links are compact JWS tokens using ES256, signed with the instance signing-key service (`pkg/services/signingkeys`, `GetOrCreatePrivateKey(ctx, "alerting-response-links", jose.ES256)`). The service stores keys encrypted in the shared DB, so every HA replica can sign and verify. Keys are month-scoped and expire after 33 days. Verification uses `GetJWKS` filtered to `kid` values that start with `alerting-response-links-`.

  Claims:
  - `org` (org ID)
  - `rule` (rule UID)
  - `fp` (instance fingerprint)
  - `op` (`acknowledge` | `silence` | `run` | `approve`)
  - `p` (map of all parameters: `duration`, `scope`, `matchers`, `comment`, `action`, `run`)
  - `iat`
  - `exp`, set to `iat + link_validity` (default 7 d)
  - `jti` (random 96-bit value, used for per-link rate limiting and silence dedupe)

  The URL is `<appURL>/alerting/respond?t=<jws>`. Token size is about 450–600 bytes, well under Slack's 3000-character button URL limit and Teams' limit.
- **Validity cap**: `link_validity` is capped at 30 days, so it stays inside the 33-day signing-key lifetime.
- **Rationale**: FR-032 asks for "the instance signing key". This is Grafana's existing shared, encrypted key store, already used for ID tokens. Every parameter and the issue time are covered by the signature, and expiry is enforced. Any tampering fails signature verification (US2-AS5, SC-006).
- **Alternatives considered**:
  - HMAC with a key derived from `[security] secret_key`. It works, but it is not the "instance signing key" and has no rotation story.
  - Storing link records in the DB. This would mean millions of rows per day under alert storms, and the spec says links are not stored.

## R9. Rendering buttons in notifications: requires a `grafana/alerting` change **(review)**

The Slack, Teams, email and webhook notifiers, the template funcs and `ExtendedAlert` (with `SilenceURL` and similar fields) all live in `grafana/alerting`:

- `templates/template_data.go`
- `receivers/slack/v1/slack.go`
- `receivers/teams/v1/teams.go`
- `receivers/webhook`

`GrafanaAlertmanagerOpts` and `templates.Config` currently have no hook for extra funcs or per-alert links.

- **Decision**: Make an upstream change in `grafana/alerting`, as a separate PR, then bump `go.mod`.
  1. Add `templates.Config.ResponseLinks ResponseLinkProvider`. The provider is an interface with two methods:
     - `Links(alert) map[string]string` returns the default buttons.
     - `Link(alert, op string, params []string) (string, error)` serves the template func.

     When it is set, `ExtendData` fills a new field, `ExtendedAlert.ResponseLinks map[string]string` (json `responseLinks,omitempty`), and the factory registers the `responseLink` template func. When it is not set, the func returns `""`. Templates still parse, and remote or Mimir rendering is unaffected.
  2. Pass the provider through a new field, `GrafanaAlertmanagerOpts.ResponseLinks`.
  3. Change each notifier:
     - Slack v1 adds an `actions` block with `button` elements that carry only a `url`. These are link buttons, so no interactivity endpoint is needed.
     - Teams v1 adds `Action.OpenUrl` items.
     - The webhook default payload includes `responseLinks` on each alert.
     - Email gets data through `ExtendedAlert`.

     Buttons are rendered for at most 5 alerts per message, to stay under the Slack limit of 25 elements per actions block and to keep cards readable. Any further alerts get a "View in Grafana" link.
- **Grafana side**:
  - `pkg/services/ngalert/notifier/alertmanager.go` passes `links.Provider` into `GrafanaAlertmanagerOpts`.
  - The provider reads org ID, rule UID and fingerprint from the alert's `__orgId__` annotation, its `__alert_rule_uid__` label and `alert.Fingerprint()`.
  - It looks up the rule's attachments through a cached rule-attachment index that the dispatcher keeps current from the scheduler registry. When the rule has no attachments, the org setting is off, or the toggle is off, it returns an empty map (FR-038, Assumptions: "rules without attachments get no buttons").
  - The email buttons go into `emails/templates/partials/alerting/instance_details.mjml` next to the existing Silence button, and the compiled `public/emails/*.html` files are rebuilt.
  - The template editor gets `responseLink` added to `public/app/features/alerting/unified/components/receivers/editor/language.ts` and `alertManagerSuggestions.ts`.
  - Template preview (`RoutePostTestTemplates` → `notifier/templates.go` `TestTemplate`) uses the same provider in a "preview" mode. In that mode it signs links with `exp = iat` (already expired), so preview links are never usable (FR-031).
- **Remote Alertmanager mode** (`remote_primary` and `remote_only`): Notifications are rendered by Mimir, so no buttons are added. The docs list this as a known limitation for the public preview.
- **Alternatives considered**:
  - Precomputing links into a hidden alert annotation in `state/compat.go` `StateToPostableAlert`. That cannot support the render-time `responseLink` template func with author-chosen parameters, and it would still need notifier changes to render buttons.

## R10. Unauthenticated confirmation page and endpoints

- **Decision**:
  - **Page route**: `GET /alerting/respond`, registered in `pkg/api/api.go` with `reqNoAuth` → `hs.Index`, like `/login`. On the frontend it is a route in `public/app/features/alerting/routes.tsx` with `allowAnonymous: true` and `chromeless: true`, like `/public-dashboards/:accessToken`.
  - **API**:
    - `POST /api/alerting/response-links/inspect` takes `{token}` and returns the operation, matchers, duration, rule title, and whether a login is required. This is a read-only `POST`, so the token does not end up in access logs as a query string.
    - `POST /api/alerting/response-links/confirm` takes `{token, displayName}`.

    Both are `NoAuth` and CSRF-safe: they take a JSON body with no cookies needed and set `Cache-Control: no-store`. `GET` on these paths is not registered (FR-033, US2-AS2).
  - **Confirm flow**:
    1. Verify the JWS: signature, `exp`, toggle, org setting, and that the rule exists.
    2. Apply the rate limit.
    3. Dispatch on `op`.
       - `acknowledge`: insert an `alert_response_acknowledgement` row.
       - `silence`: claim `alert_response_link_use(org_id, jti)`, which has a unique index. If the row already exists and its silence is still active, return the existing silence (FR-036). Otherwise build the matchers by scope and create the silence as the actions service account, with the comment `Created via response link by "<displayName>" (unverified)` and the created-by set to the service account. Then record a `link` acknowledgement-style audit row (FR-037, FR-042).
       - `run` and `approve`: if the request has no session, return `401` with a `redirectTo` pointing at the in-app run page (`/alerting/response-actions/runs/new?...` or `/alerting/response-actions/runs/<uid>`). The normal login redirect handles the rest (FR-034).
  - **Rate limiting (FR-039)**: There are two in-memory token buckets per replica, using `golang.org/x/time/rate` (already a dependency):
    - per source IP (from `c.RemoteAddr()`, honouring Grafana's trusted-proxy handling): 10 per minute
    - per `jti`: 5 per minute

    There is also a DB-side guarantee: one silence per `jti` while it is active. These limits are per replica, which is acceptable because the DB uniqueness bounds the side effects.
  - **Silence scope (FR-035)**:
    - `instance` builds matchers from all of the instance's labels.
    - `rule` uses `__alert_rule_uid__=<uid>`.
    - `labels` uses the signed matchers.

    Duration is capped at `max_link_silence_duration` (default 24h). A link whose signed duration exceeds the cap at confirm time (for example, because the operator lowered it after the link was sent) is clamped down to the cap and the page shows the clamped value. It is never extended.

## R11. Approvals

- **Decision**: Use the transaction flow described in [contracts/runs-api.md](./contracts/runs-api.md#post-apiv1alertingresponse-actionsrunsuidapprove).
  - Eligibility at quorum time is evaluated with `accesscontrol.Service` for each stored approver (load each approver's identity, then run `ac.Evaluate` for `alert.actions:approve` and rule read on the folder). Quorum is at most 3, so this costs at most 3 evaluations (FR-024).
  - Approvals carry `source`.
  - Pending-run notifications (FR-029) are sent as a synthetic notification through the rule's notification routing. The executor posts a dedicated alert to the org's Alertmanager with these labels:
    - `__alert_rule_uid__`
    - `alertname="Response action pending approval: <action>"`
    - `__response_action_run__=<run uid>`

    It also carries the annotation `__responseActionApproval__`. The `grafana/alerting` provider from R9 renders this alert's buttons as **Approve** and **Reject**, each a login-required link to `/alerting/response-actions/runs/<uid>?source=<integration>`. The alert has `EndsAt = run expiry`. It resolves when the run leaves `pending_approval`.
- **Rationale**: This reuses the rule's routing as the spec's Assumptions require ("through the rule's own notification routing"), and it needs no new paging system.
- **Alternatives considered**:
  - Sending email or Slack messages directly from the action service. That would duplicate contact-point logic and secrets handling.

## R12. Run records, redaction, retention, timeline

- **Redaction**:
  - Request redaction happens in the executor before the run is persisted. Values of secure headers become `[REDACTED]`.
  - Response headers matching the denylist in [contracts/runs-api.md](./contracts/runs-api.md) are redacted too.
  - The URL's userinfo part is replaced with `REDACTED@`.
  - The store has no API that accepts unredacted requests. The redaction function is the only constructor for `models.RecordedRequest` (FR-044, SC-005).
- **Copy as curl**: Built in the frontend from the redacted run, in `public/app/features/alerting/unified/components/response-actions/runs/curl.ts`. Every argument is single-quoted, with `'` escaped as `'\''`. Redacted values become `'<REDACTED:Authorization>'` placeholders (FR-047). There is no server-side copy.
- **Retention**: A cleanup job is added to `pkg/services/cleanup/cleanup.go`. It calls `responseactions store.DeleteRunsOlderThan(now - run_retention)` in batches of 1000. Default retention is 30 days, configured by `[unified_alerting.response_actions] run_retention` (FR-048). Approvals cascade-delete by `run_id`, through an explicit delete in the same batch. Acknowledgements and link-use rows share the same retention.
- **Timeline**: The state-history backends (annotations and Loki) only accept state transitions, and the instance timeline merges sources in the frontend (`public/app/features/alerting/unified/triage/instance-details/InstanceTimeline.tsx`). The timeline therefore gets a new entry type, `'response-action'`, with a filter value `'actions'`, filled from the runs and acknowledgements APIs filtered by `instanceFingerprint`. The historian schema is unchanged (FR-045).
- **Plain-text rendering (FR-053)**: Response bodies render in a `<pre>` through React text nodes. `dangerouslySetInnerHTML` and markdown renderers are never used.

## R13. Rate limiting executions per org

- **Decision**: Before inserting a non-pending run, the service counts runs for the org created in the last 60 seconds that are not `pending_approval`. It uses the index `(org_id, created)`. If the count is at or above `max_executions_per_minute` (default 60), the run is inserted with `state=failed, reason=rate_limited` and is not sent (FR-019, Edge Case "rate limit").

  The cap is approximate under concurrent replicas, overshooting by at most the number of replicas times the concurrent workers. That is accepted for a safety cap. Runs that come out of approval are counted at execution time.
- **Alternatives considered**: An exact distributed limiter. Rejected because no coordination service is allowed.

## R14. Feature toggle, settings, RBAC

- **Feature toggle**: `alertingResponseActions` in `pkg/services/featuremgmt/registry.go`:
  - `Stage: FeatureStagePublicPreview`
  - `Owner: grafanaAlertingSquad`
  - `Expression: "false"`
  - `FrontendOnly: false`
  - `Generate: Generate{Go: true, React: true}`, so the frontend reads it through OpenFeature (`useFlagAlertingResponseActions`) as the frontend AGENTS.md requires

  Run `make gen-feature-toggles` after adding it.
- **Settings**: a new `[unified_alerting.response_actions]` section in `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_unified_alerting.go` into `UnifiedAlertingResponseActionsSettings`.

  | Key | Default | Notes |
  |---|---|---|
  | `enabled` | `true` | Also gated by the toggle |
  | `run_retention` | `720h` | |
  | `max_executions_per_minute` | `60` | |
  | `link_validity` | `168h` | Max `720h` |
  | `max_link_silence_duration` | `24h` | |
  | `blocked_networks` | see R6 | |
  | `executor_workers` | `8` | |
  | `link_rate_limit_per_minute` | `10` | |

- **RBAC**:
  - New actions in `pkg/services/accesscontrol/models.go`: `ActionAlertingActionsRead = "alert.actions:read"`, `ActionAlertingActionsWrite = "alert.actions:write"`, `ActionAlertingActionsApprove = "alert.actions:approve"` and `ActionAlertingActionsSettingsWrite = "alert.actions.settings:write"`.
  - Fixed roles in `pkg/services/ngalert/accesscontrol/roles.go`:
    - `fixed:alerting.actions:reader`, granted to Viewer
    - `fixed:alerting.actions:writer`, granted to Editor
    - `fixed:alerting.actions:approver`, granted to Admin
    - `fixed:alerting.actions:executor`, not granted to any basic role
  - Add the reader and writer roles to the aggregate `fixed:alerting:reader`, `fixed:alerting:writer` and `fixed:alerting:admin` roles. Add the approver role to `fixed:alerting:admin` only.
  - Update the role snapshots in `pkg/services/ngalert/accesscontrol/testdata/*.snapshot.json` and add the frontend `AccessControlAction` entries.
  - These actions are unscoped. Read access to runs is additionally limited by rule folder access (R12, FR-046).

## R15. Observability

- **Metrics**: Registered in `pkg/services/ngalert/metrics/response_actions.go` with namespace `grafana`, subsystem `alerting`, following `contribute/backend/instrumentation.md`. Labels have low cardinality: no org, rule or action IDs.
  - `grafana_alerting_response_action_runs_total{type, trigger, state}`
  - `grafana_alerting_response_action_run_duration_seconds{type}` (histogram)
  - `grafana_alerting_response_action_approvals_total{decision}`
  - `grafana_alerting_response_link_uses_total{operation, result}`
  - `grafana_alerting_response_action_dedupe_conflicts_total`
- **Logging**: One `Info` line per finished run from logger `ngalert.response-actions`, with the keys `org_id`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state`, `duration_ms`. It never logs request headers or bodies.
- **Usage statistics**: Registered via `usagestats.Service.RegisterMetricsFunc` in the service constructor:
  - `stats.alerting.response_actions.actions.{http,grafana}.count`
  - `stats.alerting.response_actions.attachments.{automatic,manual}.count`
  - `stats.alerting.response_actions.runs.link_share` (a percentage over 7 days)

## R16. Testing approach

- **Go**:
  - Unit tests per package.
  - Use `testing/synctest` for retry backoff, expiry and rate-limit windows, not sleeps (AGENTS.md).
  - Use `httptest.Server` for executor tests: redirects, blocked networks via the dialer, timeout, and truncation.
  - Integration tests named `TestIntegration*` for the store, covering the unique-index race and the approval transaction across SQLite, MySQL and Postgres. One of them runs 1000 simulated episodes with three goroutine "replicas" doing concurrent inserts, for SC-002.
  - A "planted secret" test suite for SC-005. It creates an action with a known secret and asserts that the secret never appears in API responses (list, get, export, provisioning, k8s rule), run records, captured log output, or the frontend curl output.
  - A link forgery suite for SC-006, covering every claim mutation, expiry, the wrong `kid`, and `alg=none`.
- **API integration tests**: in `pkg/tests/api/alerting/api_response_actions_test.go`.
- **Frontend**: Jest and RTL tests with MSW handlers in `public/app/features/alerting/unified/mocks/server/handlers/responseActions.ts`, following the `frontend-testing-strategy` skill and `public/app/features/alerting/unified/TESTING.md`.
- **E2E**: A Playwright spec at `e2e-playwright/alerting-suite/response-actions.spec.ts` for create, test, attach and view-run.
