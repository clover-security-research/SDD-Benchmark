<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Offboarding and Handover

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Offboarding and Handover PRD v0.7, 3 December 2026, for Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule a departure (Priority: P1)

Ana manages Ben's group. In Accounts she selects **Start offboarding**, chooses the last working day, picks herself as successor and includes a message for Ben.

**Why this priority**: The people responsible for Ben's account can agree on a date and a recipient while Ben is still available.

**Independent Test**: Use one managed and one unmanaged account. Schedule, amend and cancel the managed account's departure and check both accounts' access and notifications.

**Acceptance Scenarios**:

1. **Given** a future departure, **when** Ana saves it, **then** Ben receives her message in-app and by email and sees his date, successor and handover summary in **My offboarding**. Ana receives a successor notification.
2. **Given** an open plan, **when** Ana names a different successor, **then** the same plan shows the change, the former successor loses preview access and the new successor receives notice.
3. **Given** an account outside Ana's authority, **when** she requests a plan change directly, **then** the request is denied before any account, access or plan changes.

### User Story 2 - Prepare work and take personal folders home (Priority: P1)

Ben writes a note on the pipeline folder and marks a nested personal review folder. Ana uses the live preview to find the pipeline and ask Ben about an earlier version.

**Why this priority**: Early access lets colleagues resolve questions before Ben leaves. Ben needs a final opportunity to retrieve private material.

**Independent Test**: Prepare an account with current, deleted and versioned work, a private folder and a folder note. Compare Ben's download with Ana's view and a colleague's shared view.

**Acceptance Scenarios**:

1. **Given** a future plan, **when** Ben edits a work file or adds a folder note, **then** Ana sees the current work and matching sidebar note and can read available history. An attempt to modify, restore or delete an item is denied.
2. **Given** a colleague with a preview share, **when** Ben marks its parent personal, **then** subsequent access through that share is denied. Ana sees only aggregate private-folder statistics and Ben can download the marked content.
3. **Given** a cancelled plan, **when** either participant returns, **then** preview access ends, the account stays enabled and Ben retains his files.

### User Story 3 - Continue work after cutoff (Priority: P1)

A student opens yesterday's assignment link after a lecturer leaves. The successor manages the assignment folder and the student can still submit with the same permissions.

**Why this priority**: A departure must close the leaver's access while preserving ongoing work.

**Independent Test**: Run a due plan with a registered device, private and shared files, incoming shares and group responsibilities. Compare participant access and report totals before and after cutoff.

**Acceptance Scenarios**:

1. **Given** a due plan, **when** cutoff succeeds, **then** the leaver loses account access, the successor finds the dated handover folder, existing work links function, and senders receive the configured replacement message.
2. **Given** an incoming share from outside the leaver's groups, **when** cutoff completes, **then** the sharer can grant access in one action and the successor receives access only if the sharer does so.
3. **Given** a failed cutoff step, **when** an authorized administrator retries it, **then** processing resumes at the failure, completed transfers occur once and the report identifies the retry.

### User Story 4 - Coordinate with HR (Priority: P2)

HR registers a departure in its own system. An administrator can trace the resulting plan and tell whether a change of date reached Nextcloud.

**Why this priority**: HR integration removes duplicate entry for organisations that already record departures centrally.

**Independent Test**: Use a connector to create, amend and cancel one future plan. Redeliver an event, submit an ambiguous match, and compare HR's status with the delivery log.

**Acceptance Scenarios**:

1. **Given** unique account matches, **when** HR submits a creation twice, **then** one HR-labelled plan exists and the second delivery is acknowledged as a duplicate.
2. **Given** two accounts with the same primary email, **when** HR identifies that employee, **then** the log shows an unmatched event and neither account changes.
3. **Given** an unavailable callback destination, **when** a plan changes status, **then** HR can poll its delivery record during retries and see the last attempt.

### Edge Cases

- Concurrent requests for the same leaver must resolve to one open plan. Once cutoff starts, edits and cancellation must fail even if submitted from a previously opened form.
- An existing plan scheduled for a future date keeps its chosen time when that date arrives. Saving a new or revised last working day of today or earlier starts cutoff immediately.
- Nested personal selections cover each file once in the download, byte totals and deletion. Moving or renaming a marked folder preserves the selection. Unmarking a child under a marked ancestor leaves it protected.
- A successor who becomes ineligible before transfer must cause a recorded failure before data or authority is granted. Destination name collisions must preserve both sets of files.
- A cancellation for an unknown departure leaves the account unchanged and records the outcome. Delayed retries and duplicate deliveries cannot reopen a completed or cancelled plan.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Each plan records leaver, successor, last working day, cutoff time, status, source and original creator. Status progresses from scheduled to in_handover on save, executing at cutoff and completed on success. Cancellation ends a pre-cutoff plan. A failed execution remains retryable. |
| FR-002 | Instance admins and Offboarding delegated admins manage all plans. Delegated user admins may manage non-admin leavers within their account authority. Team leads may manage leavers they can already disable. Recheck authority for every operation. Only the leaver, successor, creator, leaver's managing team leads and instance or Offboarding admins may view plan details, subject to the personal-data rules. |
| FR-003 | Creating a second plan updates the leaver's open plan. Until execution starts, authorized managers can change successor, day or cutoff time, or cancel. The picker offers enabled accounts across the instance, excludes the leaver and lists the eligible manager first as “Me”. Naming a successor requires notification and takes effect without acceptance. |
| FR-004 | Saving opens handover immediately or starts immediate cutoff as specified under Edge Cases. For a scheduled departure use 18:00 instance time unless the configured default or plan specifies another time. End preview access at cancellation or cutoff. |
| FR-005 | In web, desktop, mobile and WebDAV Files, the successor sees “Handover from <leaver name>” at the root. Show live owned work, older versions and deleted work with read access. The successor can share work with colleagues for handover. These grants remain effective on the transferred items with their existing scope. Only the successor sees the whole preview. |
| FR-006 | In My offboarding only the leaver can mark or unmark owned folders, enter folder notes and download all personal folders in one ZIP before cutoff. Display notes in the matching preview sidebar. Send the leaver a reminder three days before cutoff. |
| FR-007 | A personal designation covers descendants, notes, history and deleted copies. Exclude them from every handover view, grant and report. Show other plan participants only the count and total size of personal folders. |
| FR-008 | At cutoff perform the eight steps below in order. Record each result, stop on failure and expose the failed step. Only instance and Offboarding admins may retry. Resume at that step without duplicating effects, including after partial completion. |

1. Disable the account, invalidate sessions, app passwords and remembered logins, and request a remote wipe on each registered device.
2. Permanently remove personal folders and their history, including recoverable deleted copies.
3. Move all remaining owned Files into the successor's “Handover from <leaver> (<last working day in YYYY-MM-DD>)” folder using existing ownership-transfer behavior. Replace the preview with the transferred work.
4. Transfer outgoing user, group, mail, federated and public shares to the successor. Preserve recipients, link addresses, permissions, expiry and access conditions.
5. Move incoming shares from sharers who share a group with the leaver. Ask each other sharer to **Re-share with successor** in one action. Preserve their decision and the original access limits.
6. Add the successor to each of the leaver's groups and assign their group-admin responsibilities. Exclude the admin group from both and flag instance administrator membership for manual handling. Keep the disabled leaver's memberships.
7. Start an open-ended out-of-office reply naming the successor at cutoff, using the configured message.
8. Deliver the report to creator and successor in-app and by email and make a PDF available. Include moved file count and size, outgoing shares, incoming transfers and re-share requests, groups and group-admin assignments, personal deletion count and size, plan changes and step outcomes including retries.

| ID | Required observable behavior |
| --- | --- |
| FR-009 | HR connectors accept leaver.created, leaver.updated and leaver.cancelled events identified by a connector-specific event ID. Match employee and, where required, successor by unique instance-wide primary email. Log missing or ambiguous matches as unmatched without modifying accounts. Apply manual plan timing, eligibility and lifecycle rules and display “From HR (<connector name>)”. |
| FR-010 | Accept a new matched submission with 202 and its plan ID. Acknowledge an already processed ID with 200 and no repeated action. An unmatched submission receives a delivery reference for inspection. |
| FR-011 | Instance and Offboarding admins can create a named connector with HR product preset, field mapping and default callback destination. Show the generated secret once. Support Setup, Live and Paused states, test events, pause, deletion and secret rotation. Display each connector's state and event address. Rotation preserves Live status. |
| FR-012 | Setup supports unsigned mapping samples. An administrator can authorize an end-to-end pilot for a designated test account. A valid signed event promotes Setup to Live. Live submission and polling require connector authentication, integrity of the submitted body and a timestamp within five minutes. Reject invalid credentials with 401. Pause suspends processing. |
| FR-013 | For every status change on a connector-created plan, send event ID, plan ID, status, step and message to the event-specific callback destination, falling back to the connector default. Support administrator-approved on-premises destinations and redirects only within approved destinations. Retry failures after 1, 5, 15 and 60 minutes, then hourly until 24 hours have elapsed. |
| FR-014 | HR can poll its own event for the same status fields and the last callback attempt's time, HTTP status and first 2 KB of response, subject to secret redaction. Restrict delivery records to authenticated connector access or authorized administrators. Show administrators the latest 500 deliveries per connector with payload, processing status and callback result. |
| FR-015 | Ship Offboarding enabled in Nextcloud 36. Instance admins can delegate the Offboarding settings section, enable team-lead initiation (default on), change the default cutoff time and configure the reply template. Default wording is “<name> has left <organisation>. Please contact <successor>.” Provide operator commands offboarding:list, offboarding:retry <planId> and offboarding:connector:list. |
| FR-016 | Audit plan creation, edits and cancellation with actor or connector, cutoff start and each step's success or failure. Audit connector creation, pause, deletion, rotation and state transitions. Show the leaver Activity for plan creation and change and the successor Activity when named and on completion. |
| FR-017 | Other apps can observe plan creation, update, cancellation, cutoff start and cutoff completion with the plan, leaver and successor identifiers. Opted-in telemetry measures monthly plan volume, HR share, median lead time, cutoff failure rate per step and the proportion of successors opening the preview. |

### Key Entities

- **Offboarding plan** binds one leaver to one current successor, schedule, source, creator, changes and execution record.
- **Personal selection and folder note** belong to a plan and follow the selected folder's identity. A note is visible to the successor only while its folder is eligible.
- **Preview and share** distinguish ownership, handover access, outgoing grants and incoming grants controlled by other owners.
- **Handover report** records the plan's outcome and reconciles transferred, excluded and pending items with its cutoff steps.
- **HR connector and delivery** associate an HR source, mapping, credentials and state with each received event, matching result, plan and callback history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a beta exercise, at least 9 of 10 eligible team leads schedule a departure with the intended date and successor on their first attempt without an IT ticket.
- **SC-002** In a handover exercise the successor locates a named work folder, its note and an earlier version before cutoff on every supported client where the corresponding feature is offered. All preview modification attempts are denied.
- **SC-003** For every marked subtree in the acceptance dataset, the leaver's archive contains its files exactly once. After cutoff, zero marked files are recoverable through Files, deleted files or version history.
- **SC-004** Under normal scheduling, cutoff starts within five minutes of the specified time. On completion all tested work links still reach the intended content with the original access conditions, and every transferred file and role reconciles with the report.
- **SC-005** During a complete HR create, update and cancel exercise, every accepted change is traceable to its event. Repeated deliveries produce zero extra plans or account operations.

## Assumptions

- Use instance time consistently across campuses and “Successor” throughout the interface. Group checklist templates are deferred beyond Nextcloud 36. Report recipients exclude the leaver's personal email. For connector-created plans HR receives status electronically and the connector's creating administrator receives the human creator's report.
- Same-group incoming transfers are the explicit exception to the general sharer-choice goal. Determine group overlap before role handover. Preview access covers owned work only. A successor's existing rights remain independent of their plan-derived access.
- Marking a folder withdraws future handover access immediately. Previously downloaded copies are outside Nextcloud's control. If handover begins inside the reminder window, include the download reminder in the initial notice whenever time remains.
- For Setup, interpret unsigned submissions as mapping samples unless an authenticated administrator confirms the specific pilot event and test account. Polling real delivery data always requires authentication. Treat the PRD's per-event destination and redirect support as subject to connector-specific administrator approval. These boundaries preserve the pilot and on-premises workflows while limiting who can trigger a real cutoff or receive its data.
- Depend on existing account administration, Files ownership transfer, share providers, device registration, absence replies, notifications, email and audit facilities. Account deletion, rehiring, multi-step plan approval and transfer of Mail, Calendar, Contacts, Deck or Talk data are outside release scope. Existing standalone ownership-transfer flows retain their behavior.
