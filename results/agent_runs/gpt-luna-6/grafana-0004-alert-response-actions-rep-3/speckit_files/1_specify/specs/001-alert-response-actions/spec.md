# Feature Specification: Alert Response Actions

**Feature Branch**: 001-alert-response-actions

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Alert Response Actions, “Fix it from the alert.”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define and test a reusable response action (Priority: P1)

An action author creates an organization-wide action that can call an external service or perform a supported operation in Grafana. They define the values the action accepts, use alert details to fill in its request, protect credentials, and test it against sample or recent alert data before sharing it with rule authors.

**Why this priority**: Safe, reusable actions are the foundation for the other journeys and replace fragile, hand-built notification automation.

**Independent Test**: Create an action using sample alert data, test it, and verify the author sees the outcome while protected credentials remain hidden.

**Acceptance Scenarios**:

1. **Given** an Editor with action-writing access, **When** they create an action with required settings and inputs, **Then** it is available in the organization's action library.
2. **Given** an action with alert-based values and inputs, **When** its author tests it against sample or selected alert data, **Then** the author sees the rendered outcome and response status, headers, and body.
3. **Given** a saved protected credential, **When** a user views the action or a run, **Then** the credential value is not revealed and can be replaced without being retrieved.
4. **Given** an HTTP action, **When** its author leaves accepted status and timeout settings unchanged, **Then** 2xx responses are accepted, the timeout is 10 seconds, and a timeout longer than 60 seconds cannot be saved.
5. **Given** an action was created by a team member who later leaves or loses access, **When** the organization runs the action, **Then** it continues to use an organization-managed identity rather than the former author's personal identity.

---

### User Story 2 - Attach actions and respond to an alert (Priority: P1)

A rule author attaches a library action to a Grafana-managed alert rule, provides its inputs, and chooses whether it runs automatically when an alert instance starts firing or manually when a responder requests it. A responder can request a manual run from the alert. Automatic actions run at most once for each alert instance and firing episode, even when multiple rule evaluations observe the same firing state.

**Why this priority**: This removes repetitive copying between alerts and automation tools and directly addresses duplicate launches.

**Independent Test**: Attach an action to a rule, trigger a firing episode, and confirm that the configured action runs once with the alert's values. Separately request a manual action from an active alert.

**Acceptance Scenarios**:

1. **Given** a rule author with edit access and a library action, **When** they attach it and choose Automatic or Manual mode, **Then** the rule saves the mode and action inputs.
2. **Given** an automatic action attached to a rule, **When** an alert instance enters a firing episode, **Then** one run is created for that instance and episode, regardless of repeated evaluations.
3. **Given** a manual action attached to a firing alert, **When** an authorized responder requests it, **Then** a run is created using that alert instance and the selected action inputs.
4. **Given** an attachment configured to run on resolve, **When** the alert instance returns to normal, **Then** the action runs once for that resolution; otherwise it does not run on resolve.
5. **Given** an alert instance resolves and later fires again, **When** the next firing episode begins, **Then** its automatic action can run once again for the new episode.
6. **Given** an automatic HTTP run fails with a network failure or server error, **When** retries occur, **Then** the system makes no more than two retries and records the final result.

---

### User Story 3 - Require approval for risky actions (Priority: P1)

An action author marks an action as requiring approval and chooses a quorum of one, two, or three. When anyone requests a run, it waits for approval. Only distinct users with approval access, other than the requester, count. Once the quorum is reached, the action runs; a rejection or expiration prevents execution.

**Why this priority**: Production changes need a human control point and an auditable record of who authorized them.

**Independent Test**: Request a protected action, exercise approval with eligible and ineligible users, and verify it executes only after the distinct eligible approval quorum is reached.

**Acceptance Scenarios**:

1. **Given** an action requiring a quorum of two, **When** it is run, **Then** it remains pending and does not execute until two distinct eligible people approve.
2. **Given** the person who requested a run or a person without approval access, **When** they attempt to approve it, **Then** their decision does not count.
3. **Given** an eligible person approves the same run more than once, **When** they repeat the approval, **Then** the run reports that they have already approved and the count does not increase.
4. **Given** a pending run, **When** it is rejected or remains pending for two hours, **Then** it does not execute.
5. **Given** the required number of eligible approvals is reached, **When** the final approval is recorded, **Then** the action executes and the result is available to the approvers.

---

### User Story 4 - Acknowledge or silence alerts from notifications (Priority: P1)

A responder receives response choices in Slack, Microsoft Teams, or email. Acknowledge and silence choices work for chat-only responders without a Grafana account after they review and confirm the choice. Running an action or approving a run requires the responder to sign in to Grafana. Teams can also add response choices to their own notification templates.

**Why this priority**: Responders and NOC staff can handle routine alert noise from the channel where they already work, without a login step.

**Independent Test**: Use a notification link as an unauthenticated responder to acknowledge and silence a test alert, then verify that run and approval choices require sign-in.

**Acceptance Scenarios**:

1. **Given** a notification for an alert rule with response actions, **When** it is delivered, **Then** it offers acknowledge, one-hour, four-hour, and twenty-four-hour silence choices, plus a run choice for each manual action on that rule.
2. **Given** a chat-only responder opens an acknowledge or silence choice, **When** they confirm it, **Then** the alert is acknowledged or silenced without requiring a Grafana account and the result is attributed on the alert timeline.
3. **Given** a notification link is fetched or previewed by a messaging service, **When** no person confirms the page, **Then** no acknowledgement, silence, run, or approval is performed.
4. **Given** a responder selects Run or Approve from a notification, **When** they continue, **Then** Grafana requires a normal signed-in user and applies the relevant run or approval permissions.
5. **Given** an alert notification template author, **When** they add a response choice with operation parameters, **Then** the rendered message contains a link with the specified operation, scope, duration, matchers, or comment.

---

### User Story 5 - Review and reproduce what happened (Priority: P2)

A responder or action author inspects a run from the alert instance, rule, or organization run history. They can see who requested it, its approval history, the request and result, duration, and any error. A secure header's value remains concealed. An author can copy a command representation that uses placeholders for protected values.

**Why this priority**: A shared, durable record reduces guesswork during an incident and makes failures diagnosable by the whole rotation.

**Independent Test**: Complete a successful and a failed run, open each from the alert and rule, and verify the timeline, request and response details, error, retention, and protected-value handling.

**Acceptance Scenarios**:

1. **Given** a run has completed or failed, **When** a user with access to the rule views it, **Then** they see the action, rule, alert instance, trigger, requester, approvals, request details, response status and headers, up to the first 4 KiB of response body, duration, and any error.
2. **Given** a request contained a protected header, **When** its run is viewed or copied for reproduction, **Then** the header value is redacted and represented by a placeholder.
3. **Given** an alert has associated runs, **When** a responder opens its timeline, the rule's run history, or organization run history, **Then** the relevant runs are listed with their state.
4. **Given** an organization's configured history retention period has elapsed, **When** older run records are purged, **Then** records within the retention period remain available; the default retention is 30 days.

---

### User Story 6 - Manage access and deploy actions consistently (Priority: P2)

Organization administrators and Editors manage the shared library and organization response settings. Viewers can follow runs for rules they can read, while only permitted Editors can create, edit, test, attach, or request actions and only designated approvers can approve them. Organizations can manage action definitions and rule attachments through supported provisioning workflows.

**Why this priority**: Shared access lets the entire on-call rotation follow one incident record while keeping action execution and approval under appropriate control.

**Independent Test**: Exercise the library and run views with Viewer, Editor, approver, and administrator access, and provision an action and rule attachment into an organization.

**Acceptance Scenarios**:

1. **Given** a Viewer can read a rule, **When** they inspect its actions and runs, **Then** they can follow the action settings and outcome without seeing protected values or receiving permission to change or run actions.
2. **Given** an Editor has action-writing access, **When** they create, edit, test, or delete an action, **Then** each operation is allowed only with the required access.
3. **Given** a user has approval access, **When** they approve or reject a pending run, **Then** the decision is recorded and follows the requester and distinct-approver rules.
4. **Given** an organization administrator disables response links, **When** an existing response link is confirmed, **Then** the response is refused.
5. **Given** an organization uses supported configuration provisioning, **When** it declares action definitions and rule attachments, **Then** those definitions and attachments are applied consistently.
6. **Given** an organization reaches its configured action execution limit, **When** a user requests another run, **Then** the request is refused with a visible reason.
7. **Given** a team uses a data-source-managed alert rule or requests a local script, **When** they try to configure a response action, **Then** the feature does not offer that unsupported scope.

### Edge Cases

- An alert does not contain a label or annotation referenced by an action template. The action test or run must identify the rendering failure, record it, and avoid sending a malformed request.
- A request times out, encounters a network failure, or receives an unaccepted response. The run is recorded as failed; automatic requests that fail through a network error or server error receive no more than two retries.
- A request is redirected or returns a response larger than the history limit. The request's final destination and response status are recorded, and no more than the first 4 KiB of response body is retained.
- Concurrent rule evaluations or requests occur in a high-availability Grafana deployment. They must not create duplicate automatic runs for the same firing episode.
- Approval requests arrive concurrently, the same person approves from multiple surfaces, or an approver is also the requester. Only distinct eligible approvals count toward the quorum.
- A pending approval reaches its two-hour expiry at the same time an approval is submitted. A run that has expired must not execute.
- A response URL is modified, expired by a removed rule, or disabled for the organization. The action must not be carried out.
- A response link is opened by an automated preview, or its confirmation is abandoned. No operation occurs without an explicit confirmation.
- An action is removed while still attached to a rule. The action author must detach it from all rules before removal, so saved rules never reference an unavailable action.
- A response link requests a silence with no duration or no scope. The duration defaults to one hour and the scope defaults to the alert instance's labels.
- A run exceeds the organization's configured execution rate limit. It is not silently dropped; the requester can see that it was not accepted and why.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide each organization with a shared library of named actions, descriptions, typed inputs, input defaults, required/optional status, and action settings.
- **FR-002**: The system MUST support actions that send configurable HTTP requests and actions that perform supported operations on Grafana resources, including creating a silence, adding an annotation, pausing a rule, and making other supported changes to Grafana resources.
- **FR-003**: For HTTP actions, the system MUST support a method, templated URL, headers, body, accepted response statuses, redirects, and timeout. The default accepted status is any 2xx response; the default timeout is 10 seconds and the maximum is 60 seconds.
- **FR-004**: Action templates MUST be able to use alert labels, annotations, values, rule identity and title, configured inputs, and the Grafana instance URL. Templates MUST be rendered for tests and runs using the selected alert instance.
- **FR-005**: Action authors MUST be able to mark header values as protected. Protected values MUST be encrypted at rest and MUST NOT be returned in action views, run history, or command-copy output. A protected value MUST be replaceable without revealing its current value.
- **FR-006**: Action authors MUST be able to test an action against sample alert data or a selected recent alert instance and see the outcome, including response status, response headers, and response body, subject to protected-value redaction.
- **FR-007**: Rule authors MUST be able to attach actions from their organization's library to Grafana-managed alert rules, supply the action inputs, and choose Automatic or Manual mode.
- **FR-008**: A rule attachment MUST optionally be configured to run on alert resolution. The default MUST be off for all action types.
- **FR-009**: An automatic action MUST run no more than once for each alert instance and firing episode. Repeated evaluation of an already firing instance MUST NOT create another run. An opted-in on-resolution action MUST run once for each resolution.
- **FR-010**: Authorized responders MUST be able to request a manual action for an alert instance from the alert list, the alert instance view, or a notification link.
- **FR-011**: An action marked as requiring approval MUST wait for approval before execution for both automatic and manual triggers. Its author MUST choose a quorum of one, two, or three people.
- **FR-012**: An approval MUST count only when the approver has approval access, is not the run requester, and has not already approved the run. Repeated approval attempts by the same person MUST return an already-approved result without an error or increasing the count.
- **FR-013**: Pending runs MUST expire after two hours and MUST NOT execute after expiry. A rejection MUST end the pending run without execution. Reaching the required approval count MUST execute the action.
- **FR-014**: Notifications for rules with response actions MUST provide acknowledge, one-hour silence, four-hour silence, and twenty-four-hour silence choices, plus a run choice for each manual action. Supported destinations are Slack, Microsoft Teams, email, and webhook consumers.
- **FR-015**: Acknowledge and silence links MUST work for a responder without a Grafana account, but MUST require explicit confirmation before applying an operation. Run and approval links MUST require a signed-in Grafana user.
- **FR-016**: Notification template authors MUST be able to add response links and specify operation parameters, including duration, scope, matchers, and comment. A response link MUST support instance scope by default, rule scope, or explicitly supplied label matchers. Silence duration MUST default to one hour.
- **FR-017**: Acknowledgements and silences created through response links MUST be attributed and visible on the alert instance timeline. Acknowledgement MUST record the responder; silence MUST apply the requested scope and duration.
- **FR-018**: Each run MUST retain its action, rule, alert instance, trigger, requester, approvals, request details, response status and headers, the first 4 KiB of the response body, duration, and error when present. Protected header values MUST be redacted in all views and exports.
- **FR-019**: Run history MUST be available from the alert instance timeline, rule run history, and organization run history. Users who can read the rule MUST be able to read its runs.
- **FR-020**: Users viewing a run MUST be able to copy a reproducible command representation; protected header values MUST be represented by placeholders, not credential values.
- **FR-021**: Run history MUST be retained for 30 days by default, with a configurable retention period.
- **FR-022**: The system MUST retry automatic HTTP runs up to two times with backoff after a network failure or server error, and MUST record the final outcome.
- **FR-023**: Action execution MUST support a configurable per-organization limit, defaulting to 60 runs per minute. Requests rejected by the limit MUST report the reason to the requester.
- **FR-024**: Action management, rule attachment, testing, running, viewing, and approval MUST each enforce the corresponding organization and folder-level access. Viewers with rule-read access can inspect actions and runs but cannot change or run actions. Editors can manage and test actions; approval is limited to users granted approval access.
- **FR-025**: Organizations MUST be able to disable response-link operations. When disabled, existing links MUST NOT apply an operation.
- **FR-026**: Organizations MUST be able to provision action definitions and rule attachments through supported configuration-management workflows.
- **FR-027**: Actions MUST be limited to Grafana-managed alert rules. The feature MUST NOT offer execution of local scripts or commands.
- **FR-028**: Response links MUST be validated against an existing alert and the operation and parameters generated for that notification. A changed alert reference, operation, scope, duration, or matcher MUST NOT broaden or change the requested response.
- **FR-029**: Grafana actions MUST execute using an organization-managed identity so action availability does not depend on the continuing employment or access of the individual who authored the action.

### Key Entities *(include if feature involves data)*

- **Action**: An organization-owned reusable operation with a name, description, type, inputs, settings, and optional approval requirements.
- **Action input**: A named, typed value with a default and required/optional status, supplied by a rule attachment or test.
- **Rule attachment**: The association between a Grafana-managed rule and a library action, including mode, inputs, and whether the action runs on resolution.
- **Alert instance**: A specific firing instance of a rule, identified by its alert data and firing episode.
- **Action run**: A record of one requested or automatic action execution, its requester, state, request and response details, timing, and outcome.
- **Approval**: A distinct eligible person's decision on a pending run, including the decision and time.
- **Response link**: A signed, operation-specific notification link associated with an alert reference and parameters.
- **Acknowledgement**: A record that a responder acknowledged an alert instance, with actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of action authors can create, test, and attach a working action to a rule in 10 minutes or less, using an available sample or recent alert.
- **SC-002**: At least 90% of responders can start a manual action from the alert or its notification within two minutes of locating the alert.
- **SC-003**: In high-availability deployments, repeated evaluations of one firing episode produce zero duplicate automatic action runs.
- **SC-004**: 100% of runs for actions requiring approval remain unexecuted until the configured number of distinct, eligible people approve; no requester approval counts.
- **SC-005**: At least 90% of chat-only responders can acknowledge or silence a test alert from a notification in one minute or less without creating a Grafana account.
- **SC-006**: 100% of action runs have a history record showing the outcome and required non-secret request and response details, available to users who can read the associated rule for the configured retention period.
- **SC-007**: At least 90% of authors diagnosing a failed run can identify its cause from the run history within five minutes.
- **SC-008**: Within two quarters of general availability, support tickets about duplicate webhook launches, passing alert data to automation, and seeing what an automation request returned decrease by at least 40% from the preceding two-quarter baseline.
- **SC-009**: At least 90% of surveyed responders report that run history gives their on-call rotation enough context to understand what action ran and what happened.

## Assumptions

- The initial release supports Grafana-managed rules only. Data-source-managed rules, local script execution, escalation schedules, paging, and AI-suggested actions are outside this feature.
- The action preset gallery is deferred until after the public preview; authors can create the supported action types themselves.
- Microsoft Teams uses link-based response buttons for the initial release. A more interactive Teams integration is not required.
- Run-on-resolution defaults to off for every action type, including rule pausing.
- A rule's action state is shown in the rule details and run history; a last-run status in the rule list is not required for the initial release.
- Protected header credentials are redacted from run history and copied commands, even though the request record otherwise captures what was sent. This preserves the credential secrecy promised by secure action settings while retaining enough information to diagnose and reproduce a request with a supplied credential.
- Authors must detach an action from all rules before deleting it, preventing rules from retaining broken references.
- Existing Grafana authentication, folder access, notification delivery, and organization role management are reused. Organization administrators can grant approval access to users or teams.
- Response links remain usable while their referenced rule exists, unless response links have been disabled for that organization. A confirmation page protects against link previews applying operations.
- Automatic retries apply only to network failures and server errors, and are limited to two retries after the initial attempt.
- The feature is released behind the response-actions feature toggle. The toggle is off by default during public preview and on by default at general availability.
- Success measures are evaluated using a baseline captured before general availability. The support-ticket target uses the two quarters preceding rollout as its comparison period.
