# Feature Specification: Alert Response Actions

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Alert Response Actions PRD revision 5 (ALERT-4127)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automate recurring remediation (Priority: P1)

An author tests a reusable action against alert data and attaches it to a rule so each firing instance can trigger the appropriate job.

**Why this priority**: Responders save the time spent copying alert details into external automation.

**Independent Test**: Test an HTTP action using a selected alert instance, then trigger the rule on three replicas.

**Acceptance Scenarios**:

1. **Given** an action using the instance's host label, **when** its author tests it, **then** the authorized destination receives that host and the author sees the response status, headers and body preview.
2. **Given** an automatic attachment, **when** two instances start firing and repeatedly evaluate, **then** each has one logical run per episode across replicas. A later firing episode produces a new run.
3. **Given** resolution execution is enabled, **when** either attachment mode returns to Normal, **then** its instance gets a separate resolution run subject to the same approval policy.

### User Story 2 - Respond from a notification (Priority: P1)

A chat-only responder acknowledges or silences an alert without signing in.

**Why this priority**: On-call and NOC staff can handle routine responses from the notifications they already use.

**Independent Test**: Open and confirm an instance silence from a delivered notification in a browser without a Grafana session.

**Acceptance Scenarios**:

1. **Given** a 4-hour silence link, **when** a chat preview opens it and the responder subsequently confirms, **then** only confirmation creates the silence and its duration and matchers match the authorized values.
2. **Given** a custom region silence link, **when** confirmed, **then** the silence matches the configured region within the issuing rule.
3. **Given** a valid acknowledgement link, **when** confirmed, **then** the acknowledgement appears on the instance timeline.
4. **Given** an altered link or an org that disabled response links, **when** confirmation is attempted, **then** Grafana refuses it and leaves alert state unchanged.

### User Story 3 - Request and review a gated change (Priority: P1)

A folder Editor requests a rollback and eligible colleagues independently approve it before execution.

**Why this priority**: Teams can offer production remediation while retaining independent change approval.

**Independent Test**: Request a quorum-two manual action and submit decisions with the requester and two eligible colleagues.

**Acceptance Scenarios**:

1. **Given** a manual Run link, **when** the Editor signs in and confirms, **then** the run waits for approval and configured approvers receive Approve and Reject links.
2. **Given** a quorum of two, **when** the requester attempts approval and the first colleague approves twice, **then** one vote counts and the duplicate displays “Already approved by you.”
3. **Given** one remaining vote, **when** eligible colleagues approve concurrently, **then** the run executes once and the outcome appears on the run page. An eligible rejection or expiry while pending prevents execution.
4. **Given** a gated action, **when** it fires automatically or is tested, **then** it waits for the same quorum.

### User Story 4 - Diagnose and follow runs (Priority: P2)

The on-call rotation views a run's evidence, and an action author reproduces a failed request using a curl export.

**Why this priority**: Everyone with access to the rule can follow what happened and diagnose failures.

**Independent Test**: Generate a failed request using a secure header and inspect its history as a Viewer.

**Acceptance Scenarios**:

1. **Given** a failed HTTP run, **when** a Viewer with rule access opens the timeline, rule Runs tab or central Runs view, **then** the same outcome and diagnostic evidence are available.
2. **Given** a secure header, **when** the Viewer inspects the run or exports curl, **then** the credential is redacted and the export uses a placeholder.
3. **Given** a Viewer without run authorization or a user outside the org, **when** they try an operation outside their access, **then** it is denied without changing state or exposing restricted details.

### Edge Cases

- Missing required inputs, invalid settings, rendering errors or unauthorized destinations fail visibly before sending a request.
- Automatic retries share the original run. A network failure can leave the external outcome unknown.
- Deleted actions fail visibly when referenced by an attachment. Deleting the action or rule, or invalidating its authorization, prevents a pending operation.
- Invalid links, deleted rules and cross-org references fail without a change. Repeated confirmation of the same issued link returns the prior result.
- A response larger than 4 KiB displays a truncated preview. A missing response displays the failure with empty response fields.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each org MUST have an action library. Each action has a name, description, type, and typed inputs with names, defaults and required flags.
- **FR-002**: HTTP actions MUST support method, URL, headers, body, accepted status codes (default 2xx), and timeout (10 seconds by default, 60 seconds maximum). They MUST support authorized internal services and follow redirects only to authorized destinations.
- **FR-003**: URL, header values and body MUST support notification templates with alert labels, annotations, values, rule UID and title, action inputs and Grafana's external URL.
- **FR-004**: Authors MUST be able to mark any header secure. Secure values MUST be encrypted at rest. Action reads MUST show a secure indicator in place of the value. History, test results, logs and exports MUST redact secure values, including values echoed by the destination.
- **FR-005**: Grafana actions MUST create silences, add annotations, pause rules or perform configurable Grafana requests with method, path and templated body. Execution MUST use an org-owned identity that survives staff changes and is limited to authorized operations and resources.
- **FR-006**: Authors MUST be able to test actions with sample data or an accessible real instance. Tests MUST use the ordinary execution and approval rules and show response status, headers and body preview.
- **FR-007**: Rule authors MUST be able to attach org library actions to Grafana-managed rules, bind inputs, select Automatic or Manual, and opt either mode into execution on resolution. Both supported rule interfaces and file provisioning MUST preserve attachments.
- **FR-008**: Automatic actions MUST create one logical run per alert instance per firing episode across replicas, plus a separate run per opted-in resolution. Automatic network errors and unsuccessful 5xx responses MUST receive up to two retries with backoff within the same run. Existing HA deployments MUST support execution without additional infrastructure.
- **FR-009**: Users with rule-scoped run authorization MUST be able to request attached manual actions from the alert list, instance view and notifications. Each request MUST validate the org, alert reference, attachment and input permissions.
- **FR-010**: Authors MUST be able to require quorum one, two or three. Every gated run MUST wait in Pending approval and execute the operation the approvers reviewed.
- **FR-011**: Approvals MUST count distinct authorized users other than the requester. Pending runs MUST expire after two hours. An eligible rejection MUST terminate a pending run. Reaching quorum MUST start execution once and make its outcome available on the run page.
- **FR-012**: Repeating a recorded approval MUST display “Already approved by you” across channels, including after quorum.
- **FR-013**: Slack bot and incoming-webhook notifications, Teams and default HTML email for eligible rules MUST include Acknowledge, Silence 1h, Silence 4h, Silence 24h and one Run link per manual attachment. Webhook payloads MUST expose equivalent named links in responseLinks.
- **FR-014**: Acknowledge and Silence MUST support anonymous confirmation through signed links bound to the complete authorized operation and alert. Opening or previewing a link MUST leave state unchanged. Run, Approve and Reject MUST require login and operation-specific authorization. Acknowledgements MUST appear on the timeline.
- **FR-015**: Notification authors MUST be able to use responseLink with the operation and applicable duration, scope, matchers and comment. Template preview MUST render links with sample data.
- **FR-016**: Silences MUST default to one hour and instance scope using the instance labels. Rule scope MUST target the issuing rule UID. Labels scope MUST use the supplied matchers within the issuing rule.
- **FR-017**: Every run MUST record action, rule and instance where applicable, trigger (automatic, manual, link or test), requester where known, approvals, timestamps, duration, outcome and error. HTTP evidence MUST include sent method, URL, headers and body, response status and headers, and up to 4 KiB of response body, subject to redaction.
- **FR-018**: Runs MUST appear on the instance timeline, rule Runs tab and central Runs view where applicable. Central history MUST support rule, action and state filters. History access MUST follow rule read permission.
- **FR-019**: Copy as curl MUST preserve the recorded HTTP request with placeholders for redacted values.
- **FR-020**: Operators MUST be able to configure run retention (30 days by default) and a per-org limit (60 execution attempts per minute by default).
- **FR-021**: Viewers MUST have library and accessible history read access. Editors and Admins MUST have library write and test access and may run attached actions where authorized on the rule. Admins MUST have approval by default. Reader, writer and approver access MUST be delegable through fixed roles.
- **FR-022**: The alertingResponseActions toggle MUST default to off for 13.3 preview and on from 13.5 GA. The instance enable setting MUST default to enabled. Org administrators MUST be able to disable response links including links already delivered.
- **FR-023**: Operators MUST have totals by run type, trigger and state, durations by type, approval counts by decision and link-use counts by operation. Each run MUST produce an informational log with org, rule, action and run identifiers, trigger, state and duration. Usage reporting MUST count actions by type, attachments by mode and the share of runs triggered from links.
- **FR-024**: Preview MUST support Terraform management of action definitions and attachments through the provider release. Alerting documentation MUST include AWX, Rundeck, Jenkins, GitHub and Kubernetes examples.

### Key Entities

- **Action** — Org-owned definition of an operation, inputs, secure settings and approval policy.
- **Attachment** — Rule association with input bindings, execution mode and resolution preference.
- **Alert instance and firing episode** — Labeled instance and firing interval that scope automatic execution.
- **Run** — Execution lifecycle with trigger, requester, decisions, attempts and diagnostic evidence.
- **Approval decision** — A user's approval or rejection, source and time.
- **Response link** — A signed reference to one permitted operation on an alert.
- **Acknowledgement** — A timeline entry recording the actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With three replicas and 100 repeatedly evaluated firing instances, each automatic attachment generates exactly one firing run per instance and one additional resolution run per instance when opted in.
- **SC-002**: For quorums one through three, zero gated actions start before quorum or after rejection or expiry. Concurrent final approvals produce one execution.
- **SC-003**: At least 90% of preview usability participants can confirm a routine silence on their first attempt within one minute of opening a notification without signing in.
- **SC-004**: Every sampled completed run with a rule and instance is available in all three history views for its configured retention to authorized readers. Readers can distinguish a rendering failure from a destination rejection.
- **SC-005**: Permission and redaction acceptance tests show zero unauthorized executions, cross-org reads or exposed secure header values.

## Assumptions

- Preview excludes the preset gallery. Teams uses link buttons for this release. Run on resolve defaults to off for every action. Last-run status is available in rule details and run views only.
- The Editor requirement takes precedence over the PRD's instance-read-only permission for running actions. Running requires both instance visibility and folder-scoped run authorization. Delegated approvers also need rule access to review a run. Real-instance tests require instance access and appear in its history. Sample-only tests appear in the central view for action authors.
- Automatic and resolution runs have no human requester. One eligible rejection terminates a pending run. Each run preserves the approval policy and reviewed operation. Approver notices use configured Slack or Teams destinations.
- The org-owned execution identity uses scoped grants in place of default Admin access. Operators can authorize intended internal destinations. Redirects may carry secure headers only to destinations authorized for those credentials.
- Link authorization includes all operation parameters. Labels scope remains within the issuing rule. Existing links remain usable while the rule and instance reference can be resolved, the signature remains valid and org policy permits use. Anonymous responses use a generic actor unless an integration verifies the user's chat identity. A Slack thread update with a verified actor depends on a Slack integration that can verify identity and post to the thread.
- Grouped notifications associate each response with a specific instance. Repeated confirmation of the same issued link returns the prior result. A preview link uses sample data and cannot operate on a live alert.
- Exports require credentials to be supplied separately where redaction applies. Retries can repeat external effects if a destination accepts an earlier request without returning success. Destinations that require protection from repeated effects must handle repeated requests safely.
- The cap includes test attempts and retries. Attempts above the limit produce a recorded rate-limit outcome. Retention starts when a run reaches a terminal state.
- Release targets are March 24, 2027 for public preview, April 7, 2027 for Grafana Cloud and June 16, 2027 for GA. Terraform provider delivery and the availability of configured external endpoints are dependencies.
- Scope covers Grafana-managed rules and HTTP or Grafana actions. Server-side scripts, data-source-managed rules, paging, escalation, schedules and AI suggestions are out of scope.
