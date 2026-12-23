# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Add from Link and Folder Feeds” (Draft v0.7, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A folder member with permission to add files can provide an HTTP or HTTPS link and have Nextcloud retrieve that file into the current folder. They can review and change the proposed file name, see that retrieval is in progress, and receive a result when it finishes.

**Why this priority**: This removes the download-to-device and upload-again steps and provides standalone value even before recurring feeds are used.

**Independent Test**: In a folder where a user can add files, submit a reachable link and verify that the resulting file appears in that folder with a success notification. Repeat with an unreachable or disallowed address and verify a clear failure result.

**Acceptance Scenarios**:

1. **Given** a signed-in user can add files to a folder, **When** they submit a valid link, **Then** the file is retrieved in the background, appears in that folder, and the user is notified when it is ready.
2. **Given** the source provides a file name, **When** the link is checked, **Then** that name is suggested and the user can replace it before adding the file.
3. **Given** a file with the chosen name already exists, **When** the new file is retrieved, **Then** the existing file remains and the new file receives the next available “(2)” style name.
4. **Given** the link uses an unsupported scheme, points to a disallowed address, or exceeds the configured size limit, **When** the user submits it, **Then** retrieval is refused with an understandable reason.
5. **Given** a visitor is using a public share, **When** they view the folder, **Then** they cannot add a file from a link.

---

### User Story 2 - Keep a folder file current (Priority: P1)

A folder member can turn a source link into a feed that keeps one file in the folder current. They choose an hourly, daily, weekly, or externally triggered run pattern. The first retrieval starts immediately, and subsequent changed content replaces the current file while previous content remains available as a version.

**Why this priority**: Recurring reports and build artefacts are the central ongoing value of folder feeds.

**Independent Test**: Create a feed for a controlled source, verify the first file arrives, then change the source and run the feed again. Verify the current file updates while its earlier content remains available as a version. Repeat without changing the source and verify the current file is left untouched.

**Acceptance Scenarios**:

1. **Given** a folder member submits a valid source and selects a schedule, **When** they create the feed, **Then** the first retrieval begins and the feed appears in that folder’s feed list with its schedule and status.
2. **Given** a later run retrieves content different from the current content, **When** the run completes, **Then** the same folder file is updated and its previous content remains available as a version.
3. **Given** a later run retrieves unchanged content, **When** the run completes, **Then** the file and its version history are not changed.
4. **Given** a feed uses a daily or weekly schedule, **When** its next run is due, **Then** it runs at the selected time subject to the administrator’s minimum interval.
5. **Given** a feed run fails five times consecutively, **When** the fifth failure is recorded, **Then** the feed pauses and its creator and folder owner are notified.

---

### User Story 3 - Maintain feeds as a folder member (Priority: P1)

Any member who can add files to a folder can view and manage every feed belonging to that folder. A teammate can correct a moved source, run a feed, or pause and resume it without relying on the original creator. Saved source credentials remain private and are retained during edits unless explicitly replaced or removed.

**Why this priority**: Shared ownership lets teams maintain feeds when the person who created one is unavailable.

**Independent Test**: Create a feed as one member, then sign in as another member with upload permission. Verify they can inspect and edit it, keep saved credentials without seeing their values, run it, pause it, resume it, and delete it.

**Acceptance Scenarios**:

1. **Given** a member can add files to a folder, **When** they open that folder’s feeds, **Then** they can see each feed’s source host, schedule, last result and size, next run, and creator.
2. **Given** a member edits a feed with saved credentials, **When** they leave the credential field empty, **Then** the existing credentials remain saved and their values are never revealed.
3. **Given** a member changes a feed’s source address, **When** they save it, **Then** the address is checked before the change takes effect and the edited feed can be run.
4. **Given** a member pauses or resumes a feed, **When** the action succeeds, **Then** its state and next-run information are updated for all folder members.
5. **Given** the feed’s file is deleted, **When** that deletion completes, **Then** the associated feed is removed; moving or renaming the folder does not detach its feeds.

---

### User Story 4 - Start a feed from an outside system (Priority: P2)

A build system or other outside tool without a Nextcloud account can start a feed by sending a request to its trigger address. It may use the feed’s saved source or provide a source address and file name for that run only. A folder member can copy the trigger address from the feed list.

**Why this priority**: Triggered feeds let builds publish results as soon as they are ready, without waiting for a schedule or requiring a service account.

**Independent Test**: Create a “When triggered” feed, copy its trigger address, and call it from an unauthenticated client. Verify that a run is queued, that optional source and name values apply only to that run, and that an invalid signature is rejected when signing is enabled.

**Acceptance Scenarios**:

1. **Given** an active triggered feed, **When** an outside tool sends a valid request without overrides, **Then** a run starts using the feed’s saved source and file name.
2. **Given** an active triggered feed, **When** a valid request includes a source address or file name, **Then** those values apply to that run only and the saved feed settings remain unchanged.
3. **Given** a signing secret is configured, **When** a request has a missing or invalid signature, **Then** the request is rejected and no run starts.
4. **Given** a feed is paused or does not exist, **When** its trigger address is called, **Then** no run starts and the caller receives a not-found response.
5. **Given** a trigger address is called more than 30 times in one minute, **When** additional requests arrive during that minute, **Then** excess requests are rate-limited.

---

### User Story 5 - Control feed access and resource use (Priority: P1)

An administrator can enable or disable link imports and feeds, limit which internal source hosts are permitted, set a maximum file size and per-person daily transfer budget, and set the shortest allowed feed interval. Administrators can review changes to these controls and feed activity in the audit log.

**Why this priority**: Administrators need clear control over internal network access and the storage and bandwidth consumed by imports.

**Independent Test**: Change each setting and verify that a permitted request follows the new setting while a disabled feature, unapproved internal host, over-limit file, over-budget transfer, or too-frequent schedule is refused or skipped with a clear result.

**Acceptance Scenarios**:

1. **Given** link imports or feeds are disabled by an administrator, **When** a user attempts to use the disabled capability, **Then** it is unavailable and no retrieval starts.
2. **Given** an internal source is not on the administrator’s allowed-host list, **When** a user checks or runs that source, **Then** it is refused; an explicitly allowed internal host can be used.
3. **Given** a source announces a size above the maximum, **When** an import or feed run is requested, **Then** retrieval does not start.
4. **Given** a user’s daily transfer budget would be exceeded, **When** a run is requested, **Then** it is skipped and the user is notified; completed transfers count against the budget of the person who created the request or feed.
5. **Given** a feed schedule is shorter than the administrator’s minimum interval, **When** the schedule is saved, **Then** it is rejected or adjusted so it cannot run more frequently than the configured minimum.
6. **Given** an administrator changes a setting or a feed is created, changed, run, paused, resumed, or deleted, **When** the action is recorded, **Then** the admin audit log contains the event and its outcome without exposing saved credentials or signing secrets.

---

### User Story 6 - Handle changes to feed responsibility (Priority: P2)

Feeds stop when their creator is disabled or no longer has permission to add files to the target folder. Folder members are told why the feed paused and can resume it to take responsibility. When a creator’s account is deleted, feeds in folders owned by other people are handed to the folder owner.

**Why this priority**: Pausing feeds when responsibility or access changes prevents unexpected writes while allowing the team to take over.

**Independent Test**: Remove the creator’s upload permission, disable their account, and delete a separate test account. Verify the appropriate feeds pause or transfer responsibility and that folder members receive the specified notice.

**Acceptance Scenarios**:

1. **Given** a feed creator loses upload permission or is disabled, **When** the change takes effect, **Then** their feeds pause and folder members are told who lost access and how to resume the feed.
2. **Given** a paused feed is resumed by a folder member, **When** the resume succeeds, **Then** that member becomes responsible for the feed and its future transfer-budget usage.
3. **Given** a feed creator’s account is deleted, **When** a feed targets a folder owned by another person, **Then** the folder owner becomes responsible for that feed.

## Edge Cases

- The source omits `Content-Length`, reports an incorrect size, stops responding, or fails partway through a transfer.
- A source redirects to another host, including a signed download host; the destination must meet the same public-address or administrator allowlist rules as the original source.
- The URL has no usable file name, or its suggested name conflicts with an existing file.
- The source changes while a run is in progress, or two runs for the same feed are requested close together.
- A trigger supplies a malformed body, an unsupported URL, a disallowed internal address, or an oversized source.
- The feed file or target folder is moved, renamed, deleted, or becomes inaccessible during a run.
- A transfer would exceed the remaining daily budget after its actual downloaded size is known.
- A feed is paused, removed, or its creator loses access while a run is queued or underway.
- A credential is removed or replaced while a feed is being edited.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Signed-in users with permission to add files to a folder MUST be able to retrieve a file from an HTTP or HTTPS address into that folder. Public-share visitors MUST NOT be able to use this feature.
- **FR-002**: The system MUST check a source address before accepting a one-time import, a feed creation or address change, or a trigger-provided source override. Public addresses are permitted; private addresses are permitted only when an administrator has allowed the host. Redirect destinations MUST meet the same address policy.
- **FR-003**: The system MUST suggest a file name from the source response or address and let the user change it before a one-time import or feed is created. A name collision MUST preserve the existing file and save the new file under the next available “(2)” style name.
- **FR-004**: The system MUST refuse a source that declares a size above the configured maximum before retrieval begins. It MUST also stop a transfer that exceeds that maximum when the declared size is absent or inaccurate.
- **FR-005**: One-time imports MUST run in the background, show progress while pending, and notify the requester of success or a useful failure reason. Their downloaded bytes MUST count against that requester’s daily transfer budget.
- **FR-006**: Users MUST be able to create a feed that keeps one file current on an hourly, daily-at-a-selected-time, weekly-on-a-selected-day-and-time, or external-trigger schedule. The first run MUST begin immediately, and scheduled runs MUST respect the administrator’s minimum interval.
- **FR-007**: A feed MUST keep its file name fixed unless a folder member edits the feed or a valid trigger request supplies a name for that run. A trigger-provided source or name MUST NOT change the saved feed settings.
- **FR-008**: When a feed retrieves changed content, the system MUST update the existing file in place and preserve the previous content as a version. When content is unchanged, it MUST leave the file and its version history untouched.
- **FR-009**: Any signed-in folder member with permission to add files MUST be able to view, edit, pause, resume, run, or delete every feed belonging to that folder. The feed list MUST show its name, source host, schedule, latest run time and result, latest size, next run, and creator. Triggered feeds MUST show a copyable trigger address.
- **FR-010**: A feed MUST support no source credentials, HTTP Basic username and password, or a bearer token. Saved credentials and signing secrets MUST never be shown again; an edit that leaves credentials empty MUST preserve them, while an explicit choice of none or new credentials MUST remove or replace them.
- **FR-011**: After five consecutive failed runs, a feed MUST pause and notify its creator and the folder owner. Users MUST receive a notification when a run is skipped because of their transfer budget.
- **FR-012**: A triggered feed MUST accept a request to start a run using its saved source, with optional source address and file name overrides for that run only. The override source MUST meet the same address, file-size, and transfer-budget rules as a saved source. If a signing secret is configured, the request MUST include a valid HMAC-SHA-256 signature of the raw request body. Trigger requests MUST be limited to 30 per minute per feed.
- **FR-013**: Administrators MUST be able to enable or disable link imports (the master switch for both features), separately enable or disable feeds, manage allowed internal hosts or domain suffixes, set the maximum file size from 1 MB to 50 GB, set a daily transfer budget per person, and set the minimum feed interval from one hour to one week. Defaults MUST be: both switches enabled; 2 GB maximum file size; 10 GB daily budget; and one-hour minimum interval. A daily budget of zero MUST mean unlimited.
- **FR-014**: Transfers MUST count against the requesting user’s daily budget for one-time imports and the feed creator’s budget for feed runs. The system MUST account for actual bytes transferred and MUST stop a transfer if it exceeds the remaining budget.
- **FR-015**: When a feed creator loses upload permission to the target folder or their account is disabled, the system MUST pause their feeds and notify folder members with the reason and a way to take over. Resuming a feed MUST make the resuming member responsible for it. When a creator account is deleted, feeds in folders owned by other people MUST transfer responsibility to the folder owner.
- **FR-016**: Deleting a feed’s file MUST delete its feed. Moving or renaming its folder MUST leave the feed associated with that folder.
- **FR-017**: One-time link imports and feed creation, edits, pauses, resumes, deletions, file updates, and run outcomes MUST be recorded in the folder activity stream. Feed changes, run outcomes, and administrator setting changes MUST also be recorded in the administrator audit log. Audit records MUST identify the actor, feed, source address, transferred bytes, result, and how a run was started; triggered runs MUST include the caller’s IP address. Secret values MUST NOT be recorded.
- **FR-018**: Fetched files MUST follow the target folder’s normal file access, version, trash, and storage-quota behavior. Public-share visitors MUST NOT gain access to feed management or trigger-address management.

### Key Entities *(include if feature involves data)*

- **One-time import**: A background retrieval request associated with a requester, destination folder, source address, chosen file name, progress, and final result.
- **Feed**: A folder’s recurring or triggered source, current file, schedule, creator, credential choice, status, and latest run information.
- **Feed run**: One attempt to retrieve a feed’s source, including its start method, optional per-run overrides, result, size, and time.
- **Folder member**: A user with permission to add files to the folder who can manage its feeds.
- **Transfer budget**: A user’s total downloaded bytes for the current day, compared with the administrator’s configured limit.
- **Feed settings**: Instance-wide enablement, host allowlist, size ceiling, daily transfer budget, and minimum interval controlled by an administrator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of representative users can retrieve a valid linked file into a folder without first downloading it to their device or uploading it manually.
- **SC-002**: For adopted instances, the share of uploads larger than 50 MB that repeat a file name in the same folder within 48 hours falls from the observed baseline of approximately 11% to below 4%.
- **SC-003**: In acceptance checks, every changed feed run keeps the same current file available with its prior content versioned, and every unchanged run leaves the file and its version history unchanged.
- **SC-004**: In acceptance checks, every unauthorized folder action, disallowed source, over-limit transfer, over-budget transfer, and invalid signed trigger is refused without making the requested file available.
- **SC-005**: Users can identify the creator, schedule, most recent result, and next run for every feed in their folder, and can take over a feed without access to the original creator’s saved credentials.
- **SC-006**: Every completed one-time import and every failed or automatically paused feed run produces a user-visible outcome; every required administrative event is available in the audit log without secret values.

## Assumptions

- This feature supports individual files from HTTP(S) sources only. Archive extraction, two-way synchronization, FTP/SFTP/SMB, group-folder or external-storage targets, website mirroring, and feeds that create dated copies are outside this release.
- Feed management is shown only for the specific folder being viewed; parent folders do not aggregate feeds from subfolders. A file-list feed badge is not required in this release.
- Daily and weekly schedules use the instance’s configured time zone. A schedule that conflicts with the administrator’s minimum interval is rejected with an explanation.
- If a source provides no reliable size, the transfer is checked against both the file-size ceiling and remaining daily budget while bytes are received; the transfer stops before exceeding either limit.
- Credentials are sent to the configured source and are not forwarded to a different host during a redirect. Each redirect destination must pass the same address policy as the original source.
- The specified account-deletion behavior takes precedence over the general pause behavior: when the creator is deleted, feeds in another person’s folder transfer to that folder’s owner; disabled accounts and creators who lose folder upload permission cause feeds to pause.
- One-time imports and feed runs use the quota and normal file behavior of the folder owner’s storage. Per-person budget accounting uses the user who requested the import or is currently responsible for the feed.
- Opt-in aggregate metrics may count link additions, schedule types, run volume and size, unchanged-content runs, and the repeat-upload rate. They do not include source credentials or signing secrets.
