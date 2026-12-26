# Research: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this checkout (`13.4.0-pre`) and `github.com/grafana/alerting@v0.0.0-20261113222548-56ba26dfa050`, the version pinned in `go.mod`. Nobody was available to answer questions, so every open point is decided here. Points a reviewer should confirm are collected in [Open confirmations](#open-confirmations).

## R1. Where the feature lives and which API style it uses

**Decision**: A new package `pkg/services/ngalert/responseactions`, built in `AlertNG.init()` and started from `AlertNG.Run()`. Its HTTP API is defined in `pkg/services/ngalert/api/tooling/definitions` and generated like the rest of the ngalert API. The four unauthenticated or link-redeeming handlers are registered directly on the route register.

**Rationale**: The feature needs the state manager, rule service, silence service and Alertmanager, all of which `AlertNG` owns. Runs, decisions and link confirmation are transactional commands on SQL rows, not declarative resources.

**Alternatives considered**:

- *App SDK app under `apps/alerting/`*: fits the action library, but not run claiming, quorum counting or unauthenticated confirmation. It would split one transaction over two storage layers. The action model below is spec-shaped, so a library kind can be added later over the same service, as `receiver` was.
- *Separate top-level service*: would need most of `AlertNG` injected and creates an import cycle through the rule store.

## R2. Storing attachments on the rule

**Decision**: Add a nullable text column `response_actions` (JSON) to `alert_rule` and `alert_rule_version`. Maintain a derived table `alert_rule_response_action` in the same transactions that insert, update or delete rules.

**Rationale**: Rule versions, restore, export and the deleted-rules view all work from these two tables, so a column gives history for free (FR-023). The derived table answers "which rules use this action" without scanning JSON (FR-010), and records when each attachment was added (R4).

- `alertRuleVersion.EqualSpec` must compare the new column, or attachment-only edits would create no version.
- `ruleWithFolder.Fingerprint()` in `schedule/registry.go` lists the fields that reset alert state. Attachments must **not** be added: otherwise editing an attachment would reset state and re-trigger actions.
- Deletion race: attaching increments `alert_response_action.attach_rev`, and deleting updates the same row before counting references. The row lock serializes the two on all three databases.

**Alternatives considered**: the existing `metadata` JSON column (holds editor hints; hides a functional field) and only a join table (loses version history).

## R3. Older clients must not remove attachments

**Decision**: In every rule write API, an *absent* field means "keep the current value" and an explicit empty list means "remove all". This uses `AlertRuleWithOptionals` with a new `HasResponseActions`, following `HasPause` and `HasEditorSettings`.

This covers the ruler API, the provisioning API and Terraform, and the `rules.alerting.grafana.app` `v0alpha1` and `v1beta1` kinds. For the Kubernetes-style API an absent optional field would normally mean removal; there the legacy storage adapter keeps the value and returns an API warning. File provisioning is declarative and has no older client, so absent there means none.

**Alternatives considered**: a version header (existing Terraform providers do not send one).

## R4. One run per firing episode

This is the hardest requirement (FR-024, SC-001). By default every replica evaluates every rule; `ha_single_node_evaluation` is optional.

**Why `FiredAt` is not enough**: tick times are aligned across replicas, but replicas can observe the threshold on different ticks. `SetAlerting` also resets `FiredAt` on Alerting → NoData → Alerting. A unique key on `FiredAt` would allow duplicates.

**Decision**: A table `alert_response_episode` holds one row per rule and instance. It is the only arbiter of episodes. Replicas submit *observations*, and a transaction applies them with compare-and-swap on `revision`:

| Observation | Latest episode | Result |
|---|---|---|
| Firing | none | open a new episode, create "firing" runs |
| Firing | open | join; no run |
| Firing | interrupted, within `for` + 2 intervals | resume the same episode; no run |
| Firing | interrupted, later | open a new episode, create runs |
| Firing | closed, `firedAt` ≤ `resolvedAt` | late observer; no run |
| Firing | closed, `firedAt` ≤ `resolvedAt` + 1 interval, and this replica never saw that episode | replica skew; no run |
| Firing | closed, otherwise | open a new episode, create runs |
| Normal after firing | open | close, create "resolved" runs |
| Normal | interrupted | close silently |
| Normal | closed or none | nothing |
| Reset (rule edited, paused or deleted) to version V | open with rule version < V | mark interrupted; no run |
| Reset | otherwise | nothing |

Runs are inserted in the same transaction. A unique index on `alert_response_run.dedup_key` (hash of org, rule, action, instance, episode, event) is the second, independent guarantee. Manual and test runs use the client's submission ID as the key (FR-031).

**No missing runs**: observations are level-based, not edge-based. Each evaluation offers the current state, and an in-memory set of confirmed observations filters out those already applied. If the database is unavailable, or Grafana restarts between saving state and creating the run, the observation is offered again. After a restart each instance is re-checked once against its episode row, which also recovers a resolution missed in a crash.

**Details**:

- "Firing" is state `Alerting`, including no-data and error conditions *mapped to* Alerting. The separate `NoData` and `Error` states do not open an episode. `Recovering`, `NoData` and `Error` do not close one.
- A series that disappears and is resolved by Grafana (`MissingSeries`) counts as resolved.
- An action attached while an instance is already firing does not run for that episode. The derived table's `attached_at` is compared with `firedAt`.
- Conflicting inserts use `ON CONFLICT DO NOTHING` on PostgreSQL, because a constraint error aborts the whole transaction there. `pkg/infra/serverlock` uses the same approach.

**Accepted limits**: If replicas disagree about the data for more than one interval, each genuinely observed resolve-and-refire counts as an episode. Conversely, a replica that has just restarted may treat a refire within one interval of a resolution as the old episode. Single-node evaluation removes the first case; the documentation will say so.

**Alternatives considered**: check-then-insert (the PRD's approach; races), server lock or leader election (ruled out by FR-025), keying on Alertmanager notifications (silences, grouping and repeats would change behavior).

## R5. Hook point that does not delay evaluation

**Decision**: Call an `ActionObserver` interface from `alertRule.evaluate` after `ProcessEvalResults` returns all transitions, and from `resetState` and the rule-deleted branch. The call copies what it needs into an in-memory map and returns. It does no I/O.

**Rationale**: `ProcessEvalResults` returns every transition, not only those due to be sent, so silences and resend timing have no effect. Backtesting and rule testing call the state manager directly and therefore never trigger actions. Rules without attachments skip the call.

Pending observations are bounded by the number of alert instances of rules with attachments. The map keeps an ordered list per instance, so fire → resolve → fire is not collapsed.

## R6. Executing runs across replicas

**Decision**: The run table is the queue. Each replica runs a dispatcher that wakes on local creation and otherwise polls every 2 seconds with jitter.

- **Claim**: `UPDATE … SET state='running', claim_token=? WHERE id=? AND state='approved'`. One affected row means this replica owns the run. All later updates include `claim_token`.
- **Interrupted runs**: the owner renews `lease_until` (30 s) every 10 s. Runs with an expired lease become `failed` with reason `outcome_unknown` and are never re-executed (FR-026). Graceful shutdown does the same immediately.
- **Limit**: a table counts executions per org and calendar minute with a conditional increment, in the same transaction as the claim. Automatic and approved runs wait up to 10 minutes. Manual and test requests take their slot when created, or get HTTP 429.
- **Fairness**: at most 100 concurrent executions per replica and 60 per org, choosing orgs in turn. One slow target or alert storm cannot block another org.

`approved` doubles as "cleared to run, waiting for a worker", also for actions needing no approval, because the spec fixes the list of states. The UI labels it **Queued**.

**Alternatives considered**: in-memory queue (loses runs), Redis (extra infrastructure), `SELECT … FOR UPDATE SKIP LOCKED` (not on SQLite).

## R7. Approvals

**Decision**: One transaction per decision: increment `revision` on the run `WHERE state='pending_approval' AND expires_at > now`, insert the decision, count approvals, and move to `approved` if the quorum is met.

The first update takes the row lock, which serializes deciders on MySQL and PostgreSQL; SQLite already serializes writers. The update must be the first statement of the transaction: on MySQL an earlier read would fix a snapshot that misses other approvals. A unique index on `(run_id, user_id)` makes a repeat approval a no-op reported as "Already approved by you".

- **A person**: identity type `user`, not anonymous, and not authenticated through basic auth, an API key or a token. Session, auth-proxy and JWT sign-ins qualify. This check sits beside the permission check in one function.
- **Fixed content**: the request is rendered when the run is created and stored. Secure header templates are the exception: their values cannot be stored readable, so the run keeps the template context plus the action's `secrets_version` and a destination hash. A difference at execution time cancels the run (FR-035).
- **Before execution** the dispatcher also cancels the run if the rule or action was deleted, the action was detached, or the feature is off.
- **Test on an unsaved draft** of an existing action uses the stricter of the saved and draft approval settings, and stored secrets only if the destination is unchanged.

## R8. Safe templating (FR-004)

**Decision**: Contextual escaping in `responseactions/render`, following the approach of `html/template`:

1. Parse with the notification template functions, minus `tmpl.*` functions that execute nested templates.
2. Rewrite the parse tree so every value-producing action ends in a marker function. Template text stays *structure*; every emitted value becomes *data*.
3. Execute, then walk the structure/data sequence with an encoder for the place:

| Place | Encoding | Rejected |
|---|---|---|
| URL scheme, credentials, port | none | any template value (at save time) |
| URL host | none | characters other than letters, digits, `-` and `.`; empty labels |
| URL path | path-segment escaping, `/` becomes `%2F` | `.` and `..` segments |
| URL query | query escaping | |
| Header value | none | control characters, including CR and LF |
| JSON body, inside a string | JSON string escaping | invalid UTF-8 |
| JSON body, outside a string | none | anything but a number, boolean or null, unless the expression ends in `data.ToJSON` |
| Form body | form escaping | |
| Other bodies | none | |

The final URL is parsed again, and scheme, port and host are compared with the expected structure. The final JSON body must parse.

**Alternatives considered**: a `urlquery` helper left to authors (one omission is a vulnerability), and `html/template` itself (does not know JSON or URL structure outside HTML).

## R9. Outbound HTTP client

**Decision**: A dedicated client in `responseactions/egress`; no reuse of `alerting/http.Client`, which allows only POST and PUT, has a fixed 30-second timeout, does not return the response, and has no destination rules.

- **Rules at connect time**: `net.Dialer.Control` checks the resolved address immediately before connecting, for every hop. IPv4-mapped and NAT64 addresses are unwrapped first.
- **Default blocks**: loopback, link-local, unspecified, plus known metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`). Operator blocks add to these. An explicit allow entry wins.
- **Proxy**: `HTTP_PROXY` and `HTTPS_PROXY` are honored. For proxied requests the requested host name or literal address is checked first, and the connection to the proxy itself is exempt (FR-013).
- **Connection reuse is off** (`DisableKeepAlives`). Go silently re-sends some requests when a reused connection drops, which would break FR-015.
- **Redirects**: at most 5. Secure headers are removed whenever scheme, host or port differ from the *original* request. Go's own rule only considers the domain.
- **Retries**: `httptrace` records whether any request bytes were written. Automatic runs retry twice (2 s, then 8 s, with jitter) only when nothing was written or the status is 5xx. Blocked destinations are not retried.
- **Timeout**: one context deadline per attempt covers DNS, connection, redirects and body.

## R10. Hiding secure values

**Decision**: Encrypt with `secrets.Service`, as contact points do. Redact before any write to the database or log.

The redactor replaces each secure value, both as stored and as rendered, and its plausible encodings (URL-escaped, JSON-escaped, base64), the credential after an auth scheme, and the decoded user and password of `Basic` values. It reads 4 KiB plus the longest secret before cutting to 4 KiB, so a secret split at the boundary cannot leak its first half. `Set-Cookie`, `WWW-Authenticate`, `Authorization` and similar response headers are always hidden.

`curl` text is generated on the server from the redacted record, with every argument in POSIX single quotes.

## R11. Response link signatures

**Decision**: HMAC-SHA256 with dedicated keys in `alert_response_link_key`, encrypted by the secrets service. **Not** the signing keys service.

**Rationale**: `signingkeys` creates one key per calendar month that expires 33 days after creation. A link issued on the 31st would lose its key about 3 days later, although links must last 7 to 30 days. A separate monthly key kept for 13 months fixes this, and still lets an expired link be recognized as authentic so sign-in can be offered (FR-044). Creation is race-free through a unique key ID.

- **Token**: `base64url(version ‖ key ID ‖ deflate(payload)) . base64url(MAC)`. The MAC is verified before decompression. Any change fails verification, and there are no separate parameters to add, repeat or alter.
- **Payload**: org, rule, instance, operation, duration, scope, matchers, comment, expiry and a random ID.
- **Placement**: in the URL *fragment*: `/alert-response#t=…`. Browsers never send fragments, so the token cannot reach Grafana or proxy access logs or the `Referer` header (FR-052). Link pre-fetchers do not see it either. The page posts it in a request body.
- **Size**: a button whose URL would exceed 2,900 characters is omitted and logged; Slack allows 3,000.

**Alternatives considered**: RS256 or ES256 JWTs (expiry problem above; longer URLs) and opaque IDs in the database (a write per button per notification).

## R12. The link page

**Decision**: A React page at `/alert-response`, `allowAnonymous` and `chromeless`, served by `hs.Index` without sign-in, as `/invite/:code` is. The backend always sends `X-Frame-Options: deny` and `frame-ancestors 'none'` for this route, even with `allow_embedding = true`.

**Run**, **Approve** and **Reject** go to `/alerting/response-actions/…`, which already requires sign-in and returns the user after login. These links carry only identifiers.

**Alternatives considered**: a server-rendered page (smaller, but no translations, theme or shared components) and anything under `/alerting/*` (all sign-in only).

## R13. Buttons in notifications

**Decision**: Extend `github.com/grafana/alerting` with an optional `ResponseLinks` interface on `templates.Config`. Grafana implements it per org. This needs a separate PR there, then a version bump.

- `templates.ExtendedAlert` gains a public `ResponseLinks` list (JSON `responseLinks`) and an unexported reference set by the notifier. Templates cannot forge the reference.
- `responseLink` takes the alert as its first argument, because template functions cannot see the current context: `{{ responseLink . "silence" "duration" "8h" }}`. A value not created by the notifier is refused, so the alert still comes from the notification (FR-051).
- Invalid parameters return an empty string and are logged.
- **Samples**: `TestTemplate` and any context with `nfstatus.TestNotificationKey` produce `/alert-response#sample`. This matters for security: test alerts accept arbitrary labels, so real links there would let someone sign a link for another team's rule.
- The state's cache ID is needed to identify the instance. The scheduler adds it as the private annotation `__alertInstanceId__`, overwriting any rule-defined value.

| Channel | Rendering | Limit |
|---|---|---|
| Slack | extra attachments with link buttons, at most 5 per attachment | 10 alerts |
| Microsoft Teams | one `ActionSet` per alert with `Action.OpenUrl` | 10 alerts and a 28 KB card |
| Email | button row per alert in `ng_alert_notification` | 20 alerts |
| Webhook | `alerts[].responseLinks` | all alerts in the payload |

Remaining alerts are covered by one link to Grafana. Any failure to build buttons is logged, and the message is sent without them.

**Not available in preview**: remote primary Alertmanager (rendering happens in Mimir, which has no keys), external Alertmanagers, and Mimir-style integration versions. Actions, runs and approvals inside Grafana work in all of these. Under a remote primary Alertmanager, saving a template that uses `responseLink` is rejected with an explanation, because Mimir would fail to parse it.

## R14. Thread replies and approval requests

**Decision**: Two further additions to the alerting library:

- After Slack `chat.postMessage` succeeds, a callback records channel and message ID per alert in `alert_response_thread`. A `ReplyInThread` method posts the result. Slack bot tokens are the only contact point type that can do this today.
- `NotifyReceiver` sends an approval request through a named contact point, bypassing routing. `TestIntegration` already does this for one integration. The dispatcher claims `approval_notified_at` first, so one request is sent per run.

If the contact point fails or was deleted, the run stays pending and is listed in Grafana.

## R15. Grafana actions and the service account

**Decision**: One normal service account per org, "Alerting response actions", basic role `None`, created on first use. Lookup is by stored ID; a concurrent creation is resolved by the unique row and `ErrServiceAccountAlreadyExists`.

- **Built-in operations** call the silence, annotation and rule services directly, as the service account's identity with an in-code permission set limited to the triggering rule's folder. Editors never gain anything from the account's stored permissions.
- **Grafana API request** is dispatched in-process to Grafana's own HTTP handler, so all normal middleware and permission checks apply. An authentication client recognizes an unexported Go context value, which no network request can carry. No token is created or stored.
- **FR-021 ceiling**: the client loads the account's permissions, removes those for response actions, users, teams, roles, permissions, service accounts, API keys and authentication settings, and passes the rest as `FetchPermissionsParams.RestrictedActions`. As a second layer, normalized paths for those areas are refused, because some routes check roles rather than permissions.
- A disabled account fails the run and is never re-enabled. If it was deleted, it is created again on next use, without earlier grants.
- *Pause rule* fails on provisioned rules, following the existing rule that they are not edited outside their source.

**Alternatives considered**: `ExtSvcAccountsService` (blocks admin edits, so nobody could grant more, and depends on a separate toggle) and a stored token with a loopback request (a credential to protect, and TLS and address problems).

## R16. Settings, toggle, metrics

**Decision**: Toggle `alertingResponseActions`, declared with `LegacyGo` and `LegacyFrontend` because new names must otherwise be `component.flagName`. The spec fixes this name. Settings are in `[unified_alerting.response_actions]`; the org switch is a column on `ngalert_configuration` and is read uncached when a link is confirmed.

Metrics follow the `grafana_alerting_*` convention without rule or action labels. See [contracts/configuration.md](./contracts/configuration.md).

## R17. Frontend data access

**Decision**: Tag the signed-in endpoints `stable`, so that they reach `public/openapi3.json` and the generated client `@grafana/api-clients/rtkq/legacy`, as the alerting `AGENTS.md` asks. The two public link endpoints stay unlisted and are called through `getBackendSrv`.

Runs and acknowledgements are merged into the instance timeline in the browser. Writing them to state history would tie the feature to whichever history backend is configured.

## Open confirmations

None blocks implementation.

1. **Release**: the spec puts the toggle in 13.3, but this checkout is already `13.4.0-pre`. The plan assumes 13.4 (off) with default-on still in 13.5, unless the work is backported.
2. **PRD §12 names**: the PRD is not in the repository. Metric and usage-stat names in the contract are proposals to check against it.
3. **`responseLink` syntax**: the leading alert argument differs from the PRD example (R13).
4. **Slack**: confirm in a real workspace that link buttons in attachments show no warning when the app has no interactivity configured.
5. **Limits not in the spec**: 10 attachments per rule, 20 inputs per action, 256 KiB rendered body.
