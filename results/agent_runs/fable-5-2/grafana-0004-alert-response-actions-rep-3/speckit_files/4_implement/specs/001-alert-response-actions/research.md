# Phase 0 Research: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions, so every open point is decided here. Each entry gives the decision, the reason and the alternatives. Findings marked **Verified** were checked against this checkout; findings marked **Not verified** could not be checked and are carried as risks in [plan.md](./plan.md).

## R1. Where the backend lives

- **Decision**: A new package tree `pkg/services/ngalert/responseactions/` inside the existing alerting service, wired from `pkg/services/ngalert/ngalert.go`. HTTP handlers go in `pkg/services/ngalert/api/` next to the existing ones.
- **Rationale**: The feature needs the state manager, the rule store, the silence service, the Alertmanager template layer and the alerting access-control helpers, all of which live under `pkg/services/ngalert/`. AGENTS.md asks for business logic in `pkg/services/<domain>/`.
- **Alternatives considered**: A new App SDK app under `apps/alerting/` backed by unified storage. Rejected for this release: the exactly-once guarantees (R4, R6) depend on unique indexes and conditional updates in the SQL database, which unified storage does not offer in the same form, and unified storage can be deployed at a different cadence (see `pkg/storage/unified/AGENTS.md`).

## R2. Storage

- **Decision**: New tables in the main Grafana SQL database, created by a migration in `pkg/services/sqlstore/migrations/ualert/`. Attachments are stored on the rule itself as a JSON column `response_actions` on `alert_rule` and `alert_rule_version`. See [data-model.md](./data-model.md).
- **Rationale**: Every replica already shares this database, so it gives cross-replica coordination with no new infrastructure (FR-058). Storing attachments on the rule follows the existing `notification_settings` column (**Verified**: `pkg/services/ngalert/store/rules/models.go`), so attachments are versioned, exported, provisioned and diffed together with the rule (FR-059). "Is this action in use?" (FR-025) uses the same LIKE-then-post-filter technique that the store uses for `notification_settings` (**Verified**: `store/rules/alert_rule.go`).
- **Alternatives considered**: A separate normalised attachment table (cheaper reverse lookup, but attachments would fall out of rule versioning and export). Storing runs in Loki like state history (no transactions, optional dependency).

## R3. What counts as a firing episode

- **Decision**: An episode starts when an alert instance's state becomes `Alerting` from anything other than `Alerting` or `Recovering`. It ends when the instance becomes `Normal` from `Alerting` or `Recovering`, or when its state is removed (stale series, rule deleted or paused). `NoData` and `Error` states are not episodes unless the rule maps them to `Alerting`.
  - Run-on-resolve fires only when the episode ends through evaluation (including a missing series being resolved). It does not fire when the rule is paused or deleted.
  - When a rule is edited, Grafana resets its state (**Verified**: `ResetStateByRuleUID` in `state/manager.go`). The episode is left open, so an instance that fires again straight after the edit stays in the same episode and its automatic actions do not run a second time. A reconciler closes such an episode, without resolve runs, if the instance is not firing after a grace period of two evaluation intervals (minimum one minute).
- **Rationale**: Matches what users see as "firing" and "resolved" in the UI and in notifications. Re-running a fix because someone edited the rule would be exactly the duplicate launch this feature is meant to remove.
- **Alternatives considered**: Using the Alertmanager's view of the alert (would tie execution to notification policies and grouping, and would not work with a remote Alertmanager).

## R4. Exactly once per episode across replicas (FR-018, FR-019, SC-001)

- **Decision**: One row per alert instance in `alert_response_episode`, keyed by org, rule and instance fingerprint, used as a compare-and-swap register.
  - **Open**: insert the row, or `UPDATE … SET seq = seq + 1, state = 'open', fired_at = ? WHERE key AND state = 'closed' AND closed_at < ?`. The replica whose statement changes one row owns the episode start and inserts the automatic runs in the same transaction.
  - **Close**: `UPDATE … SET state = 'closed', closed_at = ? WHERE key AND state = 'open' AND fired_at <= ?`. The owner inserts the resolve runs in the same transaction.
  - The timestamp guards stop a replica that is behind from reopening an episode another replica already closed, or closing a newer one.
  - As a second line of defence, automatic runs carry a `dedup_key` (rule, instance, episode sequence, attachment, phase) under a unique index.
  - The hook is in `schedule/alert_rule.go` after `ProcessEvalResults` (**Verified**: it returns the state transitions). Transitions are handed to a per-rule ordered queue so evaluation never waits on the database (SC-011). A reconciler on every replica compares firing instances in the state cache with the episode table once a minute and claims anything that was missed, so a replica crashing between evaluation and claim does not lose a run.
- **Rationale**: A conditional single-row update is atomic on SQLite, MySQL and PostgreSQL, so the guarantee does not rest on "look, then insert". Nothing new has to be deployed.
- **Alternatives considered**: Using `FiredAt` as the episode identity (replicas can disagree on the timestamp). Running actions only on one replica chosen through the Alertmanager gossip cluster (membership is eventually consistent; two replicas can both believe they are responsible). A distributed lock service (new infrastructure, forbidden by FR-058).

## R5. Executing a run

- **Decision**: Runs are rows with a state machine (see [data-model.md](./data-model.md)). A replica claims a run with `UPDATE … SET state = 'running', claimed_by, lease_until WHERE uid = ? AND state IN ('queued','approved')`; only the replica that changes the row sends the request. The replica that created the run tries at once; every replica also polls every five seconds for ready runs nobody picked up and for due retries.
  - Retries (FR-020): automatic runs only, at most two, after 5 s and 30 s, for network errors and 5xx answers. 4xx answers, destination refusals, template errors and the rate cap are final.
  - A run left in `running` after its lease expired (replica died mid-request) is marked failed with reason `interrupted`. It is **not** sent again.
  - The per-org cap (FR-024) is an atomic counter row per org and minute: `UPDATE … SET count = count + 1 WHERE count < ?`. A run counts once, at its first attempt; test runs count too.
- **Rationale**: Grafana cannot know whether an interrupted request reached the target. For actions that restart or roll back production, a possible duplicate is worse than a visible failure, and the failure is recorded so nothing is dropped silently.
- **Alternatives considered**: Re-sending interrupted runs (at-least-once; can double-launch). An in-memory counter per replica for the cap (the real cap would be multiplied by the number of replicas).

## R6. Approvals (FR-026 to FR-035, SC-004)

- **Decision**: Each decision is a row in `alert_response_action_decision` with a unique index on (run, user). A decision is processed in one transaction:
  1. Touch the run row with `UPDATE … WHERE uid = ? AND state = 'pending_approval' AND expires_at > now`. This takes the row lock on all three databases and serialises simultaneous approvers. No row changed means the run is no longer pending, and the current state is returned.
  2. Check that the action version and the attachment fingerprint stored on the run still match; if not, cancel the run.
  3. Insert the decision. A unique-index conflict is answered with "Already approved by you" and is not an error (FR-030).
  4. Count approvals; if the count reaches the quorum stored on the run, set the state to `approved`.
  - The quorum, the requester and the rendered request are fixed on the run when it is requested. Changing or deleting the action, or changing the attachment, cancels pending runs in the same transaction as the change; step 2 is the backstop.
  - An approver must be a signed-in **user**. Service accounts, API keys and anonymous sessions cannot approve, because quorum counts different people (FR-027).
  - For automatic runs the requester is the attachment's `updatedBy`, which the server sets and clients cannot send (FR-028). For file-provisioned rules it is the provisioning identity, so no person is excluded; this is documented.
  - Changing or deleting an action is checked against the **stored** `requiresApproval`, not the incoming payload (FR-034).
  - Expiry is enforced in step 1 and by a sweeper that moves old pending runs to `expired`.
  - The "where from" of a decision (Grafana, Slack, Teams) is an informational hint taken from the link the approver followed. Every decision is in fact made on a Grafana page.
- **Rationale**: Locking the run row first removes both failure modes: executing twice, and two simultaneous approvals each seeing too few votes and neither starting the run.
- **Alternatives considered**: Count then update without a lock (the race the spec forbids). `SELECT … FOR UPDATE` (not available on SQLite).

## R7. Templates that cannot change the shape of the request (FR-003, FR-004)

- **Decision**: Action templates use Go `text/template` with the Alertmanager function set, the same language as notification templates. After parsing, every `{{ … }}` output in the template tree gets an escaping step appended, chosen by the field it is in. This is the technique `html/template` uses, so it also covers values that went through template functions.
  - **Address**: outputs are percent-encoded down to unreserved characters. An output equal to `.` or `..` fails the run. Only Grafana's own external address passes unescaped, through a dedicated type that template functions cannot produce. After rendering, the address is parsed and must be `http` or `https`, have no user-info part and no control characters.
  - **Headers**: an output containing CR, LF or NUL fails the run. Header names are fixed text, not templates.
  - **Body**: the action declares a body format. `json`: each output is written as a complete JSON value, and the rendered body must be valid JSON. `form`: outputs are query-escaped. `text`: outputs are written as they are, and the documentation says no structure is guaranteed.
  - Secure header values are literal secrets and are never passed through the template engine.
  - A missing label, annotation or input renders as empty; the result is validated like any other.
- **Rationale**: Label values often come from the monitored systems. Escaping on output rather than on input means a function such as a base64 decode cannot bring delimiters back in.
- **Alternatives considered**: Escaping the data before rendering (functions can undo it). Rendering twice and comparing shapes (does not explain failures and is easy to get subtly wrong).

## R8. Where a request may go (FR-005, FR-006, FR-007)

- **Decision**: A dedicated HTTP client in `responseactions/executor`:
  - The dialer's `Control` hook checks the IP address actually being connected to. Loopback, link-local (including `169.254.169.254` and `fe80::/10`), unspecified and multicast addresses are always refused, including their IPv4-mapped IPv6 forms. Operator allow and deny lists (CIDR ranges and host patterns) are applied in the same place.
  - No proxy is used, because the check would then see only the proxy's address.
  - An action with a templated host must declare allowed hosts; the rendered host is matched before sending.
  - Redirects are followed at most three times through `CheckRedirect`. Each hop is checked like the first address. Secure headers are removed when the scheme, host or port differs from the original, and a redirect from `https` to `http` is refused. Go removes only a few well-known headers across hosts on its own, so custom credential headers are removed explicitly.
  - The request is abandoned at the action's timeout, and at most 4 KiB of the response body is kept.
  - Private network ranges are allowed by default and can be switched off with `allow_private_networks = false`.
- **Rationale**: Checking at connect time defeats DNS answers that change between check and use. The targets in the PRD (AWX, Rundeck, Jenkins, in-cluster services) are usually on private networks, so refusing them by default would make the feature unusable on-premises.
- **Open for review**: allowing private ranges by default gives Editors a way to reach internal services and read the first 4 KiB of the answer. The spec leaves this default to the operator setting; Access Control should confirm it. Hosted Grafana should set it to `false`.
- **Consequence for tests**: test servers listen on loopback, so the executor takes the address guard as a constructor argument. There is no configuration option that disables the loopback rule.

## R9. Secure values (FR-008, FR-009, FR-050, SC-005)

- **Decision**: Secure header values are encrypted with the secrets service, as contact-point secure settings are (**Verified**: `notifier/crypto.go`, `EncryptIntegrationSettings`). API responses carry `secureFields: {"<header>": true}` only. An update that changes the address template or the allowed hosts without supplying the secure values again is rejected with a validation error.
  - The run record stores the request with secure values already replaced by `[REDACTED]`; the real values are put in only when the request is sent.
  - In the response, `Set-Cookie`, `Authorization`, `Proxy-Authorization`, `WWW-Authenticate` and `Proxy-Authenticate` are hidden. The kept body, the headers and the error text are scanned for each secure value in plain, base64 and URL-encoded form.
  - Copy as curl is built in the browser from the redacted record, with shell placeholders such as `$AUTHORIZATION` and every argument single-quoted, so pasted text cannot run extra commands.
- **Alternatives considered**: Silently dropping secure values when the address changes (the action would then fail in a confusing way).

## R10. The actions identity (FR-011 to FR-013)

- **Decision**: An in-process identity built in code for each call, with a fixed permission list and the org of the action. It is not a user or a service account, has no password, token or database row, and so cannot log in or be given extra roles by an admin.
  - Built-in operations call the Go services directly (rule store, silence service, annotation repository) and take their target from the run: *Pause rule* uses the run's rule UID; *Create silence* always adds the rule-UID matcher; *Add annotation* uses the rule's alert history or its linked dashboard panel.
  - *Grafana API request* is dispatched inside the process to Grafana's own HTTP handler, with the identity attached to the request context and recognised by a small authentication client. Nothing travels over the network, so no credential exists and the loopback rule in R8 needs no exception. Normal access control then applies to the identity's fixed permissions: alert rules, silences and instances, annotations, and read access to dashboards and folders. The path must be under `/api/` or `/apis/`, is normalised, and is refused if it falls under a deny list covering users, teams, orgs, roles and permissions, service accounts, API keys, authentication and SSO settings, server administration, data sources, secrets and Response Actions itself.
  - Creating or changing a *Grafana API request* action requires the org Admin role.
- **Rationale**: The permission list is an allow list and is the real control; the path list is defence in depth.
- **Not verified**: that the HTTP server's handler can be invoked in-process with a context-carried identity without changes to the authentication middleware order. If it cannot, the fallback is to offer *Grafana API request* only for an allow list of routes implemented as direct service calls, and to say so in the release notes.
- **Spike outcome (T104) — Verified**: in-process dispatch works without any change to the middleware order. `TestActionsIdentityInProcessDispatch` in `pkg/services/ngalert/responseactions/identity_test.go` runs the real authentication service and the real context middleware in front of access-control-protected routes and shows that:
  - a request passed straight to the HTTP handler with the context mark is served under the actions identity, in the action's org, signed in, with no org role;
  - normal access control then applies to the fixed permission list (a route outside it answers `403`);
  - the client (`pkg/services/authn/clients/response_actions.go`) looks only at an unexported context key, so no header, cookie, query parameter or token of an outside request can select it, and it runs before every other client, so credentials on an in-process request are never used;
  - a request that names another org (header or query) is refused by the client rather than served.
  The fallback (an allow list of routes as direct service calls) is therefore not needed. Points found while proving it:
  - The identity is typed as a service account with ID `0`. Anonymous identities are not signed in, and access-policy identities are treated as trusted services in parts of `/apis/`, so neither fits. Under `/apis/`, authorizers that look permissions up in the database by ID find nothing for it and refuse; `/api/` routes use the identity's own list.
  - When the client refuses a request, authentication falls through to the other clients, as for any failed client. The executor sends no credentials and no org header or `orgId` parameter, and refuses a namespace of another org before dispatch, so nothing is left for them to accept.
  - The HTTP server is built after the alerting service, so its handler is given to the executor after start-up (`executor.Grafana.SetAPIHandler`). Until then a *Grafana API request* run fails without sending anything.
- **Alternatives considered**: A managed service account per org with a stored token (a long-lived credential, and admins could grant it more roles). The Admin role from the PRD (rejected in the spec).

## R11. Response links (FR-036 to FR-048, SC-006)

- **Decision**:
  - Only **Acknowledge** and **Silence** links carry authority. They are tokens `v1.<payload>.<signature>` signed with HMAC-SHA256. The signature covers the exact payload bytes: org, rule, alert instance fingerprint and labels, operation, duration, scope, matchers, comment, issue time, expiry and a random identifier. See [contracts/response-links.md](./contracts/response-links.md).
  - **Signing key**: a random 32-byte key per org, stored encrypted in `alert_response_settings`, with a key identifier so it can be rotated. This departs from the spec's note that the instance signing key is reused. The instance `secret_key` has a published default value (**Verified**: `conf/defaults.ini`), so links signed with it could be forged on any instance that kept the default. The `signingkeys` service issues asymmetric keys whose rotation is tied to identity tokens.
  - The token travels in the URL **fragment** (`/alerting/respond#t=…`). Fragments are not sent to the server, so tokens stay out of access logs and `Referer` headers, and a chat application's pre-fetch receives only the generic page. The page posts the token to a describe endpoint (no effect) and, after **Confirm**, to a confirm endpoint.
  - At confirm time the server checks again: feature toggle, org switch, signature, expiry, that the rule exists, and the duration against the operator maximum. It always adds the rule-UID matcher to the silence, whatever the payload says.
  - **Idempotency**: the link identifier is inserted into `alert_response_link_use` under a unique index before the silence is created. A second confirmation finds the row and reports "already silenced".
  - **Attribution**: without a session the silence's creator is the fixed value `response-link`, and the optional self-declared name (64 characters at most, control characters removed) is stored and shown as unverified. With a session the Grafana user is recorded. The silence list shows a badge and can filter on it.
  - **Rate limit**: token buckets per client address and per org on the two public endpoints, in memory on each replica.
  - **Run**, **Approve** and **Reject** buttons are ordinary deep links to authenticated Grafana pages. They carry no authority, so they are not signed.
  - **Size**: if a link would be longer than 2,000 characters (very large label sets), that instance gets a "Respond in Grafana" link instead of buttons.
  - **Preview** renders a fixed, unusable address.
  - An acknowledgement is a record on the timeline. It does not change notification behaviour.
- **Alternatives considered**: Storing each link in the database and sending only an identifier (a write for every button of every notification). Putting the token in the query string (ends up in logs). Signing with `secret_key`.

## R12. Buttons and the `responseLink` function in notifications

- **Decision**: Links are produced when the notification is rendered, by a `ResponseLinker` that Grafana gives to each org's Alertmanager. It supplies the default links for each alert (`ResponseLinks`) and backs the `responseLink` template function. It finds the rule from the alert's rule-UID label and caches the rule's manual attachments and the org switch for 30 seconds.
- **Requires a change outside this repository**: the Slack, Microsoft Teams, email and webhook notifiers and the template function map live in `github.com/grafana/alerting`. A companion change there has to add the injection point, the `ResponseLinks` field on the extended alert, the buttons in the Slack and Teams notifiers and the `responseLinks` object in the webhook payload. This repository then raises the module version. The email template is in this repository (**Verified**: `emails/templates/ng_alert_notification.mjml`).
- **Not verified**: the exact extension points of the pinned `grafana/alerting` version. The module was not in the local module cache and was not downloaded.
- **Limits of the preview**:
  - With a remote Alertmanager (`pkg/services/ngalert/remote/`) notifications are rendered elsewhere, so buttons and `responseLink` are not available. Automatic and manual runs, approvals and history are unaffected.
  - FR-047 (a follow-up in the thread) is planned for Slack bot-token contact points only. It needs the notifier to report the message it sent, which is part of the companion change. If that is not available in time, it is delivered after the preview and listed as a known gap.
- **Alternatives considered**: Computing links when alerts are sent to the Alertmanager and carrying them as annotations. Rejected: the tokens would be readable through the alerts API by anyone who can read instances, and custom `responseLink` buttons cannot be known in advance.

## R13. Permissions (FR-022, FR-052, FR-055, FR-056)

- **Decision**: Four new actions, registered beside the existing alerting actions (**Verified**: `pkg/services/accesscontrol/models.go`, `ngalert/accesscontrol/roles.go`):

  | Action | Scope | Default |
  |---|---|---|
  | `alert.response-actions:read` | none | Viewer, Editor, Admin |
  | `alert.response-actions:write` | none | Editor, Admin |
  | `alert.response-actions:run` | `folders:uid:*` | Editor, Admin |
  | `alert.response-actions:approve` | none | Admin |

  Fixed roles: `fixed:alerting.response-actions:reader`, `:writer`, `:runner`, `:approver`.
  - The org switch for response links and *Grafana API request* actions require the org Admin role, checked directly, so the count of permissions stays at four as the spec says.
  - A run is visible to a user who holds `alert.rules:read` on the rule's **current** folder. For a deleted rule the folder stored on the run is used. Test runs without a rule need `alert.response-actions:write`.
  - A manual run needs `alert.response-actions:run` on the rule's folder plus the existing permissions to read the rule and its instances.
- **Alternatives considered**: Adding these to the existing `fixed:alerting:writer` role (would give run rights to every custom setup that uses that role).

## R14. Applying attachment rules on every channel (FR-017, FR-059)

- **Decision**: Structural validation (action exists in the org, inputs declared, required inputs present, types correct, mode valid) runs in the rule store's insert and update paths through an injected validator, so the rule editor, the ruler API, the provisioning API, file provisioning and the rules app adapter cannot skip it. Permission checks (edit the rule and read the library) are made in the API layers, where the caller is known. `updatedBy` is set by the server whenever an attachment's content changes.
- **Follow-up inside this feature**: the `response_actions` field is added to the ruler and provisioning API models, the export formats, the file provisioning types and the alert rule kind in `apps/alerting/rules/kinds/`.

## R15. Run history in the UI, retention and operations (FR-049 to FR-054, FR-057, FR-060)

- **Decision**:
  - Runs and acknowledgements are read from the SQL tables through the new API. The alert instance timeline merges them with state history in the browser. Nothing is written to the state history backend, so the feature works with every backend.
  - There are no update or delete endpoints for runs, decisions or acknowledgements. A background job on every replica deletes records older than the retention period in batches.
  - Settings live in a new section `[unified_alerting.response_actions]` in `conf/defaults.ini`. See [contracts/permissions-and-config.md](./contracts/permissions-and-config.md).
  - Feature toggle `alertingResponseActions` is registered in `pkg/services/featuremgmt/registry.go` as public preview, off by default.
  - Metrics follow `contribute/backend/instrumentation.md`: four collectors with a small fixed set of label values and no org, rule or action labels.
  - One info log line per finished run. Headers, bodies and tokens are never logged.
  - Anonymous usage statistics are registered through the usage stats service.

## R16. Frontend

- **Decision**: All UI is in `public/app/features/alerting/unified/`, with RTK Query for data, function components, `@grafana/ui` layout components, MSW-based tests and translated strings, as required by that directory's AGENTS.md. The public confirmation page is a chromeless route that works without a session, like the snapshot route (**Verified**: `reqNoAuth` routes in `pkg/api/api.go`). Response bodies and link descriptions are rendered as text only.
- **Delivery**: backend and frontend changes go in separate pull requests (AGENTS.md).

## R17. Testing approach

- **Decision**:
  - Go unit tests for templates, the destination guard, redaction, link tokens, the state machine and authorisation. `testing/synctest` is used for retries, leases and expiry instead of sleeps.
  - `TestIntegration*` tests against the database matrix for the episode register, the run claim, the quorum transaction and the rate counter, each driven from many goroutines.
  - API tests in `pkg/tests/api/alerting/`, including a multi-replica test modelled on `high_availability_test.go`.
  - Fuzz tests for address escaping and for altered link tokens.
  - Frontend tests follow the `frontend-testing-strategy` skill and `TESTING.md` in the alerting directory.

## Spec decisions still awaiting review

The spec asks the Alerting squad and Access Control to review its departures from the PRD before planning. That review has not happened. The plan takes the spec as written and adds these points for the same reviewers:

1. Private network destinations are allowed by default (R8).
2. Response links are signed with a per-org key instead of the instance signing key (R11).
3. Interrupted runs are failed, not sent again (R5).
4. Service accounts and API keys cannot approve (R6).
5. Buttons are not available with a remote Alertmanager in the preview, and the thread follow-up is limited to Slack bot tokens (R12).
6. The feasibility of in-process dispatch for *Grafana API request* (R10).
