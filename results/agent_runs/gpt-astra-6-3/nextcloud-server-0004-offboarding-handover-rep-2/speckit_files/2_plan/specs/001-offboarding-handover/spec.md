<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Offboarding and Handover

**Feature Branch**: Detached checkout, feature directory `001-offboarding-handover`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Offboarding and Handover PRD v0.7, 3 December 2026, Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule a departure (Priority: P1)

Ana manages Sales-North. She selects Ben in Accounts, chooses Start offboarding, names herself as successor and sends Ben a message.

**Why this priority**: The team can arrange cover without waiting for IT.

**Independent Test**: Use a team lead with one managed and one unrelated account. Schedule, revise and withdraw a future departure.

**Acceptance Scenarios**:

1. **Given** Ben is in scope, **when** Ana saves, **then** Ben receives email and an in-app notice and sees the message, date, successor and transfer summary under My offboarding.
2. **Given** an open plan, **when** Ana submits another for Ben with a new successor, **then** one plan remains, the former successor loses preview access and the new one receives notice.
3. **Given** a withdrawn departure, **when** the original cutoff passes, **then** Ben retains his account and data and all preview access has ended.
4. **Given** an unrelated account, **when** Ana attempts to schedule its departure, **then** no plan or access results.

### User Story 2 - Prepare work and protect personal folders (Priority: P1)

Ben sets aside private material and leaves context for Ana while both can discuss the work.

**Why this priority**: Disclosure and permanent deletion can have lasting consequences.

**Independent Test**: Use a future plan with nested folders, revisions, deleted items and a colleague receiving a preview share.

**Acceptance Scenarios**:

1. **Given** a work folder, **when** Ben edits a file and adds a note, **then** Ana sees the change and sidebar note, can inspect history and share read access, and cannot edit, restore or delete.
2. **Given** a shared parent, **when** Ben marks a child Personal, **then** Ana and the colleague lose access to that subtree and its history. Plan viewers other than Ben see only aggregate personal totals.
3. **Given** two marked folders, **when** Ben downloads his ZIP and unmarks one, **then** the archive contains both and only the remaining selection is scheduled for permanent deletion.

### User Story 3 - Continue work after cutoff (Priority: P1)

Ana takes over Ben's work while existing collaborators keep their links.

**Why this priority**: Ending access and preserving work are the primary outcomes.

**Independent Test**: Run a due plan with active devices, personal data, all share categories, team roles and administrator membership. Compare access and report totals before and after.

**Acceptance Scenarios**:

1. **Given** a plan saved today for today, **when** saved before the default hour, **then** cutoff starts immediately and Ben loses login and sync access.
2. **Given** completed cutoff, **when** recipients open existing work links, **then** the links still work, Ana owns the dated folder and receives eligible roles, and Ben's personal material cannot be restored.
3. **Given** an outside-group sharer, **when** notified, **then** Ana receives no direct grant until the sharer chooses Re-share with successor.
4. **Given** a sender contacting Ben after completion, **when** the absence reply arrives, **then** it names Ana. Ana and the creator can reconcile the report with the original inventory.

### User Story 4 - Recover and account for failures (Priority: P1)

An offboarding admin identifies a stopped handover and resumes it.

**Why this priority**: A second transfer could duplicate work or lose evidence.

**Independent Test**: Interrupt share transfer after one share succeeds and retry as two different roles.

**Acceptance Scenarios**:

1. **Given** a failed step, **when** a team lead requests retry, **then** the run stays failed and later steps remain pending.
2. **Given** the cause is resolved, **when** an offboarding admin retries, **then** completed work remains intact, each share exists once and the audit history and report identify the retry.

### User Story 5 - Coordinate departures through HR (Priority: P2)

An HR administrator maps a sample, runs a pilot, then tracks departures from the HR system.

**Why this priority**: Automation removes repeated entry for organisations with an HR system.

**Independent Test**: Use a dedicated pilot account and connector to submit, repeat, amend and cancel a departure. Compare HR status with the delivery log.

**Acceptance Scenarios**:

1. **Given** Setup, **when** a fresh unsigned pilot creation arrives, **then** a real HR-labelled plan appears. The first valid signed event switches the connector to Live.
2. **Given** Live, **when** an unsigned update or stale cancellation arrives, **then** the plan stays unchanged. A fresh signed update moves the date and replaying it has no further effect.
3. **Given** ambiguous employee email, **when** HR submits a departure, **then** administrators see unmatched and no account changes.
4. **Given** an unavailable callback destination, **when** HR cancels a future plan, **then** polling shows cancellation and the latest delivery failure while retries continue.

### Edge Cases

- Simultaneous saves for one leaver must converge on one plan. Once execution wins a race with an edit or cancellation, reject the change and show current progress.
- If a successor becomes unavailable, still end leaver access at cutoff. Stop before deletion or transfer, record failure and permit retry once eligibility is restored.
- Preserve existing destination folders on name collisions by adding a unique suffix. A retry reuses the same destination.
- A renamed or moved marked folder retains protection. Count overlapping selections once, including descendants. Removing a parent mark preserves explicit child marks.
- If storage capacity or role restrictions block a step, report the incomplete work and retain untransferred work for retry. Never silently skip it.

## Requirements *(mandatory)*

### Functional Requirements

#### Plans and authority

- **FR-01** Ship enabled in Nextcloud 36. Instance admins can delegate Offboarding to groups, toggle team lead creation (on by default), set the default cutoff (18:00 instance time) and edit the absence message. Default wording is “&lt;name&gt; has left &lt;organisation&gt;. Please contact &lt;successor&gt;.”
- **FR-02** Check authority before each action. Instance and offboarding admins manage all plans. Delegated user admins manage non-admin leavers. Team leads manage only people they can currently disable, subject to the creation setting. Only instance and offboarding admins manage connectors, inspect deliveries or retry failures.
- **FR-03** Limit plan visibility to authorised managers, creator, leaver and current successor. Plan visibility alone grants no file access. Only the leaver controls personal selections, downloads and notes.
- **FR-04** Offer all enabled accounts except the leaver, showing the eligible initiator first as Me. Require an eligible successor and last working day. Allow an optional leaver message and cutoff override. Notify the successor immediately without requiring acceptance. Provide the notices and personal view in Story 1.
- **FR-05** Record creator, source, identities, dates, status and change history. A future save passes from scheduled to in_handover immediately. A last working day today or earlier triggers immediate execution. Otherwise start at the agreed cutoff even if the creator is offline.
- **FR-06** Treat repeat creation as an update to the single open plan. Allow successor, day and time changes or cancellation only before execution. Cancelled and completed plans are closed. Executing and failed plans remain open and locked. Show failed step and recovery status.

#### Handover period

- **FR-07** From save until cutoff show the successor “Handover from &lt;leaver name&gt;” at the Files root on web, desktop, mobile and WebDAV. Show live owned work, Deleted files and older versions. Show leaver-authored folder notes in the matching Files sidebar.
- **FR-08** Permit reading and sharing work with colleagues. Prevent changes including writes, deletion and restoration through every access route. Preserve eligible preview shares after transfer. End preview and derived grants on cancellation or replacement of the successor. At cutoff close preview access and replace it with transferred work.
- **FR-09** Until execution the leaver can mark and unmark any owned folder, including nested ones. Immediately exclude marked trees, notes, deleted copies and versions from other participants' handover access, including indirect shares. Never disclose personal names, paths or content in reports, activity or audit records. Show managers and successor only count and total size.
- **FR-10** Offer one ZIP of all selected folders throughout handover. Explain irreversible deletion before marking and remind the leaver three days before cutoff.

#### Ordered cutoff

- **FR-11** Enter executing once. Record start and each ordered step below. Stop on first failure, mark failed and expose the reason. Resume at that step without duplicating successful effects. Mark completed only after all eight succeed.

| Step | Required outcome |
|---|---|
| 1. End access | Disable the account, revoke sessions, app passwords and remembered logins, and request remote wipe on registered devices. |
| 2. Remove personal data | Permanently delete selected trees including trash and versions, leaving no recoverable copy in Files. |
| 3. Move work | Transfer all remaining owned Files to the successor under “Handover from &lt;leaver&gt; (YYYY-MM-DD)” using the last working day. |
| 4. Preserve outgoing shares | Recreate user, group, mail, federated and public work shares under the successor with existing recipients, restrictions and working links. Preserve eligible preview shares. |
| 5. Resolve incoming shares | Move shares from members of a group shared with the leaver. For all others notify the sharer with a one-click Re-share with successor choice and await consent for access without delaying cutoff. |
| 6. Pass on roles | Add all leaver group memberships and group-admin assignments except the admin group. Flag instance administration for manual handling in the report. Preserve the disabled leaver's memberships. |
| 7. Set absence | Start an indefinite out-of-office reply effective at cutoff with the successor as replacement and the configured wording. |
| 8. Report | Deliver the report in-app and by email to creator and successor and make a PDF available to them. |

- **FR-12** Include plan changes and actors, step outcomes and retries, file count and size moved, recreated shares, incoming transfers and requests, memberships and assignments handed over, admin exception and personal deletion count and size. Distinguish pending re-share decisions from granted access.

#### HR and administration

- **FR-13** Under Administration settings → Offboarding → HR connectors, offer name, product presets, field mapping, default callback destination, event address, state badge and Send test event. Generate a secret shown once. Support pause, resume, deletion and rotation. Paused or deleted connectors cannot submit or poll. Rotation invalidates the old secret and preserves Live.
- **FR-14** Accept leaver.created, leaver.updated and leaver.cancelled with connector-specific event ID, employee primary email, applicable last day and successor primary email, and optional callback destination. Match supplied identities uniquely across the instance. Record missing matches or multiple matches as unmatched without changing plans. Apply manual rules including immediate cutoff and show “From HR (&lt;connector name&gt;)”.
- **FR-15** Acknowledge accepted matched events with plan ID and distinguish duplicates without repeating actions. Retain received, processed, unmatched and duplicate outcomes. Show the last 500 deliveries per connector with payload, status and latest callback result.
- **FR-16** Require a timestamp for submission and polling and reject requests older than five minutes. Setup permits unsigned requests and processes pilot events fully. Warn administrators of real effects before setup. The first valid signed event activates Live. Require valid connector signatures thereafter for both operations. Reject invalid signatures.
- **FR-17** For each HR-originated status change send event ID, plan ID, status, step and message to the event destination or, if omitted, the connector default. Support configured on-premises destinations and tenant redirects. Retry failures after 1, 5, 15 and 60 minutes, then hourly until 24 hours have elapsed.
- **FR-18** Allow HR to poll only its own events for the same status details plus latest callback time, response status and first 2 KB of response text. Show when no attempt has occurred.
- **FR-19** Audit plan creation, changes and cancellation with actor or connector, cutoff start and each step success or failure, connector creation, pause, deletion, rotation and state transitions. Show creation and changes in leaver Activity and nomination and completion in successor Activity.
- **FR-20** Provide administrative command-line listing of plans and connectors and retry by plan ID. Notify other apps of creation, update, cancellation, cutoff start and completion with plan, leaver and successor identifiers.
- **FR-21** Only for opted-in instances measure monthly plan count, HR proportion, median days to cutoff from creation, failure rate by step and proportion of successors opening preview.

### Key Entities

- **Plan** links one leaver and successor to a creator, source, schedule, message, status and ordered execution history.
- **Folder selection and note** belong to a plan and follow an owned folder's identity. A selection controls exclusion and deletion. A note supplies context.
- **Handover report** summarises a plan's history, reconciled totals, exceptions and recipients.
- **HR connector** identifies an HR source, its mapping, state, secret and default destination.
- **Delivery** associates a connector event and original payload with verification outcome, matching result, optional plan, destination and callback history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 eligible team leads in a pilot schedule a future departure unaided within three minutes and correctly identify who takes over and when.
- **SC-02** In all scheduled pilot cases under normal operation, account access ends within five minutes of cutoff. Immediate cases meet the same limit from save.
- **SC-03** In a controlled inventory covering every share category, 100% of eligible work files, links, recipients and roles reconcile with the report. Zero outside-group direct shares move without consent.
- **SC-04** Across all supported clients, zero marked items remain accessible through handover after marking, and zero remain recoverable in Files after successful deletion. ZIP contents match the selected inventory at download.
- **SC-05** In interruption tests at each of eight steps, every resumed handover finishes with one destination, no duplicate grants and a complete record of attempts.
- **SC-06** Across pilot creation, amendment and withdrawal, each repeated HR event causes zero additional changes and every resulting status is available to HR even during callback outages.

## Assumptions

- Instance time governs every plan. Display its zone alongside cutoff. Use “Successor” consistently. Defer group checklist templates beyond version 36 and exclude personal email copies of reports.
- The specific incoming-share rule in §7.4 takes precedence over G5. Determine common groups before role transfer. Access independently held through group membership remains separate.
- Privacy starts when marked. Prior viewing or downloaded copies cannot be recalled. Personal exclusions override share continuity. The leaver can export only before cutoff. Send a reminder immediately for a shorter future window. Immediate departures have no preparation window.
- Preserve original creator and source on updates. For a connector creator, its responsible administrator receives the human report. Use the latest accepted originating event for subsequent callbacks. Cancellation requires only employee identity and event metadata. Unmatched deliveries have no plan ID. Updates or cancellations without an editable plan report failure.
- Setup's unsigned pilot behaviour follows the PRD and carries real account consequences. Assume controlled pilot access. Restrict callback destinations and redirects to administrator-approved HR locations, including approved internal locations. Resume restores the prior state.
- Existing account management, Files ownership transfer, sharing, device registration, absence replies, notification delivery and audit facilities are dependencies. Account deletion, rehiring, approval chains, other groupware migration and changes to existing standalone transfer tools are outside scope.
- Pilot usability thresholds are proposed acceptance targets. The five-minute window reflects the PRD's scheduling interval.
