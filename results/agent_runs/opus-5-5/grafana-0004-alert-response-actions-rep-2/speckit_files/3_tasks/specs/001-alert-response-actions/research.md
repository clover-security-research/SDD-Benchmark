# Research: Alert Response Actions ("Fix it from the alert")

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Nobody was available to answer questions, so each item records the decision taken, why it was taken, and what else was considered. Codebase references are project-relative.

---

## R1. Where the feature lives in the backend

- **Decision**: A new package `pkg/services/ngalert/responseactions/` that holds the action library, rendering, execution, triggering, approvals, response links, the Grafana-actions identity and retention. It is constructed in `pkg/services/ngalert/ngalert.go` (the `AlertNG.init` path) like the other ngalert sub-services, and is wired into the scheduler, the notifier (multi-org Alertmanager) and the API. Domain types go in `pkg/services/ngalert/models/response_actions.go`, persistence goes in `pkg/services/ngalert/store/response_actions*.go` (methods on `DBstore`), following how rules, instances and images are stored.
- **Rationale**: Everything the feature depends on is already inside ngalert: rule models and storage, state transitions (`state.Manager.ProcessEvalResults`), notification delivery (`notifier.MultiOrgAlertmanager`), silences (`notifier.SilenceService`), access control helpers (`ngalert/accesscontrol`) and the ngalert API layer. A sibling package keeps the code in one place without import cycles, and `AlertNG` already receives `secrets.Service`, `featuremgmt`, `accesscontrol`, the SQL store and the HTTP client provider through Wire.
- **Alternatives considered**: A standalone `pkg/services/responseactions` service wired in `pkg/server/wire.go`. Rejected: it would need ngalert internals (state manager, MOA, rule store) and would create cyclic dependencies or require exporting internals. A new App SDK app under `apps/alerting/`: see R2.

## R2. API style: legacy ngalert REST vs. App Platform (Kubernetes-style) resources

- **Decision**: Expose the feature through ngalert's legacy REST API. The endpoints are declared as Swagger definitions in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, and the base handlers are generated (`generated_base_api_response_actions.go`) the same way the ruler, provisioning and history APIs are. Routes live under `/api/v1/alerting/response-actions/...` (authenticated) and `/api/alerting/response-links/...` (the public, unauthenticated confirmation endpoints). Because the ngalert spec is merged into `public/api-merged.json` by `make swagger-gen`, the frontend gets a generated RTK Query client through `@grafana/api-clients/internal/rtkq/legacy` (`pnpm generate-apis`). No hand-written RTKQ endpoints are needed beyond `enhanceEndpoints` overrides.
- **Rationale**:
  1. The guarantees in FR-011, FR-023, FR-024 and FR-017 (exactly once, one approval per person, a single pending→approved transition, a cluster-wide rate cap) need SQL unique constraints and conditional updates inside transactions. App Platform resources over unified storage do not give us those today.
  2. Rule attachments are part of the rule definition, so they flow through the existing ruler, provisioning and export APIs, and through the `rules.alerting.grafana.app` AlertRule kind, without a new storage path.
  3. Run records are high-volume, append-mostly operational data with retention. They do not fit the resource-versioned App Platform model.
  4. The alerting frontend guideline is to prefer generated clients. The legacy generated client meets that guideline.
- **Alternatives considered**: An `Action` kind in a new `apps/alerting/responseactions` app with legacy-SQL-backed storage (the pattern receivers use). This is deferred to GA: it is the long-term direction, but it adds a storage adapter, CUE kinds, manifests and secure-value plumbing to a public-preview scope that is already large. The data model (UIDs, `version` for optimistic locking, `metadata`-like timestamps) is chosen so the library can later be fronted by a kind without migrating data.

## R3. Storing rule attachments

- **Decision**: Add a nullable `response_actions` TEXT column (JSON array) to `alert_rule` and `alert_rule_version`. Map it to `AlertRule.ResponseActions []ResponseActionAttachment` in `pkg/services/ngalert/models/alert_rule.go` and serialize it in `pkg/services/ngalert/store/rules/compat.go`. The field is added to every rule representation:
  - Ruler API: `GettableGrafanaRule` and `PostableGrafanaRule` (`api/tooling/definitions/cortex-ruler.go`) and the compat conversions in `api/compat.go`.
  - Provisioning API and export: `ProvisionedAlertRule` and `AlertRuleExport` (`provisioning_alert_rules.go`), with JSON, YAML and HCL tags.
  - File provisioning: `pkg/services/provisioning/alerting/rules_types.go`.
  - App Platform AlertRule kind: `apps/alerting/rules/kinds/alertRule.cue` (`spec.responseActions`), then `make gen-apps` and the conversion in `pkg/registry/apps/alerting/rules/`.
  - Rule diff and versioning: `AlertRule.Diff`, the `alert_rule_version` copy, and rule history.
  - Terraform: a `response_actions` block on `grafana_rule_group.rule` in `terraform-provider-grafana`. This is an external repository and ships with the 13.3 provider release (spec Assumptions), so it is tracked as an out-of-repo follow-up.
- **Rationale**: This copies the `notification_settings` precedent (`ualert/rule_notification_settings_mig.go`) exactly. Attachments version with the rule, show up in rule history and diff, round-trip through export and import (FR-010), and are kept but inert when the toggle is off (FR-044, US7-1).
- **Alternatives considered**: A separate `alert_rule_response_action` join table. Rejected: it does not version with the rule, needs separate provisioning and export plumbing, and makes round-trip guarantees harder. Storing attachments in `AlertRuleMetadata`: rejected because metadata holds editor-only hints, not behaviour.
- **Validation**: An action UID may appear at most once per rule. Every referenced action must exist in the rule's org when the rule is saved (a provisioning file that references a missing action fails the import with a clear error). Required inputs must have values or defaults. `mode` must be `automatic` or `manual`. Data-source-managed rules reject a non-empty `responseActions`.

## R4. Exactly-once automatic runs across HA replicas (FR-011, SC-001)

- **Decision**:
  1. **Hook point**: `schedule/alert_rule.go` already receives the full `state.StateTransitions` returned by `stateManager.ProcessEvalResults`. Add an optional `ResponseActionTrigger` interface to `schedule.SchedulerCfg` and call `trigger.OnTransitions(ctx, rule, transitions)` right after `ProcessEvalResults` succeeds. The call is non-blocking: it enqueues work for a bounded per-replica worker pool, so evaluation latency is unaffected.
  2. **Transition detection**: a *fire* trigger happens when `PreviousState ∈ {Normal, Pending, NoData*, Error*}` and `State == Alerting`. A *resolve* trigger happens when `PreviousState == Alerting` and `State == Normal` and the attachment has `runOnResolve`. Recovering, NoData and Error are handled the same way notifications handle them (`Recovering` counts as still firing).
  3. **Firing episode identity**: the state's `FiredAt` (the time the episode first moved to Alerting). `FiredAt` is persisted (`ualert/state_firedat_mig.go`) and restored on restart, and every replica evaluates with the same `scheduledAt` tick, so all replicas compute the same value. Resolve runs use the same `FiredAt` with transition `resolve`.
  4. **Deduplication**: each replica tries `INSERT` into `alert_response_run` with `dedup_key = sha256(org_id | rule_uid | action_uid | instance_fingerprint | firedAt_unix_ms | transition)` and a unique index `(org_id, dedup_key)`. The replica whose insert succeeds owns the run and executes it. The others get a unique violation, which is treated as "already handled" (debug log, metric `outcome=deduplicated`). There is no check-then-insert.
  5. **Crash safety**: runs are inserted as `queued` and moved to `running` with a conditional update (`WHERE state='queued'`). A sweeper on every replica marks runs stuck in `queued`/`running` longer than `timeout × (retries + 1) + 2m` as `failed` with error `interrupted`. It does **not** re-execute them, so a job that may have started is never launched twice. The same sweeper handles approval expiry (R9).
- **Rationale**: This meets "no new infrastructure component or coordination service" because it reuses the shared SQL database that HA already requires. It is correct for any number of replicas and any timing. It also works when the evaluation coordinator (`ngalert/cluster/evaluation_coordinator.go`) is enabled and only one node evaluates.
- **Alternatives considered**: Running only on the gossip "primary" (position 0). Rejected: position changes during membership churn, so runs could be duplicated or missed, and it does not cover the HA mode where every replica evaluates. Redis locks: rejected as new infrastructure. Alertmanager-side deduplication (running actions from the notification pipeline): rejected because notifications are grouped, delayed and repeated, so they cannot give per-instance, per-episode semantics.

## R5. Context-safe templating (FR-003, FR-004, FR-005)

- **Decision**: Render with the notification template engine (`github.com/grafana/alerting/templates`, Grafana kind, so the same functions as notification templates). The data object is `{ Labels, Annotations, Values, RuleUID, RuleTitle, Inputs, ExternalURL }`. Safety is applied **per inserted value, not to the output**:
  - **URL**: the URL template is parsed before rendering into its scheme, authority, path, query and fragment parts. Placeholders in the path are path-segment escaped (`url.PathEscape`), and placeholders in the query are query escaped (`url.QueryEscape`). Placeholders in the scheme or authority are only allowed when there is no secure header (FR-005). In that case the rendered authority must parse as a host[:port] with no userinfo, `/`, `?` or `#`. After rendering, the URL must parse, the scheme must be `http` or `https`, and the host must match the template's literal host when the host is not templated.
  - **Headers**: rendered values containing `\r`, `\n` or `\0` fail the render (no silent stripping). Header names are literal and validated with `httpguts.ValidHeaderFieldName`.
  - **JSON body** (`bodyType: json`): each placeholder's output is JSON-string-escaped (without surrounding quotes, so authors write `"host": "{{ .Labels.host }}"`). The complete body must parse as JSON after rendering, otherwise the render fails.
  - **Text body** (`bodyType: text`): no escaping; documented as such.
  - Implementation: the template is pre-processed to wrap every `{{ … }}` action in its context with an escaping pipeline function (`__urlpath`, `__urlquery`, `__json`, `__header`). This is the same idea as `html/template` contextual autoescaping, implemented for our three contexts and applied to the parse tree (`text/template/parse`), not with regexes.
- **Rationale**: Prevents label-controlled data from redirecting requests, smuggling headers or injecting JSON fields (spec edge cases). It fails closed and is unit-testable per context.
- **Alternatives considered**: Escaping after rendering. This is impossible because rendered literals cannot be told apart from inserted values. Asking authors to call `urlquery`/`json` manually: rejected because it is unsafe by default.

## R6. Outbound HTTP, destination policy and redirects (FR-013, FR-014)

- **Decision**:
  - Build the client with `github.com/grafana/alerting/http.NewTLSClient(tlsConfig, dialer.DialContext, transportConfig)`, which is the same constructor, TLS defaults and pool settings as the webhook contact point, with `Proxy: http.ProxyFromEnvironment`. Set the per-request timeout from the action (default 10s, max 60s) with a context deadline.
  - **Destination policy** (`responseactions/destination_policy.go`): a `net.Dialer.Control` hook checks the actual IP being connected to. This covers every redirect hop and defeats DNS rebinding. It blocks loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, so cloud metadata `169.254.169.254` and `fd00:ec2::254` are covered explicitly), unspecified (`0.0.0.0`, `::`), plus operator-configured `blocked_cidrs`, minus operator-configured `allowed_cidrs`. Allow beats the defaults, so an operator can re-enable a loopback automation endpoint. Private ranges are allowed by default.
  - **Proxy caveat**: when a proxy is configured the dialer only sees the proxy address. In that case the request URL's host (and each redirect target) is resolved and checked in `CheckRedirect` and before sending. This is documented as best-effort because the proxy performs the final resolution.
  - **Redirects**: `CheckRedirect` allows at most 5 hops and drops all secure headers (not only the `net/http` sensitive set) when a hop's host differs from the original host. Each hop is recorded in the run's captured request as `redirects[]`.
  - Policy errors surface as `destination not allowed` (error code `destination_blocked`) and the request is not sent.
  - The same client is used for **Test** (FR-008, FR-014).
- **Rationale**: Dial-time enforcement is the only robust SSRF control against redirects and rebinding. Reusing the alerting HTTP client keeps the "same outbound behaviour as webhook" promise.
- **Alternatives considered**: Pre-resolving the host and checking only once. Rejected because it is vulnerable to TOCTOU and rebinding. Reusing `alertingHttp.Client.SendWebhook`: rejected because it does not return response headers or body, which runs must record.

## R7. Secure header storage and the "fixed host" rule (FR-005, FR-006, FR-039)

- **Decision**: Secure header values are encrypted with `secrets.Service.Encrypt(ctx, value, secrets.WithoutScope())`, the same envelope encryption contact-point secure settings use. They are stored as a JSON map `{headerName: base64(ciphertext)}` in `alert_response_action.secure_settings`. Reads return `{"name": "Authorization", "secure": true}` without a value. Updates use the receivers' convention: an omitted value for an existing secure header keeps the stored ciphertext, an explicit new value replaces it, and removing the header deletes it.
  - `secure_origin` stores the literal `scheme://host[:port]` that the secrets were saved for. When an update changes the scheme or host and does not re-supply **every** secure value, it is refused with `409 secure_values_required` (FR-005, spec edge case "Changing an action's destination").
  - Masking: one helper (`responseactions.MaskHeaders`) is used for run capture, run reads, curl export, listings and logs. It masks every secure header plus the response-header deny list (`Set-Cookie`, `Cookie`, `Authorization`, `Proxy-Authorization`, `WWW-Authenticate`, `Proxy-Authenticate`, `X-Api-Key`, `X-Auth-Token`). The mask is the literal `[REDACTED]`. Curl export uses `$GRAFANA_SECURE_<HEADER_NAME>` placeholders.
- **Rationale**: Reuses established encryption and the established write-only API semantics, and closes the "move a secret to another host" vector.
- **Alternatives considered**: Inline secure values from the new secrets-management App Platform service. Deferred along with App Platform (R2).

## R8. Frozen requests for approval-gated runs (FR-022)

- **Decision**: When a run is created as `pending_approval`, the request is fully rendered right away. The masked form goes in `request` (JSON), and the secure header values are copied into `request_secure`, re-encrypted with `secrets.Service` and bound to that run. On approval the executor sends exactly `request` plus `request_secure`. `request_secure` is cleared when the run reaches a terminal state. Grafana actions freeze the resolved operation (for example the silence matchers, or the API method, path and body) in the same way.
- **Rationale**: Approvers approve exactly what executes, and later edits do not leak into pending runs (US4-9).
- **Alternatives considered**: Re-rendering at approval time with a version check that rejects the run if the action changed. Rejected: it is surprising to users and still racy.

## R9. Approvals, quorum and expiry (FR-021 to FR-027, US4)

- **Decision**:
  - Table `alert_response_approval` with unique `(run_id, user_uid)`.
  - **Approve flow** (one transaction):
    1. Load the run `FOR UPDATE` where the dialect supports it. SQLite serializes writes, so it does not need it.
    2. If the state is not `pending_approval`, return the current state (FR-026).
    3. Check eligibility: `alert.actions:approve`, rule read access, not the requester, the run has not expired.
    4. `INSERT` the approval. A unique violation returns `already_approved` ("Already approved by you").
    5. `UPDATE alert_response_run SET approvals_count = approvals_count + 1 WHERE id=? AND state='pending_approval'`.
    6. If the new count is at least the quorum: `UPDATE … SET state='approved' WHERE id=? AND state='pending_approval'`. When exactly one row is affected, this request owns execution.
  - After commit, the owning request executes the run **synchronously**, bounded by the action timeout (max 60s), and returns the result, so the final approver sees the outcome on their page (FR-024). If the client disconnects, execution continues on a detached context.
  - **Reject**: an eligible approver's rejection sets `state='rejected' WHERE state='pending_approval'` (FR-025).
  - **Expiry**: `expires_at = created_at + 2h`. The sweeper (R4) runs `UPDATE … SET state='expired' WHERE state='pending_approval' AND expires_at < now`, and approve or reject requests also check `expires_at` inline.
  - **Automatic runs** have no requester, so any eligible approver may approve.
  - **Notifications** (FR-027): when a pending run is created, the service posts a synthetic alert to the org's Grafana Alertmanager (`MultiOrgAlertmanager.AlertmanagerFor(org).PutAlerts`). Its labels are the instance labels plus `__response_approval_run__=<runUID>`, and its annotations carry the summary "Approval requested: <action> on <rule>". Because the original labels are kept (including `__alert_rule_uid__` and simplified-routing labels), it follows the rule's notification routing. The response-link provider (R11) renders **Approve**/**Reject** buttons for alerts that carry this label. The synthetic alert is resolved (`EndsAt=now`) when the run leaves `pending_approval`.
- **Rationale**: Storage-level uniqueness plus conditional state transitions give at-most-once counting and exactly-once execution under concurrency (US4-5, SC-005). Reusing routing satisfies "rule's notification channels" without new configuration (spec Assumptions).
- **Known trade-off**: the synthetic alert joins the instance's existing notification group, so delivery can wait up to that route's `group_interval` (default 5m). The run also shows in **Response actions → Runs** (filter *Pending approval*) and on the rule's **Runs** tab right away. This is noted for the preview feedback round.
- **Alternatives considered**: Sending directly to the integrations via the receiver-testing path. Rejected: it bypasses silences, mute timings and grouping, and duplicates routing logic. A separate approver channel: out of scope (spec Assumptions).

## R10. Response link signing (FR-029, FR-030, deviation "Link signatures cover all parameters and expire")

- **Decision**: Links are HMAC-SHA256 signed tokens. They are not JWTs from `pkg/services/signingkeys`.
  - **Key**: 256-bit random keys stored in `alert_response_link_key (kid, encrypted_key, created_at, revoked_at)`, encrypted with `secrets.Service`, so the key is protected by the instance's secrets encryption. The key is created on first use (insert-if-absent, so all replicas converge on one active key). Keys are cached in memory for 60s.
  - **Rotation**: a Grafana-server-admin endpoint (`POST /api/v1/alerting/response-actions/admin/link-keys/rotate`) creates a new key and revokes all older keys. Revoked keys immediately fail verification on every replica after the cache TTL (≤60s). This meets "stop working immediately when the instance's link-signing key is rotated".
  - **Token**: `v1.<base64url(deflate(payload-json))>.<base64url(hmac)>`. The HMAC covers the version prefix and the compressed payload bytes. The payload is: `kid`, `jti` (96-bit random), `org`, `rule`, `fp` (instance fingerprint), `lbl` (instance labels, or `lref` when the labels are too large, see below), `op` (`ack|silence|run|approve|reject`), `p` (operation parameters: `d` duration, `s` scope, `m` matchers, `c` comment, `a` action UID, `r` run UID), `iat`, `exp`, and `prv` (preview flag).
  - **Size**: Slack button URLs are limited to 3,000 characters. If the encoded token would make the URL longer than 2,000 characters, the labels are stored content-addressed in `alert_response_link_ref (org_id, hash, labels, last_used_at)` with an upsert and an in-memory LRU, and the token carries `lref=<sha256>`. Refs are pruned once they have not been used for longer than the link validity.
  - **Verification**:
    1. Constant-time HMAC compare against a non-revoked `kid`.
    2. `exp > now`.
    3. `prv == false`.
    4. The org's links are enabled, and the feature is enabled.
    5. The rule still exists and is Grafana-managed.
    6. For `run`: the action is still attached in manual mode.
    7. For `silence`: the duration is at most `max_link_silence_duration`, and the scope is valid.
  - Any failure is a generic refusal (no oracle), and the specific reason is logged at debug.
- **Rationale**: `signingkeys` keys rotate monthly and expire after 33 days, which does not line up with a configurable 7-day validity and can invalidate links early. Asymmetric verification is not needed because only Grafana verifies. HMAC tokens are shorter, and an explicit rotate operation meets FR-030.
- **Alternatives considered**: Opaque random tokens backed by the database (a row per link per notification). Rejected: write amplification (around 5+ links per alert per notification) inside the notification path. JWT via `signingkeys`: rejected for the rotation reasons above.

## R11. Putting buttons and links into notifications (FR-028, FR-033)

- **Decision**: Implement this in the `github.com/grafana/alerting` module through a small, generic hook, and bump the module in `go.mod`:
  - Add `templates.ResponseLinkProvider` to the alerting module:
    ```go
    type ResponseLinkProvider interface {
        Buttons(ctx context.Context, alert *types.Alert) []ResponseButton            // default + per-action buttons
        Sign(ctx context.Context, alert *types.Alert, op string, params map[string]string) (string, error) // for template func
    }
    type ResponseButton struct{ Key, Title, URL string }
    ```
    Pass it through `notify.GrafanaAlertmanagerOpts` into template data construction. `ExtendedAlert` gains `ResponseLinks map[string]string \`json:"responseLinks,omitempty"\`` (keys: `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action_slug>`) and `ResponseButtons []ResponseButton \`json:"-"\``, which are filled only when the provider returns buttons for that alert.
  - **Webhook v1**: `responseLinks` appears per alert in `alerts[]`, because links are per instance. When the notification contains exactly one alert, `responseLinks` is also mirrored at the top level for convenience. The field is omitted when empty, so existing payloads are unchanged for rules without response actions.
  - **Slack v1** (incoming webhook and bot token): an `actions` block of URL `button` elements, appended after the existing blocks or attachments.
  - **Teams v1**: one `Action.OpenUrl` per button in the existing `ActionSet`.
  - **Email**: the Grafana-owned template `emails/templates/ng_alert_notification.mjml` (and `.txt`) renders `.ResponseButtons` per alert. Rebuild with the existing email build step.
  - **Template function** `responseLink`: `{{ responseLink . "silence" "scope=labels" "matchers=region={{ .Labels.region }}" "duration=8h" }}`. The first argument is an `ExtendedAlert`, which carries a hidden (`json:"-"`) reference to the raw alert. The function calls `provider.Sign`. Unknown operations or invalid parameters return a template error. It is registered as a Grafana-kind template function so template validation accepts it. With no provider configured (for example in Mimir), it returns `""`.
  - **Grafana side**: `responseactions/links.Provider` decides per alert whether to emit buttons. The scheduler marks alerts from rules that have attachments (and the feature enabled) with the private annotation `__response_actions__` = compact JSON of manual actions `[{uid,name}]` or `[]`. This annotation is added in `state.StateToPostableAlert` (`state/compat.go`) and stripped from user-visible output like other `__`-prefixed annotations. The provider reads the annotation, `__orgId__`, `__alert_rule_uid__`, the fingerprint and the labels. It returns nothing when the toggle is off or the org has links disabled (FR-037, US7-1).
  - **Template preview** (`api_testing.go` / template test service): uses a provider that signs with `prv=true`, so preview links render but are refused when confirmed (FR-033).
- **Rationale**: Existing contact points need no setup change (FR-028), Mimir and other alerting-module consumers are unaffected (the provider is nil), and the alerting module stays free of Grafana-specific logic.
- **Delivery**: an upstream PR to `grafana/alerting` (owned by `@grafana/alerting-backend`, see `go.mod`), then a `go.mod` bump in a Grafana backend PR. Until the bump lands, everything except the buttons can ship behind the toggle.
- **Alternatives considered**: Asking users to add links via templates only. Rejected because FR-028 requires default buttons. Posting interactive Slack app callbacks: rejected; Slack interactivity requires a Slack app and verified identity, which is out of scope (spec Assumptions).

## R12. Public confirmation page and endpoints (FR-031, FR-032, FR-035, FR-036)

- **Decision**:
  - **Frontend**: the route `/alerting/respond` reads the token from the URL fragment (`#t=…`) so it does not reach server access logs or Referer headers. If the fragment is missing it falls back to `?t=`. The route is registered without `reqSignedIn` in `pkg/api/api.go` (served by `hs.Index`, like `/public-dashboards/:accessToken`). The frontend route is marked `allowAnonymous` and uses a chromeless layout. The page calls `POST /api/alerting/response-links/inspect` (read-only: it returns what the link will do) and shows **Confirm**. Only `POST /api/alerting/response-links/confirm` changes state. GET requests never change state, so chat unfurling and prefetching are harmless (FR-031).
  - **Ack/Silence**: work anonymously. If a session cookie exists, the user's identity is recorded (FR-035). An optional "Your name" field is stored as `unverified_name`. Silences are created through `notifier.SilenceService` with `createdBy = "response-link"` (or the user's login), and the comment is `<comment or default> (via response link <jti-prefix>, unverified name: …)`.
  - **Run/Approve/Reject**: the confirmation page requires login (it redirects to `/login?redirectTo=…` and keeps the fragment). The confirm call goes through the authenticated endpoints (`POST /api/v1/alerting/response-actions/runs`, which accepts `{linkToken}`, and `/runs/{uid}/approve|reject`) with the normal permission checks.
  - **Replay** (spec edge case): `alert_response_link_use` has unique `(org_id, jti)`. A second confirmation of a silence link returns the existing silence ID if that silence is still active, and creates nothing new. If the silence has expired, a new silence may be created while the link is still valid. Acknowledge links are idempotent per `jti`.
  - **Rate limiting** (FR-036): an in-memory token bucket per replica (`golang.org/x/time/rate`), keyed per org (default 30/min burst 10) and per client IP (default 10/min burst 5), held in a bounded LRU. When exceeded it returns `429`. Rate limiting applies to both `inspect` and `confirm`.
  - **CSRF**: the public `confirm` endpoint takes a JSON body, so cross-site form posts cannot reach it, and the standard Grafana CSRF middleware applies to authenticated endpoints.
- **Rationale**: Meets "nothing changes until Confirm", keeps tokens out of logs, and reuses existing silence authorization semantics. Per-replica limits are sufficient for abuse prevention; exact cluster-wide accounting is not required here.
- **Alternatives considered**: Token in the path. Rejected because path tokens end up in access logs. A cluster-wide limiter in the database: unnecessary cost for an anti-abuse control.

## R13. Grafana actions identity (FR-018, FR-019, FR-020, US6)

- **Decision**:
  - Use `serviceaccounts.ExtSvcAccountsService.ManageExtSvcAccount` with slug `grafana-alerting-actions`, created lazily per org on first Grafana-action run or Test. The base permissions are `alert.silences:create` (scope `folders:*`), `annotations:write` and `annotations:create` (scope `annotations:type:*`), and `alert.rules:write` (scope `folders:*`, used by *Pause rule*). Org admins grant extra permissions through `PUT /api/v1/alerting/response-actions/identity/permissions`, which validates them against a **deny list** of action prefixes: `users`, `org.users`, `teams` membership and permissions, `roles`, `permissions`, `serviceaccounts`, `apikeys`, `auth`, `ldap`, `orgs`, `org:`, `settings`, `server`, `licensing`, `plugins:install`, and `datasources:*permissions*`. It then re-calls `ManageExtSvcAccount` with base ∪ granted. Each change is written to the audit trail (R16).
  - **Built-in operations** run in-process against ngalert services (`SilenceService`, `annotations.Repository`, rule store update for pause). They use the identity's `identity.Requester`, obtained from `authn.Service.ResolveIdentity(ctx, orgID, "service-account:<id>")`, so authorization is real.
  - ***Grafana API request***: an HTTP call to Grafana's own server at `[unified_alerting.response_actions] grafana_api_url`. It defaults to the local listener derived from `[server]` protocol, `http_addr` and `http_port`, analogous to `[rendering] callback_url`. It authenticates with the external service account's token (`ExtSvcAccountsService` already manages per-slug encrypted tokens for plugins). This exact origin is the only exemption from the destination policy. Before sending, the path is normalized (percent-decoded, `path.Clean`, lower-cased) and must start with `/api/` or `/apis/`. It is refused if it matches the restricted-operations deny list: `/api/users`, `/api/user`, `/api/org/users`, `/api/orgs`, `/api/org` (except `GET /api/org`), `/api/teams/*/members`, `/api/access-control`, `/api/serviceaccounts`, `/api/auth/keys`, `/api/admin`, `/api/ldap`, `/api/sso-settings`, `/apis/iam.grafana.app/**`, and `/apis/*/namespaces/*/users|teams|serviceaccounts|rolebindings|roles**` (FR-020, US6-5). Refusal is a permanent failure (`operation_restricted`).
  - **Authoring**: creating or updating an action of type `grafana` with operation `api_request` requires `alert.actions:write` **and** the org Admin role (`ac.ReqOrgAdmin`) (FR-020).
- **Rationale**: The identity is independent of user accounts (US6-2) and least-privilege by default (spec deviation). Defense in depth: even if an admin grants a broad permission, the path deny list still applies, and vice versa.
- **Alternatives considered**: A regular service account visible in the SA admin UI. Rejected: org admins could assign arbitrary roles there, which bypasses the deny list. A synthetic in-memory `StaticRequester`: rejected because it cannot call the HTTP API and has no audit identity. Admin role (PRD): rejected (spec deviation).

## R14. Rate cap per org (FR-017, US7-2)

- **Decision**: A cluster-wide fixed one-minute window in `alert_response_rate (org_id, window_start, count)` with unique `(org_id, window_start)`. Before a run moves to `running`: `UPDATE … SET count=count+1 WHERE org_id=? AND window_start=? AND count < limit`. If 0 rows are affected, the service tries `INSERT (org, window, 1)`. A unique violation leads to one more `UPDATE` attempt. If that still affects 0 rows, the run is `failed` with error `rate_limited` (recorded, never dropped). Windows older than 10 minutes are pruned by the sweeper. Tests and runs that only reach `pending_approval` do not consume capacity. Approved executions do.
- **Rationale**: The cap must hold across replicas. A per-replica limiter would allow N×limit.
- **Alternatives considered**: An in-memory limiter divided by the replica count. Rejected because the replica count is unknown and changes.

## R15. Retries (FR-016)

- **Decision**: Automatic runs retry at most twice, with exponential backoff (1s, 4s, ±20% jitter), only for errors where the request was never delivered (dial, DNS, TLS handshake, or connection refused before the request was written, detected with `httptrace.WroteRequest` not having fired) or a `503` response. The per-action opt-in `retry.onServerError` adds other 5xx responses and timeouts. Manual, link and approved runs follow the same policy. Tests never retry. The run records `attempts`. Retries run in the owning replica's worker and are bounded by a total deadline.
- **Rationale**: Avoids double-launching non-idempotent jobs (spec deviation).

## R16. Audit, metrics and logging (FR-045, FR-046)

- **Decision**:
  - **Metrics** are registered in `pkg/services/ngalert/metrics/response_actions.go` on the ngalert registerer, with the `grafana_alerting_` namespace, following `contribute/backend/instrumentation.md`. They have bounded labels and no org, rule or action labels:
    - `grafana_alerting_response_action_runs_total{type,trigger,state}`
    - `grafana_alerting_response_action_run_duration_seconds{type}` (histogram)
    - `grafana_alerting_response_action_approvals_total{decision}`
    - `grafana_alerting_response_link_uses_total{operation,result}`
    - `grafana_alerting_response_action_deduplicated_total`
    - `grafana_alerting_response_action_rate_limited_total`
  - **Logging**: one `Info` line per finished run with `org`, `rule_uid`, `action_uid`, `run_uid`, `trigger`, `state`, `duration_ms`. It never includes headers or bodies. A unit test asserts that a secure value never appears in captured log output.
  - **Audit**: a durable audit table `alert_response_audit (org_id, actor, action, target_kind, target_uid, details_json, created_at)` with an org-admin read endpoint. It records action create, update and delete, identity permission changes, approvals and rejections, link silences and acknowledgements. Entries follow run retention (default 30 days) unless the operator configures a longer `audit_retention`. Grafana Enterprise's auditing picks up the same events from the HTTP requests automatically, and OSS gets the table.
- **Rationale**: Org admins can see who changed what in OSS, where there is no enterprise auditing.
- **Alternatives considered**: Logs only. Rejected because org admins in Cloud cannot read server logs.

## R17. Permissions and roles (FR-012, FR-043)

- **Decision**:
  - **New actions** in `pkg/services/accesscontrol/models.go`: `alert.actions:read`, `alert.actions:write`, `alert.actions:approve`, all unscoped (org-level), as the spec defines them.
  - **Fixed roles** in `pkg/services/ngalert/accesscontrol/roles.go`: `fixed:alerting.actions:reader` (Viewer), `fixed:alerting.actions:writer` (Editor; includes reader), `fixed:alerting.actions:approver` (Admin). Add reader to `fixed:alerting:reader` and writer to `fixed:alerting:writer`.
  - **Respond permission** for manual runs: the same evaluator as silence creation for a rule (`createRuleSilenceEvaluator(folderUID)` in `ngalert/accesscontrol/silences.go`, which accepts `alert.silences:create` scoped to the folder, or the legacy `alert.instances:create`). It is exposed as `RuleResponseAccess.AuthorizeRespond(ctx, user, rule)`.
  - **Run visibility**: rule read access (`AuthorizeAccessToRuleGroup` / folder `alert.rules:read`). Listing filters by the folders the user can read, using the `folder_uid` column stored on runs. **Test** runs are visible only with `alert.actions:write` (FR-008).
- **Rationale**: Matches the spec's permission model and existing alerting folder scoping.

## R18. Configuration and feature toggle (FR-044)

- **Decision**:
  - **Feature toggle** `alertingResponseActions` in `pkg/services/featuremgmt/registry.go`: `FeatureStagePublicPreview`, owner `grafanaAlertingSquad`, `FrontendOnly: false`, `Expression: "false"`, `Generate: {LegacyGo: true, LegacyFrontend: true}`. Then run `make gen-feature-toggles`.
  - **Settings section** `[unified_alerting.response_actions]` in `conf/defaults.ini` and `conf/sample.ini`, parsed into `UnifiedAlertingResponseActionsSettings` in `pkg/setting/setting_unified_alerting.go`:
    - `enabled = true`: instance kill switch; it only matters when the toggle is on.
    - `run_history_retention = 720h`
    - `max_executions_per_minute = 60`
    - `link_validity = 168h`
    - `max_link_silence_duration = 24h`
    - `outbound_allowed_cidrs =`
    - `outbound_blocked_cidrs =`
    - `grafana_api_url =`
    - `worker_concurrency = 8`
    - `audit_retention = 720h`
  - **Org setting** "response links enabled" (default true) is stored in `alert_response_org_settings`.
  - **Feature off**: when the toggle or `enabled` is off, routes return `404`, the scheduler hook is not installed, the link provider returns no buttons, nav items are hidden, the rule editor step is hidden, and attachments in rule payloads are still accepted and stored (preserved, inert).

## R19. Frontend architecture

- **Decision**: All UI goes under `public/app/features/alerting/unified/`, using React function components, `@grafana/ui` layout primitives (`Stack`, `Box`), `useStyles2`, react-hook-form (as in the rule editor), the generated legacy RTKQ client with `enhanceEndpoints` for tag invalidation, i18n via `t()`/`<Trans>` and `make i18n-extract`, and `@grafana/e2e-selectors` for key controls.
  - **Pages**: *Response actions* (library list), *Action editor* (HTTP and Grafana forms, secure header field, Test drawer), *Runs* (filterable list), *Run details* (request and response, approvals, **Copy as curl**), *Respond* (public confirmation), and *Settings → Response actions* (org admin: links on/off, identity permissions).
  - **Rule editor**: a new `ResponseActionsStep` section after `NotificationsStep`, shown for Grafana-managed rules when the toggle is on.
  - **Rule viewer**: a new `Runs` tab and a **Run action** menu in the instance rows (`tabs/Instances.tsx`) and the alert list instance view. The timeline shows runs and acknowledgements merged with state history.
  - **Navigation**: the alerting nav (`pkg/services/navtree/navtreeimpl/navtree.go`, backend) gets a *Response actions* item gated on the toggle and `alert.actions:read`.
  - **Tests**: Jest, React Testing Library and MSW handlers in `mocks/server/handlers/responseActions.ts`, following `TESTING.md` and the `frontend-testing-strategy` skill, plus Playwright specs under `e2e-playwright/alerting-suite/`.
- **Rationale**: Follows `public/app/features/alerting/unified/AGENTS.md`.

## R20. Testing strategy (AGENTS.md "Write tests", synctest)

- **Decision**:
  - **Go unit tests**: renderer context safety (table tests of hostile labels), destination policy (IPv4, IPv6, mapped addresses, redirects, rebinding via a fake resolver), token sign and verify (tamper every field, expired, revoked kid, preview), masking across all surfaces, retry classification, quorum logic. Time-based behaviour (backoff, expiry sweeper, rate windows, link expiry) uses `testing/synctest` instead of sleeps.
  - **Integration tests** (`TestIntegration*`, SQL matrix): the dedup unique index under concurrent inserts from N goroutines with separate DB sessions, concurrent approvals (same user twice, two users at quorum), the rate window, retention, and the migrations.
  - **API tests**: `pkg/tests/api/alerting/api_response_actions_test.go` covers permissions per role (Viewer, Editor, Admin, approver), secure-value redaction on every read surface, and link confirm flows.
  - **HA test** for SC-001: a test harness with 3 schedulers or state managers sharing one DB, driving 1,000 episodes against an `httptest` target and asserting exactly one request per episode.
  - **Frontend**: component tests per page plus Playwright e2e for create, test and attach, and for link confirm.
