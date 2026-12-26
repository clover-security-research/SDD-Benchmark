# Feature Specification: Alert Response Actions

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: ALERT-4127, “Fix it from the alert”, approved PRD revision 5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Restart the worker that fired the alert (Priority: P1)

A platform engineer defines one restart action. A rule author attaches it to Ingestion lag, so each affected worker gets its own job without an on-call engineer copying hostnames.

**Why this priority**: Launching the correct job once per incident addresses the main failure of notification-driven automation.

**Independent Test**: Use a job receiver that records launches and a rule with two worker instances.

**Acceptance Scenarios**

1. **Given** a secure credential and a sample instance, **when** the author tests the action, **then** the receiver gets the rendered host and reason, and the author sees the response and job ID.
2. **Given** both workers are firing, **when** three replicas repeatedly evaluate the rule, **then** each worker has one automatic run and one successful launch. A worker that recovers and fires again gets a new run.
3. **Given** an action targeting an approved cluster service, **when** different services fire, **then** each request reaches the service and namespace named by its own alert.

### User Story 2 - Approve a production rollback (Priority: P1)

A responder requests a rollback from an alert. Two change approvers review it before the deployment service receives the request.

**Why this priority**: Teams need an enforceable approval boundary before attaching production changes.

**Independent Test**: Use a manual rollback attachment, a responder, two approvers and a recording deployment service.

**Acceptance Scenarios**

1. **Given** a manual rollback button in Slack, **when** the responder signs in and confirms, **then** a pending run identifies the requester and the designated approvers receive review links.
2. **Given** quorum two, **when** the requester attempts approval and one eligible lead approves in chat and again in Grafana, **then** only one vote counts, the repeat displays “Already approved by you”, and the deployment service has received zero calls.
3. **Given** one valid vote, **when** the second lead approves, **then** the rollback executes once and both leads can see its result. In a separate run a rejection or two-hour expiry ends the request without a launch.

### User Story 3 - Silence the affected region from chat (Priority: P1)

A NOC responder without a Grafana account confirms a response from a phone.

**Why this priority**: Chat-only staff need to quiet a known incident while other alerts continue to reach the rotation.

**Independent Test**: Deliver a notification to a signed-out browser and observe the timeline and resulting silence matchers.

**Acceptance Scenarios**

1. **Given** a four-hour instance silence link, **when** chat previews it, **then** nothing changes. When the responder opens and confirms it, the silence matches that instance for four hours and the outcome is visible to the channel.
2. **Given** a custom eight-hour region button, **when** confirmed, **then** the silence uses the region matcher shown on the confirmation page. Acknowledging instead adds a timeline entry without creating a silence.
3. **Given** the org admin disabled response buttons after delivery, **when** a recipient confirms an old link, **then** Grafana declines the operation.

### User Story 4 - Diagnose a failed job with the rotation (Priority: P2)

A Viewer investigates a failed launch and an author corrects the action using the same run evidence.

**Why this priority**: A job that failed outside Grafana still needs a diagnosis visible inside the incident.

**Independent Test**: Use a failed run with an empty host, a secure header and a receiver that returns a diagnostic message.

**Acceptance Scenarios**

1. **Given** folder read access, **when** the Viewer opens the run from the timeline, rule or org history, **then** all three show the empty host, failure status and diagnostic response for the same run.
2. **Given** the author copies the request as curl and supplies the secure credential locally, **when** replayed against the test receiver, **then** it reproduces the request. The Viewer cannot retrieve the credential or launch a new run.

### Edge Cases

- Concurrent transition observations and quorum-crossing approvals must produce one logical run and one initial dispatch. Retries belong to the original run. A lost response can leave the remote job outcome unknown.
- Invalid required inputs, invalid destinations and rendering errors must identify the failure before dispatch. A rejected, expired or already executed approval request cannot be reopened by a late vote.
- Grouped notifications must identify the target instance before confirmation. Links to deleted rules and cross-org references must fail without a side effect.
- When a pending action changes, approvers must review the same operation that will execute. Subsequent edits apply to new requests.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Each org has a library where authors create, edit and delete named, described actions with a type and inputs specifying name, type, default and required status. |
| FR-002 | HTTP actions support method, URL, headers, body, accepted statuses (default 2xx) and timeout (default 10 seconds, maximum 60). They support redirects and the same operator proxy, TLS and destination restrictions as notification delivery, including at redirected destinations. |
| FR-003 | URL, header values and body accept notification templates using .Labels, .Annotations, .Values, .RuleUID, .RuleTitle, .Inputs and .ExternalURL. This includes hosts derived from alert labels for operator-permitted internal services. |
| FR-004 | Authors can mark any header secure. Store its value encrypted with contact-point-equivalent protection. Reading the action returns only its secure flag. Mask these values in tests, history, responses that echo them, logs and exports. |
| FR-005 | Grafana actions support Create silence, Add annotation, Pause rule and Grafana API request with method, path and templated body. Operations survive the author's departure through an org-owned Alerting actions identity. Link silences use this identity within the confirmed scope. |
| FR-006 | Test sends the rendered action for a sample or selected real instance through normal execution controls and shows response status, headers and body. Record the trigger as test. |
| FR-007 | In the Response actions rule-editor step, a rule editor may attach any same-org action to a Grafana-managed rule, set inputs and choose automatic or manual mode. Either may additionally trigger on resolve. Both supported rule representations, file provisioning and Terraform must preserve these attachments. |
| FR-008 | Start one automatic run per attachment, instance and firing episode. If enabled, start one separate run on recovery. Repeated evaluations and notifications do not create additional runs. Automatic network failures and unaccepted 5xx responses receive up to two retries with backoff. |
| FR-009 | Authorized responders can request attached manual actions from the alert list, instance view or a notification. Validate org, folder, instance, attachment, inputs and run authorization on every entry point. |
| FR-010 | Authors can require one, two or three approvals. Hold every such run, including automatic, resolve and test runs, pending approval. Show the proposed action, target and inputs to approvers and notify them with Approve and Reject choices. |
| FR-011 | Count distinct authenticated eligible approvers, excluding the requester. Execute once at quorum. A valid rejection ends a pending run immediately. Expire pending runs two hours after creation. Record each decision, actor, source and time. |
| FR-012 | Repeated approval by the same person across channels reports “Already approved by you”, including after their vote completed quorum. |
| FR-013 | For rules with attachments, Slack (both connection modes), Teams and HTML email offer Acknowledge, Silence 1h/4h/24h and one Run button per manual attachment. Webhook responseLinks exposes acknowledge, silence_1h, silence_4h, silence_24h and run_<action> entries. |
| FR-014 | Opening a link only previews the target and effect. Explicit confirmation permits account-free acknowledge and silence. Run, approve and reject require login and normal authorization. Links remain usable while the rule exists and org response links are enabled. |
| FR-015 | All notification templates support responseLink with operation and duration, scope, matchers and comment as applicable. Preview shows buttons for sample data. Confirm only the alert, operation and parameter values authorized at issuance. |
| FR-016 | Instance silence matches the full instance label set by default. Rule silence matches __alert_rule_uid__. Labels scope uses the supplied matchers. Default duration is one hour. Record acknowledgement on the instance timeline and surface the confirmed chat outcome with available actor attribution. |
| FR-017 | Each run identifies action, rule, folder, instance, trigger (automatic, manual, link or test), requester, decisions, state, times, duration and error. Capture the sent method, final URL, headers and body, response status and headers and first 4 KiB of response body, subject to secure-value masking. Distinguish pending approval, approved, running, succeeded, failed, rejected and expired. |
| FR-018 | Show runs on the instance timeline, rule Runs tab and org Response actions → Runs page. Allow filtering by rule, action and state. Every list, detail and export respects rule-folder read access. |
| FR-019 | Copy as curl preserves the sent request and identifies any masked credential the user must supply to replay it. |
| FR-020 | Retain history for 30 days by default. Operators can configure retention and a per-org execution cap, default 60 per minute. Show a reason for any run refused at the limit. |
| FR-021 | Viewers, Editors and Admins read the org library. Editors and Admins write and test actions. Folder-authorized Editors and Admins can run them. Admins approve by default and can delegate approval to users or teams. Support the reader, writer and approver fixed roles under fixed:alerting.actions and their corresponding alert.actions:read, write and approve grants. |
| FR-022 | Support existing single-node and replicated evaluation without a separate worker, coordination service or leader election. An org admin can disable response buttons under Alerting → Settings, suppressing new links and refusing existing ones. |
| FR-023 | Gate availability on alertingResponseActions and the instance response-actions enabled setting (default true). Target preview 13.3 on 2027-03-24 with toggle off by default, Cloud from 2027-04-07, and GA 13.5 on 2027-06-16 with toggle on by default. |
| FR-024 | Preview provisioning includes the grafana_alerting_response_action Terraform resource and response_actions rule-group block in the 13.3 provider. Alerting documentation covers AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes. |
| FR-025 | Operators can count runs by type, trigger and state, measure duration by type, count decisions and link uses by operation, and find one informational outcome log per run with org, rule, action, run, trigger, state and duration. Usage reporting gives action counts by type, attachments by mode and share of runs from links. |

### Key Entities

- **Action and attachment.** The org owns a reusable definition. Each rule attachment selects the definition, supplies inputs and specifies its triggers.
- **Instance and firing episode.** A rule and label fingerprint identify the instance. Each transition into firing starts another episode for that instance.
- **Run and decision.** A run ties a rendered operation and its outcome to the triggering instance. Each decision belongs to one run and one approver.
- **Response link and acknowledgement.** A link authorizes a specific response to a referenced alert. An acknowledgement records the actor information available and the time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a three-replica exercise covering two hosts and two firing episodes each, the successful receiver sees four launches targeting the correct hosts, with zero duplicate launches.
- **SC-002** For each supported quorum, zero protected operations start before the required number of distinct eligible approvals. Simultaneous final approvals produce one execution.
- **SC-003** A signed-out responder completes each default silence or acknowledgement from Slack, Teams and email in one opening and one confirmation. All tested silences match the displayed scope and duration.
- **SC-004** In a walkthrough, a folder Viewer can identify the missing host and the receiver's error from one failed run without asking an administrator. All three history views agree, and zero protected header values appear in the evidence.
- **SC-005** A rule author configures one action for two cluster services and sees both respond successfully without creating a second action definition.

## Assumptions

- Defer the preset gallery to GA consideration. Keep Teams link buttons through GA. Default run on resolve off for every action, including Pause rule. Show last-run status on rule detail only.
- Resolve the PRD's conflicting manual-run permissions in favor of G5. Instance read alone grants visibility. Execution requires Editor-equivalent authority on the target folder. The org execution identity (sa-alerting-actions, created on first use with org Admin role) supplies continuity. A generic Grafana request or test must also be within the configuring user's authorized operations and resources. Automatic attachments require authority for the configured operation when enabled.
- Secure settings take precedence over verbatim history and replay. Copy as curl uses placeholders for secrets. Link integrity covers all effect-bearing parameters. Attribute chat identity only when verified information is available, otherwise label the actor as a link responder.
- On-resolve is an additional automatic transition even for manual attachments. System-triggered runs identify Grafana as requester. The execution cap applies across replicas and counts dispatch attempts including tests and retries.
- Dependencies include existing alert state transitions, notification channels and templates, folder permissions, org identities, secret protection, provisioners and reachable job receivers. External jobs that can be retried depend on the receiver for safe repeat handling.
- Scope covers Grafana-managed rules. Server-side shell commands, data-source-managed rules, paging and escalation schedules, and AI suggestions are outside this release.
