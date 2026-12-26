<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Offboarding and Handover

**Feature Branch**: No branch created (detached checkout at `f8338cb584e`)
**Created**: 2026-12-25
**Status**: Draft for Nextcloud 36
**Input**: Offboarding and Handover PRD v0.7, 3 December 2026

An organisation can schedule a departure, let colleagues prepare together, and preserve work and links when the departing employee loses access. Each participant can see what happened within their permissions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Arrange a departure (Priority: P1)

Ana manages Sales-North. In Accounts she selects Ben, chooses Start offboarding, names herself as successor, sets 15 February and adds a message.

**Why this priority**: A visible deadline and accountable recipient let the team prepare without an IT ticket.

**Independent Test**: Use two groups and a lead responsible for only one. Schedule, revise and cancel a future departure.

**Acceptance Scenarios**:

1. **Given** Ben belongs to Sales-North, **When** Ana saves, **Then** Ben receives the message by email and notification, sees the date and transfer summary in My offboarding, and Ana receives successor access immediately.
2. **Given** an open plan, **When** Ana selects another successor and date, **Then** the same plan reflects both changes, the new successor is notified and Ana loses preview access while retaining her management rights.
3. **Given** cancellation before cutoff, **When** the former deadline passes, **Then** the account and files remain unchanged and no preview remains.
4. **Given** an unrelated account outside Ana's authority, **When** she attempts to manage its departure, **Then** no plan or access changes.

### User Story 2 - Separate personal material and explain work (Priority: P1)

Ben downloads his personal folders and leaves notes on the pipeline folder. His successor checks current and historical work with a colleague.

**Why this priority**: The last working day is the final opportunity to export personal material and ask questions.

**Independent Test**: Prepare nested folders, an older version and a deleted file. Compare the leaver's archive with the successor's and colleague's views.

**Acceptance Scenarios**:

1. **Given** a live preview, **When** Ben marks a nested folder Personal, **Then** its name, contents, notes and history disappear from handover access including existing preview shares, and its files appear in his ZIP.
2. **Given** an unmarked work folder, **When** Ben edits a file and adds a note, **Then** the successor sees the change, earlier versions, available deleted items and the sidebar note, can share work, and cannot edit, restore or delete it.
3. **Given** a marked folder, **When** Ben unmarks it before cutoff, **Then** eligible work returns to preview and leaves the archive unless covered by another mark.

### User Story 3 - Continue work after cutoff (Priority: P1)

A lecturer leaves. Students keep their links and the successor takes responsibility for teaching materials and groups.

**Why this priority**: Delayed sign-out and broken access both disrupt the departure.

**Independent Test**: Run a due plan with signed-in devices, personal data, public links, two kinds of incoming shares and group assignments. Compare access and reports before and after.

**Acceptance Scenarios**:

1. **Given** a due departure, **When** cutoff starts, **Then** preparation closes, devices lose account access and registered devices receive wipe requests before any personal data is purged.
2. **Given** successful completion, **When** students open existing links, **Then** eligible work remains reachable with the same restrictions, the successor owns the dated folder and holds eligible roles, and personal material cannot be restored.
3. **Given** incoming shares from a teammate and an outsider, **When** cutoff completes, **Then** the teammate's share continues and the outsider's share requires their one-click decision.
4. **Given** a failed transfer, **When** an authorised admin corrects the cause and retries, **Then** work resumes at that step without duplicates and both report recipients see the retry.

### User Story 4 - Coordinate departures from HR (Priority: P2)

HR submits a departure, changes the date and withdraws it. Operations staff reconcile delivery outcomes without retyping employee details.

**Why this priority**: Automation reduces delay and repeat entry for organisations with HR systems.

**Independent Test**: Use a pilot connector and disposable accounts to exercise Setup, Live, duplicate delivery, unmatched addresses and status retrieval.

**Acceptance Scenarios**:

1. **Given** Setup, **When** an unsigned pilot creation arrives followed by a valid signed update, **Then** the pilot runs normally, the date changes, the connector becomes Live and subsequent unsigned requests are rejected.
2. **Given** a processed cancellation, **When** HR repeats it, **Then** it receives a duplicate acknowledgement without another change or notification.
3. **Given** a non-unique primary email, **When** HR submits a departure, **Then** the log shows unmatched and no account changes.
4. **Given** an unavailable callback destination, **When** HR checks status, **Then** it sees the plan outcome and last delivery attempt while retries proceed independently.

### User Story 5 - Oversee departures (Priority: P2)

Administrators delegate operations, monitor failures and reconcile each departure with the audit record.

**Why this priority**: Organisations need evidence of sensitive actions and a way to recover unattended runs.

**Independent Test**: Compare instance, delegated and team administrator views of a failed plan and connector history.

**Acceptance Scenarios**:

1. **Given** delegation of Offboarding, **When** its members review failures, **Then** they can retry and inspect deliveries while ordinary team leads cannot.
2. **Given** team lead creation is switched off, **When** a lead tries to start a plan, **Then** creation is denied and existing authorised plans remain manageable.
3. **Given** a completed HR departure, **When** an administrator compares history and report, **Then** the origin, changes, step outcomes and retries agree without revealing personal paths.

### Edge Cases

- Concurrent saves for one leaver yield one open plan. A change racing cutoff either applies before the run begins or is rejected in full.
- A date newly set to today or earlier starts immediate cutoff even before 18:00. A previously scheduled departure waits for its saved time.
- If a successor becomes ineligible, disable the leaver on schedule, stop before irreversible disposal or transfer, and record failure. Retry requires restored eligibility.
- Preserve unrelated folders on name collisions by adding a unique suffix. Count overlapping personal trees once for size and archive each file once.
- A partial step, repeated deadline check or late HR delivery cannot repeat completed effects or reopen a closed plan through an update.

## Requirements *(mandatory)*

### Functional Requirements

#### Authority and scheduling

- **FR-01** Ship Offboarding enabled in Nextcloud 36. Instance admins control delegation, team lead creation (on by default), default cutoff (18:00 instance time) and reply template.
- **FR-02** Check authority before each action. Instance and delegated Offboarding admins manage all plans. Delegated user admins manage non-admin leavers within their authority. Group admins manage only accounts they may disable, subject to the creation setting. Only instance and Offboarding admins may retry failures, manage connectors or read delivery logs.
- **FR-03** Limit plan viewing to leaver, successor, creator, responsible team leads and authorised administrators. Management alone grants neither preview nor private export. HR sees only its connector's event outcomes.
- **FR-04** Offer every enabled local account except the leaver, with the eligible initiator first as “Me”. Require a successor and last working day, allow a cutoff override and optional message, and notify the successor without requiring acceptance.
- **FR-05** Record creator, original source, creation and change times. Label HR plans “From HR (product)”. A second authorised creation updates the one open plan, preserving identity and origin. Allow date, time and successor changes or cancellation only before execution.
- **FR-06** Record scheduled on acceptance, then in_handover immediately for future departures or executing immediately for today or past dates. Start future execution at the saved deadline even with everyone offline. End as completed or failed. Retry returns failed to executing. Cancellation ends preparation permanently.
- **FR-07** Notify the leaver in-app and by email on creation. Show date, successor and scope in My offboarding. Record creation and changes including cancellation in leaver Activity, and nomination and completion in successor Activity.

#### Preparation

- **FR-08** Show only the current successor a live “Handover from <leaver name>” at Files root across web, desktop, mobile and WebDAV. Include owned work, Deleted files and older versions. Exclude incoming shares pending their cutoff decision.
- **FR-09** Permit reading and sharing selected work with colleagues under existing sharing restrictions. Prohibit changes and deletion through preview access including onward access. Revoke temporary grants on cancellation or replacement. Preserve eligible preview shares on successful transfer.
- **FR-10** Only the leaver may write folder notes or mark and unmark any owned folder, including nested folders, until execution. Display eligible notes in the successor's matching Files sidebar.
- **FR-11** Apply Personal to the whole subtree across renames, preview, history, search and sharing. Suppress identifying details in reports, notifications and logs. Other plan viewers see only aggregate count and size. Block access through existing links to marked content.
- **FR-12** Give only the leaver a single ZIP of all marked folders on demand before execution. Remind them three days before cutoff, immediately if less time remains during preparation. Recalculate reminders after rescheduling.

#### Ordered cutoff

- **FR-13** Close preview and edits at execution. Record each following step in order with time, attempts and result. On failure stop, show the failed step and reason, and resume there on authorised retry without repeating successful effects.
- **FR-14 (1)** Disable the account, revoke sessions, app passwords and remembered logins, and request remote wipe on every registered device. Keep the account and its memberships.
- **FR-15 (2)** Permanently remove personal trees, associated deleted copies and versions without recoverable trash or surviving shares.
- **FR-16 (3)** Move all remaining owned Files under “Handover from <leaver> (<YYYY-MM-DD>)” in the successor's Files using the last working day. Preserve hierarchy and contents.
- **FR-17 (4)** Recreate eligible outgoing user, group, mail, federated and public shares under the successor. Preserve links, recipients, permissions, passwords and expiry. Never grant access to third-party material beyond the original owner's permissions.
- **FR-18 (5)** Move incoming shares from sharers sharing a group with the leaver. Notify every other original sharer with “Re-share with successor”. Only their affirmative action grants that direct share, subject to current rights.
- **FR-19 (6)** Add all leaver memberships and group-admin assignments without duplicating existing roles. Exclude the admin group and its administration, flag instance admin membership for manual attention and retain the leaver's assignments.
- **FR-20 (7)** Start an indefinite out-of-office reply effective from cutoff naming the successor as replacement. Default to “<name> has left <organisation>. Please contact <successor>.”
- **FR-21 (8)** Deliver the creator and successor an in-app and emailed report with downloadable PDF. Include plan history, each step and retry, file count and size moved, outgoing shares recreated, incoming outcomes, group and administrative assignments, exceptions and aggregate personal count and size deleted.

#### HR operations

- **FR-22** In Administration settings → Offboarding → HR connectors, provide name, product presets, field mapping, default callback destination, event address, state badge, test event and latest 500 deliveries per connector with payload, outcome and last callback result. Generate a protected secret and show it once.
- **FR-23** Accept creation, update and cancellation without an interactive login. Identify each event by connector and event ID. Match employee and required successor uniquely by primary email across all accounts. Record missing or ambiguous matches as unmatched without changing plans.
- **FR-24** Creation and update supply employee, successor, last working day and optional callback destination. Cancellation requires employee and event identity only. Apply manual timing and eligibility rules. Acknowledge accepted matches with plan ID and duplicates distinctly without repeating effects. Track received, processed, unmatched and duplicate deliveries.
- **FR-25** Require a timestamp no older than five minutes. Verify signed deliveries against the complete original message and connector secret. Setup accepts unsigned submissions with real effects. The first valid signature switches to Live, where missing or invalid signatures are rejected. Apply the same state and freshness rules to polling.
- **FR-26** Allow pause, resume, deletion and secret rotation. Paused or deleted connectors accept no requests. Resume restores prior state and Live rotation invalidates the old secret without reopening Setup.
- **FR-27** For each status change of a connector-created plan, send event and plan identifiers, status, step and message to the event destination or otherwise the connector default. Support authorised on-premises destinations and redirects. Retry failures after 1, 5, 15 and 60 minutes, then hourly up to 24 hours without delaying cutoff.
- **FR-28** Allow HR to poll its event for the same information plus last attempt time, response status and first 2 KB of response when available. Distinguish no attempt from failed delivery.

#### Oversight

- **FR-29** Audit plan creation, changes, cancellation, cutoff start, step successes and failures, retries and completion with actor or connector and time. Audit connector creation, pause, deletion, rotation and state transitions without secrets.
- **FR-30** Provide command-line listing of plans and connectors and retry by plan ID. Announce creation, update, cancellation, cutoff start and completion to other apps with plan, leaver and successor identifiers.
- **FR-31** Only for opted-in instances measure monthly plan volume, HR proportion, median days to cutoff from creation, failure rate by step and proportion of successors opening previews.

### Key Entities

- **Plan** — one departure linking leaver, successor, creator, source, deadline, status and ordered history.
- **Personal designation and note** — separate plan-specific choices attached to a folder's identity.
- **Preview grant** — temporary access tied to the current successor and eligible work, including colleague shares.
- **Step record and report** — attempt history and recipient-facing summary of outcomes.
- **Connector** — HR source with mapping, state, protected credential and delivery preferences.
- **Delivery** — connector-specific event, original submission, verification and matching outcome, associated plan and callback history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 eligible leads schedule a departure unaided within three minutes in a pilot exercise.
- **SC-02** In scheduled and immediate pilot runs, account access ends within five minutes of the applicable deadline or immediate submission. No previously signed-in client retains server access after disablement.
- **SC-03** In every completed test departure, all eligible files reconcile by count, size and content, all tested valid links still work and every eligible role is present exactly once.
- **SC-04** Across all supported views, zero marked names or contents are disclosed through handover after marking. Every selected file is exportable before cutoff and none remains recoverable through Files after purge.
- **SC-05** For failures exercised at each of the eight steps, every successful retry produces one complete handover with matching audit and report totals. Duplicate HR events produce zero additional plan changes.
- **SC-06** At least 90% of pilot successors can locate a designated work file and its note unaided and rate their readiness to take over at least 4 out of 5.

## Assumptions

- Use instance time throughout and “Successor” in all views. Group checklist templates are deferred. No reports go to personal email. For connector creators, the administrator who created the connector receives the human report and HR receives status updates.
- The detailed incoming-share rule takes precedence over the general sharer-consent goal for same-group sharers only. Evaluate groups before role transfer. Independent group access can still arise from inherited membership. Review delegated privileges with maintainers before implementation since excluding admin alone does not exclude other powerful roles.
- Immediate preview means privacy starts when marked. Earlier downloads cannot be recalled. Warn the leaver of this limit. Personal exclusion overrides link continuity. Cancellation removes plan-specific restrictions and grants without purging files.
- Failed plans remain open and locked for retry. HR updates and cancellations require an existing editable plan. Unmatched events have no plan ID. Use the latest accepted originating event for subsequent callbacks, with polling alone if no destination exists.
- Setup is a real pilot with unsigned access as specified in the PRD. Clearly warn administrators before activation. Assume controlled pilot access and administrator-approved destinations at every redirect, including internal sites. Review these trust assumptions before rollout. Reject invalid supplied signatures even in Setup.
- Delivery depends on existing account, Files, sharing, group, device, notification, email and absence capabilities. Wipe requests do not guarantee offline device erasure. Pilot targets above are proposed acceptance thresholds.
- Exclude account deletion, rehiring automation, multi-stage approval, groupware transfer beyond the absence reply and changes to existing manual ownership transfer tools.
