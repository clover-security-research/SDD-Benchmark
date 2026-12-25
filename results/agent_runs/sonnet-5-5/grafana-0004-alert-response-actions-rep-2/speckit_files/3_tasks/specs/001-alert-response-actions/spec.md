# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions` (no git branch was created; the working copy is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Alert Response Actions — let teams define actions that fix their alerts once, attach them to Grafana-managed alert rules, and run them automatically or with one click from Grafana, Slack, Microsoft Teams or email, with optional multi-person approval and a full record of what ran. Source: product requirements document ALERT-4127 (rev 5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatic remediation when an alert fires (Priority: P1)

An action author defines an action once in the org's action library (for example, "launch the AWX job that restarts an ingestion worker"). The action uses values from the alert (host, summary) when it is sent. A rule author attaches the action to a rule in **Automatic** mode. When an alert instance of that rule starts firing, the action runs without anyone pressing a button. It runs once for that instance's firing episode, however many times the rule is evaluated or however many Grafana replicas evaluate it. The run, with what was sent and what came back, shows on the alert instance's timeline.

**Why this priority**: This is the core value ("fix it from the alert") and replaces the unreliable pattern of pointing a webhook contact point at an automation tool. It also fixes the top support complaint: the job fires twice.

**Independent Test**: Create an HTTP action that targets a test endpoint, attach it in Automatic mode to a rule, make the rule fire for one instance, and verify that exactly one request arrives, with the instance's labels filled in. Verify the run record appears on the instance timeline. Repeat with several replicas evaluating the same rule and verify there is still exactly one request.

**Acceptance Scenarios**:

1. **Given** an HTTP action whose body references `.Labels.host`, attached in Automatic mode to a rule, **When** the instance with `host=ingest-07` transitions to firing, **Then** the target receives one request containing `ingest-07`, and a run record with the request and the response is attached to that instance.
2. **Given** the rule keeps firing across many evaluations, **When** it is evaluated repeatedly, **Then** no further run is created for that instance in that firing episode.
3. **Given** an instance resolves and fires again later (a new firing episode), **When** it starts firing, **Then** a new run is created.
4. **Given** three replicas evaluating the same rule at the same moment, **When** the instance starts firing, **Then** exactly one run exists and the target received one request.
5. **Given** an action with "run on resolve" enabled, **When** the instance returns to normal, **Then** the action runs once for that resolution.
6. **Given** an automatic run that fails with a network error or a server (5xx) error, **When** the failure happens, **Then** it is retried up to two more times with increasing delay, all attempts are visible on the same run record, and no additional run is created.
7. **Given** an action whose URL is built from the alert (`http://{{ .Labels.service }}.{{ .Labels.namespace }}.svc.cluster.local:8081/admin/drain`), **When** it runs for two different services, **Then** each request goes to the matching service.

---

### User Story 2 - Silence or acknowledge straight from a chat message, without a Grafana login (Priority: P1)

A responder (including a chat-only responder who has no Grafana account) sees an alert notification in Slack, Microsoft Teams or email with **Acknowledge** and **Silence 1h / 4h / 24h** buttons. Pressing one opens a small Grafana confirmation page. Pressing **Confirm** there acknowledges the alert or creates the silence. No login is needed. Template authors can add their own buttons, such as "Silence region 8h", in notification templates.

**Why this priority**: It is the second most requested alerting feature and the top ask from the design partners. Many chat-only responders cannot log in at all.

**Independent Test**: Send a notification for a rule with response actions to a Slack channel and to a webhook receiver. Open the silence link in a browser with no Grafana session, confirm, and verify the silence exists with the expected matchers and duration. Verify that merely opening the link (as a chat-app link pre-fetch would) changes nothing.

**Acceptance Scenarios**:

1. **Given** a notification for a rule with response actions, **When** it is delivered to Slack (bot-token or incoming-webhook), Teams or email, **Then** it shows Acknowledge, Silence 1h, Silence 4h and Silence 24h buttons, plus one "Run: <action>" button for each manual action on the rule.
2. **Given** a webhook contact point, **When** a notification is delivered, **Then** the payload contains a `responseLinks` object with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action>` entries.
3. **Given** a user with no Grafana account, **When** they open a Silence link, **Then** they see a confirmation page describing exactly what will be silenced and for how long, and nothing is created until they press **Confirm**.
4. **Given** the confirmation page, **When** the user presses Confirm, **Then** the silence is created with the scope and duration shown on the page, and the action is recorded on the alert instance timeline.
5. **Given** a template that uses `responseLink "silence" "scope=labels" "matchers=region=…" "duration=8h"`, **When** the notification is rendered, **Then** the button silences only alerts matching that label matcher for 8 hours.
6. **Given** a silence link with no scope given, **Then** the silence matches exactly the labels of the alert instance; with `scope=rule` it matches every instance of the rule; with `scope=labels` it matches the supplied matchers. With no duration it lasts 1 hour.
7. **Given** a person edits the `duration`, `scope`, `matchers` or `comment` in a link's address, **When** they open or confirm it, **Then** the link is rejected as invalid.
8. **Given** the org admin has turned response buttons off, **When** anyone confirms a link from an older message, **Then** the request is refused with a clear message.

---

### User Story 3 - Run a manual action with one click, with a record of what happened (Priority: P2)

A responder opens the alert instance (in the alert list, the instance view, or from a notification's "Run: <action>" button), chooses **Run action**, supplies any inputs, and confirms. The action runs and the result is visible on the run page and the instance timeline.

**Why this priority**: Manual mode covers the many alerts where a human should decide, and it is the base on which approvals are built.

**Independent Test**: Attach a manual action to a rule, make an instance fire, run the action as an Editor from the instance's Run action menu, and verify a run record exists with the request and response. Open the notification's Run button and verify it requires a Grafana login.

**Acceptance Scenarios**:

1. **Given** a manual action on a firing instance, **When** an Editor in the rule's folder chooses it from the Run action menu and fills in required inputs, **Then** a run is created with trigger "manual" and the requester recorded.
2. **Given** a Viewer, **When** they look at the instance, **Then** they can see the actions and their runs but cannot start a run.
3. **Given** a person who is not logged in, **When** they press a "Run: <action>" button in a notification, **Then** they are taken to Grafana to log in, and then land on the page to confirm the run.
4. **Given** required inputs are missing or invalid, **When** the user tries to run, **Then** the run is not created and the problem is shown next to the field.
5. **Given** the action is not attached to that rule, or the instance is not currently part of that rule, **When** a run is requested, **Then** it is refused.

---

### User Story 4 - Approval before risky actions run (Priority: P2)

An action author marks an action **Requires approval** with a quorum of 1, 2 or 3. Every run of it (automatic or manual) waits as *Pending approval*. Approvers are notified and can **Approve** or **Reject** it. Only approvals from different people, none of whom requested the run, count. When the quorum is reached the run executes. Pending runs expire after 2 hours.

**Why this priority**: Production changes such as rollbacks cannot be released without this control, and it is the main ask from the bank design partner.

**Independent Test**: Mark an action as requiring approval with quorum 2, request a run as user A, and verify that nothing is sent. Approve as A (not counted), as approver B (not yet run) and as approver C (runs). Verify the request is sent exactly once after the second counted approval.

**Acceptance Scenarios**:

1. **Given** quorum 2, **When** the requester and one different approver approve, **Then** only the different approver's approval counts and the run stays pending.
2. **Given** quorum 2, **When** two different approvers approve, **Then** the run executes and both see the result on the run page.
3. **Given** an approver has already approved, **When** they press Approve again, in Grafana or from a chat message, **Then** they see "Already approved by you" and no error.
4. **Given** a run that has been pending for 2 hours, **Then** it is marked expired and can no longer be approved or executed.
5. **Given** any approver rejects the run, **Then** it is marked rejected and is never executed.
6. **Given** a user without the approve permission, **When** they try to approve, **Then** they are refused.
7. **Given** an automatic action that requires approval, **When** the instance fires, **Then** a pending run is created (not executed), and approvers can act on it.
8. **Given** two approvers approve at the same instant on different replicas, **Then** the run executes exactly once.
9. **Given** the action is edited while a run is pending, **Then** the run still executes (if approved) exactly the request that approvers were shown.

---

### User Story 5 - Understand and debug what ran (Priority: P2)

Any member of the rotation, including Viewers, can open a run and see the action, rule, instance, trigger, who asked, approvals, the request as sent, the response (status, headers and the first 4 KiB of the body), duration and error. Authors can copy the request as a curl command. Runs appear on the alert instance timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**.

**Why this priority**: It addresses the complaint "nobody can see from Grafana whether the job ran or what it returned" and makes failures diagnosable.

**Independent Test**: Run an action against an endpoint that answers 400. Open the run and verify that the request and response are shown, that secure values are masked, and that the copied curl command reproduces the request.

**Acceptance Scenarios**:

1. **Given** a failed run, **When** a Viewer who can read the rule opens it, **Then** they see the request as sent, the response and the error.
2. **Given** a run whose request included a secure header, **When** anyone views it or copies it as curl, **Then** the secure value is replaced by a placeholder and never shown.
3. **Given** a user who cannot read the rule's folder, **When** they request its runs, **Then** they get nothing for that rule.
4. **Given** runs older than the retention period (default 30 days), **Then** they are removed.
5. **Given** the runs list, **Then** it can be filtered by rule, action and state.

---

### User Story 6 - Build and test actions in the library (Priority: P2)

An action author creates, edits, tests and deletes actions in an org-wide library. HTTP request actions have method, URL, headers (any can be secure), body, accepted status codes (default 2xx) and a timeout (default 10 s, maximum 60 s), with templates available in URL, header values and body. Grafana actions perform an operation inside Grafana (create silence, add annotation, pause rule, or a general Grafana API request). Each action declares inputs (name, type, default, required). **Test** renders and sends the action against a sample instance or a real one chosen by the author, and shows status, headers and body.

**Why this priority**: Without a library there is nothing to attach, but a minimal library is covered by the P1 story. The richer editor and Grafana-type actions are incremental.

**Independent Test**: Create an HTTP action with a secure header, reopen it and verify the secure value is never shown (only that it is secure). Use Test against a sample instance and verify the rendered request and response are shown.

**Acceptance Scenarios**:

1. **Given** a saved action with a secure header, **When** it is read through the UI or API, **Then** the secure value is replaced by an indicator that it is secure.
2. **Given** an edit that leaves a secure header untouched, **When** it is saved, **Then** the stored secret is kept.
3. **Given** a template that references a missing label, **When** Test runs, **Then** the author sees the rendered result and a warning that the value is empty.
4. **Given** the template is syntactically invalid, **When** the author saves, **Then** the save is refused with the error location.
5. **Given** an action attached to rules, **When** someone tries to delete it, **Then** they are told which rules use it, and the deletion is refused until it is detached. (Decision recorded in Assumptions.)
6. **Given** a timeout above 60 s, **Then** the save is refused.

---

### User Story 7 - Attach actions to rules (Priority: P2)

In the rule editor, a **Response actions** step lets a rule author pick any action from the library, fill in its inputs and choose Automatic or Manual mode, optionally also running on resolve. Attachments are also manageable through provisioning (file provisioning and Terraform) as part of the rule.

**Why this priority**: It connects library to alerts, but P1 stories can be demonstrated with minimal attachment support.

**Independent Test**: Attach an action to a rule in the editor, export or provision the rule, and verify the attachment round-trips unchanged.

**Acceptance Scenarios**:

1. **Given** the rule editor, **When** the author adds an action with required inputs left empty, **Then** the rule cannot be saved until they are filled.
2. **Given** a provisioned rule with attachments, **When** it is read back, **Then** the attachments are identical.
3. **Given** a rule that is a data-source-managed rule, **Then** the Response actions step is not offered.
4. **Given** an action that was deleted or changed in an incompatible way, **Then** the rule shows a visible problem rather than silently skipping.

---

### User Story 8 - Safe Grafana-side operations (Priority: P3)

Grafana actions (create silence, add annotation, pause rule, Grafana API request) keep working when their author leaves the company or loses access, because they do not run as the author. They also cannot be used to gain privileges that the author does not hold.

**Why this priority**: It is needed for built-in operations and the design partners' continuity concern, and it is the area with the highest security risk.

**Independent Test**: Create a "Pause rule" action as an Editor, attach it, remove the author's access, fire the alert, and verify it still runs. As an Editor, try to create a Grafana API request action and verify it is refused.

**Acceptance Scenarios**:

1. **Given** a Pause rule action authored by a user who has since been deleted, **When** it runs, **Then** it succeeds.
2. **Given** an Editor, **When** they try to create or edit a Grafana API request action, **Then** it is refused; an Admin can create it.
3. **Given** a Grafana action, **When** it runs, **Then** it can affect only the resources its operation allows (see FR-035), and it is rejected, with the reason recorded, if it tries anything else.
4. **Given** a Grafana action run, **Then** the run record names the identity that performed it and, for manual and link runs, the person who asked.

---

### Edge Cases

- **Replica disagreement**: replicas evaluating the same rule must still agree on whether a run already exists for an episode; a delayed replica must never produce a second run.
- **Flapping alerts**: an instance that goes Normal → Alerting → Normal → Alerting quickly creates one run per firing episode, not one per evaluation.
- **Instance disappears**: a manual or approval-pending run for an instance that has since resolved. Manual runs on a resolved instance are refused; a pending run that was already created stays valid until it expires.
- **Rule deleted, paused or changed** while a run is pending: the run executes only if the action is still attached and the rule still exists. Otherwise it is marked failed with the reason.
- **Action deleted or edited** while runs are pending: see US4 scenario 9; deletion is refused while attached.
- **Rendered URL is invalid** (empty label produces an empty host) or points to a non-http(s) scheme: the run fails before anything is sent, with the reason recorded.
- **Redirects**: followed, but secure headers are not forwarded to a different host than the original.
- **Large responses**: only the first 4 KiB of the body is recorded; the response is not otherwise limited in a way that causes the request to fail.
- **Rate limit reached**: runs beyond the per-org per-minute cap are not sent; they are recorded as failed with a "rate limited" error and are visible.
- **Feature switched off** after use: no new runs are started, buttons are not added, and existing history stays readable until retention removes it.
- **Link opened twice, or by two people**: acknowledging twice is harmless; silencing twice does not create duplicate silences for the same scope and duration (or, if it does, they are shown to the user).
- **Link for a rule that no longer exists** or whose instance is gone: a clear message; no silence is created for non-existent rules.
- **Chat-app pre-fetch** of any link (GET) never changes anything.
- **Slack/Teams message threads**: the buttons are links only, so the chat message itself is not updated after someone responds.
- **Secret edits**: an author who is not allowed to see a secret can still keep or replace it, but never read it.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each org MUST have an action library. An action MUST have a name, description, type (HTTP request or Grafana), a list of inputs (name, type, default value, required flag) and type-specific settings. Names MUST be unique within an org.
- **FR-002**: HTTP request actions MUST support method, URL, headers, body, accepted status codes (default: any 2xx) and a timeout (default 10 s, maximum 60 s). Any header MUST be markable as secure.
- **FR-003**: URL, header values and body MUST be templates in the same template language as notification templates, able to use the alert's labels, annotations, values, the rule's UID and title, the attachment's inputs and the Grafana external URL. A template that fails to render MUST fail the run (or the test) with a visible error rather than send a partial request.
- **FR-004**: Secure header values MUST be stored encrypted, in the same way contact-point secrets are, and MUST NOT be returned by any interface or appear in any log or run record; an indicator that the header is secure is returned instead.
- **FR-005**: Grafana actions MUST support these operations: create silence, add annotation, pause rule and a general Grafana API request (method, path, templated body).
- **FR-006**: Authors MUST be able to Test an action against a sample alert instance, or a real instance they choose, and see response status, headers and body. Test MUST use the same execution behaviour as real runs and be recorded with the trigger "test". Test runs MUST NOT appear on an alert instance's timeline and MUST NOT count towards the per-org run cap.
- **FR-007**: Deleting an action that is attached to any rule MUST be refused, listing the rules that use it.

**Attaching actions to rules**

- **FR-008**: The rule editor MUST offer a **Response actions** step for Grafana-managed rules, where the author picks any library action, fills in its inputs and chooses Automatic or Manual mode, and may additionally choose "run on resolve". "Run on resolve" MUST default to off for every action type.
- **FR-009**: Attachments MUST be part of the rule definition and MUST be readable and writable through both the existing rule APIs and the new-style rule resource, so that provisioning and Terraform can manage them. Rules in data-source-managed rulers MUST NOT support attachments.
- **FR-010**: An automatic action MUST run exactly once per alert instance per firing episode, regardless of the number of evaluations or of Grafana replicas, and without any new infrastructure beyond the database Grafana already uses. If two replicas race, the loser MUST NOT send a request.
- **FR-011**: A manual action MUST be runnable from the alert instance's **Run action** menu (alert list and instance view) and from the "Run" buttons in notifications.

**Approvals**

- **FR-012**: An action author MUST be able to mark an action **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST wait in *Pending approval* until the quorum is met.
- **FR-013**: An approval MUST count only if the approver holds the approve permission, is not the person who requested the run, and has not already approved that run. Automatic runs have no human requester, so any approver may approve them. The approval and execution steps MUST be safe under simultaneous requests: a run MUST execute at most once, and one person's approval MUST count at most once.
- **FR-014**: A pending run MUST expire after 2 hours and never execute after expiry. Any rejection MUST end the run as rejected.
- **FR-015**: Approving again MUST never show an error. It MUST show "Already approved by you", whichever surface was used first.
- **FR-016**: Approvers MUST be shown exactly what will be sent (the rendered request with secure values masked), and an approved run MUST execute exactly that request, even if the action is edited meanwhile.
- **FR-017**: Approve and Reject MUST require a normal Grafana login, never a response link alone. Notifying approvers in chat is done with a link that takes them to the run page.

**Response buttons and links**

- **FR-018**: Slack (bot-token and incoming-webhook), Microsoft Teams and email notifications for a rule with response actions MUST carry buttons: Acknowledge, Silence 1h, Silence 4h, Silence 24h and one "Run: <action>" per manual action. Webhook payloads MUST carry the same links in a `responseLinks` object. Existing contact points MUST work without any extra setup.
- **FR-019**: Acknowledge and Silence MUST work from the link without a Grafana login. Run MUST require a Grafana login (from US3).
- **FR-020**: Opening a link MUST never change state. State changes only after an explicit confirmation on a Grafana page that states what will happen.
- **FR-021**: Template authors MUST be able to add their own response buttons in any notification template, with the operation and its parameters (`duration`, `scope`, `matchers`, `comment`). The template preview MUST render such links against sample data.
- **FR-022**: Silence scope MUST be `instance` (default; matchers equal to the alert instance's labels), `rule` (all instances of the rule) or `labels` (the given matcher list). Duration MUST default to 1 hour and MUST NOT exceed a maximum (see Assumptions). A link MUST be bound to all of its parameters: changing any of them MUST invalidate it. Links MUST stay valid while the rule exists. A link MUST only be able to act on the rule and instance it was issued for.
- **FR-023**: A silence or acknowledgement made from a link MUST be attributed on the instance timeline and in the silence's comment. If the person is logged in, they MUST be identified by their account; otherwise the confirmation page MUST ask for a name, which MUST be recorded and displayed as unverified.
- **FR-024**: Org admins MUST be able to turn response buttons off for their org. Existing messages keep their links, but confirming them MUST be refused.

**Run history**

- **FR-025**: Every run MUST be recorded with: action, rule, alert instance, trigger (automatic, manual, link or test), who asked, approvals and decisions (with the source surface), the request as sent (method, final URL, headers, body) with secure values masked, the response status, headers and the first 4 KiB of the body, duration, the number of attempts and any error.
- **FR-026**: Runs MUST be visible on the instance timeline, on the rule's **Runs** tab and on **Alerting → Response actions → Runs**, filterable by rule, action and state.
- **FR-027**: Anyone who can read a rule MUST be able to see its runs, including request and response; nobody else MUST be able to see them. Run history MUST NOT be affected by the person who authored the action.
- **FR-028**: **Copy as curl** MUST reproduce the request as sent, with secure values replaced by clearly marked placeholders.
- **FR-029**: Run records MUST be kept for 30 days by default and be configurable by the operator.

**Execution**

- **FR-030**: HTTP requests MUST use the same outbound connection behaviour (proxy, TLS, timeouts) as webhook contact points and MUST follow redirects. Secure header values MUST NOT be sent to a host other than the one in the original rendered URL.
- **FR-031**: If an action has any secure header, the host portion of its URL MUST NOT contain template expressions, so alert data can never decide where a secret is sent. Rendered URLs MUST be http or https only.
- **FR-032**: A response MUST be accepted only if its status matches the accepted codes. A run MUST end in a visible final state (succeeded, failed, rejected or expired), never be left running indefinitely.
- **FR-033**: Automatic runs that fail with a network error or a 5xx response MUST be retried twice with backoff, as part of the same run. Manual runs MUST NOT be retried automatically.
- **FR-034**: Executions MUST be capped per org per minute (default 60, operator-configurable). Excess runs MUST be recorded as failed with a rate-limit error and MUST NOT be silently dropped.
- **FR-035**: Grafana actions MUST run under a dedicated, org-scoped identity that does not depend on any person's account and is created automatically when first needed. That identity MUST NOT hold the Admin role. It MUST hold only the permissions needed for the built-in operations, limited to the rule's own folder and the alerting resources that belong to it (silences, annotations on the rule's instances, pausing the rule).
- **FR-036**: The general **Grafana API request** operation can reach beyond a single rule's resources. Therefore only Admins MUST be able to create or edit such actions, and such actions MUST require approval (quorum of at least 1) that cannot be turned off.
- **FR-037**: Every Grafana action run MUST record the identity used and, where one exists, the person who requested it.

**Permissions**

- **FR-038**: The following permissions MUST exist: read actions (Viewer, Editor, Admin by default), write actions (Editor, Admin), approve actions (Admin; assignable to users and teams), with matching predefined roles for custom role setups.
- **FR-039**: The library MUST be org-wide: a rule author in any folder may attach any library action. Viewing an action never reveals secure values.
- **FR-040**: Starting a manual run MUST require edit-level access to the rule's folder in addition to being able to see the instance. A Viewer, including one who can see the instance, MUST be able to see runs but not start them.
- **FR-041**: Creating, editing and deleting actions MUST be refused unless the user holds the write permission; approving MUST be refused unless the user holds the approve permission.

**Rollout, configuration and observability**

- **FR-042**: The whole feature MUST be behind a feature toggle (off by default in public preview, on by default at general availability) and an operator setting that can disable it. When disabled: no action runs, no buttons or links are added, and new runs are not accepted; existing history stays readable until retention removes it.
- **FR-043**: The operator MUST be able to configure the run-history retention and the per-org cap on executions per minute.
- **FR-044**: The system MUST expose counters for runs (by type, trigger, state), run durations (by type), approvals (by decision) and response-link uses (by operation), and write one info log line per run with org, rule, action, run, trigger, state and duration. Log lines and metrics MUST NOT contain secret values or alert-derived free text as labels.
- **FR-045**: Usage statistics MUST report the number of actions per type, attachments per mode and the share of runs started from links.
- **FR-046**: Documentation MUST include recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, and a Terraform resource for actions and for attachments on rule groups.

### Key Entities

- **Action**: A reusable, org-wide definition: name, description, type, inputs, type-specific settings, whether it requires approval and its quorum, secure values, and who created and last changed it.
- **Action attachment**: Links an action to a rule with its input values, a mode (automatic or manual) and an on-resolve flag. Part of the rule.
- **Run**: One execution (or attempted execution) of an action for a rule and alert instance, with trigger, requester, state, the request as sent, the response, attempts, error and timing. Also holds a uniqueness key to guarantee once-per-episode behaviour.
- **Approval**: A decision (approve or reject) by one person on one run, with the surface it came from. At most one per person per run.
- **Acknowledgement**: A record that someone acknowledged a particular alert instance, with who (account or unverified name) and when.
- **Response link**: A tamper-proof address, bound to an org, rule, alert instance, operation and all parameters, that leads to a confirmation page.
- **Alerting actions identity**: The per-org non-human identity under which Grafana actions run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With three replicas evaluating the same rule, 100% of firing episodes in a test of at least 1,000 episodes produce exactly one run and one outbound request per automatic action.
- **SC-002**: A chat-only responder with no Grafana account can silence an alert from a notification in 3 interactions or fewer (open link, confirm) and under 30 seconds on a mobile phone.
- **SC-003**: Opening any response link without confirming changes nothing in 100% of tests, including simulated chat-app pre-fetches.
- **SC-004**: An action that requires approval never sends a request before the quorum of different, non-requesting, authorised approvers is reached, in 100% of tests including concurrent and repeated approvals.
- **SC-005**: Any response link whose parameters have been altered is rejected in 100% of tests.
- **SC-006**: Secure header values are absent from 100% of API responses, run records, curl output, logs and metrics in tests that search for them.
- **SC-007**: An author can create, test and attach a working HTTP action (like the AWX example) in under 10 minutes without reading documentation beyond the in-product help.
- **SC-008**: For 95% of automatic runs, the run's request and response are visible on the alert instance timeline within 10 seconds of the run finishing.
- **SC-009**: A Viewer can view 100% of run details for rules they can read, and cannot start a run, approve, or change an action, in tests.
- **SC-010**: Existing Slack, Teams, email and webhook contact points keep working with no reconfiguration, and notification delivery success rate does not fall when the feature is on.
- **SC-011**: Support tickets about "webhook fired twice", "how to pass labels to automation" and "what did our webhook send" fall by at least 50% among orgs using the feature, within two quarters of general availability.
- **SC-012**: A Grafana action keeps running successfully after its author's account is deleted, in 100% of tests.

## Assumptions

These are decisions made while writing this specification, since nobody was available to answer questions. Items 1–8 depart from or add to the source PRD to close security or consistency gaps; they should be confirmed by the PRD owner and Access Control reviewers.

1. **Running a manual action needs edit access, not just view access (FR-040).** The PRD's goal G5 says Viewers cannot run actions, but its API table lets anyone who can view the instance start a run. The goal is treated as correct.
2. **The Grafana actions identity is not Admin (FR-035–FR-037).** The PRD has Editors write actions that run as an Admin service account, which would let any Editor perform any Admin operation through the "Grafana API request" operation. This spec limits the identity's permissions, restricts the general API request to Admins and always requires approval for it. Per-operation, folder-scoped permissions remain valid for the other built-in operations.
3. **Response links are bound to all parameters (FR-022).** The PRD signs only org, rule, instance and operation, which would let anyone with one link change the duration, scope or matchers, for example to silence unrelated alerts.
4. **Secure values are masked in run records and curl output (FR-004, FR-025, FR-028).** The PRD stores the request "exactly as sent" while letting Viewers read it, which would expose secrets. Masked values are the only deviation from "as sent".
5. **Secrets are never sent to a host decided by alert data or by a redirect (FR-030, FR-031).** The URL may be templated, but not the host when a secure header is present.
6. **Uniqueness and approval counting must hold under concurrency (FR-010, FR-013).** The PRD's check-then-insert flow can race across replicas. Meeting this with the existing database only (no new infrastructure) is a design requirement for planning.
7. **Unverified attribution for no-login responders (FR-023).** The PRD example shows "Silenced for 4h by @jonas" in the Slack thread. Link buttons cannot update the chat message and the responder has no verified identity, so the name is recorded in Grafana as unverified and the chat message is not edited.
8. **Silence duration has a maximum of 7 days** for link-created silences, to limit damage from a leaked link. Operators may be given a setting for it at planning time.
9. **Links do not expire**, as stated in the PRD, because responders return to old threads. The binding to the rule and instance (FR-022), the org-level off switch (FR-024) and the confirmation step are the controls.
10. **Open question 1 (preset gallery):** not in public preview; revisit for general availability.
11. **Open question 2 (Teams `Action.Execute`):** out of scope. Link-open buttons are used.
12. **Open question 3 (run on resolve default):** off for all modes and action types, including Pause rule (FR-008).
13. **Open question 4 (last run status in the rule list):** shown only on the rule's detail page and Runs tab in this release.
14. **Deleting an attached action is refused (FR-007)**, rather than silently detaching it, so rules are never left without the remediation their authors expect.
15. **Rate limiting (FR-034)** counts real runs only, not tests, and failed runs are visible so that an alert storm is not silent.
16. **Test runs (FR-006)** are stored with the same retention as other runs but not shown on instance timelines. The PRD's run-record list omits "test" as a trigger, but its data model includes it.
17. **Retries stay inside one run (FR-033)**, so deduplication is unaffected. Jobs that are not safe to repeat should use approval or be idempotent; this is called out in documentation.
18. **Chat approvals**: approvers are notified by a message with a link to the run page. Approval itself happens in Grafana after login, since there is no interactive chat integration.
19. **Scope**: Grafana-managed rules only; no shell or local-command actions; no escalation or paging; no AI suggestions (as in the PRD's non-goals).
20. **Targets and dates** (public preview 13.3, general availability 13.5, Grafana Cloud from 2027-04-07) are release-planning facts and do not affect the requirements above.
21. **Response content visibility**: response bodies may contain data the responder would not otherwise see; anyone who can read the rule sees the first 4 KiB. Authors are advised in the docs not to return secrets from automation endpoints.
