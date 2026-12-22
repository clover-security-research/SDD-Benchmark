<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Add from Link and Folder Feeds

**Feature Branch** — Detached checkout

**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Add from Link and Folder Feeds PRD v0.7, targeting Nextcloud 36.

## User Scenarios & Testing

### User Story 1 - Import a file from a link (Priority: P1)

A folder member pastes a download link and continues working while Files imports it into the current folder.

**Why this priority** — This removes the manual download and upload round trip.

**Independent Test** — Import a public document into a writable folder that already has a file with the suggested name.

1. **Given** an eligible folder and an accepted link, **when** the member submits the dialog, **then** a progress placeholder appears and the member receives a completion notification.
2. **Given** a duplicate destination name, **when** the import completes, **then** both files remain and the new file uses the normal keep-both suffix.
3. **Given** a refused address, oversized source, or failed transfer, **when** the import is attempted, **then** the member sees the reason and no incomplete file is published.

### User Story 2 - Keep one shared file current (Priority: P1)

A team member creates a feed and colleagues keep using the same shared file as new content arrives.

**Why this priority** — Recurring reports and artefacts stay available through existing links.

**Independent Test** — Create a scheduled feed with a controlled source, share its file, and run it with changed and unchanged content.

1. **Given** an eligible folder, **when** a member creates a feed, **then** its first run starts in the background and the Feeds tab shows the outcome and next scheduled run.
2. **Given** an existing feed file, **when** the remote content changes, **then** the existing file receives the update and its prior content is available through ordinary version history.
3. **Given** identical content and no rename request, **when** the feed runs again, **then** the file and version history remain unchanged.

### User Story 3 - Maintain and take over a team feed (Priority: P2)

A colleague updates a feed when its source moves or takes over when the creator leaves.

**Why this priority** — The team can maintain its reports while retaining clear responsibility for each feed.

**Independent Test** — Share a folder with two upload-capable accounts, create a feed with one, and manage it with the other.

1. **Given** an authenticated feed, **when** a colleague edits the path on the same source and leaves the credential fields blank, **then** the next run uses the saved sign-in details without exposing them.
2. **Given** a creator who loses Upload permission or whose account is disabled or deleted, **when** the feed would next run, **then** it is paused, members are notified, and an eligible member can resume it under their own account.
3. **Given** a feed with four consecutive failures, **when** another run fails, **then** the feed pauses and its creator and folder owner are notified.

### User Story 4 - Refresh a file when a build finishes (Priority: P2)

A release engineer uses a copied trigger URL to refresh the current artefact from an external build system.

**Why this priority** — Builds can publish updates without a Nextcloud user session.

**Independent Test** — Trigger a feed from an external tool, first using its saved URL and then an authorised one-run override.

1. **Given** an active trigger feed, **when** a valid request arrives, **then** the caller receives an immediate queue acknowledgement and the feed runs in the background.
2. **Given** authorised URL and name overrides, **when** the run succeeds, **then** the managed file reflects the overrides and the saved defaults remain available for subsequent runs.
3. **Given** a signed feed, **when** a request has a missing or invalid signature, **then** it is rejected without queuing work.

### User Story 5 - Control and review outbound transfers (Priority: P2)

An admin permits approved internal sources, limits transfers, and reviews what ran.

**Why this priority** — Teams can use internal sources while admins control reachability and resource consumption.

**Independent Test** — Configure an approved internal source and a small transfer budget, then compare allowed, denied and budget-limited runs.

1. **Given** approved and unapproved internal destinations, **when** a member tries each, **then** only the approved destination is contacted.
2. **Given** concurrent downloads close to a person's daily limit, **when** they run, **then** their combined counted bytes stay within the limit and the person is told when it prevents completion.
3. **Given** a change to settings, a feed edit and a triggered run, **when** the admin reviews the audit log, **then** each event is attributable and credentials are absent.

### Edge Cases

- An unavailable or misleading source size still results in enforcement of the file size and remaining budget during transfer. Interrupted transfers leave the last successful file intact.
- A destination can change after a link is saved or during a redirect. Apply the current address policy before contacting each destination.
- A feed rename that collides with an unrelated file fails without modifying either file. A manually moved or renamed folder retains its feeds.
- Deleting the managed file removes its feed and prevents pending runs from recreating it. Deleting only the feed leaves the downloaded file and versions.
- Work queued before a permission change, pause, deletion or switch-off is subject to the current state before fetching and again before publishing. Overlapping runs for the same feed cannot race to publish.
- Public share visitors cannot use either feature even with public Upload permission. On Team folders or external storage mounts, eligible signed-in users can import one-off links and the feed option is hidden.

## Requirements

### Functional Requirements

- **FR-001** — Files MUST offer **New → Add from link** to signed-in users with Upload permission in the current folder. Creation, viewing and management of feeds MUST require current Upload permission on the target folder. All eligible members can list, edit, pause, resume, delete and manually run every feed there.
- **FR-002** — The dialog MUST validate HTTP(S) addresses promptly and suggest the filename from the source's download filename header, then the final URL path segment, then a safe fallback. Users can override it. Treat all names as single filenames and reject invalid overrides. One-off imports MUST use Files' normal keep-both naming on collisions.
- **FR-003** — One-off transfers MUST run in the background, show a progress placeholder and notify the requester of success or failure. Successful files MUST be ordinary files in the destination folder.
- **FR-004** — Feeds MUST support hourly, daily at a selected time, weekly at a selected day and time, and on-demand trigger schedules. The first run starts immediately. Recurring schedules MUST respect the admin minimum interval. **Run now** and accepted triggers queue work immediately.
- **FR-005** — The folder's **Feeds** tab MUST show each feed's display name, source host, schedule, pause state, creator, last run time, result and size, and next run if scheduled. Trigger feeds MUST have a copyable trigger URL available to eligible members.
- **FR-006** — A feed MUST manage one file with a saved filename established at creation. Changed bytes update the existing file in place and preserve its identity, existing links, favourites and ordinary version history. Identical bytes leave content and version history intact. An authorised rename preserves file identity even when content is unchanged.
- **FR-007** — Sources MUST support no credentials, HTTP Basic username and password, or a bearer token. Saved credentials and signing secrets MUST be encrypted at rest and never disclosed through the interface, management responses or logs. Editors can keep, replace or clear saved credentials. Credential reuse requires the same source origin and an encrypted connection. Changing to a different origin requires explicit reselection of sign-in details. Redirects and run overrides MUST observe the same credential boundary.
- **FR-008** — Active trigger feeds MUST accept a POST using an unguessable, revocable trigger URL. A valid request with an empty body uses saved defaults. An optional JSON body can override the source URL and filename for one run. Source URL overrides MUST require signing and meet current source and credential policies. For signed feeds validate the HMAC-SHA256 signature over the raw request body. Invalid or missing required signatures receive 401, unavailable feeds receive 404 and accepted requests receive 202. Reject malformed requests and enforce 30 calls per minute per feed across callers.
- **FR-009** — Public destinations are eligible by default. Private destinations MUST match an admin-approved exact host or subdomain suffix. Invalid, prohibited and unapproved destinations MUST be refused. Apply the policy during validation and to the actual destination for each outbound request, including probes, redirects and overrides. Follow up to five redirects and honour instance proxy settings. Feed settings MUST leave the instance-wide local remote server policy intact.
- **FR-010** — Refuse transfers with an announced size above the maximum before downloading the body and stop transfers at the limit when the size is missing or inaccurate. Check the remaining daily budget before starting using announced size, the last known feed size, or zero as the estimate. Enforce the actual limit across simultaneous downloads and count bytes received, including unchanged content and partial transfers. Notify the charged account when the budget blocks or stops a run.
- **FR-011** — Charge outbound bytes to the requester for one-off imports and to the current creator for feed runs, regardless of who starts a run. Destination storage counts against the folder owner's quota. Honour ordinary locking, file access controls, versions and trash behaviour.
- **FR-012** — Pause a feed after five consecutive failed runs and notify its creator and the folder owner. Notify the creator of individual failed runs. A completed changed or unchanged run clears the streak. A budget skip is recorded separately and leaves the streak unchanged.
- **FR-013** — Pause a feed when its creator loses access or Upload permission, is disabled, or is deleted. Notify the remaining eligible folder members and let a member with Upload permission explicitly resume it and take over responsibility and future transfer charges. Account deletion MUST preserve paused feeds in surviving folders until takeover. Feeds for deleted folders are removed.
- **FR-014** — Deleting a feed's managed file MUST remove the feed. Folder moves and renames MUST keep the feed attached to the same folder. Distinct feeds may run concurrently and runs for one feed MUST publish consistently.
- **FR-015** — Admins MUST be able to control both features using the Add from link master switch and separately disable feeds. Both default to on for new and upgraded Nextcloud 36 instances. Internal hosts default to empty. Maximum file size defaults to 2 GB and accepts 1 MB through 50 GB. Daily budget defaults to 10 GB per person with zero meaning unlimited. Minimum recurring interval defaults to one hour and accepts one hour through one week.
- **FR-016** — Folder Activity MUST record added links, feed creation, edits, pause, resume, deletion, and file updates with actor or creator attribution. Admin audit MUST record settings changes, feed changes including affected fields, and all run results with feed ID, redacted source URL, bytes and origin of the run, including the manual runner or trigger client IP when applicable.
- **FR-017** — Opt-in telemetry MUST count imported links, feeds by schedule type, daily runs, median run size, the share of unchanged runs, and the large-file re-upload rate. Source URLs and secrets MUST be excluded.
- **FR-018** — Release scope MUST cover one HTTP(S) file per import or feed. Feeds in Team folders and external mounts, archive extraction, dated copies, file-list badges, recursive feed listings, source uploads and site mirroring are outside Nextcloud 36 scope.

### Key Entities

- **Folder membership** — A signed-in user's current Upload permission on a folder, including permission through a share.
- **Feed** — A folder-bound definition with a creator, display name, source, sign-in configuration, target file, schedule, trigger settings and run history summary.
- **Link import** — A temporary request to download one source into a folder for a requester.
- **Run** — A single attempt with an initiator, effective source and filename, size, outcome and timing.
- **Managed file** — The ordinary destination file associated with a feed and its existing versions and shares.
- **Transfer usage** — Bytes charged to one account for one daily budget period.

## Success Criteria

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner participants import a file on their first attempt within two minutes of opening Files, excluding transfer time.
- **SC-002** — In scheduled and triggered acceptance trials, 100% of successful changed runs preserve the existing file link and expose the previous content as a version, and 100% of unchanged runs without a rename leave the file unchanged.
- **SC-003** — In takeover trials, every eligible member can resume an access-paused feed within two minutes of opening its Feeds tab, with subsequent transfers charged to that member.
- **SC-004** — Across acceptance cases for missing sizes, concurrent transfers, redirects and revoked permissions, no run publishes a partial file, contacts a prohibited destination or exceeds its active transfer limits.
- **SC-005** — During the Nextcloud 36 rollout, reduce the opted-in share of uploads above 50 MB that repeat a filename in the same folder within 48 hours from about 11% to below 4%.

## Assumptions

- The feature ships in the bundled Files app. Existing Versions, Activity, Notifications and admin audit capabilities support the corresponding user-facing outcomes when enabled. The PRD targets design-partner beta from 14 January 2027 and general availability with 36.0.0.
- Explicit takeover after account deletion follows the PRD's lifecycle goal. Automatic reassignment to the folder owner was resolved in favour of pausing and notifying members.
- Trigger URLs act as bearer credentials when signing is optional. Source overrides require signing to authorise the changed destination. Credentials stay scoped to the configured origin over HTTPS. Address approval applies throughout each run and supersedes the PRD's proposed reliance on saved network classification.
- A trigger name override renames the single managed file for that run, and the next successful run without that override applies the saved filename. The first feed run uses keep-both naming if its destination is already occupied, and the resulting filename becomes the default when no temporary override was supplied.
- Daily budgets use UTC days, with details held for seven days. Schedules use the instance time zone. Run once per selected local time across clock changes, at the next valid local time if the selected time is skipped. Due runs become eligible for queueing within five minutes under normal scheduling. Raising the minimum interval pauses incompatible recurring feeds until an eligible member selects a compliant schedule and resumes.
- Resuming a failure-paused feed resets its failure streak and keeps its creator. Taking over an access-paused feed changes its creator and resets the streak.
- The fallback filename is “download”. On a failed or rejected transfer, remove the placeholder after displaying the outcome. Removing a feed definition retains its file.
- Archive extraction, dated copies, a file-list badge and parent-folder aggregation are deferred from this release. The first-attempt usability and takeover timing targets are proposed acceptance targets.
