# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Alert Response Actions PRD (rev 5, 2026-12-07, epic ALERT-4127): let a team define the actions that fix their alerts once in an org-wide action library, attach them to Grafana-managed alert rules, and run them automatically or with one click from Grafana, Slack, Microsoft Teams or email, with an optional approval step, response buttons (acknowledge, silence, run) on notifications, and a full record of what ran."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a fix automatically when an alert fires (Priority: P1)

An action author on the platform team creates an "HTTP request" action in the org's action library (for example, "Restart ingestion worker", which launches a job in the team's automation tool). The request's address, headers and body are templates filled in from the alert that fired; the credential header is marked secure. The author tests the action against a recent alert instance and sees the automation tool's answer. A rule author then attaches the action to an alert rule in **Automatic** mode. The next time an instance of that rule starts firing, the action runs once for that instance, and the run appears on the alert instance's timeline.

**Why this priority**: This is the core of the feature and the main customer pain (double-fired webhooks, no way to pass alert data to the job). Everything else builds on the library, the attachment and the executor.

**Independent Test**: Create an HTTP action pointing at a test receiver, attach it in Automatic mode to a rule, make the rule fire for one instance, and confirm the receiver got exactly one request carrying that instance's labels, however long the rule keeps firing.

**Acceptance Scenarios**:

1. **Given** an HTTP action with a secure `Authorization` header, **When** anyone reads the action afterwards (UI or API), **Then** the header's value is never shown; only an indication that a secure value is set.
2. **Given** an action attached in Automatic mode, **When** an alert instance moves from not firing to firing, **Then** the action runs exactly once for that instance and that firing episode, even though the rule is evaluated many more times while firing.
3. **Given** a deployment with several replicas that all evaluate the same rule, **When** an instance starts firing, **Then** the target receives one request, not one per replica.
4. **Given** an attachment with "also run on resolve" switched on, **When** the instance returns to normal, **Then** the action runs once more for the resolve, and not otherwise.
5. **Given** an automatic run that fails with a network error or a server-side error from the target, **When** the failure happens, **Then** the run is retried at most twice with increasing delays and the final outcome is recorded.
6. **Given** an action whose address is built from alert labels, **When** a label value contains characters that would change where the request goes (another host, another port, extra path or query), **Then** the request is not sent and the run is recorded as failed with a clear reason.
7. **Given** an action author pressing **Test** with a real alert instance they are allowed to see, **When** the test completes, **Then** they see the response status, headers and body, and the run is recorded as a test.

---

### User Story 2 - Acknowledge and silence from the notification (Priority: P1)

An alert notification arrives in Slack, Microsoft Teams or email with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. A responder — possibly NOC staff with no Grafana account — presses **Silence 4h**. A small confirmation page opens showing exactly what will be silenced and for how long; they press **Confirm** and the silence exists. Nothing happens until Confirm is pressed.

**Why this priority**: "Silence from Slack" is the top ask from the design partners and the second most requested alerting feature. It is also the part of the feature that works without a Grafana login, so its limits must be right from the first release.

**Independent Test**: Send a notification for a firing rule to a chat channel, press **Silence 4h** in a browser with no Grafana session, confirm, and check that a 4-hour silence for that alert instance exists and is marked as created from a response link.

**Acceptance Scenarios**:

1. **Given** a notification with response buttons, **When** a chat application pre-fetches the button's address or a person merely opens it, **Then** nothing is acknowledged or silenced.
2. **Given** a responder without a Grafana account, **When** they open **Silence 4h** and press **Confirm**, **Then** a silence for that alert instance lasting 4 hours is created, and it is recorded as created through a response link with the responder's self-declared name marked as unverified.
3. **Given** a response link, **When** anyone changes any part of it (the alert it refers to, the operation, the duration, the scope, the matchers or the comment), **Then** Grafana refuses it and nothing is created.
4. **Given** a response link older than its validity period, or a link for a rule that no longer exists, **When** it is confirmed, **Then** Grafana refuses it with a message explaining that the link has expired and how to respond in Grafana instead.
5. **Given** an org admin has turned response links off for the org, **When** a link from an earlier message is confirmed, **Then** Grafana refuses it, and new notifications no longer carry the buttons.
6. **Given** a responder presses **Acknowledge** and confirms, **When** the alert instance timeline is viewed, **Then** it shows the acknowledgement with who made it and when.
7. **Given** the same silence link is confirmed twice, **When** the second confirmation arrives, **Then** no second silence is created and the page says the alert is already silenced.

---

### User Story 3 - Run an action on demand (Priority: P2)

A responder looking at a firing alert instance in Grafana opens its **Run action** menu and runs one of the actions the rule author attached in **Manual** mode. The same choice is offered as a **Run: \<action\>** button on the notification, which takes the responder into Grafana to log in and confirm.

**Why this priority**: Manual runs cover the fixes teams do not want to fully automate. They depend on the library and executor from Story 1.

**Independent Test**: Attach an action in Manual mode, make the rule fire, run the action from the instance's menu as an Editor and confirm one request reaches the target; repeat as a Viewer and confirm the option is not offered and a direct request is refused.

**Acceptance Scenarios**:

1. **Given** a firing instance of a rule with a Manual action, **When** a user who may run actions in the rule's folder chooses it from **Run action** and confirms, **Then** the action runs with the inputs the rule author set and the run is recorded with that user as requester.
2. **Given** a Viewer who can see the instance, **When** they look at the instance, **Then** they can see the actions and past runs but cannot start a run by any route.
3. **Given** an action that exists in the library but is not attached to the rule, **When** anyone asks to run it for that rule's instance, **Then** the request is refused.
4. **Given** a **Run: \<action\>** button on a notification, **When** a person presses it, **Then** they must log in to Grafana, hold the permission to run, and confirm on a Grafana page before anything runs.

---

### User Story 4 - Require approval for risky actions (Priority: P2)

An action that changes production (for example, "Roll back payments-api") is marked **Requires approval** with a quorum of 2. Whenever it is asked to run, the run waits as *Pending approval* and the approvers are notified. When two different approvers — neither of them the requester — have approved, the action runs once, and the approvers see the result.

**Why this priority**: This is what makes the feature usable for production changes in regulated customers. It builds on Stories 1 and 3.

**Independent Test**: Mark an action as requiring a quorum of 2, request a run, and verify that it does not run on the requester's own approval, does not run after one approval, runs exactly once after a second different approver approves, and never runs if rejected or left for more than 2 hours.

**Acceptance Scenarios**:

1. **Given** an action with quorum 2 and a pending run, **When** the requester tries to approve it, **Then** the approval is refused with an explanation and does not count.
2. **Given** a pending run with one approval, **When** the same approver presses **Approve** again (in chat and then in Grafana, or twice), **Then** they see "Already approved by you", no error, and the count stays at one.
3. **Given** a pending run one approval short of quorum, **When** two approvers approve at the same moment on different replicas, **Then** the action executes exactly once.
4. **Given** a pending run, **When** an approver rejects it, **Then** the run becomes *Rejected* and can never execute.
5. **Given** a pending run older than 2 hours, **When** someone tries to approve it, **Then** it is *Expired* and does not execute.
6. **Given** a pending run, **When** the action, or the rule's attachment of it, is changed or removed before quorum, **Then** the pending run is cancelled and a new request is needed.
7. **Given** a user who can edit actions but is not an approver, **When** they try to switch off **Requires approval**, lower the quorum, or otherwise change an action that requires approval, **Then** the change is refused.
8. **Given** an approver looking at a pending run, **When** they open it, **Then** they see who asked, for which alert, and the request that will be sent (with secure values hidden) before deciding.

---

### User Story 5 - See exactly what ran (Priority: P2)

A run fails. The action author opens the run and sees the request Grafana sent (method, final address, headers, body) next to the response, finds the mistake in the template, and uses **Copy as curl** to reproduce the request from a terminal. Everyone who can read the rule — Viewers included — can follow the same record on the alert instance timeline, the rule's **Runs** tab and the org-wide **Runs** page.

**Why this priority**: Visibility is one of the main gaps of today's webhook workaround and is required for change-management records, but it adds value only once runs exist.

**Independent Test**: Trigger a run that the target answers with a client error, open the run as a Viewer of the rule's folder, and confirm the request and response are shown with every secure value hidden, both on screen and in the copied command.

**Acceptance Scenarios**:

1. **Given** a finished run, **When** a user who can read the rule opens it, **Then** they see the action, rule, alert instance, trigger, requester, approvals, request, response status, response headers, the first 4 KiB of the response body, duration and any error.
2. **Given** a run of an action with secure headers, **When** the run is viewed or copied as curl by anyone, **Then** secure values are replaced by a placeholder and cannot be recovered from the record.
3. **Given** a user without access to the rule's folder, **When** they list runs or open a run by its identifier, **Then** runs of that rule are not shown to them.
4. **Given** a run record older than the retention period (30 days by default), **When** retention is applied, **Then** the record is removed.

---

### User Story 6 - Perform an operation in Grafana itself (Priority: P3)

An action author creates a **Grafana** action that performs a built-in operation — create a silence, add an annotation, pause the rule — and attaches it to rules. The action keeps working when its author changes team or leaves, because it does not depend on a personal credential. Org admins can additionally define a free-form **Grafana API request** action for operations the built-ins do not cover.

**Why this priority**: Valuable, but the HTTP action already covers the main customer scenarios, and this story carries the most access-control design work.

**Independent Test**: Attach a "Pause rule" action in Automatic mode, make the rule fire, confirm the rule is paused and the run is recorded; then delete the author's user account and confirm the action still works on the next firing.

**Acceptance Scenarios**:

1. **Given** a "Pause rule" or "Create silence" action attached to a rule, **When** it runs, **Then** it affects only the rule (or alert instance) that triggered it.
2. **Given** an Editor who is not an org admin, **When** they try to create or change a "Grafana API request" action, **Then** it is refused.
3. **Given** a "Grafana API request" action, **When** its request targets user, team, role, permission, service-account, credential, authentication or server-administration management, or the response-actions feature itself, **Then** the request is not performed and the run fails with a clear reason.
4. **Given** the person who created a Grafana action has been removed from the org, **When** the action is triggered, **Then** it still runs.

---

### User Story 7 - Offer team-specific response buttons in custom templates (Priority: P3)

A notification template author adds their own response buttons to a custom template with the `responseLink` template function, choosing the operation and its parameters — for example a "Silence region 8h" button that silences the firing rule for the alert's region.

**Why this priority**: A refinement of Story 2 for teams with custom templates.

**Independent Test**: Add a `responseLink` silence button with custom matchers and duration to a template, preview it against sample data, send a real notification, confirm the link, and check the created silence has exactly the matchers and duration the template specified.

**Acceptance Scenarios**:

1. **Given** a template using `responseLink` with `scope`, `matchers`, `duration` and `comment`, **When** the notification is rendered, **Then** the link produces exactly that silence when confirmed and cannot be altered afterwards to produce a different one.
2. **Given** a matcher built from an alert label value, **When** the label value contains characters that would add or change matchers, **Then** the value is treated as a plain value and the matcher list keeps the shape the template author wrote.
3. **Given** a template with an unknown operation or parameter, or a duration above the allowed maximum, **When** it is previewed or saved, **Then** the author sees a clear error.
4. **Given** the template preview, **When** the author previews a template with `responseLink`, **Then** links are rendered against sample data and are not usable to perform a real response.

---

### Edge Cases

- **Flapping alerts**: an instance that fires, resolves and fires again starts a new episode; each episode triggers its automatic actions once. The per-org execution cap bounds the total.
- **Execution cap reached**: runs beyond the per-org per-minute cap are not executed and are recorded as failed with the reason "rate limit", so nothing is silently dropped.
- **Missing label or input**: when a template refers to a label, annotation or input that is absent, it renders as empty and the rendered request is still validated; a required input with no value blocks saving the attachment.
- **Grouped notifications**: a notification that groups several alert instances shows response buttons per instance for the first few instances and a link to Grafana for the rest, so every button refers to exactly one alert instance.
- **Action deleted while in use**: an action attached to one or more rules cannot be deleted until it is detached; the refusal says how many rules use it.
- **Action or attachment changed while a run is pending approval**: the pending run is cancelled.
- **Instance no longer firing when a manual run or approval arrives**: a manual run can only be requested for an instance that currently exists for the rule; an approved run for an instance that has since resolved still executes (the approvers approved that specific request), and the record shows the instance had resolved.
- **Approver loses the permission between approving and quorum**: approvals are counted as valid at the time they were given; a person without the permission at the time they press Approve is refused.
- **Automatic run of an approval-required action with no approvers available**: the run expires after 2 hours and is recorded as *Expired*.
- **Target answers with a redirect**: redirects are followed up to a small limit; each hop must pass the same destination rules as the original address, and secure headers are not forwarded to a different host.
- **Target is slow or returns a large body**: the request is abandoned at the action's timeout; only the first 4 KiB of the body is kept.
- **Response contains credentials**: credential-carrying response headers (for example cookies) are hidden in the run record; if the response body echoes one of the action's secure values, it is hidden there too.
- **Feature switched off after use**: no actions run, buttons are no longer rendered, existing links are refused; stored actions, attachments and run history are kept.
- **Rule moved to another folder**: run visibility follows the rule's current folder.
- **Rule managed by provisioning or the API**: attachments made through those channels are validated the same way as in the rule editor.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have its own action library. An action MUST have a name, a description, a type (HTTP request or Grafana), a list of inputs (name, type, default value, required or not) and type-specific settings. Actions MUST never be visible or usable from another org.
- **FR-002**: An HTTP request action MUST have a method, an address, headers, a body, accepted status codes (default: any 2xx) and a timeout (default 10 seconds, maximum 60 seconds). Any header MUST be markable as secure.
- **FR-003**: The address, header values and body MUST be templates in the notification template language, able to use the alert instance's labels, annotations and values, the rule's identifier and title, the attachment's inputs and Grafana's external address.
- **FR-004**: Values inserted into a template from an alert or from inputs MUST NOT be able to change the structure of the request: in the address they cannot change the scheme, host, port, or add path segments or query parameters beyond the place where they are inserted; in headers they cannot add lines; in a structured body (for example JSON) they are inserted as properly encoded values.
- **FR-005**: An action whose address has a templated host MUST declare the hosts it is allowed to call (exact names or a pattern such as "any name under `svc.cluster.local`"). After rendering and before sending, the final host MUST be checked against that declaration, and the request MUST NOT be sent if it does not match.
- **FR-006**: The instance operator MUST be able to restrict which destinations actions may call (allow and deny lists). Regardless of configuration, actions MUST NOT call the Grafana server's own loopback addresses or link-local addresses (including cloud instance-metadata endpoints). The check MUST apply to the address actually connected to, not only to the name written in the action.
- **FR-007**: Redirects MUST be followed up to a fixed small limit. Every redirect target MUST pass FR-005 and FR-006, and secure header values MUST NOT be sent to a host other than the one the action addressed.
- **FR-008**: Secure header values MUST be encrypted at rest in the same way contact-point secure settings are, MUST be write-only, and MUST never be returned by any read, list, export, test result, run record or log; an indication that a value is set is returned in their place.
- **FR-009**: When the address or allowed hosts of an action with secure headers are changed, the secure values MUST be re-entered; previously stored secure values MUST NOT be sent to the new destination.
- **FR-010**: Grafana actions MUST offer the built-in operations *Create silence*, *Add annotation* and *Pause rule*, and a *Grafana API request* operation (method, path and body template).
- **FR-011**: Grafana actions MUST run under a dedicated, non-personal identity belonging to the org, so that they keep working when their author changes team, loses access or leaves. That identity MUST hold only the access needed for the operations in FR-010 — not a general administrative role — and MUST NOT be usable to log in or by anything other than Response Actions.
- **FR-012**: Built-in Grafana operations MUST be confined to what triggered them: *Pause rule* pauses the triggering rule; *Create silence* always includes the triggering rule among its matchers; *Add annotation* annotates the triggering rule's alert history or its linked dashboard panel.
- **FR-013**: *Grafana API request* actions MUST be creatable and editable only by org admins. They MUST NOT be able to reach management of users, teams, roles, permissions, service accounts, credentials, authentication settings, server administration or the Response Actions feature itself, and MUST NOT be able to reach another org.
- **FR-014**: **Test** in the action editor MUST render the action against a sample alert instance or a real instance the author is allowed to see, send it through the same execution path as real runs (same destination rules, same limits), and show the response status, headers and body. Tests MUST be recorded as test runs and MUST count towards the execution cap.
- **FR-015**: For an action that requires approval, **Test** MUST show the rendered request without sending it, so that Test cannot be used to run the action without approval.

#### Attaching actions to rules

- **FR-016**: The rule editor MUST have a **Response actions** step where a rule author picks any action from the org library, fills in its inputs, and chooses **Automatic** (runs when an alert instance starts firing) or **Manual** (runs when someone asks). Either mode can additionally run on resolve; this is off by default.
- **FR-017**: Attaching, changing or detaching an action MUST require permission to edit the rule and to read the action library. Inputs MUST be validated against the action's declared inputs (required values present, types correct, no undeclared inputs). The same rules MUST apply whether the rule is changed in the editor, through the API or through provisioning.
- **FR-018**: An automatic action MUST run exactly once per alert instance per firing episode, however many times the rule is evaluated while firing and however many replicas evaluate it at the same time. This MUST be a guarantee, not a best effort that can fail under simultaneous evaluation.
- **FR-019**: An attachment with run-on-resolve MUST run once when the firing episode ends.
- **FR-020**: Automatic runs that fail with a network error or a server-side error MUST be retried at most twice with increasing delay. Client-side errors and destination-rule refusals MUST NOT be retried. Manual and test runs are not retried.
- **FR-021**: A manual action MUST be runnable from the alert instance's **Run action** menu in the alert list and the instance view, and from the **Run** button on notifications.
- **FR-022**: Starting a manual run MUST require a dedicated "run actions" permission on the rule's folder, in addition to being able to see the alert instance. Being able to see the instance is not sufficient.
- **FR-023**: A manual run MUST be accepted only for an action that is attached in Manual mode to that rule and for an alert instance that currently exists for that rule. It MUST use the inputs set by the rule author on the attachment; the requester cannot replace them.
- **FR-024**: Executions MUST be capped per org per minute (default 60, set by the instance operator). Runs over the cap are recorded as failed with that reason.
- **FR-025**: An action that is attached to any rule MUST NOT be deletable until detached.

#### Approvals

- **FR-026**: An action MUST be markable **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action — automatic, manual or from a notification button — MUST wait in *Pending approval* and MUST NOT execute before quorum is reached.
- **FR-027**: An approval MUST count only if, at the moment it is given, the approver is logged in, holds the approval permission, is not the requester of the run, and has not already approved that run. Quorum is the number of *different* people whose approvals count.
- **FR-028**: For automatic runs, the person who last attached or changed that attachment on the rule is treated as the requester and cannot approve.
- **FR-029**: When quorum is reached the run MUST execute exactly once, including when approvals arrive at the same time on different replicas. A run MUST never execute with fewer counted approvals than its quorum.
- **FR-030**: Approving MUST be forgiving: a repeated approval by the same person, from any place, shows "Already approved by you", is not an error and does not add to the count.
- **FR-031**: A holder of the approval permission MUST be able to reject a pending run; one rejection makes the run *Rejected* for good. The requester MUST be able to withdraw their own pending run.
- **FR-032**: A pending run MUST expire 2 hours after it was requested and MUST NOT execute afterwards.
- **FR-033**: An approval applies to the request as it stood when the run was requested. If the action, or the rule's attachment of it, is changed or removed while a run is pending, the run MUST be cancelled. The approver MUST be shown the requester, the alert instance and the request that will be sent (secure values hidden) before deciding.
- **FR-034**: Switching off **Requires approval**, lowering the quorum, or changing or deleting an action that requires approval MUST itself require the approval permission, so that the approval step cannot be removed by someone who is not an approver.
- **FR-035**: When a run becomes *Pending approval*, approvers MUST be notified through the contact point configured on the action, with **Approve** and **Reject** buttons that lead into Grafana, where the approver logs in and confirms. Opening such a button's address alone MUST NOT record a decision.

#### Response buttons and links

- **FR-036**: Slack (bot-token and incoming-webhook), Microsoft Teams and email notifications for a rule with response actions MUST carry **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, and one **Run: \<action\>** per Manual action on the rule. The webhook contact-point payload MUST carry the same links in a `responseLinks` object.
- **FR-037**: Each response link MUST be protected against tampering in full: the org, rule, alert instance, operation, every parameter (duration, scope, matchers, comment) and the link's expiry. A link in which any of these has been altered, added or removed MUST be refused and MUST have no effect.
- **FR-038**: Opening a response link MUST have no effect; the response happens only when the person presses **Confirm** on a Grafana page that states, as plain text, exactly what will happen (operation, what is matched, duration).
- **FR-039**: **Acknowledge** and **Silence** MUST work from the link without a Grafana login. No other operation may be performed without a login.
- **FR-040**: Links that work without a login MUST stop working after a validity period (default 7 days from the notification, set by the instance operator), when the rule no longer exists, when the feature is off, or when the org admin has turned response links off.
- **FR-041**: A silence created from a link has one of three scopes: `instance` (default; the alert instance's labels), `rule` (every instance of the rule), or `labels` (the matchers given in the link). In every scope the silence MUST be limited to the rule the link was issued for. The duration comes from the link, defaults to 1 hour, and MUST NOT exceed a maximum (default 24 hours, set by the instance operator).
- **FR-042**: Acknowledgements and silences made through a link without a login MUST be recorded as made "via response link", with any name the person supplies shown as unverified; they MUST NOT be attributed to a Grafana user. When the person is logged in, their Grafana identity is recorded instead. Silences created this way MUST be identifiable as such in the silence list so they can be found and removed.
- **FR-043**: Confirming the same link more than once MUST NOT create duplicate silences or acknowledgements. Use of links without a login MUST be rate-limited.
- **FR-044**: **Run** and **Approve**/**Reject** buttons MUST lead only to pages of the same Grafana instance, MUST require login and the corresponding permission, and MUST require an explicit confirmation there.
- **FR-045**: Notification template authors MUST be able to place response links in their templates with `responseLink`, giving the operation and its parameters (`duration`, `scope`, `matchers`, `comment`). A link always refers to the alert being rendered; a template cannot produce a link for a different rule or org. Alert data used inside a parameter is treated as a value and cannot add matchers or parameters. Invalid operations, parameters or durations are reported as errors in preview and on save.
- **FR-046**: The template preview MUST render response links against sample data; those links MUST NOT be usable.
- **FR-047**: Where the contact point allows Grafana to post a follow-up, the notification's thread MUST show the response (for example "Silenced for 4h by …"), with the same unverified marking as FR-042.
- **FR-048**: An org admin MUST be able to turn response buttons and links off for the org in the alerting settings; from then on new notifications carry no buttons and existing links are refused.

#### Run history

- **FR-049**: Every run MUST have a record: action, rule, alert instance, trigger (automatic, manual, link or test), requester, approvals and rejections with who and when, the request as sent (method, final address, headers, body), response status, response headers, the first 4 KiB of the response body, each retry, duration and error.
- **FR-050**: In run records, secure header values MUST be replaced by a placeholder before the record is stored. Credential-carrying response headers MUST be hidden, and any of the action's secure values that appear in the response MUST be hidden.
- **FR-051**: Runs MUST appear on the alert instance timeline, on the rule's **Runs** tab, and on the org-wide **Runs** page, which can be filtered by rule, action and state.
- **FR-052**: A run MUST be visible to anyone who can read its rule, and to nobody who cannot. Lists MUST contain only runs of rules the viewer can read. Test runs that are not tied to a rule are visible to those who can edit actions.
- **FR-053**: **Copy as curl** MUST reproduce the request as sent, with secure values replaced by placeholders the user fills in.
- **FR-054**: Run records MUST be kept for 30 days by default (set by the instance operator) and then removed. Users MUST NOT be able to edit or delete run records, approvals or acknowledgements.

#### Permissions, rollout and operations

- **FR-055**: Access MUST be governed by four permissions with these defaults: read the library and action settings — Viewer, Editor, Admin; create, edit, test and delete actions — Editor, Admin; run manual actions — Editor, Admin (per folder); approve and reject — Admin only, grantable to users and teams. Fixed roles for reader, writer and approver MUST exist for custom role setups, with running grantable separately.
- **FR-056**: Viewers MUST be able to see actions, runs and results, and MUST NOT be able to run, approve, test, create, edit or delete actions.
- **FR-057**: The feature MUST be behind the feature toggle `alertingResponseActions`, off by default in the public preview and on by default at general availability. The instance operator MUST be able to disable it, and to set the run-history retention, the per-org execution cap, the destination restrictions, the link validity period and the maximum link-silence duration.
- **FR-058**: The feature MUST work in high-availability deployments without any new infrastructure or coordination service; every replica keeps evaluating rules as today, and any replica can serve any request.
- **FR-059**: Rule attachments MUST be manageable through the existing rule management channels (rule editor, rule APIs, file provisioning, and thereby Terraform), and actions through an API suitable for a Terraform resource.
- **FR-060**: Operators MUST get counts of runs (by type, trigger and final state), run durations (by type), approval decisions and response-link uses (by operation), one informational log line per run (org, rule, action, run, trigger, state, duration), and anonymous usage statistics (actions per type, attachments per mode, share of runs from links). Logs and metrics MUST NOT contain secure values, request bodies or link signatures.
- **FR-061**: User documentation MUST cover the feature, including how its access model works, and recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes.

### Key Entities

- **Action**: A reusable definition in an org's library: name, description, type, inputs, type-specific settings (request template or Grafana operation), allowed hosts, secure values (write-only), whether approval is required and the quorum, who created and last changed it.
- **Attachment**: The link between an alert rule and an action: the action, the mode (Automatic or Manual), whether it also runs on resolve, the input values, and who last changed it. Belongs to the rule.
- **Run**: One request to execute an action for one alert instance: the action, rule, folder, alert instance, firing episode, trigger, requester, state (pending approval, approved, running, succeeded, failed, rejected, expired, cancelled), the request as sent with secure values removed, the response summary, timings and error.
- **Approval decision**: One person's approve or reject on a run: who, where from (Grafana, Slack, Teams), which decision, when. At most one per person per run.
- **Acknowledgement**: A record that someone acknowledged an alert instance: rule, alert instance, who (Grafana user, or unverified name via response link), when.
- **Response link**: A tamper-proof, expiring reference to one alert instance, one operation and its parameters, embedded in a notification.
- **Org response settings**: Per-org switch for response buttons and links.
- **Actions identity**: The org's dedicated, non-personal identity under which Grafana actions and link-created silences are performed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a three-replica deployment, 1,000 firing episodes with an automatic action attached produce exactly 1,000 requests at the target — no duplicates and none missing.
- **SC-002**: An action author can create an HTTP action, test it and attach it to a rule in under 5 minutes without reading documentation beyond the on-screen help.
- **SC-003**: A responder without a Grafana account can silence a firing alert from a chat notification in under 15 seconds and two presses (button, Confirm).
- **SC-004**: In testing of 10,000 simultaneous and repeated approval attempts across replicas, no action requiring approval ever executes before its quorum of different, non-requesting approvers is reached, and none executes more than once.
- **SC-005**: No stored secure value can be obtained by any user of any role through any screen, export, run record, copied command, test result or log; verified by review and by automated checks for every place a request is shown.
- **SC-006**: 100% of altered response links (any changed, added or removed part) and 100% of expired links are refused with no effect.
- **SC-007**: A Viewer can open the full record of any run of a rule they can read within 3 clicks from the alert instance, and has no way to start, approve or change anything.
- **SC-008**: A run appears on the alert instance timeline within 10 seconds of finishing.
- **SC-009**: Within two quarters of general availability, support tickets about duplicate job launches, passing alert data to automation tools and seeing what a webhook sent fall by at least 50% from the current 612 per two quarters.
- **SC-010**: Within two quarters of general availability, at least 30% of orgs that today point a webhook contact point at an automation tool have at least one action attached to a rule.
- **SC-011**: Enabling the feature requires no additional services or infrastructure, and rule evaluation timing is not measurably affected when actions run.

## Assumptions

### Scope

- Only Grafana-managed alert rules are covered. Data-source-managed rules, shell or script actions on the Grafana server, escalation chains, schedules, paging and AI-suggested actions are out of scope.
- PRD open questions are resolved as follows for this release: no preset gallery in the preview (recipes are provided in documentation instead); Microsoft Teams uses open-in-browser buttons only; **run on resolve** is off by default for every mode and operation; the action's last run status is shown on the rule's detail page, not in the rule list.
- The Terraform resources live in the Terraform provider and are delivered there; this repository delivers the APIs and provisioning support they need.
- Response buttons appear on notifications for rules that have at least one response action attached (the PRD's requirement FR-13), not on every notification.
- Grouped notifications show per-instance buttons for the first five alert instances and a link to Grafana for the rest.
- Approval requests are delivered to a contact point chosen on the action; the PRD shows approvers receiving a chat message but does not say where it is sent.

### Decisions that depart from the PRD's design, taken to meet its own goals

Nobody was available to confirm these, so each is recorded here with its reason. They should be reviewed by the Alerting squad and Access Control before planning.

- **Manual runs need their own permission (FR-022).** The PRD lets anyone who can see an alert instance start a run, which would let Viewers run actions and contradicts goal G5 ("running… is for Editors and approvers"). A separate "run actions" permission, held by Editors and Admins, is assumed.
- **The requester cannot replace the attachment's inputs (FR-023), and only attached Manual actions can be run.** The PRD's manual-run request carries inputs and does not say the action must be attached to the rule; taken literally, anyone able to run could run any library action against any alert with values of their choosing.
- **Response links are protected in full and expire (FR-037, FR-040).** The PRD protects only the alert reference and the operation, leaving duration, scope and matchers freely editable, and keeps links valid for as long as the rule exists. Since silence links work without a login, anyone who ever saw one message could silence arbitrary alerts for any length of time. Links are therefore protected including all parameters, expire after 7 days by default, and their silences are limited to the issuing rule and to 24 hours by default (FR-041). Custom buttons from `responseLink` keep working because the parameters are fixed when the notification is rendered. A cost: buttons in a chat thread older than the validity period no longer work, and the page says so.
- **Unauthenticated responders are recorded as unverified (FR-042).** Buttons that open a web page do not tell Grafana who pressed them, so the "by @jonas" in the PRD can only be a self-declared name.
- **Grafana actions do not run with an org-wide Admin role (FR-011 to FR-013).** The PRD gives the actions identity the Admin role and lets any Editor define a free-form Grafana API request, which would let every Editor do anything an Admin can. The identity is limited to what the operations need, built-in operations are confined to the triggering rule, and free-form API request actions are for org admins only and cannot touch access management. The PRD's reason for a non-personal identity (actions survive their author leaving) is kept.
- **Secure values never appear in run records or Copy as curl (FR-050, FR-053).** The PRD records "the request exactly as sent" and shows it to everyone who can read the rule, which would reveal credentials to Viewers. Everything else in the request is recorded as sent.
- **Destinations are restricted (FR-004 to FR-007, FR-009).** The PRD builds addresses from alert labels and follows redirects with no limits. Label values often come from monitored systems, so they could steer a request — with its credentials — to an unintended host, or to internal endpoints whose responses then show up in run history. In-cluster calls such as the PRD's drain example remain possible by declaring the allowed host pattern on the action. Whether private network ranges are allowed by default is left to the operator setting; loopback and link-local are always refused. Hosted Grafana is assumed to restrict internal destinations by operator policy.
- **Once-per-episode and execute-once-at-quorum are guarantees under concurrency (FR-018, FR-029).** The PRD describes "look for an existing run, then insert" and "count approvals, then execute", which can double-execute when replicas act at the same moment — the very problem the feature is meant to end. How the guarantee is achieved is for planning; it must not need new infrastructure.
- **The approval step is protected from being bypassed (FR-015, FR-028, FR-033, FR-034).** Without these, an Editor could switch approval off, edit the action after approvers looked at it, use Test to run it, or — for automatic runs, which have no human requester — approve a run they caused themselves.
- **Rejection**: a single rejection ends a run, and requesters can withdraw their own runs; the PRD does not define how rejection works.

### Dependencies

- Existing alerting state tracking (firing and resolve transitions), notification delivery and templates, contact-point secret storage, access control with fixed roles, service identities, and the instance's signing key are reused.
- Slack, Microsoft Teams and email clients must be able to open links to the Grafana instance; responders using links need network access to Grafana's external address.
- Design-partner feedback sessions (2027-01-12 preview walkthrough, 2027-03-02 sign-off) may revise the defaults above.
