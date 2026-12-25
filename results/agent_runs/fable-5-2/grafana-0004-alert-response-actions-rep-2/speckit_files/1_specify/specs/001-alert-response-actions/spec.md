# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD *Alert Response Actions ('Fix it from the alert')* (rev 5, 2026-12-07, epic ALERT-4127): teams define the actions that fix their alerts once, attach them to Grafana-managed alert rules, and run them automatically or with one click — from Grafana, Slack, Teams or email — with an optional approval step and a full record of what ran."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define an action and run it automatically when an alert fires (Priority: P1)

An action author on a platform team creates an action in the organisation's action library — for example an HTTP request that launches a job in the team's automation tool — using values from the alert (labels, annotations) to fill in the request. They test it, and a rule author attaches it to an alert rule in **Automatic** mode. The next time the rule fires for a given alert instance, the action runs once for that instance and the result is recorded.

**Why this priority**: This is the core value of the feature (goal G1) and the replacement for the webhook workaround that causes double-fired jobs and most related support tickets. Everything else builds on the library, the attachment and the executor.

**Independent Test**: Create an HTTP action, attach it to a rule in Automatic mode, make the rule fire for one instance on a multi-replica installation, and confirm the target system received exactly one request carrying the instance's values and that one run record exists.

**Acceptance Scenarios**:

1. **Given** an Editor with permission to manage actions, **When** they create an HTTP request action with a method, URL, headers (one marked secure), a body template and declared inputs, **Then** the action appears in the organisation's library and the secure header value is never shown again to anyone, including its author.
2. **Given** a saved action, **When** the author presses **Test** and picks a sample or a real alert instance they are allowed to see, **Then** the rendered request is sent and the response status, headers and body are shown, with secure values masked.
3. **Given** a rule with the action attached in Automatic mode, **When** an alert instance moves from not-firing to firing, **Then** the action runs exactly once for that instance and firing episode, no matter how many times the rule is evaluated while firing or how many server replicas evaluate it.
4. **Given** the same instance resolves and later fires again, **When** the new firing episode starts, **Then** the action runs once more for the new episode.
5. **Given** an attachment with "also run on resolve" enabled, **When** the instance returns to normal, **Then** the action runs once for that resolution.
6. **Given** an automatic run that fails with a network error or a server-side error from the target, **When** the failure occurs, **Then** it is retried up to two more times with increasing delay, and the final outcome is recorded.
7. **Given** an action whose URL is built from alert labels, **When** the rendered destination falls outside the destinations the action author allowed, or outside what the instance operator permits, **Then** nothing is sent and the run is recorded as failed with a clear reason.

---

### User Story 2 - See exactly what ran and debug it (Priority: P1)

Anyone on the rotation who can read the alert rule — Viewers included — can see each run of an action for that rule: what triggered it, who asked, who approved, what was sent and what came back. An action author debugging a failed run sees the request next to the response and can copy it as a command-line request to reproduce it.

**Why this priority**: Without the record, automatic actions are a black box, which is the second largest complaint about today's webhook workaround (goal G4). It is also the control that makes automatic changes acceptable to change-management teams.

**Independent Test**: Trigger a run that fails with a client error, open it from the alert instance timeline, the rule's Runs tab and the organisation-wide Runs page, and confirm the request, response and error are shown, secrets are masked, and the copied command reproduces the request apart from the masked secrets.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a user who can read the rule opens it, **Then** they see the action, rule, alert instance, trigger, requester, approvals, the request (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and any error.
2. **Given** a run of an action with a secure header, **When** any user views the run or uses **Copy as curl**, **Then** the secure value is replaced by a placeholder everywhere, including where the target echoed it back in its response.
3. **Given** a user who cannot read a rule, **When** they list runs or open a run of that rule by its identifier, **Then** the run is not shown and its existence is not revealed.
4. **Given** run records older than the retention period (30 days by default), **When** retention is applied, **Then** those records are removed.
5. **Given** a Viewer, **When** they open the library, a rule's runs or a run, **Then** they can read everything described above but are offered no way to run, approve, create, edit, test or delete.

---

### User Story 3 - Run an action on demand (Priority: P2)

A responder looking at a firing alert opens the instance's **Run action** menu, picks one of the manual actions the rule author attached, confirms, and sees the result. The same run can be started from a **Run: <action>** button in the notification, which opens Grafana and continues after a normal login.

**Why this priority**: Manual runs put a human in the loop for actions a team does not want to automate. They depend on the library and run record from P1.

**Independent Test**: Attach an action in Manual mode, fire the rule, run the action from the instance's menu as an Editor and confirm one run with trigger "manual" and the Editor as requester; repeat as a Viewer and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a firing instance of a rule with a manual action attached, **When** a user with permission to run actions for that rule's folder chooses it from **Run action** and confirms, **Then** the action runs with the inputs the rule author configured and a run record names that user as requester.
2. **Given** a Viewer who can see the instance, **When** they look at it, **Then** no **Run action** control is offered, and a direct request to run is refused.
3. **Given** a request to run an action that is not attached to the named rule, or for an instance that does not belong to that rule, **When** it is submitted, **Then** it is refused and nothing is sent.
4. **Given** a **Run: <action>** button in a notification, **When** a person presses it, **Then** Grafana opens, requires a normal login, shows what will run and for which alert, and starts the run only after the logged-in user confirms and passes the same permission checks as in Grafana.

---

### User Story 4 - Acknowledge or silence from chat or email (Priority: P2)

Notifications sent to Slack, Microsoft Teams and email for rules that use Response Actions carry **Acknowledge** and **Silence 1h / 4h / 24h** buttons. A chat-only responder with no Grafana account presses **Silence 4h**, a small confirmation page opens, they confirm, and the silence exists. Notification template authors can add their own response buttons with different silence scopes and durations.

**Why this priority**: "Silence from Slack" is the top request from design partners (goal G2). It is independent of the action library, but it introduces a response path that works without a login and therefore needs its own tightly bounded rules.

**Independent Test**: Fire a rule, press **Silence 4h** in the resulting message from a browser with no Grafana session, confirm, and verify a four-hour silence matching only that alert instance exists and the acknowledgement or silence appears on the instance timeline. Then alter any part of the link and verify it is refused.

**Acceptance Scenarios**:

1. **Given** a notification with response buttons, **When** a chat application or mail scanner merely fetches a link, **Then** nothing changes; a change is made only when a person presses **Confirm** on the page.
2. **Given** a valid **Silence 4h** link, **When** a person without a Grafana session confirms it, **Then** a silence of four hours is created that matches only the alert instance the link was issued for, and the confirmation page says so.
3. **Given** a valid link, **When** anyone changes the organisation, rule, instance, operation, duration, scope, matchers or comment in it, **Then** it is refused and no change is made.
4. **Given** a link past its validity period, or for a rule that no longer exists, or in an organisation whose admin turned response links off, **When** it is opened or confirmed, **Then** it is refused with a plain explanation and, where possible, an offer to continue in Grafana after logging in.
5. **Given** a valid **Acknowledge** link, **When** a person confirms it, **Then** the acknowledgement is recorded on the instance timeline with the name the person gave, clearly marked as not verified unless they were logged in.
6. **Given** a template author who writes a custom response button with a silence scope of `labels`, a matcher list and a duration, **When** the notification is rendered, **Then** the resulting link performs exactly that silence and no other.
7. **Given** a webhook contact point, **When** a notification for such a rule is sent, **Then** the payload contains the same response links as named entries.

---

### User Story 5 - Require approval before an action runs (Priority: P2)

An action author marks a risky action **Requires approval** with a quorum of 1, 2 or 3. Every run of it — automatic or manual — waits as *Pending approval*. Approvers are told, review what will be sent, and approve or reject from Grafana (reaching it directly or through an **Approve** / **Reject** button in chat, after login). When enough different approvers, none of them the requester, have approved, the action runs once.

**Why this priority**: This is what makes the feature usable for production changes in regulated customers (goal G3). It depends on manual and automatic runs.

**Independent Test**: Create an action with quorum 2, request a run as user A, try to approve as A (refused), approve as B twice (counted once, second press says "Already approved by you"), approve as C, and confirm the action ran exactly once after C's approval and that what was sent equals what B and C were shown.

**Acceptance Scenarios**:

1. **Given** an action that requires approval, **When** a run is requested by a person or triggered automatically, **Then** the run is *Pending approval* and nothing is sent to the target.
2. **Given** a pending run, **When** its requester presses **Approve**, **Then** the approval is refused and does not count.
3. **Given** a pending run with quorum 2, **When** the same approver approves twice (in any combination of chat button and Grafana), **Then** only one approval counts and the second press shows "Already approved by you" without an error.
4. **Given** a pending run one approval short of quorum, **When** two approvers approve at the same moment on different replicas, **Then** each is counted once and the action executes exactly once.
5. **Given** a pending run, **When** an approver rejects it, **Then** the run becomes *Rejected* and can never execute.
6. **Given** a pending run older than two hours, **When** anyone tries to approve it, **Then** it is *Expired*, the approver is told, and nothing runs.
7. **Given** an action that is edited while one of its runs is pending, **When** the run reaches quorum, **Then** what executes is what the approvers were shown, never the edited definition.
8. **Given** an action that requires approval, **When** an action author presses **Test**, **Then** the rendered request is previewed but nothing is sent.
9. **Given** an action that requires approval, **When** someone without approval permission tries to remove the approval requirement or lower the quorum, **Then** the change is refused.

---

### User Story 6 - Perform Grafana operations as an action (Priority: P3)

An action author creates a **Grafana** action that performs an operation inside Grafana when an alert fires: create a silence, add an annotation, pause the rule, or — for organisation admins — a general Grafana API request. These actions keep working when their author changes team or leaves.

**Why this priority**: Valuable, but teams get most of the benefit from HTTP actions and chat responses first. The general API request needs the most care and can ship last.

**Independent Test**: Create a *Pause rule* action as an Editor, attach it, fire the rule, and confirm the rule is paused and the run is recorded; deactivate the author's account and confirm the action still runs. Then, as an Editor, try to create a *Grafana API request* action and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a built-in Grafana action attached to a rule, **When** it runs, **Then** it acts only on the alert rule or instance that triggered it (silence for that instance or rule, annotation for that rule, pause of that rule).
2. **Given** an action whose author no longer has an account or folder access, **When** the action runs, **Then** it still succeeds.
3. **Given** a user who is not an organisation admin, **When** they try to create, edit or test a *Grafana API request* action, **Then** it is refused.
4. **Given** a *Grafana API request* action, **When** it runs, **Then** it can do only what an organisation admin has explicitly allowed the organisation's actions identity to do, and can never manage users, roles, permissions, service accounts, tokens or the action identity itself.

---

### User Story 7 - Control and observe the feature (Priority: P3)

An instance operator switches the feature on or off, sets how long run records are kept, limits how many actions an organisation may run per minute, and constrains which destinations actions may call. An organisation admin can turn response links off, or require login for them. Operators can observe run, approval and link-use counts.

**Why this priority**: Required for a safe preview and general availability, but it does not deliver end-user value on its own.

**Independent Test**: Turn the feature off and confirm no action runs, no button is rendered and every related page and endpoint refuses; turn it on with a low per-minute cap and confirm runs beyond the cap are not executed and are recorded as such.

**Acceptance Scenarios**:

1. **Given** the feature is switched off, **When** rules fire or old response links are used, **Then** no action runs, no response button is rendered, and links are refused.
2. **Given** an organisation at its per-minute run cap, **When** another run is triggered, **Then** it is not executed and is recorded with the reason.
3. **Given** an organisation admin turned response links off, **When** an existing link from an earlier message is confirmed, **Then** it is refused.

---

### Edge Cases

- **Alert-controlled destination**: label values often originate in monitored systems, so a party who can influence a label could steer an action whose URL uses that label, together with the action's credentials, to a host of their choosing. Rendered destinations are therefore checked against what the author allowed (FR-009 to FR-012) before anything is sent.
- **Redirects**: a target answers with a redirect to another host. Secure headers are not forwarded to a different host, and every hop is checked against the same destination rules.
- **Value injection**: a label or annotation contains quotes, line breaks, `/`, `?`, `@` or `#`. The value must not be able to change the structure of the URL, a header or the body.
- **Empty template value**: a referenced label does not exist on the instance (PRD §4.5). The run proceeds with an empty value unless the result is an invalid or disallowed destination; the run record makes the rendered request visible so the cause is obvious.
- **Changing the destination of an action that holds secrets**: someone edits the URL or allowed destinations of an action with secure headers. The secure values must be entered again; they are never carried over to a new destination.
- **Deleting an action that is attached to rules**: deletion is refused while attachments exist, and the user is told how many rules use it.
- **Rule referencing an unknown action** (provisioning, Terraform, import): saving the rule is refused with a clear message.
- **Rule deleted or instance gone while a run is pending approval**: the run can no longer execute and is closed with a reason.
- **Alert resolved while a run is pending approval**: approvers see the alert's current state before approving; the run remains approvable until it expires.
- **Approver cannot read the rule**: they cannot see or approve the run.
- **Automatic run of an approval-required action**: there is no human requester, so no approver is excluded as requester.
- **Simultaneous transitions on several replicas**, including a replica restarting mid-run: at most one run per instance, action and episode; a run left in progress by a stopped replica is eventually marked failed rather than left running forever.
- **Very large or slow responses**: only the first 4 KiB of the body is kept; the request is abandoned at the action's timeout (at most 60 s).
- **Response link reused**: confirming the same silence link again while its silence is still active does not create a duplicate silence.
- **Response link for an instance Grafana can no longer identify**: an `instance`-scoped silence is refused with an explanation rather than widened to a broader scope.
- **Response links leaving the organisation**: links in forwarded emails or webhook payloads work for whoever holds them, which is why their effect is limited to acknowledging and silencing, fixed at the time of signing, time-bounded and switchable per organisation.
- **Manual run on a non-firing instance**: allowed only for an instance that currently exists for that rule.
- **Data-source-managed rules**: no Response actions step, no buttons, no runs.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each organisation MUST have its own action library. An action has a name, a description, a type (HTTP request or Grafana), a list of inputs (name, type, default, required) and type-specific settings. Actions, runs and every reference between them MUST be confined to their organisation.
- **FR-002**: HTTP request actions MUST have a method, a URL, headers, a body, accepted status codes (default: any 2xx) and a timeout (default 10 s, maximum 60 s). Any header MAY be marked secure.
- **FR-003**: The URL, header values and body MUST be templates in the notification template language, with access to the alert instance's labels, annotations and values, the rule's identifier and title, the attachment's inputs, and Grafana's external URL. Secure values MUST NOT be available to templates.
- **FR-004**: Values inserted into a template from an alert or from inputs MUST be treated as data: they MUST NOT be able to alter the structure of the URL (scheme, host, port, or parts other than the one they were placed in), add or split headers, or break out of the body's format.
- **FR-005**: Secure header values MUST be protected at rest in the same way as contact-point secure settings, and MUST be write-only: they are never returned by any interface, export, provisioning read-back, test result, run record, error message, log or metric. A marker that the value is set is shown instead. Un-marking a header as secure MUST clear its value rather than reveal it.
- **FR-006**: When the URL or the allowed destinations (FR-009) of an action change, all its secure values MUST be re-entered before the action can be saved, tested or run.
- **FR-007**: Viewing the library requires read permission on actions; creating, editing, testing and deleting requires write permission on actions. Changing whether an action requires approval, or lowering its quorum, additionally requires approval permission.
- **FR-008**: **Test** MUST render the action against a sample alert instance or a real instance the author is allowed to see, send it through the same execution path and under the same destination rules as real runs, and show the response status, headers and body with secure values masked. For an action that requires approval, Test MUST only preview the rendered request and MUST NOT send it.

#### Destinations of HTTP actions

- **FR-009**: An action whose URL host, port or scheme can vary with template values MUST declare the destinations it may call (for example a host pattern and port). A rendered request outside those destinations MUST NOT be sent.
- **FR-010**: Instance operators MUST be able to restrict which destinations any action may call. By default, actions MUST NOT be able to reach the Grafana server's own loopback addresses, link-local addresses or cloud instance-metadata services. The restriction MUST be applied to the address actually connected to, not only to the name in the URL.
- **FR-011**: Redirects MUST be followed only up to a small fixed number, each hop MUST satisfy FR-009 and FR-010, and secure headers MUST NOT be sent to a host other than the one the request was originally addressed to.
- **FR-012**: A request refused under FR-009 to FR-011 MUST produce a failed run with a reason that names the rule that was violated without disclosing secure values.

#### Grafana actions

- **FR-013**: Grafana actions MUST offer the built-in operations *Create silence*, *Add annotation* and *Pause rule*, each acting only on the rule or alert instance that triggered the run.
- **FR-014**: Grafana actions MUST run under a dedicated per-organisation actions identity that does not depend on any person's account, so actions keep working when their author changes team or leaves. That identity MUST hold only the permissions the built-in operations need, and MUST NOT be usable for interactive login or for anything other than executing actions and link responses.
- **FR-015**: The *Grafana API request* operation (method, path and body template) MUST be creatable, editable and testable only by organisation admins. It MUST be limited to what an organisation admin has explicitly granted the actions identity beyond FR-014, and MUST never be able to manage users, teams, roles, permissions, service accounts, tokens, authentication settings or the actions identity itself. The path MUST stay within the organisation's own Grafana API and MUST NOT be redirectable elsewhere by template values.

#### Attaching actions to rules

- **FR-016**: The rule editor for Grafana-managed rules MUST have a **Response actions** step in which a rule author picks actions from the organisation's library, fills in their inputs and chooses a mode: **Automatic** (runs when an instance starts firing) or **Manual** (runs when someone asks). Either mode MAY additionally run on resolve; this is off by default.
- **FR-017**: Attachments MUST be part of the rule definition wherever rules are read or written (interactive editor, rule APIs, export, file provisioning and infrastructure-as-code tooling), and saving a rule that references an action missing from its organisation, or that omits a required input, MUST be refused.
- **FR-018**: An automatic action MUST run exactly once per alert instance per firing episode, regardless of the number of evaluations and of the number of replicas evaluating the rule, and without requiring any infrastructure beyond what a highly available Grafana deployment already needs. The same guarantee applies to on-resolve runs per resolution.
- **FR-019**: Automatic runs that fail with a network error or a server-side (5xx) response MUST be retried twice with increasing delay. Other failures, and manual or approved runs, MUST NOT be retried automatically.
- **FR-020**: An action that is attached to at least one rule MUST NOT be deletable.

#### Manual runs

- **FR-021**: A manual action MUST be runnable from the alert instance's **Run action** menu in the alert list and instance view, and from the notification's **Run** button after login.
- **FR-022**: Starting a manual run MUST require a permission to run actions that is evaluated against the rule's folder, is granted to Editors and Admins by default and is not granted to Viewers. Being able to see the instance is not sufficient.
- **FR-023**: A manual run MUST be accepted only if the action is attached in the named rule and the instance currently exists for that rule. It uses the inputs stored in the attachment; a person starting a run MAY supply values only for inputs the rule author explicitly left to be filled at run time, and those values are validated against the input's declared type.

#### Approvals

- **FR-024**: An action MAY be marked **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST wait in *Pending approval* and nothing is sent until quorum is reached.
- **FR-025**: An approval MUST count only if the approver is logged in, holds approval permission, can read the rule the run belongs to, is not the person who requested the run, and has not already approved that run. These conditions MUST hold under concurrent requests on any replica: one person can never contribute more than one approval to a run.
- **FR-026**: When the number of counted approvals reaches the quorum, the run MUST execute exactly once, even if several approvals arrive at the same time, and the approver whose approval completed the quorum sees the result.
- **FR-027**: Approving MUST be forgiving: a repeated approval by the same person never shows an error; it shows "Already approved by you" and changes nothing.
- **FR-028**: A single rejection by a person holding approval permission MUST end the run as *Rejected*. The requester MAY cancel their own pending run. A pending run MUST expire two hours after it was requested. Rejected, cancelled and expired runs can never execute.
- **FR-029**: A pending run MUST capture, at the time it is requested, the action definition and the rendered request. Approvers MUST be shown that request (secure values masked) and the alert's current state, and what executes MUST be exactly what was captured.
- **FR-030**: Approvers MUST be notified of a pending run with **Approve** and **Reject** buttons that open Grafana. Approving or rejecting always requires a normal Grafana login; no approval can be given from a link alone.

#### Response buttons and links

- **FR-031**: Slack (both contact-point flavours), Microsoft Teams and email notifications for a rule that has Response Actions MUST carry buttons for **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, and one **Run: <action>** per manual action attached to the rule. Webhook contact-point payloads MUST carry the same links as named entries. Existing contact points need no reconfiguration.
- **FR-032**: **Acknowledge** and **Silence** MUST work without a Grafana login. **Run** and **Approve / Reject** MUST only navigate into Grafana and require a normal login and the same permission checks as inside Grafana.
- **FR-033**: Every response link MUST be signed by Grafana when the notification is rendered, and the signature MUST cover everything that determines its effect: organisation, rule, alert instance, operation, and all parameters (duration, scope, matchers, comment) together with its expiry. A link whose content does not match its signature MUST be refused. Nobody but Grafana can produce a valid link, and a link holder cannot widen, lengthen or retarget it.
- **FR-034**: Opening a link MUST never change anything; the change happens only on explicit confirmation on a page served by Grafana. That page MUST show what will happen and MUST NOT reveal more about the alert than the rule's name and the operation's effect.
- **FR-035**: Response links MUST stop working when their validity period ends (operator-configurable, 7 days by default), when the rule no longer exists, when the feature is off, or when the organisation has turned response links off. A refused link MUST explain why and offer the equivalent step inside Grafana after login.
- **FR-036**: A silence created from a link MUST have one of three scopes: `instance` (default; matches exactly the alert instance's labels), `rule` (matches the rule), or `labels` (the matcher list fixed in the link when it was signed). Its duration is the signed duration, 1 hour if none was given, and MUST NOT exceed an operator-configurable maximum (24 hours by default). It MUST be marked as created from a response link, be visible and removable like any other silence, and never extend beyond the link's organisation.
- **FR-037**: Notification template authors MUST be able to place response links in their own templates with a `responseLink` function that takes the operation and its parameters (`duration`, `scope`, `matchers`, `comment`); the template preview MUST render such links against sample data without producing usable links.
- **FR-038**: **Acknowledge** MUST record an acknowledgement on the alert instance's timeline. It has no effect on evaluation or notification delivery.
- **FR-039**: Each use of a link MUST be recorded with the operation, the time, the logged-in user if there is one, otherwise a name the person may enter — always displayed as self-reported and unverified — and enough request context to investigate misuse. Where the contact point is able to post follow-ups, the outcome (for example "Silenced for 4h") SHOULD be posted to the originating conversation.
- **FR-040**: Confirmation without login MUST be rate-limited, and repeating a confirmation MUST NOT create duplicate silences or acknowledgements.
- **FR-041**: Organisation admins MUST be able to choose, under alerting settings, whether response links are on, on with login required for every operation, or off. When off, buttons are no longer rendered and existing links are refused.

#### Run history

- **FR-042**: Every run MUST have a run record: action, rule, alert instance, trigger (automatic, manual, link or test), requester, approvals and rejections with who and when, the request as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration, state and error.
- **FR-043**: In run records and in **Copy as curl**, secure values MUST be replaced by placeholders, including occurrences echoed in the response, and response headers that commonly carry credentials (such as cookies and authorisation headers) MUST be masked. An action author MAY switch off recording of the response body for an action.
- **FR-044**: Runs MUST appear on the alert instance timeline, on the rule's **Runs** tab and on an organisation-wide Runs page that can be filtered by rule, action and state.
- **FR-045**: A run MUST be visible only to users who can read the rule it belongs to; this applies equally to lists, direct access by identifier and the curl form. Test runs MUST be visible only to users with write permission on actions.
- **FR-046**: **Copy as curl** MUST reproduce the request as sent, except for masked secure values.
- **FR-047**: Run records MUST be kept for a configurable period, 30 days by default, and removed afterwards.

#### Permissions

- **FR-048**: The feature MUST introduce separately grantable permissions to read actions (Viewer, Editor, Admin by default), write actions (Editor, Admin), run actions (Editor, Admin; folder-scoped) and approve runs (Admin only by default; grantable to users and teams), available for custom role setups.
- **FR-049**: Viewers MUST be able to see actions (never secure values), runs and their results for rules they can read, and MUST NOT be able to run, approve, reject, create, edit, test or delete.
- **FR-050**: Every permission check MUST be enforced by the server on each request, independently of what the user interface shows.

#### Rollout, configuration and observability

- **FR-051**: The whole feature MUST sit behind the `alertingResponseActions` feature toggle, off by default for the public preview. When off, no part of the feature is reachable and existing rules behave exactly as before.
- **FR-052**: Instance operators MUST be able to enable or disable the feature, set run-record retention, set a per-organisation cap on action executions per minute (60 by default), and set the destination restrictions of FR-010, the link validity of FR-035 and the maximum silence duration of FR-036. Runs beyond the cap MUST NOT execute and MUST be recorded with the reason.
- **FR-053**: The system MUST expose counts of runs by type, trigger and state, run durations by type, approvals by decision and link uses by operation, using only labels with a small fixed set of values; MUST write one informational log line per run with organisation, rule, action, run, trigger, state and duration and without request or response content; and MUST report anonymous usage statistics (actions per type, attachments per mode, share of runs from links).
- **FR-054**: User documentation MUST cover the feature, including guidance on choosing allowed destinations, on who can use response links, and recipes for common automation tools.

### Key Entities *(include if feature involves data)*

- **Action**: A reusable definition in an organisation's library. Name, description, type, inputs, type-specific settings (for HTTP: method, URL template, headers, body template, accepted status codes, timeout, allowed destinations; for Grafana: operation and its parameters), whether approval is required and the quorum, whether the response body is recorded, who created and last changed it.
- **Secure value**: A write-only header value belonging to an action, protected at rest, bound to the action's destination.
- **Attachment**: The link between a rule and an action: mode (automatic or manual), whether it also runs on resolve, and input values. Part of the rule definition.
- **Run**: One execution, or one request to execute, of an action for an alert instance of a rule: trigger, requester, state (pending approval, approved, running, succeeded, failed, rejected, cancelled, expired), the captured request, the response, timing and error. Belongs to the rule's folder for access purposes. At most one automatic run exists per action, instance and episode.
- **Approval decision**: One person's approve or reject on a run, with where it came from and when. At most one per person per run.
- **Acknowledgement**: A record that someone acknowledged an alert instance: rule, instance, actor (user, or self-reported name marked unverified), time.
- **Response link**: A signed, time-bounded reference to one operation with fixed parameters on one alert instance. Not stored; its use is recorded.
- **Actions identity**: The per-organisation non-human identity under which Grafana actions and link-created silences are performed.
- **Organisation response settings**: Whether response links are on, login-only or off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An action author can create, test and attach a working HTTP action in under 10 minutes without consulting support.
- **SC-002**: In a three-replica deployment, 10,000 firing episodes with an automatic action produce exactly 10,000 executions at the target: zero duplicates and zero omissions.
- **SC-003**: Across 1,000 runs of an approval-required action exercised with concurrent, repeated and self-approvals, zero runs execute with fewer distinct, non-requester approvals than the quorum, and zero execute more than once.
- **SC-004**: A chat-only responder can silence a firing alert from a notification in under 30 seconds and at most two presses, without a Grafana account.
- **SC-005**: 100% of response links with any altered, added or removed parameter, or past their validity, are refused.
- **SC-006**: In a review of all read paths (interfaces, exports, run records, curl output, logs), secure values appear in zero places.
- **SC-007**: Across the test suite of role and folder combinations, zero cases exist in which a user runs, approves, edits or reads something their role does not permit, or in which any action lets its author do something in Grafana they could not otherwise do.
- **SC-008**: For 95% of failed runs, an action author can identify the cause from the run record alone.
- **SC-009**: Within two quarters of general availability, support tickets about automation webhooks (double-fired jobs, passing alert values, seeing what was sent) fall by at least 50% from the baseline of 612 per two quarters.
- **SC-010**: Within two quarters of general availability, at least 25% of organisations that currently point a webhook contact point at an automation tool have at least one attached action.
- **SC-011**: With the feature switched off, alert evaluation and notification behave identically to the previous release.

## Assumptions

### Decisions that depart from the PRD

The PRD is the source for this specification. In the places below it describes a mechanism that would defeat one of its own goals (G3 "safe for production changes", G5 "Viewers can follow along") or expose customers' credentials or Grafana itself. Nobody was available to consult, so the safer reading was specified; each should be confirmed with the PRD author and the Access Control reviewers before planning is finalised.

- **Running an action needs more than seeing the instance** (PRD §8 lists `alert.instances:read` for manual runs). Viewers hold that permission, which contradicts G5 and §10. A dedicated, folder-scoped run permission for Editors and Admins is specified instead (FR-022), and a run must refer to an action actually attached to the rule, with the rule author's inputs (FR-023).
- **The actions identity is not an organisation Admin** (PRD §6.4). With an Admin identity and Editor-authored *Grafana API request* actions, any Editor could perform any admin operation, including through **Test**. Built-in operations get a narrowly permitted identity; the general API request is admin-authored and admin-granted (FR-013 to FR-015). The PRD's goal — actions survive their author leaving — is kept.
- **Response-link signatures cover all parameters and links expire** (PRD §6.5 signs only the alert reference and operation, and keeps links valid for the life of the rule). Otherwise anyone holding one link could silence arbitrary alerts in the organisation for any duration, forever, without logging in. Custom buttons via `responseLink` still work because Grafana signs them at render time. The default validity of 7 days and maximum silence of 24 hours are operator-configurable; expired links offer the same step after login, which preserves most of the "scroll back to the old thread" flow.
- **Run records mask secrets** (PRD FR-17, FR-19 say "exactly as sent"). Run records are readable by every Viewer of the rule, so secure header values are replaced by placeholders in records and in Copy as curl (FR-043).
- **Templated URLs are bounded** (PRD §4.2, FR-3, §6.3). The use case of calling the alerting service is kept, but the author declares allowed destinations, operators can restrict them, internal metadata and loopback addresses are blocked by default, and redirects do not carry secrets to other hosts (FR-009 to FR-012). Tessellate's in-cluster example works by declaring the cluster service pattern.
- **Secrets are re-entered when the destination changes, and approval settings need approval permission** (not in the PRD). Otherwise any Editor could redirect another team's credentials or remove an approval requirement and then run the action (FR-006, FR-007).
- **Test does not send for approval-required actions** (PRD FR-6, §6.3). Otherwise Test bypasses the quorum (FR-008).
- **Approved runs execute a captured snapshot, and concurrency guarantees are stated as outcomes** (PRD §6.2, §6.6 describe look-then-insert and count-then-execute sequences). The specification requires exactly-once outcomes under concurrency (FR-018, FR-025, FR-026, FR-029); how to achieve them is left to planning, within G6's "no new infrastructure".
- **"Silenced for 4h by @jonas"** (PRD §4.4). Link buttons do not tell Grafana who pressed them, so the name is self-reported and shown as unverified, and the thread follow-up is best-effort where the contact point can post one (FR-039).

### Other assumptions

- **Open questions in PRD §13**: no preset gallery in the preview; Teams stays on link buttons; run-on-resolve defaults to off for every mode and operation; last-run status is shown on the rule's detail page only, not in the rule list.
- The library stays organisation-wide as the PRD specifies: any rule author can attach any action. Restricting actions to folders or teams is out of scope; the destination rules, the approval option and the admin-only general API request are the controls that bound this.
- Approval notifications are sent to a contact point chosen on the action; if none is chosen, they go to the same destinations as the alert's own notification.
- A single rejection is final; a rejection needs no quorum.
- Response buttons appear on notifications for rules that have at least one attached action (PRD FR-13), provided the organisation has response links on; data-source-managed rules never get them. G2's "every notification" is read in that sense.
- A *Cancelled* run state is added to the PRD's list so a requester can withdraw their own pending run.
- The nested template in the PRD's `responseLink` example is illustrative; parameter values are composed with the template language's ordinary means.
- Run retention of 30 days and the 60-runs-per-minute cap are the PRD defaults; link validity (7 days), maximum link silence (24 hours) and the redirect limit are new defaults chosen here.
- The infrastructure-as-code provider resources and the documentation recipes are delivered alongside but tracked outside this repository's change; this feature only guarantees that the rule and action interfaces carry everything they need.
- Frontend and backend changes ship as separate changes, per repository practice.
- Out of scope, as in the PRD: running commands on the Grafana server, data-source-managed rules, escalation and paging, AI-suggested actions.
- Depends on existing Grafana capabilities: Grafana-managed alert state tracking, notification templates and contact points, silences, annotations, role-based access control with folder scopes, secret protection for contact points, and the instance's signing facility.
