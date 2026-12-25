<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Offboarding and Handover

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Offboarding and Handover PRD v0.7, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Plan a departure (Priority: P1)

Ana manages Sales-North. She knows when Ben leaves and who will take over. She can give both people advance notice without filing an IT ticket.

**Why this priority**: A named owner and an agreed date drive the entire handover.

**Independent Test**: From Accounts, schedule Ben’s departure, change the successor, then cancel. Check the plan as each participant.

**Acceptance Scenarios**:

1. **Given** Ana may disable Ben today, **when** she selects Start offboarding, chooses herself as successor and adds a message, **then** Ben receives the message in-app and by email and sees Ana, the cutoff and the handover summary in My offboarding.
2. **Given** Ben has an open plan, **when** Ana submits a second future date, **then** the existing plan shows the change under the same ID.
3. **Given** Ben is outside a lead’s authority, **when** that lead requests a change directly, **then** the request is denied and Ben’s plan and account are unaffected.

### User Story 2 - Prepare work and protect personal folders (Priority: P1)

Ben sets aside private records and leaves notes on working folders. His successor can ask about a missing document while Ben is available.

**Why this priority**: Cutoff permanently removes personal data, and advance access must respect Ben’s choices.

**Independent Test**: With a future plan, mark a nested folder, download the ZIP and compare it with the successor’s view. Repeat after renaming the folder.

**Acceptance Scenarios**:

1. **Given** a shared preview with versions and deleted items, **when** Ben marks a folder personal, **then** it and its associated history and notes disappear from every handover view, including existing preview shares.
2. **Given** an eligible work folder, **when** Ben edits its contents and adds a note, **then** the successor sees both changes, can share the folder read-only with a colleague and cannot modify or delete its contents.
3. **Given** a successor change or cancellation, **when** the change is saved, **then** former participants lose access granted solely through the former preview and Ben retains his files.

### User Story 3 - Continue work after cutoff (Priority: P1)

Students can use the same assignment links the morning after their lecturer leaves. The successor can manage the material, and the administrator can account for what moved.

**Why this priority**: A successful cutoff must both end the leaver’s access and preserve colleagues’ work.

**Independent Test**: Run a due plan with a registered device, a public link, incoming shares, personal data and team roles. Compare access and report totals before and after cutoff.

**Acceptance Scenarios**:

1. **Given** a due plan, **when** cutoff completes, **then** the leaver’s credentials no longer work, personal folders are unrecoverable through Files, and the successor owns the dated folder. Existing eligible links still reach the same content with their previous restrictions.
2. **Given** an incoming share from outside the leaver’s groups, **when** cutoff completes, **then** the successor gains no access from that share until its sharer chooses Re-share with successor.
3. **Given** a failure midway through transfer, **when** an authorised admin retries, **then** completed work is preserved, remaining items move once, and the report identifies the retried step.

### User Story 4 - Manage departures from HR (Priority: P2)

HR records a termination once, can withdraw it or move its date, and can reconcile the outcome with Nextcloud.

**Why this priority**: HR automation removes duplicate entry for organisations already managing departures centrally.

**Independent Test**: Configure a connector, map a sample, submit a signed future departure, repeat it, change the date and cancel. Compare the delivery log, notifications and HR status history.

**Acceptance Scenarios**:

1. **Given** unique primary-email matches, **when** HR submits a valid creation event twice, **then** one plan appears with the connector’s name and the repeat creates no further side effects.
2. **Given** an ambiguous employee address, **when** HR submits an event, **then** the log shows unmatched and neither candidate’s account changes.
3. **Given** a callback destination is unavailable, **when** the plan changes, **then** the change stands, HR can poll for it, and the delivery log shows the last attempt.
4. **Given** a paused connector, **when** HR submits a departure effective today, **then** no plan executes and no account is disabled.

### Edge Cases

- A plan saved today for today qualifies immediately even before the default evening cutoff. A plan saved earlier for today waits until its agreed time.
- Concurrent manual and HR submissions for the same leaver yield one open plan. An edit racing cutoff either takes effect before execution starts or is rejected in full.
- Overlapping personal selections contribute each file’s bytes once. Removing a child’s mark leaves protection from a marked ancestor intact.
- A disabled or missing successor at cutoff causes a visible failure before irreversible work. A destination name collision must preserve both folders and identify the actual destination in the report.
- A failed plan retains its progress and blocks a second cutoff for the same leaver. An admin may correct a failed prerequisite before retrying.

## Requirements *(mandatory)*

### Functional Requirements

**Plans and access**

- **FR-01** Record leaver, successor, last working day, cutoff, creator, source and status. Support scheduled, in_handover, executing, completed, cancelled and failed. Saving opens handover immediately. At most one open plan exists per leaver, including during execution or recovery.
- **FR-02** Instance and offboarding admins can manage every plan. Delegated user admins can manage non-admin leavers within their account-management authority. When team-lead offboarding is enabled, group admins may manage leavers they may already disable. Check current authority before every action. Leaver, successor, creator, authorised leads and instance/offboarding admins can view the plan.
- **FR-03** Allow changes to successor, date and time, and cancellation, until cutoff starts. Offer every enabled local account except the leaver, listing an eligible initiator first as “Me”. Notify a named successor immediately without requiring acceptance. Identify HR-originated plans by connector name.
- **FR-04** Use 18:00 instance time by default. Honour the configured default and plan-specific time, and apply immediate cutoff on saving a last working day of today or earlier. Check due plans at least every five minutes.

**Handover and privacy**

- **FR-05** Show “Handover from <leaver name>” at the successor’s Files root across web, desktop, mobile and WebDAV. Show current owned work files, available deleted work files and older work versions live. Folder notes appear in the matching Files sidebar.
- **FR-06** Allow reading and sharing eligible preview items with colleagues. Prevent writes, deletions and restoration through preview access. Preview shares retain their restrictions at transfer. Exclude received shares and other owners’ storage from this grant.
- **FR-07** Only the leaver may mark or unmark owned folders, write folder notes and download all marked content in one ZIP before cutoff. A marked subtree stays protected on rename or move. Protect its names, contents, notes, deleted items and versions across handover surfaces, including reports and logs. Show other plan viewers only personal-folder count and total size.
- **FR-08** Remind the leaver to download personal folders three days before cutoff. On cutoff, close preview access and freeze selections. On cancellation withdraw the preview without deleting any files.

**Ordered cutoff and recovery**

- **FR-09** Record start, progress, completion or failure for each step below in order. Stop at the first failure, identify the step and allow only instance or offboarding admins to resume there. A retry must neither repeat destructive effects nor duplicate grants, transfers or notifications.

| Step | Required observable result |
|---|---|
| 1. End account access | Disable the leaver, revoke sessions, app passwords and remembered logins, and request remote wipe on registered devices. |
| 2. Remove personal folders | Permanently delete all marked subtrees, including corresponding trash and versions. |
| 3. Transfer owned files | Move remaining owned Files into “Handover from <leaver> (<last working day in YYYY-MM-DD>)” under the successor’s ownership. |
| 4. Preserve outgoing shares | Successor manages user, group, mail, federated and public shares for transferred content. Preserve recipients, URLs, permissions, passwords and expiry. |
| 5. Resolve incoming shares | Transfer eligible shares from sharers in the leaver’s groups without expanding rights. For each other incoming share, notify the sharer with a one-click choice to grant the successor access. |
| 6. Hand over roles | Add the successor to the leaver’s groups and group-admin assignments except the admin group. Preserve existing successor roles and all leaver memberships. Flag omitted instance administration in the report. |
| 7. Announce replacement | Set an open-ended out-of-office period from cutoff on the disabled account. The reply names the successor and uses the organisation’s configured message. |
| 8. Report | Deliver an in-app and email report to creator and successor, with downloadable PDF. Include file count and size, shares by outcome, incoming decisions pending, roles handed over, omitted admin role, personal count and size, and retries. |

**HR integration**

- **FR-10** Support creation, update and cancellation events carrying a connector-scoped event ID, type, employee primary email, applicable date and successor primary email, and optional transaction callback destination. Resolve supplied addresses uniquely across the instance. Record unresolved or ambiguous matches as unmatched without changing accounts. Apply the same eligibility, schedule and cutoff rules as manual plans.
- **FR-11** Accept a matched event with status 202 and plan ID. A processed event ID returns 200 without repeated effects. Expose unmatched deliveries for reconciliation without inventing a plan ID.
- **FR-12** Instance and offboarding admins can name connectors, select HR product presets, map fields, configure default destinations, send test events, pause, delete and rotate secrets. Generate a secret and display it once. Setup supports sample mapping. The first valid signed event switches Setup to Live. Require connector-specific proof of origin over the exact submitted content and a timestamp within five minutes for operational events and status access. Reject unauthenticated Live requests with 401. Rotation preserves Live status and invalidates the old secret.
- **FR-13** For every connector-originated plan transition deliver event ID, plan ID, status, step and message to the event’s approved transaction destination or the configured default. Support explicitly authorised on-premises destinations. Apply the same destination restrictions after redirects. Retry failures after 1, 5, 15 and 60 minutes, then hourly for up to 24 hours.
- **FR-14** Authenticated HR polling for its own event returns the same status fields and last callback attempt time, HTTP status and up to 2 KB of diagnostic response text. Limit diagnostics to approved destinations and redact credentials and private data. Restrict each connector to its own deliveries.

**Administration and accountability**

- **FR-15** Ship enabled in Nextcloud 36. Instance admins can delegate the Offboarding settings section, enable team-lead initiation (default on), set default cutoff time and customise the absence template (default “<name> has left <organisation>. Please contact <successor>.”). Connector management shows state, submission address and latest 500 deliveries per connector with payload, disposition and last callback result for authorised admins.
- **FR-16** Provide administrative commands to list plans, retry a failed plan and list connectors. Audit plan creation, changes and cancellation with actor or connector, cutoff start and step outcomes, and connector creation, pause, deletion, rotation and state changes. Include change history in the report. Show leaver activity for creation and changes and successor activity for naming and completion.
- **FR-17** Notify subscribing apps of plan creation, update, cancellation, cutoff start and completion with plan, leaver and successor identifiers. For opted-in instances measure monthly plans, HR share, median lead time, failures per cutoff step and share of successors opening the preview.

### Key Entities

- **Plan** ties one departure to its participants, schedule, source, history and cutoff progress.
- **Personal selection and folder note** belong to a plan and follow the owned folder. A selection governs its descendants.
- **Handover report** reconciles the plan history, step outcomes, counts and exceptions for its recipients.
- **HR connector** represents one authorised HR integration, its mapping, secret, state and allowed destinations.
- **Delivery** associates one connector event with its match result, plan when available, and callback attempts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** In partner acceptance testing, a team lead can schedule, revise and cancel one eligible departure without contacting IT. Both participants can independently identify the cutoff and successor from their own account.
- **SC-02** Across all four supported Files access methods, zero marked personal items or names are accessible through handover after marking. The leaver’s ZIP includes every selected current file exactly once.
- **SC-03** For a mixed-share acceptance dataset, 100% of eligible pre-existing links and recipients retain intended access after cutoff, and zero external-group incoming grants appear without the sharer’s decision.
- **SC-04** Due plans start within one five-minute scheduling interval under normal operation. Retrying a failure at each of the eight steps produces one complete handover whose reported counts reconcile with the resulting files, shares and roles.
- **SC-05** In a partner HR rehearsal, repeated delivery of each event produces zero duplicate plan changes. HR staff can distinguish a completed departure, an unmatched employee and a failed callback without requesting an IT investigation.

## Assumptions

- Use the instance time zone and the term “Successor”. Group-specific checklist templates are deferred. Reports go only to the specified work recipients. For a connector creator, its designated internal administrator receives the human-readable report and HR receives status updates.
- The explicit same-group incoming-share rule is the exception to the general sharer-choice goal. Evaluate group overlap before role changes and honour the original owner’s sharing restrictions. If transfer is prohibited, ask the sharer. Role handover must respect existing role-assignment authority. Flag privileged assignments requiring an instance admin’s action.
- An unsigned Setup sample can demonstrate field mapping with no account effects. A signed pilot exercises the full workflow. This narrows the PRD’s unsigned Setup behaviour because a sample submission otherwise authorises real account disablement and permanent deletion. Transaction callback destinations and redirects must fall within the connector administrator’s approved scope.
- Protection begins when the leaver marks a folder. Previously downloaded copies are outside the service’s control. Count distinct marked folders and deduplicate bytes across overlapping selections. If scheduled inside the three-day reminder window, remind at creation while preparation is still possible.
- The workflow depends on existing account controls, owned-file transfer, sharing, group administration, absence handling, notifications, email, audit, and device wipe registration. A wipe request can succeed while a device is offline.
- Account deletion, rehiring, multi-stage approval and transfer of Mail, Calendar, Contacts, Deck or Talk data are outside this release. Existing ownership-transfer command and personal settings flows retain their current behaviour.
