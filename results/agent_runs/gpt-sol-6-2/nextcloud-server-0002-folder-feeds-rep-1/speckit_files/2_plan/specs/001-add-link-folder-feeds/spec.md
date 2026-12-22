<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Add from Link and Folder Feeds

**Feature Branch** — Detached checkout

**Created** — 2026-12-08

**Status** — Draft

**Input** — Add from Link and Folder Feeds PRD, draft v0.7

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a file from a link (P1)

A folder member imports a report directly into Files and continues working while Nextcloud downloads it.

**Independent test** — Import a report into a writable folder containing a file of the same name.

1. **Given** a signed-in member with Upload permission, **when** they paste an eligible link, **then** Files checks the address and suggests a filename that they can override.
2. **Given** an existing file of that name, **when** the member submits the import, **then** Files shows pending progress and, on success, saves a separately named copy and notifies the member.
3. **Given** a rejected address, failed sign-in, or exceeded limit, **when** the import is attempted, **then** the member sees the reason and no partial file remains.

### User Story 2 - Keep a shared file current (P1)

A team subscribes to a report so everyone can keep using the same file.

**Independent test** — Create a scheduled feed and run it against successive copies of a report, including an identical copy.

1. **Given** an eligible folder and source, **when** a member creates a feed, **then** its first run starts in the background and the Feeds tab shows the schedule and next run.
2. **Given** an existing feed file, **when** the source changes, **then** the existing file is updated and its earlier content is available as a version. The same share link and favourite still identify the file.
3. **Given** a successful prior run, **when** the source returns identical content, **then** the file and its versions remain untouched.

### User Story 3 - Maintain a colleague's feed (P1)

A folder member fixes a feed while its creator is away.

**Independent test** — Use a second member account to edit and run an authenticated feed, then revoke the creator's Upload permission.

1. **Given** a feed with saved sign-in details, **when** another member changes its path on the same source and leaves sign-in fields empty, **then** the saved details are retained without being displayed and Run now uses the revised source.
2. **Given** a creator loses Upload permission, is disabled, or is deleted, **when** a run is due, **then** the feed is paused and members have been notified. An eligible member can resume it and assume responsibility. If the source then fails five consecutive times, it pauses again and notifies the new creator and folder owner.
3. **Given** a user without Upload permission or a public-link visitor, **when** they try to view or manage feeds, **then** access is denied.

### User Story 4 - Refresh a report from a build (P2)

A release engineer copies a trigger URL and configures a build to request a refresh on completion.

**Independent test** — With a triggered feed fixture, submit a request using the saved source and another with a permitted per-run artifact URL.

1. **Given** an active triggered feed and valid authorization, **when** the build requests a refresh, **then** it receives a queued acknowledgement and the run uses the supplied overrides or the saved defaults.
2. **Given** required signing and an invalid or missing signature, **when** a trigger request arrives, **then** it is rejected without scheduling a run.
3. **Given** an override returns a file under a new valid name, **when** the run succeeds, **then** the existing feed file retains its identity and the saved filename remains the default for later runs.

### User Story 5 - Control and review transfers (P1)

An administrator permits approved internal sources, limits how much users can fetch, and reviews results.

**Independent test** — Configure one approved internal host and small transfer limits, then attempt imports and feed runs across those boundaries.

1. **Given** an approved internal source and another internal source outside policy, **when** each is requested directly or through a redirect, **then** only the approved source is reachable.
2. **Given** a nearly exhausted budget, **when** concurrent transfers approach the remaining allowance, **then** accepted transfers collectively stay within it and the responsible account receives a budget notification for blocked work.
3. **Given** a completed, failed, unchanged, or skipped run, **when** the administrator reviews audit records, **then** its outcome and origin are visible and sensitive values are redacted.

### Edge Cases

- Missing or unsafe name suggestions fall back to a valid default. Explicit invalid names are rejected. A one-off import keeps both files on collision. A feed whose chosen name is occupied by another file reports a collision and preserves the existing files.
- If a source omits its size or reports it incorrectly, the same size and budget limits apply during transfer. Failed and interrupted runs leave the last good file intact.
- A queued run rechecks eligibility, pause state, and applicable limits before fetching or writing. Access revocation, feed deletion, or a policy change while a run is in progress prevents a disallowed write.
- Runs for different feeds can progress independently. Runs for the same feed are serialized, and schedule processing does not enqueue the same occurrence twice.
- If a requested storage operation is blocked by quota, locking, or file access rules, Files reports failure and retains the prior file.
- A folder move or rename preserves the feed. Deleting the tracked file or its containing folder removes the feed. Restoring a file from trash does not recreate a feed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Files MUST offer **New → Add from link** to signed-in users with Upload permission in the current folder. The same permission MUST be checked on submission. Public-link visitors are excluded, including visitors with upload rights.
- **FR-002** — Files MUST accept HTTP and HTTPS links, check address eligibility during entry, and suggest a filename from the source response's suggested download name, then the URL's final path segment. The member MUST be able to override it. A one-off name collision MUST use the standard keep-both naming convention.
- **FR-003** — Files MUST run downloads in the background, show a pending placeholder for one-off imports, and notify the requester on completion or failure with an actionable result.
- **FR-004** — Files MUST offer **Keep this up to date** in supported folders and allow hourly, daily at a chosen time, weekly on a chosen day and time, and trigger-only schedules. Creating a feed MUST queue its initial run. Scheduled runs MUST respect the configured minimum interval. Team folders and external storage mounts are excluded from feeds.
- **FR-005** — Each feed MUST maintain one file in the folder owner's storage and charge that owner's storage quota. Changed content MUST update the same file with a previous version under normal version retention. Identical content MUST leave existing file contents and version history untouched. Members MUST be able to change the configured filename by editing the feed. An authorized filename change MUST preserve the file identity.
- **FR-006** — Every signed-in folder member with current Upload permission MUST be able to list, edit, pause, resume, delete, and run any feed in that folder. The **Feeds** tab MUST show its display name, source host, schedule, last run time, result and size, next run where applicable, creator, and copyable trigger URL where applicable.
- **FR-007** — Imports and feeds MUST support no sign-in, username and password, or bearer token. Saved sign-in details and signing secrets MUST be encrypted at rest and withheld from management responses and screens after saving. The editor MUST be able to keep, replace, or clear saved sign-in details.
- **FR-008** — After five consecutive failed runs, a feed MUST pause and notify its creator and the folder owner. A successful run, including unchanged content, resets the failure streak. Runs skipped due to budget do not add to it and MUST notify the account charged for the transfer.
- **FR-009** — Loss of the creator's Upload permission, account disablement, or account removal MUST pause affected feeds and notify current folder members. An eligible member who resumes an access-paused feed becomes its creator for attribution and future transfer charges. Deleting the tracked file or its folder MUST remove the feed. A folder move or rename MUST preserve the feed even if its path differs across members' views.
- **FR-010** — Trigger-only feeds MUST provide a URL that allows an authorized external caller without a Nextcloud account to request a run immediately. A request can omit inputs or supply a source URL and filename for that run only. Folder members MUST be able to revoke and replace the trigger URL. An optional signing secret MUST require a valid body signature when configured. The trigger MUST distinguish queued, unavailable, unauthorized, invalid input, and rate-limited outcomes and accept at most 30 trigger calls per minute per feed. **Run now** MUST also be queued immediately.
- **FR-011** — Address policy MUST allow eligible public destinations and restrict private destinations to administrator-approved exact hostnames or wildcard subdomains. The policy MUST apply to the effective destination of every request, including preliminary checks, trigger overrides, and each redirect, under current configuration. Requests MUST follow at most five redirects, respect the instance proxy, and protect saved sign-in from disclosure to a different origin.
- **FR-012** — The administrator MUST be able to disable both features with a master switch or disable feeds alone. Other settings MUST include an internal host list (empty by default), maximum file size (2 GB default, configurable from 1 MB to 50 GB), daily per-person transfer budget (10 GB default, zero means unlimited), and minimum scheduled interval (one hour default, configurable up to one week). Internal host approval applies only to this feature.
- **FR-013** — Transfers MUST reject an announced oversize file before downloading its body and enforce actual size and remaining budget throughout the transfer, including across concurrent runs. Transfer charges MUST count actual downloaded bytes, including failed or unchanged transfers, toward the submitting member for one-off imports and toward the creator for feed runs. Budget exhaustion MUST leave no partial file.
- **FR-014** — Folder Activity MUST show imports, feed changes with their actor, run outcomes, and file updates attributed to the feed and creator. Admin audit MUST capture setting changes, feed lifecycle changes, edited field names, and every run with the feed identity, redacted source URL, bytes, outcome, and initiation method, including the initiating member for manual runs or caller IP for triggers. Notifications MUST cover one-off success, failure, pauses and budget exhaustion.
- **FR-015** — Opt-in telemetry MUST count imports, feeds by schedule, runs per day, median run size, unchanged-run share, and the large-file re-upload rate. Collected metrics MUST exclude credentials, trigger URLs, and source URLs.
- **FR-016** — Both features MUST be enabled by default for new and upgraded Nextcloud 36 instances. The PRD targets a design-partner beta on 14 January 2027 and general availability with 36.0.0.

### Key Entities

- **Folder member** — An authenticated user with current Upload permission on a folder. The creator is the member accountable for the feed's runs.
- **Feed** — A folder-linked subscription with a display name, source, saved sign-in, schedule, status, creator, tracked file, last-run summary, and trigger authorization when applicable.
- **Run** — A background import or refresh with an initiator, effective source and filename, result, and downloaded bytes.
- **Tracked file** — A normal Files item with stable identity and ordinary version, trash, locking, access, and quota behavior.
- **Transfer allowance** — The daily usage and remaining budget for a person across one-off imports and feeds they created.
- **Administrator policy** — Feature availability, internal host permissions, transfer limits, and scheduling minimum.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 9 of 10 design-partner participants import a provided file on their first attempt in under two minutes of active interaction, excluding background transfer time.
- **SC-002** — Across three refreshes with changed, unchanged, and changed source content, the original share link opens the latest file after each refresh and exactly two prior versions are available with versioning enabled.
- **SC-003** — In each of three creator lifecycle cases (lost Upload permission, disabled account, deleted account), zero subsequent scheduled or triggered transfers publish content until an eligible member resumes the feed.
- **SC-004** — In an administrator acceptance test covering unknown size, parallel transfers, and redirects, zero files exceed the configured size limit, zero users exceed their configured daily budget, and zero requests reach unapproved private destinations.
- **SC-005** — In opt-in telemetry after general availability, reduce the share of uploads over 50 MB that repeat the same filename in the same folder within 48 hours from about 11% to under 4%.

## Assumptions

- Nextcloud 36 covers the authenticated Files experience and external triggers. Archive unpacking, separate dated file retention, file-list badges, ancestor-folder feed aggregation, website mirroring, and two-way sync are outside this release.
- The PRD's goal of stopping feeds after creator removal takes precedence over automatic reassignment in its system design. An eligible member explicitly takes over, including the folder owner. Manual and triggered runs are subject to the same creator checks as scheduled runs.
- Trigger URLs are revocable, unguessable bearer capabilities, including when signing is disabled. Authorized folder members can replace a trigger URL. A per-run URL override must pass current address policy and stay within the saved source origin. Saved source credentials remain scoped to their original origin. Changing the saved origin on a credentialed feed requires explicit replacement or clearing of its sign-in details.
- A trigger filename override renames the same tracked file for that run. A later successful run without an override returns it to the configured filename, even when content is unchanged. Feed deletion leaves a previously downloaded file in place unless the deletion was initiated by removing that file or its folder.
- Schedules use the time zone selected at configuration, defaulting to the creator's time zone. A local time skipped by a clock change runs at the next valid local time. A repeated local time runs once. The budget resets at midnight in the instance time zone. Usage records are kept for seven days.
- An administrator's higher minimum interval blocks schedules below that interval, including existing schedules until edited. Manual and trigger requests remain governed by run eligibility, transfer limits, and trigger rate limits.
- Existing Files sharing, notifications, Activity, admin auditing, and version retention are dependencies. The acceptance test for preserved versions requires versioning to be available. The illustrative PRD command, endpoint shapes, persistence model, and job layout are planning inputs.
