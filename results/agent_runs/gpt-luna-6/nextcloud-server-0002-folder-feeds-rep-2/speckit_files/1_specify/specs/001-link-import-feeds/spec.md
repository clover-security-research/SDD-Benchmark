# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-link-import-feeds`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Add from Link and Folder Feeds” (Draft v0.7, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A folder member with permission to add files can provide an HTTP or HTTPS link and add the remote file to the current folder without downloading it to their own device first. They can accept or change the suggested file name, optionally provide source sign-in details, and see whether the background import succeeded.

**Why this priority**: This delivers the direct, one-time import benefit and is useful without recurring feeds.

**Independent Test**: In a folder where the member can add files, import a file from an allowed link and verify the named file appears and the member receives a completion result.

**Acceptance Scenarios**:

1. **Given** a member with permission to add files and a reachable, permitted HTTP or HTTPS source, **When** they provide the link, **Then** the suggested file name comes from the source's offered file name or the link's final path segment, and they can change it before starting the import.
2. **Given** the target folder already contains a file with the chosen name, **When** the import completes, **Then** the imported file is saved under a non-conflicting name that preserves both files.
3. **Given** the source requires supported sign-in details, **When** the member supplies them and starts the import, **Then** the file is imported and the sign-in details are not exposed to other folder members.
4. **Given** an import is in progress, **When** it completes or fails, **Then** the member is notified of the outcome; if the source announces a file larger than the configured maximum, **Then** the import is refused before its contents are downloaded.
5. **Given** the member lacks permission to add files, or the address is not permitted, **When** they attempt to import, **Then** no file is added and a clear reason is shown.
6. **Given** a visitor is using a public link to a folder, including one that permits uploads, **When** they try to add a link or create a feed, **Then** the action is unavailable and no import or feed is created.

---

### User Story 2 - Keep a folder file current (Priority: P1)

A folder member can create a feed for a source and choose an hourly, daily, weekly, or manually triggered schedule. The first fetch starts immediately. When content changes, the same folder file is updated while its previous content remains available as a version; unchanged content leaves the file as it is.

**Why this priority**: Recurring updates remove repeated manual imports and preserve a stable file for people who use its existing link or favorite.

**Independent Test**: Create a scheduled feed for a permitted source, change the source content, and verify the folder's existing file is updated while its previous content can still be restored as a version.

**Acceptance Scenarios**:

1. **Given** a member with permission to add files and an eligible folder, **When** they create a feed and select a supported schedule, **Then** the first fetch starts and the feed appears in that folder's feed list with its schedule and run status.
2. **Given** a successful feed run whose content differs from the existing file, **When** the run finishes, **Then** the existing file is updated in place and its previous content is retained as a version.
3. **Given** a successful feed run whose content matches the existing file, **When** the run finishes, **Then** the file is left unchanged and the run is recorded as successful without a content update.
4. **Given** a feed's source, file name, credentials, or schedule needs a change, **When** an authorized folder member edits and saves the feed, **Then** the changed settings take effect and saved sign-in details remain in place unless the member replaces or removes them.
5. **Given** a feed has failed five runs in a row, **When** the fifth consecutive failure is recorded, **Then** the feed pauses and its creator and folder owner are notified.
6. **Given** a feed-managed file is shared, opened, locked, moved to trash, or restored to a prior version, **When** a feed updates it, **Then** it follows the folder's ordinary file access, quota, version, trash, and locking behavior.

---

### User Story 3 - Manage feeds as a folder team (Priority: P1)

Any member who can add files to a folder can see and manage every feed in that folder, including feeds created by another member. They can inspect each feed's source host, schedule, run history, next scheduled run, and creator, then run, pause, resume, edit, or delete it.

**Why this priority**: Team-wide management prevents feeds from becoming unusable when their original creator is unavailable.

**Independent Test**: Have one member create a feed and another eligible member inspect and manage it, then verify a member without upload permission cannot manage it.

**Acceptance Scenarios**:

1. **Given** a member has permission to add files to a folder, **When** they open that folder's feeds, **Then** they can see and manage all feeds belonging to that folder, regardless of creator.
2. **Given** a folder member requests an immediate run, **When** the request is accepted, **Then** the feed starts a run without waiting for its next scheduled time and its result becomes visible in the feed list.
3. **Given** a member loses permission to add files, **When** they try to view or manage feeds, **Then** access is denied.
4. **Given** a folder is moved or renamed, **When** a member opens its feeds, **Then** the folder's feeds remain attached to that folder.
5. **Given** a feed's associated file is deleted, **When** the deletion is complete, **Then** the feed is also removed.
6. **Given** a folder is a group folder or is on an external-storage mount, **When** a member opens the add-from-link options, **Then** feed creation is not offered for that folder.

---

### User Story 4 - Start a feed from an outside system (Priority: P2)

A folder member can give an outside build or automation system a feed's trigger address. The outside system can request a run and, if needed, supply a source link and file name for that run. A folder member can optionally require a signing secret for trigger requests.

**Why this priority**: Triggered runs let build and instrument systems publish a completed artifact without maintaining a Nextcloud user account.

**Independent Test**: Create a trigger-only feed, call its trigger address with and without optional run-specific values, and verify accepted requests start a run while invalid signed requests do not.

**Acceptance Scenarios**:

1. **Given** an active trigger-only feed, **When** an outside system calls its trigger address, **Then** the request is accepted for processing and the feed's saved source is used if no replacement source is provided.
2. **Given** a trigger request supplies a source link or file name, **When** the run is processed, **Then** those values apply to that run only and do not alter the saved feed settings.
3. **Given** a feed has a signing secret configured, **When** a request lacks a valid signature, **Then** the request is rejected and no run starts.
4. **Given** a trigger request supplies a source link or follows a redirect, **When** the destination is checked, **Then** the same source-address and internal-host rules used for member-created feeds are enforced.
5. **Given** a trigger-only feed is paused or no longer exists, **When** its trigger address is called, **Then** no run starts.
6. **Given** a feed has already received 30 trigger requests in one minute, **When** another request arrives in that minute, **Then** it is limited and does not add another run to the queue.

---

### User Story 5 - Keep imports within administrative limits and visible (Priority: P2)

An administrator can enable or disable link imports and feeds, approve internal source hosts, set a maximum file size, set each person's daily transfer budget, and set the minimum feed interval. Members receive relevant notifications, and feed activity and administrative changes can be reviewed afterwards.

**Why this priority**: Clear limits and traceability let organizations use internal sources while keeping transfer volume and feed changes manageable.

**Independent Test**: Configure the feature's limits, attempt imports and scheduled feeds that meet and exceed them, and verify permitted actions, user notifications, and recorded history.

**Acceptance Scenarios**:

1. **Given** link imports are disabled by an administrator, **When** a member attempts an import or feed action, **Then** the feature is unavailable and no transfer starts.
2. **Given** an address resolves to an internal host, **When** it is not covered by the administrator's approved internal-host entries, **Then** it is rejected; when it is covered, **Then** it can be used subject to all other limits.
3. **Given** a user's daily transfer budget would be exceeded by a proposed transfer, **When** the transfer is evaluated, **Then** it is skipped and the user is notified; actual downloaded bytes count toward that user's daily usage.
4. **Given** a feed's requested schedule is more frequent than the administrator's minimum interval, **When** the feed is created or edited, **Then** the schedule is rejected or adjusted so it does not exceed the allowed frequency.
5. **Given** a feed is created, edited, paused, resumed, deleted, or run, **When** the action occurs, **Then** the appropriate folder activity and administrative audit history identify the action and actor without exposing saved credentials or signing secrets.
6. **Given** link imports are enabled but feeds are disabled, **When** a member opens the feature, **Then** one-time imports remain available and feed creation and management are unavailable.
7. **Given** an administrator sets a maximum file size, daily transfer budget, or minimum interval, **When** a proposed operation exceeds the relevant limit, **Then** the operation is prevented or skipped and the affected member receives an appropriate result.

---

### User Story 6 - Handle responsibility and access changes (Priority: P2)

When a feed's creator loses upload access to its folder or their account is disabled, the feed pauses and folder members are told why. A member who still has permission can resume the feed and take responsibility for it. If the creator's account is deleted, the folder owner takes over feeds in folders they own.

**Why this priority**: Feeds need an accountable person and should not continue silently after the original creator can no longer be responsible for them.

**Independent Test**: Change the creator's folder access or account state and verify the feed's state, notification, and next responsible person.

**Acceptance Scenarios**:

1. **Given** a creator loses upload permission to the feed's folder or their account is disabled, **When** that change takes effect, **Then** the feed pauses and folder members are notified that it can be resumed by an eligible member.
2. **Given** an eligible member resumes a feed paused due to its creator's access loss, **When** the resume completes, **Then** that member becomes the feed's responsible creator.
3. **Given** a creator's account is deleted and a feed is in a folder owned by another active user, **When** deletion cleanup completes, **Then** the folder owner becomes responsible for the feed; the feed remains subject to that owner's permissions and administrative limits.

### Edge Cases

- A source does not provide a content length, provides an invalid length, or its response exceeds the configured maximum during transfer. The transfer must not exceed the maximum, and any partial file must not appear as a completed file.
- A source is unreachable, returns an unsuccessful response, requires unsupported authentication, or changes its response while being fetched. The run reports failure without replacing the last successful file.
- A public URL redirects to a private or unapproved internal address, or a URL points to an approved internal host and redirects elsewhere. Every destination must satisfy the administrator's destination rules before it is fetched.
- A trigger is called repeatedly, has an invalid body, or arrives while a feed is paused. Invalid or paused-feed requests do not start a run; repeated calls are limited to protect the service.
- Two runs of the same feed overlap, or the file is moved, renamed, or deleted while a run is pending. The system must avoid corrupting the file; a deleted feed file removes its feed.
- A feed run has no known expected size when the user has little remaining daily budget. The run is evaluated using available size information and actual transferred bytes remain subject to the budget.
- A folder's owner changes, the creator loses access, or a creator account is deleted while a run is queued. The run must not write into a folder the responsible user no longer owns or can access; the feed follows the lifecycle rules above.
- A saved source credential is used across a redirect to another host. Credentials must not be disclosed to an unrelated destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST let a member with permission to add files import one file from an HTTP or HTTPS source into the current folder.
- **FR-002**: The feature MUST suggest a file name from the source's offered file name or the final link path segment, and let the member choose a different name.
- **FR-003**: When a chosen name already exists, the feature MUST preserve both files by choosing a non-conflicting name for the imported file.
- **FR-004**: The feature MUST perform imports in the background and notify the requesting member of success or failure.
- **FR-005**: The feature MUST reject a source that exceeds the administrator's maximum file size before transfer when the source announces a size, and MUST stop a transfer that exceeds the maximum while downloading.
- **FR-006**: The feature MUST support source access with no credentials, a username and password, or a token. Saved credentials MUST remain secret and MUST be kept on edits unless explicitly replaced or removed.
- **FR-007**: A member with permission to add files MUST be able to create a feed for one file and select hourly, daily-at-a-time, weekly-on-a-day-and-time, or trigger-only updates.
- **FR-008**: Creating a feed MUST start its first run immediately. A changed result MUST update the feed's existing file and retain its prior content as a version; an unchanged result MUST leave the file untouched.
- **FR-009**: A feed MUST retain a fixed file name between runs unless an eligible member edits it or a trigger request supplies a name for that run only.
- **FR-010**: Every member who can add files to a folder MUST be able to see, edit, pause, resume, delete, and run every feed belonging to that folder. Users without that permission MUST NOT manage its feeds.
- **FR-011**: A feed MUST pause after five consecutive failed runs and notify its creator and the folder owner.
- **FR-012**: A trigger-only feed MUST have a trigger address that can start a run without a Nextcloud user session. A request MAY provide a source link or file name for that run only; otherwise the saved values MUST be used.
- **FR-013**: A feed MAY require a signing secret for trigger requests. When enabled, a request without a valid signature MUST be rejected.
- **FR-014**: Feed destinations, including run-specific trigger links and redirected destinations, MUST comply with the administrator's public and approved-internal address rules.
- **FR-015**: The feature MUST limit trigger requests to no more than 30 per minute per feed.
- **FR-016**: A feed MUST pause when its creator loses permission to add files to its folder or their account is disabled, and folder members MUST be notified. Resuming MUST assign responsibility to the eligible member who resumes it. When a creator account is deleted, feeds in folders owned by another active user MUST be assigned to that folder owner.
- **FR-017**: Moving or renaming a folder MUST NOT detach its feeds. Deleting a feed's file MUST delete its feed.
- **FR-018**: The administrator MUST have a master switch for link imports and feeds, a separate switch for feeds, the ability to maintain approved internal host patterns, set a maximum file size, set a per-person daily transfer budget, and set a minimum feed interval.
- **FR-019**: Link imports and feed runs MUST count transferred bytes against the daily budget of the person responsible for the operation. A transfer that cannot fit within the remaining known budget MUST be skipped and the responsible person notified; a zero budget setting MUST mean unlimited.
- **FR-020**: The feature MUST report useful feed state, including source host, schedule, last run time and outcome, transfer size, next scheduled run where applicable, and responsible creator. Trigger-only feeds MUST expose their trigger address to eligible folder members.
- **FR-021**: The feature MUST notify users of successful or failed one-time imports, failed feed runs, feeds paused after repeated failures or lifecycle changes, and transfers skipped due to budget limits.
- **FR-022**: Feed creation, changes, pause/resume, deletion, and runs MUST be recorded in folder activity and administrative audit history. Audit details MUST identify the actor and run type without recording credential or signing-secret values.
- **FR-023**: Public-link visitors MUST NOT be able to add links or create feeds, including visitors with public upload permission.
- **FR-024**: Files written by a feed MUST behave as ordinary files in the folder, including use of the folder owner's storage quota and the normal file version, trash, locking, sharing, and access controls.
- **FR-025**: The feature MUST NOT offer feeds for group folders or external-storage mounts in this release, and MUST NOT unpack archives or mirror directory listings.

### Key Entities *(include if feature involves data)*

- **Link import**: A one-time request to retrieve one remote file into a folder, with a chosen file name, requesting member, progress, and outcome.
- **Folder feed**: A folder-owned recurring or trigger-only rule for keeping one file current, including its source, schedule, file name, responsible creator, access method, state, and run history.
- **Feed run**: One scheduled, manually started, or externally triggered attempt, with its outcome, transfer size, and whether file content changed.
- **Transfer usage**: The daily transferred-byte total attributed to a member for one-time imports and feed runs.
- **Administrator feed settings**: Instance-wide controls for feature availability, approved internal sources, transfer size and budget, and minimum schedule frequency.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability validation, at least 90% of eligible users can start a one-time import from a valid link and identify its outcome without downloading the source file to their device.
- **SC-002**: For reachable sources with known size under the configured maximum, at least 95% of valid one-time imports complete successfully, excluding source-side failures.
- **SC-003**: In usability validation, at least 90% of eligible users can create a scheduled feed and identify its next run and last result without assistance.
- **SC-004**: For a changed source, the feed updates the existing file while preserving its previous content as a version in 100% of successful changed-content runs; for unchanged content, no new file version is created.
- **SC-005**: In usability validation, at least 90% of folder members with upload permission can find and manage a feed created by another member without help.
- **SC-006**: Every configured maximum-size, internal-host, daily-budget, and minimum-interval limit is enforced for all tested import, scheduled, manual, and triggered run paths.
- **SC-007**: The repeat-upload rate for large files falls from the PRD's approximately 11% baseline to below 4% after rollout, measured with opted-in telemetry.

## Assumptions

- The release scope is Nextcloud 36 and includes the standard Files folder view. Feeds for group folders and external-storage mounts are excluded as stated in the PRD.
- A feed represents one file, not a collection, website, or directory. Its file remains in the feed's folder, and changed content replaces that file while prior versions are retained.
- The PRD's open question about unpacking archives is resolved as out of scope for this release. No separate dated-file history or feed badge is required in this release, and the Feeds view lists only feeds belonging to the current folder, not descendants.
- An administrator-approved internal host entry is required for internal addresses. That rule applies again to trigger-supplied links and each redirect destination; a redirect cannot broaden the set of permitted destinations.
- Saved source credentials are sent only to the configured source host and are not forwarded to a different host after a redirect.
- If a creator is disabled or loses folder upload access, the feed pauses. If the creator is deleted, responsibility transfers to the owner of a folder owned by another active user, following the more specific account-deletion behavior in the PRD's lifecycle design.
- Daily transfer budgets are attributed to the requesting member for one-time imports and to the feed creator for all runs of that feed, including scheduled, manually started, and externally triggered runs. For feed-size limits and budgets, observed transfer bytes are enforced even when the source does not announce a reliable size.
- Failure notifications and activity are visible to relevant folder members, while source credentials and signing secrets are never shown or written to audit history.
- Success criteria percentages are validation targets for the release; source availability and opted-in telemetry affect the measured results.
