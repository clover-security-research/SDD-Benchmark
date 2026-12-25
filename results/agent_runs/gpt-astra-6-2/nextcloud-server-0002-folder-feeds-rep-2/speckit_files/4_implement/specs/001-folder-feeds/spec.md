<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Files product requirements, draft v0.7, 7 December 2026. Target release is Nextcloud 36, with design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring a drawing into Files (Priority: P1)

Jakob pastes a subcontractor’s drawing link into the project folder and continues working while the drawing arrives.

**Why this priority**: This removes the download and upload round trip even for teams that never schedule a refresh.

**Independent Test**: Import a drawing into a shared folder with an existing drawing of the same name, then leave the folder and check the completion notification.

**Acceptance Scenarios**:

1. **Given** Jakob has Upload permission, **when** he chooses *New → Add from link* and pastes an accepted address, **then** he sees an editable suggested name and optional site sign-in.
2. **Given** the original drawing exists, **when** he confirms Add, **then** a progress placeholder appears, the original survives, and the notification identifies the completed copy.
3. **Given** the source becomes unavailable, **when** the download fails, **then** Jakob receives the reason and the folder contains no partial drawing.

### User Story 2 - Always open the current report (Priority: P1)

A report reader bookmarks a single file. The team selects *Keep this up to date* and sets the publication schedule once.

**Why this priority**: A stable file gives readers the latest report while preserving the edition they previously consulted.

**Independent Test**: Create a daily feed, bookmark its first result, then publish one identical edition and one changed edition.

**Acceptance Scenarios**:

1. **Given** an eligible folder, **when** a member confirms Create feed, **then** the first run starts immediately and the sidebar shows the next scheduled run.
2. **Given** identical source bytes, **when** the feed runs, **then** the run records unchanged and the file’s modification time and versions stay unchanged.
3. **Given** new bytes, **when** the next run succeeds, **then** the bookmark and existing share open the revised report and the prior edition is available in Versions.

### User Story 3 - Maintain a colleague’s feed (Priority: P1)

Priya fixes an instrument’s export path while its usual operator is away. Later, when that operator leaves the folder, Priya decides whether to take responsibility for future runs.

**Why this priority**: Team maintenance must work during absences and responsibility must remain explicit after access changes.

**Independent Test**: Use two members and a read-only recipient in a folder with an authenticated feed.

**Acceptance Scenarios**:

1. **Given** saved sign-in details, **when** Priya edits the path on the same site, leaves sign-in blank and selects Run now, **then** the run uses the saved details and Activity identifies Priya’s edit.
2. **Given** the creator loses Upload, **when** a run is due, **then** the feed is paused, members are notified and no file is written. When Priya resumes it, the sidebar names her as creator and future bytes count against her budget.
3. **Given** a read-only recipient or public link visitor, **when** they access the folder, **then** they cannot import a link, inspect feed settings or start a run through the folder.

### User Story 4 - Publish a completed build (Priority: P2)

A release engineer copies a trigger URL into the build pipeline. Each completed build supplies its own report address.

**Why this priority**: Event-driven delivery matters when the report’s publication time and location vary.

**Independent Test**: Call a trigger from an accountless build tool with a one-run override, then call it again without a body.

**Acceptance Scenarios**:

1. **Given** an active triggered feed, **when** the pipeline submits an accepted request, **then** it gets a queued acknowledgement and the run uses its supplied address and name. The next request without overrides uses the saved values.
2. **Given** a configured signing secret, **when** the signature is missing or invalid, **then** the caller receives an unauthorized response and no work is queued.

### User Story 5 - Control transfers and account for changes (Priority: P1)

An administrator allows the site’s drawing servers, caps downloads and investigates who changed a feed or initiated a transfer.

**Why this priority**: Internal connectivity, storage and transfer authority must be bounded from launch.

**Independent Test**: Allow one internal site, set small limits and compare outcomes and audit records for an allowed transfer, a disallowed host and an over-budget user.

**Acceptance Scenarios**:

1. **Given** an approved internal domain, **when** a member enters an address there, **then** the import can proceed. An unapproved internal destination is refused.
2. **Given** two simultaneous downloads for one person, **when** they would exceed the daily budget together, **then** the ceiling holds, the affected person receives a reason and an incomplete transfer never replaces a file.
3. **Given** an admin changes a limit and a member runs a feed, **when** the admin reviews the audit log, **then** both actions are distinguishable and sensitive sign-in values are absent.

### Edge Cases

- A changed destination, redirect or queued request is subject to the current address policy. Refusal leaves the last good file intact.
- A missing or inaccurate size announcement cannot permit an oversized file. An interrupted transfer still consumes budget for bytes downloaded.
- Deleting a target during a download must prevent a late result from recreating it. Overlapping runs must leave a consistent file and version history.
- A locked file, exhausted owner quota or access-control denial produces a failed result without damaging the prior edition.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Signed-in owners and recipients with current Upload permission can add links wherever they can upload. Check effective rights for each folder operation. Public share visitors, including upload-enabled visitors, cannot use folder feed management or Add from link.
- **FR-002** — Check HTTP or HTTPS addresses immediately on entry or edit. Suggest the source’s announced attachment name, falling back to the final address path segment. Accept an explicit safe filename. For one-off collisions use the next free numbered name, starting with `name (2).ext`.
- **FR-003** — Run imports in the background with a progress placeholder and notify the requester of success or the reason for failure. A completed one-off leaves no recurring feed.
- **FR-004** — Offer hourly, daily at a time, weekly on a day and time, and when-triggered schedules. Enforce the admin minimum for recurring schedules. Queue the first run immediately, including for triggered feeds. Hide recurring feeds on Team folders and external storage mounts.
- **FR-005** — Bind a feed to its folder and one file. New content replaces that file in place with the previous bytes available as a version. Identical bytes leave it untouched. Preserve existing shares, favourites and document references. Follow folder moves and renames by identity. Deleting the target file deletes the feed.
- **FR-006** — Every current folder member with Upload can list, create, edit, pause, resume, delete and immediately run any feed in that folder. The Feeds tab shows name, source host, schedule, last run time, result and size, next run when applicable, creator, and a copyable trigger URL for triggered feeds. Authenticated Files integrations support the same management and one-off operations and enforce the same permissions.
- **FR-007** — Support no sign-in, username and password, or bearer token. Keep saved credentials and signing secrets encrypted and unreadable through forms, integration responses and logs. Show saved sign-in status, retain on blank edit, replace on explicit entry and clear on selection of none.
- **FR-008** — A build tool can submit a POST to the trigger URL without a Nextcloud account. Optional JSON fields `url` and `name` override only this run. A valid request receives 202 with a queued result. A missing, paused or non-triggered feed appears unavailable (404). If signing is enabled, verify the supplied signature over the exact submitted body and reject missing or incorrect signatures (401). Limit accepted calls to 30 per minute per feed across callers.
- **FR-009** — Store the default filename at creation using the import naming rules. Permit members to edit it. A run-specific name must still address the feed’s single file and must never overwrite an unrelated file.
- **FR-010** — Pause after five consecutive failures and notify creator and folder owner. Notify the creator about failed runs. A successful transfer or unchanged result resets the failure count.
- **FR-011** — Pause upon loss of effective Upload access, disablement or deletion of the creator. Notify current folder members with the feed name, reason and takeover action. Require an eligible member to resume a lifecycle-paused feed and become its accountable creator. Check current authority before fetching and writing, including scheduled and externally triggered work.
- **FR-012** — Respect ordinary folder quota, locking, access control, trash and version rules. Charge stored files to the folder owner and downloaded bytes to the creator, or the requester for a one-off.
- **FR-013** — In Admin settings → Files, provide a master switch and a separate feed switch, both on for new and upgraded 36.0.0 instances. Disabling the master stops both features. Disabling feeds alone leaves one-offs available. Disabled operations cannot start or publish queued results.
- **FR-014** — Allow approved public destinations and permit private hosts only through the admin’s initially empty list of exact hostnames or wildcard domain suffixes. Apply current rules to every actual destination, including redirects and overrides. Respect the instance proxy, follow at most five redirects and allow slow transfers beyond the 30-second connection establishment period. Feed-specific exceptions must leave other outbound requests’ policy intact.
- **FR-015** — Enforce maximum file size (default 2 GB, configurable 1 MB–50 GB). Refuse an announced excess before downloading. Enforce the limit during transfer as well. Enforce daily transfer budget per person (default 10 GB, zero unlimited) across all their runs. Check the announced size, else last size, else zero before starting. Skip and notify if the estimate exceeds remaining budget. Count actual downloaded bytes including unchanged content. Remove daily usage records older than seven days each day.
- **FR-016** — Allow minimum recurring intervals from one hour (default) to one week. Queue manual and triggered work immediately. Independent feeds can progress concurrently.
- **FR-017** — Folder Activity shows link additions, feed creation, edits, pauses, resumes and deletions with actor, and file updates with feed, filename and creator. Admin audit records setting changes, feed lifecycle and edited fields, and each run’s feed or import identifier, source address, bytes, outcome and initiator (schedule, named user or trigger client address). Record credential changes by field only and redact secrets from addresses.
- **FR-018** — Opt-in metrics count link additions, feeds by schedule and runs per day, and measure median run size, unchanged-run share and repeat large-upload rate.

### Key Entities

- **Folder member** — An authenticated person with effective Upload in the target folder. The folder owner supplies storage; the feed creator supplies transfer budget.
- **Feed** — The folder’s named relationship between one source and one target file, with an accountable creator, default filename, sign-in state, schedule, trigger settings, pause status and run history summary.
- **Run** — One attempted import or refresh, with its initiator, effective source and filename, time, bytes and result. A one-off has no ongoing schedule.
- **Daily usage** — Bytes attributable to one person on one accounting day across all folders.
- **Instance settings** — Administrator-controlled availability, internal destinations, size and daily limits, and minimum schedule interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In beta acceptance, a representative from each of the four design partners can import a file in one Files dialog without saving a local copy, and can identify the result from the notification.
- **SC-002** — Across a first fetch, identical refresh and changed refresh, one shared link opens the current edition every time. The two refreshes together produce exactly one historical version.
- **SC-003** — A second member can repair a path and refresh an authenticated feed without obtaining the saved password or contacting the creator. All three creator-loss cases stop publication until takeover.
- **SC-004** — Across scheduled, manual, triggered and one-off trials, zero published files exceed the configured size and zero users exceed their configured daily transfer allowance, including simultaneous runs.
- **SC-005** — On opted-in instances, reduce the proportion of uploads over 50 MB repeating the same name in the same folder within 48 hours from approximately 11% to under 4%.

## Assumptions

- The PRD gives two outcomes for account deletion. G6’s stop-and-notify rule governs. A surviving shared folder requires explicit takeover, including by the owner. A deleted folder retires its feeds. An ordinary resume after manual pause preserves the creator.
- A trigger URL is a private, unguessable capability shared with eligible members and the configured build tool. Signing remains optional. Saved site credentials apply only to their original origin. A move to another origin requires fresh credentials or anonymous access. This also applies to redirects and trigger overrides.
- A missing usable filename prompts for a name. Feed creation uses keep-both for initial collisions. A conflicting subsequent rename fails safely. A temporary name renames the same file for that run; the next successful run restores the configured name. Deleting a feed through management keeps its last file.
- Schedule times use the creator’s selected time zone at setup, displayed to editors. Accounting days use the instance time zone. A budget skip does not count as a source failure. Raising the minimum interval suspends shorter schedules until edited to comply.
- Release 36 covers one-way retrieval of a single HTTP(S) file in the bundled Files app. Archive extraction, dated sibling files, file-list badges, descendant feed listings and directory mirroring are outside this release.
- Delivery depends on existing Files permissions, sharing, version history, background processing, notifications, Activity and admin audit. Evaluate SC-005 over the first full quarter after general availability, using the survey-era baseline definition.
