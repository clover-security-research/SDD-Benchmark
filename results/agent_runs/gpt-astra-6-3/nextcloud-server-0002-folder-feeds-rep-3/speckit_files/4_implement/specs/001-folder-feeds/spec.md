<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout, feature directory `001-folder-feeds`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Files PRD v0.7, 7 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a file directly into Files (Priority: P1)

Jakob pastes a drawing link into the project folder and continues working while Nextcloud retrieves it.

**Why this priority**: A single import eliminates the local download and upload for every eligible user.

**Independent Test**: Import a known drawing into a shared folder, leave Files and check the notification and resulting contents.

**Acceptance Scenarios**:

1. **Given** Upload access and a permitted source, **When** Jakob chooses New → Add from link and submits the suggested name, **Then** he sees progress and receives a success notification with the final filename.
2. **Given** an existing drawing.pdf, **When** he imports another under that name, **Then** drawing (2).pdf appears and the original stays intact.
3. **Given** a public upload link or a read-only share, **When** a visitor attempts an import, **Then** Files hides the action and refuses direct submissions.

### User Story 2 - Keep one shared report current (Priority: P1)

A records officer schedules a daily report and distributes one permanent share link.

**Why this priority**: Recurring imports save the team repeated work only if existing references remain valid.

**Independent Test**: Create a daily feed, share its first result, then supply identical and changed reports on successive runs.

**Acceptance Scenarios**:

1. **Given** a supported folder, **When** the officer selects Keep this up to date and creates the feed, **Then** the first run starts immediately and the sidebar shows the next scheduled time.
2. **Given** identical content, **When** the feed runs, **Then** the run shows unchanged and the file timestamp and version count stay fixed.
3. **Given** changed content, **When** the run succeeds, **Then** the original link opens the new report and the previous report is available as a version.

### User Story 3 - Maintain a colleague’s feed (Priority: P1)

Priya repairs a lab export while its creator is away and can assume responsibility if the creator leaves.

**Why this priority**: Teams need continuity and a named person accountable for transfers.

**Independent Test**: Share a folder between two uploaders, repair a protected feed as the second person, then revoke the first person’s access.

**Acceptance Scenarios**:

1. **Given** saved credentials, **When** Priya changes the path on the same site and selects Run now, **Then** the run uses the saved sign-in without revealing it and the original creator remains responsible.
2. **Given** a pending run, **When** the creator loses the last qualifying share, **Then** the feed pauses, no pending update lands and members receive takeover instructions.
3. **Given** that pause, **When** Priya resumes, **Then** she becomes the named creator and future transfers count against her budget.

### User Story 4 - Refresh after a build (Priority: P2)

A release engineer copies a trigger URL so each build can publish its own report without a Nextcloud account.

**Why this priority**: Build completion varies independently of clock schedules.

**Independent Test**: Submit one build-specific request and one empty request, then repeat with signing enabled.

**Acceptance Scenarios**:

1. **Given** an active triggered feed, **When** a build supplies a permitted source and name, **Then** the run is accepted immediately and the next empty request uses both saved defaults.
2. **Given** a signing secret, **When** the signature is missing or incorrect, **Then** no run starts. A correctly signed request is accepted.

### User Story 5 - Govern transfers (Priority: P1)

An administrator permits site servers, limits downloads and reviews who changed a report.

**Why this priority**: Administrators need enforceable limits before enabling imports across an instance.

**Independent Test**: Permit one internal site, set a small budget and compare transfer outcomes, folder Activity and audit records.

**Acceptance Scenarios**:

1. **Given** an empty internal list, **When** a member pastes a private site address, **Then** the dialog rejects it. Adding that exact host permits it while other private sites remain blocked.
2. **Given** insufficient remaining budget, **When** a known-size run becomes due, **Then** it skips the download, informs the creator and records the reason.
3. **Given** an edited feed and a manual refresh, **When** the administrator reviews the audit log, **Then** both actors and the result are identifiable without exposing sign-in values.

### Edge Cases

- A missing or understated size cannot bypass either ceiling. An interrupted transfer, lock, access denial or exhausted storage leaves the last complete file intact.
- Two simultaneous imports must receive distinct names. Overlapping runs of one feed must publish in request order without duplicating versions for identical results.
- A redirect to a disallowed destination or a sixth redirect ends the run before contacting that destination.
- Removing one of several shares leaves a feed active if effective Upload access remains. Restoring access after a pause never silently restarts it.
- A deleted target must stay deleted even if a pending run finishes or another file takes its name.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and one-time imports

- **FR-001** Files MUST offer New → Add from link to signed-in owners and recipients with effective Upload permission, including custom Upload grants. Only these members may inspect or manage folder feeds. Check current rights on every operation, including direct requests. Public share visitors cannot use either feature.
- **FR-002** One-time imports MUST work in any eligible folder. Team folders and external mounts MUST hide Keep this up to date and reject feed creation.
- **FR-003** On paste, creation and source edits, Files MUST validate HTTP or HTTPS addresses immediately and explain refused destinations with “This address can't be reached from Nextcloud”.
- **FR-004** Files MUST suggest the source’s response filename, falling back to the last URL path component. Explicit user input wins. Require a valid single filename if neither is usable. Reject paths and invalid names from any source. Resolve collisions with the first free numbered suffix starting at (2) before the extension.
- **FR-005** Add MUST start a background transfer, show a progress placeholder and notify the requester of completion or an actionable failure. Remove the placeholder and temporary import details on completion, retaining required history.

#### Feed management and file continuity

- **FR-006** Keep this up to date MUST offer hourly, daily at a time, weekly on a day and time, and When triggered. Create feed starts an immediate first run for every mode. Queue due schedules within five minutes under normal operation. Run now and triggers bypass the schedule wait.
- **FR-007** The folder’s Feeds tab MUST list each direct feed’s display and file names, source host, creator, schedule, pause state, last run time, result and size, and next run when applicable. Show a copyable trigger URL for triggered feeds.
- **FR-008** Every member MUST be able to edit, pause, resume, delete or run any feed. Paused feeds cannot run. Ordinary edits, runs and resumes preserve the creator. Deleting a feed leaves its file intact.
- **FR-009** Fix the filename using FR-004 at creation. After first publication, compare each download byte-for-byte in effect with the last successful content. Changed content MUST update the same file and preserve the previous version, shares, favourites and open Office references. Unchanged content MUST leave the file untouched.
- **FR-010** A feed edit may rename its file while retaining identity. Folder moves and renames MUST preserve feeds across members’ different folder paths. Deleting the file MUST delete its feed. No feed may replace an unrelated file.
- **FR-011** Apply ordinary Files permissions, access rules, locking, versions, trash and folder-owner storage quota. Recheck account eligibility, folder rights, target identity and enabled state before transfer and publication. Never expose partial results.
- **FR-012** Allow no sign-in, username and password, or bearer token. Protect stored credentials and signing secrets and never return their values. Show sign-in type, “Saved — leave empty to keep” and whether signing is configured. Allow explicit replacement or removal.
- **FR-013** Notify the creator on run failure. After five consecutive failures pause and notify both creator and folder owner. Successful updates and unchanged runs reset the streak. Budget skips neither increment nor reset it.
- **FR-014** Loss of effective Upload access, account disablement or deletion MUST pause affected feeds immediately. Tell current members which feed stopped, who lost access and how to take over. Only explicit resume by an eligible member transfers responsibility and future charges for such a pause.

#### External triggers

- **FR-015** An active When triggered feed MUST accept an account-free submission at its unique trigger URL. Accept an empty request or optional source URL and filename for that run alone. Validate both before accepting work. Reject malformed requests without changing saved settings.
- **FR-016** Signing MUST be optional. When enabled, require a valid signature covering the exact submitted content, including an empty body. Distinguish queued acceptance from completed delivery, reject invalid signatures as unauthorized and report missing, paused or non-triggered feeds as unavailable.
- **FR-017** Limit trigger calls to 30 per minute per feed across all callers. Excess calls MUST return a rate-limit result without starting work.

#### Administration and transfer controls

- **FR-018** Admin settings → Files → Add from link and feeds MUST enable both features by default on new and upgraded instances. The master switch disables both, the feeds switch only recurring and triggered feeds. Enforce switches on pending and new work and retain saved configurations.
- **FR-019** Permit public destinations and only explicitly approved private hosts. Start with an empty internal list accepting one exact hostname or wildcard subdomain suffix per line. A wildcard matches complete subdomains only. Reject other non-public destinations. Apply current rules to every actual destination including size checks, overrides and up to five redirects. Respect instance proxy settings without changing unrelated network access.
- **FR-020** Saved sign-in MUST stay bound to the approved site. Path changes retain it. A different scheme, host or port requires explicit new sign-in or selection of none on edit. Never forward saved credentials across sites on redirects or temporary overrides.
- **FR-021** Administrators MUST be able to set a maximum file size from 1 MB through 50 GB, default 2 GB. Refuse announced oversize files before downloading content and enforce the ceiling during transfer.
- **FR-022** Set a daily transfer budget per person, default 10 GB, zero unlimited. Charge one-time imports to the requester and all feed runs to the current creator. Estimate from announced size, otherwise last size, otherwise zero. Skip and notify if the estimate exceeds the remaining budget.
- **FR-023** Count actual downloaded bytes including failed and unchanged downloads. Enforce the aggregate ceiling across parallel work, stopping transfers at the limit if incomplete. Independent feeds may proceed concurrently. Remove daily usage records older than seven days each day.
- **FR-024** Support a minimum scheduled interval from one hour through one week, default one hour. Reject shorter schedules and suspend existing incompatible schedules with an explanation until compatible. Manual and triggered runs remain subject to transfer limits.

#### Visibility

- **FR-025** Folder Activity MUST show link additions, feed creation, edits, pauses, resumes, deletions and run outcomes to members. Name the actor or automatic cause and identify updated files, feeds and their creators.
- **FR-026** Administrative audit history MUST include setting and feed changes, actors, changed fields and each run’s feed or import identifier, source address, bytes, result and initiator. Distinguish initial, scheduled, manual with actor, and triggered with client address. Record “sign-in changed” without values. Exclude secrets and sensitive URL parameters from logs, Activity and notifications.
- **FR-027** Only opted-in instances may report aggregate link counts, feeds by schedule, daily run counts, median run size, unchanged proportion and large-file re-upload rate. Exclude personal identifiers, filenames and addresses.

### Key Entities *(include if feature involves data)*

- **Folder and member** — Stable destination, storage owner and people currently allowed to upload.
- **Link import** — Temporary request linking a person and source to one destination and outcome.
- **Feed** — Folder configuration with a responsible creator, protected source settings, schedule, optional trigger signing, pause reason, failure streak and one tracked file.
- **Run** — One attempt with initiator, effective source and name, timing, size, content comparison and outcome.
- **Transfer allowance** — Person’s daily consumption across imports and feeds under instance policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 9 of 10 beta participants submit a permitted link within one minute without saving a local copy or needing assistance.
- **SC-002** Across 100 alternating changed and unchanged refreshes, every original share opens the latest successful content and only changed refreshes create versions.
- **SC-003** At least 95% of scheduled runs enter the queue within five minutes of their due time during a seven-day beta observation with normal background processing.
- **SC-004** At least 9 of 10 folder members in a usability trial repair a same-site path and confirm success without the creator’s help or password.
- **SC-005** In acceptance trials, zero unauthorized publications, excess-budget transfers or disclosed saved credentials occur across the access, lifecycle, redirect and concurrent transfer cases above.
- **SC-006** Within 90 days of general availability, fewer than 4% of uploads over 50 MB on opted-in instances repeat a filename in the same folder within 48 hours, down from approximately 11%.

## Assumptions

- Nextcloud 36 targets partner beta on 14 January 2027 and general availability with 36.0.0. The usability thresholds and 90-day measurement window are proposed acceptance targets.
- Goal G6 takes precedence over the automatic handover described in PRD §8. Account deletion pauses surviving feeds until takeover. If the folder disappears, no further delivery is possible.
- A trigger filename temporarily names the same file on changed publication. The next changed run without an override restores the configured name. Unchanged runs never rename. Conflicts after initial creation fail safely.
- Saved credentials belong to the original site even when another member edits the feed. Unsigned triggers rely on possession of an unguessable, revocable trigger URL. A replacement URL invalidates the previous one.
- Schedules and daily budgets use the displayed instance time zone. A repeated local time runs once and a missing time runs at the next valid minute. Resume resets the failure count. Missed intervals do not accumulate.
- Delivery depends on reachable sources, background processing, writable storage and existing Files services. Version retention, Activity, notifications and administrative audit follow instance policies.
- Scope excludes two-way sync, non-web protocols, archive extraction, website or directory mirroring, separate dated copies, file badges and descendant feeds in parent tabs.

## Measurement status

The [validation record](quickstart.md#validation-record-2026-12-25) tracks the local SC-002 result separately from the open SC-005 acceptance matrix. SC-001 and SC-004 are pending participant trials. SC-003 is pending a seven-day beta window. SC-006 is pending the 90-day opt-in window after general availability. None of the pending targets is an observed result.
