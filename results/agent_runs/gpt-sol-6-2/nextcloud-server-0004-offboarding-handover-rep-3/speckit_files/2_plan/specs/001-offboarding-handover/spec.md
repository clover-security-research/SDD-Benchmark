# Feature Specification: Offboarding and Handover

**Feature Branch** — Current checkout (detached HEAD)

**Created** — 2026-12-09

**Status** — Draft

**Input** — Offboarding and Handover PRD v0.7, targeting Nextcloud 36.

## User Scenarios & Testing

### User Story 1 - Schedule a departure (Priority: P1)

As a team lead, I want to schedule a colleague's departure and name a successor so the team can prepare before cutoff.

**Why this priority** — The team needs a visible date, owner and status before it can coordinate the handover.

**Independent Test** — Create a future plan from Accounts, then edit and cancel it using a team lead who manages the leaver.

**Acceptance Scenarios**

1. **Given** an accessible leaver, **when** a lead saves a future plan, **then** the leaver sees it in My offboarding and receives the lead's message in an in-app notification and email. The successor is notified.
2. **Given** an open plan, **when** an authorized manager submits another plan for the same leaver, **then** the existing plan is updated. A successor change revokes the previous successor's plan and preview access immediately.
3. **Given** an inaccessible account or an invalid successor, **when** a manager attempts to save, **then** the request is rejected without changing the plan. **Given** an executing plan, **when** a manager attempts an edit or cancellation, **then** it is rejected.

### User Story 2 - Prepare the handover and protect personal folders (Priority: P1)

As a successor, I want to inspect current files and folder notes before cutoff. As a leaver, I want to take my personal folders with me.

**Why this priority** — The team needs time to ask questions and the leaver needs control over private material before transfer.

**Independent Test** — Use a future plan with a nested personal folder, historical content, and a collaborator.

**Acceptance Scenarios**

1. **Given** a new plan, **when** the successor opens Files on web, desktop, mobile or WebDAV, **then** they see a live read-only handover preview. The web Files sidebar shows the leaver's notes on eligible folders.
2. **Given** a folder with versions and preview shares, **when** the leaver marks it personal, **then** the preview and its derived shares stop exposing the folder, its notes, and its historical content. Other plan viewers see aggregate count and size only.
3. **Given** overlapping personal marks, **when** the leaver downloads the ZIP, **then** eligible files appear once under their relative paths. Unmarking restores preview eligibility subject to any remaining ancestor mark.

### User Story 3 - Complete the departure and keep work available (Priority: P1)

As a plan manager, I want cutoff to secure the account and hand over the work with a record of what happened.

**Why this priority** — Staff and partners need continued access to work and the organization needs a reliable end to the leaver's access.

**Independent Test** — Execute a due plan with active credentials, registered wipe devices, personal content, incoming and outgoing shares, and group roles. Repeat with a forced failure and retry.

**Acceptance Scenarios**

1. **Given** a due plan, **when** cutoff completes, **then** the leaver cannot sign in or sync, personal data is purged, and the successor sees the dated handover folder. Eligible existing recipients and public URLs still work.
2. **Given** eligible team shares and other incoming shares, **when** cutoff handles them, **then** the eligible team shares continue and other sharers receive a re-share action. Group assignments transfer with the instance-admin exception. The leaver's original memberships remain.
3. **Given** a failed step, **when** an authorized admin retries, **then** the run resumes at that step without duplicating completed effects. After completion the report records the retry and recipients receive the configured out-of-office behavior from cutoff onward.

### User Story 4 - Drive plans from HR (Priority: P2)

As an HR integration administrator, I want signed HR events to manage departures and receive status so HR and Nextcloud agree.

**Why this priority** — Automated delivery avoids re-entry and lets HR track processing failures.

**Independent Test** — Configure a connector and exercise setup, signed activation, matching, duplicate delivery, updates, cancellation and status delivery.

**Acceptance Scenarios**

1. **Given** a configured connector, **when** an unsigned sample arrives in Setup, **then** it can be inspected for mapping by an authorized admin and causes no plan or callback. A valid signed event activates the connector and is processed.
2. **Given** a signed event matching unique primary account emails, **when** HR submits it again with the same identifier, **then** the second delivery is acknowledged without another plan change. Unmatched or ambiguous accounts produce a visible delivery result.
3. **Given** a Live connector and an approved destination, **when** a plan changes status, **then** HR receives the status or can retrieve it by authenticated polling. A destination outside the connector's approved scope is rejected before contact.

### Edge Cases

- A request for today or a past day starts cutoff immediately. It does not wait for the configured hour.
- If the successor becomes ineligible before cutoff work begins, execution fails before account or data changes. An admin may correct the successor and retry if cutoff work has yet to begin.
- Concurrent edits, cancellation and cutoff are resolved in a single order. An edit or cancellation accepted before cutoff governs the run.
- Name collisions receive a distinct folder name while preserving the recognizable handover label.
- A plan may contain no eligible files, shares or groups. Empty steps still complete and appear in the report.
- Privacy marks follow folders through moves and apply to in-scope recoverable copies. Preview access ends when cutoff starts or the plan is cancelled.

## Requirements

### Functional Requirements

- **FR-001** — In Accounts, instance admins and Offboarding delegated admins may manage plans across the instance. Delegated user admins may manage non-admin accounts within existing account-disable authority. Team leads may manage accounts they can already disable, subject to the team-lead setting. Enforce access before each operation.
- **FR-002** — Store one open plan per leaver, with successor, last working day, cutoff, status, source and original creator. A repeat create updates the open plan within its editable period. Expose scheduled, in handover, executing, completed, cancelled and failed states. The preview is available as soon as a future plan is saved.
- **FR-003** — Offer every enabled account other than the leaver as successor, with the acting manager shown first as Me when eligible. Successor acceptance is optional and does not delay cutoff. Managers may change the successor, date or cutoff time or cancel until execution starts.
- **FR-004** — Default to 18:00 instance time on the last working day. Initiate cutoff for today's or past dates on save. For future plans start when due, with a target of five minutes under normal operation.
- **FR-005** — Show plan details to the leaver, current successor, authorized creator, team leads with access to the leaver, Offboarding delegated admins and instance admins. Notify affected parties of creation, changes and cancellation. Show HR origin with the connector name.
- **FR-006** — Present eligible live Files content, Deleted files and older versions under Handover from <leaver name>. Allow the successor to share eligible items with colleagues but prohibit writes and deletions through the preview and its derived shares. Carry eligible derived shares over to the final copy.
- **FR-007** — Let the leaver write short notes on eligible folders and display them on the corresponding preview folders. Let only the leaver mark or unmark their own folders and download a combined personal ZIP before cutoff. Send a reminder three days before cutoff for plans open at that time.
- **FR-008** — Exclude personal folders and descendants, notes, deleted copies and versions from handover and preview access. Show other authorized plan viewers only personal-folder totals. Apply exclusions when personal marks are saved, including to preview-derived access already granted.
- **FR-009** — Execute the following steps in order, record their outcomes and stop on failure. Only instance admins and Offboarding delegated admins may retry from the failed step. Repeated execution must preserve completed effects without creating duplicate folders, shares, assignments or reports.
  1. Disable the account, revoke sessions, app passwords and remembered logins, and request remote wipe for registered devices.
  2. Permanently purge marked folders and their Deleted files and versions.
  3. Move remaining Files content into the successor's Files under Handover from <leaver> (<last working day>).
  4. Preserve eligible outgoing user, group, mail, federated and public shares under the successor with equivalent permissions, recipients and working links.
  5. Continue eligible incoming shares from sharers who share a group with the leaver, where existing ownership-transfer policy permits. Notify all other incoming sharers with a one-click re-share action, subject to their current sharing permissions.
  6. Add the successor to the leaver's groups and grant corresponding group-admin assignments, excluding instance administrator privileges. Keep the leaver's memberships.
  7. Set an indefinite out-of-office period starting at cutoff, with the successor as replacement and the configured reply.
  8. Deliver the handover report.
- **FR-010** — Provide the plan creator and successor an in-app and email report with PDF download. Report counts and sizes of transferred files and deleted personal folders, outgoing and incoming share outcomes, group and group-admin changes, skipped instance-admin membership and any retried steps. Never disclose personal filenames or contents.
- **FR-011** — Allow instance admins and Offboarding delegated admins to create and manage connectors with name, HR product, mapping presets and editable mappings, approved callback destinations and default callback. Show the generated secret once. Support Setup, Live and Paused, deletion and secret rotation without leaving Live.
- **FR-012** — Accept authenticated HR creation, update and cancellation events carrying a connector-scoped event ID, employee primary email, applicable successor email and last working day, and optional callback destination. Resolve each required email uniquely across all accounts. Record missing or ambiguous matches as unmatched. Successful changes follow the same plan rules as manual changes.
- **FR-013** — Authenticate processing and polling in every connector state with a connector-specific signature that binds the request and timestamp. Reject requests older than five minutes or more than five minutes ahead. The first valid signed event activates a Setup connector. Paused or deleted connectors reject processing and polling. Acknowledge authenticated duplicate events without side effects. A processing receipt identifies the event and provides the plan ID once available.
- **FR-014** — Provide an authorized mapping and test-event workflow during Setup. Unsigned mapping samples must be limited to an authenticated administrator's setup session and must have no production effects.
- **FR-015** — Deliver each connector-origin plan status change to the current event's approved callback destination or the connector's approved default. Before any network request, enforce the connector's approved destination scope, including address resolution and each redirect. Permit internal middleware only through instance-admin approval for the specific destination. Report event ID, plan ID, status, step and message. Retry failures after 1, 5, 15 and 60 minutes, then hourly for up to 24 hours.
- **FR-016** — Allow authorized HR polling for the connector's own events. Show the same status information plus latest callback attempt time and outcome. Admin delivery logs show up to 500 recent records per connector with mapped event details and bounded, redacted callback diagnostics. Polling exposes only a sanitized outcome and no upstream response body.
- **FR-017** — Ship enabled in Nextcloud 36, with delegated Offboarding administration, a team-lead toggle defaulting on, configurable cutoff time and reply template, connector state and event address, test-event action and delivery log. Provide administrative command-line operations to list plans and connectors and retry failed plans.
- **FR-018** — Audit plan creation, changes and cancellation with actor or connector, cutoff start and each step outcome, and connector lifecycle and secret rotation. Publish activity for leavers on creation and change and for successors on assignment and completion. Make creation, update, cancellation, cutoff start and cutoff completion available to other apps, with identifiers for the plan, leaver and successor.
- **FR-019** — For opted-in instances, measure monthly plan volume, HR share, median preparation time, failure rate per cutoff step and the proportion of successors who opened the preview.

### Key Entities

- **Offboarding plan** — Leaver, current successor, creator, source, schedule, status and ordered cutoff outcomes.
- **Personal designation and folder note** — Plan-scoped records associated with folders, with distinct privacy and visibility rules.
- **Handover preview and report** — Temporary access to eligible current and historical work, and a durable summary of cutoff outcomes.
- **HR connector** — Product and field mappings, credential, lifecycle state and approved destinations.
- **HR delivery** — Connector-scoped event identity, matching result, associated plan, status history and callback outcomes.

## Success Criteria

### Measurable Outcomes

- **SC-001** — At least 90% of representative team leads create a valid plan on their first attempt in under three minutes without assistance.
- **SC-002** — At least 95% of due plans start within five minutes of scheduled cutoff in a healthy instance over a representative beta test batch.
- **SC-003** — In a cutoff acceptance run, 100% of eligible test links continue working for existing recipients, all tested revoked credentials lose access, and zero marked files or historical copies are visible through the handover.
- **SC-004** — In retry tests for every cutoff step and duplicate-delivery tests for every HR event type, each intended state change occurs once and the audit record identifies the outcome.
- **SC-005** — At least 90% of participating successors can locate the preview and a folder note without assistance, and every completed test plan has a report with reconciled totals.

## Assumptions

- The cutoff uses the instance time zone, including for multi-campus customers. Scheduled is the initial recorded future state and in handover is the active preparation state. Both permit immediate preview access. Failed plans remain open for recovery. Cancelled and completed plans are closed.
- The UI uses Successor. Group checklist templates and delivery to a leaver's personal email are outside Nextcloud 36 scope. For HR-created plans, connector status delivery serves the creator role and the successor receives the human report.
- Existing share and account authority limits apply. The incoming-share rule resolves the PRD's tension by retaining eligible same-group continuity and leaving other grants to the original sharer. Instance administrator access remains manually assigned.
- Personal marks limit future system access. Copies already downloaded by recipients are outside the system's control. Personal-size totals count nested content once. Wipe completion depends on registered devices receiving the request.
- Account deletion, rehire flows, approvals, transfer of groupware data and changes to the existing manual ownership-transfer interfaces are outside scope. Out-of-office delivery depends on the instance's supported absence and messaging services.
- Connector setup uses an authenticated sample workflow, signed production processing, approved callback destinations and sanitized polling diagnostics. This changes the PRD's unsigned setup processing, unrestricted callback destinations and response body disclosure to preserve account control and destination confidentiality.
- Connector processing can outlast the initial acknowledgement. An update needs an editable matching plan. Cancellation requires a matching employee and editable plan, and can omit successor and date. Log rejections without modifying a plan. Duplicate detection survives delivery-log rollover.
- Success criteria thresholds are initial beta acceptance targets. The proposed beta starts 21 January 2027 and feature freeze is 18 February 2027.
