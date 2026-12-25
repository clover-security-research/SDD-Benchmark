<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout, feature directory `001-add-link-feeds`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Files PRD v0.7, 7 December 2026, for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Save a remote file directly (Priority: P1)

Jakob wants a subcontractor's drawing in the shared project folder without downloading it to his laptop.

**Why this priority**: A single import removes the manual round trip even for teams without feeds.

**Independent Test**: Import a known drawing twice, leaving Files during the second transfer.

**Acceptance Scenarios**:

1. **Given** Jakob can upload, **When** he chooses New → Add from link and pastes an allowed address, **Then** he sees a suggested name, can change it or sign in to the site, and can press Add.
2. **Given** the drawing already exists, **When** the transfer starts, **Then** a progress placeholder appears and completion produces a numbered copy and a notification even if Jakob leaves.
3. **Given** an inaccessible address or failed download, **When** validation or transfer fails, **Then** Jakob sees the reason immediately in the dialog or by notification respectively, and no partial file remains.

### User Story 2 - Keep one shared report current (Priority: P1)

A council analyst selects Keep this up to date and sets a daily delivery time.

**Why this priority**: Readers need a stable reference to the latest report and access to previous figures.

**Independent Test**: Share the first result, then deliver identical and changed reports on successive scheduled runs.

**Acceptance Scenarios**:

1. **Given** a supported folder, **When** the analyst creates a feed, **Then** it starts immediately and the Feeds tab shows its source host, creator, schedule and run status.
2. **Given** an existing report, **When** identical content arrives, **Then** its modification time and version count stay unchanged.
3. **Given** new content, **When** the refresh succeeds, **Then** the original share and favourite open the new report and the old report is available in version history.

### User Story 3 - Maintain a colleague's feed (Priority: P1)

Priya corrects an instrument's export path while its operator is away.

**Why this priority**: Teams must maintain deliveries without sharing passwords or silently inheriting responsibility.

**Independent Test**: Use two uploaders and a read-only recipient, then revoke the creator's Upload permission.

**Acceptance Scenarios**:

1. **Given** saved sign-in details, **When** Priya edits the path on the same site and runs the feed, **Then** it succeeds without revealing the password, and the original creator remains responsible.
2. **Given** a read-only recipient or public visitor, **When** they seek feed details or attempt changes, **Then** access is denied even with a known feed identifier.
3. **Given** the creator loses effective Upload access, **When** a run is pending, **Then** it cannot publish, members receive a pause notice, and Priya can resume to assume responsibility for future runs and usage.

### User Story 4 - Publish after a build (Priority: P2)

A release engineer copies a trigger URL so a build can deliver its own report without a Nextcloud account.

**Why this priority**: Builds finish at irregular times and can use different source paths.

**Independent Test**: Invoke a trigger with and without overrides, then enable signing and repeat with valid and missing signatures.

**Acceptance Scenarios**:

1. **Given** an active unsigned trigger feed, **When** a build supplies a source and name, **Then** the run is accepted immediately and the next empty request uses the saved settings.
2. **Given** signing is enabled, **When** a signature is missing or incorrect, **Then** no run starts and the caller receives an authentication failure. A correctly signed request succeeds.

### User Story 5 - Control and review transfers (Priority: P1)

An administrator permits specified internal suppliers and caps daily downloads.

**Why this priority**: Administrators need control over destinations, consumption and accountability before rollout.

**Independent Test**: Configure one internal domain and a small budget, run two competing imports, then inspect usage and audit history.

**Acceptance Scenarios**:

1. **Given** a permitted supplier, **When** it redirects outside the allowed internal hosts, **Then** the prohibited destination receives no request and the failure is recorded.
2. **Given** two downloads that together exceed one person's allowance, **When** they run concurrently, **Then** combined permitted transfers stay within budget, the affected person is notified and incomplete results are discarded.
3. **Given** feeds are disabled, **When** an existing feed becomes due, **Then** it cannot fetch or publish, one-off imports remain available under the master switch, and the setting change is auditable.

### Edge Cases

- A missing or understated size cannot bypass limits. Exactly the remaining allowance is permitted.
- A locked target, exhausted owner quota, interrupted transfer or conflicting rename leaves existing content intact and reports the cause.
- An overlapping run cannot overwrite a newer result with stale content. Deleting the target during a download prevents recreation.
- Losing one share while retaining Upload through another leaves the feed active. Restored access alone never restarts a paused feed.
- Invalid names, including paths outside the folder, are rejected. If neither source nor address suggests a usable name, require an explicit name.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and one-off imports

- **FR-01** Files MUST offer New → Add from link to signed-in owners and recipients with effective Upload permission, including custom Upload grants. Public share visitors, including uploaders, MUST have no import or feed management access.
- **FR-02** Files MUST check current permissions for each operation and again before background work and publication. Normal file access rules, locks, trash, versions and owner storage quota apply. Feed management alone grants no right to overwrite unrelated files.
- **FR-03** Accept only HTTP and HTTPS. Check addresses immediately on entry or edit and explain refused addresses with “This address can't be reached from Nextcloud”.
- **FR-04** Prefer an explicit filename, then the source's suggested download name, then the last address path component. Apply Files naming rules. For one-off conflicts use the first free numbered name starting at `name (2).ext`.
- **FR-05** Add MUST start a background transfer, show progress, notify the requester of success or failure with a reason, and remove temporary transfer details and sign-in information after completion.

#### Folder feeds

- **FR-06** Offer Keep this up to date in eligible ordinary folders. Hide and refuse feeds on Team folders and external mounts while allowing eligible one-off imports there.
- **FR-07** Create feed MUST start an immediate first run for every schedule. Offer hourly, daily at a time, weekly on a day and time, and When triggered. Enforce the configured minimum for recurring schedules. Run now and accepted triggers request immediate work independently of scheduled checks.
- **FR-08** The folder's Feeds tab MUST list its feeds by name with target, source host, schedule, creator, pause state, last run time, result and size, next due time where applicable, and a copyable trigger URL for triggered feeds.
- **FR-09** Every current member with Upload MUST be able to inspect, edit, pause, resume, delete and run every feed there. Pausing prevents all runs until resumed. Deleting a feed stops updates and retains its file.
- **FR-10** Fix the target name at creation using FR-04. Ignore later source naming changes. Allow explicit renames. Follow the folder across moves and renames and remove the feed when its file is deleted.
- **FR-11** Compare downloaded content with the last successful delivery. Leave identical content untouched. Replace changed content in place, preserving file identity, shares, bookmarks, favourites and open document references, with previous content available under normal version retention. Failed runs MUST leave the last successful comparison unchanged.
- **FR-12** Support anonymous sources, username and password, or bearer token. Protect saved credentials and signing secrets in storage. Show only sign-in type, “Saved — leave empty to keep” and signing status. Allow replacement or explicit removal. Never expose stored secrets in results, logs or notifications.
- **FR-13** Notify the creator of failed runs. After five consecutive failures pause and notify both creator and folder owner. Successful runs including unchanged results reset the count. Budget skips do not count as failures.
- **FR-14** Pause on creator disablement, deletion or loss of effective folder Upload. Notify current members with the feed name, reason and takeover instructions. The member who explicitly resumes such a feed becomes its creator. Ordinary edits, manual runs and other resumes retain the creator.

#### External triggers

- **FR-15** Only active When triggered feeds MUST accept account-free trigger submissions. Allow an empty request or optional source URL and filename for that run alone. Reject invalid values before accepting work. Acknowledge accepted work as queued, and report missing or paused feeds as unavailable without disclosing details.
- **FR-16** Signing MUST be optional under Advanced. When configured, require a valid signature covering the exact submitted content, including an empty submission. Reject missing or incorrect signatures before scheduling. Limit calls across callers to 30 per minute per feed and reject excess calls.

#### Administration and accountability

- **FR-17** Admin settings → Files → Add from link and feeds MUST provide a master switch and separate feed switch, both on for new and upgraded installations in 36. Disabling the master blocks both features. Apply current settings to outstanding work before transfer and publication.
- **FR-18** Allow public destinations and only explicitly approved private hosts. Accept one exact hostname or wildcard subdomain suffix per line, initially empty. A wildcard covers descendants only. Reject other non-public destinations. Check actual destinations on every connection, including size checks, overrides and up to five redirects. Refuse a sixth redirect. Respect instance proxy settings and keep unrelated outbound access policies unchanged.
- **FR-19** Refuse announced oversize downloads before transferring content and enforce actual size throughout. Default maximum is 2 GB, adjustable from 1 MB to 50 GB. Minimum recurring interval defaults to one hour and ranges from one hour to one week.
- **FR-20** Default daily allowance is 10 GB per person, with zero unlimited. Charge one-offs to the requester and every feed run to its current creator. Estimate from announced size, otherwise last size, otherwise zero. Skip and notify if the estimate exceeds the remaining budget. Enforce the ceiling across concurrent work, counting actual bytes including unchanged and interrupted transfers. Remove usage records older than seven days daily.
- **FR-21** Folder Activity MUST identify who added a link or created, edited, paused, resumed or deleted a feed. Show run results and identify the updated file, feed and creator to members.
- **FR-22** Administrative audit history MUST record settings and feed changes, actors and changed fields, recording sign-in changes only as “sign-in changed”. Record each run's feed or import identifier, source address with sensitive values removed, bytes, result and origin including manual actor or triggering client address.
- **FR-23** Only opted-in installations contribute aggregate counts of links, feeds by schedule and daily runs, median run size, unchanged share and large-file re-upload rate.

### Key Entities

- **Folder membership** ties a signed-in person to current Upload rights and distinguishes the storage owner from the person responsible for transfers.
- **Link import** represents a single request, destination, proposed name, requester and outcome.
- **Feed** connects one folder and target file to a creator, source, protected sign-in details, schedule, optional trigger signing, pause reason, failure count and last successful content.
- **Run** records one attempt, start reason, temporary overrides, timing, transferred size and outcome.
- **Transfer allowance** relates a person's daily consumption to instance limits and is independent of storage quota.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 pilot users submit a valid one-off import within one minute without local file handling or assistance.
- **SC-02** Across 20 alternating changed and unchanged deliveries, every original share opens the current file, every change preserves the previous version with retention enabled, and identical deliveries create zero versions.
- **SC-03** At least 9 of 10 pilot members correct a same-site path and verify a successful refresh without help from the creator or knowledge of the saved password.
- **SC-04** Under normal service availability, at least 95% of 100 scheduled deliveries begin within five minutes of their due time. All accepted manual and build requests show as queued immediately.
- **SC-05** In acceptance trials, zero transfers exceed configured allowances, contact unapproved private destinations or publish after loss of access. Reviewers can account for every attempted run without seeing secrets.
- **SC-06** Within the first full quarter after general availability, fewer than 4% of opted-in uploads over 50 MB repeat the same name in the same folder within 48 hours, down from approximately 11%.

## Assumptions

- Goal G6 governs the conflicting account-deletion descriptions. Surviving folders require explicit takeover after deletion, with no automatic reassignment. Resuming resets the failure streak.
- Saved sign-in applies only to the original scheme, host and port. A change of site requires fresh credentials or anonymous access. Redirects and temporary overrides to other sites receive no saved credentials.
- First delivery uses keep-both naming on conflict. A temporary name renames the same file for a changed delivery, reverting on the next changed delivery without an override. Identical deliveries never rename it. Later name conflicts fail safely.
- Use the displayed instance time zone for schedules and daily resets. A raised minimum suspends incompatible schedules until corrected. Independent feeds can progress concurrently and overlapping deliveries to one file run in request order.
- Existing Files sharing, background processing, notifications, Activity, audit and version services supply their normal capabilities. Pilot thresholds and measurement windows beyond the PRD's re-upload target are proposed validation benchmarks.
- Version 36 covers one-way retrieval of a single file. Archive extraction, separate dated copies, file badges, parent-folder aggregation, directory mirroring and other source protocols are out of scope.
