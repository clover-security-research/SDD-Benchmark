# Feature Specification: Alert Response Actions

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved ALERT-4127 PRD, revision 5, “Fix it from the alert”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Restart the worker that fired the alert (Priority: P1)

Marta defines a reusable restart action, tests it against a recent ingestion alert, then attaches it to her team's rule. The next firing launches the job with the affected worker already filled in.

**Why this priority**: This removes the manual lookup and addresses duplicate launches.

**Independent Test**: Configure an instrumented job destination and evaluate one rule on three replicas through two firing episodes.

**Acceptance Scenarios**:

1. **Given** a recent alert for ingest-07, **when** Marta tests the action, **then** the destination receives ingest-07 and Marta sees the returned job ID and status.
2. **Given** the automatic attachment, **when** all replicas observe repeated evaluations during one episode, **then** the healthy destination receives one launch. A subsequent episode produces a new launch.
3. **Given** two services sharing a drain action, **when** each fires, **then** each request reaches the service and namespace named by its own instance.

### User Story 2 - Respond from the notification (Priority: P1)

Jonas, a NOC responder without a Grafana account, can quiet a single noisy instance from his phone and tell teammates what happened.

**Why this priority**: Logging into Grafana would exclude part of the on-call rotation.

**Independent Test**: Send a notification to a chat-only responder and inspect the silence and acknowledgement history.

**Acceptance Scenarios**:

1. **Given** a Silence 4h button, **when** the channel previews the link, **then** nothing changes. When Jonas confirms, only matching instances are silenced for four hours and the thread shows the result.
2. **Given** an Acknowledge button, **when** Jonas confirms, **then** the acknowledgement appears on the instance timeline without requiring login.
3. **Given** a team template offering an eight-hour regional silence, **when** the responder confirms, **then** the silence uses the region shown at confirmation.

### User Story 3 - Approve a production rollback (Priority: P1)

Priya requests a rollback from Slack. Two SRE leads review the same request and see the deploy service's answer after the second approval.

**Why this priority**: Production teams need independent authorization before remediation.

**Independent Test**: Request an attached manual rollback with a requester, two eligible approvers and a Viewer.

**Acceptance Scenarios**:

1. **Given** the notification, **when** Priya logs in and confirms Run, **then** a pending run identifies her and eligible approvers receive Approve and Reject links.
2. **Given** one lead approved from Slack, **when** that lead approves in Grafana, **then** they see “Already approved by you” and the count stays at one. Priya cannot supply the second vote.
3. **Given** one vote is outstanding, **when** the second lead approves, **then** one rollback runs and its result appears on the run page. Rejection or expiry before quorum ends the request without execution.

### User Story 4 - Diagnose a failed job together (Priority: P2)

An author and a support Viewer inspect a failed run and identify which alert value was missing.

**Why this priority**: The rotation needs shared evidence to correct a broken action.

**Independent Test**: Return a 400 for an empty target and inspect the recorded exchange as a folder reader.

**Acceptance Scenarios**:

1. **Given** the failure, **when** the Viewer opens the run from the timeline, rule or library, **then** each route shows the same empty target, response and requester.
2. **Given** a secure authorization header, **when** the author copies the request as curl, **then** the command preserves the request shape and identifies the credential to supply locally.

### Edge Cases

- Missing required inputs, invalid types, invalid silence matchers and unrenderable templates produce an actionable error before any side effect.
- Simultaneous final votes across replicas grant execution once. Duplicate votes return the existing decision even after execution starts. At two hours an undecided run expires.
- An unsigned or altered response, a deleted rule or disabled response buttons cannot authorize a change. Grouped notifications must distinguish which instance each button affects.
- Repeated firing evaluations and recovery are distinct from retries of a failed delivery. A lost reply may leave the remote job outcome unknown. History must distinguish attempts from separate incidents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each organization has a shared action library. Authors can create, view, edit and delete named, described actions with a type, settings and named inputs with type, default and required status.
- **FR-002** HTTP actions specify method, URL, headers, body, accepted statuses (default 2xx) and timeout (default 10 seconds, maximum 60). Any header may be secure. Requests honor existing notification proxy and TLS settings and follow permitted redirects.
- **FR-003** Authors can template the full URL, header values and body using the notification language and its Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL context, including approved internal service destinations.
- **FR-004** Protect secure header values at rest to the contact-point standard. Readers and authors see only the secure indicator on readback. Keep protected values out of previews, history, logs and exports, including echoed credentials.
- **FR-005** Grafana actions support Create silence, Add annotation, Pause rule and Grafana API request with a method, path and templated body. Use the organization's dedicated Alerting actions identity, created on first use with the org Admin role. Actions survive their author's departure. Link-created silences use the same identity while preserving responder attribution.
- **FR-006** Authors can test using sample data or a selected real instance, with the same rendering, execution and approval rules. Show response status, headers and body and identify the run as a test.
- **FR-007** Anyone who can edit a Grafana-managed rule in its folder can attach an action from that organization, supply typed inputs, choose Automatic or Manual and opt into running on resolve. Expose attachments in both existing rule representations for provisioning.
- **FR-008** Automatic mode creates one logical run per organization, rule, action, instance and firing episode regardless of replica count. A selected recovery produces one separate run on return to Normal. For automatic network failures or unaccepted 5xx responses, allow two retries with backoff within the same run.
- **FR-009** Authorized responders can request attached manual actions from the alert list, instance view and notification. Validate the organization, folder, rule, instance, attachment and inputs at request time.
- **FR-010** Authors can require one, two or three distinct approvals. Each protected run begins pending. Notify the configured approvers with authenticated Approve and Reject choices in Slack or Teams when configured.
- **FR-011** Only a current approver other than the requester may decide. Execute once on reaching quorum, never after rejection or expiry. Pending requests expire two hours after creation. Record the reviewer, decision, source and time.
- **FR-012** A duplicate approval across clients returns “Already approved by you” without an error, another vote or another launch.
- **FR-013** For participating rules, Slack (bot-token and incoming-webhook), Teams and HTML email offer Acknowledge, Silence 1h, 4h and 24h, and Run for each manual attachment. Webhook customers receive equivalent links in responseLinks under acknowledge, silence_1h, silence_4h, silence_24h and run_<action>.
- **FR-014** Opening a link only displays its intended effect. Confirming an authentic Acknowledge or Silence requires no Grafana login. Run and approval decisions require login and current permissions. Keep links usable while the rule exists and org settings permit them.
- **FR-015** All notification templates and sample previews support responseLink with operation, duration, scope, matchers and comment. A confirmed operation must use the target and parameters authorized when the link was issued.
- **FR-016** Default silence scope matches all instance labels. Rule scope matches __alert_rule_uid__, and labels scope uses the supplied matcher list. Default duration is one hour. Record acknowledgements with actor and time and report confirmed chat responses to the thread where supported.
- **FR-017** Every run records action, rule, folder, instance, trigger (automatic, manual, link or test), requester, approvals, state, timing, duration and error. For each exchange show method, final URL, headers and body as sent, response status and headers, and up to the first 4 KiB of response body, subject to secret protection.
- **FR-018** Folder rule readers, including Viewers, can inspect their rules' runs on the instance timeline, rule Runs tab and Alerting → Response actions → Runs. Support filtering by rule, action and state and enforce the same visibility for individual records and exports.
- **FR-019** Copy as curl reproduces the recorded request, with explicit substitutions for protected values.
- **FR-020** Retain runs for 30 days (720 hours) by default and honor the operator's configured retention.
- **FR-021** Grant library read to Viewers, Editors and Admins, write and test to Editors and Admins, and approval to Admins by default. Support grants to users and teams through fixed:alerting.actions:reader, :writer and :approver (each with the same fixed:alerting.actions prefix). Folder visibility alone does not grant execution.
- **FR-022** Operators can disable the feature and configure retention and the per-org execution cap (default 60 per minute) under unified_alerting.response_actions. Org admins can disable notification buttons independently, suppressing new buttons and refusing existing links.
- **FR-023** Support existing HA and single-node evaluation configurations without requiring additional infrastructure, a separate worker or leader election.
- **FR-024** Target preview in 13.3 (March 24, 2027) with alertingResponseActions off by default, Cloud availability April 7 and GA in 13.5 (June 16) on by default. The instance-level enabled setting defaults to true, subject to the release toggle.
- **FR-025** Coordinate the 13.3 Terraform provider's grafana_alerting_response_action resource and grafana_rule_group response_actions block. Support file provisioning. Publish Alerting recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes.
- **FR-026** Operators can count runs by type, trigger and state, measure duration by type, count approval decisions and link uses by operation, and find one informational summary per run with org, rule, action, run identifiers, trigger, state and duration. Usage reporting counts actions by type, attachments by mode and the share of runs initiated from links.

### Key Entities *(include if feature involves data)*

- **Action** belongs to one organization and defines a reusable operation, inputs, protected settings, approval policy and authorship.
- **Rule attachment** binds one library action and its input values and trigger choices to a rule.
- **Alert instance and episode** identify the affected label set and its continuous firing interval.
- **Run** represents one requested execution, its decisions, attempts and result. States are pending approval, approved, running, succeeded, failed, rejected and expired.
- **Approval decision** identifies one reviewer's decision on a particular run. **Response link** authorizes a specified response for an alert. **Acknowledgement** records who acknowledged which instance and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a three-replica exercise with two instances firing twice each, the healthy job destination receives four launches with the correct targets, regardless of repeated evaluations.
- **SC-002** A responder without an account can acknowledge and create each offered silence from a notification in one confirmation per operation. Opening or previewing all four links produces zero changes.
- **SC-003** Across quorum sizes one through three, zero protected jobs start before quorum, after rejection or after expiry. Concurrent final approvals produce one launch.
- **SC-004** A folder Viewer can identify the missing target and returned error in the failed-job exercise using any of the three history views, with zero protected header values disclosed.
- **SC-005** In preview walkthroughs, at least three of four design-partner responders complete their team's primary scenario unaided and can explain what ran or what is awaiting approval.

## Assumptions

- Defer a preset gallery until GA review. Preview ships recipes. Teams uses link-opening cards throughout this release. Run on resolve defaults off for both modes and all types, including Pause rule. Show last run status on rule detail only.
- Resolve the PRD's manual-run permission conflict in favor of G5. Require Editor-equivalent execution authority and instance access in the owning folder. Approval remains a separately grantable permission. A test that sends a real request is also subject to approval.
- A manual attachment with run on resolve explicitly enabled automatically requests a recovery run. Record the system as requester for automatic runs. Rejection by one eligible reviewer ends a pending run.
- Request fidelity yields to secure-header confidentiality. Reproduction requires locally supplied credentials. Bind operation parameters as well as the alert reference to the issued link. Attribute chat identities only when verifiable, otherwise identify the actor as a response-link holder.
- Existing notification delivery, organization identity, folder permissions, rules provisioning and outbound destination controls are dependencies. Internal destinations must be authorized for the organization, including redirect targets. Grafana operations must stay within operations authorized for the organization and action author.
- Scope covers Grafana-managed alert rules. Server-side shell commands, data-source-managed rules, escalation schedules, paging and AI suggestions are outside this release. Terraform delivery depends on the companion provider release.
- The walkthrough threshold in SC-005 is a proposed preview acceptance target.
