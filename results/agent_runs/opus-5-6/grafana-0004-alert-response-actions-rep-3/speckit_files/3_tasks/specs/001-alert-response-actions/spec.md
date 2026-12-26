# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Alert Response Actions ('Fix it from the alert')", rev 5, 2026-12-07 (ALERT-4127, feature toggle `alertingResponseActions`). Teams define the actions that fix their alerts once, attach them to Grafana-managed alert rules, and run them automatically or with one click from Grafana, Slack, Teams or email, with optional approval and a full record of what ran. References such as "PRD FR-8" or "PRD §6.5" point to that document.

Where this specification differs from the PRD, the change is listed under [Decisions that change the PRD](#decisions-that-change-the-prd). This specification takes precedence there.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fix an alert automatically (Priority: P1)

Marta, on Northwind's platform team, creates an HTTP action that launches an AWX job for the host named in the alert, tests it, and attaches it in Automatic mode to the *Ingestion lag > 5m* rule. When the rule fires for `host=ingest-07`, the worker is restarted once, although Northwind runs three Grafana replicas that all evaluate the rule. The run and AWX's answer appear on the alert instance timeline.

**Why this priority**: This is the core promise, and it removes the most common support complaint: "webhook fired the job twice".

**Independent Test**: On a three-replica installation, attach an automatic action pointing at a request-recording endpoint, make one instance fire for many evaluations, and check that the endpoint received one launch and the timeline shows one run.

**Acceptance Scenarios**:

1. **Given** an HTTP action with a secure `Authorization` header, **When** the author tests it against a recent alert instance, **Then** the request is really sent and the author sees the response status, headers and body, with the secure value hidden.
2. **Given** a rule with an automatic action on three replicas, **When** an instance starts firing and stays firing for 20 evaluations, **Then** exactly one run is created and executed for that instance.
3. **Given** an instance that resolved and later fires again, **When** the new firing episode starts, **Then** one new run is created.
4. **Given** an attachment with run on resolve enabled, **When** the instance returns to normal, **Then** one additional run is created for the resolution, separate from the firing run.
5. **Given** an alert whose `host` label is `x/../../admin?y=` or whose summary contains quotes, **When** the action is rendered, **Then** those values remain plain data: they cannot change the destination, path structure, headers or body structure.
6. **Given** an Editor who did not enter the stored token, **When** they change the action's destination, **Then** the token must be entered again before the action can be saved, tested or run.

---

### User Story 2 - See exactly what happened (Priority: P1)

A run fails with `400 Bad Request`. The author opens it, compares the request Grafana sent with the response, sees that `target_host` was empty, and fixes the template. Viewers from neighbouring teams follow the same run without being able to change anything.

**Why this priority**: Automation that nobody can inspect is not trusted. Every other story depends on this record.

**Independent Test**: Execute one successful and one failing run, open both as an Editor, a Viewer of the folder and a user without access to the folder, and compare what each can see.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a user who can read the rule opens it, **Then** they see who or what started it, approvals, the request, the response, the duration and any error.
2. **Given** a run that used a secure header, **When** anyone, including an org admin, views the run or uses **Copy as curl**, **Then** the header name is shown with a placeholder instead of the value.
3. **Given** a target that echoes the secure value in its response, **When** the run is recorded, **Then** the echoed value is replaced by the placeholder too.
4. **Given** a user who cannot read the rule, **When** they list runs or open the run directly, **Then** they learn nothing about it, including that it exists.

---

### User Story 3 - Acknowledge or silence from chat without an account (Priority: P1)

Jonas from the NOC, who has no Grafana account, presses **Silence 4h** in `#alerts-prod`. A small Grafana page shows what will be silenced and for how long. He enters his name, presses **Confirm**, and the silence exists.

**Why this priority**: It is the top design-partner request and delivers value without any action being executed.

**Independent Test**: Send a notification to a Slack channel, follow the buttons in a browser with no Grafana session, and check the silence and the timeline entry.

**Acceptance Scenarios**:

1. **Given** a notification with response buttons, **When** a chat app pre-fetches the links, **Then** nothing is acknowledged or silenced.
2. **Given** a valid **Silence 4h** link, **When** the responder confirms, **Then** a four-hour silence matching that alert instance is created and attributed to the link and the name given.
3. **Given** a link for a 4-hour instance silence, **When** any part of it is changed (duration, scope, matchers, comment, operation, alert or org), **Then** it is refused and nothing is created.
4. **Given** a link that has expired, **When** it is opened, **Then** the page explains this and offers to continue after signing in, using the person's own permissions.
5. **Given** response buttons are turned off for the org, **When** someone confirms a link from an older message, **Then** it is refused.
6. **Given** the same silence link is confirmed twice while its silence is active, **When** the second confirmation arrives, **Then** no second silence is created and the page shows the existing one.

---

### User Story 4 - Approve a risky action (Priority: P2)

Corvid Bank's rollback action needs two approvals. Priya requests it from the Slack message, signs in and confirms. The approvers are notified. When the second SRE lead approves, the rollback runs once and both see the result.

**Why this priority**: Required for regulated customers and for production changes, but builds on stories 1 and 2.

**Independent Test**: Request a run of an action with quorum 2 and press Approve from several accounts, repeatedly and at the same time, on different replicas.

**Acceptance Scenarios**:

1. **Given** a pending run with quorum 2, **When** one approver approves many times, including simultaneously from Slack and Grafana, **Then** it counts once, the run stays pending, and the approver sees "Already approved by you".
2. **Given** a requester who also holds the approve permission, **When** they try to approve their own run, **Then** it does not count and the page explains why.
3. **Given** a pending run with one approval missing, **When** several different approvers approve at the same moment on different replicas, **Then** the run executes exactly once.
4. **Given** a pending run, **When** the action or the attachment is edited afterwards, **Then** the run executes exactly what the approvers were shown, or not at all.
5. **Given** an Editor without the approve permission, **When** they try to remove the approval requirement or lower the quorum, or press **Test**, **Then** the change is refused, and the test waits for approval like any other run.
6. **Given** a run that has been pending for 2 hours, **When** someone approves it, **Then** it is shown as expired and does not run.

---

### User Story 5 - Run an action on demand (Priority: P2)

An on-call Editor uses **Run action** on a firing instance, or the **Run: …** button in a notification, reviews the inputs and confirms.

**Why this priority**: Covers fixes that need human judgement but not a second person.

**Independent Test**: Attach a manual action and start it from the alert list, the instance view and a notification as an Editor, then attempt the same as a Viewer.

**Acceptance Scenarios**:

1. **Given** a manual action on a rule, **When** a user who can edit that rule confirms the run, **Then** one run is created with that user as requester.
2. **Given** a Viewer who can see the alert, **When** they open the instance, follow a **Run** link or call the operation directly, **Then** they can view runs but the run is refused.
3. **Given** a **Run** button in a notification, **When** a person who is not signed in presses it, **Then** they must sign in, and nothing runs until they confirm in Grafana.
4. **Given** an action that is not attached to the rule in Manual mode, **When** a run for that rule is requested directly, **Then** it is refused.

---

### User Story 6 - Act inside Grafana (Priority: P2)

A team attaches *Create silence*, *Add annotation* or *Pause rule* to a rule. The action continues to work after its author leaves. An org admin defines a *Grafana API request* action for a case the built-in operations do not cover.

**Why this priority**: Broadens usefulness and removes dependence on personal credentials, but HTTP actions already deliver the main value.

**Independent Test**: Create each operation, delete the author's account, trigger the rule, and confirm that the operations still work and cannot reach beyond their limits.

**Acceptance Scenarios**:

1. **Given** a built-in action whose author has been removed, **When** the rule fires, **Then** the operation succeeds.
2. **Given** an Editor, **When** they try to create, edit or test a *Grafana API request* action, **Then** it is refused.
3. **Given** a *Grafana API request* that needs a permission the org's Alerting actions account has not been granted, **When** it runs, **Then** it fails with an error naming the refusal.
4. **Given** a *Pause rule* action, **When** it runs, **Then** it pauses only the rule that triggered it.

---

### User Story 7 - Tailor response buttons to a team (Priority: P3)

Tessellate's platform team adds a **Silence region 8h** button to the matchmaking team's own notification template.

**Why this priority**: The default buttons serve most teams.

**Independent Test**: Add a custom button to a template, preview it, send a notification and confirm the link.

**Acceptance Scenarios**:

1. **Given** a template with a labels-scoped, 8-hour silence button built from the alert's `region`, **When** a responder confirms it, **Then** the silence has exactly that matcher and duration.
2. **Given** an alert with no `region` label, **When** the notification is rendered, **Then** the button is omitted, the rest of the notification is delivered, and no broad silence can result.
3. **Given** the template preview, **When** links are rendered against sample data, **Then** they are visibly samples and cannot be used.

---

### User Story 8 - Operate and govern the feature (Priority: P3)

An instance operator restricts where actions can connect and sets limits. An org admin turns response buttons off. Platform teams manage actions and attachments as code.

**Why this priority**: Needed for wide rollout, with safe defaults covering preview users.

**Independent Test**: Change each setting and provision an action and attachment from files, then verify the effect.

**Acceptance Scenarios**:

1. **Given** a blocked destination, **When** an action or test resolves or redirects to it, **Then** no connection is made and the run records that the destination is not allowed.
2. **Given** an alert storm that exceeds the org's limit, **When** runs are held back, **Then** none disappears silently and other orgs are unaffected.
3. **Given** actions and attachments managed as code, **When** they are applied, **Then** the same validation and permissions apply as in the UI.

### Edge Cases

**Triggering**

- Replicas detect the same transition at slightly different moments, or one restarts mid-episode: still one run per episode.
- A replica stops while a run is executing: the run is marked failed with "outcome unknown" and is not sent again, because the target may already have acted.
- An instance flaps: every new episode counts as new; a recovering instance that starts firing again without resolving stays in the same episode.
- An instance disappears from alerting because its rule was edited, paused or deleted: this is not a resolution and triggers no on-resolve run.
- The rule fires because of a no-data or error condition configured to alert: it counts as firing.
- The instance is silenced: automatic actions still run, because silences only affect notifications. The rule editor says so.
- An action's target is slow or down: rule evaluation and notification delivery are not delayed.

**Actions and attachments**

- An action is deleted while attached: deletion is refused and the rules using it are listed, limited to rules the user can read, plus a count of others.
- A required input is missing, a template fails, or a rendered URL is invalid: the run fails before anything is sent and says which field failed.
- The target returns a very large, slow or binary response: only the first 4 KiB is kept, the time limit covers the whole exchange, and content is shown as inert text.

**Approvals**

- The requester's or approver's access is removed while a run is pending: approvals are checked against permissions held at the moment of approving.
- One approver rejects while another approves: the first decision to complete the run's outcome wins, and the run never both executes and shows as rejected.
- The rule is deleted or the feature disabled while a run is pending: the run does not execute.
- The approver closes the page after the final approval: the run continues.

**Response links**

- One notification covers many alerts: each button states which alert it applies to.
- The notification is for a resolved alert: no silence, acknowledge or run buttons are shown.
- A link is forwarded outside the team: it can only do the one operation it was issued for until it expires.
- Someone enters `@channel`, markup or a colleague's name as their name: it is displayed as plain text and marked as unverified.
- The rule has been deleted or belongs to another org: the link is refused without revealing details.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have its own action library. An action has a name, description, type, inputs (name, type, default, required) and type-specific settings. Actions, attachments, runs, approvals and links MUST never be readable or usable across orgs.
- **FR-002**: HTTP actions MUST support a method, URL, headers, body, accepted status codes (default any 2xx) and a timeout (default 10 s, maximum 60 s, covering the whole exchange including redirects).
- **FR-003**: URL, header values and body MUST be templates in the notification template language with access to `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs` and `.ExternalURL`.
- **FR-004**: Values inserted by a template MUST be treated as data for the place they are inserted. They MUST NOT be able to add or change the URL's scheme, credentials, port, host boundary, path separators or query parameters; add headers; or alter the structure of a JSON or form body. A value that cannot be represented safely MUST fail the run before anything is sent.
- **FR-005**: Any header MUST be markable as secure. Headers that conventionally carry credentials (at least `Authorization`, `Proxy-Authorization`, `Cookie` and common API-key and token headers) MUST always be secure. The editor MUST tell authors that the URL, body and other headers are visible to everyone who can view the library or runs.
- **FR-006**: Secure values MUST be encrypted at rest like contact-point secure settings and MUST never be returned, exported, logged or shown to anyone. The API returns `"secure": true` in their place.
- **FR-007**: Changing an action's destination (scheme, host or port, including templated parts) MUST require its secure values to be entered again before it is saved or tested.
- **FR-008**: If an action has secure values and its host is built from template values, the author MUST declare which hosts are allowed. A rendered host outside that list MUST fail the run before anything is sent. The declaration is part of the destination for FR-007, and MUST be at least as specific as a named parent domain (for example `*.svc.cluster.local`).
- **FR-009**: **Test** MUST send the action through the same path as real runs, against a sample instance or a real instance whose rule the author can read, and show response status, headers and body. Tests MUST be recorded as test runs, count toward limits, and follow the same approval, destination and redaction rules.
- **FR-010**: An action attached to any rule MUST NOT be deletable until it is detached.
- **FR-011**: Creating, changing, testing and deleting an action MUST record who did it and when, without secure values.

#### Outbound requests

- **FR-012**: The operator MUST be able to block and explicitly allow destinations by host name, IP address or range. By default, loopback, link-local (including cloud metadata) and unspecified addresses MUST be blocked. Private network addresses MUST be allowed by default, because in-cluster and internal targets are a core use case.
- **FR-013**: Destination rules MUST apply to the address actually connected to, for the first request and every redirect, so that name resolution or redirects cannot bypass them. Where an outbound proxy resolves names, the rules MUST be applied to the requested host before it is passed to the proxy, and documentation MUST state that the proxy enforces address-level rules.
- **FR-014**: Redirects MUST be followed up to 5 times. Secure headers MUST NOT be sent to a different scheme, host or port than the original.
- **FR-015**: Automatic runs MUST be retried at most twice, with backoff, when no connection could be made or the target answered 5xx. They MUST NOT be retried when the request was sent but the outcome is unknown, such as a timeout awaiting the response. Manual, link and test runs are not retried automatically.
- **FR-016**: Every attempt of one run MUST carry the same unique run identifier so targets can discard duplicates, and every attempt MUST be visible on the run.

#### Grafana actions

- **FR-017**: Grafana actions MUST support *Create silence*, *Add annotation*, *Pause rule* and *Grafana API request*. They MUST run as an org-owned Alerting actions service account, never as a person, so they keep working when their author loses access or leaves.
- **FR-018**: The service account MUST be created on first use with only the permissions the three built-in operations need. It MUST NOT receive the Admin role. Only an org admin can grant it more, and the UI MUST show what it currently holds. If an admin disables it, Grafana MUST NOT re-enable it.
- **FR-019**: Built-in operations MUST act only on the triggering rule: *Pause rule* pauses it, *Add annotation* annotates it and its linked panel, and *Create silence* silences the triggering instance or rule.
- **FR-020**: Only org admins MUST be able to create, edit or test *Grafana API request* actions. Rule authors can attach them and fill in the inputs the admin defined.
- **FR-021**: *Grafana API request* MUST be limited to the same org and MUST NOT be able to manage or approve response actions and runs, or change users, permissions, service accounts or credentials, regardless of granted permissions.

#### Attaching and triggering

- **FR-022**: The rule editor MUST have a **Response actions** step in which a rule author attaches any library action, fills in its inputs and selects **Automatic** or **Manual**. Either mode can additionally run on resolve, which is off by default. Only Grafana-managed alert rules are supported.
- **FR-023**: Saving an attachment by any route (UI, API, file provisioning, Terraform) MUST validate that the action exists in the org and that inputs match its definition. Attachments MUST be preserved in rule history, export, copy and restore, and older clients that do not know the field MUST NOT silently remove attachments.
- **FR-024**: An automatic action MUST create at most one run per rule, action, alert instance, firing episode and event (firing or resolved). This MUST hold when replicas act simultaneously, by a guarantee enforced at the moment the run is created, not by checking beforehand.
- **FR-025**: Executing actions MUST NOT delay rule evaluation or notifications, and MUST need no additional infrastructure or leader election.
- **FR-026**: A run interrupted by a shutdown MUST end in a clear failed state with an unknown outcome and MUST NOT be re-executed automatically.
- **FR-027**: Executions MUST be limited per org per minute across all replicas (default 60). Excess automatic and approved runs MUST wait up to 10 minutes and then be recorded as failed due to the limit. Manual and test requests over the limit MUST be told to try again later.

#### Running manually

- **FR-028**: A manual action MUST be startable from the instance's **Run action** menu in the alert list and instance view, and from notification buttons.
- **FR-029**: Starting a run MUST require permission to edit the alert rule in its folder. Being able to view the rule or instance is not sufficient. The menu MUST only offer actions the user can run.
- **FR-030**: A manual run MUST only be accepted when the action is attached to that rule in Manual mode, the alert instance currently exists for that rule, and the supplied inputs match the action's definition.
- **FR-031**: Repeating the same submission, such as a double-click, MUST NOT start a second run.

#### Approvals

- **FR-032**: An author MUST be able to require approval with a quorum of 1, 2 or 3. Every run of such an action, whether automatic, manual, link or test, MUST wait in *Pending approval* and make no outbound request or change until the quorum is met.
- **FR-033**: An approval MUST count only if the approver is a signed-in person, currently holds `alert.actions:approve`, is not the requester, and has not already approved that run. Service accounts and API credentials cannot approve. For automatic runs there is no requester.
- **FR-034**: One counted approval per person and exactly one execution per approved run MUST be guaranteed even when decisions arrive simultaneously at different replicas.
- **FR-035**: A run awaiting approval MUST be fixed when it is requested: approvers MUST see the fully rendered request or operation with secure values hidden, and exactly that MUST be executed. If a secure value or the action's destination has changed since the request, the run MUST be cancelled with an explanation.
- **FR-036**: Removing the approval requirement, or lowering the quorum of an existing action, MUST require `alert.actions:approve` in addition to edit permission.
- **FR-037**: A single rejection by a holder of `alert.actions:approve` MUST end a pending run. Pending runs MUST expire after 2 hours. Rejected, expired and cancelled runs can never execute.
- **FR-038**: Pressing **Approve** again MUST never show an error, and MUST show "Already approved by you". Other cases that do not count (own run, expired, already decided) MUST be explained plainly.
- **FR-039**: An action requiring approval MUST let its author select a contact point that receives approval requests with **Approve** and **Reject** buttons. All pending runs an approver may decide MUST also be listed in Grafana.

#### Response buttons and links

- **FR-040**: Slack, Microsoft Teams and email notifications for firing alerts of rules with at least one attached action MUST include **Acknowledge**, **Silence 1h / 4h / 24h** and one **Run: \<action\>** per manual action. The webhook payload MUST carry the same links in `responseLinks`. Existing contact points need no setup changes.
- **FR-041**: For notifications covering several alerts, buttons MUST be tied to and labelled with a specific alert. When a channel's limits do not allow buttons for all alerts, the message MUST link to the remaining alerts in Grafana and MUST still be delivered.
- **FR-042**: **Acknowledge** and **Silence** MUST work without a Grafana login. **Run**, **Approve** and **Reject** MUST require a normal login, the relevant permission and an explicit confirmation. Their links grant no authority by themselves.
- **FR-043**: The signature of a link MUST cover everything that determines its effect: org, rule, alert instance, operation, duration, scope, matchers, comment and expiry. Any added, removed, repeated or changed parameter MUST cause refusal.
- **FR-044**: Links MUST expire. The default is 7 days after the notification was sent, and the operator can configure up to 30 days. An expired but otherwise authentic link MUST offer to continue after sign-in with the person's own permissions.
- **FR-045**: Opening a link MUST have no effect. The page MUST state the operation, the affected alert or matchers and the duration, and act only on **Confirm**. Without login it MUST show no more than the notification itself contained, and it MUST be protected against being embedded in other sites.
- **FR-046**: A link silence MUST have scope `instance` (default, the instance's labels), `rule` (the triggering rule) or `labels` (the given matchers), and a duration defaulting to 1 hour and capped at 7 days.
- **FR-047**: For `labels` scope, at least one matcher is required and every matcher MUST have a non-empty value that cannot match everything. Values from alert labels MUST be treated literally. Invalid parameters MUST cause the button to be omitted and logged, not the notification to fail.
- **FR-048**: Confirming the same silence link again while its silence is active MUST return the existing silence. Repeated acknowledgements MUST be harmless.
- **FR-049**: Silences and acknowledgements from a link MUST be attributed to the signed-in user where there is a session; otherwise to "response link" with the name the responder optionally enters, always marked as unverified and shown as plain text. Links MUST NOT be used to infer a chat identity.
- **FR-050**: Acknowledgements and link silences MUST appear on the alert instance timeline. The result MUST be posted in the chat thread where the contact point is able to reply to its own messages. Elsewhere the confirmation page is the only feedback.
- **FR-051**: `responseLink` MUST be available in every notification template with operation, `duration`, `scope`, `matchers` and `comment`. The alert the link refers to MUST come from the notification, never from template arguments. Previews and test notifications on sample data MUST produce links that cannot be used.
- **FR-052**: The unauthenticated link endpoint MUST be limited in how often it can be called, give the same answer for forged, unknown and cross-org links, and never write complete links to logs.
- **FR-053**: Org admins MUST be able to turn response links off for their org. This MUST stop new buttons and make existing links be refused immediately.

#### Run history

- **FR-054**: Every run MUST record action, rule, alert instance, trigger, requester, approvals and rejections with names and times, each attempt's request (method, final URL, headers, body), response status and headers, first 4 KiB of the response body, duration, state and error. The record MUST remain readable if the action is later changed or deleted.
- **FR-055**: Before a run is stored, secure values MUST be replaced by a placeholder wherever they occur, including URLs, bodies, errors and echoed responses. Response headers that carry credentials, such as `Set-Cookie`, MUST be hidden as well.
- **FR-056**: Runs MUST be shown on the instance timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**, filterable by rule, action and state.
- **FR-057**: Run visibility MUST follow the rule: users who can read the rule in its current folder can see its runs, in lists, details and curl output alike. Test runs without a rule are visible to users who can edit actions. Runs of deleted rules are visible to org admins.
- **FR-058**: Response headers and bodies of *Grafana API request* runs MUST be visible only to org admins, because they may contain data other viewers have no access to. Others see the state, status code and request.
- **FR-059**: **Copy as curl** MUST reproduce the recorded request with placeholders for secure values, correctly quoted so that pasting it can only run that one request.
- **FR-060**: Run records MUST be deleted after a retention period, by default 30 days, set by the operator. Pending or executing runs are not deleted.

#### Permissions

- **FR-061**: The following permissions MUST be provided, together with the fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer` and `fixed:alerting.actions:approver`:

  | Permission | Viewer | Editor | Admin | Allows |
  |---|---|---|---|---|
  | `alert.actions:read` | ✓ | ✓ | ✓ | See the library and action settings, never secure values |
  | `alert.actions:write` | | ✓ | ✓ | Create, edit, test and delete actions, subject to FR-020 and FR-036 |
  | `alert.actions:approve` | | | ✓ | Approve and reject runs; grantable to users and teams |

- **FR-062**: All permissions MUST be enforced by the server for every route to an operation, regardless of what the UI shows.

#### Rollout, configuration and observability

- **FR-063**: The feature MUST be controlled by the toggle `alertingResponseActions` (off in 13.3, on from 13.5) and an operator setting. When it is off, nothing runs, no buttons are added, links are refused and pending runs do not execute, while stored definitions and attachments are kept.
- **FR-064**: The operator MUST be able to configure enablement, retention, per-org run limit, link lifetime and destination rules.
- **FR-065**: Actions and attachments MUST be manageable through the API, file provisioning and Terraform. Provisioned items follow Grafana's existing rules for preventing conflicting UI edits.
- **FR-066**: The system MUST expose counts of runs by type, trigger and state, run durations, approval decisions and link uses, with the metric names in PRD §12. It MUST log one line per run with org, rule, action, run, trigger, state and duration, and report the PRD §12 usage statistics. None of these may contain rendered requests, secure values or links.
- **FR-067**: Documentation MUST include recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, guidance on restricting destinations, and an explanation that anyone who can read a notification can use its acknowledge and silence buttons.

### Key Entities *(include if feature involves data)*

- **Action**: A reusable definition in an org's library: name, description, type, inputs, settings, secure values, approval requirement, quorum, approval contact point, and who created and last changed it.
- **Attachment**: The link between an alert rule and an action: mode, run on resolve, and input values. Part of the rule.
- **Run**: One execution, or request for one: the fixed content to be executed, trigger, requester, state, attempts, response and timing. Belongs to an action and, except for sample tests, to a rule and an alert instance. States are pending approval, approved, running, succeeded, failed, rejected, expired and cancelled.
- **Approval decision**: One person's approve or reject decision on a run, where it was made and when. At most one counted decision per person per run.
- **Firing episode**: The period from an alert instance starting to fire until it resolves. Together with the event (firing or resolved) it determines whether an automatic run already exists.
- **Response link**: A signed, expiring authorization for one operation with fixed parameters on one alert instance.
- **Acknowledgement**: A record that someone has seen an alert instance: verified user or unverified name, and time.
- **Alerting actions service account**: The org-owned, minimally privileged identity used for Grafana actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a three-replica installation, 10,000 firing episodes produce exactly 10,000 automatic runs, with no duplicates and none missing.
- **SC-002**: 95% of automatic runs that need no approval and are within the limit start within 5 seconds of the alert starting to fire.
- **SC-003**: A responder can silence an alert from a chat message in under 15 seconds and three interactions, without a Grafana account.
- **SC-004**: A first-time author with a working automation endpoint can create, test and attach an action in under 10 minutes.
- **SC-005**: In testing with simultaneous and repeated approvals, no run executes with fewer than the required number of distinct eligible approvers, and none executes more than once.
- **SC-006**: Security testing finds no way for a secure value to be read back, no accepted link whose parameters were altered, and no way for a Viewer to start, approve or edit anything or for an Editor to gain admin-level access.
- **SC-007**: 90% of authors in usability testing identify the cause of a failed run from the run page alone.
- **SC-008**: With 1,000 alerts firing at once and a target that never answers, rule evaluation and notification delivery times stay within 5% of their values without actions.
- **SC-009**: Two quarters after GA, support tickets about duplicate webhook jobs, passing labels and seeing what was sent fall by at least 50% from the baseline of 612 per two quarters.
- **SC-010**: All four design partners complete their primary use case during public preview without workarounds.

## Assumptions

### Decisions that change the PRD

Nobody was available for clarification. These decisions resolve contradictions or unsafe outcomes in the PRD and should be confirmed by the PRD's reviewers.

1. **Who can run (PRD §8)**: The PRD requires `alert.instances:read`, which Viewers hold in Grafana today, while G5 reserves running for Editors. G5 wins (FR-029).
2. **Link signatures (PRD §6.5)**: The PRD signs only the alert reference and operation, so anyone with a link could turn a 1-hour instance silence into a long, org-wide one. All parameters are signed; each button gets its own signature (FR-043).
3. **Link lifetime (PRD §6.5)**: "As long as the rule exists" would give everyone who ever received a message, including people who have left, permanent power to silence it. The instance's signing keys also expire after about 33 days. Links last 7 days by default, with sign-in as the way to continue from old threads (FR-044).
4. **Service account role (PRD §6.4)**: Editors can write actions, so an Admin service account running arbitrary API requests would give every Editor admin rights. The account starts with minimal permissions and API requests are admin-authored (FR-018 to FR-021). The goal of surviving staff changes is kept. The PRD's API examples work once an admin grants the needed permission.
5. **Once per episode (PRD §6.2, §9)**: Looking for an existing run and then inserting one lets two replicas both find nothing. Uniqueness must be enforced on creation. The resolved event also needs its own identity, or on-resolve runs would be discarded as duplicates (FR-024).
6. **Approvals (PRD §6.6, §9)**: The check, insert and count sequence has the same race, for both duplicate approvals and double execution (FR-034). Test, later edits and disabling the requirement would also bypass approval and are closed off (FR-032, FR-035, FR-036).
7. **"Exactly as sent" (PRD FR-17, FR-19)**: Viewers can read runs, so recording requests verbatim would disclose tokens. Everything is recorded except secure values (FR-055, FR-059).
8. **Redirects and destinations (PRD §6.3)**: Templated URLs and redirects are kept, including internal targets, with destination rules and no forwarding of secure headers elsewhere (FR-012 to FR-014). The current notification client has neither, and its fixed 30-second limit is below the 60-second maximum, so it cannot be reused unchanged.
9. **Retries (PRD §6.3)**: Retrying after a timeout could launch a job twice. Only failures where retrying is reasonably safe are retried, with a stable run identifier. A target may still act before answering 5xx, which the identifier lets it detect (FR-015, FR-016).
10. **"Silenced by @jonas" (PRD §4.4)**: Link buttons do not tell Grafana who pressed them. The name is self-entered and marked unverified. Thread replies are only possible for contact points that can reply, so not for Slack incoming webhooks (FR-049, FR-050).
11. **Example address and syntax (PRD §6.5, §4.4)**: `/a/...` is Grafana's sign-in-only address for app plugins, so the link page needs another address. The PRD's `responseLink` example nests template delimiters inside a string, which the template language does not evaluate; documentation must show a working equivalent.

### Other defaults chosen

- **Which notifications get buttons**: PRD G2 says every notification and FR-13 says rules with Response Actions. The narrower FR-13 applies to default buttons. Custom templates can add acknowledge and silence links for any Grafana-managed rule.
- **Approval requests**: The PRD does not say how approvers are notified. The author selects a contact point (FR-039).
- **Automatic and manual are separate**: An action can be attached once per mode if a team wants both.
- **Preset gallery** (open question 1): Not in preview; documentation recipes cover this need.
- **Teams `Action.Execute`** (open question 2): Out of scope; link buttons only.
- **Run on resolve** (open question 3): Off for all modes, with no automatic un-pausing. A paused rule is not evaluated, so it could not resolve and un-pause itself.
- **Last run status** (open question 4): Shown on the rule's detail page only.
- **Org-wide library**: As the PRD states, any rule author can attach any library action and thereby use its stored credentials for the purpose its author defined. Folder-limited actions are out of scope.
- **Trust in channels**: Anyone who can read a notification can acknowledge or silence through it until the link expires. This is inherent in serving responders without accounts, and is bounded by signing, expiry, the duration cap and the org switch.

### Scope and dependencies

- Out of scope: shell or script execution on the Grafana server, data-source-managed rules, recording rules as triggers, escalation and paging, and AI-suggested actions.
- Depends on existing Grafana capabilities: alert state tracking and history, notifications and templates, silences, annotations, service accounts, access control, secrets and signing keys.
- Notification rendering is partly in the separate Grafana alerting library, and some deployments use a remote Alertmanager. Planning must cover both, or state where buttons are unavailable in preview.
- Terraform resources are delivered in the provider's own repository, timed with 13.3.
- Backend and frontend changes ship separately and must tolerate either being deployed first.
- The project constitution is an unfilled template, so it adds no constraints. Repository guidance in `AGENTS.md` applies.
