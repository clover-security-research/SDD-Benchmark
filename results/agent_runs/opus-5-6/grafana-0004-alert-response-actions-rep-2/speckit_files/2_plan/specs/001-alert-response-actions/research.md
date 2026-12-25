# Research: Alert Response Actions

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from this checkout (`13.4.0-pre`) and from `github.com/grafana/alerting@v0.0.0-20261113222548-56ba26dfa050`, the version pinned in `go.mod`. Nobody was available to answer questions, so every open point is decided here. Decisions that a person should confirm are listed in [Confirmations wanted](#confirmations-wanted).

## R1. Where the backend lives

- **Decision**: A new package, `pkg/services/ngalert/responseactions/`, constructed in `AlertNG.init()` and started in `AlertNG.Run()` (`pkg/services/ngalert/ngalert.go`). Persistence goes in `pkg/services/ngalert/store/`, models in `pkg/services/ngalert/models/`.
- **Rationale**: `AlertNG` already owns the scheduler, state manager, Alertmanager, rule service, secrets and access control this needs. It is also how the ruler syncer and folder label syncer are wired.
- **Alternatives considered**: A separate Wire service (needs most of `AlertNG` injected back, risking a cycle). A standalone app in `apps/alerting/` (see R2).

## R2. HTTP API style

- **Decision**: Endpoints in the existing ngalert API: types and route comments in `api/tooling/definitions/`, generated stubs, authorization in `api/authorization.go`. One surface, `/api/v1/response-actions` and `/api/v1/response-action-runs`, serves both the UI and Terraform. The frontend uses the generated `@grafana/api-clients/rtkq/legacy` client.
- **Rationale**: Runs and approvals are commands with custom authorization and atomic SQL, not declarative resources. One surface means one set of checks (FR-019, FR-034, FR-040). The generated client satisfies the alerting `AGENTS.md` rule against hand-written endpoints.
- **Alternatives considered**: An App Platform kind for actions (good for GitOps, but needs custom storage, secure-value handling and a second authorization path; can be added later over the same service). Separate UI and provisioning endpoints (two places to get FR-034 wrong).

## R3. Storing attachments on the rule

- **Decision**: A nullable JSON text column `response_actions` on `alert_rule` and `alert_rule_version`, exposed as `AlertRule.ResponseActions []ResponseActionAttachment`. An action can be attached at most once per rule.
- **Rationale**: Same approach as `notification_settings`. Version history, copy, restore and trash recovery then work once the field is added to `EqualSpec`, `Copy`, `Diff` and the converters. One attachment per action keeps `run_<action>` and FR-022 unambiguous.
- **"Not mentioned" versus "none"**: every write surface distinguishes an absent field (keep) from an empty list (remove). The ruler path does this with `AlertRuleWithOptionals.HasResponseActions` and `PatchPartialAlertRule`, like `HasPause`. The provisioning API, file provisioning, Prometheus conversion and both `rules.alerting.grafana.app` versions do the equivalent.
- **Evaluation fingerprint**: attachments must **not** be added to `ruleWithFolder.Fingerprint()` (`schedule/registry.go`). A changed fingerprint resets rule state, so editing an attachment would resolve and re-fire alerts.
- **Finding rules by action (FR-010)**: SQL `LIKE` pre-filter, then parse and verify, as `filterByContentInNotificationSettings` does. If an attach races with a delete, the dangling attachment produces a visible failed run.
- **Alternatives considered**: A join table (breaks version history and exports, and needs its own write path on every surface).

## R4. What an episode is, and running once per episode

This is the hardest correctness requirement (FR-020, SC-001).

**Findings**

- In HA, every replica evaluates every rule unless `ha_single_node_evaluation` is on. Evaluations are keyed by the scheduled tick (`e.scheduledAt`), which is the same on all replicas even when one runs late.
- `State.FiredAt` cannot identify an episode: `SetAlerting` overwrites it when *Recovering* returns to *Alerting*, and a restarted replica may hold another value.
- `ProcessEvalResults` returns all transitions, but its caller in `schedule/alert_rule.go` discards them. Pause, edit and delete go through `ResetStateByRuleUID` and `DeleteStateByRuleUID` instead, so they are easy to tell apart from a real resolve.

**Decision**: Keep the episode in the database, one row per alert instance in `alert_response_episode`, and change it by compare-and-set:

- *Prepare*: missing rows are created first, in their own short transactions, as `resolved` with `closed_tick = 0` ("never observed"). If another replica was faster, the unique violation is ignored. The batch below then contains only updates, so a violation cannot abort it on PostgreSQL.
- *Open*: `UPDATE … SET state='firing', episode_id=<new>, opened_tick=:t WHERE … AND state='resolved' AND closed_tick < :t`.
- *Close*: `UPDATE … SET state='resolved', closed_tick=:t WHERE … AND state='firing' AND opened_tick < :t`.
- The replica that changes one row wins, and inserts the runs **in the same transaction**. The others change nothing and stop.
- Runs also carry a unique `dedup_key` of episode, transition and action, as a second barrier.

| Instance state | Effect on the episode |
|---|---|
| Alerting | Opens it, or keeps it open |
| Recovering | Keeps it open |
| Pending, NoData, Error | None |
| Normal, seen by an evaluation (including `MissingSeries`) | Closes it and triggers run-on-resolve |
| Reset by pause, edit or delete | None |

A rule that maps No Data or Error to *Alerting* does open an episode, because its author asked for that state.

**Not losing a transition**: the observer compares the current level with what it last confirmed in the database, instead of relying on the edge alone. If a replica dies between evaluating and claiming, another replica or the next evaluation completes it. A firing instance that was never observed and whose `FiredAt` is older than 5 minutes, or older than the rule's last update, gets an episode but **no** run. Attaching an action or turning the feature on therefore never triggers actions for alerts that were already firing.

**Accepted limits**

1. If an episode ends while nothing observes it (rule paused, feature off) and a new one starts before the next evaluation, it counts as the same episode. The design prefers not running over running twice.
2. If replicas get *different query results* for the same ticks, so that one sees a resolve and re-fire the others do not, that is recorded as a new episode. From the data it cannot be told apart from a real flap.
3. Changing a rule's labels creates new alert instances, and so new episodes.

**Alternatives considered**: Unique key on `FiredAt` (differs between replicas). Cluster leader or `serverlock` (forbidden by FR-021, and a lock does not record that the work was done). Alertmanager notification log (gossip is eventually consistent, and silences would suppress actions).

## R5. Keeping evaluation and notifications unaffected

- **Decision**: `Observe()` is a non-blocking, in-memory call made after `ProcessEvalResults`. It does nothing for rules without attachments. Pending work is held per rule and coalesced to the latest level per instance, so it is bounded by the number of instances and nothing is dropped. Four workers write to the database, up to 100 instances per transaction, in `labels_hash` order to avoid deadlocks.
- **Execution**: a separate goroutine pool, at most 512 concurrent runs per replica and 200 per org, so one org's hanging destinations cannot starve another. No database connection is held while waiting for a destination.
- **Rationale**: FR-016 and SC-008. A plain bounded channel would have to block evaluation or lose events when full.

## R6. Executing exactly once, retries and crashes

- **Decision**: Runs are rows with a state. `approved` means "cleared to execute", also for runs that never needed approval. A replica takes a run with `UPDATE … SET state='running', owner=:id WHERE uid=:uid AND state='approved'`. The creator tries at once; every replica also polls every 5 seconds for `approved` runs left behind.
- **Crash (FR-026)**: the owner writes a heartbeat every 30 seconds. A sweep each minute on all replicas marks runs with a heartbeat older than 2 minutes as `failed`, "interrupted, outcome unknown". Worst case is about 3 minutes. An owner that cannot write its heartbeat for 60 seconds cancels its request, and its final write requires `state='running' AND owner=:id`.
- **Retries (FR-015)**: made inside the run by the same owner, after about 2 and 8 seconds with jitter. Only automatic runs, only on network errors and 5xx. Destination policy, template and redirect-limit failures are not retried. Every attempt sends `X-Grafana-Run-Id`.
- **Run cap (FR-025)**: a counter row per org and minute, `UPDATE … SET count=count+1 WHERE count < :cap`, taken just before the run executes. Fixed windows allow a short burst across a minute boundary, which is acceptable for a protective cap.
- **Alternatives considered**: Automatic re-send after a crash (forbidden). In-memory limiter (per replica only).

## R7. Approvals under concurrency

- **Decision**: One transaction per decision: (1) `UPDATE run SET approvals_count = approvals_count + 1 WHERE state='pending_approval' AND expires_at > :now`, which also locks the row; (2) insert the approval, with `UNIQUE(run_id, user_id)`; (3) `UPDATE run SET state='approved' WHERE state='pending_approval' AND approvals_count >= quorum`. A unique violation rolls back everything and returns "Already approved by you".
- **Rationale**: The row lock serialises final approvals on PostgreSQL and MySQL, and SQLite serialises writes, so exactly one transaction crosses the quorum.
- **Eligibility** is checked on the server for each decision: identity type `user`, `alert.actions:approve`, can read the rule, is not the requester. Quorum is copied to the run when it is created.
- **Service accounts cannot request approval-gated runs**. Otherwise someone could request through a service account and approve as themselves. This is stricter than the spec, which only excludes them as approvers.
- An approver who changes their mind can reject; their existing row changes from approve to reject.

## R8. Fixing the reviewed request

- **Decision**: Rendering happens once, when the run is created. The run stores a *display* copy with secrets redacted, and a *sealed* copy, encrypted with `secrets.Service`, holding exactly what will be sent. The sealed copy contains placeholders for stored secure headers, which are resolved at execution, and is deleted when the run ends.
- **Destination binding (FR-007, FR-030)**: each action has a `destination_hash` over scheme, host, port and allowed hosts. The run stores it. If the action's hash has changed by execution time and the request uses stored secrets, the run fails with an explanation.
- **Rationale**: Well-known credential headers such as `Authorization` must be redacted in the record even when not marked secure, so the record cannot be what is executed.

## R9. Templates and untrusted values

**Finding**: notification templates use `text/template` with Alertmanager and gomplate functions, without escaping. `html/template` is unsuitable: it escapes for JavaScript, and `\'` is invalid JSON.

- **Decision**: Parse with the same functions, then rewrite the parse tree as `html/template` does: work out the context of each output from the literal text before it, and append an escaper.

| Position | Treatment |
|---|---|
| URL scheme | Only `http` or `https`; the template must contain a literal `://` |
| URL host, port | Strict host characters or digits, otherwise the run fails |
| URL path | Path-escaped; `.` and `..` segments produced by values fail the run |
| URL query | Query-escaped |
| Header value | Control characters and line breaks become a space |
| JSON, inside a string | JSON string escaping |
| JSON, value position | Encoded as a JSON scalar; an explicit `toJson` is kept as is |
| Form or XML body | Escaped for that format |

- Template data is exactly `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs` and `.ExternalURL`. A missing label renders as an empty value.
- Saving is refused if the context is ambiguous (for example, branches ending in different contexts), and for URL user info, fragments and nested `define` or `template`. A JSON body must be valid JSON after rendering, or the run fails.
- Header names are literal. `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, other hop-by-hop headers and `X-Grafana-Run-Id` are refused.
- Secure header values are literal, not templates. Mixing them with alert data would create derived secrets that redaction does not know.
- Output is limited to 256 KiB. Rendering never happens on the evaluation goroutine.
- **Alternatives considered**: Parsing the body as JSON first and templating each string (breaks `range` and numbers). Validating only the result (cannot tell author structure from injected structure).

## R10. Sending HTTP safely

**Finding**: `sendWebRequestSync` in `pkg/services/notifications/webhook.go` supports only POST and PUT, has a fixed 30-second limit, does not return the response, reads it without a limit and uses the environment proxy. No reusable SSRF-safe dialer was found under `pkg/`.

- **Decision**: A dedicated client with
  - a `net.Dialer.Control` hook checking the IP **actually being connected to**, on every connection, which also covers DNS rebinding and redirects;
  - IPv4-mapped, NAT64 and 6to4 addresses unwrapped before the check;
  - at most 5 redirects, each checked against the allowed hosts and operator policy. Secure and well-known credential headers are dropped when scheme, host or port changes, and never added back;
  - no environment proxy, no cookie jar and no option to skip TLS verification;
  - one deadline covering connection, redirects and body.
- **Operator settings**: `blocked_destinations` (default: loopback, link-local, unspecified and cloud metadata) always wins. `allowed_destinations`, if set, must also match. Entries are CIDRs, IPs, host names or `*.` wildcards.
- **Known limitation**: with a forward proxy, Grafana connects to the proxy and cannot check the real destination, which FR-013 requires. Installations whose only way out is a proxy cannot use HTTP actions to external hosts in this version. This will be documented.
- **Recording**: the response is read up to 4 KiB plus the longest secret, redacted, then cut to 4 KiB, so a secret crossing the limit is not partly kept. Redaction covers raw, base64, URL-encoded and JSON-escaped forms, and the token part of `Bearer` and `Basic` values.

## R11. Response links: format and key

**Finding**: `signingkeysimpl` creates a key per month that expires after 33 days, and publishes them for JWT verification. A link issued late in a key's life can outlive it, and an operator may choose longer validity.

- **Decision**: Dedicated per-org HMAC-SHA256 keys in `alert_response_link_key`, encrypted with `secrets.Service` and registered with the secrets migrator. A key is used for signing for one calendar month and kept for verification for its month plus the greater of 400 days and twice the configured validity. Replicas racing to create a key are resolved by `UNIQUE(org_id, kid)`.
- **Format**: one opaque token, `base64url(payload) . base64url(mac)`. The payload holds org, rule, instance hash, operation, expiry, duration, scope, matchers and comment. Nothing is passed as a separate URL parameter, so there is nothing outside the signature to add, repeat or change (FR-046). The MAC input starts with a fixed purpose string.
- **The token goes in the URL fragment**: `<root_url>/alerting/respond#<token>`. Browsers do not send fragments, so the token cannot reach Grafana's or a proxy's access log, or a `Referer`. Grafana logs `r.URL.Path` (`loggermw/logger.go`), so a token in the path would break FR-055. It also makes link pre-fetching harmless.
- **Matchers are embedded**, taken from the alert labels at notification time. Confirming then works after the alert has resolved and its instance row is gone. As in the existing silence URL, the rule UID matcher replaces `alertname` and `grafana_folder`.
- **Length**: a URL over 2,900 characters (Slack allows 3,000) is replaced by the existing login-protected silence URL.
- **Alternatives considered**: `signingkeys` (above). Deriving from `secret_key` (rotating it would kill all links). Random IDs stored per link (a database write per button in the notification path).

## R12. Confirmation page

- **Decision**: A small server-rendered page with one nonce-protected inline script, not a route in the single-page app. It reads the fragment, removes it from the address bar, posts it to a preview endpoint, and posts again on **Confirm**. Headers: `Content-Security-Policy` with `default-src 'none'; frame-ancestors 'none'`, `X-Frame-Options: deny`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- **Rationale**: The app loads plugins and optional third-party analytics that can read the page URL, against FR-055, and is heavy on a phone.
- **Trade-off**: The page is English only at first and needs JavaScript.
- **Verified names**: only a session of identity type `user` that belongs to the link's org counts. The existing CSRF filter checks the origin when a login cookie is present.
- **Rate limit**: per client IP and per token hash, plus a limit per replica, because client IPs from forwarded headers can be forged. Same bounded-bucket pattern as `pkg/registry/apis/provisioning/webhooks/ratelimit.go`.

## R13. Buttons in notifications need a change in another repository

**Finding, and the main delivery risk.** Slack, Teams and webhook payloads, and the notification template functions, are built inside `github.com/grafana/alerting`:

- Slack v1 has its own HTTP client and unexported message types. It never passes through a sender that Grafana supplies.
- `GrafanaAlertmanager.buildReceiverIntegrations` passes a fixed `NoWrap`, so Grafana cannot wrap notifiers.
- Labels and annotations named `__x__` are stripped before templates see them, and no extra functions can be registered.
- Only email is rendered here (`emails/templates/ng_alert_notification.mjml`), but its data also comes from the library.

**Decision**: Make a small, provider-based change in `grafana/alerting`, then update `go.mod`, as was done most recently in `3f36380cfd6`. The library asks a Grafana-supplied provider for links and renders them; signing, policy and storage stay here. See [contracts/alerting-library.md](./contracts/alerting-library.md).

**Sequencing**: Stories 1, 2, 5 and 6, and the in-Grafana part of Story 4, do not depend on it. The link service, confirmation page and all their security tests can also be completed first. Only buttons in real messages, `responseLink`, thread replies and approver buttons wait for the release. Until then approver notifications contain a plain link to the run page.

**Alternatives considered**: A long-lived fork through `replace` (against practice here). Adding links as public annotations (visible as raw text in every existing message, and no buttons). Reimplementing Slack and Teams in Grafana (duplicates maintained code).

**Remote Alertmanager**: with `alertmanagerRemotePrimary`, messages are rendered outside Grafana, where the provider does not exist. Buttons and `responseLink` are unavailable in that mode, and the UI says so. Actions, runs and approvals still work.

## R14. Which notifications get buttons

- **Decision**: `StateToPostableAlert` adds a private annotation, `__alert_instance_ref__`, with the instance's `labels_hash`. The provider looks up the rule (cached 30 seconds) and returns default buttons only if it has attachments. `responseLink` works for any Grafana-managed rule. The org switch is read from the database for each notification and each confirmation.
- Buttons are ordered Acknowledge, Silence 1h, 4h, 24h, then Run actions by name. Presets longer than the operator's maximum are left out.
- Any provider error or a 2-second timeout means "no buttons"; the notification is still sent.

## R15. Creating silences and acknowledgements from links

- **Decision**: After verification, the silence is created with `MultiOrgAlertmanager.CreateSilence`, as the link is itself the authorization. `createdBy` is `Response link` plus the name, marked unverified unless there is a session.
- **No duplicates (FR-051)**: `alert_response_event` has a nullable `active_key` with `UNIQUE(org_id, active_key)`. The insert is the claim. If the key exists and the silence is still active, the existing one is returned; if it ended, the key is cleared and claimed again. For acknowledgements the key includes the episode start carried in the link, so a new episode can be acknowledged again.
- **Without a valid link**: an expired silence link continues to the existing new-silence form, filled in. For acknowledgements there is no existing screen, so one is added: a signed-in acknowledge endpoint and an **Acknowledge** button in the instance view. It needs only read access to the rule, since the link itself asks for less.
- **Matchers (FR-049)**: a `labels` link is refused at issue unless one matcher cannot match an empty value and all matchers match the alert. The same check is repeated on confirmation.
- **Known race**: a new silence takes a moment to reach other replicas, so one that is not found is treated as active for its first 60 seconds.

## R16. Timeline and run history

- **Decision**: Runs, acknowledgements and link silences stay in their own tables. The UI merges them with state history by time.
- **Rationale**: State history has several backends (annotations, Loki, Prometheus), and Prometheus-only setups have no readable timeline. Writing to them would give different retention and access rules from FR-059 and FR-061.

## R17. Grafana actions and their identity

- **Decision**: On first use, create a service account named `sa-alerting-actions` with org role `None` in each org. Give it a role through `accesscontrol.Service.SaveExternalServiceRole` (works in OSS), using a separate external service ID per org because those roles are global. Losing a creation race means reading the existing account. If the account holds the Admin role, Grafana actions are refused with an explanation.
- The stored login is generated by Grafana as `sa-<orgID>-<name>`; `sa-alerting-actions` is the account's name.
- **Default permissions**: read and update rules, read folders, create silences and create annotations.
- Org admins can extend the account through the usual role and permission screens, within the allow-list below.
- **Built-in operations** call the existing services (`SilenceService`, annotations repository, rule update) as that identity, with rule and instance fixed by the run and never taken from inputs. *Create silence* always matches the rule UID and the instance's labels. *Pause rule* respects provenance, Git Sync folders and optimistic locking.

**Grafana API request**

- **Decision**: Dispatch the request in-process through Grafana's own HTTP handler. The identity travels in the Go request context and is recognised by a dedicated `authn` client, so no token exists and nothing from the network can use it.
- `FetchPermissionsParams.RestrictedActions` limits the identity to an **allow-list** of action families: alert rules, silences, instances and notification reads, annotations, dashboards, folders, library panels, data source read and query, and plugin app access. Anything ending in `.permissions:*` is excluded. New or sensitive permissions therefore stay out by default (FR-041).
- A path deny-list covers endpoints gated by role instead of permission. The path is cleaned first, must start with `/api/` or `/apis/`, and organisation-switching headers and parameters are removed.
- Creating, editing and testing these requires org role Admin, checked in the service so that every interface is covered.
- **Alternatives considered**: Loopback HTTP with a short-lived token (depends on listener, TLS and socket configuration, and stores credentials). Deny-list only (fails open when a new API is added).

## R18. Notifying approvers

- **Decision**: Send directly through the chosen contact point using the Alertmanager's `TestIntegration` method, which exists for local and remote Alertmanagers and returns the delivery result. The alert is named `Approval needed: <action>` and links to the run page.
- **Rationale**: Normal routing would apply silences, mute timings and grouping delays, so an approval request could be suppressed.
- **Once only**: a compare-and-set on `approval_notified_at`; the 5-second poll retries a notification that nobody claimed.

## R19. Thread replies

- **Decision**: Supported for the Slack API (token) flavour. The library reports channel and message ID after sending; Grafana stores them in `alert_response_message` and replies with `chat.postMessage` and `thread_ts`. User text is sent as a `plain_text` block, which Slack does not parse for mentions or formatting.
- Slack incoming webhooks, Teams and email show the outcome only on the page and timeline (FR-053).

## R20. Feature toggle, settings and versions

- **Decision**: `alertingResponseActions` in `pkg/services/featuremgmt/registry.go`, `Expression: "false"`, with Go and React targets, plus `[unified_alerting.response_actions] enabled = true`. Both must be on.
- `contribute/feature-toggles.md` asks for dotted names on new flags. The specification fixes this name (FR-065), so it uses `LegacyGo`.
- The checkout is `13.4.0-pre`, past the 13.3 named in the specification. Off by default is still right; switching it on for 13.5 is a later one-line change.

## R21. Metrics

- **Decision**: `grafana_alerting_response_action_runs_total{type,trigger,state}`, `grafana_alerting_response_action_run_duration_seconds{type}`, `grafana_alerting_response_action_approvals_total{decision}` and `grafana_alerting_response_link_uses_total{operation}`, registered with `promauto.With(reg)` in `pkg/services/ngalert/metrics/`.
- All labels are fixed sets. Org, rule and action are not labels, to keep cardinality low; they are in the log line.
- **Open point**: FR-067 refers to the names in PRD §12, which is not in this repository. These names must be compared with it before release.

## R22. Database compatibility

- **Decision**: Only portable SQL: conditional `UPDATE` with affected-row count, unique indexes and `Dialect.IsUniqueConstraintViolation`. On PostgreSQL a unique violation aborts the transaction, so code that may hit one rolls back and starts a new one. Times used in comparisons are stored as UTC epoch milliseconds in `BIGINT`, avoiding differences in precision and time zone.
- **Clock skew**: expiry and heartbeats compare application clocks. The 2-minute heartbeat limit against a 30-second interval tolerates about 90 seconds.
- Encrypted columns are registered in `pkg/services/secrets/migrator`; without that, re-encrypting secrets would break stored tokens and link keys.

## Confirmations wanted

None of these block implementation.

| # | Question | Decided here | Who |
|---|---|---|---|
| 1 | Is the `grafana/alerting` change acceptable, and who releases it? | Provider design in R13 | Alerting backend |
| 2 | Do metric names match PRD §12? | Names in R21 | PRD owner |
| 3 | Is no support for forward proxies acceptable in preview? | Yes, documented | PRD owner, Security |
| 4 | May service accounts request approval-gated runs? | No | PRD owner |
| 5 | Is an English-only confirmation page acceptable for preview? | Yes | PRD owner |
| 6 | Is the permission allow-list for API requests right? | List in R17 | Access Control |
| 7 | Deviations D1 to D10 in the specification | As specified | PRD owner, Access Control |
