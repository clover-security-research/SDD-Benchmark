# Feature Specification: Alert Response Actions

**Feature Branch**: Detached checkout, feature identifier `001-alert-response-actions`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: ALERT-4127, approved PRD revision 5, “Fix it from the alert”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automate a routine recovery (Priority: P1)

A platform engineer defines a reusable restart action. A rule author attaches it so each affected worker gets the right recovery job without copying labels.

**Why this priority**: Repeated notifications currently launch duplicate jobs.

**Independent Test**: Use a recording job destination and two workers on one Grafana-managed rule.

**Acceptance Scenarios**:

1. **Given** a secure credential and a host template, **When** the author tests a recent instance, **Then** the destination receives that host and credential and the author sees the returned 201 and job ID.
2. **Given** three replicas evaluating both workers, **When** both start firing and stay firing through ten evaluations, **Then** each worker gets one successful launch. Resolving and firing again launches a fresh job only for the returning worker.
3. **Given** a drain action using service and namespace labels, **When** two services fire, **Then** each request reaches its respective permitted in-cluster destination.

### User Story 2 - Request and approve a rollback (Priority: P1)

An Editor requests a rollback from an alert. Change approvers review the target and decide whether to proceed.

**Why this priority**: Production changes need independent consent.

**Independent Test**: Use a manual rollback requiring two approvals, a requester and two leads.

**Acceptance Scenarios**:

1. **Given** a Slack Run button, **When** the requester signs in and confirms, **Then** the run waits, leads receive Approve and Reject choices, and no job starts.
2. **Given** one lead approved from chat, **When** that lead approves in Grafana and the requester tries to approve, **Then** the lead sees “Already approved by you”, the requester is refused and the count stays one.
3. **Given** one valid vote, **When** the second lead approves, **Then** one rollback starts and both authorized leads can see its result. A rejection or expiry before quorum prevents execution.

### User Story 3 - Respond from a notification (Priority: P1)

A responder without a Grafana account acknowledges an alert or silences it from a phone.

**Why this priority**: Chat-only responders need to control noise during incidents.

**Independent Test**: Open delivered links while signed out and inspect the timeline and active silences.

**Acceptance Scenarios**:

1. **Given** a chat preview fetch, **When** the link opens, **Then** nothing changes. Confirming Silence 4h creates a four-hour silence for that instance and shows the outcome.
2. **Given** a custom eight-hour region silence, **When** confirmed, **Then** only alerts matching the specified region in the organization are silenced.
3. **Given** an acknowledgement link, **When** confirmed, **Then** the timeline records the actor and time without creating a silence.

### User Story 4 - Investigate a failed job (Priority: P2)

A Viewer follows the incident and an author diagnoses a missing host from the same record.

**Why this priority**: Shared evidence reduces handoffs during recovery.

**Independent Test**: Seed a failed run with a 400 response and a protected header.

**Acceptance Scenarios**:

1. **Given** rule read access, **When** a Viewer opens the run from any history view, **Then** the empty host and response are visible, the credential is hidden and execution controls are unavailable.
2. **Given** an author copies the request, **When** they supply the missing credential and replay it, **Then** the destination receives equivalent request data.

### User Story 5 - Govern adoption (Priority: P2)

Operators limit automation volume and administrators control notification access independently in each organization.

**Why this priority**: Teams sharing Grafana need predictable limits and independent rollout.

**Independent Test**: Enable two organizations and disable buttons in one.

**Acceptance Scenarios**:

1. **Given** an old message, **When** its organization disables buttons, **Then** previous links are refused and new messages omit buttons while the other organization remains unaffected.
2. **Given** the default limit, **When** 61 executions are requested simultaneously in one organization, **Then** at most 60 start and the excess is reported.

### Edge Cases

- Simultaneous evaluations, final votes and repeated clicks must never produce duplicate launches. A repeat vote after quorum still receives the friendly acknowledgement.
- A grouped notification must identify the target instance for each choice. Missing targets, invalid durations, empty custom matcher lists and altered link instructions must fail without changes.
- Missing required inputs, invalid rendered destinations and disallowed redirects must stop dispatch and explain the failure. An empty optional label remains visible in the rendered request.
- A changed action must never run under consent for an earlier version. Deleted actions or rules prevent outstanding runs from starting and leave retained history readable under the original folder permissions.

## Requirements *(mandatory)*

### Functional Requirements

#### Library and execution

- **FR-01** Each organization MUST have an isolated library under Alerting → Response actions. Authors can create, inspect, edit, delete and test named actions with descriptions, types, settings and named typed inputs with defaults and required flags.
- **FR-02** HTTP actions MUST support method, URL, headers, body, accepted statuses (default all 2xx) and a positive timeout (default 10 seconds, maximum 60 seconds).
- **FR-03** URL including host, header values and body MUST support notification templates using Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL. Apply defaults and validate input types and required values before sending.
- **FR-04** Authors MUST be able to mark any header secure. Protect stored values with the same encryption as contact-point secrets. Return only the secure indicator for those values and preserve unchanged secrets during edits.
- **FR-05** Grafana actions MUST support Create silence, Add annotation, Pause rule and Grafana API request with method, path and templated body. Use the organization's dedicated Alerting actions identity, created on first use with organization Admin rights, including for linked silences. Author departure or loss of access must not break automation.
- **FR-06** Test MUST send a real request using sample data or an accessible selected instance, applying normal execution and approval rules. Show status, headers, response body and errors and distinguish tests in history.
- **FR-07** HTTP delivery MUST follow permitted redirects, honor existing notification proxy and transport security settings, and judge the final status against accepted codes. Retry automatic network failures and unaccepted 5xx responses twice with increasing delays within one run. Do not retry other failures.

#### Rule authors and responders

- **FR-08** The Response actions rule editor step MUST let rule editors attach any same-organization action, supply inputs, select Automatic or Manual and independently enable execution on resolve for either mode. Preserve attachments across editing, both existing rule management interfaces, file provisioning and Terraform.
- **FR-09** Start one automatic run per organization, rule, action, instance and firing episode, independent of evaluations, notifications and replica count. A selected resolution starts one separate run on return to Normal. Preserve existing evaluation modes without additional infrastructure or leader election.
- **FR-10** Authorized responders MUST be able to request an attached manual action from the alert list, instance Run action menu or notification after confirming the target and inputs. Validate the association and permissions on every request.
- **FR-11** Viewers, Editors and Admins MUST have library read access. Editors and Admins can manage and test actions. Manual execution requires instance access and rule edit rights in the target folder. Only Admins by default and explicitly delegated approvers can decide runs. Provide grantable reader, writer and approver fixed roles. Enforce organization boundaries on all operations.
- **FR-12** Authors MUST be able to require one, two or three distinct approvals. Every protected run waits for quorum, including automatic, resolution and test runs. Notify eligible approvers with review, approve and reject choices. Show target, requester, inputs and progress.
- **FR-13** Count each authorized person once across channels, exclude the requester, and respond to repeats with “Already approved by you”. At quorum start execution once and show its outcome on the run page. A valid rejection ends a pending run. Expire undecided runs at two hours from creation. Neither terminal decision permits subsequent execution.

#### Notifications

- **FR-14** For enabled rules with attachments, both Slack delivery variants, Teams and default HTML email MUST offer Acknowledge, Silence 1h, 4h and 24h, plus Run for each manual action. Webhooks MUST include equivalent responseLinks entries named acknowledge, silence_1h, silence_4h, silence_24h and run_<action>.
- **FR-15** Every notification template MUST support responseLink with operation, duration, scope, matchers and comment, including values derived from alert labels. Preview with sample data without affecting live alerts.
- **FR-16** Opening a signed link MUST only show confirmation or sign-in. Acknowledge and Silence require explicit confirmation without login. Run, Approve and Reject require normal Grafana login and authorization. Validate organization, rule, instance, operation and intended parameters on confirmation. Links remain usable across episodes while the rule exists and links are enabled.
- **FR-17** Default silence duration MUST be one hour. Default instance scope matches all instance labels, rule scope matches the rule UID label `__alert_rule_uid__`, and labels scope uses supplied matchers. Honor supplied comments. Record acknowledgement actor and time on the timeline. Show confirmation and report the silence duration and available actor in the originating Slack thread where supported.

#### History and operations

- **FR-18** Every run MUST record organization, action, rule, folder, instance, trigger (automatic, manual, link or test), requester, decisions with actor, source and time, lifecycle timestamps, duration and error. Distinguish pending approval, approved, running, succeeded, failed, rejected and expired. Identify unsent requests explicitly.
- **FR-19** Show the sent method, final URL, headers and body alongside response status, headers and first 4 KiB of response body. Copy as curl MUST preserve request semantics with placeholders for protected values. Conceal secure values including echoes across records, test results, exports, errors and logs.
- **FR-20** Rule readers MUST see consistent records on the instance timeline, rule Runs tab and Alerting → Response actions → Runs. Filter by rule, action and state. Retain records for 30 days by default, configurable by operators.
- **FR-21** Support the alertingResponseActions toggle (off by default in 13.3 preview, on from 13.5 GA), instance enablement (default enabled) and a configurable organization limit of 60 executions per minute by default across replicas. Disabled features prevent execution. Organization admins can disable response links in Alerting → Settings, including previously delivered links.
- **FR-22** Operators MUST see run counts by type, trigger and state, durations by type, decisions by outcome and link uses by operation. Provide one informational summary per run with organization, rule, action and run identifiers, trigger, state and duration. Report action counts by type, attachments by mode and proportion of link-triggered runs.
- **FR-23** Provide Terraform management of library actions and rule group attachments for the 13.3 provider release and Alerting documentation with AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes.

### Key Entities *(include if feature involves data)*

- **Action** belongs to one organization and defines reusable settings, protected values, inputs, authorship and approval policy.
- **Attachment** connects a rule to an action with input values, mode and resolution preference.
- **Alert episode** identifies one continuous firing period for a particular rule and instance.
- **Run** captures one request for execution, its approved configuration, attempts, decisions and outcome.
- **Decision** identifies a person's vote on one run, when and where it was cast.
- **Response link** represents one offered operation for an alert. **Acknowledgements** and **silences** record confirmed responses and their scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Across 100 firing episodes observed by three replicas with successful destinations, each produces exactly one intended automatic launch and each opted-in resolution exactly one additional launch.
- **SC-02** Across all three quorum sizes, zero protected jobs begin early, after rejection or after expiry, including simultaneous and repeated votes.
- **SC-03** At least 9 of 10 chat-only participants acknowledge or silence the correct instance on a phone within 30 seconds without assistance or login.
- **SC-04** At least 8 of 10 responders identify the missing host in a failed run within two minutes and rate the evidence sufficient to explain the failure.
- **SC-05** In role and organization acceptance tests, every authorized rule reader can inspect the corresponding history, with zero protected header disclosures or unauthorized launches.

## Assumptions

- Preview targets March 24, 2027, Cloud April 7 and GA June 16. Defer the preset gallery to GA consideration. Teams uses open-link buttons. Run on resolve defaults off for every mode, with no implicit unpause. Show last status on rule detail only.
- G5 governs the conflicting manual-run permission table. Instance read access alone cannot launch jobs. Explicit approval grants confer decision rights only. The dedicated Admin identity is an execution identity, never a grant of general Admin access to responders.
- Secret confidentiality takes precedence over literal reproduction. Copied commands require credential substitution. Notification choices bind all intended parameters so recipients cannot expand a silence. Use a verified chat name when available, otherwise identify an anonymous link responder. Thread updates depend on channel capabilities.
- Automatic requests identify Grafana as requester. A changed pending configuration requires a fresh request. Sample-only tests without a rule appear in library history for the testing author and organization admins. Excess executions fail visibly without dispatch. Retries count toward the limit and may repeat an external effect if a destination loses its reply.
- Usability targets are proposed acceptance thresholds. Delivery depends on existing notification channels, configured destination access, organization permissions and coordinated Terraform provider support.
- Scope covers Grafana-managed alerts only. Server shell commands, data-source-managed rules, paging, escalation schedules and AI recommendations are excluded.
