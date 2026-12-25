# Feature Specification: Alert Response Actions

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: ALERT-4127, “Fix it from the alert”, approved PRD revision 5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Restart the affected worker (Priority: P1)

A platform engineer defines a restart job once. A rule author attaches it to an ingestion-lag rule so the on-call responder can see which worker restarted.

**Why this priority**: Removes the repeated work of transcribing a host into an external job and launching it on each incident.

**Independent Test**: Use a job destination that records launches. Fire the same rule for two workers and keep one firing through repeated evaluations on three replicas.

**Acceptance Scenarios**:

1. **Given** a sample or selected recent instance, **when** the author tests the action, **then** the destination receives its host and summary and the author sees the launch status, headers and job identifier.
2. **Given** a successful destination, **when** both workers start firing, **then** each gets one launch and one run on its timeline. Continued firing creates no further run. Recovery followed by another firing starts a new episode.
3. **Given** two services in different namespaces, **when** each fires with the same drain action attached, **then** each request reaches the service and namespace named by its own instance.

### User Story 2 - Approve a production rollback (Priority: P1)

An Editor requests a rollback from Slack. Two change approvers review the request before the deployment service receives it.

**Why this priority**: A mistaken rollback affects production. The approval decision must govern every way to launch it.

**Independent Test**: Attach a manual rollback with quorum two and use a requester, two approvers and a destination that counts launches.

**Acceptance Scenarios**:

1. **Given** a manual attachment, **when** the responder follows Run, signs in and confirms, **then** a pending request appears and designated approvers receive Approve and Reject choices.
2. **Given** one eligible approval, **when** the same lead approves in another channel, **then** they see “Already approved by you” and the count stays at one. The requester cannot contribute a vote.
3. **Given** the second distinct eligible approval, **when** it arrives, **then** one rollback executes and both leads can see its result. Rejection or expiry before quorum closes the request without execution.

### User Story 3 - Silence an alert from the notification (Priority: P1)

A NOC responder with no Grafana account opens Silence 4h from a phone and confirms the instance and duration.

**Why this priority**: Chat-only responders must be able to quiet the intended alert while staying in their incident workflow.

**Independent Test**: Deliver the message, open it without signing in, then confirm and inspect the resulting silence and incident thread.

**Acceptance Scenarios**:

1. **Given** a link preview or a responder opening the link, **when** the confirmation page loads, **then** the alert is unchanged. Confirming creates the displayed four-hour silence and the Slack thread reports the outcome.
2. **Given** a custom regional eight-hour button, **when** confirmed, **then** its silence matches the configured region for eight hours. Acknowledge instead records an event on the instance timeline.
3. **Given** an org admin disables response buttons, **when** a recipient confirms an old link, **then** Grafana refuses it and the next notification omits the buttons.

### User Story 4 - Diagnose a failed run (Priority: P2)

A support Viewer follows an incident while the author finds and fixes a missing hostname in a failed request.

**Why this priority**: Shared evidence lets the rotation diagnose the failure without access to the external job console.

**Independent Test**: Return a 400 for an empty target and find the same run from the instance, rule and org run list.

**Acceptance Scenarios**:

1. **Given** a readable rule, **when** a Viewer opens the failed run, **then** they see the empty target alongside the destination's error and can copy a curl command with protected credentials represented by placeholders.
2. **Given** a corrected template, **when** the author tests it again, **then** the new result shows the corrected target and the earlier run retains its original evidence.

### Edge Cases

- Concurrent evaluations, approvals and repeated button presses across replicas must yield one logical transition and at most one launch at quorum. A replayed approval by a voter still reports their prior decision after execution.
- Rules with no attachments and existing provisioned rules keep their current notification and evaluation behavior. An invalid input or unrenderable destination yields a diagnostic before dispatch.
- A deleted rule, altered link parameters, disabled organization or mismatched organization must produce no response-link side effect. Link previews using sample data cannot change live alerts.
- At the execution cap, surface the limiting reason and do not dispatch excess executions. A failed automatic request may have reached the destination before its response was lost. Record retries under the original run so responders can distinguish attempts from new episodes.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
|---|---|
| FR-001 | Each org has its own library. Authors can create, read, update and delete named, described HTTP or Grafana actions with named, typed inputs, defaults and required flags. |
| FR-002 | HTTP authors choose method, URL, headers, body, accepted status codes (default 2xx) and timeout (default 10 seconds, maximum 60). Any header can be secure. |
| FR-003 | URL including hostname, header values and body support notification templates using labels, annotations, values, rule UID, rule title, inputs and external URL. Follow permitted redirects and respect existing notification proxy, TLS and destination controls, including for internal services. |
| FR-004 | Encrypt secure header settings at rest as for contact points. Reading settings returns only a secure indicator for those values. Protect those credentials throughout test results, history, logs and exports. |
| FR-005 | Grafana operations include Create silence, Add annotation, Pause rule and Grafana API request with configurable method, path and templated body. Use a durable per-org Alerting actions identity (`sa-alerting-actions`, org Admin) created on first use, including for link silences. Operations survive the author's departure. |
| FR-006 | Test uses a sample or selected real instance and the same rendering, delivery, approval and recording rules as a live action. Show response status, headers and body when available. |
| FR-007 | The rule editor's Response actions step lets folder rule authors select org actions, supply inputs, choose Automatic or Manual and independently opt into execution on resolve. Both supported rule representations, file provisioning and Terraform must preserve attachments. |
| FR-008 | Create one automatic run per org, rule, action, instance and firing episode, including with concurrent replicas. An enabled resolution trigger gets its own single run. Retry automatic network failures or unaccepted 5xx responses twice with backoff. |
| FR-009 | Authorized responders can request attached manual actions from the alert list, instance view and notification. Validate rule, instance, attachment, inputs and folder authorization on each request. |
| FR-010 | Authors may require one, two or three approvals. Each protected run starts pending. Show requester, target, requested operation, required quorum and decisions to reviewers. |
| FR-011 | Only distinct authorized approvers other than the requester count. Reaching quorum executes once. An eligible rejection ends a pending run. At two hours a still-pending run expires and cannot execute. |
| FR-012 | A repeat approval by the same person returns “Already approved by you” across supported channels without increasing the count. |
| FR-013 | For attached rules, Slack (both contact point variants), Teams and HTML email offer Acknowledge, Silence 1h, 4h and 24h, and Run for each manual attachment. Webhooks expose equivalent responseLinks entries named acknowledge, silence_1h, silence_4h, silence_24h and `run_<action>`. |
| FR-014 | Opening a notification button displays the intended operation without changing state. Confirmed acknowledge and silence require no Grafana account. Run, approve and reject require Grafana login and current authorization. Record who responded to the extent their identity is known. |
| FR-015 | All notification templates support responseLink with operation, duration, scope, matchers and comment. Preview renders against sample data. Only the operation and parameters authorized by the issued link may be confirmed. |
| FR-016 | Silence defaults to one hour and exact instance-label matchers. Rule scope matches `__alert_rule_uid__`; labels scope uses the supplied matchers. Links remain usable across episodes while the rule exists and response links remain enabled. |
| FR-017 | Each run records action, rule, folder, instance, automatic/manual/link/test trigger, requester, approvals, state, timing, duration and error. Capture the sent method, final URL, headers and body alongside response status, headers and first 4 KiB of response body, subject to credential protection. |
| FR-018 | Show runs on the instance timeline, rule Runs tab and org Response actions → Runs page. Filter by rule, action and state. Apply the rule folder's read permission to lists, details and exports. |
| FR-019 | Copy as curl reproduces the recorded request, including rendered values. Indicate where the user must supply a secure value locally. |
| FR-020 | Operators can configure run retention (default 720 hours) and the per-org execution cap (default 60 per minute). Remove history once its retention period elapses. |
| FR-021 | Viewers, Editors and Admins can read the org library. Editors and Admins can manage and test actions. Manual execution requires Editor-equivalent authority on the target folder. Admins approve by default and approval is independently grantable to users and teams. Provide the reader, writer and approver fixed roles described in the PRD. |
| FR-022 | Org admins can disable response buttons under Alerting → Settings, invalidating previously issued links while disabled. Operators can disable the feature instance-wide. Existing HA evaluation modes must work without an additional coordination service, worker or leader election. |
| FR-023 | Track run counts by type, trigger and state, durations by type, approval decisions and response-link uses by operation. Emit one informational summary per run with org, rule, action, run, trigger, state and duration. Report action counts by type, attachments by mode and the fraction of runs originating from links. |
| FR-024 | Target 13.3 public preview on 2027-03-24 with alertingResponseActions off by default, Cloud availability from 2027-04-07 and 13.5 GA on 2027-06-16 with the toggle on by default. The response-actions operator setting defaults to enabled. Coordinate preview Terraform support for grafana_alerting_response_action and grafana_rule_group.response_actions, and publish AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. |

### Key Entities

- **Action** — reusable org-owned definition with inputs, operation, protected settings, approval policy and authorship.
- **Attachment** — one rule's choice of action, input bindings, trigger mode and resolution behavior.
- **Alert instance and episode** — a labeled instance of a rule and the interval from firing to recovery.
- **Run** — one requested execution with its context, evidence and lifecycle (pending approval, approved, running, succeeded, failed, rejected or expired).
- **Approval decision** — a person's approve or reject decision for a specific run, with source and time.
- **Response link and acknowledgement** — a notification grants a scoped response for one alert reference. An acknowledgement records its actor and time on the timeline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — With three replicas, two affected workers and two firing episodes each, a successful restart destination receives exactly four launches with the correct host. Repeated evaluations add zero runs.
- **SC-002** — For each supported quorum, zero protected runs execute before quorum or after rejection or expiry. Each approved run executes once even when final votes arrive together.
- **SC-003** — A responder without an account can acknowledge or create each advertised silence from all three notification channels in one confirmation. Opening any number of previews creates zero changes.
- **SC-004** — In a walkthrough of the failed-hostname scenario, an author can identify the missing label using only the run detail, correct it and demonstrate a successful test. A Viewer of that rule can locate both outcomes from all three history views.
- **SC-005** — In acceptance tests, zero secure header values appear in library reads, test displays, history, logs or copied commands. A Viewer alone can initiate zero manual jobs.

## Assumptions

- Defer the preset gallery to GA consideration. Preview ships recipes. Teams uses link buttons through preview and GA. Reconsider Action.Execute when bot registration becomes available.
- Run on resolve defaults off for every action, including Pause rule. Opting in requests the configured operation on recovery, with the same approval policy. Last-run status appears on rule detail only.
- G5 resolves the conflict with the PRD's instance-read manual-run permission. Read-only access permits inspection. Manual changes require Editor-equivalent authority. Tests that send real operations require the same approval as production.
- G4's request evidence and curl export preserve nonsecret values. FR-4 takes precedence where an exact reproduction would reveal credentials. Credentials are supplied separately when replaying.
- The org automation identity must support the configured operations across folders. Its elevated authority may only perform operations authorized for that use by the org. For accountless responses, use a verified channel identity when available and identify an unverified link responder as such otherwise.
- Existing alert evaluation, contact points, identity and secrets facilities are dependencies. Provider release coordination is external to this checkout. Scope is Grafana-managed rules. Server shell commands, data-source-managed rules, escalation schedules, paging and AI suggestions are outside this release.
