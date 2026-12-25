# Phase 0 Research: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions, so every open point was decided here. The Technical Context of the plan has no remaining NEEDS CLARIFICATION. Each entry gives the decision, why, and what else was considered. Findings about the code base were checked against this checkout; findings about `github.com/grafana/alerting` were checked against the pinned version `v0.0.0-20261113222548-56ba26dfa050`.

Items a human should confirm are collected in [Open points for confirmation](#open-points-for-confirmation) at the end.

---

## R1. Where the data lives

**Decision**: New SQL tables created by a migration file in `pkg/services/sqlstore/migrations/ualert/`, accessed with xorm through stores in `pkg/services/ngalert/actions/store/`. Attachments are a JSON column `response_actions` on `alert_rule` and `alert_rule_version`, like `notification_settings` and `metadata`. Per-org switches go in `kvstore`.

**Rationale**: The guarantees in FR-018, FR-023 and FR-026 are built on unique indexes and conditional updates (`UPDATE ... WHERE state = ?` and checking rows affected). These behave the same on SQLite, MySQL and PostgreSQL and need nothing but the shared database (FR-056). Alert rules, their versions and alert instances are stored this way today, so rule versioning and restore carry attachments with no extra work.

**Alternatives considered**: An App SDK kind under `apps/alerting/` backed by unified storage: rejected for the preview because run rows are high-volume, need atomic compare-and-set across rows, and unified storage is deployed at its own cadence. A separate attachment table: rejected because the spec makes attachments part of the rule definition (FR-016) and a column gets versioning for free.

## R2. Package layout

**Decision**: One package `pkg/services/ngalert/actions/` with sub-packages `store`, `render`, `httpguard`, `grafanaops`, `identity`, `links`. Wired in `pkg/services/ngalert/ngalert.go`; HTTP handlers in `pkg/services/ngalert/api/` using the generated-API tooling (`tooling/definitions` → `generated_base_api_*.go`).

**Rationale**: Matches how `notifier`, `state`, `schedule` and `provisioning` are organised. Keeping `httpguard` and `render` separate makes the two security-critical pieces small and testable on their own.

**Alternatives considered**: A top-level `pkg/services/responseactions`: rejected, the feature is part of alerting and needs ngalert internals (state manager, rule store, silence service).

## R3. Exactly once per firing episode

**Decision**: An *episode latch* table, `alert_action_episode`, with a unique index on `(org_id, rule_uid, action_uid, instance_hash)`.

- When a replica observes an instance of a rule with automatic attachments change into `Alerting`, it tries to open the latch: insert the row, or, if a closed row exists, update it with `WHERE state = 'closed'`. Only the replica whose statement affects one row creates the run. Every other replica, and every later evaluation, finds the latch open and does nothing.
- When a replica observes the instance return to `Normal`, it closes the latch with `UPDATE ... WHERE state = 'open'`. The replica whose update affects one row creates the on-resolve run if the attachment asks for one.
- The run row is inserted in the same transaction as the latch change, so a latch can never be taken without its run being recorded.

**Rationale**: The PRD's "look for a run, then insert" allows two replicas to both run the action. A key made only of the state's `FiredAt` timestamp would be simpler, but replicas can disagree on the evaluation in which an instance first fires (query timing), giving two different keys and a duplicate. The latch is independent of timestamps: the first observer wins and the episode stays claimed until someone observes the resolve.

**Details decided**:

- Firing means `eval.Alerting` only. `Recovering` and `Pending` do not open or close an episode. `NoData` and `Error` count only when the rule maps them to `Alerting`.
- Only transitions produced by evaluation trigger runs. State resets caused by pausing, editing or deleting a rule (`ResetStateByRuleUID`, `DeleteStateByRuleUID`) close the latch without an on-resolve run.
- `instance_hash` is the fingerprint of the instance's label set, the same identity the state cache uses.
- Stale latches (the resolve happened while every replica was down) are closed by the sweeper when the persisted alert instance is absent or not alerting for longer than twice the rule interval plus the state save period. No run is created for such a close.

**Alternatives considered**: Unique key including `FiredAt` (above). Gossip or the HA evaluation coordinator: rejected, FR-056 allows the database only. Advisory locks: not portable to SQLite.

## R4. Where automatic runs are triggered

**Decision**: In `pkg/services/ngalert/schedule/alert_rule.go`, the scheduler already calls `stateManager.ProcessEvalResults` and discards the returned `StateTransitions`. The plan passes them to `actions.Dispatcher.OnTransitions(ctx, rule, transitions)`. The dispatcher returns immediately when the feature is off, the rule has no attachments, or no transition enters or leaves `Alerting`. Otherwise it performs the latch change and run insert (one short transaction per affected instance and action) and hands the run to a bounded worker pool. Sending never happens on the evaluation goroutine.

**Rationale**: The state manager already detects firing and resolving (spec assumption on reuse). Doing only the claim on the evaluation path keeps the cost to zero for rules without attachments and to one small write per real transition for the others (SC-012). Claim-before-queue means a full worker pool cannot lose a run silently.

**Alternatives considered**: A new `Historian` backend: rejected, historians are fire-and-forget and may be configured away. Polling `alert_instance`: adds latency and load. Hooking the Alertmanager: fires per notification, which is the webhook problem the feature exists to remove.

## R5. Execution, retries and crashes

**Decision**: The replica that created the run executes it in a worker pool (default 8 workers per replica, bounded queue). Automatic runs that fail with a connection error or a 5xx answer are retried after about 2 s and then about 10 s, with jitter, in process. Each attempt is appended to the run's `attempts` list. Every attempt carries the headers `X-Grafana-Action-Run-Id: <run uid>` and `X-Grafana-Action-Attempt: <n>`. A run stores `deadline_at` (start + (timeout × 3) + backoff + margin); the sweeper marks runs still `running` after that as `failed` with reason `interrupted`. Interrupted runs are never re-executed. If the queue is full the run is recorded as `failed` with reason `executor_saturated`.

**Rationale**: FR-019 and the "replica stops mid-run" edge case. Re-executing after a crash would risk a duplicate, which is the worse failure for this feature.

**Alternatives considered**: A durable work queue with leases so another replica can take over: rejected for the preview as it brings back the duplicate risk and more moving parts.

## R6. Request templating that alert data cannot reshape

**Decision**: Go `text/template` with the same function set as notification templates, plus positional escaping added by the `render` package.

- Alert values are always passed as template *data*. Template source is only ever what the action author saved, so alert data is never parsed as template code.
- **URL**: at save time the URL template is parsed and each `{{ }}` action is classified by position. Actions are forbidden in the scheme, user-info and port. Actions in the host are allowed only when the action has no secure headers, and their output must be a valid host name made of letters, digits, dots and hyphens. Actions in the path are passed through `url.PathEscape`, and a value of `.` or `..` fails the run. Actions in the query are passed through `url.QueryEscape`. The escaper is attached to each action's pipeline by walking the parse tree, so the author cannot forget it. After rendering, the URL is parsed again and its scheme, host and port are compared with what the saved template fixes; a difference fails the run.
- **Headers**: rendered values containing CR or LF fail the run.
- **Body**: plain `text/template`. A `toJson` helper encodes a value as a JSON literal including its quotes. The editor warns when a body with a JSON content type inserts a label, annotation, value or input without it (FR-004).
- Missing label renders empty; a missing required input fails the run before anything is sent, naming the input.
- Secure header values are not part of the template data (FR-003).
- **Grafana API request path** (FR-011): actions allowed only as whole path segments, escaped the same way.

**Rationale**: Label and annotation values often come from outside the org's control. Escaping by position, done by the engine instead of the author, is the same idea as `html/template` and removes the injection class instead of relying on documentation.

**Alternatives considered**: `html/template`: wrong escaping contexts for URLs and JSON. A structured request builder with no free-form body: too limiting for automation tools. Validating only after render: kept as a second check, not sufficient alone.

## R7. Outbound HTTP: destinations, redirects, secrets

**Decision**: A dedicated client in `actions/httpguard`.

- `net.Dialer.Control` inspects the IP address actually being connected to, after DNS resolution, and applies the deny and allow lists there. This covers names that resolve to blocked addresses and DNS rebinding.
- Blocked by default: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`), the unspecified addresses, and the IPv6 instance-metadata address `fd00:ec2::254`. IPv4-mapped IPv6 addresses are unwrapped before checking. Private ranges stay allowed by default because the PRD's in-cluster flows need them. Operators add entries with `denied_destinations` and `allowed_destinations` (host names, IPs, CIDRs).
- The client does not follow redirects automatically. The executor follows up to `max_redirects` (default 3) itself, re-running the full destination check for each hop, and drops every secure header when the scheme, host or port differs from the configured one (FR-007).
- The environment proxy and TLS handling match the notification webhook sender (`pkg/services/notifications/webhook.go`). When a proxy is in effect the connection goes to the proxy, so the target host is additionally resolved and checked before each request and each redirect.
- Response reading is limited to 4 KiB kept plus a bounded drain, under a context deadline equal to the action timeout.

**Rationale**: FR-008 requires the check on the address connected to, on every hop. The existing webhook client has no destination restrictions and follows redirects with all custom headers, so it cannot be reused as is; its proxy and TLS configuration is.

**Residual risk**: with an egress proxy, the pre-check and the proxy resolve the name separately, so a rebinding name could differ between the two. Operators using a proxy should also restrict destinations at the proxy. This goes in the documentation.

**Alternatives considered**: Checking the host name before the request only: defeated by rebinding and redirects. Reusing `[security.smtp]` deny lists: wrong scope and marked experimental.

## R8. Secure header values

**Decision**: Encrypted with `secrets.Service`, the same service the notifier's crypto uses for contact-point secure settings, and stored as a map of header name to ciphertext in the action row. API responses carry `secureHeaders: { "<name>": true }` only. On update, a secure header that is not resent keeps its value; changing the URL's scheme or host clears all of them and the request is refused unless they are resent (FR-006). Actions with secure headers must have a literal scheme and host (checked at save by R6's parser).

**Rationale**: FR-005, FR-006. Mirrors the contact-point write-only pattern users already know.

## R9. What is stored in a run record

**Decision**: Masking happens in the executor before anything is written or logged.

- Header values are replaced by `[REDACTED]` for: every secure header of the action; `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`; and any header whose name contains `token`, `secret`, `password`, `apikey` or `api-key`. This applies to request and response headers.
- Any occurrence of a decrypted secure value in the recorded URL, request body, response headers or response body is replaced as well, which covers receivers that echo requests.
- The body kept is the first 4 KiB of the response.
- **Copy as curl** is built in the browser from the masked record, with `<REDACTED: header-name>` placeholders.

**Rationale**: FR-046, FR-049, SC-006. The record is readable by Viewers, so the stored form must already be safe.

## R10. Notification buttons and `responseLink` need the external alerting module

**Finding**: Notification templates, their function map, the `ExtendedAlert` template data, and the Slack, Teams and webhook notifiers are in `github.com/grafana/alerting` (`templates/`, `receivers/slack/v1`, `receivers/teams/v1`, `receivers/webhook/v1`). `GrafanaAlertmanagerOpts` has no hook for extra template functions or per-alert data. The email template is in this repository (`emails/templates/ng_alert_notification.mjml`).

**Decision**: A companion change in `github.com/grafana/alerting`, followed by a dependency bump here:

1. `GrafanaAlertmanagerOpts.ResponseLinks`, an optional provider interface implemented by `actions/links`: default links for an alert, and signing of a custom link request.
2. `ExtendedAlert.ResponseLinks` (map of name to URL), filled from the provider when set.
3. Template function `responseLink`, which calls the provider's signer. See [contracts/response-links.md](./contracts/response-links.md).
4. Default buttons in Slack v1 (same message builder serves bot-token and incoming-webhook modes), Teams v1 (`Action.OpenUrl`, which the notifier already models), and the `responseLinks` field in the webhook v1 payload.
5. In the template test path, the provider is replaced by one that returns unusable preview links (FR-043).

Links are signed at render time inside the Alertmanager process. They are not passed as alert annotations.

**Rationale**: Annotations would be simpler and need no upstream change, but annotations are gossiped between replicas, returned by the Alertmanager API to anyone who can read alert instances, and forwarded to external Alertmanagers. A no-login silence link is a bearer capability; putting it there would hand it to Viewers. Signing at render time also gives each notification a fresh issue time.

**Consequences**:

- Stories 3 and 7 depend on the upstream change being merged and released first. Stories 1, 2, 4, 5, 6 do not.
- Buttons are rendered only by the Grafana-kind integrations (`v1`). Mimir-kind integrations (`v0mimir1`) get none.
- When the org uses a remote Alertmanager as primary (`pkg/services/ngalert/remote`), rendering happens outside the Grafana process and no signer is available. In the preview, response buttons are not rendered in that mode and the settings page says so.

**Alternatives considered**: Annotation injection in `StateToPostableAlert` (above). Forking the notifiers into this repository: rejected, duplicates maintained code.

## R11. Response link format and verification

**Decision**: A compact JWS signed with ES256 through `signingkeys.Service.GetOrCreatePrivateKey` with the dedicated key prefix `alerting-response-link`, verified with the public key selected by `kid`. Full claim list and rules are in [contracts/response-links.md](./contracts/response-links.md). Key points:

- The payload covers org, rule, instance fingerprint and labels, operation, duration, scope, matchers, comment, action (for Run), contact point and issue time. Anything not in the payload cannot influence the outcome; the confirm request takes only the token and a display name.
- Domain separation: the JWS header `typ` is `grafana-response-link+jws`, and the verifier accepts only that type and only key ids with the link prefix. Grafana signs ID tokens with the same service; without this a token of one kind could be offered as the other.
- Expiry is computed at verification as issue time plus the operator's `link_validity`, so shortening the setting takes effect on links already sent.
- Turning buttons off for an org stores `links_valid_after = now`. Links issued before that instant stay refused even if buttons are turned on again.
- Matchers are a structured list inside the signed payload, never a string that is parsed. A label value therefore cannot add or widen matchers (FR-043, story 7 scenario 5).
- For every no-login silence the server adds the matcher `__alert_rule_uid__ = <rule>` itself, whatever the scope. Duration is capped by `max_link_silence_duration` at verification as well as at issue.
- If a token would make the URL longer than 2,000 characters (very large label sets), that alert gets a login-required link to Grafana instead. Buttons are never dropped silently.
- The token travels in the query string (`/alerting/respond?t=...`). The request logger (`pkg/middleware/loggermw`) logs the path only, so signatures stay out of access logs (FR-057).

**Rationale**: FR-036 to FR-038. The spec's assumptions name the instance signing keys. ES256 is the only algorithm the service supports; its keys live in the shared database, so every replica can verify. Keys are scoped per month and retained, so links signed last month still verify.

**Alternatives considered**: HMAC with a derived secret: shorter tokens, but needs new key management. Storing links server-side with an opaque id: a write for every rendered notification and alert.

## R12. The no-login confirmation page

**Decision**: Server-rendered with Go `html/template`, embedded in `actions/links`, served by ngalert at `GET /alerting/respond` (shows what will happen) and `POST /alerting/respond` (performs it). No SPA bundle, no JavaScript required.

- Headers: `X-Frame-Options: deny`, `Content-Security-Policy: default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`. No third-party resources (FR-035).
- `GET` never changes anything, which makes link previews harmless (story 3 scenario 7).
- The display name is limited to 64 characters, stripped of control characters, stored as plain text and shown with an "unverified" marker. When forwarded to chat it is escaped for the target format so it cannot create mentions, links or formatting (FR-039).
- Refusals (expired, altered, rule deleted, buttons off, feature off) show one neutral explanation and a "Continue in Grafana" link to the login-protected equivalent. Altered and unknown links get the same message, so the page does not reveal which check failed.
- Run, Approve and Reject links land on the same page, which only offers "Log in to continue" and then forwards to the SPA confirm page. Nothing runs before a confirmation by a logged-in user (FR-032).

**Rationale**: A server-rendered page is small, fast (SC-003), auto-escaped, and can carry a much stricter CSP than the application shell.

**Alternatives considered**: A public SPA route like public dashboards: loads the full bundle and boot data for an anonymous visitor and cannot have a tight CSP.

## R13. Rate limits without extra infrastructure

**Decision**: One table, `alert_action_counter`, keyed by `(scope, window_start)`. A slot is taken with `UPDATE ... SET count = count + 1 WHERE scope = ? AND window_start = ? AND count < ?` after an insert-if-absent; rows affected tells whether the slot was granted. Fixed one-minute windows.

- Executions: scope `org:<id>`, limit `max_executions_per_minute` (default 60), counted for every trigger including tests (FR-023). A refused run is recorded as `failed` with reason `rate_limited` and is not queued.
- Link use: scopes `link:<token hash>` (5 per minute) and `src:<client address hash>` (30 per minute), with an in-memory limiter in front to shed floods before they reach the database (FR-042).

**Rationale**: Correct across replicas with the database only. Fixed windows are simple and the spec asks for "per minute", not a smooth rate.

**Alternatives considered**: Counting run rows in the last 60 seconds: racy between replicas. In-memory limiter only: each replica would allow the full cap.

## R14. Approvals that hold under concurrency

**Decision**:

1. A decision is inserted into `alert_action_approval`, which has a unique index on `(run_id, user_id)`. A duplicate insert is reported as "Already approved by you" (FR-027). The insert is committed on its own.
2. After the commit, a separate statement tries to promote the run: `UPDATE alert_action_run SET state = 'approved' WHERE id = ? AND state = 'pending_approval' AND expires_at > ? AND action_version = ? AND (SELECT COUNT(*) FROM alert_action_approval WHERE run_id = ? AND decision = 'approve') >= quorum`. The request whose update affects one row executes the run and returns its result to that approver (FR-026).
3. Rejection is `UPDATE ... SET state = 'rejected' WHERE state = 'pending_approval'`.

Checks before step 1: the caller holds `alert.actions:approve` now, is a human user (not a service account, API key or anonymous), is not the run's requester, and the run is pending and not expired.

**Why two steps**: if the insert and the count ran in one transaction, two approvers committing at the same moment would each see only their own row, and neither would promote the run. Counting after the commit means the later of the two always sees both.

**Captured definition (FR-029)**: a run stores a snapshot of the action definition and resolved inputs (never secret values) and the action's `version`. Editing an action or an attachment's inputs cancels its pending runs in the same transaction, and the promotion statement also requires the version to be unchanged. So the choice offered by the spec is resolved as: *cancel on edit*. The snapshot is what approvers are shown and what executes.

**Requester of automatic runs (FR-025)**: each attachment records `attachedBy`, set by the server to the user who added it or last changed its action, mode or inputs. Client-supplied values are ignored. File-provisioned attachments have no user, so nobody is excluded from approving them.

**Editing rules (FR-030)**: the update handler compares old and new. If the stored action requires approval and the change removes the requirement, lowers the quorum, or touches type, URL, method, headers, body, operation, parameters or input definitions, the caller must also hold `alert.actions:approve`.

**Test of an approval-required action (FR-013)**: creates a run with trigger `test` in `pending_approval`; the response contains the rendered, masked request and nothing is sent until quorum.

**Alternatives considered**: `SELECT ... FOR UPDATE` on the run row: not available on SQLite. Executing a snapshot after edits: would need snapshotting secrets into the run row.

## R15. Approval notices

**Decision**: When a run enters `pending_approval`, a notice is sent through the org's Alertmanager integration path used for contact-point tests (`notifier/testreceivers.go`, `ReceiverTestingService`) as a synthetic alert carrying Approve and Reject URLs. Destination: the contact point named on the action (`approvalContactPoint`), otherwise the contact points the alert itself routes to (the rule's `notification_settings` receiver, or the result of route matching). The URLs are ordinary Grafana links to the run page; they need login and an explicit click there.

**Rationale**: FR-031, FR-032, reusing delivery that exists. The notice is sent once per pending run.

## R16. Service identity for Grafana actions

**Decision**: One service account per org, created on first use by `serviceaccounts.Service` with basic role `None`, named `alerting-response-actions`. Its baseline permissions are attached with `accesscontrol.Service.SaveExternalServiceRole`, which creates a role and assigns it to the service account and is available in OSS. Baseline: create and read silences, read rules, write rules (needed for *Pause rule*), create annotations. Nothing else.

- Built-in operations call the ngalert and annotation services in process with the service account's identity.
- *Grafana API request* is sent to Grafana's own HTTP listener with a service-account token minted for the run, valid for the run's deadline and revoked afterwards. What it can do is therefore decided by Grafana's normal RBAC on the service account, including anything an org admin grants it.
- A fixed, non-configurable refusal list is applied to the normalised rendered path before sending: user, org-user, team, role, permission, service-account, API-key and auth endpoints, the IAM API group, and the Response Actions API itself. This enforces the "MUST NOT be usable to manage…" part of FR-010 even if an admin over-grants.
- Creating or editing an action with operation `api_request` requires the org Admin role (FR-011).
- Scope (FR-012): built-in operations default to the triggering rule, instance and folder. When an attachment's inputs point further (a silence without the rule matcher, pausing another rule, an annotation on a dashboard), saving the rule checks that the user saving it could perform that operation on that target; otherwise the save is refused.
- Silences created from response links are created with this identity; `createdBy` is `response link: <name> (unverified)`.

**Rationale**: PRD deviation 2 in the spec. The action must survive its author leaving, without becoming an Admin credential every Editor can borrow.

**Alternatives considered**: Running as the author: breaks when the author leaves. Running as org Admin: any Editor could perform any admin operation. Dispatching the API request in process with a synthetic identity: the authentication middleware would have to be bypassed, which is a riskier pattern than a short-lived token.

## R17. Permissions and roles

**Decision**: New actions in `pkg/services/accesscontrol/models.go`: `alert.actions:read`, `alert.actions:write`, `alert.actions:approve` (unscoped) and `alert.actions:run` (scope `folders:uid:<uid>`). Fixed roles in `pkg/services/ngalert/accesscontrol/roles.go`: `fixed:alerting.actions:reader` (Viewer), `fixed:alerting.actions:writer` (Editor; includes read, write and run on all folders), `fixed:alerting.actions:approver` (Admin). The existing aggregate alerting roles include the new ones at the matching level. Details in [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md).

**Rationale**: FR-051, FR-052. The spec asks for the run permission to be "included in a fixed role as well"; putting it in the writer role matches the default (Editors write, test and run) without a fourth role. `alert.actions:run` is the name chosen for the folder-scoped permission the spec leaves unnamed.

**Runs visibility (FR-048)**: authorised against the rule's *current* folder through the existing rule access checks (`ngalert/accesscontrol` rule service); when the rule no longer exists, against the folder stored on the run. Lists are filtered in SQL by the caller's readable folders. A run the caller may not see answers 404. A user with approve permission may read a run while it is pending or once they have decided on it, even without access to the rule (FR-031). Test runs without a rule need `alert.actions:write`.

## R18. Timeline, acknowledgements and audit

**Decision**: Runs and acknowledgements are stored in the feature's own tables and served by its API; the frontend merges them into the instance timeline next to state history. An acknowledgement is a row in `alert_action_ack` and changes nothing else (FR-040).

**Rationale**: State history has pluggable backends (annotations, Loki, Prometheus, or several). Writing custom entry types into each would be a larger and riskier change than merging in the UI, and a run must be visible within 5 seconds (SC-005) whatever backend is configured.

**Audit (FR-058)**: every listed event is emitted as one structured log entry on the logger `ngalert.actions.audit` with the acting identity, and the events that matter for later review (approvals, rejections, link uses, run requests) are also rows in the feature's tables. Refused links are logged with the reason and a hash of the token, never the token.

**Posting outcomes to the chat thread (FR-041)**: the Slack notifier knows the message timestamp only while sending and does not keep it. Threaded replies need the upstream module to store it per notification group and receiver. Until then, outcomes appear on the timeline only, which FR-041 allows where the contact point cannot post replies. Threaded replies for Slack bot-token contact points are a follow-up item of the upstream change (R10).

## R19. Rollout, configuration and observability

**Decision**:

- Toggle `alertingResponseActions` in `pkg/services/featuremgmt/registry.go`, stage public preview, off by default, owner the alerting squad, with frontend generation; then `make gen-feature-toggles`.
- Settings struct `UnifiedAlertingResponseActionsSettings` read from `[unified_alerting.response_actions]`; keys and defaults in [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md).
- With either switch off: API routes answer 404, the dispatcher and executor do nothing, the link provider is not passed to the Alertmanager, the confirm page refuses, navigation entries and UI are hidden, pending runs are left to expire.
- Metrics (namespace `grafana`, subsystem `alerting`): `response_action_runs_total{type,trigger,state}`, `response_action_approvals_total{decision}`, `response_link_uses_total{operation,result}`, `response_action_run_duration_seconds{type}`. No org, rule or action labels. To be checked against `contribute/backend/instrumentation.md` when implemented.
- One info log per run with org, rule, action, run id, trigger, state and duration. No secrets, bodies or tokens.
- Usage stats registered next to the existing ngalert stats: actions per type, attachments per mode, share of runs started from links.

## R20. Rule field across interfaces

**Decision**: `ResponseActions []ActionAttachment` on `models.AlertRule`, included in the rule diff, fingerprint-relevant comparisons and version history. Carried by: ruler API (`response_actions` on `PostableGrafanaRule` and `GettableGrafanaRule`, following that API's snake-case style), provisioning API (`responseActions` on `ProvisionedAlertRule`), file provisioning (`responseActions`), JSON, YAML and HCL export, and the app-platform rule kind (`spec.responseActions` in `apps/alerting/rules/kinds/alertRule.cue`). Validation on every write path is one function in `actions`: the action exists in the org, the caller can read it, inputs match the action's input definitions, the rule is not a recording rule, FR-012 scope check. See [contracts/rule-attachments.md](./contracts/rule-attachments.md).

**Rationale**: FR-016. One validation function avoids the write paths drifting apart.

## R21. Frontend

**Decision**: Code under `public/app/features/alerting/unified/components/response-actions/`, RTK Query endpoints injected into `alertingApi` in `api/responseActionsApi.ts`, routes in `public/app/features/alerting/routes.tsx`, navigation entries from the backend nav tree, all gated by `config.featureToggles.alertingResponseActions` and the user's permissions. The rule editor gets a **Response actions** step for Grafana-managed alert rules only; the rule viewer gets a **Runs** tab; the instance views get a **Run action** menu; the Alerting settings page gets the response-buttons switch. Tests follow the alerting `TESTING.md` (MSW handlers, permission mocks) and the `frontend-testing-strategy` skill. Strings go through i18n and `make i18n-extract`.

**Rationale**: `public/app/features/alerting/unified/AGENTS.md`.

---

## Open points for confirmation

None of these blocks planning; each has a working decision above.

1. **Upstream dependency (R10)**. Stories 3 and 7 cannot ship without a change in `github.com/grafana/alerting`. Its maintainers need to agree to the provider hook and the default buttons.
2. **Remote Alertmanager (R10)**. No response buttons in the preview when the remote Alertmanager is primary. This affects Grafana Cloud rollout, which the spec treats as scheduling.
3. **Threaded chat replies (R18)**. Outcomes appear on the timeline only until the upstream module stores Slack message timestamps.
4. **The spec's eight departures from the PRD** still await confirmation from the PRD's authors. This plan implements the spec.
5. **`alert.actions:run` and the settings key names** are choices made here; the spec fixes only the section name and the three other permission names.
6. **Webhook `responseLinks` placement**. The links are per alert, so the field is on each alert object; a top-level copy is added only when the notification holds exactly one alert.
7. **Cancel on edit (R14)**. Editing an action or attachment cancels its pending runs instead of executing the earlier snapshot.
8. **Egress proxy (R7)**. With a proxy, destination rules are checked before the request and cannot be enforced on the proxy's own connection.
