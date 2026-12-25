<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Offboarding and Handover

**Feature Branch**: Detached checkout, feature directory `001-offboarding-handover`  
**Created**: 2026-12-24  
**Status**: Draft for Nextcloud 36  
**Input**: Offboarding and Handover PRD v0.7, 3 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule a departure (Priority: P1)

Ana manages Ben's account. From Accounts she selects his last working day, names a successor and tells Ben what to prepare.

**Why this priority**: The person accountable for the departure can arrange it while Ben is available.

**Independent Test**: Use two team leads with different administrative scopes and inspect the plan and notifications.

**Acceptance Scenarios**:

1. **Given** Ben is in Ana's scope, **when** she saves a future plan naming herself, **then** Ben receives her message by notification and email and sees the date, successor and transfer summary in My offboarding.
2. **Given** an open plan, **when** Ana changes the successor, **then** the plan keeps its identity, the former successor loses preview access and the new successor receives notice without having to accept.
3. **Given** a lead outside Ben's scope, **when** they request the plan or try to change it, **then** access is denied and Ben's plan is unaffected.

### User Story 2 - Prepare the handover privately (Priority: P1)

Ben sets aside personal folders and leaves notes where Ana will need them. Ana uses her usual Files client to review work while she can still ask Ben questions.

**Why this priority**: Early review and private export are only possible while Ben still has access.

**Independent Test**: Prepare work and personal folders, old versions and deleted items. Compare Ben's ZIP, Ana's preview and a colleague's shared view.

**Acceptance Scenarios**:

1. **Given** Ana has opened a work folder, **when** Ben updates a file and adds a folder note, **then** the current file is readable and the note appears in the matching Files sidebar. Ana cannot edit, restore or delete the file.
2. **Given** Ana shared a parent folder during preview, **when** Ben marks a child personal, **then** its name, contents, history and notes disappear from both views and Ben can export it.
3. **Given** a cancelled plan, **when** a participant follows a preview link, **then** access granted through the plan has ended and Ben retains his files and account.

### User Story 3 - Continue work after cutoff (Priority: P1)

Ben's access ends and Ana receives work, links and team responsibilities. The report lets the administrator reconcile the result.

**Why this priority**: A departure must protect the account while preserving colleagues' and partners' access.

**Independent Test**: Run a due plan with known files, shares, roles and a registered device. Compare account access, recipient access and the final report against that inventory.

**Acceptance Scenarios**:

1. **Given** a due plan, **when** cutoff completes, **then** Ben's clients lose server access, Ana sees the dated handover folder, an existing public link still works with its original restrictions, and senders receive the absence message.
2. **Given** an incoming share requiring the owner's decision, **when** its owner receives the notification, **then** Ana gains access only after the owner chooses Re-share with successor.
3. **Given** a transfer that stopped partway, **when** an authorised admin retries, **then** the run resumes at the failed step, the successor receives each item once and the report identifies the retry.

### User Story 4 - Drive departures from HR (Priority: P2)

An HR administrator maps an event, activates the connector and follows a departure from scheduling to completion from the HR system.

**Why this priority**: Automation removes duplicate entry for organisations that already record departures in HR.

**Independent Test**: Submit a sample, a verified departure, a duplicate, a date change and a cancellation. Compare the plan, delivery log, callback and polling results.

**Acceptance Scenarios**:

1. **Given** a connector in Setup, **when** an unsigned sample arrives, **then** an administrator can inspect field matching without changing an account or plan. A valid signed event activates Live processing.
2. **Given** a verified event with an ambiguous address, **when** matching finishes, **then** HR can identify the unmatched delivery and no plan is changed.
3. **Given** a plan labelled From HR with its connector name, **when** HR reschedules and later cancels before cutoff, **then** participants see both changes and HR can retrieve the resulting status even if callbacks failed.

### Edge Cases

- A newly saved last working day of today or earlier starts cutoff immediately, even before today's default cutoff hour. A future plan already in handover waits until its saved cutoff.
- Simultaneous creates for one leaver resolve to one open plan. Once execution claims the plan, edits and cancellation fail, including while a failed step awaits retry.
- A successor who becomes ineligible before transfer receives no new access. Record a failed step for administrative recovery. A destination name collision must preserve both sets of files.
- Nested personal selections count distinct marked folders, counting bytes only once. Marks and notes follow the folder when renamed or moved within the leaver's Files. Unmarking a parent preserves explicit child marks.
- A short handover of less than three days triggers the export reminder at creation if time remains. Immediate cutoff does not wait for an export.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 — Plan record.** Record leaver, successor, last working day, cutoff instant, creator, source, status and current step. Support scheduled, in_handover, executing, completed, cancelled and failed. Saving opens handover immediately unless immediate cutoff applies. Creating again updates the open plan. Completed and cancelled plans remain available as history.
- **FR-002 — Authority.** Check permissions before each action. Instance admins and delegated Offboarding admins manage all plans. Delegated user admins manage non-admin leavers within their existing account authority. Group admins can manage leavers they could disable, subject to the team-lead setting. Plan visibility extends to leaver, successor, creator and authorised managers. Only the leaver controls marks, notes and personal downloads. Only instance and Offboarding admins retry failures or administer connectors and delivery logs.
- **FR-003 — Plan controls.** Offer all enabled local accounts except the leaver in the successor picker, with the eligible actor first as Me. Allow optional message, date, cutoff and successor changes and cancellation before execution. Notify the leaver of creation by email and in-app and record changes in Activity. Notify each newly named successor and record naming and completion in their Activity.
- **FR-004 — Preview.** From save until cutoff the successor sees Handover from <leaver name> at their Files root on web, desktop, mobile and WebDAV. Show live owned work, including eligible deleted files and older versions. Permit reading and sharing within the item's existing restrictions. Give colleagues read access only to selected items. Preserve eligible preview shares through transfer. Withdraw preview-derived access on cancellation, personal marking or successor replacement.
- **FR-005 — Personal material.** Until cutoff the leaver can mark and unmark any owned folder, add folder notes and download all selected personal trees as one ZIP from My offboarding. Remind them three days before cutoff. Plan viewers other than the leaver see only personal folder count and total size, including in reports. Apply the exclusion to descendants, search, notes, trash, versions and preview shares. Marking personal withdraws future access through the handover.
- **FR-006 — Execution.** Start due work within the five-minute scheduling interval under normal operation. Freeze plan changes and end preview access at cutoff start. Run the following steps in order, recording each outcome. A failure stops later steps, records the reason and sets failed. Retry resumes at that step without repeating completed effects.

  | Step | Required observable result |
  | --- | --- |
  | 1. Disable access | Disable the leaver, revoke sessions, app passwords and remembered logins, and request remote wipe on registered devices. |
  | 2. Remove personal material | Permanently remove marked trees and their trash and versions. They cannot be restored through Files. |
  | 3. Move files | Transfer all remaining owned Files into Handover from <leaver> (<last working day in YYYY-MM-DD>) in the successor's root. Preserve unrelated destination data. |
  | 4. Continue outgoing shares | Transfer eligible user, group, mail, federated and public shares to successor ownership. Preserve recipients, working URLs, permissions, passwords and expiry. |
  | 5. Handle incoming shares | Transfer eligible incoming shares from members of the leaver's groups. For other incoming shares notify the original sharer, who can re-share with the named successor in one action under the original restrictions. |
  | 6. Hand over roles | Add the successor to the leaver's groups and group-admin assignments, preserving existing roles on both accounts. Exclude the admin group and identify it in the report for manual review. |
  | 7. Set absence | Start an open-ended out-of-office period at cutoff, naming the successor as replacement. Send the configured reply to people emailing the leaver. |
  | 8. Report | Deliver the report in-app and by email to creator and successor, with a downloadable PDF. Include moved file count and bytes, outgoing shares, incoming transfers and re-share requests, groups and admin assignments, personal count and bytes deleted, step outcomes and retries. |

- **FR-007 — HR deliveries.** Accept created, updated and cancelled leaver events with a connector-scoped event ID and employee primary email. Creation requires last working day and successor primary email. Match supplied addresses uniquely across the instance. Missing or ambiguous matches are logged as unmatched. Apply manual plan eligibility, timing and edit rules. Acknowledge accepted matched events with 202 and plan ID, unmatched events with 202 and delivery identity, and processed duplicates with 200 and no repeated effects.
- **FR-008 — Connector lifecycle.** Instance and Offboarding admins can configure name, product preset, field mapping, default callback and authorised destinations. Generate a secret shown once. Setup supports mapping tests. Verify live events using the connector secret, raw event body, HMAC-SHA256 signature and a timestamp within five minutes. The first verified event activates Live. Reject invalid Live authentication with 401. Support pause, resume, deletion and secret rotation. Rotation preserves Live state and invalidates the old secret. Paused and deleted connectors cannot initiate plan changes.
- **FR-009 — HR feedback.** On each connector plan status change send event ID, plan ID, status, step and message to the authorised per-event callback, otherwise the configured default when no override was supplied. Retry failures after 1, 5, 15 and 60 minutes, then hourly for up to 24 hours. Authenticated connector-scoped polling returns the same status plus last attempt time, HTTP status and up to 2 KB of safe diagnostic response text. Authenticate polling for the specific requested delivery in every state. Disallow destinations and redirect hops outside the connector's administrator-approved endpoints, including local services. An internal HR endpoint can be approved explicitly.
- **FR-010 — Administration.** Ship enabled in Nextcloud 36. Instance admins can delegate the Offboarding section, toggle team-lead initiation (default on), change the default cutoff (18:00) and edit the absence template (default “<name> has left <organisation>. Please contact <successor>.”). Connector settings show Setup, Live and Paused badges, event address, test action and latest 500 deliveries per connector with payload, outcome and last callback result, masking secrets. Provide command-line listing of plans and connectors and retry by plan ID.
- **FR-011 — Traceability.** Record plan creation, changes and cancellation with actor or connector, cutoff start and every step success or failure, plus connector creation, pause, deletion, rotation and state transitions in the admin audit log. Include plan changes and step history in the authorised report. Notify subscribing apps of plan creation, update, cancellation, cutoff start and completion with plan ID and both account IDs.
- **FR-012 — Measurement.** With telemetry opt-in, report monthly plan volume, proportion from HR, median creation-to-cutoff days, failure rate by step and proportion of successors who opened the preview. Exclude personal names, paths and file content from metrics.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Offboarding plan | One departure with accountable creator, participants, schedule, source and lifecycle. |
| Personal selection and folder note | Leaver-owned annotations attached to a folder in a particular plan. |
| Handover preview | Temporary live view for the current successor, with item-level access for invited colleagues. |
| Cutoff record and report | Ordered outcomes, totals, exceptions and retry history for one plan. |
| HR connector | An administrator-managed HR identity with mapping, authentication state and permitted destinations. |
| HR delivery | One connector's uniquely identified event, match outcome, related plan and callback history. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta acceptance testing, a lead can schedule, reschedule and cancel a departure unaided. All out-of-scope attempts leave the plan and account unchanged.
- **SC-002** — Across all four supported access channels, zero marked names, contents or histories are visible through the handover after marking. The export contains every marked tree exactly once.
- **SC-003** — For a known inventory, every eligible work file and outgoing share remains accessible to its intended recipient after cutoff. Reported counts and sizes reconcile with the inventory and every excluded admin membership is identified.
- **SC-004** — In a scheduled departure exercise, cutoff starts within five minutes of the agreed time and all former login methods fail after the disable step. Retrying an interrupted run produces zero duplicate files, grants or reports.
- **SC-005** — An HR operator can identify an unmatched employee and a failed callback without contacting an instance admin. Replaying each accepted test event ten times produces one plan change.
- **SC-006** — In partner walkthroughs the leaver can identify what will remain private, and the successor can locate a noted work folder and explain which responsibilities transferred, without staff guidance.

## Assumptions

- The instance time zone determines cutoff and the displayed zone accompanies the time. “Successor” is the product term. Group checklist templates are deferred beyond 36. Reports go to internal recipients only. For a connector-created plan the responsible connector administrator receives the creator's copy.
- The PRD's specific incoming-share rule is the exception to its general sharer-choice goal. Evaluate common group membership before the role handover. All transfers remain subject to applicable sharing policy.
- A plan conveys no authority to grant roles its initiating authority could not delegate. Record restricted assignments for manual review. Recheck eligibility before privileged actions, including those initiated by HR.
- Unsigned Setup samples exercise mapping only. An actual pilot departure requires a verified event. Status feedback is restricted to approved destinations and safe diagnostics, including for on-premises integrations.
- Privacy protection starts when a folder is marked. Files already downloaded by another participant cannot be recalled. Preview covers owned material only. Personal content takes precedence over share continuity.
- Existing Files ownership transfer, sharing, account administration, device registration, absence, mail and notification facilities are dependencies. External mail delivery and device acknowledgement may occur after cutoff. Failure to transfer an item must be visible in the step record.
- Account deletion, rehiring, multi-step approvals and transfer of Mail, Calendar, Contacts, Deck or Talk content are outside this release. Existing command-line and personal ownership transfers retain their behaviour.
