# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Alert Response Actions ("Fix it from the alert") — PRD rev 5, feature toggle `alertingResponseActions`, public preview 13.3, GA 13.5. Let teams define response actions once, attach them to Grafana-managed alert rules, run them automatically or on demand from Grafana, Slack, Microsoft Teams or email, with optional approval and a full run record."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Acknowledge or silence an alert from chat (Priority: P1)

A responder (or a chat-only NOC member with no Grafana account) receives an alert notification in Slack, Microsoft Teams or email. The notification carries response buttons: **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h**. Pressing one opens a small Grafana confirmation page; pressing **Confirm** records the acknowledgement or creates the silence without any Grafana login.

**Why this priority**: "Silence from chat" is the most requested alerting capability in the PRD's sources and the top ask from design partners. It delivers value even if no action is ever defined, and it is the only part of the feature usable by people without Grafana accounts.

**Independent Test**: Configure a rule with Response Actions enabled and a Slack, Teams or email contact point. Trigger the alert, press **Silence 4h** in the notification as a user with no Grafana session, confirm on the page, and verify that the silence exists in Grafana and that the chat thread or the alert timeline reflects who did it.

**Acceptance Scenarios**:

1. **Given** a firing alert whose rule has Response Actions enabled, **When** the notification is delivered to Slack, Teams or email, **Then** it contains Acknowledge and Silence 1h / 4h / 24h buttons for that alert instance.
2. **Given** a response button, **When** a user opens its link without a Grafana session, **Then** a confirmation page shows what will happen (operation, alert, duration, scope) and nothing changes yet.
3. **Given** the confirmation page, **When** the user presses **Confirm**, **Then** a silence matching the alert instance's labels for the chosen duration is created and the page reports success.
4. **Given** the confirmation page, **When** the user presses **Confirm** on an Acknowledge link, **Then** the acknowledgement is recorded on the alert instance's timeline with the actor's name or chat display name.
5. **Given** a link is opened by a chat application's link preview (a plain GET), **When** the request is received, **Then** no state changes.
6. **Given** a silence created from a link, **When** the alert resolves or the silence expires, **Then** the silence no longer suppresses notifications, following normal silence behaviour.

---

### User Story 2 - Automatic action when an alert fires (Priority: P1)

A platform engineer defines an action once (for example, an HTTP request that restarts a worker and passes the alerting host). A rule author attaches it to an alert rule in **Automatic** mode. When an alert instance starts firing, the action runs exactly once for that firing episode, however many times the rule is evaluated while it keeps firing, and the result appears on the alert instance timeline.

**Why this priority**: This is the core of "fix it from the alert" and replaces the fragile webhook pattern customers use today, which fires on every notification and cannot pass inputs.

**Independent Test**: Define an HTTP action that calls a test endpoint with a label from the alert. Attach it in Automatic mode to a rule. Make the rule fire for one instance across many evaluation cycles and, where the deployment has several Grafana instances, across all of them. Verify the endpoint is called exactly once, the request received contains the rendered label, and the run appears on the instance timeline.

**Acceptance Scenarios**:

1. **Given** an action attached in Automatic mode, **When** an alert instance transitions from Normal to Alerting, **Then** the action runs once with the instance's labels, annotations and values rendered into its URL, headers and body.
2. **Given** the same instance remains Alerting across many evaluations, **When** evaluations continue, **Then** no further runs are started for that firing episode.
3. **Given** an instance that fires, resolves and fires again, **When** the second firing begins, **Then** the action runs again, once, as a new firing episode.
4. **Given** a rule evaluated by several Grafana instances in one cluster, **When** an instance starts firing, **Then** exactly one run is recorded and executed for it.
5. **Given** an attachment with **Run on resolve** enabled, **When** the instance returns to Normal, **Then** the action runs once for that resolution.
6. **Given** a run that fails with a network error or a server error (5xx), **When** it is automatic, **Then** it is retried up to two more times with increasing delay before being marked failed.
7. **Given** a run that completes with a status outside the action's accepted codes, **When** it finishes, **Then** it is marked failed and is not retried.

---

### User Story 3 - Run an action on demand from the alert (Priority: P2)

A responder looking at a firing alert opens the **Run action** menu on the alert instance and picks an attached manual action. They review its inputs and confirm. The run starts immediately, or waits for approval if the action requires it. The same action is also offered as a **Run: <action>** button in notifications.

**Why this priority**: On-demand runs cover the cases where a human decides, and they are the entry point for approvals; they depend on the library and attachment model of P1.

**Independent Test**: Attach a manual action to a rule. Open a firing instance, choose **Run action**, confirm, and verify the run record and the target's response. Repeat from the notification's **Run** button after signing in.

**Acceptance Scenarios**:

1. **Given** a firing instance with a manual action attached to its rule, **When** an Editor in the rule's folder opens **Run action** and confirms, **Then** a run starts and its outcome is shown on the run record.
2. **Given** a manual action, **When** a user without permission to see the instance in the rule's folder opens the menu, **Then** the menu and the run request are not available to them.
3. **Given** a notification **Run: <action>** button, **When** the user presses it, **Then** they are taken into Grafana, asked to sign in if needed, and shown a confirmation before the run starts.
4. **Given** a manual action with input fields, **When** the user runs it, **Then** the entered inputs are used in the rendered request and the run record shows the inputs' effect on the request as sent.

---

### User Story 4 - Approval before risky production changes (Priority: P2)

An action author marks an action **Requires approval** with a quorum of 1, 2 or 3. Every run of that action, automatic or manual, waits as *Pending approval*. Approvers (holders of the approval permission) who are not the requester approve it. When the quorum of distinct approvers is reached, the action runs and the approvers see its result. A pending run expires after 2 hours.

**Why this priority**: Required for the Corvid Bank rollback case and for any change-management use. It protects production and is a gate on the release, but builds on P2 manual runs.

**Independent Test**: Create an action with quorum 2. Trigger a run as user A. Approve as user B, then as user C; confirm the run does not execute until the second distinct approval. Repeat with approval by the requester (rejected), a double press (no error), and a run left pending past 2 hours (expired, never executed).

**Acceptance Scenarios**:

1. **Given** an action that requires approval, **When** any run of it is requested, **Then** the run is created in *Pending approval* and nothing is sent to the target.
2. **Given** a pending run with quorum 2, **When** the first eligible approver approves, **Then** the run stays pending and shows one approval.
3. **Given** a pending run with quorum 2 and one approval, **When** a second, different eligible approver approves, **Then** the run executes and both approvers can see the target's response on the run page.
4. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused and nothing is counted.
5. **Given** a user who has already approved a run, **When** they press **Approve** again (in Grafana or in chat), **Then** no error is shown and the page states "Already approved by you".
6. **Given** a user who approved in Slack and then presses Approve in Grafana, **When** the second action is made, **Then** it is treated as the same approval and no error is shown.
7. **Given** a pending run, **When** an approver rejects it, **Then** the run becomes *Rejected* and never executes.
8. **Given** a pending run older than 2 hours, **When** anyone tries to approve it, **Then** it is *Expired* and never executes.

---

### User Story 5 - Follow what happened: run history and debugging (Priority: P2)

Anyone who can read a rule can see its runs: the action, trigger, who asked, approvals, the request exactly as sent, the response status and headers, the first 4 KiB of the response body, duration and any error. Runs appear on the alert instance timeline, the rule's **Runs** tab and the library-wide run list. A run can be copied as a `curl` command that reproduces the request as sent.

**Why this priority**: Knowing exactly what happened is the core of the audit and debugging need (G4, Support tickets "how do I see what our webhook sent"), and it lets Viewers follow incidents (G5).

**Independent Test**: Run an action against a test endpoint that returns 400. As a Viewer on the rule, open the run; verify the request, response and error are shown, secure header values are masked, and the Copy-as-curl output reproduces the request when executed.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a Viewer opens it, **Then** they see the request as sent, the response status, headers, the first 4 KiB of body, duration and error.
2. **Given** a run that sent a secure header, **When** anyone views the run or the action, **Then** the secure value is never shown.
3. **Given** a run, **When** the user chooses Copy as curl, **Then** the output reproduces the method, final URL, headers and body as sent.
4. **Given** a rule with runs, **When** a user opens the alert instance timeline, the rule's Runs tab or the library's run list, **Then** the same run appears in each, filterable by rule, action and state.
5. **Given** runs older than the retention period, **When** the list is viewed, **Then** they are no longer shown.

---

### User Story 6 - Maintain the action library and test actions (Priority: P3)

Editors create, edit, test and delete actions in an org-wide library. **Test** renders the action against a sample alert instance or a real instance the author picks, sends it, and shows the response status, headers and body. Viewers can see the library but not change it.

**Why this priority**: Required for authors to build reliable actions, but the first release can start with a small library; the test path makes the first automatic run predictable.

**Independent Test**: As an Editor, create an HTTP action with a secure header, test it against a real instance, confirm the response is shown and the secure header value is not. As a Viewer, confirm the library is visible and editing controls are not available.

**Acceptance Scenarios**:

1. **Given** an Editor, **When** they create an HTTP action with URL, headers, body, accepted codes and timeout, **Then** it appears in the library and can be attached to any rule in any folder.
2. **Given** an action in the editor, **When** the author presses **Test** with a chosen instance, **Then** the rendered request is sent and the response status, headers and body are shown, and the result matches what an automatic run of the same instance would do.
3. **Given** a Viewer, **When** they open the library, **Then** they can read actions and their settings but cannot create, edit, test or delete them.
4. **Given** an action that is attached to rules, **When** someone tries to delete it, **Then** the user is warned of the attachments and the rules' future runs are stopped, with existing run records kept.
5. **Given** an HTTP action with a timeout above 60 seconds, **When** it is saved, **Then** the save is refused with a clear message.

---

### User Story 7 - Custom buttons and webhook payloads for team-specific responses (Priority: P3)

A notification template author places response buttons in their own templates using a response-link helper with an operation and parameters (duration, scope, matchers, comment). A team can therefore offer, for example, **Silence region 8h** for its own alerts. Webhook contact points receive the same links in a structured `responseLinks` object so custom chat bots can use them.

**Why this priority**: Extends P1 for teams with specific needs and for customers building their own bots; not required for the first release of the core flows.

**Independent Test**: Add a template with a silence button scoped to a label and an 8h duration. Trigger the alert, confirm the button appears and creates a silence matching that label only. Confirm the webhook payload contains `responseLinks`.

**Acceptance Scenarios**:

1. **Given** a template using the response-link helper with `scope=labels` and matchers built from alert labels, **When** the notification renders, **Then** the button creates a silence matching exactly those labels for the stated duration.
2. **Given** a template that omits duration, **When** a silence link is used, **Then** the silence lasts 1 hour.
3. **Given** a webhook contact point on a rule with Response Actions, **When** the payload is sent, **Then** it includes a `responseLinks` object with acknowledge, silence_1h, silence_4h, silence_24h and one run entry per manual action.
4. **Given** the notification template preview, **When** a template contains response-link helpers, **Then** the preview renders the links against sample data.

---

### Edge Cases

- A response link is opened after the rule was edited but still exists: the link continues to work against the current rule and instance identity.
- A response link is opened after the rule was deleted: the confirmation page says the alert no longer exists and no change is made.
- A response link has been altered (any signed parameter changed): the request is refused and nothing changes.
- An org admin has turned response buttons off: existing messages keep their links, but following them shows a clear "disabled" message and nothing changes.
- A user presses **Approve** on a run whose action has been deleted after the run was requested: the run is marked failed or cancelled with an explanation; it does not execute a deleted action.
- The alert instance resolves while a manual run is pending approval: the run still follows the approval flow, and approving it runs the action with the data captured when it was requested.
- A requester loses folder access after requesting a run: already-requested runs follow their normal flow; new runs need the permission again.
- Two different rules attach the same action with different inputs: each run uses the inputs of its own attachment.
- An action's URL renders to an empty or invalid value (for example, a label is missing): the run is marked failed before any request is sent, with an error that names the missing value.
- A response body is larger than 4 KiB: only the first 4 KiB is stored and shown, and the record says it was truncated.
- A target answers with a redirect: the run follows it (up to the normal redirect limit) and the record shows the final URL that was requested.
- Runs exceed the per-organisation rate limit (60 executions per minute by default): extra automatic runs are queued as failed with a clear "rate limited" error rather than silently dropped; manual runs show the same message to the requester.
- Many instances fire at once (for example, a whole cluster goes down): each instance gets its own run, and the rate limit applies to all of them.
- A pending approval is approved by two users at the same moment: the quorum is still counted correctly and the action runs once.
- A silence link is used for a silence scope of `rule` on a rule that has no instance-specific labels: the silence applies to the whole rule.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each organisation MUST have one action library. An action MUST have a name, a description, a type (HTTP request or Grafana operation), a list of inputs (name, type, default, required) and type-specific settings.
- **FR-002**: HTTP request actions MUST have a method, a URL, headers, a body, accepted status codes (default: any 2xx), and a timeout (default 10 seconds, maximum 60 seconds). Any header MAY be marked secure.
- **FR-003**: The URL, header values and body MUST be templates that can use the alert instance's labels, annotations, values, rule identifier, rule title, the action's inputs and the external Grafana URL. The URL MUST be a template so one action can target whichever host or service is alerting.
- **FR-004**: Secure header values MUST be stored encrypted and MUST never be returned by any interface after they are saved; interfaces MUST show a marker instead.
- **FR-005**: Grafana actions MUST support these built-in operations: create silence, add annotation, pause rule, and Grafana API request (method, path and body template) for any other Grafana change.
- **FR-006**: The action editor MUST provide a Test that renders the action against a sample or chosen alert instance, sends it, and shows the response status, headers and body. Test MUST use the same execution path as real runs.

**Attaching actions to rules**

- **FR-007**: The rule editor MUST offer a Response actions step where a rule author chooses any action from the organisation's library, fills in its inputs, and chooses a mode: **Automatic** or **Manual**. Either mode MAY also be set to run on resolve.
- **FR-008**: An automatic action MUST run exactly once per alert instance per firing episode, no matter how many evaluations occur while the instance keeps firing. A new firing episode of the same instance MUST produce a new run.
- **FR-009**: A manual action MUST be runnable from the alert instance's Run action menu in the alert list and the instance view, and from notification buttons.
- **FR-010**: A rule author MUST be able to attach any action in the library to any rule they can edit, regardless of the action's folder or owner.

**Approvals**

- **FR-011**: An action author MUST be able to mark an action as requiring approval with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST wait in *Pending approval* and MUST NOT contact its target before the quorum is reached.
- **FR-012**: An approval counts only if the approver holds the approval permission, is not the user who requested the run, and has not already approved that run. Rejections count as a decision that stops the run.
- **FR-013**: When the number of distinct valid approvals reaches the quorum, the run MUST execute. A pending run MUST expire 2 hours after it was requested and MUST NOT execute after it expires.
- **FR-014**: Repeating an approval, or approving the same run from chat and then from Grafana, MUST NOT show an error; the user MUST see "Already approved by you".
- **FR-015**: The approval permission MUST be grantable to individual users and to teams.

**Response buttons and links**

- **FR-016**: Slack, Microsoft Teams and email notifications for a rule with Response Actions MUST carry buttons for Acknowledge, Silence 1h, Silence 4h, Silence 24h, and one Run button for each manual action attached to the rule.
- **FR-017**: Acknowledge and Silence MUST work directly from the notification button without a Grafana login. Run and Approve MUST require a normal Grafana login and MUST continue on a Grafana page.
- **FR-018**: Every response link MUST be tamper-evident: a link whose identifying or operation parameters have been changed MUST be refused without changing any state.
- **FR-019**: Opening a response link MUST show a confirmation page and MUST NOT change any state; a state change MUST happen only when the user presses Confirm.
- **FR-020**: Notification template authors MUST be able to place response buttons in their own templates by naming the operation and its parameters (duration, scope, matchers, comment).
- **FR-021**: A silence created from a link MUST use one of three scopes: `instance` (default; matches the alert instance's labels), `rule` (matches the rule), or `labels` (matches the matchers supplied). Duration MUST come from the link and default to 1 hour.
- **FR-022**: Acknowledgements MUST be recorded on the alert instance timeline with the actor's Grafana user or chat display name.
- **FR-023**: Webhook contact points MUST receive the same links in a `responseLinks` object with keys `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, and `run_<action>` for each manual action.
- **FR-024**: The notification template preview MUST render response links against sample data.
- **FR-025**: Organisation admins MUST be able to turn response buttons off for their organisation. While off, previously sent links MUST be refused with a clear message.

**Run execution**

- **FR-026**: Each run MUST be linked to its action, rule, alert instance, trigger (automatic, manual, link or test), requesting user (or the automatic trigger), and approvals.
- **FR-027**: When a run is executed the request MUST be sent to the target exactly as rendered, and the request sent MUST be what is recorded.
- **FR-028**: Automatic runs that fail with a network error or a 5xx response MUST be retried twice with increasing delay. Other failures MUST NOT be retried automatically.
- **FR-029**: A run whose response status is not in the action's accepted codes MUST be marked failed.
- **FR-030**: The Grafana API request operation MUST run with the organisation's dedicated Alerting actions identity, so that actions keep working when their author leaves the team or loses folder access.
- **FR-031**: A run MUST be refused or marked failed, with a message naming the problem, when a required template value is missing or the rendered URL is invalid, and no request MUST be sent in that case.
- **FR-032**: Each organisation MUST be limited to a configurable number of action executions per minute (default 60). Runs above the limit MUST be recorded as failed with a "rate limited" error, not silently dropped.
- **FR-033**: Action execution MUST NOT run any command on the Grafana server itself. Targets MUST be reached only over HTTP or through Grafana's own API.

**Run history**

- **FR-034**: Each run MUST keep a run record with: action, rule, alert instance, trigger, requesting user, approvals and decisions, the request as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body (with a truncation marker if longer), duration and error.
- **FR-035**: Run records MUST appear on the alert instance timeline, on the rule's Runs tab, and on the organisation's response-actions run list, filterable by rule, action and state.
- **FR-036**: A run MUST be copyable as a `curl` command that reproduces the request as sent.
- **FR-037**: Run records MUST be kept for 30 days by default; the period MUST be configurable by the instance operator.
- **FR-038**: Secure header values MUST be masked everywhere they appear, including run records and curl output.

**Permissions**

- **FR-039**: Viewers MUST be able to see the action library (without secure values), runs, and run records for rules they can read, but MUST NOT be able to create, edit, test, delete, run, approve or reject.
- **FR-040**: Editors MUST be able to create, edit, test and delete actions, and to attach actions to rules they can edit.
- **FR-041**: Running a manual action MUST require permission to see the alert instance in the rule's folder.
- **FR-042**: Reading run history MUST require permission to read the rule in its folder.
- **FR-043**: Three fixed roles MUST be provided for custom role setups: an action reader, an action writer and an action approver, carrying the corresponding permissions.

**Reliability and rollout**

- **FR-044**: Response Actions MUST work in a multi-instance Grafana deployment without extra infrastructure: no separate worker, no shared cache, and no leader election. Every instance MUST keep evaluating rules as it does today.
- **FR-045**: Approval handling and duplicate prevention for automatic runs MUST depend only on shared state in the Grafana database, so that any instance can handle any request or evaluation.
- **FR-046**: The feature MUST be controlled by the feature toggle `alertingResponseActions`: off by default in the public preview release (13.3) and on by default from GA (13.5).
- **FR-047**: Response Actions MUST be configurable by the instance operator, including enable/disable, run-record retention and per-organisation execution rate limit.
- **FR-048**: Rule attachments MUST be manageable through the same interfaces that manage alert rules today (the legacy ruler API and the Grafana-managed rule resource) so that file provisioning and infrastructure-as-code tools can manage them.

**Observability**

- **FR-049**: Operators MUST have metrics for action runs by type, trigger and state; run duration by type; approval decisions; and response-link uses by operation.
- **FR-050**: Each completed run MUST produce one server log line containing organisation, rule, action, run, trigger, state and duration.

### Key Entities

- **Action**: A reusable response in the organisation's library. Has a name, description, type (HTTP request or Grafana operation), inputs, type-specific settings, secure values (stored encrypted), approval requirement and quorum, and who created and last changed it.
- **Rule attachment**: The link between an alert rule and a library action. Holds the action reference, mode (automatic or manual), whether it also runs on resolve, and the input values for that rule.
- **Run**: One execution (or pending execution) of an action for one alert instance. Holds trigger, requesting user, state (pending approval, approved, running, succeeded, failed, rejected, expired), the request as sent, the response summary, timing and any error. Belongs to a firing episode for automatic runs.
- **Approval**: A single decision (approve or reject) by a user on a run, with the channel it came from (Grafana, Slack or Teams).
- **Acknowledgement**: A record that a responder acknowledged an alert instance, with the actor's name or chat display name.
- **Response link**: A signed link to one operation (acknowledge, silence, run or approve) for one alert instance of one rule, with operation parameters.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A responder with no Grafana login can silence a firing alert from a chat notification in three taps or fewer, from notification to confirmed silence in under 30 seconds.
- **SC-002**: In validation runs covering repeated evaluations and multi-instance deployments, each firing episode of an automatic action produces exactly one run in 100% of cases.
- **SC-003**: In validation tests, an action that requires approval never reaches its target before the configured number of distinct, eligible approvers has approved, in 100% of cases.
- **SC-004**: For every sampled run, the recorded request matches the request the target received in 100% of cases, and Copy as curl reproduces it.
- **SC-005**: Repeated approve presses, and approvals from chat followed by Grafana, produce no error message in 100% of tested cases.
- **SC-006**: Viewers can see runs and their results for every rule they can read, and are unable to run, approve or edit actions, in 100% of permission tests.
- **SC-007**: A secure header value is never visible in any interface, API response, run record or curl output, in 100% of tested cases.
- **SC-008**: Within two quarters after GA, support tickets about webhooks firing repeatedly or not showing what was sent fall by at least 50% against the baseline of 612 tickets in the two quarters before the feature.
- **SC-009**: At least 25% of silences created in the first quarter after public preview come from response links rather than the Grafana silence form (measured per organisation with response buttons enabled).

## Assumptions

- **Scope of this release**: Grafana-managed alert rules only. Data-source-managed rules (Mimir and Loki rulers) are out of scope, as are escalation, scheduling and paging (Grafana IRM), AI-suggested actions, and any server-side shell or command action.
- **Public preview defaults**: The feature toggle is off in 13.3 and on from 13.5, as the PRD states. Preview is opt-in per instance.
- **Preset gallery (PRD open question 1)**: Decided: no preset gallery in the public preview. Integration recipes (AWX, Rundeck, Jenkins, GitHub dispatch, Kubernetes, Argo Workflows) ship as documentation. Revisit for GA based on preview feedback.
- **Teams interactivity (PRD open question 2)**: Decided: Teams buttons use open-URL links only, as the PRD's notification section specifies. Bot-based Adaptive Card execution is out of scope until the Teams contact point supports bot registration.
- **Run on resolve default (PRD open question 3)**: Decided: off for every mode and every action type, including Pause rule. Operators opt in per attachment. This avoids rules un-pausing without a human decision; the design-partner call of 2027-01-12 may change it and this is recorded as the default to revisit.
- **Last run status in the rule list (PRD open question 4)**: Decided: the rule's detail page (Runs tab) shows the last run status in this release; the rule list is unchanged. Adding it to the list is a later enhancement.
- **Grafana actions run with elevated identity (flagged for review)**: As the PRD specifies, Grafana actions run as the organisation's dedicated Alerting actions identity with the Admin role. Because any Editor with action write permission can author a Grafana API request, this lets Editors act with Admin rights through the library. The PRD accepts this for usability and continuity; it is recorded here so Access Control reviewers can confirm or narrow it (for example, by limiting Grafana API request operations to an approver-only setting) before GA. This is not resolved by this specification.
- **Response-link authentication**: The signature on a response link is the only authentication for Acknowledge and Silence. Links stay usable for as long as the rule exists, as the PRD specifies; revoking them means disabling response buttons for the organisation or deleting the rule.
- **Silence and acknowledgement actor identity**: Chat-only actors are recorded by chat display name, since they have no Grafana identity.
- **Retention and limits**: Run records are kept 30 days by default, rate limit is 60 executions per minute per organisation by default, and manual-run approvals expire after 2 hours. These are configurable by the instance operator as the PRD's configuration section specifies.
- **Existing channels reused**: Notification delivery, the webhook client's proxy, TLS and timeout behaviour, the instance's signing key for links, and encrypted secure-value storage are reused as they are for contact points. No new infrastructure is introduced.
- **Target responses**: Targets are reachable from the Grafana server over HTTP or HTTPS; redirects are followed with the normal limit.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles or governance gates were applied.
- **Dependencies**: Alerting state transitions and the notification pipeline exist and are the trigger points; the feature depends on them and does not change their semantics.
