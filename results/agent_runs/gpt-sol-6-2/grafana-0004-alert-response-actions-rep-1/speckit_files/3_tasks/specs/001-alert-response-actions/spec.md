# Feature Specification: Alert Response Actions

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Alert Response Actions PRD, revision 5 (ALERT-4127).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure and run a response from an alert (Priority: P1)

An Editor defines a reusable action, tests it with alert data, and attaches it to a Grafana-managed rule. Responders can start a manual action from the alert, while routine actions can start automatically.

**Why this priority** — Responders can skip looking up a runbook and copying alert details into another tool.

**Independent Test** — Test an action against a sample, attach it to a rule, and fire the rule against a controlled destination.

**Acceptance Scenarios**

1. **Given** a test destination and an action with required inputs, **when** an Editor tests it with a sample or selected real alert, **then** Grafana validates the inputs and shows the resulting status, headers and response preview.
2. **Given** two instances of a rule with the same automatic attachment, **when** they begin firing across three replicas and remain firing through repeated evaluations, **then** each instance has one logical firing run. A later firing episode gets a new run.
3. **Given** a manual attachment, **when** an Editor with write access to the rule confirms a run in the alert list or instance view, **then** a run is created for the selected instance. A Viewer sees the attachment and history with no run permission.
4. **Given** an attachment with run on resolve enabled, **when** a firing instance resolves, **then** one separate resolve run is created. With the setting disabled, resolving creates zero runs.

### User Story 2 - Approve a production change (Priority: P1)

A responder requests a guarded action and its approvers decide whether it should execute.

**Why this priority** — A single responder cannot unilaterally execute a guarded production action.

**Independent Test** — Request a quorum-two run and exercise separate runs for approval, rejection and expiry.

**Acceptance Scenarios**

1. **Given** a quorum-two action, **when** the requester tries to approve and another approver submits twice, **then** the requester contributes zero votes, the second approver contributes one vote, and the repeat shows “Already approved by you.”
2. **Given** one recorded approval, **when** a second eligible person approves, **then** the run executes once and the result appears on the run page, including when decisions arrive concurrently through different replicas.
3. **Given** a pending run, **when** an eligible person rejects it or the two-hour window elapses before quorum, **then** it becomes Rejected or Expired, respectively, with zero executions.

### User Story 3 - Acknowledge or silence from a notification (Priority: P1)

A chat-only responder confirms routine responses from a notification without signing in to Grafana.

**Why this priority** — The on-call channel can handle routine noise even when responders lack Grafana accounts.

**Independent Test** — Send one eligible alert through each supported integration and use its response controls.

**Acceptance Scenarios**

1. **Given** a valid Slack link and a responder without an account, **when** Slack previews the link, **then** the alert remains unchanged. When the responder confirms Silence 4h, a four-hour silence appears for the intended instance.
2. **Given** a custom template with a permitted region matcher and an eight-hour duration, **when** the responder confirms the link, **then** the resulting silence matches that region for eight hours.
3. **Given** a manual action link or an approval link, **when** an anonymous recipient opens it, **then** Grafana prompts for sign-in and checks the relevant permission before accepting a decision.

### User Story 4 - Inspect and share run results (Priority: P2)

A Viewer follows the run on the alert timeline. An action author inspects a failed request and uses a sanitized curl export to diagnose it.

**Why this priority** — The rotation can determine what happened and fix misconfigured actions using the same record.

**Independent Test** — Trigger a run with a controlled error response and inspect it as a Viewer and as an Editor.

**Acceptance Scenarios**

1. **Given** a failed action with a response larger than 4 KiB, **when** a Viewer with rule access opens the run from any of the three history views, **then** the same failure and response preview appear and the preview occupies at most 4 KiB.
2. **Given** a request containing a secure header, **when** an authorized reader inspects the run or exports it, **then** the header name is visible and the secret is redacted.

### Edge Cases

- Missing required inputs, invalid templates, forbidden destinations and disallowed operations produce actionable errors before any operation executes.
- Deleted or detached actions cannot start new runs from stale links. Prior run records remain readable according to rule access and retention.
- Concurrent final approval, rejection and expiry produce a single outcome. A duplicate approval remains recognizable after the run leaves Pending approval.
- A modified, expired or revoked link produces no mutation. Repeated confirmation of the same routine response does not duplicate its effect.
- Federation of rules across organizations does not grant cross-org library, instance or run access.
- Retries remain part of the original run. If an interrupted request might already have changed the destination, the run reports the uncertain outcome unless the destination protects retries from duplicating the effect.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Each organization MUST have a library where permitted users can list, create, edit, test and delete actions. Each definition has a name, description, type, typed inputs with required flags and optional defaults, and type-specific settings.
- **FR-002** — HTTP actions MUST support configurable method, templated URL, header values and body, accepted statuses defaulting to 2xx, and a timeout defaulting to 10 seconds with a 60-second maximum. Templates MUST support alert labels, annotations, values, rule UID, rule title, inputs and Grafana’s external URL.
- **FR-003** — HTTP execution MUST honor notification proxy and TLS settings. Rendered destinations and redirects MUST remain within operator-authorized destinations. Credentials MUST stay within their approved destination scope. Operators MUST be able to authorize specific internal services for alert-driven workflows.
- **FR-004** — Any request header MAY be marked secure. Grafana MUST protect its value at rest and expose only the secure indicator or a redaction in settings, history, previews, exports and logs.
- **FR-005** — Grafana actions MUST support creating a silence, adding an annotation, pausing a rule and allowed Grafana operations with templated inputs. A dedicated organization identity MUST have only the permissions needed for configured operations. Actions MUST continue to work when the author leaves or loses access. Rule and resource permissions MUST constrain who can configure, test and start privileged operations.
- **FR-006** — Editors with action-write permission MUST be able to test against a sample or a real instance they can access. Tests MUST use the same validation, execution and approval rules as live runs, create a test run record, and show status, headers and body preview when available.
- **FR-007** — Users who can edit a Grafana-managed rule MUST be able to attach actions from its org library, fill in inputs, select Automatic or Manual, and independently enable run on resolve. Provisioning and Terraform MUST support these attachments, and Terraform MUST also support managing library entries.
- **FR-008** — Automatic firing and enabled resolve triggers MUST create at most one logical run per attachment, instance, firing episode and transition, across replicas without additional infrastructure. Eligible automatic network failures and 5xx responses MUST allow up to two retries with backoff when the operation is safe to repeat.
- **FR-009** — Users with write access to the rule and permission to perform the action MUST be able to start attached manual actions from the alert list, instance view or notification link. The run MUST identify the rule, attachment, instance and requester. Per-run inputs MUST pass the same validation as saved attachment inputs.
- **FR-010** — Actions marked Requires approval MUST wait for a quorum of one, two or three distinct eligible people for every trigger. Requesters cannot approve their own runs. A duplicate approval MUST return “Already approved by you.” Eligible rejection MUST end the run without execution. Pending runs MUST expire after two hours. Quorum MUST authorize a single execution, whose result is available from the approval view.
- **FR-011** — Eligible rule notifications MUST expose Acknowledge, Silence 1h, Silence 4h, Silence 24h and one Run link per manual attachment in Slack (bot and incoming webhook), Microsoft Teams and HTML email. Webhook notifications MUST expose equivalent named response links. Approvers MUST be able to receive Approve and Reject links in Slack and Teams.
- **FR-012** — Acknowledge and Silence MUST use a confirmation page usable without a Grafana account. Opening or previewing a link MUST leave the alert unchanged. Confirming an acknowledgement MUST add a timeline entry. Confirming a silence MUST show the outcome. Run, Approve and Reject MUST require sign-in and authorization.
- **FR-013** — Notification authors MUST be able to use the responseLink helper in custom templates and preview it with sample data. A silence MUST default to one hour and the instance label scope. Custom silences MUST support the rule scope and authorized explicit matcher scopes, duration and comment. Anonymous links MUST bind all effect-bearing parameters to their authorization, expire, and respect org and instance settings on confirmation.
- **FR-014** — Every run MUST record the action, rule, instance, trigger, requester if applicable, approval decisions, state, duration and error if applicable. Executed runs MUST include the actual method, final destination, headers and body subject to redaction, plus response status, headers and up to 4 KiB of body. Readers MUST be able to copy the sanitized request as curl.
- **FR-015** — Run history MUST be visible on the instance timeline, rule Runs tab and organization Runs page, with rule, action and state filters on the org page. History access MUST follow rule read access, including for Viewers. Operators MUST be able to adjust the default 30-day retention.
- **FR-016** — Viewers MUST be able to read the org library. Editors and Admins MUST be able to manage it. Approval MUST be granted to Admins by default and assignable independently to users and teams. Custom roles MUST support separate read, write and approval grants.
- **FR-017** — The alertingResponseActions toggle MUST default off in public preview 13.3 and on at GA 13.5. Operators MUST be able to disable the feature and configure a default per-org maximum of 60 execution attempts per minute. Org admins MUST be able to disable response buttons and invalidate their use while disabled, including links in existing notifications.
- **FR-018** — Operators MUST be able to track run counts by type, trigger and state, duration by type, approvals by decision, and response link usage by operation. Run summaries MUST include org, rule, action, run identifier, trigger, state and duration. Usage reporting MUST cover action types, attachment modes and the share of link-triggered runs.
- **FR-019** — Alerting documentation MUST cover configuration, permissions, approving and debugging runs, and authorized integration examples for AWX, Rundeck, Jenkins, GitHub and Kubernetes.

### Key Entities

- **Action** — Organization-owned definition including inputs, operation settings, protected credentials and approval policy.
- **Rule attachment** — Association between a Grafana-managed rule and an action, with input values, firing mode and resolve preference.
- **Alert instance and firing episode** — An instance identified by its labels and a bounded period of firing.
- **Run** — An action invocation with trigger, requester, state, timing, decisions and execution evidence.
- **Approval decision** — An eligible person’s approval or rejection of one run, including time and source.
- **Response link and acknowledgement** — Notification authorization for a specific operation, and the timeline event confirming a response.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Across three replicas and ten repeated evaluations, each tested instance gets one firing run per automatic attachment per episode and one separate run when resolve is enabled.
- **SC-002** — For each supported quorum, all tested guarded runs execute zero times before quorum and at most once after quorum, including concurrent submissions. All tested runs rejected or expired before quorum execute zero times.
- **SC-003** — At least 90% of representative responders complete an instance silence from a supported notification on their first unassisted attempt within one minute, using no Grafana account.
- **SC-004** — At least 90% of representative action authors correctly identify a missing alert label in a failed run within two minutes using the run detail.
- **SC-005** — All tested Viewers with rule access can find the same run result from the three history views. No tested Viewer can execute an action or recover secure header values.

## Assumptions

- Preview ships without a preset gallery. Gallery consideration moves to GA. Teams keeps link buttons for this release. Run on resolve defaults off for every action and does not imply an inverse operation. Latest status is shown on the detail and history views.
- Enabling run on resolve creates an automatic resolve trigger even for Manual attachments. Approval policy applies to test and resolve triggers. Automatic runs have no human requester, so eligible approvers can vote without requester exclusion.
- Manual launch uses rule write access to honor the PRD’s Viewer restriction. Grafana operations are scoped to authorized capabilities and resources, and outbound requests are scoped to authorized destinations. These replace the PRD’s instance-read launch permission and blanket Admin execution. Secure data is redacted from diagnostic surfaces, so curl exports require the author to supply their own authorized credentials.
- Anonymous links default to a 24-hour validity window and authorize the exact operation and parameters offered. Explicit matchers must stay within the authorized alert scope. Links from older messages remain usable within that window while the rule and org policy allow them. A chat-only response is recorded as link-confirmed with an unverified actor unless verified identity is available. Grafana confirmation is required for all contact points. Chat thread updates are included where the existing integration can post them.
- The per-org cap counts attempts including retries and tests. A run denied an execution slot reports the limit in its history. Thresholds in SC-003 and SC-004 are proposed preview usability targets.
- Scope covers Grafana-managed rules in Grafana Cloud and self-managed deployments, including HA and single-node evaluation. Server-side scripts, data-source-managed rules, escalation and paging, and AI action suggestions are outside scope. Delivery depends on existing alert evaluation, notification delivery, org authorization, secure settings and external automation services.
- The PRD targets public preview on 2027-03-24, Cloud rollout from 2027-04-07 and GA on 2027-06-16. Terraform support depends on coordination with the provider release.
