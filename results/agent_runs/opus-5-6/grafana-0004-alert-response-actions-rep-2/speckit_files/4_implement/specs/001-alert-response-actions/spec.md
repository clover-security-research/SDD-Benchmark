# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Alert Response Actions PRD, rev 5 (2026-12-07), ALERT-4127, feature toggle `alertingResponseActions`: let a team define the actions that fix their alerts once, attach them to Grafana-managed alert rules, and run them automatically or with one click — from Grafana, Slack, Teams or email — with an optional approval step and a full record of what ran."

References of the form "PRD FR-n" or "PRD §n" point to that document. Where this specification knowingly differs from the PRD, the difference and its reason are listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fix an alert automatically with an HTTP action (Priority: P1)

Marta, a platform engineer, defines *Restart ingestion worker* once in her org's action library: an HTTP request to the automation tool, with a secret token and a body filled in from the alert's labels. She tests it against a recent alert instance and sees the tool's real answer. She attaches it in Automatic mode to the *Ingestion lag* rule. When the rule fires for a host, the worker is restarted once, with the right host name, without anyone being woken up.

**Why this priority**: This is the core promise and replaces the double-firing webhook workaround that customers use today. Everything else builds on the library, the attachment and the executor.

**Independent Test**: Create an HTTP action pointing at a test receiver, attach it to a rule in Automatic mode, make the rule fire in a multi-replica deployment, and confirm the receiver got exactly one request with the alert's values.

**Acceptance Scenarios**:

1. **Given** an Editor in the action library, **When** they create an HTTP action with a method, URL, a secure header and a templated body, **Then** the action is saved and the secure value is never shown again anywhere.
2. **Given** a saved action, **When** the author tests it against a chosen alert instance they can read, **Then** the request is sent and the response status, headers and body are shown.
3. **Given** an action attached in Automatic mode, **When** an alert instance starts firing and stays firing over many evaluations on three replicas, **Then** the action runs exactly once for that instance and firing episode.
4. **Given** the instance resolves and later fires again, **When** the new episode starts, **Then** the action runs once more.
5. **Given** an attachment that also runs on resolve, **When** the instance resolves, **Then** the action runs once for the resolve, in addition to the run at firing time.
6. **Given** an action whose host is built from alert labels and whose author allowed only `*.svc.cluster.local`, **When** an alert's labels render to a host outside that pattern, **Then** nothing is sent and the run is recorded as failed with the reason.
7. **Given** an action holding a secure header, **When** another Editor changes its destination host without re-entering the secure value, **Then** the change is refused with an explanation.

---

### User Story 2 - See exactly what ran and debug it (Priority: P1)

Anyone who can read the rule opens the alert instance and sees which actions ran, who or what triggered them, what Grafana sent and what came back. When a run fails with `400 Bad Request`, the author spots an empty `target_host` in the recorded request and fixes the template.

**Why this priority**: Automatic changes to production without a visible record are not acceptable, and "what did our webhook send" is a leading support topic.

**Independent Test**: Trigger one successful and one failing run and confirm that a Viewer with access to the rule sees both, that a user without access sees neither, and that no secret appears.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a Viewer who can read the rule opens it, **Then** they see action, trigger, requester, approvals, request, response, duration and error, with secure values replaced by a redaction marker.
2. **Given** a run, **When** a user chooses **Copy as curl**, **Then** the command matches the request sent, except that secure values are named placeholders.
3. **Given** a user who cannot read a rule, **When** they list runs or open one of its runs directly, **Then** it is not disclosed to them.
4. **Given** a response body containing markup or scripts, **When** the run page shows it, **Then** it is displayed as inert text.
5. **Given** a run older than the retention period, **When** cleanup has run, **Then** the run and its details are gone.

---

### User Story 3 - Acknowledge or silence from chat without a Grafana login (Priority: P1)

Jonas works in the NOC and has no Grafana account. A noisy alert arrives in Slack with **Acknowledge** and **Silence 1h / 4h / 24h** buttons. He presses **Silence 4h**, a small page tells him exactly what will be silenced and for how long, he presses **Confirm**, and the silence exists.

**Why this priority**: The top request from design partners. It delivers value even for teams that never define an action.

**Independent Test**: Send a notification for a firing alert to a chat contact point, open the button in a browser with no Grafana session, confirm, and verify the silence. Then alter each part of the link and verify it is refused.

**Acceptance Scenarios**:

1. **Given** a notification for a firing alert, **When** a person without a Grafana session opens **Silence 4h** and confirms, **Then** a 4-hour silence for that alert instance exists and the page confirms it.
2. **Given** a response link, **When** a chat application pre-fetches it, or a person opens it without confirming, **Then** nothing changes in Grafana.
3. **Given** a valid 4-hour silence link, **When** anyone changes its duration, scope, matchers, comment, operation, org, rule or alert instance, adds a parameter, or extends its expiry, **Then** it is refused and nothing changes.
4. **Given** a link past its validity period, **When** it is opened, **Then** the page says it has expired and offers to continue in Grafana with a normal login.
5. **Given** an equivalent link-created silence is active, **When** the same link is confirmed again, **Then** no duplicate silence is created and the page shows the existing one.
6. **Given** an org admin has turned response links off, **When** a link from an old message is confirmed, **Then** it is refused.
7. **Given** a silence created from a link, **When** anyone views it or the alert timeline, **Then** it is shown as made through a response link, and any name the person gave is marked as unverified.

---

### User Story 4 - Run an action on demand (Priority: P2)

A responder decides that an alert needs a manual step. They press **Run: Drain service** in Slack, or use the **Run action** menu on the alert instance in Grafana, log in if needed, check what will run, confirm, and watch the result.

**Why this priority**: Covers the many fixes a team does not want automated. Depends on Stories 1 and 2.

**Independent Test**: Attach an action in Manual mode, run it as an Editor from both entry points, and confirm that a Viewer cannot run it from either or by calling the API.

**Acceptance Scenarios**:

1. **Given** a manual action and an Editor of the rule's folder, **When** they confirm it from the **Run action** menu, **Then** one run is created with them as the requester.
2. **Given** a notification button **Run: \<action\>**, **When** a person without a session presses it, **Then** they must log in, and nothing runs until they have logged in, been authorized and confirmed.
3. **Given** a Viewer who can see the alert instance, **When** they open the menu, or submit a run request directly, **Then** the action is not runnable and the request is refused.
4. **Given** an action that is not attached to the rule in Manual mode, **When** a run is requested for that pair, **Then** it is refused.
5. **Given** a confirmation submitted twice, **When** both submissions arrive, **Then** only one run is created.

---

### User Story 5 - Require approval for risky actions (Priority: P2)

Corvid Bank's *Roll back payments-api* needs two approvals. Priya asks for the run; the SRE leads are notified, review exactly what will be sent, and approve. The rollback starts on the second approval, exactly once.

**Why this priority**: Required by regulated customers before any production change can use the feature.

**Independent Test**: With a quorum of 2, verify that the requester's approval, one person's repeated approvals and a non-approver's approval never start the run, and that two different approvers submitting at the same moment on different replicas start it exactly once.

**Acceptance Scenarios**:

1. **Given** an action with a quorum of 2, **When** a run is requested or triggered automatically, **Then** it waits in *Pending approval*, nothing is sent, and approvers are notified.
2. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval does not count and they are told why, even if they hold the approval permission.
3. **Given** a pending run, **When** one approver submits many approvals at the same time, **Then** exactly one is counted and the others show "Already approved by you".
4. **Given** one approval on record, **When** two more approvers approve at the same moment on different replicas, **Then** the action executes exactly once.
5. **Given** a pending run, **When** the action or its attachment is edited before the last approval, **Then** what executes is what the approvers were shown.
6. **Given** a pending run, **When** any approver rejects it or 2 hours pass, **Then** it ends as *Rejected* or *Expired* and can never execute.
7. **Given** an Editor without approval permission, **When** they try to remove the approval requirement, lower the quorum, or use **Test** to send the action, **Then** the weakening is refused and the test waits for approval like any other run.

---

### User Story 6 - Act inside Grafana (Priority: P2)

A team attaches a Grafana action such as *Create silence*, *Add annotation* or *Pause rule* to a rule. It keeps working when its author changes team or leaves. For anything else, an org admin builds a *Grafana API request* action.

**Why this priority**: Useful, and needed by partners whose automation broke when an employee left, but HTTP actions deliver the main value first.

**Independent Test**: Create each built-in action as an Editor, remove that user, fire the rule and confirm the operation succeeds. Confirm that the Editor cannot create or change a *Grafana API request* action, and that no built-in action affects a rule other than the one that fired.

**Acceptance Scenarios**:

1. **Given** a built-in Grafana action whose author has been deleted, **When** it runs, **Then** it succeeds.
2. **Given** a rule with *Pause rule* attached, **When** it runs, **Then** only the rule that fired is paused.
3. **Given** an Editor who is not an org admin, **When** they try to create, edit or test a *Grafana API request* action by any route, **Then** it is refused.
4. **Given** a *Grafana API request* that needs a permission the Alerting actions service account was not given, **When** it runs, **Then** it fails with a clear permission error and changes nothing.
5. **Given** any Grafana action, **When** it tries to manage users, permissions, credentials or service accounts, or to approve or run response actions, **Then** it is refused.

---

### User Story 7 - Offer the right buttons for each team (Priority: P3)

A platform team adds a **Silence region 8h** button to one team's notification template, choosing duration, scope, matchers and comment.

**Why this priority**: Extends Story 3, whose default buttons already cover most needs.

**Independent Test**: Add a custom button to a template, preview it, send a notification and confirm the resulting silence has exactly the matchers and duration from the template.

**Acceptance Scenarios**:

1. **Given** a template with a labels-scope silence for the alert's region, **When** the link is confirmed, **Then** the silence has exactly that matcher and duration.
2. **Given** an alert with no `region` label, **When** that template renders, **Then** no usable link is produced and the rest of the notification is still delivered.
3. **Given** a template preview, **When** it renders a response link, **Then** the link is a sample that cannot perform an operation.

---

### User Story 8 - Govern and provision response actions (Priority: P3)

Instance operators decide which destinations actions may reach, how many runs are allowed and how long records are kept. Org admins can turn response links off. Teams manage actions and attachments as code.

**Why this priority**: Needed for broad rollout. Safe defaults make the earlier stories usable without it.

**Independent Test**: Change each setting and confirm its effect; provision an action and an attached rule from files and through the API and confirm the same validation applies as in the UI.

**Acceptance Scenarios**:

1. **Given** default settings, **When** an action targets a loopback, link-local or cloud metadata address, directly, through a name that resolves to it, or through a redirect, **Then** the connection is not made and the run fails with the reason.
2. **Given** an org at its per-minute cap, **When** another run is triggered, **Then** it is recorded as not executed because of the cap, and rule evaluation and notifications continue normally.
3. **Given** a rule with attachments, **When** a client that does not know about them updates the rule, **Then** the attachments are preserved.
4. **Given** an action attached to rules, **When** someone tries to delete it, **Then** deletion is refused and they learn how many rules use it, with names only for rules they can read.

### Edge Cases

- **Simultaneous replicas**: all replicas see the same transition at the same moment. Exactly one executes, even if their view of the episode's start differs because one restarted or evaluated late.
- **Replica stops mid-run**: the run is marked failed as "interrupted, outcome unknown". It is never re-sent automatically, because the job may have started.
- **Retry of a job that did start**: a lost response can make a retry start the job twice at the destination. All attempts carry the same run identifier so that destinations can detect this, and authors can turn retries off.
- **Flapping and intermediate states**: *Pending*, *No Data* and *Error* do not start an episode. *Recovering* back to *Alerting* continues the same episode.
- **Silenced or muted alerts**: automatic actions still run, because silences and mute timings only affect notifications. The rule editor says so.
- **Rule paused or deleted while firing**: this does not count as a resolve. Queued and pending runs of a deleted rule are cancelled.
- **Rule moved to another folder**: access to its runs follows the rule's current folder.
- **Hostile or odd label values**: quotes, slashes, line breaks, `@` or markup in a label cannot change the structure of the URL, headers or JSON body, nor run as code in a page, chat message or email.
- **Missing label**: an empty value in a body is sent as empty and is visible in the run. An empty or invalid host is never sent.
- **Notification covering many alerts**: each response link refers to exactly one alert instance, never to the whole group.
- **Link opened for a deleted rule or an alert no longer firing**: a deleted rule refuses the link. A resolved alert's valid link still works, and the page says the alert has resolved.
- **Oversized or slow response**: Grafana reads only a bounded amount and stops at the timeout. The rest is discarded and the record is marked as truncated.
- **Provisioned rule with *Pause rule***: if the rule cannot be changed outside provisioning, the run fails with that explanation.
- **Feature turned off with runs pending**: nothing executes while it is off. Definitions and attachments are preserved.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have its own action library. An action has a name, description, type (*HTTP request* or *Grafana*), a list of inputs (name, type, default, required) and type-specific settings. Actions, runs and links of one org MUST NOT be usable or visible from another.
- **FR-002**: HTTP actions MUST support a method, URL, headers, body, accepted status codes (default any 2xx) and a timeout (default 10 seconds, maximum 60 seconds).
- **FR-003**: URL, header values and body MUST be templates in the notification template language with access to `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs` and `.ExternalURL`. Templates that do not parse MUST be rejected on save.
- **FR-004**: Values inserted into a request MUST be treated as untrusted data. A value MUST NOT be able to add URL parts, headers, or JSON structure beyond the position where the author placed it.
- **FR-005**: If the scheme, host or port of a URL contains a template, the author MUST declare the allowed destination hosts (exact names or wildcard subdomains). A run whose rendered destination does not match MUST fail before anything is sent.
- **FR-006**: Any header MUST be markable as secure. Secure values MUST be encrypted at rest to the same standard as contact-point secrets, and MUST NOT be returned by any interface, export, log, error message, test result, run record or curl command. Interfaces MUST show only that a secure value is set.
- **FR-007**: Changing an action's scheme, host, port or allowed hosts, or making a secure header non-secure, MUST require re-entering the secure values. Stored values MUST NOT be sent to a destination other than the one they were saved for.
- **FR-008**: **Test** MUST render and send the action through the same path and with the same checks as a normal run, against sample data or a real alert instance the author can read, and show the response status, headers and body. Tests MUST be recorded with trigger *test* and count towards the run cap. Testing an unsaved change with stored secure values MUST follow FR-007.
- **FR-009**: Input values MUST be validated against their type and required flag when an action is attached and when it is run.
- **FR-010**: Deleting an action that is attached to rules MUST be refused, stating how many rules use it and naming only those the caller can read.
- **FR-011**: Creating, changing and deleting actions MUST record who did it and when.

#### Destinations and sending

- **FR-012**: Instance operators MUST be able to allow and deny destinations for HTTP actions. By default, loopback, link-local and cloud metadata addresses MUST be blocked and other private addresses allowed, so that in-cluster and on-premises tools work.
- **FR-013**: Destination rules (FR-005, FR-012) MUST be enforced on the address actually connected to, and again for every redirect.
- **FR-014**: Redirects MUST be followed up to a small fixed limit. Secure headers MUST NOT be forwarded when a redirect changes scheme, host or port.
- **FR-015**: Automatic runs that fail with a network error or a 5xx response MUST be retried up to twice with increasing delay, unless the author turned retries off. Manual, link and test runs MUST NOT be retried automatically. Every attempt of a run MUST carry the same unique run identifier and be visible in the run record.
- **FR-016**: Executing actions MUST NOT delay or block rule evaluation or notification delivery.

#### Attaching and triggering

- **FR-017**: The rule editor MUST have a **Response actions** step in which a rule author picks actions from the org library, fills in inputs and chooses Automatic or Manual mode. Either mode can additionally run on resolve, which is off by default.
- **FR-018**: Attachments MUST be available only on Grafana-managed alerting rules, not on recording rules or data-source-managed rules.
- **FR-019**: Attachments MUST be manageable through every supported way of managing rules, with identical validation and permission checks. An update that does not mention attachments MUST leave them unchanged. Rule copies, exports and version history MUST include them.
- **FR-020**: An automatic action MUST execute at most once per alert instance, firing episode and transition (firing or resolve), however many replicas or evaluations observe the transition. Claiming a run MUST be atomic across replicas and MUST NOT rely on a separate check followed by a write. The retries in FR-015 belong to that one run.
- **FR-021**: No additional infrastructure, separate worker or elected leader MUST be required for any guarantee in this specification.
- **FR-022**: Manual actions MUST be runnable from the **Run action** menu in the alert list and instance view, and from notification buttons. The server MUST verify that the action is attached to that rule in Manual mode and that the alert instance belongs to that rule and org.
- **FR-023**: Requesting a run MUST require edit permission on alert rules in the rule's folder (`alert.rules:write`). Permission to read alert instances MUST NOT be sufficient. The menu MUST show an action as runnable only to people who can run it.
- **FR-024**: Submitting the same run confirmation more than once MUST create one run.
- **FR-025**: Executions per org per minute MUST be capped across all replicas (default 60, set by the operator). Runs over the cap MUST NOT be sent and MUST be recorded as failed with that reason.
- **FR-026**: A run interrupted by a replica stopping MUST be marked failed with an unknown outcome within 5 minutes and MUST NOT be re-sent automatically.

#### Approvals

- **FR-027**: An action MUST be markable as **Requires approval** with a quorum of 1, 2 or 3. Every run of it, including tests, MUST wait in *Pending approval* and send nothing before the quorum is reached.
- **FR-028**: An approval MUST count only if the approver is a signed-in user (not a service account, API key or anonymous visitor), holds `alert.actions:approve`, can read the rule, is not the requester, and has not already approved that run. Each user MUST count at most once, including under simultaneous requests.
- **FR-029**: When the quorum is reached, the run MUST execute exactly once, including when final approvals arrive simultaneously on different replicas. The approver MUST see the result, or its progress, on the run page.
- **FR-030**: The rendered request (with secure values redacted) MUST be fixed when the run is created and shown to approvers. That fixed request is what MUST execute, regardless of later edits to the action, inputs or attachment. Rotated secure values MAY be used, provided the destination is unchanged.
- **FR-031**: A single rejection by an eligible approver MUST end the run. The requester MUST be able to cancel their own pending run.
- **FR-032**: A pending run MUST expire 2 hours after creation, checked at the moment of approval and execution. Rejected, cancelled and expired runs MUST never execute.
- **FR-033**: Approving again MUST show "Already approved by you" and never an error. A requester, or someone without permission, MUST instead get a clear explanation that their approval did not count.
- **FR-034**: Removing the approval requirement or lowering the quorum MUST require `alert.actions:approve` in addition to permission to edit the action. This applies to every way of managing actions.
- **FR-035**: Approvers MUST be notified of pending runs through a contact point chosen on the action, with **Approve** and **Reject** buttons that open the run page. The decision MUST be made there, after login. If no contact point is chosen, pending runs are only shown in Grafana and the editor says so.

#### Grafana actions

- **FR-036**: Grafana actions MUST offer *Create silence*, *Add annotation*, *Pause rule* and *Grafana API request* (method, path and body template).
- **FR-037**: Grafana actions MUST run as a per-org **Alerting actions** service account (`sa-alerting-actions`), created on first use, so that they do not depend on their author's account.
- **FR-038**: That service account MUST NOT hold the Admin role. By default it MUST hold only what the built-in operations need. Org admins MAY grant it further permissions for *Grafana API request* actions.
- **FR-039**: Built-in operations MUST affect only the rule and alert instance that triggered the run. A silence created by one MUST be limited to that rule's alerts.
- **FR-040**: Creating, editing and testing *Grafana API request* actions MUST be limited to org admins, through every interface. Editors can attach and run them as published.
- **FR-041**: *Grafana API request* MUST go through Grafana's normal authorization as the service account, stay within the org, and be refused for managing users, teams' membership, roles, permissions, service accounts, credentials or authentication settings, and for creating, running or approving response actions.

#### Response buttons and links

- **FR-042**: Slack (both contact point flavours), Microsoft Teams and email notifications for a rule with at least one attachment MUST include **Acknowledge**, **Silence 1h / 4h / 24h** and one **Run: \<action\>** per manual action. Webhook notifications MUST carry the same links per alert in a `responseLinks` object (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action>`).
- **FR-043**: When a notification covers several alerts, buttons MUST be shown per alert for up to 5 firing alerts, with a link to Grafana for the rest. Size limits of a chat or email service MUST lead to fewer buttons, never to a lost notification.
- **FR-044**: *Acknowledge* and *Silence* MUST work without a Grafana login. *Run*, *Approve* and *Reject* MUST require login and the usual permissions; a link MUST grant no authority for them.
- **FR-045**: Opening a link MUST NOT change anything. The confirmation page MUST show the alert's name, the operation and, for silences, the full matchers and duration, and MUST require an explicit confirmation. It MUST show no other alert or org data to people without a session and MUST NOT be embeddable in other sites.
- **FR-046**: A link's signature MUST cover the org, rule, alert instance, operation, expiry and every parameter (`duration`, `scope`, `matchers`, `comment`). A link with any changed, added, removed or duplicated element MUST be refused, both on the page and on confirmation.
- **FR-047**: Links MUST expire after a period set by the operator (default 7 days) and stay valid for that whole period across all replicas, restarts and key rotation. Expired links MUST lead to the same operation in Grafana behind a normal login. Links MUST stop working when the rule is deleted.
- **FR-048**: Links MUST support silence scope `instance` (default; the alert instance's exact labels), `rule` (all alerts of the rule) and `labels` (the given matchers). Duration defaults to 1 hour and MUST NOT exceed a maximum set by the operator (default 24 hours).
- **FR-049**: A `labels` silence MUST have at least one matcher that cannot match an empty value, and its matchers MUST match the alert the link was issued for. Otherwise no link is produced.
- **FR-050**: Template authors MUST be able to add response links with `responseLink`, passing the operation and its parameters, including values from the alert. Invalid parameters MUST be shown in the template preview and MUST NOT prevent delivery. Preview links MUST NOT be usable.
- **FR-051**: Confirming a link again while an equivalent silence or acknowledgement is active MUST NOT create a duplicate.
- **FR-052**: Acknowledgements and link silences MUST appear on the instance timeline with time and origin. A name is recorded as verified only if the person has a Grafana session; an optional name typed on the page MUST be shown as plain text and marked unverified.
- **FR-053**: Where the contact point can post follow-ups to the original message, Grafana MUST post the outcome in its thread (for example "Silenced for 4h by jonas (unverified)"). User-given text MUST NOT trigger mentions or formatting. Otherwise the outcome is shown on the confirmation page and timeline only.
- **FR-054**: Org admins MUST be able to turn response links off for their org. New notifications then have no buttons and all existing links MUST be refused immediately.
- **FR-055**: The confirmation endpoint MUST limit request rates per client. Usable links MUST NOT be written to Grafana's logs or passed to third parties by the confirmation page.

#### Run history

- **FR-056**: Every run MUST record action, rule, alert instance, trigger (automatic, manual, link or test), requester, approvals and rejections, the request as sent (method, final URL, headers, body), attempts, response status and headers, the first 4 KiB of the response body, duration, state and error.
- **FR-057**: Secure values MUST be redacted in records before they are stored, including where the destination echoes them back. Credential-bearing response headers (such as cookies) and well-known credential request headers (such as `Authorization`) MUST be redacted even if not marked secure.
- **FR-058**: Runs MUST appear on the instance timeline, on the rule's **Runs** tab and under **Alerting → Response actions → Runs**, filterable by rule, action and state.
- **FR-059**: Reading runs, in lists and individually, MUST require `alert.rules:read` on the rule's current folder. Runs not tied to an existing rule (sample-data tests, deleted rules) MUST be visible only to org admins and, for tests, the person who ran them.
- **FR-060**: **Copy as curl** MUST reproduce the request as sent, with named placeholders for redacted values, and be safe to paste into a shell whatever the alert's values contain.
- **FR-061**: Run records and their approvals MUST be kept for 30 days by default, set by the operator, and then deleted.
- **FR-062**: All content from alerts, destinations or link users MUST be displayed as inert text.

#### Permissions, rollout and operations

- **FR-063**: `alert.actions:read` MUST be granted to Viewers, Editors and Admins, `alert.actions:write` to Editors and Admins, and `alert.actions:approve` to Admins, grantable to users and teams. Fixed roles `fixed:alerting.actions:reader`, `:writer` and `:approver` MUST carry them. All checks MUST be enforced by the server.
- **FR-064**: The library is org-wide. Anyone who can edit a rule MUST be able to attach any library action to it, subject to FR-009.
- **FR-065**: The feature MUST be controlled by the toggle `alertingResponseActions` (off by default in 13.3, on from 13.5) and an operator setting. When either is off, nothing executes, no links are issued or accepted, and stored definitions are kept.
- **FR-066**: Operators MUST be able to set enablement, run retention, the run cap, link validity, maximum link silence duration and destination rules in the `[unified_alerting.response_actions]` configuration section.
- **FR-067**: Grafana MUST expose metrics for runs (by type, trigger, state), run duration (by type), approvals (by decision) and link uses (by operation), under the names in PRD §12. It MUST write one info log line per run with org, rule, action, run, trigger, state and duration, without request or response content.
- **FR-068**: Usage statistics MUST include the number of actions per type, attachments per mode and share of runs from links.
- **FR-069**: Documentation MUST cover the feature with recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, and explain that a response link lets anyone who has it acknowledge or silence that alert until it expires.

### Key Entities *(include if feature involves data)*

- **Action**: a reusable definition in an org's library: type, settings, inputs, secure values, allowed hosts, retry choice, approval requirement and quorum, approval contact point, author and change times.
- **Attachment**: the link between a rule and an action: mode, run on resolve, input values. Part of the rule.
- **Firing episode**: the time from an alert instance entering *Alerting* until it returns to *Normal*. The unit for "once per incident".
- **Run**: one execution, or attempted execution, of an action for an alert instance. States: pending approval, approved, running, succeeded, failed, rejected, cancelled, expired. Holds the fixed request and the outcome.
- **Approval**: one user's decision on one run: approve or reject, where from and when. At most one per user and run.
- **Acknowledgement**: a record on an alert instance's timeline that someone has seen it, with origin and verified or unverified actor.
- **Response link**: a signed, expiring permission to do one exact operation on one alert instance. For acknowledge and silence, whoever has it can use it.
- **Alerting actions service account**: the per-org identity Grafana actions run as.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a three-replica deployment, 1,000 firing episodes with an automatic action produce exactly 1,000 runs, with no duplicates.
- **SC-002**: 95% of automatic runs without approval start within 10 seconds of the alert firing, while the org is below its run cap.
- **SC-003**: A person without a Grafana account can silence an alert from a chat message in under 30 seconds and at most two presses (button and confirm).
- **SC-004**: A first-time author can create, test and attach an HTTP action in under 10 minutes using the documentation.
- **SC-005**: In testing, no run needing approval executes with fewer distinct eligible approvers than its quorum, or more than once, including 1,000 trials with simultaneous approvals.
- **SC-006**: No secure value appears in any page, API response, export, run record, log or curl command across the full test suite, including destinations that echo the request.
- **SC-007**: 100% of altered, expired and cross-org links in testing are refused with no change made.
- **SC-008**: With every action destination unresponsive, rule evaluation and notification delivery times stay within 5% of those without the feature in use.
- **SC-009**: In 90% of failed runs, the author can find the cause from the run page alone, as measured in the design-partner preview.
- **SC-010**: Support tickets about double-fired webhooks, passing labels to automation tools and seeing what was sent fall by 50% within two quarters of general availability, from a baseline of 612 per two quarters.

## Assumptions

### Deviations from the PRD

These choices differ from the PRD's wording. The PRD's own goals, or the safety of its users, could not be met otherwise. **They should be confirmed by the PRD owner and the Access Control reviewers.**

| # | PRD | This specification | Reason |
|---|-----|--------------------|--------|
| D1 | §8: manual run needs `alert.instances:read` | Needs `alert.rules:write` on the rule's folder (FR-023) | Viewers hold the read permission, which contradicts G5. In this repository it is also granted org-wide, not per folder. |
| D2 | §6.5: signature covers the alert reference and operation only | Signature covers every parameter and an expiry (FR-046) | Otherwise anyone with a "Silence 1h" link could silence any alerts in the org for any time, without logging in. |
| D3 | §6.5: links work as long as the rule exists | 7 days by default, configurable; then the same step behind a login (FR-047) | A permanent, login-free permission cannot be contained once a message is forwarded or leaked. Scrolling back to an older thread still works through the login route. |
| D4 | §6.4: service account has the Admin role | Least privilege, extended by admins; API requests authored by org admins only (FR-038 to FR-041) | Editors can write actions, so an Admin identity would give every Editor admin rights. Actions still outlive their authors. |
| D5 | FR-17, FR-19: request "exactly as sent" | Secure values and credentials redacted (FR-057, FR-060) | Viewers can read runs. Without redaction the record would undo PRD FR-4. |
| D6 | §6.2: look for an existing run, then insert | Atomic claim, distinguishing firing from resolve (FR-020) | Replicas see the transition simultaneously, so both could find no run and execute. With the PRD's key a resolve run would also be taken for a duplicate of the firing run. |
| D7 | §6.6: insert, then count approvals | One approval per user and one execution guaranteed under concurrency (FR-028, FR-029) | A double press could count as two people, or two final approvals could execute twice, contradicting G3. |
| D8 | §10: Editors can edit and test all actions | Weakening approval needs the approve permission; tests of such actions need approval; the reviewed request is fixed (FR-027, FR-030, FR-034) | Otherwise one Editor could bypass approval, contradicting G3. |
| D9 | FR-3, §6.3: any templated URL, redirects followed | Allowed hosts, blocked address ranges, checks on every redirect, re-entry of secrets when the destination changes (FR-005, FR-007, FR-012 to FR-014) | Alert labels come from monitored systems, and responses are shown to users. Tokens and internal services would be exposed. §4.1 and §4.2 still work. |
| D10 | §4.4: thread shows "by @jonas" | Name is optional and marked unverified; thread reply only where the contact point supports it (FR-052, FR-053) | A link button does not tell Grafana who pressed it, and incoming webhooks cannot reply in a thread. |

### Decisions on PRD open questions

- No preset gallery in public preview; documented recipes cover the need. To be reconsidered for GA.
- Teams uses buttons that open a link. In-chat execution is out of scope.
- Run on resolve is off by default for every action type. A paused rule is no longer evaluated, so it could not resolve and un-pause itself.
- The last run status is shown on the rule's detail page only, not in the rule list.

### Other decisions

- G2 says "every notification" while PRD FR-13 says "rules with Response Actions". The narrower FR-13 applies. Templates can add acknowledge and silence links for any Grafana-managed rule.
- *Acknowledge* is a record on the timeline. It does not stop notifications or change alert state.
- Automatic runs have no human requester, so any approver is eligible.
- Someone running a manual action may adjust its input values before confirming. The values used are recorded and shown to approvers.
- An org-wide library means a rule author can attach another team's action, as the PRD intends. Authors of risky actions are expected to require approval.
- An Editor can point an existing action with a stored token at a different path on the same host. This follows from giving Editors write access to the library; changes are recorded (FR-011).
- Input values and non-secure headers are visible to anyone who can read the rule, so the editor warns against putting secrets there.
- The template example in PRD §4.4 nests template delimiters inside a quoted string, which the template language does not expand. Documentation will show an equivalent working form.
- Tessellate Games is listed as a Grafana Cloud customer, but PRD §4.2 describes Grafana running in their cluster. In-cluster destinations work only where Grafana has network access to them. Reaching private networks from Grafana Cloud is out of scope, and Cloud operators are expected to deny private addresses.
- Numeric targets in Success Criteria not taken from the PRD are proposals to be confirmed at the preview walkthrough.

### Scope boundaries

- Out of scope: running scripts on the Grafana server, data-source-managed rules, escalation and paging, AI suggestions.
- The Terraform provider resources live in another repository. This feature delivers the interfaces they need.
- Backend and frontend changes ship as separate pull requests, following repository rules.

### Dependencies

- People using chat buttons can reach Grafana's external address from their device, and that address is configured correctly.
- The existing notification sending code in this repository supports only POST and PUT, has a fixed 30-second limit and does not return the response. Planning must account for this; it cannot be reused unchanged.
- The existing signing keys rotate monthly and expire. Planning must ensure that FR-047 holds across rotation and that link signing is kept separate from other uses of the keys.
- Reuses existing alert state transitions, contact points, silences, secret storage, access control, provisioning and instance timeline.
