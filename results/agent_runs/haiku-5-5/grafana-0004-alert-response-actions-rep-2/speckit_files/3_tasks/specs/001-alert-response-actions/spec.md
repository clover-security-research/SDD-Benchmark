# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions` (spec directory name; no git branch was created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Alert Response Actions ("Fix it from the alert")' (rev 5, 2026-12-07). Feature toggle `alertingResponseActions`; public preview 13.3, GA 13.5."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatically run a fix when an alert starts firing (Priority: P1)

A platform engineer defines a reusable HTTP action once in the organisation's action library (for example, "Restart ingestion worker" calling an automation tool's job-launch endpoint). The action's address, headers and body are filled in from the alert that fired, so the same action can be used for many hosts or services. A rule author attaches the action to an alert rule in **Automatic** mode. The next time the rule starts firing for a given alert instance, the action runs once, and the run, including the request sent and the response received, appears on that alert instance's timeline.

**Why this priority**: This is the core value of the feature (G1). It replaces copy-pasting labels into an automation tool and stops the "webhook fired the job twice" problem, so it must work before anything else.

**Independent Test**: Create an HTTP action whose address and body use alert labels, attach it to a rule in Automatic mode, trigger the rule for one alert instance, and confirm the target receives exactly one request built from that instance's labels and a run record appears on the instance timeline.

**Acceptance Scenarios**:

1. **Given** an HTTP action with a templated address and a rule with that action attached in Automatic mode, **When** the rule's alert instance moves from Normal to Alerting, **Then** the action runs once with the address and body rendered from that instance's labels and annotations, and a run record is created.
2. **Given** the same alert instance keeps firing across many evaluations, **When** the rule is evaluated again and again during the same firing episode, **Then** no additional runs are created for that instance.
3. **Given** a firing episode has ended and the alert fires again later, **When** the instance moves to Alerting again, **Then** the automatic action runs once more for the new episode.
4. **Given** a multi-replica Grafana deployment where every replica evaluates the rule, **When** an alert instance starts firing, **Then** the action still runs exactly once.
5. **Given** the target responds with a status outside the action's accepted codes, **When** the run completes, **Then** the run is recorded as failed and the response status, headers and the first 4 KiB of the body are stored with it.

---

### User Story 2 - Silence or acknowledge an alert from Slack, Teams or email without logging in (Priority: P1)

An on-call responder, or a NOC colleague who has no Grafana account, receives a notification in Slack, Microsoft Teams or email. The notification carries **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. Pressing a button opens a small Grafana confirmation page without requiring a login. Confirming it records the acknowledgement or creates the silence, and the chat thread or the alert timeline shows who did it.

**Why this priority**: "Silence from Slack" is the top request from design partners, and this story is the only way chat-only responders can act at all (G2).

**Independent Test**: Send a notification for a rule with response buttons to a Slack channel, open the Silence 4h link in a browser with no Grafana session, confirm, and verify that the silence exists with the expected matchers and duration and that the acknowledgement or silence is attributed to the chat user.

**Acceptance Scenarios**:

1. **Given** a notification with response buttons, **When** a person without a Grafana session opens a button link, **Then** they see a confirmation page describing the operation and no change is made yet.
2. **Given** the confirmation page is open, **When** the person confirms, **Then** the silence is created for the requested duration and the timeline records the chat user's display name as the actor.
3. **Given** a button link that was opened by a chat app's link preview (a GET request), **When** nothing is confirmed, **Then** no silence or acknowledgement is created.
4. **Given** a response link whose signature does not match its parameters, **When** it is used, **Then** the request is refused and nothing changes.
5. **Given** the organisation has turned response buttons off, **When** a previously sent link is confirmed, **Then** it is refused and nothing changes, although the old message still displays its links.
6. **Given** a template author places a custom silence button with a scope and matchers, **When** the button is used, **Then** the silence is created with exactly that scope and matchers and the requested duration.

---

### User Story 3 - Run an action on demand from the alert, with approval for risky changes (Priority: P2)

A rule has a manual action attached, for example "Roll back payments-api". When the alert fires, the responder presses **Run** in the notification or chooses **Run action** from the alert instance in Grafana. For an action that requires approval, the run waits in *Pending approval*, and the configured number of different approvers, none of whom asked for the run, must approve it before it executes. The approver sees the result on the page where they approved.

**Why this priority**: It makes manual responses and production-safe changes possible (G1, G3). It depends on User Stories 1 and 2 for the run records and links.

**Independent Test**: Mark an action as requiring two approvals, attach it to a rule in Manual mode, run it from the alert instance, and verify that it stays pending until two distinct eligible approvers approve it, that the requester cannot approve their own run, and that the run then executes and shows the response.

**Acceptance Scenarios**:

1. **Given** a manual action that does not require approval, **When** a user with permission runs it from the alert instance's menu, **Then** the run executes immediately and its record shows the requester.
2. **Given** an action that requires two approvals, **When** it is run, **Then** the run is created as *Pending approval* and does not send any request.
3. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused.
4. **Given** a pending run with one approval, **When** a second, different eligible approver approves it, **Then** the run executes in the same request and the approver sees its result.
5. **Given** an approver presses **Approve** twice, or approves from Slack and then from Grafana, **When** the second press happens, **Then** no error is shown and the message reads "Already approved by you".
6. **Given** a pending run that is not approved within 2 hours, **When** the expiry time passes, **Then** the run moves to *Expired* and never executes.
7. **Given** a user without the approve permission, **When** they try to approve or reject a run, **Then** the action is refused.

---

### User Story 4 - Read the full record of what ran (Priority: P2)

Anyone who can see a rule can see its run history: the action, the alert instance, how it was triggered, who asked, approvals, the request exactly as it was sent, the response, the duration and any error. They can copy a run as a curl command to reproduce it from a terminal. A Viewer from a neighbouring team following an incident sees the same facts as the owner.

**Why this priority**: Knowing exactly what happened is goal G4 and the main answer to "how do I see what our webhook sent". It is independent of approvals, so it can be verified on automatic runs alone.

**Independent Test**: Produce runs of each trigger type, then, as a Viewer on the rule's folder, open the rule's Runs tab and the run detail page, confirm the fields listed in FR-039 are present, and use Copy as curl to reproduce the request.

**Acceptance Scenarios**:

1. **Given** a run has completed, **When** a Viewer opens its detail, **Then** they see the action, rule, alert instance, trigger, requester, approvals, request as sent, response status, response headers, first 4 KiB of the body, duration and error.
2. **Given** a run whose request included a secure header, **When** anyone views the run or copies it as curl, **Then** the secure value is not shown.
3. **Given** a run, **When** Copy as curl is used, **Then** the generated command reproduces the method, final address, headers and body that were sent.
4. **Given** runs exist for a rule, **When** the Response actions → Runs page is filtered by rule, action or state, **Then** only matching runs are listed.
5. **Given** a run is older than the configured retention period, **When** it is looked up, **Then** it is no longer available.

---

### User Story 5 - Build and test actions in the library (Priority: P2)

An action author creates, edits, tests and deletes actions in the org library. Before attaching an action to a rule, they press **Test**, choose a sample or a real alert instance, and see the response that the target returned. Test goes through the same engine as real runs, so what they see is what happens in production. Built-in Grafana operations (create silence, add annotation, pause rule, and a general Grafana API request) are available for actions that act on Grafana itself.

**Why this priority**: Authors need confidence before automation runs unattended (FR-6, §4.5 debugging), but the library can be used once User Story 1 exists.

**Independent Test**: As an Editor, create an HTTP action and a Grafana built-in action, test each against a real alert instance, confirm the displayed status, headers and body match the engine's result, then confirm a Viewer can list the actions but cannot see or change secure values.

**Acceptance Scenarios**:

1. **Given** an action with inputs, **When** the author tests it, **Then** the response status, headers and body are shown and a run with trigger "test" is recorded.
2. **Given** a secure header, **When** the action is read back by anyone, **Then** the header value is never returned; it is shown only as marked secure.
3. **Given** a user with read-only permission, **When** they open the library, **Then** they can see actions and their settings but cannot create, edit, test or delete them.
4. **Given** an action with a required input that a rule author has not filled in, **When** they try to attach it to a rule, **Then** attachment is refused with a message naming the missing input.
5. **Given** an action is deleted while rules still reference it, **When** the rules are next viewed, **Then** the attachment is shown as broken and cannot run.

---

### User Story 6 - Customise chat buttons in notification templates (Priority: P3)

A team's notification template author adds their own response button, for example "Silence region 8h", that is scoped to the labels their alerts share. The button is generated from an operation name and parameters (duration, scope, matchers, comment) within the template language, and the template preview shows the link rendered against sample data.

**Why this priority**: It refines the defaults for teams with specific needs (FR-15); the default buttons already satisfy the core stories.

**Independent Test**: Add a custom response link to a notification template, preview it, send a notification through that template, and confirm the button creates a silence with the configured matchers and duration.

**Acceptance Scenarios**:

1. **Given** a template containing a custom silence link, **When** the template is previewed, **Then** the link appears with the parameters filled in from the sample alert.
2. **Given** a template link with no duration, **When** it is used, **Then** the silence lasts 1h.
3. **Given** a template link with an unknown operation or parameter, **When** the template is saved, **Then** the author is told which part is invalid.

---

### User Story 7 - Turn response actions on and off (Priority: P3)

An instance operator enables the feature in configuration and in the feature toggle, sets the run-history retention and the per-organisation execution rate limit. An organisation administrator can switch response buttons off for their organisation without changing any rules.

**Why this priority**: Required for the public preview and GA rollout and for safe operation, but it does not add user-visible behaviour beyond the stories above.

**Independent Test**: With the feature off, confirm no response buttons, library or run pages appear. Turn it on, confirm they appear. Turn response buttons off for one organisation and confirm its links are refused while another organisation's links still work.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **When** a user opens Alerting, **Then** no Response actions entry, rule step or response buttons are shown, and existing rules are unchanged.
2. **Given** an organisation administrator turns response buttons off, **When** a link from that organisation is used, **Then** it is refused and no change is made.
3. **Given** an organisation has reached the per-minute execution limit, **When** further runs are requested, **Then** they are refused with a clear message and recorded as not executed.

---

### Edge Cases

- A rule is evaluated many times during one firing episode, or several replicas evaluate it at the same moment: the action must still run once per alert instance per firing episode (FR-012).
- An alert instance flaps between Alerting and Normal quickly: each new firing episode is a new trigger, and the start time of the episode defines the identity of the run.
- The target is unreachable or returns a 5xx: automatic runs are retried twice with backoff; manual runs are not retried automatically; the final failure is recorded.
- An automatic action is retried after a network error or 5xx but the target had actually acted: the target may run twice. Action authors are responsible for making their targets idempotent; the spec documents this in the docs recipes.
- A template variable is empty (for example, a label named `hostname` where the template uses `host`): the rendered value is empty and the run records the exact request sent so the author can see why.
- The target redirects the job-launch request to another address: redirects are followed and the final address is recorded.
- A pending approval run expires while an approver is reviewing it: the approver sees "Expired" and cannot approve.
- An approver's permission is removed after they approved: their earlier approval still counts toward a run that is already approved, but they cannot approve any new run.
- A response link is used after the rule has been deleted: the link is refused.
- A response link is used after its alert instance has resolved: a silence can still be created for those labels; an acknowledgement is recorded against the instance reference.
- A silence duration in a link is zero, negative or not parseable: the link is refused with a message; a missing duration defaults to 1h.
- A secure header value contains characters that look like template syntax: the value is stored and sent as written, and is never displayed.
- The response body is larger than 4 KiB: only the first 4 KiB is stored and shown, with a note that it was truncated.
- A rule's Automatic and Manual attachments of the same action both exist: each attachment is a separate trigger, and runs are not deduplicated between manual and automatic triggers.
- Response buttons are sent to a channel with many members who lack Grafana accounts: buttons still work for the silence and acknowledge operations; Run and Approve prompt for login.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each organisation MUST have one action library, shared by all folders, that holds the actions available to rule authors.
- **FR-002**: Each action MUST have a name, an optional description, a type (HTTP request or Grafana operation), a list of inputs (each with a name, type, optional default and a required flag) and type-specific settings.
- **FR-003**: An HTTP request action MUST define a method, a target address, headers, an optional body, accepted response status codes (default: any 2xx), and a timeout (default 10 seconds, maximum 60 seconds).
- **FR-004**: Any header of an HTTP request action MUST be markable as secure.
- **FR-005**: The target address, header values and body of an HTTP request action MUST be templates that can use the alert instance's labels, annotations and values, the rule's identifier and title, the action's inputs and the Grafana external address, so one action can address the host or service that is alerting.
- **FR-006**: Secure header values MUST be stored encrypted at rest, and no interface or API may return them; in their place the action is reported as carrying a secure value.
- **FR-007**: A Grafana operation action MUST perform one of these built-in operations: create silence, add annotation, pause rule, or a general Grafana API request (method, path and body template) for any other in-Grafana change.
- **FR-008**: A Grafana operation action MUST act with a dedicated, organisation-level service identity that does not depend on the person who wrote the action, so the action keeps working when its author changes team, loses folder access or leaves.
- **FR-009**: The action editor MUST offer **Test**, which renders the action against a sample alert instance or a real instance the author chooses, sends it, and shows the response status, headers and body. A test MUST produce a run record with trigger "test".

**Attaching actions to rules**

- **FR-010**: A rule editor for Grafana-managed rules MUST offer a Response actions step where a rule author chooses any action from the library, fills in its inputs and selects a mode: Automatic or Manual.
- **FR-011**: Either mode MAY additionally be set to run when the alert instance resolves.
- **FR-012**: An Automatic action MUST run at most once per alert instance per firing episode, however many times the rule is evaluated while firing, and this MUST hold when several Grafana replicas evaluate the same rule.
- **FR-013**: A Manual action MUST be runnable from the alert instance's Run action menu in the alert list and instance view, and from notification buttons. Each request to run is a separate run.
- **FR-014**: Attaching an action whose required inputs are missing MUST be refused, naming the missing inputs.
- **FR-015**: Rules MUST carry their attachments in both the existing rule API and the rule resource used for infrastructure-as-code and file provisioning, so attachments can be managed as code.
- **FR-016**: Response actions apply only to Grafana-managed rules in this release.

**Automatic runs and retries**

- **FR-017**: An HTTP request run MUST follow redirects and record the final address reached.
- **FR-018**: An Automatic run that fails with a network error or a 5xx response MUST be retried twice with increasing delay. Manual, link and test runs MUST NOT be retried automatically.
- **FR-019**: A run whose response status is not in the accepted codes MUST be recorded as failed.

**Approvals**

- **FR-020**: An action author MUST be able to mark an action as requiring approval with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST wait in *Pending approval* and MUST NOT send any request until the quorum is met.
- **FR-021**: An approval MUST count only if the approver holds the approve permission, is not the person who requested the run, and has not already approved that run.
- **FR-022**: When the number of counted approvals reaches the quorum, the run MUST execute as part of the same request that recorded the final approval.
- **FR-023**: A pending run MUST expire 2 hours after it was created if it has not reached its quorum; an expired run MUST never execute.
- **FR-024**: Pressing Approve or Reject again on a run the same person has already decided MUST NOT show an error; the reply MUST read "Already approved by you" (or the equivalent for rejection).
- **FR-025**: Approve and Reject from a chat notification MUST require a normal Grafana login before the decision is recorded.
- **FR-026**: A rejection MUST end the run in the Rejected state without executing it.

**Response buttons and links**

- **FR-027**: Slack, Microsoft Teams and email notifications for a rule with response actions MUST include buttons for Acknowledge, Silence 1h, Silence 4h and Silence 24h, and one "Run: <action name>" button for each Manual action attached to the rule.
- **FR-028**: The webhook contact point payload MUST include the same links in a `responseLinks` object, with keys for acknowledge, each silence duration and each run, so custom chat bots can use them.
- **FR-029**: Acknowledge and Silence MUST be performable from a response link without a Grafana login. Run and Approve MUST require a Grafana login and then continue on the run page.
- **FR-030**: A response link MUST be bound to the organisation, rule, alert instance and operation it was created for, and MUST be rejected if any of those are altered or if the link's signature does not verify.
- **FR-031**: Opening a response link MUST show a confirmation page and MUST NOT change any state; a change happens only when the user confirms, so that link previews by chat apps have no effect.
- **FR-032**: Response links MUST remain usable for as long as the rule exists, so responders can press a button from an earlier message.
- **FR-033**: Acknowledge MUST record the acknowledgement on the alert instance's timeline with the actor's identity. It MUST NOT change the alert's state or its notification routing.
- **FR-034**: A silence created from a link MUST have one of three scopes: `instance` (default; matchers equal to the alert instance's labels), `rule` (matching the rule's identifier), or `labels` (the matchers given in the link). The duration MUST come from the link's `duration` parameter and default to 1h when it is absent.
- **FR-035**: A silence created from a link MUST be attributed to the actor, whether a Grafana user or a chat display name, and the attribution MUST be shown on the alert timeline and in the chat thread's confirmation.
- **FR-036**: Notification template authors MUST be able to place response buttons in any notification template, choosing the operation and any of the parameters duration, scope, matchers and comment. Invalid operations or parameters MUST be reported when the template is saved or previewed.
- **FR-037**: The template preview MUST render response links against sample data.
- **FR-038**: An organisation administrator MUST be able to turn response buttons off for their organisation. While off, existing messages keep their links but those links MUST be refused, and new messages MUST NOT include response buttons.

**Run history**

- **FR-039**: Every run MUST produce a run record containing: action, rule, alert instance, trigger (automatic, manual, link or test), requester, approvals and decisions, the request exactly as sent (method, final address, headers, body), response status, response headers, the first 4 KiB of the response body (with a truncation note when longer), duration and any error.
- **FR-040**: Secure header values MUST be redacted in run records, run pages and any copy of a run, and MUST NOT be visible to any user.
- **FR-041**: Runs MUST appear on the alert instance timeline, on the rule's Runs tab, and on the organisation-wide Response actions → Runs page with filters for rule, action and state.
- **FR-042**: Copy as curl on a run MUST produce a command that reproduces the request as sent, with secure values replaced by a placeholder.
- **FR-043**: Run records MUST be kept for 30 days by default; the period MUST be configurable by the instance operator.
- **FR-044**: Runs MUST be recorded in one of the states: pending approval, approved, running, succeeded, failed, rejected or expired.

**Permissions**

- **FR-045**: Users with read permission on an action MUST be able to see the library and each action's settings, never its secure values.
- **FR-046**: Users with write permission on actions MUST be able to create, edit, test and delete actions. The Editor role MUST include this permission.
- **FR-047**: Users with the approve permission MUST be able to approve and reject runs. The Admin role MUST include it by default, and it MUST be grantable to users and to teams.
- **FR-048**: Anyone who can read a rule MUST be able to see its run history, including the request and response (subject to FR-040), so Viewers can follow an incident.
- **FR-049**: Running a manual action from an alert instance MUST require the permission that allows viewing that instance; listing run history MUST require the permission that allows reading the rule.
- **FR-050**: The action library MUST be organisation-wide: a rule author in any folder MUST be able to attach any action in the library to their own rule.
- **FR-051**: Three fixed roles MUST exist for custom role setups: an action reader, an action writer and an action approver, each carrying the matching permission.

**Rollout, configuration and limits**

- **FR-052**: The feature MUST be controlled by the feature toggle `alertingResponseActions`; it is off by default in the public preview release and on by default from GA.
- **FR-053**: Instance operators MUST be able to enable or disable the feature, set run-history retention, and set a per-organisation limit on action executions per minute (default 60). Executions above the limit MUST be refused and recorded as not executed.
- **FR-054**: Response Actions MUST NOT require any new infrastructure: no additional queue service, no separate worker, and no leader election. Every instance that evaluates rules today continues to do so, and approval and link handling MUST work on any instance that receives the request.
- **FR-055**: Actions MUST call out only over HTTP or through Grafana's own API. Running commands on the Grafana server MUST NOT be possible.
- **FR-056**: Outbound HTTP requests from actions MUST use the same proxy, TLS and timeout handling that the existing webhook contact point uses.

**Observability**

- **FR-057**: The system MUST expose counters for runs (by type, trigger and state), a histogram of run duration (by type), counters of approval decisions, and counters of response link uses (by operation).
- **FR-058**: The server log MUST contain one informational line per run with the organisation, rule, action, run identifier, trigger, state and duration.
- **FR-059**: Usage statistics MUST report the number of actions per type, attachments per mode, and the share of runs initiated from links.

### Key Entities *(include if feature involves data)*

- **Action**: A reusable, organisation-wide definition of something to do in response to an alert. Has a name, description, type, inputs, type-specific settings, accepted status codes and timeout, optional approval requirement and quorum, and secure values that are never returned.
- **Attachment**: The link between a rule and an action on that rule. Holds the action, the mode (Automatic or Manual), whether it also runs on resolve, and the input values the rule author supplied.
- **Run**: One execution, or one attempt awaiting approval, of an action for a rule and alert instance. Holds the trigger, requester, state, the request as sent, the response, timing, error and a deduplication key that identifies the firing episode.
- **Approval decision**: A person's approve or reject decision on a run, with the source of the decision (Grafana, Slack or Teams).
- **Acknowledgement**: A record that a person acknowledged an alert instance, with the actor's identity (Grafana user or chat display name).
- **Response link**: A signed reference to an organisation, rule, alert instance and operation, with the operation's parameters. Not stored as a secret; its integrity is proven by its signature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An automatic action attached to a rule runs exactly once per alert instance per firing episode in at least 99% of firing episodes across a three-replica deployment in soak testing, including episodes where the rule is evaluated more than 100 times.
- **SC-002**: A Slack or Teams responder with no Grafana account can create a silence in under 30 seconds from the notification, with no more than two button presses and one confirmation.
- **SC-003**: 95% of automatic and manual runs produce a visible run record within 5 seconds of the response being received.
- **SC-004**: Zero runs of an action that requires approval execute before its quorum is met, across all test scenarios, including self-approval and double-approval attempts.
- **SC-005**: Zero secure header values are visible to any user in run records, run pages, curl output or the action API, verified by inspection of every read path.
- **SC-006**: 90% of test-button results match the result of the first real run of the same action against the same target, so authors can trust what they tested.
- **SC-007**: At least 80% of support tickets about "webhook fired the job twice" or "how do I see what our webhook sent" can be closed by pointing the customer to a documented response action, measured over the two quarters after GA.
- **SC-008**: Enabling the feature adds no required infrastructure: a deployment that meets today's HA requirements runs response actions with no added service.
- **SC-009**: Turning response buttons off for an organisation causes 100% of links from that organisation to be refused within one minute of the change.

## Assumptions

Decisions taken where the PRD left the detail open, or where the Spec Kit step needed a choice. Each is open to change in later steps.

- **Scope of the release**: Only Grafana-managed alert rules are in scope; data-source-managed rules (Mimir and Loki rulers) are excluded, as the PRD's non-goals state.
- **Open question 1 (preset gallery)**: Not included in the public preview. Presets for AWX, Rundeck, Jenkins, GitHub dispatch and Argo Workflows are documentation recipes only; a preset gallery is deferred to after GA.
- **Open question 2 (Teams)**: Teams buttons use open-link actions only (the PRD's §7 design). Bot-based interactive actions are out of scope until the Teams contact point supports bot registration.
- **Open question 3 (run on resolve default)**: Run on resolve is off by default for every action type, including *Pause rule*. Authors opt in per attachment. This keeps a rule from un-pausing without an explicit choice.
- **Open question 4 (last run status)**: In the preview, the last run status is shown on the rule's detail page and Runs tab only. Showing it in the rule list is a later enhancement.
- **Privilege of Grafana operations (flagged for Access Control review)**: The PRD runs Grafana operations as a dedicated service identity with the Admin role (FR-008). This means a user with the write permission (an Editor) can author a Grafana API request action that performs any Admin-level change. The PRD's design is kept here because it was approved, but the review should confirm whether Grafana API request actions need a higher permission than writing actions. This is the most important open decision in the spec.
- **Secure values in run records (decision)**: The PRD requires run records to show the request exactly as sent, and Viewers to see runs, while secure values must never be shown. This spec resolves the conflict by redacting secure header values in run records and curl output (FR-040, FR-042).
- **Chat link lifetime (accepted)**: Response links do not expire while the rule exists (PRD §6.5). Replay of a silence or acknowledgement link is therefore possible for that period. This is accepted because a silence or acknowledgement is low risk and reversible; Run and Approve always require a Grafana login.
- **Acknowledge semantics (decision)**: An acknowledgement is a timeline record only. It does not pause notifications or change alert state, since the PRD does not define that behaviour.
- **Silence duration limits (decision)**: Duration values from links and templates accept any positive duration with a 1h default. An organisation-level maximum is not defined in the PRD and is not added here.
- **Retry risk (documented)**: Automatic retries can re-send a request whose first attempt actually succeeded. Action authors must make targets idempotent, and the docs recipes state this.
- **Attribution of anonymous chat actions**: Chat users have no Grafana identity, so their actions are attributed to the display name supplied by the chat platform. The platform's display name is shown as provided.
- **Acknowledgement state after resolve**: An acknowledgement or silence can be created for an instance that has already resolved; the record is kept and simply shows the resolved state.
- **Approval after permission change**: Earlier approvals stay counted after the approver's permission is removed, but the approver cannot act on new runs.
- **Action deletion**: Deleting an action that rules still reference leaves those attachments in place but broken and not runnable; the rule owner is told. A hard block on deletion is not added, to avoid blocking clean-up.
- **Run record retention**: 30 days by default (FR-043), configurable by the instance operator. Records older than the period are removed, not archived.
- **Rate limit**: The per-organisation execution limit of 60 per minute applies to all execution triggers together, including test runs.
- **Existing infrastructure**: Outbound requests reuse the existing webhook contact point's client settings for proxy, TLS and timeouts; no new network configuration is introduced.
- **Notification channels**: Slack buttons are link buttons that need no Slack app interactivity endpoint, so existing Slack contact points keep working unchanged.
- **Preview timing**: Public preview in 13.3 (2027-03-24), GA in 13.5 (2027-06-16), Grafana Cloud from 2027-04-07. Dates are targets from the PRD, not commitments of this specification.
- **Documentation**: Documentation for the Response actions section and the recipes is part of the feature, but it is delivered in a separate Docs workstream and is not a requirement of this specification's testable behaviour.
- **Terraform**: The Terraform resource and rule-group block are delivered with the 13.3 provider release, as the PRD states; their detailed schema is out of scope here.
- **Frontend and backend**: Frontend and backend changes ship as separate pull requests, as the project's contribution rules require. This is a planning concern and is recorded here only for traceability.
