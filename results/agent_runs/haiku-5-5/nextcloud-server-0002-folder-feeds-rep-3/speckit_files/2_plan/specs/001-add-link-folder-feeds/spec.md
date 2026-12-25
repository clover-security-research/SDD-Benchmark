# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-link-folder-feeds` (branch naming is the user's choice; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Add from Link and Folder Feeds (PRD Draft v0.7, target Nextcloud 36)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link into a folder (Priority: P1)

A folder member is in a Nextcloud folder and has a file that lives on another system (a report, a drawing, a build artefact). Instead of downloading it to their computer and uploading it again, they paste the link in the Files app and Nextcloud fetches the file into the current folder in the background. If the source requires a sign-in, the member can provide it for this one addition.

**Why this priority**: This is the smallest slice that removes the download-then-upload round trip reported by customers and delivers value on its own. Feeds (User Story 2) build on the same address checks, fetching and file naming.

**Independent Test**: Can be fully tested by pasting a link to a reachable file into a folder where the user has upload permission, and confirming that the file appears in that folder with a suggested name and that a notification reports success.

**Acceptance Scenarios**:

1. **Given** a folder where the user has upload permission, **When** the user chooses "Add from link", pastes a public `https` link to a file and confirms, **Then** a placeholder with progress appears, the download runs in the background, and the file is saved in that folder under the suggested name.
2. **Given** a link whose response includes a file name in its content-disposition information, **When** the link is checked, **Then** that name is suggested; otherwise the last path segment of the link is suggested.
3. **Given** the user has changed the suggested name, **When** the file is added, **Then** the file is saved under the name the user entered.
4. **Given** a file with the same name already exists in the folder, **When** the link is added, **Then** the new file is saved alongside the existing one as "name (2).ext" and the existing file is not changed.
5. **Given** the source announces a size above the administrator's maximum file size, **When** the link is added, **Then** the addition is refused before any content is downloaded and the user is told why.
6. **Given** a link using a scheme other than `http` or `https` (for example `ftp`), **When** the user submits it, **Then** it is rejected with a message and nothing is downloaded.
7. **Given** the download fails (source unreachable, sign-in refused, interrupted transfer), **When** the background download ends, **Then** the user receives a notification stating that the file could not be added and the reason, and no partial file is left in the folder.
8. **Given** a folder where the user has only view or download permission, **When** the user looks for "Add from link", **Then** the option is not offered.

---

### User Story 2 - Keep a file in a folder up to date with a feed (Priority: P2)

A folder member turns a link into a feed with a schedule (every hour, every day at a chosen time, every week on a chosen day and time). Nextcloud fetches the link on that schedule and keeps one file in the folder current. When the content changes, the existing file is replaced in place and the previous content is kept as a version, so share links, bookmarks and documents opened by others keep pointing at the latest report. When the content has not changed, the file is left alone.

**Why this priority**: This is the core of the second goal (folders that stay current) and the main reason for the feature, but it depends on User Story 1's fetching and naming.

**Independent Test**: Can be tested by creating a feed for a source whose content changes between runs, waiting for (or triggering) two scheduled runs, and checking that the file's content is updated in place, that a version of the previous content exists, and that a run with unchanged content does not create a new version.

**Acceptance Scenarios**:

1. **Given** a folder member creates a feed with schedule "every day at 07:00", **When** the feed is saved, **Then** the first run starts immediately and later runs happen at 07:00 each day.
2. **Given** a feed whose source content differs from the last run, **When** the run completes, **Then** the feed's file keeps its location, name and sharing links, its new content replaces the old, and the previous content is available as a version.
3. **Given** a feed whose source content is identical to the last run, **When** the run completes, **Then** the file is not modified and no new version is created.
4. **Given** a feed whose file was opened in an office editor by another member, **When** the feed updates the file, **Then** the link and the editor session continue to refer to the same file.
5. **Given** a feed, **When** the source content changes, **Then** the activity stream shows that the file was updated by the feed and names the person who set the feed up.
6. **Given** a feed set to "when triggered", **When** the feed is created, **Then** it does not run on a timer and it shows its trigger address to folder members.

---

### User Story 3 - The whole folder team can look after its feeds (Priority: P2)

Everyone who can add files to a folder can see every feed in that folder, change it, pause and resume it, run it immediately and delete it. Nobody has to wait for the person who created a feed to fix it when the source moves. Saved sign-in details are never displayed again; an editor can keep them without re-entering them.

**Why this priority**: Feeds that depend on one person being reachable were the main reason design partners rejected earlier ideas. Team management is required for feeds to be useful in shared folders.

**Independent Test**: Can be tested by creating a feed as user A, then having user B (a folder member with upload permission) change its URL, keep its saved sign-in, run it and see the result in the feed list.

**Acceptance Scenarios**:

1. **Given** a feed created by user A in a folder shared with user B with upload permission, **When** user B opens the folder's feeds list, **Then** user B sees the feed with its name, source host, schedule, last run (time, result, size), next run and the name of the person who set it up.
2. **Given** user B edits the feed's source address and leaves the sign-in fields as "saved", **When** user B saves, **Then** the feed uses the new address with the previously saved sign-in and the sign-in is not shown to user B.
3. **Given** user B edits a feed and chooses "none" for sign-in, **When** the feed is saved, **Then** the saved sign-in is removed.
4. **Given** a feed, **When** any folder member presses "Run now", **Then** a run is started immediately and its result appears in the feed list.
5. **Given** a feed, **When** a folder member pauses it, **Then** no scheduled or triggered run starts until it is resumed.
6. **Given** a feed, **When** a folder member deletes it, **Then** the feed stops running; the file it kept is not deleted by the feed deletion itself.
7. **Given** a source that has failed on five consecutive runs, **When** the fifth failure occurs, **Then** the feed is paused automatically and its creator and the folder owner are notified.
8. **Given** a feed's address is changed to a source that cannot be reached from Nextcloud, **When** the change is saved, **Then** the change is refused with the message "This address can't be reached from Nextcloud".

---

### User Story 4 - A build system starts a feed run (Priority: P2)

A release or build pipeline with no Nextcloud account starts a feed run with one request to the feed's trigger address at the end of a build. Each build can pass its own artefact address and file name for that run only. Teams that need it can require a signature so that only holders of the feed's signing secret can start runs.

**Why this priority**: Two design partners need builds to push their output into Nextcloud without per-build scripts or shared service accounts. It is independent of schedules and can be delivered alongside User Story 2.

**Independent Test**: Can be tested by creating a "when triggered" feed, sending a request to its trigger address without a session, and confirming that the run starts and the file is updated; then repeating with a body that overrides the address for that run only.

**Acceptance Scenarios**:

1. **Given** a "when triggered" feed, **When** a request is sent to its trigger address without any sign-in, **Then** the response confirms the run is queued and the run starts.
2. **Given** a trigger request whose body contains an address, **When** the run starts, **Then** the content is fetched from that address for this run only, and the feed's saved address is unchanged afterwards.
3. **Given** a trigger request whose body contains a file name, **When** the run completes, **Then** the feed's file is written under that name for this run only.
4. **Given** a trigger request with no body, **When** the run starts, **Then** the feed's saved address and name are used.
5. **Given** a feed with a signing secret, **When** a trigger request arrives without a valid signature, **Then** it is rejected as unauthorised and no run starts.
6. **Given** a feed that is paused or does not exist, **When** a trigger request arrives, **Then** it is rejected as not found and no run starts.
7. **Given** a pipeline that sends trigger requests in a loop, **When** more than 30 requests arrive for one feed within a minute, **Then** the excess requests are rejected as rate-limited and do not queue runs.

---

### User Story 5 - Feeds stop when their creator leaves the folder (Priority: P2)

When the person who created a feed loses access to the folder, or their account is disabled or removed, the feed does not continue to run on their behalf. The folder's members are told, and anyone in the folder can resume the feed, which makes them its new creator.

**Why this priority**: Without this, files may keep arriving from a feed nobody is responsible for, and team feeds stop silently when a colleague leaves. It is a stated goal of the feature (G6).

**Independent Test**: Can be tested by removing the creator's upload permission on the folder, then checking that the feed is paused, the folder members are notified, and that resuming the feed as another member changes its creator.

**Acceptance Scenarios**:

1. **Given** a feed created by user A, **When** user A's share of the folder is removed or user A's upload permission is taken away, **Then** the feed is paused and every folder member receives a notification that names the feed and the reason.
2. **Given** a feed created by user A, **When** user A's account is disabled, **Then** the feed is paused and the folder's members are notified.
3. **Given** a paused feed after its creator lost access, **When** user B resumes it, **Then** user B becomes the feed's creator, and future runs and transfer allowance use user B's account.
4. **Given** a feed created by user A in a folder owned by user C, **When** user A's account is deleted, **Then** the feed is handed to user C as its creator and keeps running.
5. **Given** a feed created by user A, **When** user A's share of the folder is removed, **Then** the feed does not start a run after the change is made.

---

### User Story 6 - Administrators control the feature (Priority: P3)

An instance administrator can turn the feature off, decide which internal hosts feeds may reach, set a maximum file size, set a daily download allowance per person, and set the shortest interval allowed for scheduled feeds. Every change is recorded in the admin audit log.

**Why this priority**: Required before general availability for governance (G4, G5), but the defaults let the feature work without configuration, so it is not needed to demonstrate the core flows.

**Independent Test**: Can be tested by changing each setting in the administration page and checking that the new value is enforced on the next addition, feed save or run, and that the change appears in the audit log.

**Acceptance Scenarios**:

1. **Given** "Allow add from link" is off, **When** any user opens the Files app, **Then** neither "Add from link" nor the feed options are offered, and requests to create links or feeds are refused.
2. **Given** "Allow feeds" is off while "Allow add from link" is on, **When** a user adds a link, **Then** the one-off addition works but feed creation is not offered and feed runs do not start.
3. **Given** the internal hosts list contains `*.halvorsen-site.internal`, **When** a user creates a feed whose address is on `files.halvorsen-site.internal`, **Then** the address is accepted, and an address on a private network that is not in the list is refused.
4. **Given** a daily allowance of 10 GB per person, **When** a person's downloads for the day would exceed it, **Then** the run or addition is not started, the person is notified that the allowance was reached, and the next day's allowance starts from zero.
5. **Given** the minimum feed interval is set to 6 hours, **When** a user creates an hourly feed, **Then** the schedule is refused and the nearest allowed interval is offered.
6. **Given** an administrator changes any of these settings, **When** the change is saved, **Then** an entry is written to the admin audit log naming the setting and the old and new values.

---

### User Story 7 - Everything is visible afterwards (Priority: P3)

Folder members can see what feeds and additions did in the folder's activity stream. Administrators can see, in the admin audit log, who created, changed, paused, resumed or deleted each feed, and each run with its result and how it was started.

**Why this priority**: Transparency is required for shared ownership, but it does not block the flows above.

**Independent Test**: Can be tested by performing one addition, one feed creation, one edit, one run and one pause, and checking that each appears in the activity stream and the admin audit log with the correct actor.

**Acceptance Scenarios**:

1. **Given** a folder member adds a link or creates, edits, pauses, resumes or deletes a feed, **When** the action completes, **Then** the folder's activity stream shows the action and the person who did it.
2. **Given** a feed updates its file, **When** the run completes, **Then** the activity stream entry names the feed and its creator.
3. **Given** a feed's sign-in details are changed, **When** the change is recorded, **Then** the audit entry says that the sign-in changed and does not contain the value.
4. **Given** a run completes, **When** the administrator reads the audit log, **Then** the entry shows the feed identifier, the address, the bytes downloaded, the result and how the run started (schedule, a user's "Run now", or a trigger with the caller's address).

---

### Edge Cases

- **Redirects**: The source answers with a redirect to another address (for example, a signed storage URL on another host). Each hop is followed up to five times, and every hop must pass the same address rule as the original address before it is contacted.
- **Source does not announce a size**: The size limit is then enforced while the content is being downloaded; the download is stopped and reported as failed once the limit is passed.
- **Budget estimate unknown**: When the source does not announce its size before download, the allowance check uses the feed's last downloaded size (or zero for a new feed), and the actual bytes are recorded afterwards.
- **File locked or open for editing by someone**: A feed run that cannot replace the file because of a lock counts as a failed run and is retried on the next scheduled time; the file is not partially written.
- **File deleted by a user**: Deleting the feed's file deletes the feed. Nothing is recreated automatically.
- **Folder moved or renamed**: The feed keeps running and continues to update the same folder.
- **Folder owner's account disabled or deleted**: Feeds in that folder are paused; the folder's members are notified.
- **Same source, different file names**: A feed's name is fixed at creation; a trigger may supply a different name for one run only.
- **Trigger body with an address that is not allowed**: The request is rejected before a run is queued, with the same message as an address that cannot be reached.
- **Trigger request while a run is already in progress**: The new request is queued and runs after the current one, so two runs never write the same file at once.
- **Minimum interval changed to be longer than an existing feed's schedule**: Existing feeds keep running at the new minimum interval; they are not paused.
- **Source returns an error page with a success status**: The content is treated as the feed's new content. Feeds do not validate content types in this version.
- **Empty or zero-byte response**: Treated as a failed run; the existing file is not replaced.
- **Public share visitors**: Visitors who open a folder through a public link (including links with upload permission) cannot add links or create feeds.
- **Team folders and external storage mounts**: The "Keep this up to date" option is not offered there in this version; one-off "Add from link" may still be offered only where it is supported by the folder type (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users MUST be able to add a file from a link from the "New" menu of any folder where they have upload permission.
- **FR-002**: The system MUST accept only `http` and `https` addresses for added links and feeds.
- **FR-003**: The system MUST check a link as soon as it is entered and show the user any problem before the addition starts, including the suggested file name.
- **FR-004**: The suggested file name MUST come from the source's content-disposition information when present, otherwise from the last path segment of the address. The user MUST be able to change it before adding.
- **FR-005**: If a file with the chosen name already exists in the target folder, the system MUST save the new file under a numbered name ("name (2).ext") and MUST NOT overwrite the existing file.
- **FR-006**: The system MUST refuse any addition whose announced size exceeds the administrator's maximum file size, before downloading any content. The default maximum is 2 GB.
- **FR-007**: The system MUST run the download in the background, show the user progress, and notify the user when the file is ready or when it failed, with the reason.
- **FR-008**: A failed download MUST NOT leave a partial file in the folder.
- **FR-009**: The user MUST be able to provide sign-in details (username and password, or token) for a single addition.

**Feeds: creation and schedule**

- **FR-010**: Users MUST be able to turn an added link into a feed with the schedule "every hour", "every day at a time", "every week on a day and time", or "when triggered".
- **FR-011**: Scheduled feeds MUST run no more often than the administrator's minimum interval (default one hour, range one hour to one week).
- **FR-012**: A newly created feed MUST start its first run immediately.
- **FR-013**: Feeds MUST NOT be offered in team folders (group folders) or external storage mounts in this version.
- **FR-014**: A feed MUST have a name, a source address, an optional sign-in, an optional signing secret, and a file name fixed at creation (applying the naming rules of FR-004 to the suggested name).

**Feeds: running and updating the file**

- **FR-015**: Each run MUST fetch the source address and compare the content with the content of the previous successful run.
- **FR-016**: When the content differs, the feed's existing file MUST be replaced in place, keeping its location, name, sharing links, and identifier, and the previous content MUST be kept as a version.
- **FR-017**: When the content is identical, the file MUST NOT be modified and no version MUST be created.
- **FR-018**: A run whose content is empty MUST be recorded as failed and MUST NOT replace the file.
- **FR-019**: After five consecutive failed runs, the feed MUST be paused automatically, and its creator and the folder owner MUST be notified.
- **FR-020**: Each run MUST be recorded with its time, result, size in bytes, and how it was started.
- **FR-021**: Runs MUST NOT write to the same file at the same time; a run requested while another is in progress for the same feed MUST wait for it to finish.
- **FR-022**: Multiple feeds MUST be able to run at the same time, so that one slow download does not delay other feeds.

**Feeds: sign-in and addresses**

- **FR-023**: Sign-in to a source MUST be one of: none, username and password, or token. Sign-in is sent to the source as part of the fetch.
- **FR-024**: Saved sign-in details MUST NOT be displayed again after they are saved, in any screen or response.
- **FR-025**: When editing a feed, the sign-in fields MUST show that details are saved and MUST keep them unless the editor enters new details or chooses "none".
- **FR-026**: Every source address (the feed's address, and any address given for a single trigger run or a single addition) MUST pass the address check: public addresses are allowed; private or internal addresses are allowed only if they match an entry in the administrator's internal hosts list; everything else is refused with "This address can't be reached from Nextcloud".
- **FR-027**: The address check MUST be repeated for every redirect hop before it is followed.
- **FR-028**: Saved sign-in details MUST be sent only to the host of the feed's saved address, never to a different host, including a host given for a single trigger run.
- **FR-029**: The address check result MUST be used for all later runs of the same feed, so that a scheduled run behaves exactly like the run the user saw succeed. A change to the address MUST repeat the check.

**Feeds: trigger**

- **FR-030**: "When triggered" feeds MUST have a trigger address that accepts a request from a client without a Nextcloud account or session.
- **FR-031**: A trigger request MAY include, in a JSON body, an address (used for this run only) and a file name (used for this run only). Without a body, the saved address and name are used.
- **FR-032**: A trigger request MUST be accepted with a "queued" response and the run MUST start without the caller waiting for it to complete.
- **FR-033**: A feed with a signing secret MUST reject a trigger request whose signature is missing or does not match the request body. The signature is an HMAC-SHA256 of the raw request body, computed with the feed's signing secret and sent in a request header.
- **FR-034**: A trigger request for a feed that does not exist, or that is paused, MUST be rejected as not found and MUST NOT start a run.
- **FR-035**: Trigger requests MUST be limited to 30 per feed per minute; requests above that limit MUST be rejected and MUST NOT start runs.
- **FR-036**: The trigger address MUST be visible to all folder members so they can configure their build systems.
- **FR-037**: The signing secret MUST be settable and replaceable by folder members under an "Advanced" section, and MUST NOT be displayed again after it is saved.

**Folder team management**

- **FR-038**: Every folder member with upload permission MUST be able to see, edit, pause, resume, delete and run every feed of the folder.
- **FR-039**: Folder membership for these permissions MUST be determined from the folder's current sharing when the action is performed, not from who created the feed.
- **FR-040**: Public link visitors, including visitors with upload permission through a public link, MUST NOT be able to add links or create or change feeds.
- **FR-041**: Deleting a feed MUST NOT delete the file it kept. Deleting the file MUST delete the feed.
- **FR-042**: Moving or renaming the folder MUST NOT stop the feed; the feed MUST follow the folder.

**Lifecycle and access**

- **FR-043**: When a feed's creator loses access to the folder (share removed or upload permission removed), the feed MUST be paused and every folder member MUST be notified with the feed's name and the reason.
- **FR-044**: When a feed's creator's account is disabled, the feed MUST be paused and the folder's members MUST be notified.
- **FR-045**: When a feed's creator's account is deleted, feeds the creator made in folders owned by someone else MUST be handed to the folder owner as their creator and MUST keep running.
- **FR-046**: Resuming a paused feed MUST make the member who resumed it the feed's creator.
- **FR-047**: Access and permission checks MUST be performed before any feed is run, resumed, edited or triggered, and on the server side for every request, not only in the user interface.
- **FR-048**: Feeds MUST NOT start a run for a creator who no longer has access at the time the run would start.

**Transfer allowance**

- **FR-049**: Each person MUST have a daily download allowance set by the administrator (default 10 GB; 0 means unlimited). Downloads from their added links and from feeds they created count against it.
- **FR-050**: Before a run or addition starts, the system MUST estimate its size and MUST NOT start it if the estimate would take the person over their allowance for the day. The person MUST be notified when this happens.
- **FR-051**: After a run or addition finishes, the bytes actually downloaded MUST be counted against the person's allowance for that day.

**Administration**

- **FR-052**: Administrators MUST be able to turn "Add from link" on or off (master switch for the feature), and to turn feeds on or off separately. Default: both on.
- **FR-053**: Administrators MUST be able to maintain the internal hosts list: host names and domain suffixes (`*.domain`), one per line.
- **FR-054**: Administrators MUST be able to set the maximum file size (default 2 GB; allowed range 1 MB to 50 GB), the daily allowance per person (default 10 GB; 0 means unlimited), and the minimum feed interval (default 1 hour; allowed range 1 hour to 1 week).
- **FR-055**: Changes to these settings MUST be recorded in the admin audit log with the setting name and the old and new values.

**Activity and audit**

- **FR-056**: The folder's activity stream MUST show: link added; feed created, edited, paused, resumed and deleted, each with the person who did it; and file updated by a feed, naming the feed and its creator.
- **FR-057**: The admin audit log MUST record: feed created, edited (listing the changed fields; for sign-in changes only the fact of the change), deleted, paused and resumed; and each run with the feed identifier, address, bytes, result and how it started (schedule, user "Run now", or trigger with the caller's address).
- **FR-058**: Audit and activity entries MUST NOT contain saved sign-in details or signing secrets.

**Notifications**

- **FR-059**: The system MUST notify the relevant users when: an addition succeeds or fails; a feed run fails; a feed is paused (with the reason); a daily allowance is reached.

### Key Entities

- **Feed**: A rule that keeps one file in a folder current. Attributes: name, folder, source address, file name, schedule (hourly, daily at a time, weekly on a day and time, or when triggered), paused state, consecutive failure count, last run (time, result, size), trigger address, creator, folder owner, and whether a signing secret is set. Relationships: belongs to one folder; produces one file; has many runs.
- **Feed run**: One fetch of a feed's source, with start time, how it started, result, bytes, and whether content changed.
- **Added link**: A one-off addition of a file from a link. Behaves like a feed with a single run and no schedule; it is not listed as a feed.
- **Sign-in details**: Username and password, or token, saved for a feed or a single addition. Stored protected, never displayed after saving.
- **Internal hosts entry**: A host name or domain suffix that the administrator has allowed feeds to reach on a private network.
- **Daily allowance usage**: Bytes downloaded by one person on one day, used to enforce the daily allowance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder member can add a file from a pasted link in no more than three actions (paste, optionally rename, confirm), and the file appears in the folder without the user downloading anything to their computer.
- **SC-002**: In 100% of feed runs where the source content is unchanged, the feed's file is left unmodified and no new version is created.
- **SC-003**: After 10 consecutive content changes by a feed, a share link to the feed's file still opens the latest content in 100% of checks.
- **SC-004**: A folder member who did not create a feed can change its source address, run it, and see the result without the creator's involvement, in 100% of test cases.
- **SC-005**: No addition or run whose announced size exceeds the maximum file size starts a download, in 100% of test cases.
- **SC-006**: When a creator loses access to a folder, the feed is paused and the folder's members are notified within 5 minutes, in 100% of test cases.
- **SC-007**: No person's downloads for a day exceed their daily allowance by more than zero bytes: no run or addition is started when its estimated size would exceed the remaining allowance.
- **SC-008**: 100% of feed changes, pauses, resumes, deletions and runs appear in the folder's activity stream or the admin audit log with the correct person or trigger caller.
- **SC-009**: A build pipeline can start a feed run with one request, and receives an acknowledgement within 2 seconds, in 99% of requests.
- **SC-010**: Requests to a trigger address with a missing or wrong signature, or for a paused feed, never start a run, in 100% of test cases.
- **SC-011**: Within the first three months after release, the share of uploads over 50 MB that re-upload a same-named file to the same folder within 48 hours drops from about 11% to under 4% in opted-in instances.
- **SC-012**: All four design partners (Appendix A of the PRD) can replace their current workaround (script, emailed drawing, manual download, or USB transfer) with a feed or an addition in their own environment before general availability.

## Assumptions

Decisions below resolve the open questions in the PRD (§14) and fill gaps in it. No question was left open for the reader.

- **Archives are not unpacked (PRD §14.1)**: Unpacking arrives in a later release (targeted at 37). Users who need the content of an archive add the archive as a file.
- **One file per feed, with versions (PRD §14.2)**: A feed keeps one file current. Keeping the last *n* dated files is not part of this release; versions are the only history mechanism.
- **No "feed" badge in the file list (PRD §14.3)**: The file list is not changed in this release. Feed information is shown in the Feeds tab and the activity stream.
- **Feeds tab is folder-only (PRD §14.4)**: The Feeds tab lists feeds of the folder it is opened on, not of its subfolders or parent.
- **Trigger requests and per-run addresses (security decision)**: A trigger body's address is accepted only if it passes the same address rule as a saved address (FR-026). A trigger request carries no session, so on a feed without a signing secret anyone who knows the trigger address can make Nextcloud fetch a per-run address that passes that rule. The specification keeps FR-031 for all feeds as the PRD describes; the rate limit in FR-035 is the only control on feeds without a signing secret. The security review before release should decide whether per-run addresses require a signing secret.
- **Credentials and redirects (security decision)**: Saved sign-in details are sent only to the saved address's host (FR-028). A redirect to another host does not receive them; the redirect is followed only if the new host passes the address rule (FR-027). A signed storage host that is not public must be added to the internal hosts list by the administrator, as the PRD example does for storage hosts on the site network.
- **Feed identifiers**: Trigger addresses use the feed's identifier. Identifiers are not secret; signing secrets are the control for who may start a run.
- **Team folders and external mounts**: "Keep this up to date" is not offered there in 36 (PRD §4). One-off "Add from link" is offered in those folders only if the folder already accepts uploads; otherwise it is hidden as well.
- **Folder owner's account**: Feeds write into the folder owner's storage and count against the owner's quota. If the folder owner's account is disabled or deleted, the feeds in that folder are paused and the folder's members are notified.
- **Lock conflicts**: A run blocked by a file lock counts as a failed run (FR-019 applies) and is retried at the next scheduled time; no content is written.
- **Notifications and activity wording**: Exact wording of notifications, activity entries and audit entries follows the examples in the PRD and the product's existing style; the spec fixes the content of each message, not its exact text.
- **Default limits**: 2 GB maximum file size, 10 GB daily allowance per person, 1 hour minimum interval, 30 trigger requests per feed per minute, and 5 consecutive failures before pausing. These are defaults that the administrator can change within the stated ranges, except the trigger rate limit, which is fixed in this release.
- **Connection behaviour**: No overall time limit on a download (large artefacts over slow site links), connect time limit of 30 seconds, up to five redirects, the instance's proxy settings are respected, and sources are identified with a Nextcloud crawler user agent.
- **Scheduling precision**: Scheduled feeds start within 5 minutes of their due time.
- **Pre-release admin changes**: The internal hosts list starts empty, so feeds reach only public addresses until an administrator adds hosts.
- **Deployment**: The feature is on by default in Nextcloud 36.0.0 for new and upgraded instances. A design-partner beta runs on 36 beta builds from 14 January 2027, and general availability is with 36.0.0. The feature freeze is 18 February 2027.
- **Out of scope**: two-way sync or uploads to the source; sources other than `http` and `https` (FTP, SFTP, SMB); mirroring websites or directory listings; archive unpacking.
- **Dependencies**: Existing sharing and permission model, file versions, trash bin, file locking, activity stream, notifications, admin audit log, and the instance's outbound request settings are reused as they are.
