# Feature Specification: Alert Response Actions

**Feature Branch**: Current detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Alert Response Actions PRD, revision 5 (ALERT-4127)

## User Scenarios & Testing

### User Story 1 - Run remediation from a firing alert (Priority: P1)

An action author tests a shared action with an alert sample and a rule author attaches it so a firing instance can launch remediation with its own inputs.

**Why this priority**: Responders save the time spent finding jobs and copying alert labels.

**Independent Test**: Create and test an HTTP action against a controlled destination, attach it to a Grafana-managed rule, and trigger two firing episodes across multiple replicas.

**Acceptance Scenarios**

1. **Given** a service destination and request body that use alert labels, **when** the author tests with a sample or chosen real instance, **then** Grafana sends the rendered request and shows its outcome.
2. **Given** an automatic attachment, **when** multiple replicas observe the same firing episode, **then** they produce one run and any configured retry attempts belong to that run.
3. **Given** two different alert instances or two firing episodes of one instance, **when** each starts firing, **then** each gets its own run.
4. **Given** an attachment with resolve execution enabled, **when** the instance returns to Normal, **then** exactly one separate resolve run is created.

### User Story 2 - Respond from a notification (Priority: P1)

A responder acknowledges or silences an alert from Slack, Teams, or email. An Editor can also start a manual action from a notification or from Grafana.

**Why this priority**: Responders can handle routine alerts from a phone, including responders without Grafana accounts.

**Independent Test**: Deliver a notification for an eligible rule and use the links with a signed-out browser and an authenticated Editor session.

**Acceptance Scenarios**

1. **Given** a valid response link, **when** a preview fetches it and a responder subsequently confirms it, **then** only confirmation changes alert state and no login is required for acknowledgement or silence.
2. **Given** a template link for an eight-hour regional silence, **when** it is confirmed, **then** the silence uses the specified region matchers and eight-hour duration.
3. **Given** a manual attachment, **when** an Editor follows its Run link and confirms after signing in, **then** the request is recorded with a link trigger. The alert list and instance view also offer the action.

### User Story 3 - Review a risky action before execution (Priority: P1)

An approver can review a pending action and approve or reject it. A two-person quorum lets a team enforce independent review of a production rollback.

**Why this priority**: Teams can use remediation actions for changes that require independent approval.

**Independent Test**: Request a quorum-two action and submit decisions as the requester and two eligible approvers.

**Acceptance Scenarios**

1. **Given** a pending run with quorum two, **when** the requester tries to approve and one eligible approver approves twice, **then** only one approval counts and the duplicate returns “Already approved by you”.
2. **Given** one valid approval, **when** a second eligible person approves before expiry, **then** execution starts once and the approver can see the outcome on the run page.
3. **Given** a pending run, **when** an eligible approver rejects it or two hours pass without quorum, **then** it becomes rejected or expired and cannot execute.

### User Story 4 - Inspect and debug a run (Priority: P2)

A Viewer follows incident activity. An action author opens a failed run to inspect the rendered request and response and copies an HTTP reproduction for debugging.

**Why this priority**: The whole rotation can see what happened and authors can correct faulty actions.

**Independent Test**: Run an HTTP action against a controlled destination that returns a failure and a response larger than 4 KiB. Open the run as a Viewer with rule access.

**Acceptance Scenarios**

1. **Given** a failed run, **when** a Viewer reads the timeline, rule Runs tab, or global Runs page, **then** all three show the same result and the run detail includes the request and the first 4 KiB of the response body.
2. **Given** a run with a secure header, **when** anyone reads the action, inspects the run or copies it as curl, **then** the header value is withheld and the copied command identifies the credential to supply separately.
3. **Given** a user without read access to the rule's folder, **when** they attempt to list or open the run, **then** its details are inaccessible.

### Edge Cases

- Invalid templates, missing required inputs and invalid destinations produce an actionable failure before a request is sent. An unattached or deleted action cannot be invoked from a stale Run link.
- An old acknowledge or silence link can be confirmed while the original rule exists and links are enabled. A changed operation, target, or parameter invalidates the link. Disabling links or deleting the rule prevents new confirmations.
- Concurrent approvals, rejections and expiry produce one outcome. A duplicate approval by a person whose decision was counted returns the same acknowledgement even after the run leaves Pending approval.
- A slow request respects the action timeout. Automatic network and server failures can be retried, so the destination may receive more than one attempt for a single run.
- Chat attribution uses a verified display identity when available. A signed-out responder without verified identity is recorded as a notification-link responder.

## Requirements

### Functional Requirements

- **FR-001 — Action library.** Each organization MUST have a library of named HTTP and Grafana actions with descriptions, typed inputs, defaults, required flags and type-specific settings. Rule authors can select any action in their organization and supply attachment inputs.
- **FR-002 — HTTP settings.** HTTP actions MUST support method, destination URL, headers, body, accepted status codes (default 2xx), and a timeout (default 10 seconds, maximum 60). Requests MUST follow redirects within the operator's destination policy and use the same network settings as notification webhooks. Operators MUST be able to allow intended internal destinations, including templated service hosts, with destination policy applied after rendering and on redirects.
- **FR-003 — Templates.** Authors MUST be able to template the URL, header values and body using the notification template language and alert labels, annotations, values, rule UID and title, action inputs and Grafana's external URL.
- **FR-004 — Secure headers.** Authors MUST be able to mark any header secure. Secure values MUST be encrypted at rest and withheld from action reads, previews, test results, run history, copied requests and logs. Action reads MUST identify secure fields as such.
- **FR-005 — Grafana operations.** Actions MUST support creating silences, adding annotations, pausing rules and making Grafana requests with configurable method, path and templated body. The operations MUST continue to work after the author leaves. Grafana MUST use an organization-owned execution identity with access limited to authorized operations and targets, and enforce that authorization for custom requests and link-created silences.
- **FR-006 — Test execution.** Action authors MUST be able to test against sample data or an accessible real alert instance using the normal execution and approval rules. The test MUST have a run record and show response status, headers and body when execution completes, subject to history redaction and size limits.
- **FR-007 — Attachments.** Editors of Grafana-managed rules MUST be able to configure action inputs, Automatic or Manual mode, and optional on-resolve execution. Attachments MUST be preserved through both supported rule management surfaces and file provisioning.
- **FR-008 — Automatic runs and HA.** A firing transition MUST create at most one automatic run per organization, rule, action, instance and firing episode, including with concurrent replica evaluation. Resolve execution MUST be independently deduplicated. Grafana MUST support existing single-replica and HA deployments without a separate worker, coordination service or new infrastructure. Automatic network failures or 5xx responses MUST receive up to two retries with backoff when unsuccessful, with attempts recorded under the original run.
- **FR-009 — Manual runs.** Authorized users MUST be able to run an attached manual action from the alert list, instance view and notification links. Grafana MUST validate supplied inputs and authorize against the referenced rule and organization.
- **FR-010 — Approval policy.** Authors MUST be able to require approval with quorum one, two or three. All runs of such an action MUST wait for quorum before any request is sent. Approvers MUST receive a linked approval request through configured Slack or Teams approval destinations.
- **FR-011 — Approval decisions.** Grafana MUST count only distinct eligible organization approvers, excluding the requester. At quorum the run MUST execute once and make the result available from the approval interaction. An eligible rejection MUST terminate the pending run. A pending run MUST expire two hours after creation.
- **FR-012 — Duplicate approval.** Repeating an already recorded approval from any supported surface MUST return “Already approved by you” and MUST leave the approval count and execution unchanged.
- **FR-013 — Notification defaults.** Slack bot-token and incoming-webhook notifications, Teams cards and default HTML email MUST offer Acknowledge, Silence 1h, Silence 4h, Silence 24h and one Run button per manual action for rules with Response Actions. Webhook notifications MUST expose equivalent links in a `responseLinks` object. Existing integrations MUST support link buttons without additional registration.
- **FR-014 — Link confirmation.** Acknowledge and Silence MUST work without login through an explicit confirmation page. Opening or previewing a link MUST have no side effects. Run, Approve and Reject MUST require Grafana login and corresponding permissions. Links MUST authenticate the organization, rule, instance, operation and parameters, and unauthenticated acknowledgement or silence links MUST remain valid for the life of the rule while enabled.
- **FR-015 — Custom response links.** Notification templates MUST offer `responseLink` for choosing an operation and its supported parameters, including duration, scope, matchers and comment. Preview MUST render links using sample data.
- **FR-016 — Acknowledgement and silence.** Grafana MUST record acknowledgement and actor attribution on the instance timeline. Silence MUST default to one hour and instance label matchers, with rule UID or explicit label matcher scopes available. Slack MUST show a thread confirmation when the originating notification supports a thread reply.
- **FR-017 — Run records.** Every run MUST record organization, action, rule, instance, requester, trigger (automatic, manual, link or test), state, decisions, timing, rendered request method, final destination, headers and body, response status and headers, first 4 KiB of response body, and errors where available. Secret data MUST be redacted. The record MUST distinguish pending, approved, running, succeeded, failed, rejected and expired states.
- **FR-018 — Run discovery.** Runs MUST appear on the alert instance timeline, the rule Runs tab and the organization-wide Response Actions Runs page. Users MUST be able to filter run listings by rule, action and state. Rule-folder read access MUST govern run visibility, including for Viewers.
- **FR-019 — Request reproduction.** Copy as curl MUST preserve the rendered HTTP request details available in run history and substitute placeholders for withheld credentials.
- **FR-020 — Retention and access.** Run history MUST be retained for a configurable period defaulting to 30 days. Viewers, Editors and Admins MUST be able to read the organization library. Editors and Admins MUST be able to author, test and manually run actions within their granted access. Admins MUST have approval permission by default. Organizations MUST be able to grant separate library read, library write and approval permissions through fixed roles, including approval grants to users and teams.
- **FR-021 — Rollout and operations.** Grafana MUST expose the `alertingResponseActions` feature toggle, disabled by default in preview 13.3 and enabled by default from GA 13.5. Instance operators MUST be able to enable or disable the feature, configure history retention and configure a per-organization execution limit defaulting to 60 per minute. Org admins MUST be able to disable new response buttons and invalidate use of existing links in their organization.
- **FR-022 — Provisioning and documentation.** The preview release MUST support managing the action library and rule attachments through Terraform, with compatible provider support as a release dependency. Alerting documentation MUST cover the feature and include AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes.
- **FR-023 — Operational visibility.** Operators MUST be able to monitor run counts by type, trigger and state, run duration by type, approval counts by decision, and response-link use by operation. Each run MUST emit one informational summary with organization, rule, action, run, trigger, state and duration. Usage reporting MUST track actions by type, attachments by mode and the share of link-triggered runs.

### Key Entities

- **Action** — Organization-owned definition of inputs, operation, secure settings and approval policy.
- **Attachment** — Relationship between a Grafana-managed rule and an action with input values, trigger mode and resolve behavior.
- **Alert instance and firing episode** — An instance and its interval from starting to fire until resolution, used to associate and deduplicate automatic runs.
- **Run** — Execution request and audit record, with trigger, requester, state, attempts and outcome.
- **Approval decision** — One eligible user's decision on a run, with decision, source and timestamp.
- **Response link** — Notification entry point granting access to confirm a specific response against an alert reference.
- **Acknowledgement** — Alert timeline event with actor attribution and confirmation time.

## Success Criteria

### Measurable Outcomes

- **SC-001** — With three replicas repeatedly evaluating the same instance for two firing episodes, a successful automatic attachment produces exactly two downstream requests and two visible firing runs.
- **SC-002** — In representative responder testing, at least 90% of participants without Grafana accounts can confirm a four-hour silence from a notification on their first attempt within 60 seconds of opening it.
- **SC-003** — Across tests of quorums one through three, 100% of approval-gated runs wait for the required distinct eligible approvals. Rejected and expired runs produce zero executions.
- **SC-004** — For successful and failed runs, all three history views expose the same result to a Viewer with rule access, and no run details to a user without that access.
- **SC-005** — At least 90% of action authors in a representative usability test can locate a failed run and identify an incorrect input using its request and response within two minutes.
- **SC-006** — All supported default notification integrations expose the required response operations, and previewing each link results in zero alert mutations.

## Assumptions

- Preview excludes the preset gallery. Revisit it for GA. Teams uses URL-opening cards for this release. Run status appears on rule detail and run views. The rule list has no last-run status column.
- Run on resolve defaults off for every action. Enabling it triggers a separate resolve run for either mode. A Pause rule action does not acquire an implicit unpause operation.
- The PRD's Editor-only goal governs manual execution where the API table mentions instance read alone. Instance access is necessary alongside a run grant. Test runs follow approval policy, use the same executor as live runs, and can affect real systems.
- The secret protection requirement governs history and curl export when exact reproduction would disclose credentials. A caller supplies those credentials separately. Response data and rendered fields that contain known secure values receive the same redaction.
- The intended independence from the author's account is met by an organization-owned execution identity. The PRD's blanket Admin role is narrowed to authorized operations and targets. Link integrity covers parameters as well as alert identity and operation.
- Automatic requests have no human requester. Approvers can reject only when eligible to approve. Approval notices require configured destinations. Chat thread feedback and display attribution depend on the notification integration providing the necessary context.
- The execution cap counts attempts, including retries and tests. A run blocked by the cap records the reason and sends no attempt above the limit.
- Scope is Grafana-managed alerting. Server-side scripts, data-source-managed rules, paging, escalation and AI suggestions are excluded. Preview, Cloud and GA target dates from the PRD are March 24, April 7 and June 16, 2027 respectively.
- The usability thresholds are proposed acceptance targets. Preview delivery depends on the compatible Terraform provider release, existing notification integrations and connectivity to configured action destinations.
