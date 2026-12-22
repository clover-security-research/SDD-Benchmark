<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Offboarding and Handover

**Feature Branch**: No feature branch assigned

**Created**: 2026-12-09

**Status**: Draft

**Input**: Offboarding and Handover PRD v0.7 for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule and manage a departure (Priority: P1)

As a team lead, I can schedule a departure for someone I manage, designate an enabled successor, and track the plan from Accounts.

**Why this priority**: Team leads can act on known departure dates without relying on a separate IT ticket.

**Independent Test**: Create, revise and cancel a future-dated plan as a team lead and verify what each participant sees.

**Acceptance Scenarios**:

1. **Given** a lead and a leaver they can manage, **when** the lead names a successor and saves a future date, **then** one open plan appears, the leaver receives the optional message in their notification and email, and the successor is notified.
2. **Given** an open plan before cutoff, **when** an authorized manager changes the successor or date, **then** the same plan reflects the changes and preview access follows the current assignment.
3. **Given** an out-of-scope account or a disabled team-lead setting, **when** a team lead attempts to manage a plan, **then** the request is denied without changing the plan.

### User Story 2 - Keep work accessible at cutoff (Priority: P1)

As a successor, I receive the leaver's work, outbound shares and team responsibilities so colleagues and partners can continue working.

**Why this priority**: Departures must end account access while preserving business continuity.

**Independent Test**: Run cutoff on a fixture with sessions, files, shares and memberships, inject a step failure, then resume as an authorized administrator.

**Acceptance Scenarios**:

1. **Given** a due plan, **when** cutoff succeeds, **then** leaver access ends, transferred work appears in the successor's Files, eligible outbound links continue working and team roles are in place.
2. **Given** incoming shares from a current teammate and an unrelated sharer, **when** cutoff handles incoming shares, **then** the teammate's eligible share follows the successor and the unrelated sharer can choose whether to re-share.
3. **Given** a cutoff failure, **when** an authorized administrator retries, **then** processing resumes at the failed step and the report identifies the retry without duplicate transfers or notifications.

### User Story 3 - Prepare and protect personal material (Priority: P1)

As a leaver, I can identify personal folders, download them, and leave notes on work folders. As a successor, I can review authorized work while the leaver is still available.

**Why this priority**: Early review supports handover conversations, and the leaver needs time and privacy to prepare.

**Independent Test**: Use a plan with nested personal folders, notes, existing history and a colleague invited through a preview share.

**Acceptance Scenarios**:

1. **Given** a planned handover, **when** the successor opens the preview in a supported client, **then** eligible changes and folder notes appear, edits and deletions are denied, and shares of eligible work can be created.
2. **Given** a personal folder with nested files, versions and shared preview items, **when** the leaver marks it personal, **then** handover access to that subtree and its history ends immediately and plan viewers see aggregate totals only.
3. **Given** personal folders and an approaching cutoff, **when** the leaver requests the ZIP before cutoff, **then** the archive includes those folders once. At cutoff the personal data is permanently removed from the leaver's Files, including recoverable copies in trash and version history.

### User Story 4 - Drive departures from HR (Priority: P2)

As an HR integration operator, I can send authenticated departure changes, diagnose matching failures and track progress.

**Why this priority**: HR can maintain departure dates without re-entering data in Nextcloud.

**Independent Test**: Configure a connector, submit sample and signed events covering create, update, cancel and duplicate delivery, then verify the log and status delivery.

**Acceptance Scenarios**:

1. **Given** a connector in Setup, **when** an operator previews an unsigned sample, **then** field mapping can be reviewed without changing plans or delivering callbacks. A fresh, valid signed submission activates the connector.
2. **Given** a Live connector, **when** HR submits a valid event twice, **then** the event is acknowledged both times and applied once. A fresh update or cancellation takes effect only before cutoff starts.
3. **Given** an ambiguous account match or a failed callback, **when** the authorized operator checks delivery progress, **then** the match failure or callback attempt is visible and pending callback delivery follows the retry schedule.

### Edge Cases

- Last working day today or earlier means immediate eligibility, even when the configured time is later that day. Time changes and cancellation racing with cutoff are resolved by which action takes effect first.
- If the successor becomes disabled or unavailable before execution, fail before disabling the leaver. If the successor becomes unavailable during execution, stop before the next affected action. After execution starts, retry requires the existing successor to become eligible again.
- Same-name leavers and pre-existing folders must have distinct, recognizable handover names. Renaming or moving a marked folder within the leaver's Files preserves its personal designation.
- Nested personal marks count each distinct covered subtree and byte once. Personal exclusions apply to live files, deletions, versions, notes and preview-derived shares. Information already downloaded or seen cannot be recalled.
- Existing successor group memberships and group-admin assignments are retained without duplication. Existing sharing policies still apply, and an item already inaccessible to the leaver is excluded.
- Connector event identifiers are scoped to the connector. Concurrent duplicates have one effect. An update or cancellation without a matching open connector-owned plan is recorded as unapplied. An event received after cutoff starts cannot edit or cancel that plan.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans and access

- **FR-001** — Each plan MUST record leaver, successor, last working day, cutoff, source, original creator and current status. Statuses are Scheduled, In Handover, Executing, Completed, Cancelled and Failed. Scheduled covers an accepted plan awaiting activation of preview or immediate execution. A future plan enters In Handover on save.
- **FR-002** — Authorized creation MUST update an existing editable plan for the same leaver instead of opening another. A plan executing or awaiting cutoff retry blocks another open plan. Before cutoff starts, authorized managers can revise the successor, date and time or cancel the plan.
- **FR-003** — The successor MUST be any enabled local account other than the leaver. The picker puts the current user first as “Me” when eligible. Assignment requires no acceptance. The leaver receives an in-app notification and email on creation, and each newly named successor receives a notification. Cancellation and reassignment end the outgoing successor's preview and preview-derived access.
- **FR-004** — Instance admins can manage all plans. Offboarding admins manage plans across the instance for non-admin leavers. Only instance admins can authorize offboarding an instance admin. Delegated user admins manage non-admin leavers within their account authority, and team leads manage leavers they already have authority to disable, subject to the team-lead setting. Plans are visible to the leaver, current successor, authorized creator, authorized leads and admins. Only instance and offboarding admins can retry cutoff or manage connectors and see the delivery log.
- **FR-005** — My offboarding MUST show the leaver the date, successor and a handover summary. Default cutoff is the configured instance-local time on the chosen day, initially 18:00. Plans for today or earlier become due immediately upon save.

#### Preview and privacy

- **FR-006** — Each successor MUST see a live, read-and-share preview at the root of Files in web, desktop, mobile and WebDAV from plan save until cutoff starts or their assignment ends. It includes eligible deleted files and older versions under the same access and privacy rules. It denies direct writes and deletions. Eligible shares made from the preview carry over when their underlying items are transferred.
- **FR-007** — Until cutoff starts, the leaver MUST be able to mark and unmark owned folders, including nested folders, as Personal, and add short notes to owned folders. The successor sees notes for eligible folders in the Files sidebar. Handover views, reports and audit records expose only aggregate personal folder counts and sizes, including to plan administrators through this feature.
- **FR-008** — The leaver MUST be able to download one ZIP containing all marked folders before cutoff. Send one reminder for the current schedule three days before cutoff, or upon creation or rescheduling if less than three days remain and there is still a handover period.

#### Cutoff and reporting

- **FR-009** — Cutoff MUST start automatically when due, lock edits, remove the preview and record each ordered step. A failed step stops execution and exposes the failure and retry action to authorized admins. Retrying resumes the failed step and preserves completed effects exactly once.
- **FR-010** — Step 1 MUST disable the account, revoke sessions, app passwords and remembered logins, and trigger remote wipe for registered devices. Step 2 MUST permanently remove personal folders and their trash and version copies.
- **FR-011** — Step 3 MUST move the remaining owned Files to the successor under “Handover from <leaver> (<date>)” using the established ownership-transfer behavior. Step 4 MUST preserve eligible outbound user, group, mail, federated and public shares under successor ownership, keeping existing links and recipient access.
- **FR-012** — Step 5 MUST transfer eligible incoming shares whose sharer shares a group with the leaver at cutoff. For other incoming shares, notify the original sharer with a one-click action to share with the successor, subject to the sharer's current permissions.
- **FR-013** — Step 6 MUST grant the successor the leaver's group memberships and group-admin assignments except for the instance-admin group and its associated authority. Keep the leaver's memberships and identify skipped instance-admin membership in the report.
- **FR-014** — Step 7 MUST set an indefinite out-of-office period from cutoff using the configured message and naming the successor. Step 8 MUST deliver the creator and successor an in-app and email report, also available as a PDF, with counts and sizes of files moved and personal folders deleted, outbound and incoming share outcomes, roles granted and steps retried. For connector plans the connector creator is the human reporting recipient.

#### HR connector

- **FR-015** — Connector administrators MUST be able to configure the connector name, HR product preset, field mapping, approved callback destinations and default callback destination, send a test event, pause or resume, rotate the secret and delete the connector. Display the generated secret once at creation or rotation. Protect the stored secret and omit it from logs. Rotation preserves Live status.
- **FR-016** — Each connector MUST support create, update and cancel events with a unique event ID and employee primary email. Create and update also carry successor primary email and last working day. A signed event can identify an approved callback destination. Require a valid connector signature covering the payload and timestamp for plan-changing events and authenticated polling. Reject timestamps more than five minutes from instance time. Setup permits isolated mapping previews only for authorized connector administrators. The first accepted signed event transitions Setup to Live. Paused or deleted connectors reject delivery and polling.
- **FR-017** — Resolve supplied primary emails uniquely across the instance. A missing or ambiguous account match MUST be recorded as Unmatched and leave plans unchanged. A matched accepted event returns the plan identifier when assigned, and a duplicate is acknowledged without reapplying the event. HR plans follow manual plan rules for non-admin leavers, including immediate cutoff, and display the connector source. Instance-admin departures require an instance admin to create a manual plan.
- **FR-018** — On every connector plan status change, send the event identifier, plan identifier, status, step and message to the latest accepted event's approved destination, falling back to the connector default. Callback destinations MUST be verified against explicit administrator configuration before delivery, including if delivery is redirected. Explicitly enrolled internal HR destinations are supported. Callback delivery stops for paused or deleted connectors.
- **FR-019** — Failed callback deliveries MUST be retried after 1, 5, 15 and 60 minutes, then hourly within the first 24 hours. Connector-authenticated polling returns the status payload and the last attempt time and HTTP status. The restricted delivery log includes the last 500 events per connector, payload, outcome and up to 2 KB of sanitized callback diagnostics. Polling exposes only events belonging to that connector and excludes raw response bodies.

#### Administration and observability

- **FR-020** — The bundled feature MUST ship enabled for Nextcloud 36, with a delegable Offboarding settings section. Settings include team-lead access (on by default), default cutoff, out-of-office message and connector management. The default message says the leaver has left the organization and directs readers to the successor. Authorized operational users can list plans, retry failed plans and list connectors through the administrative command interface.
- **FR-021** — Audit plan creation, updates and cancellation with actor or connector, cutoff start, each step result and retry, and connector creation, pause, deletion, rotation and state changes. Log creation and changes in the leaver's Activity, and assignment and completion in the successor's Activity. Other apps can observe creation, update, cancellation, cutoff start and cutoff completion with plan and participant identifiers.
- **FR-022** — Opted-in telemetry MUST measure plans per month, proportion from HR, median time from creation to cutoff, failure rate by step and proportion of successors opening previews.

### Key Entities

- **Offboarding plan** — Participants, schedule, state, source, creator and execution progress.
- **Personal folder designation** — Plan and stable folder identity with marking time.
- **Handover note and preview share** — Folder-specific context and access granted through a plan's preview.
- **Cutoff step and handover report** — Ordered execution results, retry history and aggregate outcomes.
- **HR connector, event and callback attempt** — Connector settings and state, attributed submission and match outcome, and status delivery history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner team leads can schedule and revise a plan on their first attempt in under three minutes without IT assistance.
- **SC-002** — At least 95% of due plans on a healthy beta instance start within five minutes of becoming due. Include scheduled and immediate departures in the measurement.
- **SC-003** — In representative cutoff trials, all eligible outbound share links and recipients retain access, all eligible work files and team roles reach the successor, and every tested leaver session or remembered credential is rejected after cutoff.
- **SC-004** — In the privacy acceptance suite, zero personal names, contents or histories are accessible through handover views, shares and reports once marked. All marked test material is excluded from transfer and unavailable through trash and versions after cutoff.
- **SC-005** — Every duplicate delivery and forced cutoff retry in the acceptance suite produces exactly one set of applicable handover effects. Every completed run produces a report with reconciled counts and retry outcomes.

## Assumptions

- Use the instance time zone for all plans and the next valid local instant for a nonexistent daylight-saving time. Use the earlier occurrence for a repeated time. Use “Successor” throughout. Group checklist templates and delivery to a leaver's personal email are deferred.
- A connector can update or cancel plans it owns. A collision with a manual plan or a different connector's plan is logged for an authorized human to resolve. Manual authorized managers can still act on connector plans. Preserve original source and creator on edits.
- Connector pilots use signed submissions. Sample mapping can run without a signature in the authorized settings workflow. Callback destinations require explicit enrollment, redirects require independent approval of their destination, and polling provides bounded status diagnostics. These decisions revise the PRD's Setup, callback destination and polling proposals.
- Privacy takes precedence when work is marked Personal. The leaver is notified when the plan is saved and can mark material as soon as the plan appears. Until a folder is marked, eligible work is visible in the live preview. Immediate departures have no preparation window and apply any personal designations already recorded on the plan. Work with no personal designation is eligible under the normal ownership and sharing rules.
- The plan depends on existing account controls, ownership transfer, sharing, group administration, absence handling, notifications and registered device wipe. Wipe completion depends on the device reconnecting. Account deletion, rehire automation, multi-step approval, migration of groupware data and changes to existing ownership-transfer entry points are outside this release. Out-of-office is the groupware exception.
- Beta targets are acceptance assumptions. The planned beta starts on 21 January 2027 with Hanseatic, Kestrel, Valmont and Brightwater, followed by the 18 February feature freeze and 25 March release target.
