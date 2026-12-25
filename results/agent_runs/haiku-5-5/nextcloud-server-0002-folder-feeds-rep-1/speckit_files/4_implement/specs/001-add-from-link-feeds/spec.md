# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-from-link-feeds` (spec directory only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Add from Link and Folder Feeds' (Draft v0.7, target Nextcloud 36)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link into a folder (Priority: P1)

A folder member is working in a folder and wants a file that lives on another system (a report, a drawing, a CSV). Today they download it, then upload it again. With this feature they choose "Add from link" from the New menu, paste the address, and Nextcloud downloads the file into the current folder in the background.

**Why this priority**: This removes the download-then-upload round trip for every user of the Files app. It delivers value on its own and is the foundation for folder feeds.

**Independent Test**: Paste a publicly reachable https address of a file into a folder where the user has Upload permission. The file appears in that folder under the suggested name, and the user receives a notification that it is ready.

**Acceptance Scenarios**:

1. **Given** a folder where the user has Upload permission, **When** the user adds a valid http or https link, **Then** the file is stored in that folder under the name the source suggests (or the last part of the address), and the user is notified when it is ready.
2. **Given** a file with the suggested name already exists in the folder, **When** the link is added, **Then** the new file is saved as "name (2).ext" and the existing file is unchanged.
3. **Given** the user has not yet pressed Add, **When** they paste a link, **Then** the address is checked immediately and any problem is shown in the dialog, and the user can change the file name before adding.
4. **Given** the address uses a scheme other than http or https (for example ftp), **When** the user tries to add it, **Then** the address is refused before anything is downloaded.
5. **Given** the source announces a file larger than the administrator's maximum file size, **When** the download would start, **Then** it is refused before any data is transferred and the user is told why.
6. **Given** a download fails part way through, **When** the failure is detected, **Then** no partial file remains in the folder and the user is notified of the failure and its reason.
7. **Given** a user who has no Upload permission on a folder, **When** they open the New menu in that folder, **Then** "Add from link" and "Keep this up to date" are not offered.

---

### User Story 2 - Keep a file in a folder up to date (Priority: P1)

A folder member turns a link into a **feed**: Nextcloud fetches the link on a schedule and keeps one file in the folder current. When the content at the source changes, the file is replaced in place and the earlier content is kept as a version, so share links, bookmarks and open Office documents keep pointing at "the latest report".

**Why this priority**: Recurring reports, build artefacts and open-data CSVs are the most frequent source of re-uploads (about 11% of large uploads are re-uploads within 48 hours). Keeping a file current is the second half of the core value.

**Independent Test**: Create an hourly feed for a link whose content changes. After the first run the file exists. After the source changes and the next scheduled run happens, the same file path contains the new content, the previous content is available as a version, and an existing share link to the file still opens the current content.

**Acceptance Scenarios**:

1. **Given** a folder member creates a feed with a schedule, **When** the feed is saved, **Then** the first run starts immediately and the feed's file appears in the folder.
2. **Given** a feed whose source content changed since the last run, **When** the scheduled run happens, **Then** the feed's file is replaced in place, the previous content is kept as a version, and existing share links to the file show the new content.
3. **Given** a feed whose source content is unchanged since the last run, **When** the scheduled run happens, **Then** the file is left untouched, no new version is created, and the run is recorded as "unchanged".
4. **Given** a feed, **When** the user chooses a schedule, **Then** the available schedules are every hour, every day at a chosen time, every week on a chosen day and time, and "when triggered".
5. **Given** a feed exists, **When** a member wants to change its file name, **Then** the file name can only be changed by editing the feed, not by a run that does not say so.
6. **Given** a feed's file is deleted by a user, **When** the next run would start, **Then** the feed itself is deleted and no new file is created.
7. **Given** a folder is moved or renamed, **When** scheduled runs continue, **Then** the feed keeps running and writes to the same folder.

---

### User Story 3 - The whole team manages the folder's feeds (Priority: P2)

Everyone who can add files to a folder sees the folder's feeds, can run, pause, resume, edit and delete any of them, and can fix a feed when the source moves. Nobody has to wait for the person who created the feed.

**Why this priority**: Teams need to keep working when the person who set up a feed is away. This is what makes feeds usable beyond a single person.

**Independent Test**: As a second folder member, open the Feeds tab of a folder created by someone else, change the source address of a feed, run it now, and see the result in the feed list.

**Acceptance Scenarios**:

1. **Given** a folder with feeds, **When** a folder member opens the folder's Feeds tab, **Then** every feed is listed with its name, source host, schedule, last run (time, result and size), next run, and the person who set it up.
2. **Given** a feed with saved sign-in details, **When** another member changes only the address and saves, **Then** the saved sign-in details are kept, and the sign-in fields show that credentials are saved and can be left empty to keep them.
3. **Given** a feed with saved sign-in details, **When** any member opens the edit form, **Then** the saved password or token is never shown.
4. **Given** a feed that is paused, **When** a folder member presses Resume, **Then** scheduled runs continue and the member who resumed it becomes the feed's creator.
5. **Given** a feed that has failed five runs in a row, **When** the fifth failure happens, **Then** the feed is paused and its creator and the folder owner are notified.
6. **Given** a feed, **When** a member presses Run now, **Then** a run starts without waiting for the next schedule and its result appears in the Feeds tab.

---

### User Story 4 - A build system or instrument triggers a feed (Priority: P2)

A release engineer or an instrument PC has no Nextcloud account. They call the feed's trigger address at the end of a build or export, optionally passing the address of this run's artefact, and Nextcloud fetches it immediately. Teams that need it can require every request to be signed with a shared secret.

**Why this priority**: Pipelines produce a new artefact on each build; a schedule would be late or wasteful. Trigger calls are how the feature integrates with existing build tooling.

**Independent Test**: Create a "when triggered" feed, send a POST to its trigger address without any Nextcloud login, and verify that a run starts and the file is updated. Then send the same request with a different address in the body and verify that this run fetches that address.

**Acceptance Scenarios**:

1. **Given** a "when triggered" feed, **When** a request is sent to its trigger address without a body, **Then** the feed fetches its saved address, the request is answered as accepted, and no Nextcloud login is required.
2. **Given** a trigger request with a body containing a different address, **When** the run starts, **Then** only this run fetches that address; the feed's saved address is unchanged.
3. **Given** a trigger request with a body containing a file name, **When** the run completes, **Then** the file has that name for this run only, and the feed's saved file name is unchanged.
4. **Given** a feed that has a signing secret, **When** a request arrives without a valid signature, **Then** it is refused as unauthorised and no run starts.
5. **Given** a feed that does not exist or is paused, **When** a request is sent to its trigger address, **Then** it is answered as not found and no run starts.
6. **Given** a feed, **When** more than 30 trigger requests arrive within one minute, **Then** the extra requests are refused as rate limited and do not add runs to the queue.
7. **Given** a trigger request with a body containing an address, **When** that address is not allowed by the address rules in this specification, **Then** the run does not start and the request is refused with the reason.

---

### User Story 5 - Feeds stop when their person goes (Priority: P2)

A feed runs on behalf of the person who created it. If that person loses access to the folder, or their account is disabled or deleted, the feed must not keep bringing files in unattended. Its members are told, and a member can take it over.

**Why this priority**: Files arriving from a feed nobody is responsible for is a governance and trust problem. Without this, the team-ownership promise in User Story 3 cannot be kept.

**Independent Test**: Remove a feed creator's Upload permission on a shared folder. Within the next schedule cycle, the feed is paused and the other folder members receive a notification naming the feed and the former creator. A member resumes the feed and becomes its creator.

**Acceptance Scenarios**:

1. **Given** a feed created by a member, **When** that member's share of the folder is removed or its Upload permission is taken away, **Then** the feed is paused and every other member of the folder is notified that it was paused because that person no longer has access.
2. **Given** a feed created by a member, **When** that member's account is disabled, **Then** the feed is paused and the folder's members are notified.
3. **Given** a feed created by a member, **When** that member's account is deleted, **Then** the feed is handed to the folder owner, keeps its schedule, and is not paused.
4. **Given** a paused feed after an access loss, **When** a member with Upload permission resumes it, **Then** that member becomes the feed's creator and its runs count against their transfer budget.

---

### User Story 6 - Administrators control the feature (Priority: P2)

An instance administrator can switch the feature off, decide which internal servers feeds may reach, cap the size of a single file, cap how much one person can download per day, and set the shortest allowed interval between scheduled runs. Every change is recorded.

**Why this priority**: The feature reaches outside the instance and can pull large amounts of data. Administrators need control before enabling it for their organisation.

**Independent Test**: As an administrator, turn off "Allow feeds". Feed creation is no longer offered and existing feeds stop running. Turn it back on, set a daily budget smaller than a feed's file size, and verify the run is skipped and the creator is notified.

**Acceptance Scenarios**:

1. **Given** "Allow add from link" is off, **When** a user looks at the New menu, **Then** "Add from link" and feed creation are not offered anywhere.
2. **Given** "Allow feeds" is off, **When** a user looks for feed creation, **Then** only Add from link remains available; existing feeds do not run.
3. **Given** a list of internal hosts (exact names or domain suffixes), **When** a feed or link points to a private address, **Then** it is accepted only if the host matches an entry in the list.
4. **Given** a feed whose expected download would exceed the creator's remaining daily budget, **When** its run is due, **Then** the run is skipped, the creator is notified that the budget was reached, and the run is recorded as skipped.
5. **Given** an administrator, **When** they change any feature setting, **Then** the change is recorded in the admin audit log with who changed it and the old and new values.
6. **Given** a setting value outside its allowed range (for example a maximum file size above 50 GB or a minimum interval below one hour), **When** the administrator saves it, **Then** the value is refused with the allowed range.

---

### Edge Cases

- A source returns a redirect to another storage host (for example a signed object-store address). Redirects are followed up to five hops, and the final address must also pass the address rules.
- A source sends a file with no `Content-Length`. The size check cannot run in advance; the download is stopped as soon as it exceeds the maximum file size, and the partial file is discarded.
- The source's `Content-Length` is missing for the budget check. The expected size falls back to the feed's last downloaded size, or zero if there is none.
- A source responds slowly for a long time (multi-gigabyte artefacts on site links). There is no overall time limit for a download; only the connection attempt has a time limit.
- Two feeds in the same instance run at the same moment (several background workers). Each feed runs independently, and a single feed never runs two of its own downloads at the same time.
- A feed's run is due while the same feed is already running (for example a Run now press during a scheduled run). The second request does not start a second download of the same feed.
- A feed's file was moved or renamed by a member. The next run still updates the file, as it is tracked by identity, not by path.
- A feed's file was locked by a user (file locking). The update waits or is recorded as failed with the reason; it does not overwrite a locked file silently.
- The folder is shared with several members, and the feed's creator has access through a group share that is removed. This counts as losing access.
- A feed's source address changes to a private host not on the internal hosts list. The edit is refused by the address check before it is saved.
- An administrator removes a host from the internal hosts list while feeds still point to it. The affected feeds are paused with a reason, and their members are notified.
- Folder owner account is disabled or deleted. Feeds written into that folder continue to write into the owner's storage under existing rules; no ownership handover is defined for the owner (see Assumptions).
- A trigger request arrives while a run for that feed is queued. The request is accepted and does not cause a second download of the same feed.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users MUST be able to add a file from a link from the New menu of any folder where they have Upload permission.
- **FR-002**: The system MUST accept only http and https addresses for links and feeds.
- **FR-003**: The system MUST suggest a file name from the name the source provides (HTTP content-disposition header) or, if none, from the last part of the address. The user MUST be able to change it before adding.
- **FR-004**: The system MUST check a link's address as soon as it is entered and show any problem before the user can add it.
- **FR-005**: If a file with the chosen name already exists in the folder, the system MUST store the new file under a name with a numeric suffix (for example "name (2).ext") and MUST NOT overwrite the existing file.
- **FR-006**: The system MUST refuse a file whose announced size is larger than the administrator's maximum file size, before any data is downloaded.
- **FR-007**: The system MUST stop a download that exceeds the maximum file size even when the source announced no size, and MUST leave no partial file behind.
- **FR-008**: Downloads MUST run in the background. The user MUST be notified when the file is ready, or told why it failed.

**Feeds: schedules and updates**

- **FR-009**: Users MUST be able to create a feed from the same dialog as Add from link, by choosing "Keep this up to date".
- **FR-010**: A feed's schedule MUST be one of: every hour, every day at a chosen time, every week on a chosen day and time, or when triggered.
- **FR-011**: The first run of a new feed MUST start immediately after the feed is created.
- **FR-012**: Each run MUST fetch the feed's address and compare the content with the content of the previous run.
- **FR-013**: When the content has changed, the system MUST replace the feed's file in place, keep the previous content as a version, and keep existing share links and open documents pointing at the same file.
- **FR-014**: When the content is unchanged, the system MUST leave the file untouched and MUST NOT create a version.
- **FR-015**: A feed's file name MUST be fixed when the feed is created. It MAY be changed by editing the feed, or for a single run by a trigger request that supplies a name.
- **FR-016**: Deleting a feed's file MUST delete the feed.
- **FR-017**: A feed MUST keep running when its folder is moved or renamed.
- **FR-018**: A feed MUST NOT run two downloads of itself at the same time.
- **FR-019**: Several feeds MUST be able to run at the same time.

**Feeds: sign-in and sharing**

- **FR-020**: A feed's source MAY require sign-in: none, username and password (HTTP Basic), or a token sent as a bearer token.
- **FR-021**: Saved sign-in details MUST be stored encrypted and MUST NEVER be shown again after they are saved, in any screen, response or log.
- **FR-022**: When a feed is edited without new sign-in details, the saved sign-in details MUST be kept. Choosing "none" MUST remove them.
- **FR-023**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder.
- **FR-024**: A feed MUST be paused automatically after five consecutive failed runs, and its creator and the folder owner MUST be notified.
- **FR-025**: Feed creators, and all folder members, MUST see the trigger address of "when triggered" feeds, with a way to copy it.
- **FR-026**: Users who do not have Upload permission on a folder, including public link visitors (also those with "allow upload and editing" links), MUST NOT be able to add links or create feeds.

**Feeds: triggers**

- **FR-027**: Each "when triggered" feed MUST have a trigger address that accepts a POST request without a Nextcloud session or login.
- **FR-028**: A trigger request MAY include, in an optional JSON body, an address to fetch for this run only and a file name for this run only.
- **FR-029**: A trigger request MUST NOT be able to fetch any address that the address rules of FR-035 to FR-037 would refuse for the feed.
- **FR-030**: A feed MAY have a signing secret. When it has one, every trigger request MUST carry a signature computed over the exact request body with that secret (HMAC-SHA256, sent in a request header); requests without a valid signature MUST be refused.
- **FR-031**: Trigger responses MUST be: accepted (run queued) when the request is valid; not found when the feed does not exist or is paused; unauthorised when the signature is wrong or missing.
- **FR-032**: Trigger requests MUST be limited to 30 per minute per feed. Requests above the limit MUST be refused and MUST NOT add runs to the queue.
- **FR-033**: Run now and trigger requests MUST start a run without waiting for the scheduled check.

**Address rules and internal systems**

- **FR-034**: Every link and feed address MUST be checked when it is entered and when a feed is created or its address is edited. The check result MUST be stored with the feed, and runs MUST reuse it.
- **FR-035**: Addresses that resolve to public hosts MUST be accepted.
- **FR-036**: Addresses that resolve to private or internal hosts MUST be accepted only when the host matches an entry in the administrator's internal hosts list (exact host names or domain suffixes).
- **FR-037**: Any other address MUST be refused with the message "This address can't be reached from Nextcloud".
- **FR-038**: Feeds MUST NOT require the instance-wide setting that allows all requests to internal addresses. That setting keeps its existing meaning for everything else.
- **FR-039**: Redirects MUST be followed for up to five hops, and every address reached by a redirect MUST pass the address rules of FR-035 to FR-037.
- **FR-040**: Outbound requests MUST respect the instance's proxy settings. The connection attempt MUST time out after 30 seconds; a download MUST NOT have an overall time limit.

**Transfer budget and limits**

- **FR-041**: The system MUST track how many bytes each user downloads through links and feeds per day.
- **FR-042**: Before a run starts, the system MUST compare the creator's usage today plus the expected size with the daily budget. Expected size is the size the source announces in advance, else the feed's last downloaded size, else zero.
- **FR-043**: If the expected size does not fit in the remaining budget, the run MUST be skipped, recorded as skipped, and the creator MUST be notified.
- **FR-044**: The bytes actually downloaded MUST be counted against the budget of the user who created the feed, or for links, the user who added it.
- **FR-045**: Usage records older than seven days MUST be removed automatically.

**Lifecycle and ownership**

- **FR-046**: Files written by feeds MUST be stored in the folder owner's storage and count against the owner's quota, as any upload into a shared folder does.
- **FR-047**: When a feed's creator loses access to the folder (their share is removed or its Upload permission is taken away), or their account is disabled, the feed MUST be paused and every other folder member MUST be notified with the feed name and the former creator's name.
- **FR-048**: Resuming a paused feed MUST make the member who resumes it the feed's creator.
- **FR-049**: When a feed's creator's account is deleted, feeds they created in folders owned by someone else MUST be handed to the folder owner and keep their schedule.
- **FR-050**: Fetched files MUST be ordinary files: versions, trash bin, file locking and file access control rules apply as for any other file in the folder.
- **FR-051**: The system MUST NOT write a fetched file over a file that is locked by another user; the run MUST be recorded as failed with that reason.

**Administration**

- **FR-052**: Administrators MUST be able to switch "Add from link" on or off; this switch covers the whole feature.
- **FR-053**: Administrators MUST be able to switch feed creation on or off separately.
- **FR-054**: Administrators MUST be able to maintain the internal hosts list, one entry per line.
- **FR-055**: Administrators MUST be able to set the maximum file size (default 2 GB, allowed range 1 MB to 50 GB).
- **FR-056**: Administrators MUST be able to set the daily transfer budget per person (default 10 GB; 0 means unlimited).
- **FR-057**: Administrators MUST be able to set the minimum interval between scheduled runs (default one hour; allowed range one hour to one week).
- **FR-058**: Every change to these settings MUST be recorded in the admin audit log.
- **FR-059**: When the administrator raises the minimum interval, existing scheduled feeds that run more often MUST be moved to the new minimum. Trigger-only feeds are not affected.

**Visibility and audit**

- **FR-060**: Activity MUST show, for the folder: link added, feed created, edited, paused, resumed and deleted (with who did it), and each file updated by a feed (with the feed name and its creator).
- **FR-061**: The admin audit log MUST record: feed created, edited (with the names of changed fields; sign-in changes are recorded as "sign-in changed" without the value), deleted, paused and resumed; and every run with its feed identifier, address, bytes, result and how it started (schedule, Run now by a user, or trigger with the caller's address).
- **FR-062**: Notifications MUST be sent for: link added (succeeded or failed), feed run failed, feed paused, transfer budget reached, and feed paused because its creator lost access.

**Scope**

- **FR-063**: The feature MUST be available in the Files app's default view, and the Feeds tab MUST be visible in the folder sidebar for folders where the user can manage feeds.
- **FR-064**: The "Keep this up to date" option MUST be hidden for group folders (Team folders) and external storage mounts.
- **FR-065**: The feature MUST be on by default for new and updated instances in release 36.0.0.

### Key Entities

- **Feed**: A recurring or triggered source of one file in one folder. Attributes: name, source address, the network class of that address (public or internal), the file name, the schedule, paused state, the folder it writes to, the person who created it, the folder owner at creation, sign-in details (kept private), signing secret (kept private), last run time, last result, last downloaded size, consecutive failure count, and the file it currently maintains.
- **Feed Run**: One attempt to fetch a feed's source. Attributes: the feed, when and how it started (schedule, Run now, trigger with caller address), the result (updated, unchanged, failed, skipped for budget), bytes downloaded, and the reason for failures.
- **Trigger Address**: The unique address of a "when triggered" feed. It has no login of its own; access is controlled by the optional signature.
- **One-off Link**: A link added once through Add from link. It is handled like a feed run but has no schedule and no ongoing file.
- **Transfer Usage**: The bytes a user downloaded through links and feeds on a given day.
- **Internal Hosts List**: The administrator's list of private host names and domain suffixes that feeds and links may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder member can add a file from a link in no more than three actions after opening the New menu, without downloading anything to their own device.
- **SC-002**: For at least 95% of scheduled runs where the source has changed, the updated file is in the folder within 10 minutes of the scheduled time.
- **SC-003**: After 100% of feed updates, existing share links to the feed's file open the new content without any change by the recipient.
- **SC-004**: Re-uploads of large files (over 50 MB) with the same name in the same folder within 48 hours fall from about 11% to under 4% of such uploads within six months of release, as measured by opted-in telemetry.
- **SC-005**: 100% of feed changes and feed runs appear in the folder's Activity or the admin audit log, as specified in FR-060 and FR-061.
- **SC-006**: 100% of link and feed requests to private addresses that are not on the internal hosts list are refused.
- **SC-007**: When a feed's creator loses access, the feed is paused and the folder's members are notified within 10 minutes.
- **SC-008**: No run starts that would exceed a person's daily transfer budget; every such run is skipped and reported to its creator.
- **SC-009**: A member who did not create a feed can fix a broken feed (change its address, supply sign-in details and run it) without help from its creator, in under five minutes, in a usability check with the design partners.
- **SC-010**: Support requests asking for a replacement for the unmaintained download-from-URL app fall by at least 80% in the two quarters after general availability.

## Assumptions

- **Scope for release 36**: The following PRD open questions are decided as out of scope for 36 and are not required by this specification: unpacking archives on arrival (PRD §14.1, planned for 37), keeping the last n dated files instead of versions (PRD §14.2), a "feed" badge in the file list (PRD §14.3), and listing feeds of subfolders on the parent folder (PRD §14.4). Feeds are listed only in the folder they belong to.
- **Non-goals inherited from the PRD**: no uploads back to the source, no FTP, SFTP or SMB sources, no whole-site or directory mirroring, and no feeds on group folders or external storage.
- **Address rules for trigger overrides**: The PRD does not state whether a trigger's address override is checked. It is checked with the same address rules as a feed address (FR-029), so that unauthenticated trigger callers cannot reach internal hosts that the feed itself could not reach.
- **Unsigned triggers**: The PRD makes the signing secret optional. Feeds without a secret accept unsigned trigger requests, so the trigger address itself must be treated as sensitive. Teams that need stronger protection are expected to set a secret.
- **Time zone for scheduled times**: "Every day at" and "every week on" times are interpreted in the instance's default time zone. The PRD does not specify this.
- **Partial downloads**: A failed or oversized download leaves no file and no version; the run is recorded as failed.
- **Failed runs**: The consecutive failure count resets after any successful run (updated or unchanged).
- **Creator changes after resume**: A resume by a member makes that member the creator. The budget and the "set up by" label follow the creator.
- **Account deletion**: Feeds handed over on account deletion (FR-049) keep running and are not paused, because the PRD requires that a team's report does not stop when a colleague's account is removed.
- **Folder owner account changes**: If the folder owner is disabled or deleted, no ownership handover for feeds is defined; feeds stay in the folder under existing storage rules. This is a gap to resolve in planning.
- **Internal host removal**: Removing a host from the internal hosts list pauses the affected feeds (see Edge Cases). This is the safe default for a configuration change.
- **Sign-in host binding**: Saved sign-in details are sent only to the host the run is fetching from the feed's own saved address. They are never sent to a host reached by a redirect, and a trigger override address on a different host is fetched without them. This is a decision taken to avoid leaking credentials to other hosts; the PRD describes sending the header with the trigger's URL without this restriction, so planning must confirm it.
- **Security note for review**: A trigger override on a feed with saved sign-in details can point the run at another host allowed by the address rules. The host-binding rule above prevents credential leakage, but the override itself remains available to any caller of an unsigned trigger address. Teams with sign-in should set a signing secret.
- **Notifications and Activity**: Existing notification and Activity mechanisms are used; no new delivery channel is introduced.
- **Telemetry**: Metrics in SC-004 use the existing opt-in telemetry; no new consent is needed.
- **Rollout**: The feature is enabled by default in 36.0.0. Design-partner beta builds from 14 January 2027 and feature freeze on 18 February 2027 are schedule constraints, not requirements of this specification.
- **Dependencies**: Existing sharing permissions, file versions, trash bin, file locking, user account events, Activity, notifications, admin audit log, and the instance's outbound proxy settings are reused. The feature does not change their behaviour.
- **Implementation detail deferred**: The PRD's component names, database tables, and internal class design are not part of this specification and are left to the planning step.
