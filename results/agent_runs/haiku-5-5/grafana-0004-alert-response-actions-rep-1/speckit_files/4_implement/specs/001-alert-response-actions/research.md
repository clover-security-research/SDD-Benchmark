# Research: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical choice in the plan. Each entry gives the decision, the rationale, and the alternatives considered. Items marked **Open (verify)** were not confirmed against code during this step and must be checked as the first task of their area.

## Findings from the codebase

These facts were confirmed by reading the repository on 2026-12-24.

- Backend alerting lives in `pkg/services/ngalert/`. Its sub-packages include `api/` (HTTP handlers and generated base API), `notifier/` (Alertmanager, contact points, secure settings in `crypto.go`), `schedule/` (rule evaluation loop, `AlertsSender` interface), `state/` (state manager, `historian/`, template functions in `state/template/funcs.go`), `store/` (`database.go`, `rules/`, `alertmanager.go`), and `metrics/`.
- The webhook and other integrations come from the external module `github.com/grafana/alerting` (pinned in `go.mod`, owned by `@grafana/alerting-backend`). Changes to notification payloads may need a change in that module as well as in this repo.
- **Verified (T007, module `v0.0.0-20261113222548-56ba26dfa050`, in `$(go env GOMODCACHE)`)**: payloads are built in `receivers/webhook/v1/webhook.go` (`webhookMessage` embeds `templates.ExtendedData`; alerts are `templates.ExtendedAlert`, `templates/template_data.go:116`), `receivers/slack/v1/slack.go` (attachments; per-contact-point `SlackAction` buttons are static config, `receivers/slack/v0mimir1/config.go:381`), `receivers/teams/v1/teams.go` (`Action.OpenUrl` exists, `:212`, card content comes from the template), and `receivers/email/v1` (template-based). **No per-alert `responseLinks` or link-button input exists.** The only per-alert hook is `receivers.ApplyExtraData` (`receivers/util.go:246`), which sets `ExtendedAlert.ExtraData` serialized as `enrichments` (`template_data.go:133`) from a `receivers.ExtraDataKey` context value. No producer exists in this repo. **Cross-repo change needed** in `grafana/alerting`: a first-class per-alert link input for the Slack, Teams and email builders, and a `responseLinks` field on `ExtendedAlert` for webhook, followed by a version bump in `go.mod`. Interim option for webhook only: supply `{"responseLinks": ...}` through the enrichments context value, which changes the emitted key to `enrichments.responseLinks`.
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
- **Verified (T005): `StartsAt` is NOT identical across replicas. The episode key in this decision must change.**
  - Each replica keeps its own in-memory state. `StartsAt` is set from that replica's `result.EvaluatedAt` on the transition to Alerting (`pkg/services/ngalert/state/state.go:435`, `:462`; `SetAlerting` at `state.go:162-170`).
  - No leader, lease or lock gates evaluation. A search of `pkg/services/ngalert/schedule/` for leader, lease and lock finds nothing.
  - Persistence is write-only in steady state. The sync and async persisters write (`state/persister_sync.go`, `state/persister_async.go`). The DB value is read back only by `Manager.Warm` at startup (`pkg/services/ngalert/evaluation_runner.go:49`, mapping `CurrentStateSince` to `StartsAt` at `state/compat.go:234`).
  - Each replica overwrites the same instance row with its own `StartsAt`, so the stored value is last-writer-wins.
  - **Required change**: derive the episode identity from a value shared by all replicas. Options: a DB-assigned episode id set by a conditional update on the alert instance row (first writer wins), or a dedupe key that does not use `StartsAt`. Decide before the dispatcher task. The R10 multi-replica test fails with the current key.
  - **Decision (implemented; replaces `episode_start` in the dedupe key above)**: the episode identity is a DB-assigned episode UID held in table `ngalert_response_action_episode`, one row per `(org_id, rule_uid, fingerprint)`. Its `episode_uid` is empty while the instance is not firing.
    - Normal to Alerting (`Dispatcher.OpenEpisode`): if the row is missing, insert it with a proposed UID. A unique-index conflict means another replica won. If the row exists and holds a UID, join it. If it is empty, claim it with `UPDATE ... SET episode_uid = ? WHERE ... AND episode_uid = ''`. Only the replica whose write touches one row owns the episode. Every other replica reads the same UID.
    - Dedupe key: `org_id | rule_uid | fingerprint | episode_uid | attachment_uid`. The run that fires on resolve appends `| resolved`. The unique index on `(org_id, dedupe_key)` still decides which replica records the run.
    - Alerting to Normal (`Dispatcher.CloseEpisode`): a conditional update clears the UID and returns the closed UID, so only the replica that closes the episode creates its resolve run. The episode is closed even when no attachment runs on resolve, so a later firing is not joined by mistake.
    - `StartsAt` is kept on the run as `episode_start` for display only. Each replica writes its own value, so it is not part of the key.
    - Known limits: a replica that sees a transition late can race a fast flap (fire, resolve, fire within one evaluation interval across replicas), and that can open a second episode. An episode resolved while no replica was running is joined by the next firing and its first run is suppressed. Both are edge cases to revisit before GA.
    - Multi-replica proof: `TestIntegrationDispatcherMultiReplica` (three dispatchers on one database, one run and one target call).

## R3. Execution, retries and restarts

- **Decision**: Executions run asynchronously so rule evaluation is not blocked. Automatic runs retry twice with exponential backoff (1 s, then 4 s, with jitter) on network errors and 5xx responses only (FR-013). Other failures are final. The final state (`succeeded` or `failed`) and the attempt count are written to the run record. If a replica restarts while a run is `running`, a recovery sweep marks it `failed` with reason `interrupted`. Automatic runs are not re-executed after a restart.
- **Rationale**: Re-executing after a restart could call a non-idempotent target twice, which is the exact problem this feature exists to fix. Failing the run visibly is safer and auditable.
- **Alternatives considered**: resume the retry after restart (rejected: risks duplicate side effects); queue in an external broker (rejected: new infrastructure).
- **Verified (T009)**: `grafana/alerting` exposes the transport options, so `pkg/infra/httpclient` is not needed for parity.
  - Notifier HTTP options are `commoncfg.HTTPClientOption` values passed in `receivers.NotifierOpts.HttpOpts` (`receivers/factory.go:27`).
  - The `http` package provides `NewClient` (`http/client.go:51`), `WithUserAgent` (`:114`), `WithTransportConfig` for pool limits (`:121`, `http/tls.go:23`) and `WithDialer` (`:127`). The default dial timeout is 30 s (`client.go:39-63`).
  - Per-contact-point proxy settings come from `ProxyConfig` (`http/config.go:58`, UI schema `http/schema.go:44`).
  - The module sets no request timeout, so the executor must enforce its own timeout through the context.
  - **Decision**: build the response-action client with `github.com/grafana/alerting/http` (`NewClient` with the same transport and dialer options as webhook), and set the action timeout (≤ 60 s) in the executor context. Confirm the proxy default when T033 is implemented.
  - Do not reuse `pkg/services/notifications/webhook.go:115-126` (`NewTLSClient`). It hardcodes a 30 s timeout and is the legacy `SendWebhookSync` path, not the contact-point path.

## R4. Secure header storage and masking

- **Decision**: Secure header values are encrypted with the same secrets service used for contact-point secure settings (`pkg/services/ngalert/notifier/crypto.go` pattern), stored in an encrypted JSON column. API reads replace them with a `secure` marker (FR-004). Run records store the request headers with secure values replaced by the placeholder `<secure>` at record time, so plaintext never enters the run table (FR-031).
- **Rationale**: Masking at write time means no read path can leak the value by mistake, which is stronger than masking only in the API layer (SC-006).
- **Alternatives considered**: mask only at read time (rejected: plaintext stays in run rows and in backups); drop secure headers from run records (rejected: loses the "request as sent" audit value).
- **Consequence**: **Copy as curl** emits `<secure>` where a secure header was sent. This is the only documented deviation from "reproduces the request as sent" and must be called out in the UI help text and in `contracts/rest-api.md`.

## R5. Response links: signing, confirmation, and no-login access

- **Decision**: A link token is `base64url(payload) "." base64url(HMAC-SHA256(key, payload))`. The payload contains version, org ID, rule UID, fingerprint, operation, parameters (duration, scope, matchers, comment) and issue time. The HMAC key is a purpose-specific subkey derived with HKDF from a persistent link key, with the label `alerting.response-links.v1`. Verification uses constant-time comparison. Links are valid while the rule exists (FR-025), so the payload does not carry a rule version.
- **Key decision (rotation fix)**: the link key is not the month-scoped key from `pkg/services/signingkeys`. `signingkeys` keys are scoped to the month, and `signingkeystore` deletes rows 33 days after they are created (`cleanupExpiredKeys`). A link issued in December would stop verifying in January, and a lookup by key ID stored in the token would still fail once the row is deleted. The link key is one ECDSA P-256 key, created once and stored in the kvstore (`alerting.response-links`, org 0) encrypted with the secrets service (`LinkKeyStore`, `responseactions/linkkey.go`). It stays until the database is replaced. Changing the secret key makes the stored key undecryptable, so `LinkKeyStore` returns an error rather than creating a new key, which would silently break every link.
- **Known limitation**: two replicas that create the key at the same moment on a fresh database can each write one. Each replica then signs with the value it reads back, so links the other replica issued before a restart do not verify. The window exists once per database.
- **Test**: `TestLinkSurvivesMonthChange` issues a link in December and verifies it in January with a new key store and an injected clock.
- **Confirmation flow**: `GET /alerting/respond/{token}` renders a server-side HTML confirmation page and changes no state (FR-023). `POST /alerting/respond/{token}` (with a CSRF-safe form token bound to the signed link) performs the operation. Acknowledge and silence routes are mounted without Grafana session auth. Run and approve routes require a normal Grafana login and redirect to login when unauthenticated (FR-022).
- **Rationale**: Server-rendered HTML lets a phone user with no Grafana account act without loading the SPA or needing a session. Using `html/template` for the page and escaping all values avoids XSS (`AGENTS.md` security rule). The signature binds operation and parameters, so a parameter tampered with in the URL fails verification (FR-024).
- **Alternatives considered**: a React confirmation page (rejected: requires a Grafana session or a bootstrapped public SPA route, which fails SC-002 for chat-only users); signed JWT (rejected: a custom compact token is simpler and has no library surface to misuse).
- **Verified (T006)**:
  - Existing no-login POST routes are plain top-level registrations with no auth middleware: `pkg/api/api.go:248` (`/api/user/invite/complete`) and `:255-256` (password reset). GET equivalents use `reqNoAuth` (`api.go:92`, `:258`). `reqNoAuth` (`pkg/middleware/auth.go:275`) only enforces login when `forceLogin` is set, so it is not a session requirement.
  - **Mount recipe**: register `r.Post("/alerting/respond/:token", routing.Wrap(...))` and the matching GET in `registerRoutes()` in `pkg/api/api.go`, with no `reqSignedIn` and no `authorize`. Run and approve stay under `reqSignedIn` (pattern at `api.go:224`).
  - **Route precedence**: segment subtrees are tried before the trailing `*` leaf (`pkg/web/tree.go:304-340`, `:377`), so `/alerting/respond/:token` wins over `r.Get("/alerting/*", reqSignedIn, hs.Index)` (`api.go:224`) whatever the registration order.
  - **CSRF**: global middleware `m.UseMiddleware(hs.Csrf.Middleware())` (`pkg/api/http_server.go:712`) runs on every route. `pkg/middleware/csrf/csrf.go` `check()` returns nil (skips) when there is no login cookie, for HEAD, OPTIONS and TRACE, and for paths added by `AddSafeEndpoint`. Otherwise the `Origin` host must match the request host or a trusted origin, else 403. Consequences: chat-only POSTs (no cookie) pass. A logged-in cross-site POST is rejected. `AddSafeEndpoint` matches the exact path (`csrf.go:151`), so it cannot cover tokenized paths. Keep the form CSRF token from the spec, or add a prefix exemption in `csrf.go`.
  - **`X-Grafana-Org-Id`**: read only by org resolution in the authn service (`pkg/services/authn/authnimpl/service.go:498-517`, `orgIDFromHeader` at `:585`). A no-login handler must take the org from the verified token payload and never from this header.

## R6. Approvals

- **Decision**: An approval is a row in `ngalert_response_action_approval` with unique `(run_uid, approver_key)`. The approver key is the Grafana user UID, or the chat display name with its source (`slack`/`teams`) for chat-sourced decisions, which the spec allows as informational only. Quorum is met when `count(approve) >= quorum`. The state change `pending_approval → running` is a conditional `UPDATE ... WHERE state = 'pending_approval'`, so exactly one concurrent approver triggers execution. Expiry is two hours from request; expiry is checked on every approve call and by a periodic sweep that marks overdue pending runs `expired`.
- **Approval requests (T076, deferred)**: approvers are not notified yet. Sending them through the rule's notification route needs a synthetic alert with the Approve link to reach the rule's receivers, which the state and notifier code does not offer yet. Approvers can still approve through the Grafana run page and the approval API, and the Approve link verifies and records the approval. The send is the next step.
- **Run and approve links (T075)**: `RunLinks` (`responseactions/link_runner.go`) implements `LinkRunner`. It maps `ErrSelfApproval` to 403, `ErrRunNotPending` to 409, and an already-counted approval to the "Already approved" page.
- **Rule for the requester**: applies to manual runs only; the requester is the user who requested the run (FR-015). Automatic runs accept any approver with the approve permission (spec Assumptions).
- **Rejection**: any rejection ends the run as `rejected` and the target is never called (FR-019).
- **Alternatives considered**: a separate approval-workflow service (rejected: out of scope); allow approvals to be counted without the unique key (rejected: fails FR-018).

## R7. Action library storage and the App SDK question

- **Decision**: The action library (`ResponseAction` resource) is stored in SQL tables owned by `ngalert`. Its public API is served by HTTP routes under `/api/alerting/response-actions` (documented in `contracts/rest-api.md`). Runs, approvals, test and attachment routes use the same group.
- **Conflict flagged**: `public/app/features/alerting/unified/AGENTS.md` says new RTK Query endpoints should not be hand-written when a generated client exists. No generated client exists for these routes.
- **Decision (T004): accepted exception.** The library stays on the HTTP route group under `/api/alerting/response-actions`, served by ngalert. The frontend uses the small, reviewed RTK Query slice in T024. The App SDK is not adopted for this release.
- **Rationale**:
  - The SDK can express the shape. Kinds declare per-kind subresource routes (`apps/alerting/notifications/kinds/receiver.cue:43-57`, a POST `test`) and manifest-level routes (`kinds/manifest.cue:21-29`). So create, update, delete, list and test are feasible.
  - The data does not fit. The design uses ngalert SQL tables with foreign keys between rules, attachments, runs and approvals (R6, R8). Kinds are wired through `pkg/registry/apps/alerting/notifications/register.go`, which references unified storage. Moving the library would mean a new storage design, which must meet the rules in `pkg/storage/unified/AGENTS.md`.
  - The link routes are plain HTTP (R5) and gain nothing from the SDK. Adding a kind also adds a `make gen-apps` cycle to a preview feature.
  - Revisit for GA if the library moves to unified storage.
- **Rationale**: Choosing the HTTP route group keeps the backend change self-contained and avoids a new App SDK kind for a feature still in preview. The App SDK question was verified under T004 (see Decision).
- **Alternatives considered**: App SDK kind now (rejected for this release under T004; revisit for GA); a new separate service (rejected).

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
- **Usage statistics**: counts of actions by type, attachments by mode and the share of link-initiated runs are emitted through the existing alerting usage-stats collector. **Verified (T010)**: there is no usage-stats code under `pkg/services/ngalert/`. The collector is `pkg/infra/usagestats/statscollector/service.go`. Its collector list is at lines 84-96 (`us.RegisterMetricsFunc(c)` for each). Alert counts come from `collectSystemStats` (`:136`, `:158`, `:180`), which reads `pkg/services/stats` (`stats/models.go:27`). `collectAlertNotifierStats` (`:237`) is the closest pattern. **Decision**: add `collectResponseActionStats` to that list. Its counts must come from a query in `pkg/services/stats` or an injected provider, not from importing ngalert into `pkg/infra` (avoid import cycles).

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
