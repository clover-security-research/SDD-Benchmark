# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'Alert Response Actions (Fix it from the alert)', rev 5, 2026-12-07, feature toggle `alertingResponseActions`. Teams define remediation actions once in an org-wide library, attach them to Grafana-managed alert rules, and run them automatically or with one click from Grafana, Slack, Microsoft Teams, email or webhook payloads, with an optional multi-person approval step and a full record of every run."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define an HTTP action and run it automatically when an alert fires (Priority: P1)

An action author (for example, Marta on Northwind's platform team) creates an **HTTP request** action named *Restart ingestion worker* in the org's action library. She sets the method, the URL of the automation tool's job-launch endpoint, an `Authorization` header marked **secure**, and a body that passes the alert's `host` label and `summary` annotation to the job. She tests it against a recent alert instance and sees the tool's answer. She then attaches the action to the *Ingestion lag > 5m* rule in **Automatic** mode. The next time the rule fires for `host=ingest-07`, the job is launched exactly once for that instance, even though Northwind runs three Grafana replicas that all evaluate the rule, and the run with the tool's response appears on the alert instance's timeline.

**Why this priority**: This is the core value proposition (G1, G6) and the direct replacement for the badly-behaved "webhook pointed at AWX" workaround used by 38% of Cloud orgs with Grafana-managed rules. Without it there is nothing to run, approve, or record.

**Independent Test**: Create an HTTP action pointing at a test endpoint, attach it in Automatic mode to a rule, make the rule fire for two instances on an HA setup with several replicas, and verify the endpoint receives exactly one request per instance with the templated values, and that each run is visible on the instance timeline.

**Acceptance Scenarios**:

1. **Given** an Editor in an org with the feature enabled, **When** they create an HTTP action with a method, a templated URL, headers (one marked secure), a templated body, and save it, **Then** the action appears in the org library and reading it back shows `secure: true` in place of the secure header's value.
2. **Given** a saved HTTP action, **When** the author presses **Test** and picks an alert instance from a rule they can read, **Then** the action is rendered with that instance's labels, annotations and values, sent, and the response status, headers and body are shown.
3. **Given** an action attached in Automatic mode to a rule, **When** an alert instance moves from Normal (or Pending) to Alerting, **Then** the action runs once for that instance and a run record is created.
4. **Given** the same instance remains in Alerting across many evaluations, **When** the rule is evaluated again, **Then** no further runs are created for that firing episode.
5. **Given** a highly available installation where every replica evaluates the rule, **When** the instance starts firing, **Then** exactly one run is created and the target receives exactly one request, regardless of the number of replicas or their timing.
6. **Given** the instance resolves and later fires again, **When** the new firing episode starts, **Then** a new run is created for the new episode.
7. **Given** an attachment with **run on resolve** enabled, **When** the instance moves from Alerting back to Normal, **Then** the action runs once for that resolution.

---

### User Story 2 - Acknowledge and silence from chat without a Grafana account (Priority: P1)

A chat-only responder (Jonas, in Tessellate's NOC, with no Grafana account) sees the *Matchmaking queue depth* alert in `#alerts-prod` with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. He presses **Silence 4h**; a small Grafana confirmation page opens; he presses **Confirm** and a silence for that alert instance exists for 4 hours. Tessellate's platform team also offers a **Silence region 8h** button through their own notification template.

**Why this priority**: "Silence from Slack" is the second most up-voted alerting request and the top ask from design partners (G2). It is independently valuable even with no actions defined at all.

**Independent Test**: Configure a Slack (or email/Teams/webhook) contact point for a rule that has response actions enabled, trigger the alert, open the **Silence 4h** link in a browser that is not logged in, confirm, and verify a 4-hour silence matching the instance's labels exists and is attributed to a response link.

**Acceptance Scenarios**:

1. **Given** a rule with response actions enabled and a Slack, Microsoft Teams or email contact point, **When** a notification is sent, **Then** it contains **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons, plus one **Run: <action>** button per manual action attached to the rule.
2. **Given** a webhook contact point, **When** a notification is sent, **Then** the payload contains a `responseLinks` object with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and one `run_<action>` entry per manual action.
3. **Given** a response link, **When** it is opened (including automatic pre-fetching by a chat app), **Then** nothing changes until a person presses **Confirm** on the confirmation page.
4. **Given** an unauthenticated person on the confirmation page of a silence link, **When** they press **Confirm**, **Then** a silence is created with the scope and duration the link was signed with, and the silence records that it came from a response link (and the operator-visible link details).
5. **Given** an **Acknowledge** link, **When** it is confirmed, **Then** an acknowledgement is recorded on the alert instance's timeline.
6. **Given** a link whose parameters (duration, scope, matchers, comment, operation, org, rule or instance) were altered after it was issued, **When** someone confirms it, **Then** the request is refused and nothing is created.
7. **Given** a notification template author, **When** they use `responseLink` with an operation and parameters (for example `silence`, `scope=labels`, `matchers=region=<region label>`, `duration=8h`), **Then** the rendered message contains a working, signed link for exactly those parameters, and the template preview renders it against sample data.
8. **Given** an org admin has turned response links off for the org, **When** anyone confirms a previously delivered link, **Then** the request is refused with a clear message and no notification for that org carries new response buttons.

---

### User Story 3 - Run a manual action on demand (Priority: P2)

A responder who is an Editor in the folder that owns an alert opens the alert instance in Grafana (alert list or instance view) and picks **Run action → Drain service**. Or they press **Run: Drain service** in the chat notification, log in to Grafana, and confirm. The action runs against the instance that fired; Tessellate's single *Drain service* action calls whichever in-cluster service is alerting because its URL is built from the alert's labels.

**Why this priority**: Covers the "one click" half of G1 and is the entry point for approval-gated actions, but relies on User Story 1's library.

**Independent Test**: Attach an action in Manual mode, verify a folder Editor can run it from the instance's **Run action** menu and from the notification button after login, and verify a Viewer cannot.

**Acceptance Scenarios**:

1. **Given** an action attached in Manual mode and a user allowed to respond to alerts in the rule's folder, **When** they choose it from the **Run action** menu, **Then** a run is created with trigger *manual* and the user as requester.
2. **Given** a **Run: <action>** button in a notification, **When** a person presses it, **Then** they are taken to Grafana, must log in with a normal Grafana login, and must confirm before the run is created.
3. **Given** a Viewer (who can see the instance but not respond to it), **When** they view the instance, **Then** they can see attached actions and past runs but cannot start a run, and a direct request to start one is refused.
4. **Given** a URL template using `{{ .Labels.service }}` and `{{ .Labels.namespace }}`, **When** the action runs for an instance with `service=matchmaker, namespace=games`, **Then** the request goes to the matchmaker service in the games namespace.

---

### User Story 4 - Production change behind multi-person approval (Priority: P2)

Corvid Bank's *Roll back payments-api* action is marked **Requires approval** with a quorum of **2** and is attached in Manual mode to the *Payments 5xx rate* rule. Priya requests a run from the Slack button; the run is created as *Pending approval* and the two SRE leads are notified with **Approve** / **Reject**. When the second lead approves, the rollback runs, and both leads see the deploy service's answer on the run page.

**Why this priority**: Required for regulated design partners (G3) and makes the feature safe for risky jobs; depends on User Stories 1 and 3.

**Independent Test**: Create an approval-required action with quorum 2, request a run as user A, verify A cannot approve, approve as B (run stays pending), approve as C (run executes once), and verify all approvals are on the run record.

**Acceptance Scenarios**:

1. **Given** an action marked Requires approval, **When** a run is requested (automatically or manually), **Then** the run is created as *Pending approval* and nothing is sent.
2. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused and not counted.
3. **Given** a pending run with quorum 2, **When** one eligible approver approves, **Then** the run stays pending and shows one of two approvals.
4. **Given** an approver who already approved, **When** they press **Approve** again (in the same place, or in chat and then in Grafana), **Then** no error is shown, the message "Already approved by you" appears, and the approval count does not change.
5. **Given** two different approvers press **Approve** at the same moment on a quorum-2 run with one existing approval (or the same approver presses it twice at once), **When** both requests are processed, **Then** the action executes exactly once and each person is counted at most once.
6. **Given** the quorum is reached, **When** the final approval is recorded, **Then** the run executes and the approver sees the result on the page they are on.
7. **Given** an eligible approver presses **Reject**, **When** the rejection is recorded, **Then** the run moves to *Rejected* and never executes.
8. **Given** a pending run, **When** 2 hours pass without reaching quorum, **Then** the run moves to *Expired* and can no longer be approved.
9. **Given** an action whose definition is edited while a run is pending, **When** the run is approved, **Then** what executes is exactly the request the approvers were shown, not the edited definition.

---

### User Story 5 - See and debug exactly what ran (Priority: P2)

A run fails with `400 Bad Request`. The author opens the run, sees the request Grafana sent (method, final URL, headers, body) next to the response, notices `target_host` was empty because the rule's label is `hostname`, and fixes the template. **Copy as curl** lets them reproduce the request from a terminal. Viewers from support (Marlow Health) follow the same runs during the incident.

**Why this priority**: Fulfils G4 and G5 and removes the "how do I see what our webhook sent" class of support tickets; useful once actions run.

**Independent Test**: Execute a run that fails, open it as an Editor and as a Viewer with read access to the rule, verify the request and response are shown with secure values masked, and verify **Copy as curl** reproduces the request with the secure value replaced by a placeholder.

**Acceptance Scenarios**:

1. **Given** any run, **When** a user who can read the rule opens it, **Then** they see action, rule, alert instance, trigger, requester, approvals, state, the request as sent, response status, response headers, the first 4 KiB of the response body, duration and error.
2. **Given** a run of an action with secure headers, **When** anyone views the run, its curl export, or any listing, **Then** the secure values are replaced with a mask and never shown.
3. **Given** runs exist, **When** a user opens the alert instance timeline, the rule's **Runs** tab, or **Alerting → Response actions → Runs**, **Then** they see only runs for rules they can read, filterable by rule, action and state.
4. **Given** a user who cannot read a rule, **When** they request its runs directly, **Then** the request is refused.
5. **Given** a run older than the configured retention (30 days by default), **When** retention cleanup runs, **Then** the run and its approvals are removed.

---

### User Story 6 - Grafana actions that act inside Grafana (Priority: P3)

An action author creates a **Grafana** action — *Create silence*, *Add annotation*, *Pause rule*, or a *Grafana API request* (method, path, body template) — for example to flip a feature-flag dashboard variable when an alert fires. The action keeps working after its author changes team or leaves the company, because it does not run with the author's personal credentials.

**Why this priority**: Valuable but lower urgency than external automation; also the area with the greatest privilege risk, so it ships with tight limits.

**Independent Test**: Create an *Add annotation* action, attach it in Automatic mode, delete the author's account, fire the rule, and verify the annotation is created by the org's dedicated alerting-actions identity, and that the same identity is refused for operations it was not granted.

**Acceptance Scenarios**:

1. **Given** a Grafana action of a built-in operation, **When** it runs, **Then** it performs the operation as the org's dedicated **Alerting actions** identity and the result is recorded on the run.
2. **Given** the action's author has been removed from the org, **When** the action runs, **Then** it still succeeds.
3. **Given** the Alerting actions identity has not been granted a permission, **When** a *Grafana API request* action needs it, **Then** the run fails with a clear permission error and nothing changes.
4. **Given** an Editor without org-admin rights, **When** they try to create or edit a *Grafana API request* action, **Then** they are refused.
5. **Given** any *Grafana API request* action, **When** it targets user, team-membership, role, permission, service-account, token, authentication or org-administration operations, **Then** the request is refused regardless of granted permissions.

---

### User Story 7 - Instance operator and org admin control (Priority: P3)

The instance operator enables or disables the feature, sets run-history retention, the per-org execution cap, and which network destinations actions may reach. An org admin can turn response links off for their org and decide what the Alerting actions identity may do.

**Why this priority**: Required for safe rollout and for self-managed customers, but not user-facing value by itself.

**Independent Test**: Change each setting and verify the corresponding behaviour (feature hidden, records pruned, executions capped, blocked destination refused, links refused).

**Acceptance Scenarios**:

1. **Given** the feature toggle is off, **When** a user browses Alerting, **Then** no Response actions pages, rule-editor step, notification buttons or API are available, and existing rule attachments are preserved but inert.
2. **Given** a per-org cap of 60 executions per minute, **When** an org exceeds it, **Then** additional runs are recorded as failed with a "rate limited" error instead of being sent.
3. **Given** an outbound destination policy that blocks a network range, **When** an action (including **Test** and any redirect it follows) would reach that range, **Then** the request is not sent and the run records a "destination not allowed" error.

---

### Edge Cases

- **Label-controlled values in URLs, headers and bodies**: label and annotation values can come from data the rule author does not control. Values inserted into the URL are encoded so they cannot change the scheme, host or port unless the action deliberately templates the host; values inserted into headers cannot contain line breaks; a body declared as JSON receives JSON-escaped values so a value containing quotes cannot add or change fields.
- **Templated host with secure headers**: an action with any secure header must have a fixed scheme and host; only the path and query may be templated, so a secret can never be sent to a host chosen by alert data.
- **Changing an action's destination**: when the fixed host of an action with secure headers is changed, the secure values must be re-entered; otherwise saving is refused, so a stored secret cannot be redirected to a new destination by another Editor.
- **Redirects**: redirects are followed (job-launch endpoints answer with one), each hop is checked against the destination policy, at most 5 hops are followed, and secure headers are dropped when a redirect leaves the original host.
- **Retries on non-idempotent jobs**: by default an automatic run is retried (up to twice, with backoff) only when the request was never delivered (connection, DNS or TLS failure) or the target answered 503; retrying on other 5xx responses or timeouts is an opt-in per action, so a job that actually started is not launched twice.
- **Template render failure** (missing label, invalid template, rendered URL invalid): the run fails before sending, with the render error recorded.
- **Response larger than 4 KiB**: the body is truncated to 4 KiB and marked as truncated.
- **Timeouts**: requests exceeding the action timeout (default 10 s, maximum 60 s) fail with a timeout error.
- **Action deleted while attached**: deletion is refused while the action is attached to any rule, listing the rules (or the author is shown the attachments and must detach first); historical runs keep the action name.
- **Rule deleted**: its response links stop working; its runs remain until retention expires.
- **Alert instance no longer exists when a link is confirmed**: an *instance*-scope silence still uses the label set the link was signed with; an acknowledgement for a vanished instance is still recorded.
- **Link replay**: confirming the same Silence link twice within its validity does not create a second identical active silence; the confirmation page reports the existing one.
- **Expired link**: refused with a message pointing to Grafana.
- **Automatic run of an approval-required action whose instance resolves before approval**: the run stays pending until approved, rejected or expired; approvers see that the alert has resolved.
- **Requester for automatic runs**: there is no human requester; any eligible approver may approve.
- **Approver who cannot read the rule**: may not view or approve the run.
- **Org cap reached during an incident**: excess runs are recorded as rate-limited, never silently dropped.
- **Feature disabled after attachments exist**: attachments are preserved; nothing runs and no buttons are rendered.
- **Data-source-managed rules**: the Response actions step and buttons are not offered.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have an action library. Every action MUST have a name, a description, a type (*HTTP request* or *Grafana*), a list of inputs (each with name, type, optional default and required flag), and type-specific settings.
- **FR-002**: HTTP request actions MUST have a method, a URL, headers, a body, accepted status codes (default: any 2xx) and a timeout (default 10 s, maximum 60 s). Any header MUST be markable as secure.
- **FR-003**: The URL, header values and body MUST be templates in the notification template language, with access to the alert instance's labels, annotations and values, the rule's UID and title, the attachment's inputs, and the Grafana external URL.
- **FR-004**: Template output MUST be context-safe: values inserted into a URL MUST be encoded so that they cannot alter the scheme, host or port except where the host itself is a template placeholder; rendered header values MUST NOT contain line breaks; when the body is declared as JSON, inserted values MUST be JSON-escaped.
- **FR-005**: An HTTP action that has any secure header MUST have a non-templated scheme and host. Changing that scheme or host MUST require the secure values to be re-entered.
- **FR-006**: Secure header values MUST be encrypted at rest in the same way contact-point secure settings are, and MUST NOT be returned by any read of the action; reads MUST indicate only that the header is secure.
- **FR-007**: Grafana actions MUST offer the built-in operations *Create silence*, *Add annotation* and *Pause rule*, and a *Grafana API request* operation (method, path and body template).
- **FR-008**: The **Test** function MUST render the action against a sample alert instance or a real instance chosen by the author from rules the author can read, send it through the same execution path as real runs, and show the response status, headers and body. Testing a Grafana action MUST first show the rendered operation and only perform it after explicit confirmation. Test runs MUST be recorded with trigger *test* and visible only to users with action write permission.

#### Attaching actions to rules

- **FR-009**: The rule editor for Grafana-managed rules MUST offer a **Response actions** step where a rule author picks any action from the org library, fills in its inputs, and chooses **Automatic** (runs when an instance starts firing) or **Manual** (runs when someone asks). Either mode MUST be able to additionally run on resolve; run on resolve MUST be off by default.
- **FR-010**: Rule attachments MUST be manageable through every existing way rules are managed (UI, rule APIs, file provisioning, and the Terraform provider), and MUST round-trip unchanged through export and import.
- **FR-011**: An automatic action MUST run exactly once per alert instance per firing episode (and once per resolution when run on resolve is enabled), regardless of evaluation count or the number of replicas evaluating the rule, and without requiring any new infrastructure component or coordination service.
- **FR-012**: A manual action MUST be runnable from the alert instance's **Run action** menu (alert list and instance view) and from notification buttons. Starting a manual run MUST require the folder-scoped permission to respond to that rule's alerts (the same permission needed to create silences for them; Editors by default); permission to read the instance alone MUST NOT be sufficient.

#### Execution

- **FR-013**: HTTP actions MUST be sent with the same outbound HTTP behaviour (proxy, TLS, timeout handling) as the webhook contact point, following up to 5 redirects.
- **FR-014**: Every outbound request, including tests and every redirect hop, MUST be checked against an operator-configurable destination policy. By default, loopback, link-local (including cloud metadata addresses) and unspecified addresses MUST be blocked; private network ranges MUST be allowed by default to support in-cluster and on-premises automation. Secure headers MUST be dropped when a redirect leaves the original host.
- **FR-015**: A response MUST be considered successful only if its status is in the action's accepted codes.
- **FR-016**: Automatic runs MUST be retried up to twice with backoff when the request was not delivered or the target answered 503. Retrying on other 5xx responses or timeouts MUST be an explicit per-action opt-in.
- **FR-017**: Each org MUST be limited to a configurable number of executions per minute (default 60); runs beyond the limit MUST be recorded as failed with a rate-limit error.

#### Grafana actions identity

- **FR-018**: Grafana actions MUST run as a dedicated per-org **Alerting actions** service identity, created on first use, independent of any user's account or credentials.
- **FR-019**: The Alerting actions identity MUST be created with only the permissions the built-in operations need (create silences, create annotations, pause alert rules). Any further permission MUST be granted explicitly by an org admin, and the identity MUST NOT be grantable, or use, permissions to manage users, teams' membership, roles, permissions, service accounts, tokens, authentication settings or org administration.
- **FR-020**: Creating or editing a *Grafana API request* action MUST require org-admin rights. *Grafana API request* calls MUST be refused for the restricted operation categories in FR-019 even if a matching permission exists.

#### Approvals

- **FR-021**: An action author MUST be able to mark an action **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action — automatic, manual or from a link — MUST start in *Pending approval* and send nothing until approved.
- **FR-022**: When a run is created as *Pending approval*, the fully rendered request (or Grafana operation) MUST be captured, shown to approvers (with secure values masked), and be exactly what executes on approval; later edits to the action MUST NOT affect pending runs.
- **FR-023**: An approval MUST count only if the approver holds `alert.actions:approve`, can read the rule, is not the run's requester, and has not already approved that run. Each person MUST be counted at most once per run, even under concurrent requests.
- **FR-024**: When the number of counted approvals reaches the quorum, the run MUST execute exactly once — even if several approvals arrive simultaneously on different replicas — and the final approver MUST see the result on the page they are on.
- **FR-025**: A single rejection by an eligible approver MUST move the run to *Rejected*. A run that has not reached quorum within 2 hours MUST move to *Expired*. Rejected and expired runs MUST never execute.
- **FR-026**: Repeating an approval MUST NOT produce an error; it MUST show "Already approved by you". Approving or rejecting a run that is no longer pending MUST show the run's current state rather than an error.
- **FR-027**: Eligible approvers MUST be notified of new pending runs through the rule's notification channels with **Approve** and **Reject** buttons, which open Grafana and require a normal Grafana login.

#### Response buttons and links

- **FR-028**: Slack (bot-token and incoming-webhook), Microsoft Teams and email notifications for a rule with response actions MUST include **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h** and one **Run: <action>** per manual action. Webhook payloads MUST include the same links in a `responseLinks` object (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action>`). Existing contact points MUST NOT require any setup change.
- **FR-029**: Every response link MUST be signed over all of its contents — org, rule, alert instance, operation, every parameter (duration, scope, matchers, comment) and an expiry time — so that no part can be altered without invalidating it.
- **FR-030**: Response links MUST expire after a configurable validity period (default 7 days), and MUST stop working immediately when the rule is deleted, the org turns response links off, or the instance's link-signing key is rotated.
- **FR-031**: Opening a link MUST only show a confirmation page; no state change may happen without an explicit confirmation by a person.
- **FR-032**: **Acknowledge** and **Silence** links MUST work without a Grafana login. **Run** and **Approve** links MUST open Grafana and require a normal Grafana login and the permissions those operations need.
- **FR-033**: Notification template authors MUST be able to add response buttons with `responseLink`, passing an operation and its parameters (`duration`, `scope`, `matchers`, `comment`); each link produced is signed for exactly those parameters. The template preview MUST render links against sample data.
- **FR-034**: A silence created from a link MUST have scope `instance` (default; matchers equal to the signed instance labels), `rule` (matches the rule's alerts only), or `labels` (the signed matcher list). Duration MUST default to 1h and MUST NOT exceed a configurable maximum for unauthenticated link silences (default 24h).
- **FR-035**: Silences and acknowledgements created from links MUST be attributed as coming from a response link, record any name the person optionally enters on the confirmation page as unverified, and record the logged-in user's identity when the person is logged in.
- **FR-036**: Link confirmations MUST be rate limited per org and per client to prevent abuse of the unauthenticated endpoint.
- **FR-037**: Org admins MUST be able to turn response buttons off for their org; already delivered links MUST then be refused.

#### Run history

- **FR-038**: Every run MUST have a record of: action, rule, alert instance, trigger (*automatic*, *manual*, *link*, *test*), requester, approvals and rejections (who, when, from where), state, the request as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and error.
- **FR-039**: Secure header values MUST be masked in stored run records, run views, listings, exports and logs. Response headers that carry credentials (such as cookies and authorization headers) MUST also be masked.
- **FR-040**: Runs MUST appear on the alert instance timeline, on the rule's **Runs** tab and on **Alerting → Response actions → Runs**, and MUST be visible to anyone who can read the rule (Viewers included) and to no one else.
- **FR-041**: **Copy as curl** MUST reproduce the request as sent, with secure values replaced by clearly marked placeholders.
- **FR-042**: Run records MUST be kept for a configurable period (default 30 days) and then removed with their approvals.

#### Permissions, configuration and observability

- **FR-043**: Permissions MUST be: `alert.actions:read` (Viewer, Editor, Admin) to see the library and action settings without secure values; `alert.actions:write` (Editor, Admin) to create, edit, test and delete actions; `alert.actions:approve` (Admin by default, grantable to users and teams) to approve or reject. Fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer` and `fixed:alerting.actions:approver` MUST carry these.
- **FR-044**: The feature MUST be controlled by the `alertingResponseActions` feature toggle (off by default for public preview) and by instance settings for: enabled, run-history retention (default 720h), per-org executions per minute (default 60), link validity (default 7 days), maximum link-silence duration (default 24h), and the outbound destination policy.
- **FR-045**: The system MUST expose counts of runs by type, trigger and state, run durations by type, approvals by decision, and response-link uses by operation, and MUST write one informational log line per run (org, rule, action, run, trigger, state, duration — never secure values or bodies).
- **FR-046**: Creating, editing and deleting actions, changing the Alerting actions identity's permissions, approvals and rejections, and link-based silences MUST be recorded so that org admins can audit who changed what.

### Key Entities

- **Action**: an org-scoped, reusable definition of a response — name, description, type, inputs, type-specific settings (HTTP: method, URL, headers, body, accepted codes, timeout, retry policy; Grafana: operation and its parameters), secure header values (encrypted, write-only), approval requirement and quorum, created/updated by and when.
- **Attachment**: the link between an alert rule and an action — mode (automatic/manual), run on resolve, input values. Part of the rule definition.
- **Run**: one execution or attempted execution of an action for an alert instance — trigger, requester, state (*pending approval*, *approved*, *running*, *succeeded*, *failed*, *rejected*, *expired*), captured request, response summary, timings, error, and a deduplication identity derived from org, rule, action, instance and firing episode.
- **Approval**: one person's approve/reject decision on a run, with source (Grafana UI, Slack, Teams) and time; unique per person per run.
- **Acknowledgement**: a record that an alert instance was acknowledged, with actor (user or unverified name/"response link") and time.
- **Response link**: a signed, expiring reference to an alert instance plus an operation and its parameters, rendered into notifications.
- **Alerting actions identity**: the per-org service identity Grafana actions run as, with minimal, admin-controlled permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In HA tests with 3 replicas and 1,000 firing episodes, every automatic action runs exactly once per episode (0 duplicates, 0 misses).
- **SC-002**: A chat-only responder can silence an alert from a notification in under 30 seconds and two taps/clicks after opening the link, without a Grafana account.
- **SC-003**: Median time from an alert starting to fire to its automatic action being sent is under 5 seconds after the evaluation that detects the transition.
- **SC-004**: An action author can create, test and attach a new HTTP action in under 10 minutes on first use.
- **SC-005**: In tests, 100% of tampered, expired or revoked response links and 100% of self-approvals and duplicate approvals are refused or not counted, and no approval-required action ever executes below quorum.
- **SC-006**: Secure header values never appear in any action read, run view, curl export, log line or listing (verified by automated tests over all output surfaces).
- **SC-007**: Support tickets about duplicate job launches, passing alert labels to automation tools, or seeing what a webhook sent drop by 50% within two quarters of GA.
- **SC-008**: At least 3 of the 4 design partners use response actions in production by the preview sign-off and rate the run record sufficient for their change-management or incident review.
- **SC-009**: At least 25% of orgs with webhook contact points pointed at automation tools adopt response actions within two quarters of GA.

## Assumptions

### Decisions on open questions in the PRD

- **Preset gallery** (open question 1): not part of public preview; recipes ship as documentation, a gallery is considered for GA.
- **Teams `Action.Execute`** (open question 2): out of scope; Teams uses link (open-URL) buttons like Slack.
- **Run on resolve default** (open question 3): off for all modes, including *Pause rule*, so nothing runs that the author did not explicitly ask for.
- **Last run status location** (open question 4): shown on the rule's detail page and Runs tab only, not in the rule list, for preview.

### Deliberate deviations from the PRD (security), recorded for reviewer sign-off

- **Link signatures cover all parameters and expire** (PRD §6.5 signs only org/rule/instance/operation and keeps links valid as long as the rule exists). Signing only the alert reference would let anyone holding one unauthenticated link change `scope`, `matchers` and `duration` to silence any alert in the org indefinitely. Template links are still possible because the notifier signs each `responseLink` with its parameters at render time. Default validity is 7 days to keep the "scroll back to last week's thread" use case; it is configurable.
- **Link silences are capped** at 24h by default, since they are created without authentication.
- **Grafana actions do not run with the Admin role** (PRD §6.4). An Admin-role identity would let any Editor (who holds `alert.actions:write`) or any rule author attaching an action perform admin operations — including creating admin tokens — which is a privilege escalation. Instead the identity gets minimal permissions for built-in operations, org admins grant more explicitly, identity-administration operations are always blocked, and *Grafana API request* actions require org-admin rights to author. This still meets the PRD's goal that actions survive their author leaving.
- **Running a manual action requires respond (silence-create-level) permission, not `alert.instances:read`** (PRD §8). Read permission is held by Viewers, which contradicts G5 ("running … is for Editors and approvers").
- **Secure values are masked in run records and curl exports** (PRD §5 FR-17 records headers "exactly as sent" and makes runs readable by Viewers). Storing them verbatim would expose every secure header to every Viewer of the rule, defeating FR-4.
- **Secure headers require a fixed destination host**, and changing the host requires re-entering secrets, so secrets cannot be redirected by alert label data or by another Editor editing the URL.
- **Outbound destination policy** blocks loopback and link-local/metadata addresses by default (Test returns full responses to Editors, so unrestricted destinations would expose internal endpoints); private ranges remain allowed for the in-cluster and on-premises use cases.
- **Exactly-once guarantees are enforced by storage-level uniqueness** (deduplication identity, one approval per person per run, a single pending→approved transition), not by check-then-insert, because concurrent replicas or double clicks would otherwise create duplicate runs or count one person twice.
- **Approvers approve a frozen request**, so editing an action after a run is requested cannot change what a quorum approved.
- **Approvers must be able to read the rule**, consistent with run history following rule read access.
- **A single rejection rejects the run** (PRD does not specify how rejections count).
- **Retries default to undelivered requests and 503 only**; PRD retries all 5xx, which risks launching a non-idempotent job twice — the exact problem the feature replaces. Retrying all 5xx is an opt-in.
- **Chat identity is not verified**: link buttons carry no information about who pressed them, so "Silenced by @jonas" is shown as an optional, unverified name entered on the confirmation page (or "via response link"); thread updates in Slack are best-effort and only possible for bot-token contact points.

### Other assumptions

- Grafana-managed rules only; data-source-managed rules, shell/script actions, escalation/paging and AI-suggested actions are out of scope.
- Existing building blocks are reused: rule state transitions, notification delivery and templating, the webhook contact point's outbound HTTP behaviour, the instance signing key and the secrets encryption used for contact points.
- Deleting an action that is attached to rules is refused until it is detached.
- Approval notifications go to the rule's existing notification routing; no separate approver channel configuration is added in this release.
- Firing episode is identified by the instance's current "active since" time; a resolve followed by a new fire starts a new episode.
- Feature toggle is off by default in public preview (13.3) and planned on by default at GA (13.5); Terraform support ships with the 13.3 provider release.
