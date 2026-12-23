# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Alert Response Actions ("Fix it from the alert") — create and attach reusable actions to Grafana-managed alerts, run them automatically or on demand, respond from notifications, and record results with optional human approval.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure and run an alert action (Priority: P1)

An action author creates an organization-wide action that can call an external HTTP service or perform a supported operation in Grafana. They can use alert details and action inputs to fill in the request, protect sensitive header values, and test it against sample or real alert data. A rule author attaches the action to a Grafana-managed alert rule as automatic or manual. Responders can see the action's run and outcome alongside the alert.

**Why this priority**: This is the core value: move a routine remediation from alert-to-runbook-to-automation into the alert response flow, while making the result visible to the on-call rotation.

**Independent Test**: Create and test an action, attach it to a rule, trigger an alert instance, and verify the expected action outcome and run record. Separately invoke a manual action from an alert instance and verify its outcome.

**Acceptance Scenarios**:

1. **Given** an Editor with a recent alert instance and permission to manage actions, **When** they configure an HTTP action using alert labels and annotations and test it, **Then** they see the rendered request outcome, response status, headers, and body.
2. **Given** an action with a sensitive header value, **When** an authorized user views the action settings, **Then** the sensitive value is not returned and the header is identified as protected.
3. **Given** an action attached to a rule in automatic mode, **When** an alert instance begins a firing episode, **Then** the action runs once for that instance and episode and its result is recorded.
4. **Given** a manual action attached to a firing alert instance, **When** a permitted responder chooses Run action, **Then** the action runs or enters its approval flow and the run is visible from the alert.
5. **Given** an action request fails, **When** an authorized user opens its run record, **Then** they can inspect the recorded request and outcome, with protected credential values redacted, and copy a safe curl representation.

---

### User Story 2 - Acknowledge or silence from a notification (Priority: P1)

A responder using Slack, Microsoft Teams, email, or a connected webhook can acknowledge an alert or create a silence from the alert notification. A chat-only responder can confirm an acknowledgement or silence without signing in to Grafana. A responder who chooses to run an action or approve a run signs in to Grafana before proceeding.

**Why this priority**: On-call responders and NOC staff need to handle noise where they already work, including staff who do not have Grafana accounts.

**Independent Test**: Deliver a notification for a rule with response links, use its acknowledgement and silence choices without a Grafana account, then verify the resulting alert response and notification feedback. Verify action and approval links require Grafana sign-in.

**Acceptance Scenarios**:

1. **Given** a notification containing an acknowledgement link, **When** a recipient opens it and confirms, **Then** the alert instance records the acknowledgement and identifies the responder.
2. **Given** a notification containing a silence link, **When** a recipient confirms a supported duration, **Then** a silence is created for the selected alert instance, rule, or supplied label matchers as specified by the link.
3. **Given** a chat application pre-fetches a response link, **When** it makes a request to display the link, **Then** no acknowledgement or silence is created until a person confirms the operation.
4. **Given** a recipient selects Run or Approve, **When** they follow the link, **Then** Grafana requires normal authentication before the operation can continue.
5. **Given** a notification template author adds a response link with parameters, **When** the template is previewed and used for a notification, **Then** the link reflects the selected operation and supported parameters.

---

### User Story 3 - Approve a sensitive action (Priority: P2)

A responder requests an action that requires approval. The run waits for the configured number of distinct eligible approvers, none of whom may be the requester, before it executes. Approvers can approve or reject from Grafana or a supported chat notification.

**Why this priority**: Human approval makes production changes safer while keeping the response workflow close to the alert.

**Independent Test**: Request an approval-gated action, exercise requester, unauthorized, duplicate, reject, and quorum cases, and verify whether execution occurs and the run's final state.

**Acceptance Scenarios**:

1. **Given** an action requiring a quorum of one, two, or three approvals, **When** it is requested, **Then** it remains pending and does not execute until that many distinct eligible people approve.
2. **Given** the requester attempts to approve their own run, **When** they submit approval, **Then** the approval does not count and the run remains pending.
3. **Given** an eligible approver has already approved, **When** they approve again from Grafana or chat, **Then** they receive an already-approved confirmation and no duplicate approval is counted.
4. **Given** a pending run reaches its approval quorum, **When** the final required approval is recorded, **Then** the action executes and the result is visible to the approvers and rule readers.
5. **Given** a pending run is rejected or reaches its two-hour expiry, **When** its status is viewed, **Then** it is clearly marked rejected or expired and the action has not executed.

---

### User Story 4 - Review action history and permissions (Priority: P2)

An on-call team member, including a Viewer who can read the alert rule, reviews action runs and their outcomes on the alert instance, rule, or organization action history. Editors manage and test actions, while designated approvers approve or reject pending runs.

**Why this priority**: A shared and reviewable record lets an entire rotation understand what ran and supports troubleshooting and change accountability.

**Independent Test**: As a Viewer, Editor, approver, and user without the required rule access, inspect the action library and a run; verify each can see only the permitted information and perform only the permitted operations.

**Acceptance Scenarios**:

1. **Given** a Viewer can read a rule, **When** they inspect its action history, **Then** they can see action details, status, request and response information, timing, and errors, with protected credential values redacted.
2. **Given** an Editor can manage actions, **When** they create, edit, test, or delete an action, **Then** those operations are available to them and not to a Viewer.
3. **Given** a user has approval permission and can access a pending run, **When** they approve or reject it, **Then** the decision is attributed to them and follows the action's approval rules.
4. **Given** a run is older than the configured retention period, **When** retention is applied, **Then** the run record is removed; the default retention period is 30 days.

### Edge Cases

- Repeated rule evaluations or multiple Grafana replicas observe the same firing transition: only one automatic run is created for an alert instance in that firing episode.
- An alert resolves while an action is configured to run on resolve: the resolve action runs once for the resolution transition; without that option, it does not run.
- A template references a missing label, annotation, value, or input: the run or test reports a clear rendering failure and records the failure without silently substituting an unintended target.
- An external service times out, returns an unaccepted status, or responds with a large body: the run records its failure or status and retains no more than the first 4 KiB of response body.
- A pending run receives duplicate approvals, a rejection, conflicting decisions, or an approval after expiry: only valid decisions before expiry affect the run; duplicate approvals are idempotent and an expired run cannot execute.
- A response link is malformed, has an invalid signature, references a removed rule, or is disabled by an organization administrator: it causes no alert change and shows a clear failure state.
- A silence link omits a duration or scope: it defaults to one hour and the alert instance respectively. A label-scoped silence without valid matchers is rejected without creating a silence.
- An action is deleted while attached to a rule or referenced by historical runs: existing runs remain reviewable; the rule cannot start a new run of a missing action.
- A response link is opened by an unauthenticated person: acknowledgement and silence may be confirmed without Grafana sign-in; action execution and approval remain authenticated operations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide each organization with a shared action library containing named actions, descriptions, input definitions, and action-specific settings.
- **FR-002**: The system MUST support HTTP request actions and Grafana operation actions. HTTP actions MUST allow a method, templated URL, headers, templated body, accepted response statuses, and timeout; the default timeout MUST be 10 seconds and the maximum MUST be 60 seconds.
- **FR-003**: Action templates MUST be able to use alert labels, annotations, values, rule identity and title, configured inputs, and the Grafana external URL.
- **FR-004**: Action authors MUST be able to mark individual HTTP headers as protected. Protected values MUST be protected at rest and MUST NOT be returned in action settings, run history, or copied command output.
- **FR-005**: Grafana operation actions MUST support creating a silence, adding an annotation, pausing a rule, and making an authenticated Grafana API request using a method, path, and templated body.
- **FR-006**: Grafana operation actions MUST run under an organization-managed identity that remains available if the action author changes roles or leaves the organization.
- **FR-007**: Action authors MUST be able to test an action against sample alert data or a selected real alert instance and inspect the rendered non-secret request, response status, response headers, response body, and errors.
- **FR-008**: Rule authors MUST be able to attach actions from the organization library to Grafana-managed alert rules, set input values, and choose automatic or manual mode. Each attachment MUST be configurable to run on resolve; this option MUST be off by default.
- **FR-009**: An automatic action MUST run no more than once for each alert instance in each firing episode, regardless of repeated evaluations or Grafana replicas observing the same transition.
- **FR-010**: A manual action MUST be available from the alert instance and alert list. It MUST be possible to start a manual action from a supported notification response link.
- **FR-011**: Actions marked as requiring approval MUST wait for a quorum of one, two, or three eligible approvals before execution, regardless of whether the run was automatic or manual.
- **FR-012**: When a run is pending approval, the system MUST notify configured eligible approvers, including approval and rejection choices in supported Slack or Microsoft Teams notifications and a corresponding Grafana run view.
- **FR-013**: An approval MUST count only when its author has approval permission, is not the run requester, has not already approved that run, and submits it before the two-hour pending approval expiry.
- **FR-014**: Repeated approval by the same eligible person MUST be idempotent and return an already-approved confirmation. Rejection and expiry MUST prevent execution.
- **FR-015**: Slack, Microsoft Teams, and email notifications for rules with response actions MUST support acknowledgement, one-hour, four-hour, and 24-hour silence choices, and one run choice for each attached manual action. Webhook notifications MUST include equivalent response links in their payload.
- **FR-016**: Acknowledgement and silence links MUST work after confirmation without requiring a Grafana account. Run and approval links MUST require Grafana authentication and the relevant permissions.
- **FR-017**: Notification template authors MUST be able to add response links for supported operations and parameters, including duration, silence scope, matchers, and comment, and preview the rendered links.
- **FR-018**: Silence links MUST support instance scope (the default), rule scope, and caller-supplied label matcher scope. Their duration MUST default to one hour when omitted.
- **FR-019**: Opening or pre-fetching a response link MUST NOT execute its operation. A human confirmation MUST be required before an acknowledgement or silence is recorded.
- **FR-020**: A response link MUST be verifiably associated with its alert and operation. Links MUST remain usable while the referenced rule exists, unless response actions have been disabled for the organization; disabled links MUST not perform an operation.
- **FR-021**: Every action run MUST record its action, rule, alert instance, trigger type, requester, approvals, lifecycle state, request as sent, response status and headers, up to the first 4 KiB of response body, duration, and any error.
- **FR-022**: Run history MUST be available from the alert instance, the alert rule, and the organization's response action history. A user who can read the rule MUST be able to view its runs; protected credential values MUST remain redacted.
- **FR-023**: Authorized users MUST be able to copy a safe command representation of a recorded HTTP request that preserves non-secret request details and omits protected header values.
- **FR-024**: Run history MUST be retained for 30 days by default, with the retention period configurable by the instance operator.
- **FR-025**: The system MUST allow the instance operator to enable or disable response actions and configure a per-organization action execution limit, defaulting to 60 runs per minute.
- **FR-026**: Organization administrators MUST be able to disable response links for their organization.
- **FR-027**: Viewers MUST be able to read action settings and run history, but MUST NOT create, edit, test, delete, run, approve, or reject actions unless separately granted the required permission. Editors MUST be able to manage and run actions according to their rule access. Approval MUST require the dedicated approval permission.
- **FR-028**: Rule access MUST govern visibility of rule run history. The organization action library MUST be shared with rule authors throughout the organization.
- **FR-029**: Rules MUST support response action attachments through the supported Terraform and file provisioning workflows.
- **FR-030**: Automatic HTTP runs that fail with a network error or server error MUST be retried no more than two times after the initial attempt.
- **FR-031**: The system MUST support Grafana-managed alert rules only. Data-source-managed rules and actions that execute local scripts or commands are outside this feature.

### Key Entities *(include if data involved)*

- **Action**: An organization-owned reusable response definition, including action type, inputs, settings, protected credentials, and approval policy.
- **Rule attachment**: The association between a Grafana-managed alert rule and an action, including run mode, resolve behavior, and input values.
- **Action run**: A particular automatic, manual, response-link, or test invocation, associated with an action, rule, alert instance, request, outcome, and lifecycle state.
- **Approval**: A distinct eligible user's decision on a pending action run, including decision, source, and time.
- **Alert acknowledgement**: A record that a responder acknowledged an alert instance, including actor and time.
- **Response link**: A signed, operation-specific link associated with an alert reference and optional response parameters.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability testing, at least 90% of rule authors can create and test a basic HTTP action using alert data and attach it to a rule without assistance.
- **SC-002**: For 100% of tested alert instances, an automatic action starts no more than once in a firing episode, including when repeated evaluations or multiple replicas observe the same transition.
- **SC-003**: At least 95% of test participants can acknowledge or silence a notification without signing in to Grafana or creating an account, completing confirmation in under 30 seconds.
- **SC-004**: In all approval scenarios tested, no action executes before the configured number of distinct eligible approvers has approved, and no requester approval contributes to the quorum.
- **SC-005**: Every completed, failed, rejected, or expired run is discoverable from its alert and includes its lifecycle state, timing, and available request and response details, with protected values redacted.
- **SC-006**: At least 90% of action authors in usability testing can identify a failed or misconfigured request from its run record without reproducing the request against the production service.

## Assumptions

- The feature targets Grafana-managed alert rules. Data-source-managed rules, escalation scheduling, paging, and AI-generated action suggestions are outside the initial scope.
- Existing Grafana authentication and alert-rule access control remain the basis for authenticated operations. The chat-only flow is limited to confirmed acknowledgement and silence operations.
- Protected header values are treated as secrets throughout the feature. Because run history is visible to rule readers, those values are redacted from run details and copied request commands even though the run retains a faithful record of the outbound request for authorized system processing.
- For this release, the action preset gallery is deferred; Teams continues to use link buttons; run-on-resolve is off by default for every action type; and last-run status is shown on rule details and run history rather than the rule list.
- The action library and run history are organization-wide in scope, while run visibility follows access to the associated alert rule.
- The instance operator controls feature availability and retention defaults. The product preview and general availability dates are rollout targets, not user-visible behavior requirements.
- Feature availability is off by default during public preview and on by default at general availability, subject to the instance operator's setting.
