# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Alert Response Actions — let teams define actions once in an org library, attach them to Grafana-managed alert rules, and run them automatically or on demand (from Grafana, Slack, Teams or email), with an optional multi-person approval step, response buttons (acknowledge / silence) that work for people without a Grafana login, and a full run history. Gated by the `alertingResponseActions` feature toggle. Source: PRD rev 5, ALERT-4127."

## Overview

When an alert fires, the next step is usually a well-known remediation (restart a worker, drain a service, roll back a deploy, flip a flag) followed by acknowledging or silencing the noise. Today this is manual copy-pasting between Grafana, an automation tool and chat, or an unreliable webhook that fires on every notification, passes no inputs, shows no result and has no human gate. This feature lets a team define actions once, attach them to alert rules, run them automatically or with one click, require approval for risky ones, respond from chat, and see exactly what ran.

## Clarifications

### Session 2026-12-24

No stakeholder was available. The decisions below were taken by the spec author. Items 1–7 resolve PRD open questions and gaps; items 8–14 resolve places where the PRD contradicts its own goals or leaves a security-relevant gap. Each is carried into Requirements or Assumptions.

- Q: Preset gallery in preview? → A: No. Deferred to GA; docs recipes ship instead.
- Q: Teams buttons: open-URL or in-place execute? → A: Open-URL buttons only. Revisit when bot registration exists.
- Q: Default for "run on resolve"? → A: Off for every mode and action type. No action type is special-cased.
- Q: Last run status in the rule list? → A: Not in this release. Shown on the rule's detail page and Runs tab only.
- Q: Who may start a manual run? PRD G5 says Viewers cannot run; the PRD API table lets anyone who can see the instance (Viewers) do so. → A: Goal G5 wins. Running requires Editor-level rights on the rule's folder, in addition to seeing the instance.
- Q: Run records store "the request exactly as sent", but secure headers are meant to be never returned. → A: Secure header values (and any value derived from them) are always masked in run records, run detail, Copy as curl and Test output. Run history is readable by Viewers, so unmasked secrets would defeat FR-004 and G5.
- Q: Grafana actions run as an Admin service account, while Editors can author actions. → A: Authoring must not be a privilege-escalation path. The service account holds only the narrow permissions needed by the built-in operations; the free-form "Grafana API request" action may be created and edited only by Admins in this release.
- Q: Response-link signature covers only org, rule, fingerprint and operation, so anyone holding a link could alter duration, scope or matchers. → A: The signature must cover every parameter on the link; any change makes the link invalid.
- Q: Links "stay usable as long as the rule exists" while granting a no-login capability. → A: Links remain usable for a bounded, configurable window (default 7 days) rather than forever; expired links show a clear message. Responders scrolling further back use Grafana.
- Q: Duplicate prevention across HA replicas via "look up then insert" can double-fire under simultaneous evaluation. → A: Exactly-once-per-episode must hold even when replicas act at the same instant.
- Q: Same race for approvals (two simultaneous approvals, or approval racing expiry/rejection). → A: Each run executes at most once, and an approval is counted at most once per person, regardless of timing.
- Q: Action URLs are templates filled from alert labels, executed from the Grafana server. → A: Allowed by design (in-cluster use case) but guarded: label values that fill URL parts cannot change the host the author intended unless the author deliberately templated the host; outbound destinations follow the instance's existing outbound-request restrictions; cloud-metadata addresses are never reachable.
- Q: Redirects are followed, which may forward credentials to another host. → A: Secure headers are not forwarded to a different host than the original.
- Q: How are approvers told a run is pending, and how does the Slack thread show "Silenced by @jonas"? → A: Pending runs are always listed in Grafana and surfaced to approvers through the rule's existing notification channels. In-thread chat updates require chat-app interactivity, which is out of scope; the confirmation page shows the outcome instead.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatic remediation when an alert fires (Priority: P1)

An action author defines an HTTP action (for example "Restart ingestion worker" calling an AWX job template, with a secure token header and a body filled from the alert's labels), tests it against a real alert instance, and a rule author attaches it to a rule in Automatic mode. When the rule's alert instance starts firing, the action runs once, and the result is visible on the alert instance's timeline.

**Why this priority**: This is the core value: closing the gap between "alert fired" and "fix applied", and replacing double-firing webhooks. Everything else builds on the library, attachment and run record.

**Independent Test**: Create an HTTP action pointing at a test HTTP endpoint, attach it as Automatic to a rule, make the rule fire for one instance across many evaluations (including on a multi-replica deployment), and verify the endpoint received exactly one correctly rendered request and a run record exists.

**Acceptance Scenarios**:

1. **Given** an action whose body references `.Labels.host`, **When** the author presses Test and selects an alert instance with `host=ingest-07`, **Then** the rendered request is sent and the response status, headers and body are shown.
2. **Given** an Automatic action attached to a rule, **When** an instance moves to firing and the rule is then evaluated many more times while still firing, **Then** exactly one run exists for that instance and episode.
3. **Given** a deployment with three replicas that all evaluate the rule, **When** the instance starts firing, **Then** the target receives exactly one request, even if replicas evaluate at the same moment.
4. **Given** the same instance resolves and fires again later, **When** the new firing episode starts, **Then** a new run is created for the new episode.
5. **Given** an action marked "also run on resolve", **When** the instance returns to normal, **Then** one additional run is created for the resolution.
6. **Given** the target answers with a network error or a 5xx, **When** the run was automatic, **Then** it is retried twice with backoff and the record shows the final outcome and attempts.
7. **Given** the target answers with a status not in the accepted codes, **When** the run completes, **Then** it is marked failed with the status and body excerpt.

---

### User Story 2 - Acknowledge and silence from chat without a login (Priority: P1)

A responder (including NOC staff with no Grafana account) sees an alert in Slack, Teams or email with Acknowledge and Silence 1h/4h/24h buttons. Pressing one opens a small Grafana confirmation page; pressing Confirm acknowledges the alert or creates the silence.

**Why this priority**: "Silence from Slack" is the most requested alerting capability from design partners and the community, and it is independently valuable with no actions configured beyond enabling the feature on a rule.

**Independent Test**: Send a notification for a rule to a chat contact point, open the Silence 4h link from a browser with no Grafana session, confirm, and verify a matching 4-hour silence exists and the acknowledgement/silence appears in history.

**Acceptance Scenarios**:

1. **Given** a notification for a rule that has Response Actions, **When** it is delivered to Slack (bot token or incoming webhook), Teams or email, **Then** it contains Acknowledge, Silence 1h, Silence 4h and Silence 24h buttons, plus one "Run: <action>" button per Manual action.
2. **Given** a webhook contact point, **When** a notification is sent, **Then** the payload includes a `responseLinks` object with the same links.
3. **Given** a person with no Grafana account, **When** they open a Silence link, **Then** they see a confirmation page and nothing changes until they press Confirm (link previews by chat apps do not trigger anything).
4. **Given** the confirmation, **When** Confirm is pressed on a default silence link, **Then** a silence is created whose matchers equal the alert instance's labels, with the duration on the link.
5. **Given** an Acknowledge link, **When** confirmed, **Then** an acknowledgement is recorded on the instance's timeline with who acknowledged.
6. **Given** a link whose parameters were edited (e.g. duration or matchers), **When** it is opened or confirmed, **Then** it is rejected as invalid and nothing is created.
7. **Given** a link older than the validity window, or an org where response buttons are turned off, **When** opened or confirmed, **Then** the action is refused with a clear message and nothing is created.
8. **Given** a Run or Approve link, **When** opened, **Then** the user is taken into Grafana and must log in before continuing.

---

### User Story 3 - Manual run and run history for debugging (Priority: P2)

A responder runs a Manual action from the alert instance's "Run action" menu or from a "Run: <action>" button. Anyone who can read the rule can open the run and see the exact request sent next to the response; an author uses this to fix a failing template and can copy the request as a curl command.

**Why this priority**: Manual mode and the run record make actions trustworthy and debuggable for the whole rotation, but automatic mode (US1) delivers value first.

**Independent Test**: Attach a Manual action, run it from an alert instance as an Editor, then open the run as a Viewer and verify request, response, duration and the curl command (with secrets masked).

**Acceptance Scenarios**:

1. **Given** an Editor in the rule's folder who can see an instance, **When** they choose Run action and supply the inputs, **Then** a run is created with trigger manual and their identity as requester.
2. **Given** a Viewer, **When** they look at the instance, **Then** they can see actions and runs but cannot start a run, approve or edit anything.
3. **Given** a completed run, **When** any user who can read the rule opens it, **Then** they see action, rule, instance, trigger, requester, approvals, request (method, final URL, headers, body), response status and headers, first 4 KiB of the body, duration and error.
4. **Given** an action with a secure header, **When** its run, test result or curl export is viewed by anyone, **Then** the secure value is masked everywhere.
5. **Given** a run, **When** the user chooses Copy as curl, **Then** they get a curl command reproducing the request with secrets replaced by a visible placeholder.
6. **Given** runs exist, **When** a user views the alert instance timeline, the rule's Runs tab or the global Runs page, **Then** the runs appear, filterable by rule, action and state, limited to rules the user can read.
7. **Given** run records older than the retention period (default 30 days), **When** retention is applied, **Then** they are removed.

---

### User Story 4 - Approval before risky actions run (Priority: P2)

An action author marks an action "Requires approval" with a quorum of 1, 2 or 3. Every run of it, automatic or manual, waits as Pending approval. Approvers who are not the requester approve; when the quorum is reached the run executes and the approver sees the result.

**Why this priority**: Required for production changes in regulated environments (Corvid Bank), but depends on actions and runs existing.

**Independent Test**: Mark an action as requiring quorum 2, start a run as user A, approve as users B and C, and verify it runs only after the second distinct approval; verify A cannot approve, B cannot count twice, and an untouched run expires after 2 hours.

**Acceptance Scenarios**:

1. **Given** an action requiring approval, **When** any run is created, **Then** it is Pending approval and nothing is sent to the target.
2. **Given** quorum 2, **When** two different approvers approve, **Then** the run executes once and both see the outcome on the run page.
3. **Given** the requester holds the approve permission, **When** they try to approve their own run, **Then** it does not count.
4. **Given** a user who already approved, **When** they press Approve again (in the UI, or in chat then in Grafana), **Then** no error is shown, they see "Already approved by you", and the count is unchanged.
5. **Given** a user without the approve permission, **When** they try to approve, **Then** it is refused and does not count.
6. **Given** two approvers approving at the same moment on the final needed approval, **When** both complete, **Then** the run executes exactly once.
7. **Given** a pending run with no decision for 2 hours, **When** the time passes, **Then** it becomes Expired and can no longer be approved.
8. **Given** an approver rejects, **When** the run is rejected, **Then** it never executes and cannot be approved afterwards.
9. **Given** an automatic action requiring approval, **When** the instance starts firing, **Then** one pending run is created for the episode (no duplicates across replicas).

---

### User Story 5 - Actions that operate Grafana itself (Priority: P3)

An author creates a Grafana-type action (Create silence, Add annotation, Pause rule, or Grafana API request) that keeps working after its author changes team or leaves.

**Why this priority**: Useful and requested, but smaller audience than HTTP actions, and the highest-risk part, so it follows the core.

**Independent Test**: Create a Pause rule action as an Editor, attach it Manual, run it, verify the rule is paused; delete the author's account and run again to verify it still works.

**Acceptance Scenarios**:

1. **Given** a Grafana action with a built-in operation, **When** it runs, **Then** it performs the operation regardless of the author's current access and the run is recorded with the operation and outcome.
2. **Given** an Editor, **When** they try to create or edit a "Grafana API request" action, **Then** it is refused; an Admin can create it.
3. **Given** any Grafana action, **When** it runs, **Then** it can only perform what its operation allows (for example, a Create silence action cannot delete dashboards) and every operation is attributable to the actions identity in audit logs.
4. **Given** the action's author later loses all access, **When** the action next runs, **Then** it still works.

---

### User Story 6 - Team-specific response buttons in notification templates (Priority: P3)

A notification template author adds their own response buttons, for example "Silence region 8h" that silences by a label matcher built from the alert, using a template function with the operation and parameters.

**Why this priority**: Customisation on top of the default buttons.

**Independent Test**: Add a template with a custom silence button, send a test notification, confirm the link, and verify the silence matches the label matcher and duration.

**Acceptance Scenarios**:

1. **Given** a template using the response link function with scope `labels`, matchers and duration, **When** a notification renders, **Then** a link carrying those parameters is produced.
2. **Given** scope `instance` (default), `rule` or `labels`, **When** confirmed, **Then** the silence matches respectively the instance's labels, the rule's identity label, or the given matchers; duration defaults to 1h.
3. **Given** the template preview, **When** a template with response links is previewed, **Then** links render against sample data.
4. **Given** an invalid operation or malformed parameter, **When** the template is saved or rendered, **Then** the author gets a clear error and no broken link is sent.

---

### User Story 7 - Admin and operator control (Priority: P3)

An org admin can turn response buttons off for their org. An instance operator can enable/disable the feature, set run retention and a per-org execution cap.

**Why this priority**: Safety valves and rollout control.

**Independent Test**: Turn buttons off in an org and verify new notifications omit them and previously sent links are refused; set the cap to a low number and verify excess runs are not executed and are visibly marked.

**Acceptance Scenarios**:

1. **Given** buttons off for an org, **When** notifications render, **Then** no response buttons are added; **and** old links are refused.
2. **Given** a per-org cap on executions per minute, **When** the cap is exceeded, **Then** further runs are not executed, are recorded as failed with a clear reason, and the cap is per org.
3. **Given** the feature toggle is off, **When** any user uses the product, **Then** no action UI, API, buttons or background activity is present.

---

### Edge Cases

- An action is deleted or edited while attached to rules or while runs are pending: deletion of an in-use action is blocked or clearly warns listing the rules; pending runs keep the definition snapshot they were created with.
- A rule is deleted or moved to another folder: its links stop working; run history access follows the rule's current folder; history for a deleted rule is retained until retention expiry but readable only by admins.
- A template references a missing label: the render is shown in the run record (empty value), and Test and attach-time validation warn about empty required parts.
- A rendered URL points to a disallowed destination (cloud-metadata address, or a host the instance blocks): the run fails without sending and says why.
- The response body is larger than 4 KiB or is binary: truncated, shown safely, never executed as markup.
- A very large number of instances fire at once (alert storm): the per-org cap protects the target and Grafana; capped runs are visible, not silently dropped.
- Grafana restarts mid-run: a run left running is shown as failed or interrupted, never re-sent automatically if the request may already have been sent.
- Same instance fires in two rules with the same action: separate runs.
- A required input is missing at attach or manual-run time: rejected with a field-level error.
- A manual run is requested for an instance that is no longer firing: allowed only if the instance still exists in current state; otherwise refused.
- Approval is requested while the requester's permission is revoked: the revocation applies at approval time.
- Rule evaluation uses a data-source-managed rule: the Response actions step is not offered.
- A Slack/Teams/email contact point is used by a rule without Response Actions: no buttons are added.
- Link opened by a logged-in user versus anonymous: Acknowledge/Silence behave the same; the actor is recorded as the user when logged in, otherwise as an unverified chat responder.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each org MUST have an action library. An action MUST have a name, description, type (HTTP request or Grafana) and a list of inputs (name, type, default, required), plus type-specific settings. Names MUST be unique within the org.
- **FR-002**: HTTP actions MUST support method, URL, headers, body, accepted status codes (default any 2xx) and timeout (default 10 s, maximum 60 s). Any header MUST be markable as secure.
- **FR-003**: URL, header values and body MUST be templates that can use the alert's labels, annotations, values, rule UID, rule title, the attachment's inputs and the Grafana external URL.
- **FR-004**: Secure header values MUST be stored encrypted and MUST never be returned by any API or UI; a secure marker is returned instead. Editing an action MUST allow keeping an existing secure value without re-entering it.
- **FR-005**: Grafana actions MUST support the built-in operations Create silence, Add annotation, Pause rule, and Grafana API request (method, path, body template).
- **FR-006**: The action editor MUST provide a Test that renders the action against a sample instance or a real instance the author picks, sends it through the same execution path as real runs, and shows response status, headers and body (secrets masked).

**Attaching to rules**

- **FR-007**: The rule editor MUST offer a Response actions step for Grafana-managed rules, where the author picks any library action, fills its inputs and chooses Automatic or Manual mode, optionally also running on resolve. Data-source-managed rules are not supported.
- **FR-008**: An Automatic action MUST run exactly once per alert instance per firing episode, regardless of how many evaluations occur while firing and regardless of how many replicas evaluate it, including simultaneous evaluation.
- **FR-009**: A Manual action MUST be runnable from the "Run action" menu in the alert list and instance view, and from notification buttons, by users permitted under FR-021.
- **FR-010**: Attachments MUST be manageable through the rule APIs and provisioning (including Terraform and file provisioning) as part of the rule definition.

**Approvals**

- **FR-011**: An action MAY require approval with a quorum of 1, 2 or 3. Every run of it, whatever the trigger, MUST wait as Pending approval and MUST NOT send anything until the quorum is met.
- **FR-012**: An approval MUST count only if the approver holds the approve permission, is not the run's requester, and has not already approved that run. Reaching the quorum MUST execute the run exactly once. A pending run MUST expire 2 hours after creation.
- **FR-013**: Approving twice, or in chat then in Grafana, MUST NOT produce an error; the second attempt MUST say "Already approved by you" and not change the count.
- **FR-014**: Approvers MUST be able to reject; a rejected, expired or already-decided run MUST NOT be approvable or executable. Rejections are recorded with who and when.
- **FR-015**: Pending runs MUST be visible to approvers in Grafana and surfaced via the rule's existing notification channels with Approve/Reject links that require a Grafana login.

**Response buttons and links**

- **FR-016**: Slack (bot-token and incoming-webhook), Teams and email notifications for rules with Response Actions MUST include Acknowledge, Silence 1h/4h/24h and one Run button per Manual action. Webhook payloads MUST include the same links in a `responseLinks` object.
- **FR-017**: Acknowledge and Silence links MUST work without a Grafana login. Run and Approve links MUST require a normal Grafana login.
- **FR-018**: Opening a link MUST NOT change any state; only an explicit Confirm does.
- **FR-019**: Each link MUST be signed so that any change to the alert reference, operation or any parameter invalidates it. Links MUST be valid for a bounded period (default 7 days, configurable) and MUST be refused after the rule is deleted or when the org has turned response buttons off.
- **FR-020**: Notification template authors MUST be able to add response buttons in any notification template by naming an operation and its parameters (duration, scope, matchers, comment). Template preview MUST render links against sample data.
- **FR-021**: Starting a manual run MUST require that the user can see the instance and can edit the rule's folder content at Editor level or higher; Viewers MUST be unable to start, approve or edit.
- **FR-022**: Silences from links MUST support scope `instance` (default; matchers equal the instance's labels), `rule` (the rule's identity) or `labels` (given matchers), with duration from the link defaulting to 1h. A silence MUST NOT be created if its matchers would be empty or match everything. Silence duration MUST be capped (default 24h, configurable) unless a template author set a longer value explicitly in a signed template link.
- **FR-023**: Responses from the confirmation page MUST show the outcome. The actor MUST be recorded as the logged-in user, or as an unverified chat responder (with an optional self-entered name) when not logged in.
- **FR-024**: Response-link endpoints MUST be rate limited and MUST NOT reveal whether a rule or instance exists to unauthenticated callers beyond what a valid signed link already proves.

**Grafana actions and identity**

- **FR-025**: Grafana actions MUST run under a dedicated per-org service identity that survives personnel changes, created on first use, holding only the permissions required by the built-in operations.
- **FR-026**: The Grafana API request action MUST be creatable and editable by Admins only. The author MUST NOT be able to use Grafana actions to perform operations their own role could not perform, except for the narrowly defined built-in operations.
- **FR-027**: Silences created from links MUST be created through the same identity path and attributed to the responder (FR-023) in their comment.

**HTTP execution safety**

- **FR-028**: Requests MUST use the same outbound HTTP behaviour as the webhook contact point (proxy, TLS, timeouts) and follow redirects. Secure headers MUST NOT be sent to a different host than the original request.
- **FR-029**: Outbound destinations MUST follow the instance's outbound restrictions; cloud-metadata addresses MUST always be blocked. A blocked destination MUST fail the run with a clear reason.
- **FR-030**: Automatic runs failing with a network error or 5xx MUST be retried twice with backoff; manual and test runs MUST NOT be retried automatically. Retries MUST NOT create additional run records.
- **FR-031**: A per-org execution cap (default 60 per minute) MUST apply to all runs. Runs over the cap MUST be recorded as failed with an explicit reason.
- **FR-032**: The server MUST show template rendering errors on the run and MUST escape values when building structured bodies so alert content cannot break the request format.

**Run history**

- **FR-033**: Every run MUST produce a record: action, rule, folder, instance, trigger (automatic, manual, link, test), requester, approvals/rejections, request as sent (method, final URL, headers, body) with secrets masked, response status and headers (secrets masked), first 4 KiB of the body, duration, state and error. Test runs are visible only to action authors.
- **FR-034**: Runs MUST appear on the instance timeline, the rule's Runs tab and Alerting → Response actions → Runs, visible to everyone who can read the rule.
- **FR-035**: Copy as curl MUST reproduce the request as sent with secrets as visible placeholders.
- **FR-036**: Run records MUST be kept 30 days by default, configurable by the operator.
- **FR-037**: Acknowledgements MUST be recorded with rule, instance, actor and time and shown on the instance timeline.

**Permissions and rollout**

- **FR-038**: Three permissions MUST exist: read (Viewer, Editor, Admin), write (Editor, Admin) and approve (Admin by default, grantable to users and teams), with three matching built-in roles for custom setups. The library is org-wide; run visibility follows the rule's folder access.
- **FR-039**: The whole feature MUST be controlled by the `alertingResponseActions` toggle (off by default in preview, on by default at GA) and an operator setting; when off, no UI, API, links or execution exist.
- **FR-040**: Org admins MUST be able to turn response buttons off for their org.
- **FR-041**: The system MUST expose metrics for runs (by type, trigger and state), run duration, approvals (by decision) and link uses (by operation), log one line per run, and include usage statistics (actions per type, attachments per mode, share of runs from links). Metrics MUST NOT use unbounded labels (no rule, action, instance or user identifiers).
- **FR-042**: Documentation MUST include a Response actions section with recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes, and the Terraform resource and rule-group block MUST be available for provisioning.

### Key Entities

- **Action**: A reusable, org-wide definition (name, description, type, inputs, settings, approval requirement and quorum, secure values, author and timestamps).
- **Attachment**: Links an action to a rule: chosen inputs, mode (Automatic/Manual), run-on-resolve flag. Lives with the rule.
- **Run**: One execution record with identity key for once-only guarantees, trigger, requester, state (pending approval, approved, running, succeeded, failed, rejected, expired), request and response data, timings.
- **Approval**: A decision (approve/reject) by one user on one run, with source (UI, Slack, Teams).
- **Acknowledgement**: A record that an alert instance was acknowledged, by whom, when.
- **Response link**: A signed, time-limited reference to an alert instance, an operation and its parameters.
- **Actions identity**: The per-org service identity for Grafana actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For an Automatic action on a rule, 100% of firing episodes produce exactly one run per instance, including on three-replica deployments and under simultaneous evaluation (verified over at least 1,000 simulated episodes).
- **SC-002**: A responder with no Grafana account can silence an alert from a chat message in under 30 seconds and at most two taps/clicks after opening the message.
- **SC-003**: An action requiring approval never contacts its target before the quorum of distinct, permitted, non-requester approvers is met (zero violations across concurrency tests, including simultaneous final approvals and expiry races).
- **SC-004**: No secure header value appears in any API response, UI, run record, curl export, log line or metric label (zero occurrences in an automated scan of all outputs).
- **SC-005**: A link whose any parameter has been altered, that has expired, or whose org has buttons off creates no silence or acknowledgement in 100% of tests.
- **SC-006**: A Viewer can open any run for a rule they can read and see request and response within 2 clicks from the alert instance, and cannot start, approve or edit in 100% of attempts.
- **SC-007**: An author can go from a failed run to a corrected action using only the run page and Test, without consulting server logs (verified by usability test with at least 5 authors, 80% success).
- **SC-008**: Within two quarters of GA, support tickets about duplicate webhook-triggered jobs and passing alert labels to automation tools fall by at least 50% versus the prior two quarters (612 tickets baseline).
- **SC-009**: Existing alert rule evaluation and notification delivery times for orgs not using the feature are unchanged (within 5%), and enabling the feature adds no new infrastructure requirement.
- **SC-010**: At least three of four design partners run an Automatic or Manual action in production within one month of preview.

## Assumptions

- Scope is Grafana-managed rules only; data-source-managed rules, shell/script actions, escalation/paging and AI action suggestion are out of scope.
- The PRD's design partners (Northwind, Tessellate, Corvid, Marlow) represent the target personas; Cloud availability follows the PRD dates (preview 13.3, Cloud from 2027-04-07, GA 13.5).
- Existing alert state tracking, notification templating, contact points, secrets storage, signing keys, silences and the rule APIs are reused; no new infrastructure (cache, queue, worker, leader election) is introduced, and every replica keeps evaluating rules.
- Decisions in the Clarifications section are binding for planning. In particular: Viewers cannot run (FR-021), secrets are masked in all run output (FR-033), the Grafana API request action is Admin-only (FR-026), link signatures cover all parameters (FR-019), and links expire after a configurable window defaulting to 7 days (FR-019).
- Slack/Teams in-thread updates ("Silenced by …") require chat-app interactivity and are out of scope; the confirmation page is the feedback channel. Teams uses open-URL buttons only.
- Run-on-resolve defaults to off; no preset gallery in preview; last-run status in the rule list is not included in this release.
- Approver notifications reuse the rule's existing notification channels; no dedicated approver directory is introduced.
- Rule authors may attach any library action to rules in folders they can edit; because the library is org-wide, action settings (not secrets) are readable by all with read permission.
- Run retention default is 30 days; per-org cap default is 60 runs/minute; pending approval expiry is fixed at 2 hours; silence cap default 24h; all but the expiry are operator-configurable.
- Requirements are expressed as user-observable behaviour; implementation choices (storage layout, endpoints, package structure) belong to the plan.
