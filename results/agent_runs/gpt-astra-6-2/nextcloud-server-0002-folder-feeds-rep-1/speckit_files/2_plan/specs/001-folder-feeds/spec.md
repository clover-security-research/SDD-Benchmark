<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft

**Input**: Files PRD v0.7, 7 December 2026. Target release 36.0.0, with design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring a remote file into a folder (Priority: P1)

Jakob pastes a subcontractor's drawing link in the current folder and gets on with his work while Nextcloud retrieves it.

**Why this priority**: A single import removes the download-to-laptop and upload round trip.

**Independent Test**: Import a known PDF into a writable folder, leave Files, then open the completed drawing from the folder.

**Acceptance Scenarios**:

1. **Given** an approved source and Upload permission, **when** Jakob chooses New → Add from link, **then** he sees a suggested name, can change it, and sees progress after pressing Add.
2. **Given** an existing drawing of the same name, **when** the transfer succeeds, **then** both drawings remain and Jakob receives a completion notification.
3. **Given** a failed download, **when** Jakob returns, **then** his notification explains the failure and no incomplete drawing appears.

### User Story 2 - Keep one shared report current (Priority: P1)

A report owner selects Keep this up to date and chooses when the folder should fetch the next issue.

**Why this priority**: Readers need one lasting reference and access to earlier editions.

**Independent Test**: Bookmark the first report, change the source, then run the feed twice.

**Acceptance Scenarios**:

1. **Given** a new scheduled feed, **when** it is saved, **then** the first run starts immediately and the sidebar shows its next scheduled run.
2. **Given** changed content, **when** the next run completes, **then** the bookmark opens the new edition and the previous edition is available in Versions.
3. **Given** identical content, **when** the feed runs again, **then** the sidebar records an unchanged result and the file's modification time and version history stay the same.

### User Story 3 - Maintain a colleague's feed (Priority: P2)

Priya can correct the instrument export path and run the feed while its creator is away.

**Why this priority**: Teams can repair a source without knowing its saved password.

**Independent Test**: Use two signed-in members sharing a folder and an instrument requiring sign-in.

**Acceptance Scenarios**:

1. **Given** an existing feed, **when** Priya changes the path on the same site and leaves sign-in fields empty, **then** Run now retrieves the new export and the saved password remains hidden.
2. **Given** a creator whose Upload permission is revoked, **when** a run is due, **then** the feed stays paused and folder members are notified. When Priya resumes it, she becomes responsible for subsequent runs.
3. **Given** four successive failures, **when** a fifth run fails, **then** the feed pauses and both creator and folder owner receive notice.

### User Story 4 - Publish the latest build report (Priority: P2)

A release engineer copies the feed's trigger URL into a pipeline so each build can publish its own report.

**Why this priority**: Completion of a build is a better publication time than a fixed hour.

**Independent Test**: Call a triggered feed once with a build-specific URL and again with an empty body.

**Acceptance Scenarios**:

1. **Given** a live trigger URL, **when** the pipeline requests a run, **then** it receives a queued acknowledgement without a Nextcloud login. The first request uses its override and the second uses the saved settings.
2. **Given** a feed configured for signing, **when** the signature is missing or incorrect, **then** the call is refused and no run starts.

### User Story 5 - Control transfers and trace a change (Priority: P1)

An administrator permits subcontractor sites, sets transfer limits and can explain how a drawing arrived.

**Why this priority**: Internal access and download ceilings are prerequisites for partner deployments.

**Independent Test**: Approve one site, set a small daily budget, and compare two members' imports and the resulting audit records.

**Acceptance Scenarios**:

1. **Given** an approved internal site and an unlisted internal site, **when** a member submits each address, **then** only the approved site is eligible.
2. **Given** a transfer that would exceed the creator's remaining budget, **when** the feed is triggered by a colleague, **then** the run is skipped, the creator is notified and the colleague's allowance is untouched.
3. **Given** a completed run, **when** an administrator inspects the audit log, **then** they can identify its source, initiator, volume and result.

### Edge Cases

- A missing or understated source size cannot make a transfer exceed the daily allowance or publish an oversized file. Concurrent transfers share the same person's remaining allowance.
- A blocked redirect, full destination, file lock or permission loss before publication leaves the last complete file intact. Different feeds can make progress concurrently. Overlapping runs of one feed preserve one consistent file and version history.
- Validate suggested and supplied names as single file names under ordinary Files rules. Ask for a name if neither the source nor its address supplies a usable one. Never replace an unrelated file on creation or rename.
- Recheck eligibility for queued work if an administrator changes policy, a member loses access, the creator is disabled, or the feed is paused or deleted.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Offer Add from link in every folder where a signed-in user has Upload permission. Check current effective access for every operation. Public link visitors, including upload-enabled visitors, cannot import links or manage feeds. Hide Keep this up to date in Team folders and external mounts and reject feed creation there.
- **FR-002** — Check HTTP and HTTPS addresses on entry, creation and edit. Suggest the response's Content-Disposition filename, then the last URL path segment. Accept a user override. For a one-off collision choose the first free numbered name starting at `name (2).ext`.
- **FR-003** — Show a progress placeholder during background import and notify the requester of success or failure. A completed one-off import leaves an ordinary file and no recurring feed.
- **FR-004** — Permit hourly, daily at a time, weekly on a day and time, and trigger-only schedules. Enforce the administrator's minimum scheduled interval. Queue the first run immediately for every schedule. Check for due runs at least every five minutes while background processing is operational. Run now and triggers enter the queue immediately.
- **FR-005** — Keep one identified file per feed. Changed bytes replace its contents in place and preserve the previous version, shares, favourites and references from open Office documents. Equal bytes leave it untouched. Fix the initial name using FR-002. Allow a member to edit that name.
- **FR-006** — In the current folder's Feeds tab, every member with Upload can list, edit, pause, resume, delete or run any feed. Show name, source host, schedule, creator, last run time, result and size, next run when applicable, and a copyable trigger URL for trigger-only feeds. Provide the same access checks and actions for signed-in Files integrations.
- **FR-007** — Support no sign-in, username and password (Basic), or bearer token. Protect stored source credentials and signing secrets. Show only sign-in type and whether signing is configured. Display “Saved — leave empty to keep” on edit. Accept replacement credentials or explicit removal.
- **FR-008** — Accept a POST to a trigger-only feed's private trigger URL without a user session. An empty body selects the saved source and name. Optional JSON fields `url` and `name` apply to one run only. Accept at most 30 calls per minute per feed across callers. A queued request returns 202 with `{"run":"queued"}`. Missing or paused feeds return 404. Invalid input and rate-limited requests enqueue nothing.
- **FR-009** — Signing is optional. When configured, require `X-Nextcloud-Signature` equal to `sha256=` followed by the hexadecimal HMAC-SHA256 of the exact request body using the feed's signing secret. Missing or invalid signatures return 401 without queueing.
- **FR-010** — Pause after five consecutive failed runs. Notify the creator and folder owner. A successful or unchanged run clears the failure streak. Notify the creator of run failures and budget skips.
- **FR-011** — Pause when the creator loses effective Upload access, is disabled or is deleted. Tell folder members why the feed paused and that resuming takes it over. Only an eligible member can resume. Resuming after loss of creator eligibility transfers responsibility and future transfer charges to that member.
- **FR-012** — Follow the folder through moves and renames, including different names in recipients' own views. Deleting the target file deletes its feed. Apply ordinary Files quota, locking, access control, versioning and trash rules. Files in shared folders count against the folder owner's storage quota.
- **FR-013** — Permit public destinations and explicitly approved private hosts only. Accept exact host names and wildcard subdomain suffixes, one per line. Apply current policy to the actual destination for previews, runs, overrides and each of at most five redirects. Refuse disallowed destinations with “This address can't be reached from Nextcloud”. Respect instance proxy settings without broadening internal access for other outbound traffic.
- **FR-014** — In Admin settings → Files, default both the master switch and feed switch to on for new and upgraded instances. The master switch disables both features. The feed switch disables recurring and triggered work independently of one-off imports. Default internal hosts to empty, maximum size to 2 GB (range 1 MB–50 GB), daily transfer per person to 10 GB (0 unlimited), and minimum interval to one hour (range one hour–one week).
- **FR-015** — Refuse an announced size above the maximum before downloading. Check daily usage against announced size, else last known size, else zero. Charge actual downloaded bytes, including unchanged content, to the one-off requester or feed creator regardless of who starts the run. Enforce both ceilings during transfers. Remove daily usage records older than seven days in daily cleanup.
- **FR-016** — Show folder members an Activity entry for a link added and for feed creation, edit, pause, resume and deletion, identifying the actor. Identify the feed, file and creator on file updates. Make run outcomes visible to members.
- **FR-017** — Audit settings and feed changes, including changed field names and “sign-in changed”. For every run record feed ID, source URL with secrets redacted, bytes, result and initiation method, including the manual caller or triggering client IP. Keep credentials, trigger capabilities and signing secrets out of logs and telemetry.
- **FR-018** — With telemetry enabled, measure links added, feeds by schedule, daily runs, median run size, unchanged share and large-file re-upload rate. Collection is opt-in.

### Key Entities

- **Folder and member** — The destination, its storage owner and signed-in people whose current permissions allow uploads.
- **Feed** — A folder's named source, creator, target file, schedule, protected sign-in and trigger settings, pause state, failure streak and latest run summary.
- **Run** — One retrieval with an initiator, effective source and target name, transferred size, content comparison and outcome.
- **Daily usage** — Downloaded bytes attributable to one person for a day, shared across their imports and feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Each design partner can complete its Appendix A workflow in acceptance testing. The importer completes a transfer from one Files dialog with zero local save or upload steps.
- **SC-002** — Across one changed and one unchanged refresh, the same shared link opens the latest report and exactly one previous edition is added.
- **SC-003** — A second folder member can repair and run a same-site authenticated feed without contacting its creator or re-entering the password. After creator access is lost, zero queued or new runs publish until takeover.
- **SC-004** — In boundary tests, zero unapproved private destinations receive requests and zero completed transfers exceed either configured ceiling, including simultaneous imports.
- **SC-005** — On opted-in instances, reduce the share of uploads over 50 MB that repeat a filename in the same folder within 48 hours from approximately 11% to under 4%, using the same measure before and after rollout.

## Assumptions

- The PRD gives conflicting outcomes for creator deletion. G6 takes precedence over automatic handover. Pause and invite explicit takeover in surviving folders. Ordinary deletion of a folder removes its feeds. Resuming a manually paused feed retains an eligible creator.
- Possession of a trigger URL authorizes unsigned calls, so its copyable address includes an unguessable capability. Signing remains optional. Saved credentials belong to their original origin (scheme, host and port). Same-origin path edits retain them. A different origin requires its own credentials or anonymous access, including on redirects and trigger overrides.
- For an override name, rename the same target for that publication. The next run without an override uses the configured name again. At first publication use keep-both naming for an occupied target. Later name collisions fail without disturbing either file. Deleting a feed alone leaves its file available.
- Interpret daily and weekly times in the zone shown when configuring the feed. Use the instance's calendar day for daily budgets. A budget skip is distinct from a source failure and does not advance the failure streak.
- Release 36 covers one-way HTTP(S) retrieval of one file per feed. Archive extraction, separate dated copies, website or directory mirroring, file-list badges and parent-folder aggregation are outside this release.
- Delivery depends on existing background processing, Files sharing and permissions, Versions, Activity, Notifications and admin audit facilities. The user-visible version history assumes Versions is enabled and follows its retention policy.
