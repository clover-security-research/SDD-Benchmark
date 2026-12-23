# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Alert Response Actions ("Fix it from the alert")

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure and run alert actions (Priority: P1)

An action author creates a reusable response action, configures its inputs and behavior, and checks it against a representative alert. A rule author attaches that action to a Grafana-managed alert rule for automatic execution when an alert instance begins firing, or for responders to run manually. The responder can see the result alongside the alert.

**Why this priority**: This is the core value of the feature: take a known remediation step directly from an alert and make the outcome visible to the on-call team.

**Independent Test**: Create and test a web request action using a sample alert, attach it to a rule in automatic mode, trigger an alert instance, and verify it runs once for that firing episode with the result visible to users who can read the rule. Repeat with a manual action and run it from the alert.

**Acceptance Scenarios**:

1. **Given** an Editor with permission to manage actions, **When** they create an action with required settings and test it against an alert instance, **Then** they can review the request outcome before attaching the action to a rule.
2. **Given** an action attached to a rule in automatic mode, **When** an alert instance begins firing, **Then** the action runs once for that instance's firing episode even if the rule is evaluated repeatedly while it remains firing.
3. **Given** a manual action attached to a firing alert, **When** an authorized responder selects Run action, **Then** a run is created and its outcome can be viewed from the alert and the rule.
4. **Given** an action with a secure credential, **When** a user reads its settings, **Then** they can tell that the value is secure but cannot retrieve the stored credential.

---

### User Story 2 - Respond from a notification (Priority: P1)

A responder acknowledges an alert or creates a silence from a Slack, Microsoft Teams, or email notification. A chat-only responder can complete these routine responses without a Grafana account. A responder who chooses to run an action or approve a run signs in to Grafana before continuing.

**Why this priority**: Acknowledging and silencing from the responder's current channel removes a common interruption, including for NOC staff who do not have Grafana accounts.

**Independent Test**: Send a notification for an alert with response controls, use an acknowledge and a duration-based silence control without signing in, and verify each response is recorded. Use a run control and verify that Grafana authentication is required.

**Acceptance Scenarios**:

1. **Given** an alert notification with response controls, **When** a recipient confirms Acknowledge, **Then** the alert records the acknowledgement and identifies the responder.
2. **Given** an alert notification with a Silence 4h control, **When** a recipient confirms the response, **Then** a silence is created for the alert instance for four hours and the notification channel can report the result.
3. **Given** a notification template author who wants a different silence scope or duration, **When** they add a supported response control with parameters, **Then** the rendered notification provides a control for those parameters.
4. **Given** a notification containing a Run or Approve control, **When** a recipient follows it, **Then** they must authenticate in Grafana and have the appropriate permission before the requested operation can proceed.

---

### User Story 3 - Approve a sensitive action (Priority: P1)

An authorized user requests an action that requires approval. The run remains pending until the configured number of distinct approvers, excluding the requester, approve it. Approvers can review the request and result in Grafana and follow approval controls from supported chat notifications.

**Why this priority**: Production changes need a human control that prevents the requester from self-approving and makes the approval decision visible to the team.

**Independent Test**: Attach an approval-required action to a rule, request a run, and verify that it does not execute until the configured quorum of eligible distinct approvers has approved. Verify duplicate approval, self-approval, rejection, and expiration behavior.

**Acceptance Scenarios**:

1. **Given** a run requiring two approvals, **When** the requester approves it or one approver submits an approval twice, **Then** the run remains pending and the duplicate approval is acknowledged without an error.
2. **Given** a run requiring two approvals, **When** two different eligible users other than the requester approve it, **Then** the action executes and the run shows its outcome.
3. **Given** a pending run, **When** an eligible approver rejects it or its two-hour approval window expires, **Then** it does not execute and its final state is visible to users who can read the rule.

---

### User Story 4 - Review what happened (Priority: P2)

A responder or action author reviews the history of action runs from an alert instance, a rule, or the response action area. They can see the rendered request and available response details, identify errors, and copy a request for reproduction.

**Why this priority**: A trustworthy history lets the on-call rotation understand what was attempted and diagnose failures without relying on the original author.

**Independent Test**: Run actions that succeed and fail, then review the history as a rule reader and as a user without rule access. Verify the visible details, access boundary, retention behavior, and request-copy result.

**Acceptance Scenarios**:

1. **Given** a completed action run, **When** a user who can read the associated rule opens the run, **Then** they can see the action, alert, trigger, requester, approvals, request as sent, response status and headers, available response content, duration, and error if any.
2. **Given** a run whose response body exceeds the supported display limit, **When** the run is opened, **Then** no more than the first 4 KiB of the response body is retained for display.
3. **Given** a run that contains a request, **When** an authorized rule reader selects Copy as curl, **Then** the copied command represents the request as sent.
4. **Given** a run record that is older than the configured retention period, **When** retention is applied, **Then** the record is no longer available in run history.

### Edge Cases

- An alert transitions repeatedly while still firing: the automatic action must not create a duplicate run for the same instance and firing episode.
- The same automatic transition is observed by multiple Grafana replicas: only one run is created for that instance and episode.
- A template references a missing label or input: the user can identify the rendering failure, and the action does not send an unintended incomplete request.
- A remote service times out, returns an unaccepted status, or returns a server error: the run records the failure; automatic network and server failures receive up to two retries with backoff.
- An action requires approval and is triggered automatically: it remains pending until approved, rejected, or expired; it is not executed before approval.
- The requester tries to approve their own run, an approver submits a duplicate approval, or the quorum is already reached: the operation cannot add an ineligible or duplicate approval, and repeat approvals are handled as an already-approved result.
- A responder opens a response link from an old notification after the rule was removed, the organization disabled response links, or the link was altered: no response is applied and the responder receives a clear outcome.
- Chat software fetches a response link to preview it: opening or fetching the link alone does not acknowledge, silence, run, approve, or reject anything; a confirmation is required for acknowledge and silence.
- A silence uses instance, rule, or explicit-label scope: the created silence matches only the selected scope and uses the requested duration, defaulting to one hour.
- A user can read the rule but cannot edit actions: they can see run history and outcomes but cannot create, edit, test, run, or approve an action unless separately authorized.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each organization MUST have a reusable action library. Each action MUST have a name, description, type, inputs with types and required/default values, and settings appropriate to its type.
- **FR-002**: The feature MUST support web request actions with a configurable method, templated URL, headers, body, accepted response statuses, and timeout. The default timeout MUST be 10 seconds and the maximum MUST be 60 seconds; accepted statuses MUST default to successful 2xx responses.
- **FR-003**: Action templates MUST be able to use alert labels, annotations and values, rule identity and title, configured inputs, and the Grafana URL. The URL, headers, and body MUST be rendered from the alert and action inputs.
- **FR-004**: Secure header values MUST be protected at rest and MUST never be returned in readable form when action settings are viewed or edited.
- **FR-005**: The feature MUST support actions that perform supported Grafana operations, including creating a silence, adding an annotation, pausing a rule, and making a Grafana API request.
- **FR-006**: An authorized action author MUST be able to test an action using a sample alert or a selected real alert instance and review the resulting status, response headers, and response body.
- **FR-007**: Rule authors MUST be able to attach actions from their organization's library to Grafana-managed alert rules, provide action inputs, and choose automatic or manual execution. Either mode MUST support an optional run-on-resolve setting.
- **FR-008**: An automatic action MUST run at most once for each alert instance and firing episode, including when multiple Grafana replicas observe the transition.
- **FR-009**: An authorized responder MUST be able to run a manual action from the alert instance list, alert instance view, or notification response control.
- **FR-010**: An action author MUST be able to require approval for an action and select a quorum of one, two, or three approvers. A run requiring approval MUST NOT execute until its quorum is met.
- **FR-011**: An approval MUST count only when submitted by a user with approval permission who is not the requester and has not already approved that run. Pending approval MUST expire after two hours. Eligible approvers MUST be able to reject a pending run.
- **FR-012**: Repeating an approval already submitted by the same approver MUST return an “Already approved by you” outcome without creating another approval or presenting an error.
- **FR-013**: Notifications for rules with response actions MUST be able to provide acknowledge, one-hour/four-hour/24-hour silence, and manual-action controls in Slack, Microsoft Teams, email, and webhook payloads.
- **FR-014**: Acknowledge and silence response controls MUST work for recipients without Grafana accounts after the recipient confirms the action. Running an action or approving a run MUST require Grafana sign-in and the relevant Grafana permission.
- **FR-015**: Notification template authors MUST be able to add response controls for supported operations and specify parameters including duration, silence scope, matchers, and comment. Template preview MUST render these controls against sample alert data.
- **FR-016**: A silence created through a response control MUST support instance scope (the alert instance's labels), rule scope (the alerting rule), or explicit-label scope (the provided matchers). Its duration MUST use the provided value or default to one hour.
- **FR-017**: Every run MUST retain its action and rule references, alert instance, trigger type, requester, approval history, rendered request, response status and headers, up to the first 4 KiB of response body, duration, and error when present.
- **FR-018**: Run history MUST be accessible from the alert instance timeline, the rule's run history, and the organization-wide response action run history. Users who can read the rule MUST be able to view its run details.
- **FR-019**: A run detail MUST offer a Copy as curl representation of the request as sent.
- **FR-020**: Run history MUST be retained for 30 days by default and support an operator-configured retention period.
- **FR-021**: The feature MUST provide organization-level read, write, and approval permissions. Viewers may read actions and runs; Editors may create, edit, test, and delete actions; users with approval permission may approve or reject runs. Run and rule access MUST follow the associated rule's folder access.
- **FR-022**: The action library MUST be available across folders in an organization, and rule authors MUST be able to attach any action in their organization library to an editable rule.
- **FR-023**: Grafana operations MUST run under an organization-owned service identity so they continue to work when an individual action author leaves or loses access.
- **FR-024**: An organization administrator MUST be able to disable response links for the organization. When disabled, previously delivered links MUST not apply their requested operation.
- **FR-025**: Administrators MUST be able to configure whether the feature is enabled, run history retention, and a per-organization action execution limit. The feature MUST be controlled by the `alertingResponseActions` feature toggle.
- **FR-026**: The feature MUST be limited to Grafana-managed alert rules in this release. Actions MUST NOT execute scripts or commands on the Grafana server.
- **FR-027**: Automatic runs that fail from network errors or server errors MUST be retried up to two times with backoff. Each run MUST record its final outcome and produce an informational server log entry.

### Key Entities *(include if feature involves data)*

- **Action**: An organization-owned reusable response definition with type, inputs, configuration, optional secure values, and optional approval policy.
- **Rule action attachment**: The relationship between a Grafana-managed alert rule and an action, including execution mode, run-on-resolve choice, and configured input values.
- **Action run**: A record of an action invocation, its alert and rule context, requester and trigger, approvals, rendered request, result, timing, and final state.
- **Approval**: An approver's decision on a pending action run, including the approver, decision, and time.
- **Acknowledgement**: A responder's acknowledgement of an alert instance through a response control.
- **Response link**: A signed, parameterized link that offers an alert-scoped response operation and requires confirmation before applying acknowledge or silence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability validation, at least 90% of action authors can create and successfully test a basic response action using an alert instance within 10 minutes without assistance.
- **SC-002**: For automatic actions, 100% of repeated evaluations or replica observations of the same firing episode result in no more than one action run.
- **SC-003**: For approval-required actions, 100% of runs remain unexecuted until the configured quorum of distinct eligible approvers, excluding the requester, has approved.
- **SC-004**: At least 90% of responders in a usability validation can acknowledge or silence a notification within two minutes, including participants without Grafana accounts.
- **SC-005**: For every action run, users with access to its rule can find its recorded request and outcome from at least one of the supported run-history entry points.
- **SC-006**: Within two quarters of general availability, support tickets about duplicate webhook-triggered remediation, passing alert values into jobs, and inspecting webhook requests decrease by at least 30% from the two-quarter baseline of 612 tickets.

## Assumptions

- The action library and action permissions are organization-wide; folder permissions control rule attachment, execution access, and run history access as described in the PRD.
- Response-link acknowledge and silence operations are available to recipients without Grafana accounts, but confirmation is required because chat clients may preview links. Action execution and approvals require Grafana authentication.
- The default action mode is chosen per rule attachment. Run on resolve is off by default for every action type; a rule author may enable it explicitly.
- The rule list does not display an action's most recent status in this release; run status is available from rule detail and run history.
- A preset gallery is deferred until after public preview. Authors configure actions directly using the action editor.
- Microsoft Teams uses link-based Adaptive Card controls in this release; no interactive bot registration is required.
- The initial release supports Grafana-managed alert rules only. Data-source-managed rules, AI-suggested actions, escalation schedules, paging, and server-side scripts are out of scope.
- The PRD's default response-link controls and operations apply unless an organization administrator disables response links.
- The PRD's success ticket-reduction target is interpreted as a 30% decrease over the two-quarter baseline within two quarters after general availability; usability thresholds are initial product acceptance targets.
- Existing Grafana authentication, authorization, notification delivery, secrets handling, and alert-instance identity are available to the feature.
