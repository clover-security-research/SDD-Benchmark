# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Alert Response Actions (Fix it from the alert)', rev 5, 2026-12-07 (epic ALERT-4127)."

## Overview

When a Grafana-managed alert fires, the responder almost always does the same thing: opens a runbook, finds the right job in an automation tool, copies the host or service from the alert, and launches it. Teams try to automate this today with webhook contact points, which fire on every notification instead of once per incident, cannot pass the inputs a job needs, leave no record of what happened, and offer no way to put a human in the loop. Separately, on-call staff want to acknowledge and silence alerts from chat without a trip to Grafana.

Response Actions lets a team define the actions that fix their alerts once in an org-wide library, attach them to alert rules, and run them automatically or on demand — from Grafana, Slack, Microsoft Teams or email — with an optional multi-person approval step and a full record of what ran.

Names that users, operators and integrators will see (the `alertingResponseActions` feature toggle, the `alert.actions:*` permissions, the `responseLink` template function, the `responseLinks` webhook field, the `responseActions` rule field and the `[unified_alerting.response_actions]` settings) are part of the product contract and are used in this document for that reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build, test and automatically run an HTTP action (Priority: P1)

An action author on the platform team creates an *HTTP request* action in the org's action library (for example, "Restart ingestion worker", which launches a job in their automation tool). They set the method, URL, headers and body, using values from the alert such as the host label, and mark the credential header as secure. They press **Test** against a recent alert instance and see the automation tool's answer. A rule author then attaches the action to an alert rule in **Automatic** mode. The next time an instance of that rule starts firing, the action runs exactly once for that instance and the result appears on the alert instance's timeline.

**Why this priority**: This is the core value of the feature (goal G1) and the fix for the most common complaint about the webhook workaround: duplicate launches and no way to pass alert data to the job. Everything else builds on the library, attachment and execution pieces delivered here.

**Independent Test**: Create an HTTP action pointing at a test receiver, attach it to a rule in Automatic mode, make the rule fire for one instance and keep it firing across many evaluations on a multi-replica deployment; confirm the receiver gets exactly one request containing the instance's label values and that one run record appears.

**Acceptance Scenarios**:

1. **Given** a user with permission to write actions, **When** they create an HTTP action with a name, method, URL, headers, body, inputs, accepted status codes and timeout, **Then** the action is saved to the org's library and is visible to everyone in the org who can read actions.
2. **Given** an HTTP action with a header marked secure, **When** anyone reads the action through any interface, **Then** the header's value is never returned; only an indication that a secure value is set.
3. **Given** an action whose body refers to an alert label and an annotation, **When** the author presses **Test** and picks a recent alert instance they are allowed to see, **Then** the request is rendered with that instance's values, sent, and the response status, headers and body are shown.
4. **Given** a rule with the action attached in Automatic mode, **When** an alert instance moves from not firing to firing, **Then** the action runs once for that instance with the instance's labels, annotations, values and the attachment's inputs.
5. **Given** an instance that stays firing over many evaluations on a deployment with several replicas all evaluating the rule, **When** the firing episode continues, **Then** no further run is started for that instance and episode, and no replica starts a duplicate.
6. **Given** an instance that resolves and later fires again, **When** the new firing episode begins, **Then** the action runs once more for the new episode.
7. **Given** an attachment with "run on resolve" switched on, **When** the instance returns to normal, **Then** the action runs once for that resolution.
8. **Given** an automatic run that fails with a connection error or a server-error answer, **When** the failure is detected, **Then** it is retried up to two more times with increasing delay, and the final outcome is recorded.

---

### User Story 2 - See exactly what ran and debug it (Priority: P1)

Anyone who can read an alert rule — including Viewers following an incident — can see every run of that rule's actions: which action, for which alert instance, how it was triggered, who asked, who approved, the request that was sent, what came back, how long it took and any error. An action author whose run failed opens the run, sees the request next to the response, spots the mistake, and uses **Copy as curl** to reproduce it from a terminal.

**Why this priority**: Automatic changes to production without a record are not acceptable to any design partner (goal G4), and authors cannot get an action working without seeing what was sent. It ships with Story 1.

**Independent Test**: Trigger a failing run, open it from the alert instance timeline, the rule's **Runs** tab and the org-wide **Runs** page; confirm the request and response are shown, secure values are masked everywhere, and the copied curl command reproduces the request apart from the masked values.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a user who can read the rule opens it, **Then** they see the action, rule, alert instance, trigger, requester, approvals, the request as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and any error.
2. **Given** a run of an action with a secure header, **When** anyone views the run or copies it as curl, **Then** the secure value is replaced by a placeholder and is not recoverable from the record.
3. **Given** runs for rules in several folders, **When** a user opens the org-wide **Runs** page, **Then** they see only runs for rules they are allowed to read.
4. **Given** a user who cannot read a rule, **When** they request one of its runs directly, **Then** access is refused without revealing whether the run exists.
5. **Given** a run older than the retention period (30 days by default), **When** retention is applied, **Then** the run record is removed.

---

### User Story 3 - Acknowledge and silence from chat without a Grafana account (Priority: P2)

A notification arrives in Slack, Teams or email with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. A NOC operator with no Grafana account presses **Silence 4h**. A small Grafana page opens showing exactly what will be silenced and for how long; they press **Confirm** and the silence exists. The alert's timeline and the chat thread show that it was silenced, for how long, and the name the operator gave.

**Why this priority**: "Silence from Slack" is the top ask from design partners and the second most requested alerting feature (goal G2). It is independent of the action library and delivers value on its own.

**Independent Test**: Send a notification for a firing alert to a chat contact point, press each button from a browser with no Grafana session, confirm; verify the acknowledgement and the silence exist with the expected scope and duration, and that an altered or expired link is refused.

**Acceptance Scenarios**:

1. **Given** response buttons are enabled for the org, **When** a notification for a Grafana-managed alert is sent to Slack, Teams or email, **Then** each alert in the message carries **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons.
2. **Given** a person without a Grafana session, **When** they open a silence link, **Then** nothing changes until they press **Confirm** on a page that states the alert, the scope of the silence and its duration.
3. **Given** that person presses **Confirm** on a valid **Silence 4h** link, **When** the request is processed, **Then** a 4-hour silence is created matching only that alert instance, attributed to "response link" and the name the person supplied, marked as unverified.
4. **Given** a valid **Acknowledge** link, **When** it is confirmed, **Then** an acknowledgement is recorded on the instance's timeline; notifications and alert state are otherwise unchanged.
5. **Given** a link in which any value has been changed after it was issued (alert, operation, duration, scope, matchers or comment), **When** it is opened or confirmed, **Then** it is refused and nothing is changed.
6. **Given** a link past its validity period, or for a deleted rule, or in an org whose admin has turned response buttons off, **When** it is opened, **Then** it is refused with an explanation and an offer to continue in Grafana after logging in.
7. **Given** a chat application that fetches link previews, **When** it retrieves a response link, **Then** no acknowledgement or silence is created.

---

### User Story 4 - Run a manual action on demand (Priority: P2)

A rule has an action attached in **Manual** mode. A responder with permission to run actions for that rule's folder opens the firing alert instance in Grafana, chooses the action from the **Run action** menu, confirms, and sees the result. From chat, the notification's **Run: <action>** button takes them to Grafana, where they log in, confirm and continue on the run page.

**Why this priority**: On-demand runs cover fixes that should not happen without a human deciding (goal G1), and are the entry point to the approval flow. Depends on Stories 1 and 2.

**Independent Test**: Attach an action in Manual mode, fire the rule, run the action from the alert list, the instance view and a notification button as an Editor; confirm one run per request. Repeat as a Viewer and confirm the run is refused.

**Acceptance Scenarios**:

1. **Given** a firing instance of a rule with a manual action, **When** a user permitted to run actions in the rule's folder opens the alert list or instance view, **Then** a **Run action** menu lists the rule's manual actions.
2. **Given** that user chooses an action and confirms, **When** the request is processed, **Then** a run is created with trigger "manual", attributed to them, using the inputs set on the attachment.
3. **Given** a Viewer who can see the instance but is not permitted to run actions, **When** they attempt to run an action by any route, **Then** the request is refused and no run is created.
4. **Given** a request to run an action that is not attached to the named rule, or for an instance that does not belong to that rule, **When** it is received, **Then** it is refused.
5. **Given** a **Run: <action>** button in a notification, **When** someone opens it, **Then** they must log in to Grafana, are shown what will run, and nothing runs until they confirm while logged in.

---

### User Story 5 - Require approval for risky actions (Priority: P2)

An action author marks an action **Requires approval** with a quorum of 1, 2 or 3. Every run of it — automatic or manual — waits as *Pending approval*. Approvers are notified with **Approve** and **Reject** buttons that lead to Grafana. Once the required number of different approvers, none of them the requester, have approved, the action runs and the approvers see the result. A pending run that is not approved within 2 hours expires.

**Why this priority**: Regulated customers will not attach production-changing actions without two-person control (goal G3). Depends on Story 4.

**Independent Test**: Mark an action as requiring a quorum of 2, request a run, and verify that it does not execute after the requester's own attempt to approve, after one approver approves twice, or after one approval; and that it executes exactly once after a second, different approver approves, including when both approvals arrive at the same moment.

**Acceptance Scenarios**:

1. **Given** an action requiring approval with quorum 2, **When** a run is requested by any trigger, **Then** the run is recorded as *Pending approval*, nothing is sent, and approvers are notified.
2. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused and does not count.
3. **Given** a pending run an approver has already approved, **When** the same approver approves again from any surface, **Then** they see "Already approved by you", no error is shown and the count is unchanged.
4. **Given** a pending run with one approval, **When** a second, different approver approves, **Then** the action executes exactly once and the approver sees the result on the page they are on.
5. **Given** several approvals arriving at the same instant, on the same or different replicas, **When** they are processed, **Then** each approver is counted at most once and the action executes at most once.
6. **Given** a pending run, **When** an approver rejects it, **Then** the run becomes *Rejected* and can no longer be approved or executed.
7. **Given** a pending run older than 2 hours, **When** anyone tries to approve it, **Then** it is *Expired* and does not run.
8. **Given** a pending run, **When** the action's definition or the attachment's inputs are changed before quorum is reached, **Then** what eventually executes is exactly what the approvers were shown, or the pending run is cancelled; an edited definition is never executed on earlier approvals.
9. **Given** an action that requires approval, **When** its author presses **Test**, **Then** the request is rendered and shown but not sent unless the test itself has been approved in the same way as a run.
10. **Given** a user without approve permission, **When** they try to remove the approval requirement from an action, lower its quorum, or edit what an approval-required action does, **Then** the change is refused.

---

### User Story 6 - Perform Grafana operations as an action (Priority: P3)

An action author creates a *Grafana* action that performs an operation inside Grafana: *Create silence*, *Add annotation*, *Pause rule*, or a general *Grafana API request*. The action keeps working when its author changes team or leaves, because it runs under a dedicated service identity rather than a person's credentials — and that identity can do only what the operations need.

**Why this priority**: Useful, but HTTP actions already cover the largest use cases, and this story carries the highest privilege risk, so it follows once the engine and its safeguards are in place.

**Independent Test**: Create each built-in operation, attach it to a rule, fire the rule, and verify the silence, annotation or pause exists. Remove the author's account and verify the action still runs. As an Editor, verify there is no way to use a Grafana action to perform an operation that an org admin has not allowed the service identity to perform.

**Acceptance Scenarios**:

1. **Given** a *Create silence*, *Add annotation* or *Pause rule* action attached to a rule, **When** it runs, **Then** the operation is performed on the alerting rule or instance and recorded as a run.
2. **Given** the action's author has left the org, **When** the action runs, **Then** it still succeeds.
3. **Given** a user who is not an org admin, **When** they try to create or edit a *Grafana API request* action, **Then** the request is refused.
4. **Given** a *Grafana API request* action targeting an operation the service identity has not been granted, **When** it runs, **Then** the operation is refused and the run is recorded as failed.
5. **Given** a rule author attaching a built-in Grafana action, **When** the action would act on a resource outside the folder of the rule it is attached to, **Then** the attachment is refused unless the rule author could perform that operation themselves.

---

### User Story 7 - Custom response buttons in notification templates (Priority: P3)

A notification template author places their own response buttons with `responseLink`, choosing the operation and its parameters (duration, scope, matchers, comment) — for example a "Silence region 8h" button. Customers who build their own bots receive the same links in the webhook payload.

**Why this priority**: Customisation on top of Story 3; the default buttons already serve most teams.

**Independent Test**: Add a custom silence button to a template, preview it, send a notification, confirm the link creates the silence the template described, and confirm that editing any parameter in the delivered link invalidates it.

**Acceptance Scenarios**:

1. **Given** a template using `responseLink` with an operation and parameters, **When** a notification is rendered, **Then** the message contains a link that performs exactly that operation with exactly those parameters.
2. **Given** the template preview, **When** the author previews the template, **Then** links are rendered against sample data and cannot be used to change anything.
3. **Given** a webhook contact point, **When** a notification is sent, **Then** the payload contains a `responseLinks` object with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and one `run_<action>` per manual action.
4. **Given** a custom link with scope `labels` and a list of matchers, **When** it is confirmed without a Grafana login, **Then** the silence matches only alerts of the rule the link was issued for that also match those matchers.
5. **Given** an alert label value containing characters that are meaningful in a matcher list, **When** it is used in a `responseLink` parameter, **Then** it is treated as a literal value and cannot add or widen matchers.

---

### User Story 8 - Roll out, govern and observe the feature (Priority: P3)

An instance operator enables the feature, sets how long run history is kept and how many actions an org may execute per minute, and restricts which network destinations actions may call. An org admin grants the approver role to a team and can turn response buttons off for the org. Operators can observe run, approval and link-use counts.

**Why this priority**: Needed for a safe rollout, but only once there is something to govern.

**Independent Test**: With the feature off, confirm nothing new is visible or reachable. Turn it on, exceed the per-minute cap and confirm the excess is refused and recorded; turn response buttons off for an org and confirm previously sent links are refused.

**Acceptance Scenarios**:

1. **Given** the feature toggle or the operator's enable setting is off, **When** anyone uses Grafana, **Then** no Response Actions surfaces are visible, no actions run, notifications carry no response buttons and existing links are refused.
2. **Given** an org at its per-minute execution cap, **When** another run is due, **Then** it is not executed and is recorded as failed with the reason.
3. **Given** an org admin turns response buttons off, **When** a previously delivered link is opened, **Then** it is refused; new notifications carry no buttons.
4. **Given** default role assignments, **When** users of each basic role use the feature, **Then** Viewers can read actions and runs; Editors can additionally write, test and run actions; Admins can additionally approve; and the approver role can be granted to individual users and teams.

---

### Edge Cases

- **Simultaneous transitions on several replicas**: every replica sees the same transition at the same moment. Exactly one run must result, including when two replicas act within the same instant.
- **A replica stops mid-run**: a run left in progress beyond its action's timeout plus retries is closed as failed with a clear reason rather than staying "running" forever. It is not re-executed automatically.
- **Alert storm**: hundreds of instances start firing together. Runs beyond the org's per-minute cap are recorded as failed for rate limiting; they are not queued indefinitely.
- **Retry of a request that actually succeeded**: a timed-out request may have been processed by the receiver. Every attempt of a run carries the same stable run identifier so receivers can discard duplicates, and each attempt is visible in the run record.
- **Action deleted or changed while attached**: an action attached to any rule cannot be deleted until detached. Edits apply to future runs only.
- **Rule deleted or moved**: runs for a deleted rule remain visible until retention to users who could read the folder it was in; runs follow the rule if it moves folder. Links for a deleted rule stop working.
- **Missing label or input**: a template referring to an absent label renders an empty value; a missing required input fails the run before anything is sent, with an error naming the input.
- **Alert data containing special characters**: label, annotation and input values containing quotes, slashes, `@`, `:`, line breaks or template syntax must not change the request's destination or structure, nor be evaluated as template code.
- **Destination resolves to a blocked address, or redirects to one**: the request is refused at that point and the run fails with a reason; this includes redirects and names that resolve to blocked addresses.
- **Redirect to a different host**: secure header values are not forwarded to a host other than the one the action was configured for.
- **Very large or slow responses**: only the first 4 KiB of the body is kept; the rest is not retained, and reading stops at the timeout.
- **Grouped notifications**: a message containing many alerts, possibly from several rules, carries buttons per alert; where a channel cannot hold them all, the message links to Grafana instead of dropping buttons silently.
- **Response link pressed twice or by two people**: a second acknowledgement is recorded as a further acknowledgement; a second identical silence does not create a duplicate overlapping silence.
- **Response link used when the instance is no longer firing**: the confirmation page says so; a silence can still be created within the link's validity period.
- **Display name supplied by an anonymous responder**: shown as plain text and marked unverified; it cannot inject formatting, mentions or links into Grafana or chat, and is limited in length.
- **Requester is also an approver**: their approval never counts for their own run, whatever surface they use.
- **Automatic run of an approval-required action**: there is no human requester at firing time; the person who attached the action to the rule is treated as the requester and cannot approve.
- **Approver loses approve permission before quorum**: approvals already given stand; further approvals by that person are refused.
- **Too few eligible approvers**: the run stays pending and expires after 2 hours; the action author is warned when the quorum exceeds the number of eligible approvers.
- **Test against a real instance**: the author can pick only instances they are permitted to see.
- **Feature switched off with runs pending**: pending runs expire; nothing executes while the feature is off.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have one action library. An action has a name (unique within the org), a description, a type, a list of inputs (each with name, type, default value and required flag) and type-specific settings.
- **FR-002**: *HTTP request* actions MUST have a method, URL, headers, body, accepted status codes (default: any 2xx) and a timeout (default 10 seconds, maximum 60 seconds). Any header MAY be marked secure.
- **FR-003**: The URL, header values and body MUST be templates in the same language as notification templates, with access to the alert's labels, annotations and values, the rule's identifier and title, the attachment's inputs and Grafana's external URL. Secure values MUST NOT be readable from templates.
- **FR-004**: Values taken from alert data or inputs MUST be inserted as data: they MUST NOT be evaluated as template code, and when inserted into a URL they MUST NOT be able to change the scheme, credentials, host boundaries, port or path structure beyond the position the author placed them in. Authors MUST have a simple, documented way to insert values safely into structured bodies such as JSON, and the editor MUST warn when a body inserts alert data without it.
- **FR-005**: Secure header values MUST be encrypted at rest with the same protection as contact-point secure settings and MUST never be returned by any interface, shown in any run record, test result, export, curl command or log; a "secure value set" indicator is returned in their place.
- **FR-006**: An action with secure header values MUST have a fixed scheme and host: these parts of its URL cannot be templated. If the scheme or host of such an action is changed, all secure values MUST be re-entered.
- **FR-007**: Secure header values MUST be sent only to the host the action is configured for; they MUST NOT be forwarded when a response redirects to another host.
- **FR-008**: Instance operators MUST be able to restrict which destinations actions may call (allow and deny lists). By default, the Grafana server's own loopback addresses and link-local addresses (including cloud instance-metadata endpoints) MUST be blocked. The restriction MUST apply to the address actually connected to, on the first request and on every redirect, and redirects MUST be limited in number.
- **FR-009**: *Grafana* actions MUST offer the built-in operations *Create silence*, *Add annotation* and *Pause rule*, plus a general *Grafana API request* (method, path and body template).
- **FR-010**: Grafana actions MUST run under a dedicated per-org service identity, created on first use, so that they keep working when their author's access changes. That identity MUST hold only the permissions the built-in operations require; org admins MAY grant it more. It MUST NOT hold the org Admin role by default and MUST NOT be usable to manage users, teams, roles, permissions, service accounts, credentials, or the action library and its approvals.
- **FR-011**: Only org admins MUST be able to create or edit *Grafana API request* actions. The path of such an action MUST be fixed except for values inserted as single path segments; the request can do only what the service identity is permitted to do.
- **FR-012**: A built-in Grafana action attached to a rule MUST act only on that rule, its instances or its folder, unless the rule author attaching it is themselves permitted to perform the operation on the wider target.
- **FR-013**: **Test** MUST render the action against a sample alert instance, or a real instance the author is permitted to see, send it through the same execution path as real runs (with the same destination restrictions, masking, rate limits and recording), and show the response status, headers and body. Testing an action that requires approval MUST NOT send anything without approval; the rendered request is shown instead.
- **FR-014**: An action that is attached to at least one rule MUST NOT be deletable; the refusal states how many rules use it.

#### Attaching actions to rules

- **FR-015**: The rule editor MUST have a **Response actions** step in which a user who can edit the rule picks any action from the org library, fills in its inputs and chooses **Automatic** or **Manual** mode. Either mode MAY additionally run on resolve; this is off by default.
- **FR-016**: Attachments MUST be part of the rule definition (`responseActions`) wherever rules are read and written — the Grafana UI, the rule APIs and file provisioning — so that they can be managed as code. Attaching, changing or removing an attachment requires the same permission as editing the rule, plus permission to read the action. References to actions that do not exist MUST be rejected.
- **FR-017**: Response actions apply to Grafana-managed alert rules only.
- **FR-018**: An automatic action MUST run exactly once per alert instance per firing episode, however many times the rule is evaluated while firing and however many replicas evaluate it, including when replicas observe the transition simultaneously.
- **FR-019**: Automatic runs that fail with a connection error or a server-error (5xx) answer MUST be retried at most twice with increasing delay. Other failures and manual runs are not retried. Every attempt carries the same run identifier towards the receiver.
- **FR-020**: A manual action MUST be runnable from the **Run action** menu on the alert instance in the alert list and the instance view, and from the **Run** button in notifications.
- **FR-021**: Running an action manually MUST require a permission to run actions that Viewers do not hold by default, checked against the folder of the rule; permission to view the alert instance alone is never sufficient. The user MUST also be able to read the rule.
- **FR-022**: A manual run request MUST be accepted only if the action is attached to the named rule in a mode that allows manual runs and the alert instance belongs to that rule. The run uses the inputs set on the attachment; the requester may supply only inputs the attachment leaves open, validated against the action's input definitions.
- **FR-023**: Each org MUST be limited to a configurable number of action executions per minute (default 60), counted across all triggers including tests. Runs over the limit are recorded as failed with that reason.

#### Approvals

- **FR-024**: An action MAY be marked **Requires approval** with a quorum of 1, 2 or 3. Every run of it by any trigger MUST wait in *Pending approval* and MUST NOT send or change anything until the quorum is reached.
- **FR-025**: An approval MUST count only if the approver holds approve permission at that moment, is a human user, is not the requester of the run, and has not already approved that run. For automatic runs, the user who attached the action to the rule is treated as the requester.
- **FR-026**: When the number of counted approvals reaches the quorum the run MUST execute exactly once, and the approver whose approval completed the quorum sees the result. This MUST hold when approvals arrive concurrently on the same or different replicas: no approver is counted twice and no run executes twice.
- **FR-027**: A repeated approval by the same approver, from any surface, MUST NOT produce an error; it shows "Already approved by you" and changes nothing.
- **FR-028**: A single rejection by a user holding approve permission MUST move the run to *Rejected*. The requester MAY cancel their own pending run. A pending run MUST expire 2 hours after it was requested. Rejected, cancelled and expired runs can never execute.
- **FR-029**: A pending run MUST execute exactly the action definition and inputs that were captured when it was requested and shown to approvers. If the action or attachment is edited meanwhile, the pending run either executes the captured version or is cancelled; it never executes the edited version.
- **FR-030**: Enabling approval on an action requires only permission to write actions. Removing the approval requirement, lowering the quorum, or changing the type, destination, request content or inputs of an approval-required action MUST additionally require approve permission.
- **FR-031**: Approvers MUST be notified of pending runs with **Approve** and **Reject** buttons, sent to the destination configured on the action or, if none, to the same contact points as the alert's notification. Approvers can see the pending run's details even if they cannot otherwise read the rule.
- **FR-032**: **Approve**, **Reject** and **Run** from a notification MUST require a normal Grafana login and an explicit confirmation by the logged-in user; opening the link alone never approves, rejects or runs anything.

#### Response buttons and links

- **FR-033**: When response buttons are enabled for the org, Slack (both bot-token and incoming-webhook contact points), Microsoft Teams and email notifications for Grafana-managed alerts MUST carry **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons, plus one **Run: <action>** button per manual action attached to the rule. Webhook contact point payloads MUST carry the same links in a `responseLinks` object. Existing contact points MUST need no reconfiguration.
- **FR-034**: **Acknowledge** and **Silence** MUST work for a person with no Grafana account or session, after an explicit confirmation step.
- **FR-035**: Opening a response link MUST never change anything by itself. A confirmation page shows the alert, the operation, and for silences the exact matchers and duration; only an explicit confirmation performs it. The page MUST NOT be embeddable in other sites and MUST NOT disclose the link to third parties.
- **FR-036**: Every response link MUST be protected against alteration as a whole: the org, rule, alert instance, operation, every parameter that affects the outcome (duration, scope, matchers, comment) and the time of issue. A link in which any of these differs from what Grafana issued MUST be refused. Links can be produced only by Grafana when it renders a notification.
- **FR-037**: Links that work without login MUST stop working after a validity period (default 7 days from issue, operator-configurable), when the rule is deleted, when the org admin has turned response buttons off, or when the feature is disabled. A refused link offers to continue in Grafana after login.
- **FR-038**: A silence created from a link MUST have one of three scopes: `instance` (default; matches exactly that alert instance's labels), `rule` (all instances of that rule), or `labels` (the rule, narrowed by the matchers the link was issued with). A silence created without login MUST never match alerts of any other rule. Duration comes from the link, defaults to 1 hour and MUST NOT exceed a maximum (default 24 hours, operator-configurable).
- **FR-039**: Silences and acknowledgements created from links MUST be recorded with their source (response link, and the contact point the notification was sent to) and the name the responder supplied, clearly marked as unverified. Such names and comments MUST be handled as plain text, limited in length, wherever they are shown or forwarded.
- **FR-040**: **Acknowledge** MUST record an acknowledgement on the alert instance's timeline and have no other effect on alert state, notifications or silences.
- **FR-041**: After a link is used, the outcome ("Silenced for 4h by …", "Acknowledged by …") MUST be posted to the originating chat thread where the contact point is able to post replies; otherwise it appears on the timeline only.
- **FR-042**: Use of links without login MUST be rate limited per link and per source so that the confirmation endpoint cannot be used to flood silences or acknowledgements.
- **FR-043**: Template authors MUST be able to place response links in their own notification templates with `responseLink`, giving the operation and its parameters. The same protections (FR-036 to FR-038) apply to these links; alert data used in parameters is treated as literal values. The template preview renders links against sample data, and such links are not usable.
- **FR-044**: Org admins MUST be able to turn response buttons off for their org in the alerting settings. New notifications then carry no buttons and all previously issued links are refused.

#### Run history

- **FR-045**: Every run, including tests, MUST produce a run record: action, rule, alert instance, trigger (automatic, manual, link or test), requester, approvals and rejections with who and from where, the request as sent (method, final URL, headers, body), each attempt, response status, response headers, the first 4 KiB of the response body, state, duration and error.
- **FR-046**: In run records, secure header values and well-known credential-carrying headers in requests and responses (for example authorization and cookie headers) MUST be masked before the record is stored. Reading of the response MUST be bounded so that large responses cannot exhaust resources.
- **FR-047**: Runs MUST appear on the alert instance's timeline, on the rule's **Runs** tab and on an org-wide **Runs** page that can be filtered by rule, action and state.
- **FR-048**: A run MUST be visible to anyone who can read the rule it belongs to, and to no one else, in lists as well as in detail. Test runs that are not tied to a rule are visible to users who can write actions.
- **FR-049**: **Copy as curl** MUST produce a command reproducing the recorded request, with masked values left as placeholders for the user to fill in.
- **FR-050**: Run records MUST be kept for a configurable period (default 30 days) and removed afterwards.

#### Permissions

- **FR-051**: The feature MUST introduce the permissions `alert.actions:read` (see the library and action settings, never secure values), `alert.actions:write` (create, edit, test and delete actions) and `alert.actions:approve`, plus a permission to run actions manually that is scoped by folder. Defaults: Viewer — read; Editor — read, write, run; Admin — all. Approve permission MUST be grantable to individual users and teams.
- **FR-052**: Fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer` and `fixed:alerting.actions:approver` MUST carry these permissions for custom role setups, with the run permission included in a fixed role as well.
- **FR-053**: Every Response Actions operation MUST be confined to the caller's org; identifiers from another org are treated as not found.

#### Rollout, configuration and observability

- **FR-054**: The feature MUST be controlled by the `alertingResponseActions` feature toggle (off by default for public preview) and by an operator setting; with either off, no surface is visible, no action runs, no buttons are rendered and links are refused.
- **FR-055**: Operators MUST be able to configure: whether the feature is enabled, run history retention (default 720 hours), the per-org executions-per-minute cap (default 60), the destination restrictions of FR-008, and the link validity period and maximum link-silence duration of FR-037 and FR-038.
- **FR-056**: The feature MUST work on highly available deployments with no additional infrastructure and no coordination between replicas beyond the shared database, whether every replica evaluates rules or only one does.
- **FR-057**: The system MUST expose counters for runs (by type, trigger and final state), approvals (by decision) and response-link uses (by operation), and a measure of run duration (by type). It MUST write one informational log entry per run with org, rule, action, run identifier, trigger, state and duration, and MUST NOT log secure values, request bodies or link signatures. Anonymous usage statistics report the number of actions per type, attachments per mode and the share of runs started from links.
- **FR-058**: Security-relevant events MUST be recorded with the acting identity: creating, editing and deleting actions; changes to approval settings; approvals and rejections; runs requested; links used and links refused; and response buttons being turned on or off.
- **FR-059**: User documentation MUST cover the feature, including its security model (what a link allows without login, how approvals work, what the service identity can do) and worked recipes for common automation tools.

### Key Entities *(include if feature involves data)*

- **Action**: A reusable definition in an org's library. Name, description, type (HTTP request or Grafana), inputs, type-specific settings (for HTTP: method, URL, headers, body, accepted codes, timeout; for Grafana: operation and its parameters), secure header values (stored encrypted, write-only), whether approval is required and the quorum, who created and last changed it and when.
- **Action input**: A named, typed parameter of an action with a default and a required flag; given a value when the action is attached to a rule.
- **Attachment**: The link between an alert rule and an action: the action, the mode (automatic or manual), whether it also runs on resolve, the input values, and who attached it. Part of the rule definition.
- **Run**: One request to execute an action for one alert instance: action, rule, folder, alert instance, firing episode, trigger, requester, captured action definition and inputs, state (pending approval, approved, running, succeeded, failed, rejected, cancelled, expired), attempts, masked request, response summary, error, timestamps. At most one automatic run exists per action, instance and firing episode.
- **Approval decision**: One approver's approve or reject on one run, with the surface it came from and the time. At most one per approver per run.
- **Acknowledgement**: A record that someone acknowledged an alert instance: rule, instance, actor (a Grafana user, or an unverified name from a response link), source and time.
- **Response link**: A tamper-evident link issued in a notification for one alert instance and one operation with fixed parameters and an issue time. Not stored; verified when used.
- **Actions service identity**: The per-org non-human identity under which Grafana actions and link-created silences are performed, with a deliberately narrow set of permissions.
- **Org response settings**: Per-org switch for response buttons.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An action author can create an HTTP action, test it against a real alert instance and attach it to a rule in under 10 minutes without consulting support.
- **SC-002**: In a 3-replica deployment, across 10,000 firing episodes, every automatic action runs exactly once per instance per episode: zero duplicates and zero misses, excluding rate-limited runs.
- **SC-003**: A responder with no Grafana account can silence a firing alert from a chat notification in under 30 seconds and two interactions (button, confirm).
- **SC-004**: An approval-required action executes zero times before the quorum of distinct, non-requesting approvers is reached, across all triggers, the Test function and concurrent approval attempts.
- **SC-005**: 100% of runs have a run record visible on the alert instance's timeline within 5 seconds of finishing.
- **SC-006**: Secure values appear in zero run records, curl commands, API answers, test results, logs and notifications.
- **SC-007**: 100% of response links altered in any way, expired, or belonging to an org with buttons turned off are refused without any change being made.
- **SC-008**: No user can, through any Response Actions function, perform a Grafana operation or read data that neither they nor an org admin's explicit grant to the service identity permits; verified by a permission test matrix covering Viewer, Editor, Admin, approver and anonymous link holder.
- **SC-009**: A Viewer can read the library and the runs of rules they can read, and is refused on 100% of attempts to write, test, run or approve.
- **SC-010**: Two quarters after general availability, support tickets about duplicate webhook-launched jobs, passing alert data to automation tools and seeing what a webhook sent fall by at least 50% from the 612-ticket baseline.
- **SC-011**: Within two quarters of general availability, at least 25% of orgs that today point a webhook contact point at an automation tool have at least one response action attached to a rule.
- **SC-012**: With the feature enabled, rule evaluation and notification delivery times do not degrade by more than 5% at the per-org execution cap.

## Assumptions

### Scope

- Out of scope, as stated in the PRD: running scripts or commands on the Grafana server; data-source-managed rules; escalation chains, schedules and paging; AI-suggested actions.
- The Terraform provider resources (`grafana_alerting_response_action`, `response_actions` on `grafana_rule_group`) are delivered in the provider's own repository. This feature delivers the rule field and library interface they depend on.
- Grafana Cloud rollout dates and release targets (preview 13.3, GA 13.5) are scheduling matters and impose no additional requirements here. The toggle becomes on-by-default at GA as a separate change.
- Existing building blocks are reused rather than rebuilt: the alert state tracking that already detects firing and resolving, the notification HTTP sending path with its proxy and TLS handling, the secrets protection used for contact points, the instance signing keys, silences, annotations and the alert state history timeline.

### PRD open questions, resolved

- **Preset gallery** (AWX, Rundeck, Jenkins, GitHub dispatch, Argo): not in the preview; documentation recipes cover these tools. Revisit for GA.
- **Teams `Action.Execute`**: not in this release; Teams uses open-URL buttons.
- **Default for run on resolve**: off for every mode and operation. A paused rule is not evaluated and so never resolves, so "un-pause on resolve" cannot work as proposed.
- **Last run status**: shown on the rule's detail page (Runs tab) only, not in the rule list.

### Decisions where the PRD was silent or ambiguous

- **Which notifications get buttons**: goal G2 says every notification, FR-13 says rules "with Response Actions". Decision: Acknowledge and Silence buttons appear on notifications for all Grafana-managed alerts in orgs where the feature and response buttons are enabled; Run buttons appear only for rules with manual actions.
- **Rejection**: a single rejection ends a pending run. Requesters may cancel their own pending runs.
- **Where approval requests go**: to a destination set on the action, falling back to the alert's own contact points.
- **Over the rate limit**: runs are recorded as failed, not queued.
- **Deleting an action in use**: refused until detached.
- **Run-time inputs**: the attachment's inputs are authoritative; a requester can fill only inputs left open.
- **"Silenced by @jonas"**: link buttons give Grafana no verified chat identity, so the name is supplied by the responder on the confirmation page and is shown as unverified.
- **Empty constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles constrained this specification; repository guidance in `AGENTS.md` was followed instead.

### Deliberate departures from the PRD

The PRD's system-design sections describe mechanisms that would not meet its own goals (G3, G5) or would expose customers to serious harm. The requirements above keep every user-facing goal and flow but change these points. Each should be confirmed with the PRD's authors (Alerting, Access Control) before planning is finalised.

1. **Response links protect every parameter and expire** (FR-036, FR-037, FR-038; PRD §6.5). The PRD signs only the alert reference and operation and lets parameters be appended, and keeps links valid for the life of the rule. Anyone who ever saw one link — in a channel, a forwarded email or a webhook receiver — could then, without logging in, create a silence with any matchers and any duration, hiding every alert in the org indefinitely. Decision: all parameters and an issue time are protected; no-login links last 7 days by default; no-login silences never reach beyond the issuing rule and are capped at 24 hours by default. `responseLink` still lets template authors choose parameters, because Grafana protects the complete link when it renders the template. Consequence: `labels` scope narrows within the rule rather than silencing across rules, and a responder scrolling back to a thread older than the validity period must log in.
2. **Grafana actions do not run as org Admin** (FR-010, FR-011, FR-012; PRD §6.4). With an Admin service account and a general API-request operation, any Editor — who can write and test actions — could perform any admin operation, such as creating admin credentials or changing permissions. Decision: the service identity holds only what the built-in operations need; org admins may grant more; only org admins author general API-request actions. The PRD's actual aim, actions that survive their author leaving, is kept.
3. **Running an action needs more than permission to view the instance** (FR-021, FR-022; PRD §8). The PRD gates manual runs on `alert.instances:read`, which Viewers hold by default, contradicting G5 ("running … is for Editors and approvers"). Decision: a dedicated folder-scoped run permission granted to Editors and Admins, plus checks that the action is attached to that rule and the instance belongs to it.
4. **Secure values are masked in run records and curl output** (FR-005, FR-046, FR-049; PRD FR-17, FR-19). Recording "the request exactly as sent" for everyone who can read the rule would hand the automation tool's credentials to Viewers, contradicting PRD FR-4. Decision: mask before storing; Copy as curl leaves placeholders.
5. **Secrets go only to a fixed host, and destinations can be restricted** (FR-004, FR-006, FR-007, FR-008; PRD FR-3, §6.3). Fully templated URLs with followed redirects let alert data, or anyone who can write a rule or action, steer requests — and stored credentials — to arbitrary internal or external addresses and read the answers in run history. Decision: templated hosts remain available for actions without secure values (the in-cluster drain flow in PRD §4.2 still works); actions with secure values need a fixed host; secrets are not forwarded across hosts on redirect; loopback and link-local destinations are blocked by default and operators can restrict further. Private in-cluster addresses stay allowed by default because the PRD requires them.
6. **Approval cannot be bypassed** (FR-013, FR-026, FR-029, FR-030; PRD §6.3, §6.6, FR-10). As designed, Test sends an approval-required action immediately; any Editor can switch approval off or rewrite the action after approvals were given; and the check-then-count sequence lets simultaneous requests double-count an approver or execute twice. Decision: tests of approval-required actions do not send without approval; weakening or rewriting an approval-required action needs approve permission; pending runs execute what approvers saw; counting and execution are exact under concurrency.
7. **Once-per-episode is guaranteed, not best-effort** (FR-018; PRD §6.2). "Look for an existing run, then insert" lets two replicas that see the transition together both run the action — the very duplicate-launch problem the feature exists to remove. Decision: the requirement is stated as a guarantee under simultaneous replicas; the mechanism is for planning.
8. **Alert data cannot reshape requests or matchers** (FR-004, FR-043). Label and annotation values often originate outside the org's control; inserted verbatim into a JSON body, URL or matcher list they could inject extra job parameters or widen a silence.

### Residual risks accepted from the PRD

- Acknowledge and Silence work without login by product decision; within its validity period a link is a bearer capability for the bounded operation it describes, and anyone who obtains the message can use it. Webhook receivers also receive these links.
- The library is org-wide: any rule author can attach any action to their own rule with their own inputs. Actions that must not be freely reused should be marked as requiring approval.
- Viewers can read action settings and the request and response of runs for rules they can read. Secrets placed anywhere other than a secure header (for example in a URL or body) will be visible, as may sensitive data returned by the called service in the first 4 KiB of its answer.
- Retrying a timed-out request can cause the receiver to act twice unless it honours the run identifier.
