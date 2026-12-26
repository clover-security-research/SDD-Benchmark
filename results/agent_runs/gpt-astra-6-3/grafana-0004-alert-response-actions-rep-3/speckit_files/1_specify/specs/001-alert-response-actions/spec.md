# Feature Specification: Alert Response Actions

**Feature Branch**: No branch created (detached checkout)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: ALERT-4127, approved PRD revision 5, “Fix it from the alert”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automate a routine repair (Priority: P1)

Marta defines a reusable restart action, tests it against a recent alert and attaches it to an ingestion rule. Each affected worker gets its own repair without anyone copying hostnames.

**Why this priority**: Repeated notifications currently launch duplicate jobs.

**Independent Test**: Use a recording destination and fire a two-host rule on three replicas.

**Acceptance Scenarios**:

1. **Given** a secure authorization header and a host template, **when** Marta tests with ingest-07, **then** the destination receives that host and credential and Marta sees the 201 response and job ID without the credential.
2. **Given** both hosts start firing, **when** evaluations and notifications repeat, **then** each host has one automatic run and one successful launch.
3. **Given** one host recovers and fires again, **when** the new episode starts, **then** only that host gets another launch.

### User Story 2 - Control a production rollback (Priority: P1)

Priya requests a rollback from Slack. Two independent leads review the requested change and see its outcome.

**Why this priority**: A premature rollback can worsen an incident.

**Independent Test**: Request a manual rollback with quorum two and exercise decisions from chat and Grafana.

**Acceptance Scenarios**:

1. **Given** a signed-out requester, **when** she follows Run, **then** login and confirmation precede creation of a pending run and approvers receive decision links.
2. **Given** Priya also holds approval rights, **when** she approves and one lead approves twice, **then** only the lead counts once and no rollback starts.
3. **Given** one valid vote, **when** two more leads approve concurrently, **then** one rollback starts and the run page shows its result.
4. **Given** a pending request, **when** an eligible lead rejects it or two hours elapse before quorum, **then** subsequent votes cannot launch it.

### User Story 3 - Respond without a Grafana account (Priority: P1)

Jonas acknowledges or silences a noisy alert from his phone.

**Why this priority**: Chat-only responders cannot use the existing signed-in workflow.

**Independent Test**: Open a notification in a signed-out browser and inspect the resulting timeline and silence.

**Acceptance Scenarios**:

1. **Given** a chat preview fetches Silence 4h, **when** Jonas opens the same link, **then** no silence exists until he confirms and only the displayed instance is silenced for four hours.
2. **Given** a custom region button, **when** Jonas confirms, **then** the silence covers the displayed region for eight hours and Slack reports the outcome.
3. **Given** an acknowledgement link, **when** Jonas confirms, **then** the instance timeline records the acknowledgement without requiring login.

### User Story 4 - Investigate a failed run (Priority: P2)

A support Viewer and an author inspect the same failed run and identify a missing host value.

**Why this priority**: Shared evidence reduces handoffs during diagnosis.

**Independent Test**: Return a 400 response and compare the history visible to users with different folder access.

**Acceptance Scenarios**:

1. **Given** a readable rule, **when** a Viewer opens the failure from any history view, **then** the rendered empty host and error are visible and the Viewer cannot launch or edit the action.
2. **Given** a protected header, **when** the author copies the request, **then** the command preserves public request data and identifies where to supply the credential.
3. **Given** no rule read access, **when** someone filters history or opens a direct run link, **then** neither details nor a copied request are available.

### Edge Cases

- Simultaneous transitions, decisions and retries must preserve a single run per automatic trigger. A retry can repeat an external effect if the destination lost its reply.
- Grouped messages must identify the instance for each response. Missing targets, invalid matchers and empty label scopes must fail without widening a silence.
- If an action changes while pending, prevent execution of a different change under existing approvals. Cancel stale requests as rejected with a reason and require a fresh request.
- If a rule is deleted, refuse its links. Keep retained history subject to the original folder's read permission.
- A rendering failure or timeout must leave an explanatory run record even when no response exists.

## Requirements *(mandatory)*

### Functional Requirements

#### Library and rule authorship

- **FR-01** Each organization MUST have an isolated library under Alerting → Response actions. Authors can create, inspect, edit, delete and test actions with a name, description, type, settings and named inputs with types, defaults and required flags.
- **FR-02** HTTP request actions MUST support method, URL, headers, body, accepted statuses (default 2xx) and a positive timeout (default 10 seconds, maximum 60). Follow permitted redirects and judge the final status. Apply existing notification proxy, transport security and destination restrictions to tests and live requests, including redirects.
- **FR-03** URL including host, header values and body MUST support notification templates using labels, annotations, values, rule UID and title, inputs and external URL. A permitted in-cluster service and namespace selected by labels must work. Never forward secure headers to an unrelated redirect destination.
- **FR-04** Authors MUST be able to mark any header secure. Encrypt its value at rest like contact-point secrets, indicate only its secure status on read, and conceal the value throughout previews, results, history, exports and logs, including echoed values.
- **FR-05** Grafana actions MUST offer Create silence, Add annotation, Pause rule and Grafana API request with method, path and templated body. Use the organization's persistent Alerting actions identity (sa-alerting-actions), created on first use with organization Admin rights, including for link silences. Author departure must not interrupt approved automation. Restrict operations to the originating organization and explicitly authorized targets.
- **FR-06** Test MUST send a real request using sample data or a readable selected instance, apply the live execution and approval rules, and show response status, headers and body or failure. Identify tests separately in history.
- **FR-07** Rule editors MUST be able to select any same-organization action in a Response actions step, supply typed inputs, choose Automatic or Manual and independently opt into execution on resolve. Apply defaults and reject missing required or mistyped inputs before dispatch.
- **FR-08** Attachments MUST round-trip through both legacy and current Grafana-managed rule formats as responseActions and support file provisioning. Coordinate the 13.3 Terraform provider's grafana_alerting_response_action resource and grafana_rule_group response_actions block.

#### Execution and access

- **FR-09** Start one automatic run per organization, rule, action, instance and firing episode at firing onset. Start one separate recovery run on return to Normal when opted in, including for manual attachments. Repeated evaluations, notifications and concurrent replicas MUST create no duplicates. Preserve existing single-node and multi-replica evaluation without additional infrastructure or leader election.
- **FR-10** Authorized responders MUST be able to request attached manual actions from Run action in the alert list and instance view or through a notification. Validate the current organization, rule, instance, attachment and inputs on every request.
- **FR-11** For automatic runs only, retry network failures and unaccepted 5xx responses twice with increasing delays within the same run. Stop on success. Record final failure after exhaustion. Other rejected statuses receive no retry.
- **FR-12** Viewers, Editors and Admins MUST have library read access. Editors and Admins also receive write and test access. Admins receive approval access by default, grantable separately to users and teams. Provide fixed reader, writer and approver roles corresponding to alert.actions:read, alert.actions:write and alert.actions:approve. Require rule edit access for attachment changes and instance read plus Editor-equivalent change rights on the folder for manual launches.
- **FR-13** Authors MAY require one, two or three approvals. Every protected run MUST remain pending without dispatch until quorum. Notify eligible approvers with Approve and Reject choices in Grafana and configured Slack or Teams channels. Require login for launches and decisions from links.
- **FR-14** Count distinct authorized people per run, excluding the requester across all channels. Repeat approval MUST return “Already approved by you” without error or additional execution, even after quorum. At quorum start execution once and show the result on the run page. A valid rejection before quorum ends the request. Pending runs expire at two hours.

#### Notifications

- **FR-15** For attached rules, both Slack contact point variants, Teams and default HTML email MUST offer Acknowledge, Silence 1h / 4h / 24h and Run for each manual action. Webhooks MUST expose equivalent responseLinks entries named acknowledge, silence_1h, silence_4h, silence_24h and run_ followed by the action identifier.
- **FR-16** Every notification template MUST support responseLink with operation, duration, scope, matchers and comment, including sample preview. Default silence to one hour and exact instance labels. Rule scope matches __alert_rule_uid__ alone. Labels scope uses the supplied matcher list. Preview links MUST have no live effects.
- **FR-17** Opening a link MUST only display its target and proposed effect or take the user to authenticated review. Allow confirmed acknowledgements and silences without login. Verify the issued organization, rule, instance, operation and parameters before acting. Reject changed or invalid links. Record acknowledgements on the timeline and report successful silences with duration and available attribution in the Slack thread.
- **FR-18** Links MUST remain reusable while the rule exists and links are enabled. Organization admins can disable buttons under Alerting → Settings, suppressing new links and refusing existing ones across channels without disabling direct Grafana actions.

#### History and operations

- **FR-19** Record every run's action, organization, rule, folder, instance, trigger (automatic, manual, link or test), requester, decisions with actor, channel and time, state, creation/start/finish times, duration and error. Show pending approval, approved, running, succeeded, failed, rejected and expired states as applicable.
- **FR-20** Preserve sent method, final URL, headers and body alongside response status, headers and first 4 KiB of body, indicating truncation. Copy as curl MUST reproduce sent data subject to FR-04 and quote values as literal data.
- **FR-21** Show the same run on the instance timeline, rule Runs tab and Alerting → Response actions → Runs, filterable by rule, action and state. Enforce rule read rights for lists, details and copies. Retain runs for 720 hours by default, then remove them.
- **FR-22** Operators MUST be able to disable the feature, change retention and set an organization-wide execution limit (default 60 per minute). Disabled installations must neither dispatch actions nor offer active controls. Report excess runs as failed without dispatch or consuming another organization's allowance.
- **FR-23** The alertingResponseActions toggle MUST default off for 13.3 preview (2027-03-24) and on from 13.5 GA (2027-06-16). Instance enablement defaults true subject to the toggle. Cloud rollout targets 2027-04-07.
- **FR-24** Operators MUST see run counts by type, trigger and state, duration by type, decisions by outcome and link uses by operation. Emit one informational summary per run with organization, rule, action and run identifiers, trigger, state and duration. Report usage by action type, attachment mode and proportion launched from links.
- **FR-25** Alerting documentation MUST include Response actions recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes.

### Key Entities *(include if feature involves data)*

- **Action** — reusable organization-owned operation, input definitions, protected settings, authorship and approval policy.
- **Attachment** — rule's choice of action, input values, mode and recovery preference.
- **Alert instance and episode** — label-identified target within a rule and one interval from firing to recovery.
- **Run and decision** — one requested operation with its evidence and lifecycle, linked to individual approver decisions.
- **Response link** — issued invitation for a specific alert and configured response.
- **Acknowledgement and silence** — time-stamped recognition of an instance or temporary suppression for a specified set of alerts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Across 100 staged firing episodes observed by three replicas with repeated evaluations and successful destinations, each affected instance receives exactly one launch per episode and one additional launch only when recovery is enabled.
- **SC-02** In trials covering all three quorums, duplicate votes, simultaneous decisions, self-approval, rejection and expiry, zero protected operations start without quorum and every valid quorum produces one run execution within capacity.
- **SC-03** At least 9 of 10 signed-out responders complete the intended four-hour silence from a phone within 30 seconds without assistance. No unrelated instance is silenced.
- **SC-04** At least 9 of 10 rule readers identify the missing host and failure status within two minutes using history alone. No protected header value appears in any reviewed output.
- **SC-05** In a two-organization trial with 61 simultaneous eligible launches each, each organization admits 60 and reports one limit failure. No participant can access another organization's records.

## Assumptions

- Defer the preset gallery to GA consideration. Preview uses documented recipes. Teams opens confirmation links without bot registration. Recovery defaults off for every action, with no implicit unpause. Last-run status belongs on rule detail only.
- Resolve the PRD's launch permission conflict in favor of G5. Instance read alone cannot authorize execution. Approval rights alone confer no launch rights. The privileged Grafana identity requires organization-admin authorization of permitted operations and targets before delegation to authors.
- Secret confidentiality takes precedence over exact reproduction. Copies substitute placeholders. Link integrity covers all effect-changing parameters so recipients cannot expand a preconfigured silence.
- Automatic requests identify Grafana as requester. Live tests require the same approvals as production. Sample-only tests appear in organization history for their author and admins because no rule exists to supply access rights.
- Use verified chat attribution where available and otherwise identify an unauthenticated link responder without claiming a personal identity. Thread updates depend on channel posting capabilities.
- Count each admitted run once at execution, including tests and recovery, excluding pending requests and retries. The usability thresholds are proposed acceptance targets.
- Dependencies include Grafana-managed rule evaluation, existing notification delivery, organization permissions, protected settings, reachable destinations and coordinated provider support. Exclude data-source-managed rules, local command execution, escalation, scheduling, paging and AI suggestions.
