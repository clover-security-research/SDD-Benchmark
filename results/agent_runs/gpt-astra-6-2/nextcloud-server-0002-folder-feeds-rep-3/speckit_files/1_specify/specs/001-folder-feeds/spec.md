<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Files product requirements, draft v0.7, 7 December 2026. Target release is Nextcloud 36, with design-partner beta from 14 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a drawing into the current folder (Priority: P1)

Jakob wants to place a subcontractor's drawing in Files without first saving a copy on his laptop.

**Why this priority**: A single import solves the round trip even for teams that never schedule a refresh.

**Independent Test**: Import a named PDF into a shared folder, close Files, then follow the completion notification and compare its contents with the source.

**Acceptance Scenarios**:

1. **Given** Upload permission, **when** Jakob pastes an allowed address into New → Add from link, **then** he sees a suggested name, can supply sign-in details and can change the name before choosing Add.
2. **Given** an existing drawing with that name, **when** the transfer finishes, **then** both drawings are accessible and the notification identifies the new one.
3. **Given** a private host outside the administrator's list, **when** Jakob enters its URL, **then** the dialog tells him the address cannot be reached from Nextcloud and prevents submission.

### User Story 2 - Keep one shared report current (Priority: P1)

A project lead wants colleagues to open the same shared report each morning and still be able to recover yesterday's edition.

**Why this priority**: Stable file identity is the reason to create a feed instead of repeating an import.

**Independent Test**: Create a daily feed, share its first file, then run it once with identical content and once with revised content.

**Acceptance Scenarios**:

1. **Given** an eligible folder, **when** the lead chooses Keep this up to date and creates the feed, **then** the first run starts immediately and the sidebar shows the schedule and next run.
2. **Given** unchanged bytes, **when** the feed runs, **then** only run history changes. **Given** revised bytes, **when** the run succeeds, **then** the same share and favourite open the revision and the prior content is available as a version.

### User Story 3 - Maintain a colleague's feed (Priority: P2)

Priya needs to correct an instrument's export path while its feed creator is away.

**Why this priority**: A shared folder needs continuity when its original maintainer is unavailable or leaves.

**Independent Test**: As a second uploading member, edit the path of a working feed, run it, revoke the creator's Upload permission and resume as the second member.

**Acceptance Scenarios**:

1. **Given** saved sign-in details, **when** Priya edits the path on the same site and leaves sign-in fields empty, **then** Run now uses the saved sign-in and the sidebar reports the result.
2. **Given** loss of the creator's access, **when** a run is due, **then** the feed is paused, members are told why and no file changes. **When** Priya resumes, **then** the sidebar identifies her as creator and subsequent transfers use her budget.

### User Story 4 - Publish a build report (Priority: P2)

A release engineer wants a pipeline to signal when an artefact is ready without using a Nextcloud account.

**Why this priority**: A build can publish immediately even when its completion time and report URL vary.

**Independent Test**: Copy a trigger URL, submit a build-specific source and name, then trigger again with the saved defaults.

**Acceptance Scenarios**:

1. **Given** an active trigger-only feed, **when** the pipeline submits an accepted request, **then** the run is queued immediately and its overrides leave the saved settings intact.
2. **Given** a signing secret, **when** a request has a missing or incorrect signature, **then** the caller receives an authentication failure and no run is queued.

### User Story 5 - Control and account for transfers (Priority: P1)

An administrator needs to admit approved internal sources, cap consumption and trace the origin of a file.

**Why this priority**: These controls apply from the first import on an enabled instance.

**Independent Test**: Admit one internal host, configure a small budget, run two imports that together exceed it and inspect the recipient notifications and audit trail.

**Acceptance Scenarios**:

1. **Given** an approved internal host, **when** a member imports within the limits, **then** the file arrives and unrelated internal hosts remain inaccessible.
2. **Given** insufficient remaining budget for a known-size transfer, **when** it is requested, **then** it is skipped before downloading and the responsible person receives a budget notification.
3. **Given** a master switch turned off after work was queued, **when** that work comes due, **then** it cannot fetch or publish and the administrator can see the setting change in the audit log.

### Edge Cases

- A source omits or understates its size. Stop at the applicable limit, account for transferred bytes and preserve the last complete file.
- A redirect, edited address or build-specific URL changes the destination. Check each destination against current policy and withhold existing credentials from other origins.
- A folder moves while a job is waiting. Follow its identity and check current rights before publishing. A deleted target cannot be recreated by a stale run.
- Overlapping runs must preserve one complete file, an ordered version history and the shared budget. A slow transfer for one feed must allow unrelated feeds to progress.
- A source supplies a path or unusable name. Accept only a valid single Files filename and prompt for a name if none can be suggested. A collision with an unrelated file must never overwrite it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Files must offer Add from link to authenticated users with effective Upload permission in the current folder. Public share visitors, including upload-capable visitors, cannot use imports or feed management. Apply these checks to direct requests as well as Files controls.
- **FR-002** Accept HTTP and HTTPS only. Suggest the response's Content-Disposition filename, falling back to the URL's final path segment. An explicit valid name takes precedence. On a one-off collision, use the first available numbered sibling starting with `name (2).ext`.
- **FR-003** Show a progress placeholder, complete the transfer in the background and notify the requester of success or the reason for failure. Remove transient import state after completion.
- **FR-004** Offer hourly, daily at a time, weekly on a day and time, and When triggered. Enforce the administrator's minimum scheduled interval. Start the first run immediately for every schedule. Hide Keep this up to date and reject feed creation in Team folders and external mounts. Eligible one-off imports remain available there.
- **FR-005** Bind each feed to one folder and one output file. Keep its name across source filename changes. Allow members to edit that name. Changed content replaces the file in place with the previous content available through Versions. Identical content leaves its timestamps, content and versions untouched. Existing shares, favourites and open Office document references retain their target.
- **FR-006** All authenticated uploading members may list, edit, pause, resume, delete and run any feed in that folder. Show name, source host, creator, schedule, last run time, result and size, next run when applicable, and a copyable trigger URL for trigger-only feeds. Run now queues work immediately.
- **FR-007** Support no sign-in, username/password (Basic), or bearer token. Keep stored secrets encrypted and never return their values. Show “Saved — leave empty to keep”. Members can replace credentials or explicitly clear them. Only send a saved credential to its approved source origin.
- **FR-008** A trigger-only feed accepts a POST to its copyable URL without a user session. An empty body uses the saved URL and name. Optional JSON fields `url` and `name` apply only to that run. Accept at most 30 calls per minute per feed across callers. Return 202 with a queued result on acceptance, 404 for a missing or paused feed, and 401 for a missing or invalid required signature. Rejected calls enqueue nothing.
- **FR-009** Members can set an optional signing secret. When set, require X-Nextcloud-Signature containing `sha256=` followed by the hexadecimal HMAC-SHA256 of the exact request body using that secret. Reveal only whether signing is configured.
- **FR-010** Validate addresses during entry and edits, and enforce current policy for each connection including overrides and every redirect (maximum five hops). Permit public destinations and explicitly approved private hosts only. Respect the instance proxy, identify the Nextcloud server crawler and allow 30 seconds to connect without a fixed total download duration. Feed-specific approvals must leave global outbound policy intact.
- **FR-011** Check announced size before downloading. Enforce the maximum file size and remaining daily budget throughout transfers, including parallel transfers and unknown lengths. Estimate budget needs from announced size, otherwise the feed's last size, otherwise zero. Charge actual bytes including unchanged downloads to the creator, or the requester for one-offs. Skip a run whose estimate exceeds the remaining budget and notify that person. Discard daily usage records older than seven days during daily cleanup.
- **FR-012** Use the destination owner's storage and quota. Enforce Files access controls and locking, including at write time. Files participate in normal versioning and trash handling. Jobs can run while the creator is offline. Folder moves or renames preserve feeds. Deleting the output file deletes its feed.
- **FR-013** Notify the responsible creator on run failure. Five consecutive failed runs pause the feed and notify creator and folder owner. A successful run, including unchanged content, resets the streak. Paused feeds accept no runs.
- **FR-014** Loss of effective Upload permission, account disablement or deletion pauses the creator's feeds in surviving folders, including queued work. Tell remaining folder members which feed paused, why and how to take it over. An eligible member who explicitly resumes such a feed becomes its accountable creator.
- **FR-015** In Admin settings → Files, provide master and feed-only switches, both on by default for new and upgraded 36.0.0 instances. Disabling feeds leaves one-offs available when the master switch is on. Support exact internal hostnames and wildcard subdomains (empty list by default), maximum file size (2 GB default, 1 MB–50 GB), daily budget per person (10 GB default, zero unlimited), and minimum interval (one hour default, one hour–one week).
- **FR-016** Folder Activity must show link additions, feed creation, edits, pauses, resumes and deletion with the actor. Attribute file updates to the feed and its creator. Audit setting and feed changes, changed field names and every run's feed identifier, source URL, bytes, result and initiation method, including manual actor or trigger client IP. Redact secret values, including credentials in URLs, and describe credential updates as “sign-in changed”.
- **FR-017** Opt-in telemetry must measure links added, feeds by schedule, daily runs, median run size, unchanged-run share and the large-file re-upload rate. Opted-out instances contribute no measurements.

### Key Entities

- **Folder member** — owner or signed-in share recipient with effective Upload permission. Folder ownership determines storage and quota. Feed creation or explicit takeover determines transfer accountability.
- **Folder feed** — a named association between a folder, a source and one output file, with a creator, schedule, sign-in choice, optional signing secret, pause state and latest run details.
- **Run** — a single import or refresh, its initiator, effective source and output name, time, bytes and outcome. A one-off import has no recurring schedule.
- **Daily transfer usage** — downloaded bytes for one responsible person on one budget day, shared across their imports and feeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta acceptance, a representative from each of the four design partners can import a file into an eligible folder in one Files workflow without a local download or upload.
- **SC-002** Across a first fetch, an unchanged fetch and a revised fetch, one shared link opens the current file every time. The unchanged fetch adds zero versions and the revision preserves the prior content.
- **SC-003** A second folder member can repair a same-site path and refresh the file while the creator is offline, without learning or re-entering the saved password.
- **SC-004** In acceptance tests, every over-budget or over-size transfer leaves zero partial files visible, and every run attempted after loss of creator access produces zero file changes until explicit takeover.
- **SC-005** In opted-in instances, reduce the share of uploads over 50 MB that repeat the same filename in the same folder within 48 hours from approximately 11% to under 4%, comparing equivalent reporting periods before and after rollout.

## Assumptions

- G6 requires an accountable person to accept a feed. On account deletion in a surviving folder, pause and offer takeover as in FR-014. This resolves the conflict with the PRD's automatic handoff to the folder owner. Ordinary manual pause/resume preserves the creator.
- A trigger URL is a confidential, unguessable capability shared with uploading members. Signing remains optional. Changing source origin requires fresh credentials or unauthenticated access. Address classifications made during setup remain subject to current policy at run time.
- A trigger name temporarily renames the same output file when changed content is published. The next changed run uses its own effective name. A rename collision fails safely. The first feed file uses the one-off keep-both convention and adopts the resulting name. Deleting a feed through its controls retains the last published file.
- Scheduled times follow the creator's selected time zone at setup. Daily transfer usage follows the instance calendar day. Budget skips do not count as source failures. A raised minimum interval suppresses schedules that no longer qualify until edited.
- Release 36 covers one-way retrieval of one file. Archive extraction, separate dated outputs, file-list badges, recursive listings from parent folders, directory mirrors and additional source protocols are outside scope. The Feeds tab lists only the current folder.
- Background execution, ordinary Files permissions, Versions, Activity, Notifications, quota enforcement and admin auditing are existing Nextcloud services. Beta task completion is a proposed acceptance measure. The PRD supplies the re-upload baseline and target.
