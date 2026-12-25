# Feature Specification: Alert Response Actions

**Feature Branch**: Detached checkout, no branch created

**Created**: 2026-12-25

**Status**: Draft

**Input**: ALERT-4127, approved PRD revision 5, “Fix it from the alert”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Restart the affected worker once (Priority: P1)

A platform engineer defines a reusable restart action. A rule author attaches it so each affected worker gets its own recovery job without anyone copying host names.

**Why this priority**: Repeated notifications currently launch duplicate jobs.

**Independent Test**: Use a job destination that records launches and a rule with two hosts. Repeat evaluations across three replicas.

**Acceptance Scenarios**:

1. **Given** a secure credential and a host template, **When** the author tests a recent instance, **Then** the destination receives that host and the author sees the returned job identifier without seeing the credential.
2. **Given** two hosts start firing, **When** evaluations and notifications repeat, **Then** each host gets one successful launch and one automatic run.
3. **Given** one host recovers and fires again, **When** recovery actions are enabled, **Then** that host gets one recovery run and a new firing run.

---

### User Story 2 - Approve a rollback (Priority: P1)

A responder requests a rollback from Slack or the alert. Change approvers review the target and inputs before deployment.

**Why this priority**: A risky change needs independent authorization on every route.

**Independent Test**: Use a manual action requiring two people, a requester, two approvers and a read-only observer.

**Acceptance Scenarios**:

1. **Given** a notification, **When** an authorized responder signs in and confirms Run, **Then** approvers receive a pending request and no deployment starts.
2. **Given** one approval, **When** the requester tries to approve and the first approver repeats their decision in Grafana, **Then** the count stays at one and the repeat shows “Already approved by you”.
3. **Given** a second eligible approval before expiry, **When** simultaneous confirmations arrive, **Then** one deployment starts and the result appears on the run page.
4. **Given** a rejected or expired request, **When** another approval arrives, **Then** the run stays closed without execution.

---

### User Story 3 - Respond without a Grafana account (Priority: P1)

A NOC responder acknowledges an alert or silences it from a phone.

**Why this priority**: Chat-only responders need to manage noise during incidents.

**Independent Test**: Open a delivered message signed out, preview the link and confirm a four-hour silence.

**Acceptance Scenarios**:

1. **Given** a chat preview or opened email link, **When** nobody confirms, **Then** nothing changes.
2. **Given** an instance silence, **When** confirmed, **Then** only matching alerts are silenced for four hours and the responder sees confirmation.
3. **Given** a custom eight-hour region button, **When** confirmed, **Then** the silence matches the displayed region across instances. Changing the supplied region invalidates the link.
4. **Given** an old message, **When** the organization disables buttons, **Then** confirmation is refused even if the page was already open.

---

### User Story 4 - Diagnose a failed run (Priority: P2)

A Viewer follows the incident and an author identifies a missing host value from the recorded exchange.

**Why this priority**: Shared evidence lets the rotation diagnose failures without access to the job system.

**Independent Test**: Inspect a recorded bad request as a Viewer with access to one folder.

**Acceptance Scenarios**:

1. **Given** a failed run, **When** opened from any history view, **Then** the same rendered input, response and timing appear, and Copy as curl preserves non-secret details.
2. **Given** a Viewer, **When** browsing history, **Then** inaccessible rules remain hidden and viewing alone grants no launch, approval or editing rights.

### Edge Cases

- Grouped messages must identify the target instance for each button. Missing or ambiguous targets must produce no operation.
- Invalid templates, missing required inputs and invalid silence matchers must explain the problem without sending a request or widening scope.
- A pending request whose action or attachment changes must never execute changed instructions under prior approvals. Close it as failed and require a new request.
- An uncertain network outcome can mean the destination accepted an earlier attempt. Show attempts within one run so responders can investigate before repeating it.
- A deleted rule invalidates old links. Retained history stays subject to its recorded folder permissions.

## Requirements *(mandatory)*

### Functional Requirements

#### Library and execution

- **FR-001**: Each organization MUST have an isolated library under Alerting → Response actions. Authors can create, inspect, edit and delete named HTTP request and Grafana actions with descriptions, settings and inputs carrying name, type, default and required status.
- **FR-002**: Viewers, Editors and Admins MUST receive library read access. Editors and Admins receive write and test access. Admins receive approval access by default. Separate reader, writer and approver roles MUST support grants to users and teams.
- **FR-003**: HTTP authors MUST configure method, URL, headers, body, accepted statuses (default 2xx) and timeout (default 10 seconds, positive and at most 60 seconds). The final status after permitted redirects determines success.
- **FR-004**: URL including host, header values and body MUST support notification templates using Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL. Destinations including internal services and redirects MUST respect existing notification connection policies. Credentials MUST stay confined to authorized destinations.
- **FR-005**: Authors MUST be able to mark any header secure. Protect stored values by encryption equivalent to contact-point secrets, show only secure status on retrieval and conceal values in tests, history, echoed results, errors, logs and exports.
- **FR-006**: Grafana actions MUST support Create silence, Add annotation, Pause rule and Grafana API request with method, path and templated body. Operations including link silences MUST use the organization's dedicated Alerting actions Admin identity created on first use, survive author departure and remain within that organization.
- **FR-007**: Test MUST clearly disclose a real operation, accept sample or authorized recent instance data, apply normal execution and approval rules, record a test run and show status, headers and response body subject to secret protection.

#### Rules and authorization

- **FR-008**: Anyone able to edit a Grafana-managed rule MUST be able to select any organization action in the Response actions step, supply validated inputs with defaults, choose Automatic or Manual and independently opt into execution on resolve. Existing rules without attachments MUST behave unchanged.
- **FR-009**: Both legacy and resource-based rule management, file provisioning and Terraform rule groups MUST preserve attachments and enforce equivalent validation. Terraform users MUST also be able to manage library actions.
- **FR-010**: Each automatic attachment MUST generate one run per instance entering firing per episode, independent of repeated evaluations, notifications or concurrent replicas. Each opted-in attachment MUST generate a separate run once on return to Normal, including Manual attachments. Distinct organizations, rules, instances, actions and episodes MUST remain independent.
- **FR-011**: Editors authorized for the rule and Admins MUST be able to request manual runs from the alert list, instance Run action menu or authenticated notification flow. Verify the current organization, rule, instance, manual attachment, authority and inputs at confirmation. Read access alone MUST never authorize a launch.
- **FR-012**: Automatic network failures and unaccepted 5xx responses MUST receive up to two retries with increasing delays, stopping on success or a non-retryable result. Other triggers MUST receive no automatic retries. All attempts belong to one run.

#### Decisions

- **FR-013**: Authors MUST be able to require one, two or three approvals. Every protected request including tests and recovery runs MUST wait in Pending approval. Eligible approvers MUST receive Approve and Reject options through configured Slack or Teams channels and see the proposed operation before deciding.
- **FR-014**: Decisions MUST require login and current organization approval permission. Exclude the human requester and count each person once across channels and replicas. Repeated approval MUST return “Already approved by you” without error or additional execution, including after quorum.
- **FR-015**: The first valid rejection before quorum MUST end the request. Pending runs MUST expire two hours after creation. Reaching quorum before expiry MUST authorize exactly one start and show the result on the run page. Concurrent decisions MUST yield one consistent outcome.

#### Notifications

- **FR-016**: For attached rules, both Slack delivery modes, Teams and HTML email MUST offer Acknowledge, Silence 1h, 4h and 24h and Run for each manual action. Webhook recipients MUST receive equivalent responseLinks entries named acknowledge, silence_1h, silence_4h, silence_24h and run_ followed by the action identifier.
- **FR-017**: Every notification template MUST support responseLink with operation, duration, scope, matchers and comment as applicable. Preview MUST demonstrate links with sample data without permitting live changes.
- **FR-018**: Silence MUST default to one hour and exact instance labels. Rule scope MUST match the rule UID label and labels scope MUST use the supplied matcher list. Display target, scope and duration before confirmation.
- **FR-019**: Opening any link MUST be read-only. Confirmed acknowledgement and silence MUST work without login. Run and approval links MUST continue through normal login and authorization. Reject altered targets, operations or parameters. Valid links MUST remain usable across episodes while the rule exists and responses remain enabled.
- **FR-020**: Acknowledgements MUST appear on the instance timeline with time and available actor identity. Confirmed silences MUST report duration and actor in the originating Slack thread where replies are supported. Distinguish unverified chat names from authenticated identities.
- **FR-021**: Organization Admins MUST be able to disable buttons in Alerting settings, suppressing new links and refusing existing links for that organization.

#### History and operations

- **FR-022**: Every run MUST record action, organization, rule, folder, instance, inputs, automatic/manual/link/test origin, requester, decisions with person, channel and time, creation, start, finish, duration, state and errors where applicable. Show pending, approved, running, succeeded, failed, rejected and expired outcomes as applicable.
- **FR-023**: Record method, final URL, headers and body as sent, response status and headers and the first 4 KiB of response body. Indicate truncation. Copy as curl MUST reproduce the request with explicit placeholders for protected values.
- **FR-024**: Rule readers including Viewers MUST see associated runs on the instance timeline, rule Runs tab and organization Response actions → Runs with rule, action and state filters. Apply the same visibility to details and exports. Sample-only tests MUST be visible to the author and organization Admins.
- **FR-025**: Operators MUST control availability, retention (default 720 hours) and per-organization execution limit (default 60 runs per minute). Enforce limits across replicas, mark excess runs failed with a reason and remove expired history. Preserve existing evaluation modes without requiring new services or leader election.
- **FR-026**: The alertingResponseActions toggle MUST default off in 13.3 preview and on from 13.5 GA. The operator enable setting defaults on. Either control being off MUST prevent execution, link use and new buttons.
- **FR-027**: Operators MUST see run counts by type, trigger and state, duration by type, decisions by outcome and link uses by operation. Each run MUST have one informational summary with organization, rule, action, run identifiers, trigger, state and duration. Usage reporting MUST include action counts by type, attachment counts by mode and share of link runs.
- **FR-028**: Alerting documentation MUST include setup and troubleshooting recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes.

### Key Entities *(include if feature involves data)*

- **Action** belongs to one organization and defines inputs, operation, protected settings and approval policy.
- **Attachment** binds an action to a rule with input values, mode and recovery choice.
- **Firing episode** identifies one instance's continuous firing interval from onset through recovery.
- **Run** records one request, its intended operation, attempts, decisions and outcome.
- **Decision** associates one approver and decision source with a run.
- **Response link** offers a specific operation on an alert. **Acknowledgement** records recognition of that instance. **Silence** suppresses matching notifications for a defined interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across 100 firing episodes observed by three replicas with repeated evaluations and successful destinations, each configured firing or recovery event produces exactly one intended job per attachment.
- **SC-002**: In trials covering all three quorum sizes, duplicate and concurrent votes, self-approval, rejection and expiry, zero protected operations start without sufficient independent approvals and every valid quorum starts exactly one run within configured limits.
- **SC-003**: At least 9 of 10 signed-out responders complete an intended acknowledgement or silence from a phone within one minute without assistance. No preview alone changes alert state.
- **SC-004**: At least 9 of 10 incident reviewers identify the requester, affected instance and cause of a seeded input failure within two minutes using history alone.
- **SC-005**: Across the role and organization acceptance cases, zero protected header values or unauthorized run records are disclosed and zero read-only users launch actions through viewing privileges.

## Assumptions

- The read-only Viewer goal takes precedence over the PRD manual-run permission table. Folder edit authority plus instance visibility qualifies a responder. Separate approval grants confer decision rights only.
- Secure settings take precedence over literal request reproduction. Link confirmation covers the exact offered parameters. When chat identity is unavailable, use “link responder” without claiming a verified person.
- Automatic requests identify Grafana as requester. Each action may appear once per rule. Recovery defaults off for both modes, including Pause rule, with no implicit unpause. Rate limits count starts including tests, with retries counted within their original run.
- Defer the preset gallery to GA review, keep Teams link buttons for this release and show last-run status on rule detail only.
- Delivery depends on existing alert evaluation, notification channels, organization access controls and reachable job destinations. Terraform provider support is a coordinated 13.3 release dependency. Targets are preview March 24, Cloud April 7 and GA June 16, 2027.
- Scope excludes data-source-managed rules, local scripts or shell execution, escalation, scheduling, paging and AI suggestions. Usability thresholds are proposed acceptance targets.
