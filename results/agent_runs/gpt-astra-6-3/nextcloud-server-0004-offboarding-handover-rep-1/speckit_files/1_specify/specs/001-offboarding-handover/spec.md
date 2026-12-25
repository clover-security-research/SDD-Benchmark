<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Offboarding and Handover

**Feature Branch**: Detached checkout, feature directory `001-offboarding-handover`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Offboarding and Handover PRD v0.7, 3 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Arrange a departure (Priority: P1)

Ana manages Sales-North. She wants Ben’s departure scheduled without an IT ticket and needs to correct the date if his contract changes.

**Why this priority**: Every handover depends on the right people and deadline.

**Independent Test**: Use Accounts with one managed employee and one employee outside Ana’s groups. Check both employees’ notifications and plan visibility.

**Acceptance Scenarios**:

1. **Given** Ana can disable Ben, **When** she chooses Start offboarding, selects Me and a future date and adds a message, **Then** Ben receives the details in-app and by email and Ana sees the live preview.
2. **Given** an open plan, **When** Ana creates another for Ben with a new successor, **Then** the same plan changes, the former preview closes and the new successor is notified.
3. **Given** an unrelated employee, **When** Ana attempts to manage their departure, **Then** access is denied without revealing their plan.
4. **Given** cancellation before cutoff, **When** the original deadline passes, **Then** Ben retains his account and files and all access granted through the preview has ended.

### User Story 2 - Prepare work and protect private folders (Priority: P1)

Ben wants to explain the pipeline to his successor and take his own records home.

**Why this priority**: The preview exposes work immediately and personal deletion is irreversible.

**Independent Test**: Prepare a plan with nested folders, notes, versions, deleted items and a colleague receiving a preview share. Compare the leaver’s download with each viewer’s access.

**Acceptance Scenarios**:

1. **Given** an active preview, **When** Ben changes a document and adds a folder note, **Then** the successor sees both, can inspect history and deleted work, and cannot edit, restore or delete anything.
2. **Given** a shared preview parent, **When** Ben marks a child Personal, **Then** the successor and colleague lose access to that subtree including history and notes, while Ben can download it in the ZIP.
3. **Given** a marked folder, **When** Ben removes its last applicable mark, **Then** it returns to the preview and leaves the ZIP and deletion totals.

### User Story 3 - Continue work after cutoff (Priority: P1)

The successor needs the team’s work and permissions on day one. Administrators need to know exactly where a failed handover stopped.

**Why this priority**: Continued account access, lost work and broken links are the main departure risks.

**Independent Test**: Run a due plan with a registered device, personal data, mixed shares and group roles. Compare access and report totals with the original inventory.

**Acceptance Scenarios**:

1. **Given** a newly submitted departure dated today, **When** saved, **Then** cutoff starts immediately, sign-in and sync cease at disablement and the preview closes.
2. **Given** a successful cutoff, **When** partners open existing links and the successor opens Files, **Then** links still work, the dated folder contains only transferable work and the report accounts for the excluded data and roles.
3. **Given** two incoming shares from a teammate and an outsider, **When** cutoff runs, **Then** the teammate’s share moves and the outsider’s remains unavailable to the successor until the outsider confirms re-sharing.
4. **Given** a failure during share transfer, **When** an authorized admin retries after correction, **Then** transfer resumes at that step without duplicating shares or repeating deletion and both attempts appear in the report.

### User Story 4 - Coordinate departures with HR (Priority: P2)

HR wants one termination record to drive scheduling, corrections and withdrawal, with delivery evidence available to support staff.

**Why this priority**: Automation removes re-entry for integrated organisations. Manual departures can proceed independently.

**Independent Test**: Configure a pilot connector and submit a creation, duplicate, date change and withdrawal. Compare plan history, delivery log and HR status.

**Acceptance Scenarios**:

1. **Given** Setup, **When** an unsigned pilot arrives, **Then** it follows the normal workflow. **When** a valid signed event arrives, **Then** the connector becomes Live and rejects subsequent unsigned events.
2. **Given** a processed event, **When** HR repeats its identifier, **Then** HR receives duplicate acknowledgement and no further plan change occurs.
3. **Given** ambiguous primary email matches, **When** HR submits a departure, **Then** the delivery shows unmatched and no account changes.
4. **Given** unavailable callback delivery, **When** HR polls during retries, **Then** it sees current progress and the last delivery result. A withdrawal before cutoff cancels the plan even during delivery failure.

### Edge Cases

- Concurrent submissions for one leaver must resolve to one open plan. Once execution starts, reject edits and cancellation, including delayed HR events.
- If the successor becomes disabled or disappears, still secure the leaver’s account. Stop before deletion or transfer and expose the failure for retry once eligibility returns.
- If a destination name exists, distinguish the new folder with a numeric suffix and preserve existing contents. Insufficient storage stops transfer with recoverable progress.
- A personal parent covers all descendants. Count and archive overlapping selections once. Renaming or moving a marked folder preserves its mark. Removing a parent mark preserves explicit child marks.
- Never promise recall of copies already downloaded before marking. Explain this limit and permanent deletion to the leaver before marking.
- If an immediate departure leaves no preparation time, skip the reminder and record the immediate cutoff. A previously scheduled future plan keeps its chosen hour when its date arrives.

## Requirements *(mandatory)*

### Functional Requirements

#### Scheduling and authority

- **FR-01** Enable Offboarding by default in Nextcloud 36. Instance admins can delegate the Offboarding section to groups, toggle team-lead creation (on by default), set the default cutoff (18:00 instance time) and edit the absence message.
- **FR-02** Check authority before each action. Instance and Offboarding admins manage all plans. Delegated user admins manage non-admin leavers. Team leads manage only accounts they can currently disable, subject to the creation setting. Only instance and Offboarding admins retry failed runs or manage connectors and delivery logs.
- **FR-03** Limit plan viewing to the leaver, current successor, creator, eligible managers and the leaver’s group admins. Viewing alone grants no file access or editing rights.
- **FR-04** From Accounts, offer all enabled local instance accounts except the leaver as successors, with the eligible initiator first as Me. Require a valid successor and last working day. Allow an optional message and cutoff override. Notify the successor immediately without requiring acceptance.
- **FR-05** Retain plan identity, original creator and manual or named HR source. Record scheduled on acceptance, in_handover immediately on save for future departures, executing at cutoff, then completed or failed. Cancellation ends the plan as cancelled. Only completed and cancelled plans release the one-open-plan limit. A second creation updates the editable plan.
- **FR-06** Allow successor, day and time changes or cancellation until execution begins. Creation or explicit rescheduling to today or earlier starts execution immediately. Otherwise start at the selected deadline. Close former preview access and its dependent shares on replacement or cancellation. Preserve the leaver’s original data on cancellation.
- **FR-07** Show date, time, successor, message, status and handover summary in My offboarding. Notify the leaver in-app and by email on creation. Record creation and changes in their Activity and naming and completion in the successor’s Activity.

#### Preparation

- **FR-08** During handover show only the successor a live Files root folder named “Handover from <leaver name>” across web, desktop, mobile and WebDAV. Include owned work, Deleted files and older versions. Exclude incoming shares pending disposition and all personal material.
- **FR-09** Permit reading and sharing work with colleagues. Forbid modifications, deletion and restoration through preview access, including downstream shares. Carry eligible colleague shares over at transfer. Display leaver-authored folder notes in the matching Files sidebar.
- **FR-10** Until execution only the leaver can write folder notes, mark or unmark any owned folder at any depth and download all personal folders together as one ZIP preserving hierarchy. Remind them three days before cutoff.
- **FR-11** Immediately exclude marked trees from preview, related shares and transfer, including names, notes, deleted items and versions. Show other plan viewers only personal folder count and total size. Apply the same privacy limit to reports, logs and HR messages.

#### Ordered cutoff and recovery

- **FR-12** Close the preview at execution. Perform FR-13 through FR-20 in order without requiring the creator or leaver online. Record each attempt and outcome. On failure stop, show failed status, step and reason, and allow authorized retry from the failed step without duplicating completed effects.
- **FR-13** Disable the account, revoke sessions, app passwords and remembered logins, and request remote wipe for registered devices.
- **FR-14** Permanently erase personal trees, including retained versions and deleted copies, without sending anything to Deleted files.
- **FR-15** Move all remaining owned Files into the successor’s “Handover from <leaver> (<YYYY-MM-DD>)” using the last working day. Preserve folder structure.
- **FR-16** Recreate outgoing user, group, mail, federated and public shares under the successor with existing recipients, links and access restrictions intact for transferred work.
- **FR-17** Move incoming shares from sharers who share a group with the leaver. For every other incoming share, notify its sharer with a one-click Re-share with successor action. Grant no access through that share without their choice.
- **FR-18** Add the successor to every leaver group and group-admin assignment except the admin group. Preserve existing assignments and the disabled leaver’s memberships. Flag instance admin membership for manual handling.
- **FR-19** Start an indefinite out-of-office reply effective from cutoff naming the successor. Default to “<name> has left <organisation>. Please contact <successor>.”
- **FR-20** Deliver a report to creator and successor in-app and by email with a downloadable PDF. Include plan history, actors, step results and retries, file count and size, outgoing shares recreated, incoming dispositions, groups and group-admin assignments transferred, admin exceptions and personal deletion count and size.

#### HR delivery and administration

- **FR-21** In Administration settings → Offboarding → HR connectors, support name, product presets, field mapping and default callback destination. Generate a secret shown once. List state, submission address and Send test event. Allow pause, resume, deletion and secret rotation. Pausing blocks exchanges until resumed. Deletion stops exchanges. Rotation preserves Live status and invalidates the old secret.
- **FR-22** Accept leaver.created, leaver.updated and leaver.cancelled with a connector-specific event ID, employee primary email and optional transaction callback. Require successor email and working day for creation. Match supplied primary emails across the instance uniquely or record unmatched without changing a plan. Apply manual rules including immediate cutoff. Label HR plans “From HR (<connector name>)”.
- **FR-23** Acknowledge accepted matched events with plan ID and acknowledge processed duplicates without repeated effects. Track received, processed, unmatched and duplicate deliveries. Retain the latest 500 deliveries per connector for admin inspection with payload, signature result, status and last callback outcome.
- **FR-24** Require timestamps within five minutes for submission and polling. Setup permits unsigned requests and processes pilot events with full effects. The first valid signed event switches to Live. In Live reject missing or invalid signatures as unauthorized. Apply the same state rules to polling and restrict results to that connector’s events.
- **FR-25** For every connector-created plan status change send event ID, plan ID, status, step and message to the event destination or otherwise the connector default. Support on-premises destinations and tenant redirects. Retry failed deliveries after 1, 5, 15 and 60 minutes, then hourly through 24 hours. Delivery failures do not block cutoff.
- **FR-26** Allow HR to poll by event ID for the same status plus last attempt time, response status and first 2 KB of response when available. Support polling without a callback destination.
- **FR-27** Audit plan creation, changes, cancellation, cutoff start and every step success or failure with actor or connector and time. Audit connector creation, pause, deletion, rotation and state changes. Let operators list plans and connectors and retry a failed plan by ID from the command line.
- **FR-28** Notify subscribing apps of plan creation, update, cancellation, cutoff start and completion with plan, leaver and successor identifiers. For opted-in instances measure monthly plan volume, HR proportion, median lead time in days, failure rate by step and proportion of successors opening previews.

### Key Entities

- **Plan** — one departure linking leaver, successor, creator, source, deadline, status and ordered attempt history.
- **Personal selection and note** — separate plan-specific folder records controlling exclusion and successor guidance.
- **Preview and share** — temporary access to live work and recipient rights whose continuation depends on ownership and sharing decisions.
- **Handover report** — recipient-visible account of changes, outcomes and exceptions for one plan.
- **HR connector** — configured HR source with mapping, secret, lifecycle state and delivery preferences.
- **HR delivery** — event identity within a connector, submitted details, matching outcome, associated plan when matched and callback history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 eligible team leads schedule a departure unaided within three minutes in a usability trial.
- **SC-02** In scheduled acceptance runs, disablement occurs within five minutes of the deadline. Same-day and overdue submissions begin cutoff without waiting for the default hour.
- **SC-03** Across the acceptance inventory, 100% of transferable files, working links and eligible roles remain usable after completion. Zero excluded personal items or new instance admin memberships reach successors.
- **SC-04** In every tested failure and retry, report totals reconcile with the inventory and no completed action is duplicated.
- **SC-05** Across 100 repeated HR deliveries, no duplicate plan or repeated cutoff occurs. Every ambiguous match is visible to connector administrators.
- **SC-06** At least 9 of 10 leavers in a trial can identify what will be deleted and retrieve their personal archive without assistance.

## Assumptions

- Use instance time throughout and display its zone. Use “Successor” consistently. Defer group checklist templates beyond Nextcloud 36. Send no report to a personal email address.
- Exclude account deletion, rehiring, multi-step approvals, groupware migration and changes to existing manual ownership transfers. Depend on existing account controls, ownership transfer, sharing, device registration, absence replies, notifications, email and audit facilities.
- The specific incoming-share rules override the broader goal of sharer choice. Determine common membership before role changes. Personal exclusion overrides share continuity. Already downloaded copies remain outside Nextcloud’s control.
- For plans created inside the reminder window, remind immediately if preparation remains possible. Disabling team-lead creation leaves existing management rights unchanged.
- HR updates retain omitted values and cancellation needs only employee identification and event metadata. Missing editable plans yield a logged rejection. Unmatched deliveries receive acceptance without a plan ID. Use the most recent accepted HR event for subsequent callbacks. For connector creators, deliver the human report to the connector’s creating administrator.
- Setup’s unsigned live effects, immediate preview before personal marking, automatic delegation of non-admin roles and event-selected internal callbacks are explicit PRD choices requiring maintainer review before implementation. Timing and usability targets are proposed acceptance thresholds.
