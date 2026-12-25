# Research: Alert Response Actions

Phase 0 output for [plan.md](./plan.md). Each entry records the decision, why it was made, and what was rejected. Findings refer to code read at commit `688b14290a6`, and to `github.com/grafana/alerting` at the version pinned in `go.mod` (`56ba26dfa050`).

## Decisions that need an owner's attention

| Item | Why |
|---|---|
| [R6](#r6-buttons-and-responselink-need-a-change-in-grafanaalerting) | Buttons, `responseLinks` and the `responseLink` function cannot be finished in this repository alone. They need a change in `github.com/grafana/alerting`. |
| [R7](#r7-signing-links-without-sharing-grafanas-secret) | How a remote Alertmanager signs links. Needs review by the Mimir/Cloud Alertmanager owners and Security. |
| [R9](#r9-identity-for-grafana-actions) | A new internal identity and authn client. Needs review by Access Control. |
| [R10](#r10-outbound-requests-and-ssrf) | With an HTTP proxy, the proxy makes the final connection. Grafana cannot check the address the proxy reaches. |

---

## R1. Where the feature lives

**Decision**: A new package tree, `pkg/services/ngalert/actions`, constructed by `AlertNG.init()`. REST endpoints are defined in `pkg/services/ngalert/api/tooling/definitions` and generated like the other alerting endpoints. Storage is SQL through `db.DB`.

**Rationale**: The feature needs multi-table transactions (approval and execution, episode and run), unique constraints, and direct access to the scheduler, silences and rule store. All of these live in `ngalert`. The tooling also produces the Swagger spec used by Terraform and by the legacy RTK Query client (`@grafana/api-clients/rtkq/legacy`), which the alerting `AGENTS.md` asks the frontend to use.

**Alternatives considered**:
- *App SDK resource in `apps/alerting/notifications`*: right long-term home for the library, but runs and approvals need SQL transactions that unified storage does not provide, and the action delete guard would span two stores. The service layer is kept independent of HTTP so a resource can be added later.
- *A separate worker*: ruled out by FR-059.

## R2. Detecting episodes without slowing evaluation

**Findings**
- `state.Manager.ProcessEvalResults` returns every `StateTransition`. `alertRule.evaluate` in `pkg/services/ngalert/schedule/alert_rule.go` currently ignores that value.
- Resets from edits, pauses and deletions do **not** go through that path. They go through `resetState` and `DeleteStateByRuleUID`, so they can be told apart from genuine resolves.
- `State.FiredAt` is set every time the state enters Alerting. It changes after Recovering → Alerting, NoData → Alerting, and after a rule edit. It is not an episode identifier.
- Ticks (`scheduledAt`) are aligned across replicas, but query results are not: one replica may see an instance fire one tick later than another. `(instance, FiredAt)` therefore differs between replicas and cannot be the deduplication key.
- After Alerting → Error with a `For` duration, the state passes through Pending, not Normal.

**Decision**: Add an optional `ActionObserver` to `schedule.SchedulerCfg`, called after `ProcessEvalResults` (with all transitions) and from `resetState`/delete (as a reset). The observer only copies what it needs into an in-memory queue, merged per rule, and returns. It never performs I/O and never blocks.

Observation is **level-triggered**: an instance that *is* Alerting and is not yet confirmed as recorded is submitted again on the next evaluation. A full queue, a database error or a restart therefore delays a run but does not lose it.

The shared episode is a database row, described in R3. Rules without attachments skip all of this.

**Alternatives considered**:
- *Trigger from Alertmanager notifications*: grouping, silences and repeat intervals would suppress or repeat runs, and a remote Alertmanager would bypass it.
- *Trigger only on the transition edge*: loses a run if the process stops between the edge and the write.
- *Write in the evaluation goroutine*: violates FR-017.

## R3. One run per episode across replicas

**Decision**: One row per instance in `alert_action_episode`, unique on `(org_id, rule_uid, instance_key)`, updated by compare-and-set. Automatic runs are inserted in the same transaction, protected by a unique `dedupe_key`.

**Opening**. A replica submits `(instance, firedAt)`:

| Row state | Result |
|---|---|
| No row | Insert, new `episode_uid`. On a unique violation, retry as below. |
| Open | Join it. No new episode. |
| Closed, `firedAt > ended_at` | Compare-and-set on the old `episode_uid` to a new episode. |
| Closed, `firedAt <= ended_at` | A late replica reporting an episode already handled. Ignore. |

**Creating runs**. After opening or joining, insert one run per Automatic attachment whose `attached_at <= started_at`, with `dedupe_key = sha256(org, rule, instance, episode, action, "firing")`. A conflict means another replica already did it. Comparing `attached_at` implements "an action attached while firing first runs on the next episode".

**Closing**. Each replica remembers the `episode_uid` it joined and closes only that one: `UPDATE … SET ended_at = ? WHERE episode_uid = ? AND ended_at IS NULL`. The replica whose update affects a row inserts the on-resolve runs in the same transaction. A slow replica therefore cannot close a newer episode.

**Staying open**. Pending, NoData, Error and Recovering leave the episode open. Only Normal closes it.

**Resets**. An edit or pause marks the open episode `resolve_suppressed`. If the rule fires again, the episode is joined and the mark is cleared. If the instance is Normal or missing, the episode closes without on-resolve runs. For an instance that was firing when its rule had no attachments, the reset handler writes the open row first, so attaching an action *and* editing the query in one save does not start a run mid-episode.

**After a restart**. On the first evaluation of a rule, its open episodes are loaded once. An open episode whose instance is not firing is closed after two consecutive evaluations agree, so one lagging replica cannot end it.

**Instance key**: `sha256` over the sorted labels, excluding labels Grafana adds and may change without changing the instance: `__alert_rule_namespace_uid__`, `grafana_folder`, `alertname` and the auto-generated routing labels. The state manager's `CacheID` is unsuitable because moving a rule to another folder changes it.

**Residual limit**: if one replica sees an instance resolve and another first sees it fire at a *later* tick, that is recorded as a new episode. This cannot be told apart from a genuine re-fire. `ha_single_node_evaluation` avoids it.

**Alternatives considered**:
- *Look up, then insert* (PRD §6.2): races (spec D6).
- *`serverlock` per instance*: designed for infrequent jobs, one row per action name, no episode semantics.
- *Gossip through the Alertmanager mesh*: eventually consistent, so duplicates remain possible.
- *Partial unique index on open rows*: MySQL does not support it.

## R4. Executing a run at most once

**Decision**: Run state lives in `alert_action_run`. Every transition is a conditional `UPDATE … WHERE state = <expected>`, and only the caller that affects one row proceeds.

- **Claim**: `approved → running`, setting `owner` and `lease_until`. The claim is committed before any byte is sent.
- **Pick-up**: the replica that creates or approves a run tries to claim it at once. Every replica also polls every 5 seconds for approved runs older than 5 seconds, which covers a replica that died before claiming.
- **Lease**: 90 seconds (longer than the 60 second maximum timeout), renewed while running. An expired lease moves the run to `failed` with "outcome unknown". It is never executed again.
- **Retries**: at most two, after about 2 and 8 seconds with jitter, inside the owning replica. Only when no connection was established (dial, DNS or TLS handshake failure before the request was written) or the target answered 5xx. `httptrace.WroteHeaders` distinguishes "never sent" from "maybe received".
- **Run identifier**: sent on every attempt as `X-Grafana-Action-Run-Id`, and available in templates as `.RunID`.
- **Pool**: a dedicated worker pool per replica (default 100), separate from evaluation and notification. Destination addresses that violate rules fail without retry.
- **Shutdown**: claimed runs that have not started sending go back to `approved`; the rest get up to 10 seconds to finish.

**Alternatives considered**: `SELECT … FOR UPDATE SKIP LOCKED` is not available in SQLite. Leader election is ruled out by FR-059.

## R5. Approvals

**Decision**: One transaction per vote:

1. `UPDATE alert_action_run SET updated_at = ? WHERE uid = ? AND state = 'pending_approval' AND expires_at > ?`. This takes the row lock and enforces expiry at the moment of approval.
2. Insert into `alert_action_run_approval`, unique on `(run_id, user_uid)`. A violation rolls back and returns "Already approved by you".
3. Count approvals. If the quorum is reached, move `pending_approval → approved` conditionally.

Counting after taking the lock gives the right answer at the default isolation level of all three databases. A counter updated in one `UPDATE` with a `CASE` was rejected because MySQL evaluates `SET` clauses left to right and the others do not.

- **Who may approve**: identity type `user`, with an interactive session (`UserToken` present, or auth proxy). Basic auth, API keys, service accounts, JWT and render identities are refused. Then `alert.actions:approve`, read access to the rule, and not the requester.
- **What is approved**: the rendered request is fixed when the run is created. The exact payload is encrypted (`request_sealed`), with secure headers referenced by the action's `secret_version` rather than copied. If `secret_version` differs at execution, the run fails. The masked copy (`request`) is what approvers see. The sealed copy is erased when the run ends.
- **Requests to approvers**: delivered with the existing `Alertmanager.TestIntegration` path, which sends one message through an existing contact point's integrations and works for both local and remote Alertmanagers. Delivery is recorded on the run and retried by the poller. Approve and Reject are ordinary links to the run page and require login, so they need no signature.

## R6. Buttons and `responseLink` need a change in `grafana/alerting`

**Findings**
- Slack, Teams, email and webhook receivers are in `github.com/grafana/alerting`. `GrafanaAlertmanager.ApplyConfig` builds them internally with `NoWrap`; `GrafanaAlertmanagerOpts` offers no hook for receivers. The Slack v1 receiver posts with an unexported client and has no field for actions.
- Template parsing and validation (`TemplateDefinition.Validate`) also happen there, so an unknown `responseLink` function is a parse error. `extendAlert` removes `__private__` annotations before templates run.
- A remote Alertmanager renders with the same library.

**Decision**: Make a small additive change in `grafana/alerting`, then bump the module here. This is how the repository already ships receiver changes (for example #137874). The contract is in [contracts/alerting-library.md](./contracts/alerting-library.md).

To keep this repository buildable and most work unblocked, Grafana talks to the library mainly through **data**: one private annotation, `__alert_response_ref__`. Older library versions ignore it. Only Slack follow-ups (R8) need a new Go option.

**Consequences**
- Everything except channel rendering, `responseLinks`, `responseLink` and Slack follow-ups can be built, tested and merged against the current library.
- Story 2 is not complete until the library change is released and `go.mod` is bumped. Development can use a local, uncommitted `go.work` entry pointing at a checkout.
- Grafana Cloud with a remote Alertmanager also needs Mimir to pick up the library version. Until then, those notifications are delivered without buttons.

**Alternatives considered**:
- *Override the exported `slack.Manifest` and `DefaultFuncs` package variables from Grafana*: works for the local Alertmanager but mutates another package's globals, needs a copy of the Slack receiver, and does nothing for a remote Alertmanager.
- *Vendor or fork the library in-tree*: more than 20 receivers to keep in sync.
- *Send a second message with buttons*: does not meet "the notification carries the buttons" and doubles channel noise.
- *Put links in ordinary annotations*: changes every message layout and exposes links in APIs and history.

## R7. Signing links without sharing Grafana's secret

**Decision**: A three-level key chain using HMAC-SHA256.

| Key | Where it exists | Derivation |
|---|---|---|
| Organization link key | Grafana only | 32 random bytes per organization, encrypted with `secrets.Service`, in `alert_action_org_settings` |
| Alert key | Sent with the alert, in `__alert_response_ref__` | `HMAC(orgKey, "v1" ‖ org ‖ rule ‖ instance ‖ issue day)` |
| Link signature | In the link | `HMAC(alertKey, payload bytes)` |

The renderer, local or remote, can only produce links for the alerts it was given. It never receives the organization key or `secret_key`. Grafana verifies by recomputing the alert key from the payload.

Rules enforced again at confirmation, whatever the signature says: expiry no later than the issue day plus one day plus the configured lifetime, duration at most 7 days, at least one exact non-empty matcher, no unknown fields, rule exists, links enabled.

**Why a random key and not one derived from `secret_key`**: `conf/defaults.ini` ships a publicly known default `secret_key`. Deriving from it would let anyone forge links to an installation that kept the default. A stored key also allows rotation, which revokes every outstanding link.

**Protecting the alert key**: the annotation is a credential for one alert. It is removed from alert and alert-group API responses, from alerts sent to external Alertmanagers, and from state and notification history. The library already strips `__…__` annotations from template data and webhook payloads.

**Token in the URL fragment**: links look like `<root_url>/alerting/respond#t=<token>`. `pkg/middleware/loggermw` logs `URL.Path`, and proxies log query strings. Browsers send neither the fragment to the server nor in `Referer`. A scanner that fetches the page receives only the static application shell. `public/app/app.ts` must read and strip the fragment **before** `initEchoSrv()`, because `Echo.ts` and Faro record `window.location.href`.

**Risk**: some mail gateways rewrite links and could drop the fragment. The page then says the link is incomplete and changes nothing. Verify with the design partners' mail gateways during preview.

**Alternatives considered**: signing in Grafana for every possible link (impossible for `responseLink` parameters evaluated in a remote template); asymmetric signing keys from `pkg/services/signingkeys` (the renderer would still need a private key); storing each link in the database (a write per alert per notification).

## R8. Slack follow-ups

**Decision**: Only Slack with a bot token returns a message timestamp and channel, so only it gets a threaded follow-up. The library reports `(alert, integration UID, channel, ts)` through a new optional recorder; Grafana stores it in `alert_response_message` and posts `chat.postMessage` with `thread_ts`, using the contact point's stored token. Names and comments are escaped (`&`, `<`, `>`) and sent with `mrkdwn: false` and `link_names: false`, so they cannot mention anyone. Slack incoming webhooks, Teams, email and remote Alertmanagers get no follow-up, as FR-041 allows.

## R9. Identity for Grafana actions

**Decision**: An in-process identity per organization, not a service account. It is an `identity.StaticRequester` of type access policy, named `alerting-actions`, whose permissions are the fixed built-in set plus grants stored in `alert_action_org_settings`.

| | Permissions |
|---|---|
| Built in | create silences, create annotations, read and update alert rules (used only by Pause rule) |
| Granted | added by an org admin, who must hold each permission being granted |

- Built-in operations call the silence, annotation and rule services directly. Code, not permissions, limits them to the triggering instance or rule.
- Grafana API requests are dispatched in memory to Grafana's own HTTP handler, with **only the granted** permissions. A new authn client recognizes a value under an unexported context key. HTTP clients cannot set Go context values, so it cannot be used from the network. The handler is injected after server construction, to avoid a Wire cycle.
- There is no database user, token or password, so nothing can log in or be issued credentials (FR-011).

**Permanent denials** (FR-013), applied when granting and again when running:
- *Permissions*: `users*`, `org.users*`, `teams*`, `roles*`, `permissions*`, any `*.permissions:*`, `serviceaccounts*`, `apikeys*`, `settings*`, `server*`, `orgs*`, `ldap*`, `migrationassistant*`, `alert.actions*`.
- *Paths*, after cleaning and decoding: `/api/admin`, `/api/users`, `/api/user`, `/api/org`, `/api/orgs`, `/api/teams`, `/api/access-control`, `/api/serviceaccounts`, `/api/auth`, `/api/v1/response-actions`, `/api/datasources/proxy`, `/api/plugins`, `/apis/iam.grafana.app`, `/login`, `/logout`.
- *Headers*: `Authorization`, `Cookie`, `X-Grafana-Org-Id` and `X-Grafana-*` cannot be set; `orgId` in the query is refused.
- *Rules*: a request that would add or change `responseActions` is refused for this identity.

**Alternatives considered**: managed external service accounts (`extsvcaccounts`) issue a token and only work in the default organization, behind a separate toggle. An ordinary service account can be given a token by any admin, which FR-011 forbids. `identity.WithServiceIdentity` has fixed wildcard permissions.

**To verify during implementation**: `/apis/*` endpoints authorize through authlib claims. If they do not honor the static permissions, those paths must be refused in preview rather than run with broader rights.

## R10. Outbound requests and SSRF

**Findings**: Webhook contact points use `http.ProxyFromEnvironment` and optional per-integration TLS settings, and have no address filtering. SMTP has a recent precedent for `host_deny_list`/`host_allow_list` (`pkg/services/notifications/smtp.go`).

**Decision**: A dedicated client in `actions/outbound` with the same proxy and TLS behavior as webhooks (including optional CA, client certificate and "skip verify"), plus:
- `net.Dialer.Control` checks the resolved IP immediately before connecting, so DNS rebinding does not help.
- Built-in denials: loopback, unspecified, link-local, and known metadata addresses, including IPv4-mapped and NAT64 forms.
- Order: operator deny, operator allow, built-in deny, otherwise allow. Authors cannot influence it.
- `CheckRedirect` follows at most 5 redirects, applies the allowed-host and address rules to each, and drops secure headers whenever scheme, host or port differs from the original. The standard library ignores ports and custom header names, so it is not sufficient.
- URLs with embedded credentials and schemes other than `http`/`https` are refused.

**With a proxy**: Grafana connects to the proxy, so `Control` sees the proxy's address. Grafana checks the target host name and its own resolution of it first, and exempts the configured proxy address. The proxy could resolve differently, so operators must also restrict it. This is documented.

## R11. Keeping alert values as data

**Decision**: Contextual escaping by rewriting the parsed template, the approach `html/template` uses. When an action is saved, its URL, headers and body are parsed and an escaping function is appended to every output expression, chosen by position:

| Position | Treatment |
|---|---|
| URL scheme or port | Templates not allowed |
| URL host | Must match `[A-Za-z0-9.-]+`, otherwise the run fails; then `allowed_hosts` applies |
| URL path | Percent-encoded including `/`; a segment that is `.` or `..` fails |
| URL query | Query-encoded |
| Header value | Control characters fail the run. Header names cannot be templates |
| JSON body, inside quotes | JSON string escaping |
| JSON body, outside quotes | Encoded as a complete JSON value |
| Form body | Form-encoded |
| XML body | XML-escaped |
| Other body types | Inserted unchanged; the editor warns that no structure is protected |

Branches of an `if` or `range` that end in different positions are rejected on save. A rendered JSON body is parsed before sending. Functions come from the notification template set, without any function that disables escaping. Output is limited to 1 MiB.

Missing labels render as an empty string and are collected as warnings for Test and the run.

**Alternatives considered**: asking authors to use `toJson` or `urlquery` (contradicts FR-004); substituting placeholders and escaping afterwards (breaks conditions and functions on values).

## R12. Secrets

**Decision**: Secure headers use `secrets.Service` envelope encryption, as contact points do. The API returns only names and an "is set" flag. Encryption happens before a transaction starts, as `EncryptJsonData` requires.

- `secret_version` increases whenever a secure value or the destination (scheme, host, port, allowed hosts) changes. A destination change without re-entered values is refused on save and on test.
- **Masking** happens before anything is stored or logged. It covers each secure value raw, without its scheme prefix (`Bearer `, `Basic `), and Base64-, URL- and JSON-encoded. To catch a value cut by the 4 KiB limit, the reader takes 4 KiB plus the longest secret, masks, then truncates. If a secret is shorter than 4 characters, the response body is not stored at all.
- `Set-Cookie`, `Authorization`, `WWW-Authenticate`, `Proxy-Authenticate` and similar response headers are always masked.

## R13. Attachments on rules

**Decision**: A nullable `response_actions` JSON column on `alert_rule` and `alert_rule_version`, like `notification_settings`. It is therefore versioned, restorable and saved with the rule.

- **Omitted or empty**: the Go field is a pointer to a slice in partial-update types. `nil` keeps the existing value and `[]` clears it, handled in `PatchPartialAlertRule`, the provisioning service, file provisioning, Prometheus conversion and the Kubernetes legacy storage. Full-replacement `PUT` requests also keep the old value when the field is absent, because FR-053 requires it for tools that do not know the field.
- **Scheduler fingerprint**: `response_actions` is deliberately **not** added to `ruleWithFolder.Fingerprint()`. Changing attachments must not reset alert state.
- **`attached_at`**: set by the server per attachment and preserved while action, mode and trigger are unchanged. Not writable.
- **The same action twice** on one rule is refused, because the at-most-once guarantee is per action.
- **Delete guard**: saving a rule updates `ref_version` on each referenced action in the rule's transaction. Deleting an action takes the same row lock, then checks for references. A concurrent attach and delete cannot both succeed.
- **Recording rules** cannot have attachments.

## R14. Permissions

**Decision**: Three new actions, three fixed roles in the `Alerting` group, granted as FR-051 requires. Details in [contracts/configuration.md](./contracts/configuration.md#permissions). One authorization service, `ngalert/accesscontrol/actions.go`, is called by the service layer. REST, provisioning, file provisioning and Kubernetes paths all go through the service, so none can skip a check. File provisioning runs with full rights, as it does for other alerting resources.

"Can edit the rule" means `alert.rules:write` **and** read access in the rule's folder.

Access to a run follows the live rule's folder. When a rule is deleted, its last folder is copied to its runs in the same transaction.

## R15. Rate limits

**Decision**: One table, `alert_action_rate`, with `(bucket, window_start)` as the key. The limit is enforced atomically: `UPDATE … SET hits = hits + 1 WHERE … AND hits < ?`; no affected row means the limit is reached. It serves both the per-organization run cap and link confirmation limits (default 10 per minute per source address, 120 per organization). The source address is stored hashed.

Only requests with an **authentic** link touch this table. `web.RemoteAddr` trusts `X-Real-IP` and `X-Forwarded-For`, so a caller can invent source addresses. If failed attempts were stored, an anonymous caller could write unlimited rows and use up an organization's limit. Failed attempts are instead counted in a fixed-size in-memory limiter on each replica.

**Residual limit**: the per-source limit can be evaded unless a reverse proxy overwrites those headers. The signature protects links; the rate limit only reduces load and repeated use of a genuine link. The per-organization limit cannot be evaded this way.

**Alternatives considered**: in-memory limits are not shared across replicas, as FR-055 requires. Redis would be new infrastructure.

## R16. Creating one silence per link

**Decision**: `alert_response_event` has a unique `operation_key`, a hash of everything that defines the operation except expiry and issue day. Confirming inserts or claims the row, creates the silence through `SilenceStore`, then stores the silence ID. A second confirmation finds the row, checks whether the silence is still active and reports it; if it has expired, one caller takes over the row by compare-and-set. A claim older than 30 seconds without a silence ID can be taken over.

Silences are created by `alerting-actions` with a rule UID matcher, so they appear as rule silences and existing folder permissions apply. The existing silence size and count limits still apply.

## R17. Timeline and run views

**Decision**: Runs, acknowledgements and link silences come from the new tables and are merged with state history in the frontend. The state-history backends (annotations, Loki, Prometheus) are not changed.

**Rationale**: the backend is pluggable and may be disabled. Writing there would make the audit record depend on it and would lose filtering by permission and state.

## R18. Observability and audit

**Decision**
- Metrics in `metrics/response_actions.go`, following `contribute/backend/instrumentation.md`: no organization, action or rule labels.
- One `ngalert.actions` log entry per completed run, with the fields in FR-056.
- Audit entries go to a dedicated logger, `ngalert.actions.audit`. This repository has no general audit service, and a separate logger lets operators route or retain it with the existing `[log]` filters. Approvals and link uses are also in the database.
- Usage statistics register with `usagestats.Service.RegisterMetricsFunc`, which already honors reporting settings.

## R19. Feature control

**Decision**: The `alertingResponseActions` toggle (public preview, off by default) **and** `[unified_alerting.response_actions] enabled` (default `true`) must both be on. Checked when observing, creating, approving, claiming and confirming, and before adding the annotation. Tables are always migrated, so turning the feature on or off does not lose data. Attachments are still returned and preserved while it is off.

## R20. Retention

**Decision**: A new job in `CleanUpService` deletes, in batches, runs older than `run_retention` whose episode has ended, their approvals, response events, message references, old rate windows and long-closed episodes. Runs of an open episode stay, so their `dedupe_key` continues to block repeats. Run expiry is enforced at approval time; the poller only updates the displayed state.
