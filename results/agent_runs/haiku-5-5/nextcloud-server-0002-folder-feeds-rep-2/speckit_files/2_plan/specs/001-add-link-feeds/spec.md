# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-link-feeds` (no branch created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Add from Link and Folder Feeds: let users add a file from a URL into a Files folder in one step, and keep a file in a folder current from a URL on a schedule or when an outside system triggers it. Target: Nextcloud 36. Source: PRD Draft v0.7 (7 December 2026)."

## Overview

Today, getting a file from another system into Nextcloud means downloading it and uploading it again, every time it changes. This feature adds two capabilities to the Files app:

- **Add from link**: a user pastes a web address and Nextcloud downloads the file into the current folder in the background.
- **Folder feeds**: a link can be turned into a *feed*. A feed keeps one file in a folder current, either on a schedule or whenever an outside system (for example a build server) calls the feed's trigger address. Earlier content stays available as versions, so share links and bookmarks to "the latest report" keep working.

Feeds belong to the folder, not to the person who created them. Anyone who can add files to the folder can see, run, pause, edit and delete its feeds, so a feed does not depend on one person being reachable.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A folder member wants a file that lives on another system in their Nextcloud folder, without downloading and re-uploading it.

**Why this priority**: This is the core value of the feature and the smallest slice that delivers it on its own. Feeds and triggers build on the same address checks and download path.

**Independent Test**: Open a folder with upload permission, choose "Add from link", paste a reachable file address, press Add, and confirm the file appears in the folder with the expected name and content.

**Acceptance Scenarios**:

1. **Given** a user with upload permission on a folder, **When** they choose "Add from link", paste a reachable `https` address of a PDF and press Add, **Then** a placeholder with a progress indicator appears, and when the download completes the PDF is in the folder and the user receives a notification that it is ready.
2. **Given** the add dialog is open, **When** the user pastes an address, **Then** Nextcloud checks the address immediately and proposes a file name taken from the download's suggested name or, if none, from the last part of the address.
3. **Given** a proposed file name, **When** the user edits it before pressing Add, **Then** the file is saved under the edited name.
4. **Given** a folder that already contains a file with the chosen name, **When** the download completes, **Then** the new file is saved as "name (2).ext" and the existing file is not changed.
5. **Given** an address that is not `http` or `https`, **When** the user pastes it, **Then** Nextcloud refuses it before any download starts and explains why.
6. **Given** a user without upload permission on a folder, **When** they open that folder, **Then** "Add from link" is not offered.
7. **Given** a download that fails (source unreachable, source returns an error), **When** the failure happens, **Then** no file is created and the user receives a notification that says why the download failed.

---

### User Story 2 - Keep a file current on a schedule (Priority: P1)

A team member wants a report or data export in a folder to stay up to date automatically, without anyone re-downloading it.

**Why this priority**: Scheduled feeds are the main reason teams adopt the feature (the nightly report, the daily open-data CSV). Together with Story 1 this is the first complete slice that removes the manual round trip.

**Independent Test**: Create an hourly feed for a URL whose content changes, wait for a scheduled run (or press Run now), and confirm the feed's file has the new content, the previous content is available as a version, and the file's address is unchanged.

**Acceptance Scenarios**:

1. **Given** a user with upload permission, **When** they tick "Keep this up to date", pick a schedule and press Create feed, **Then** the feed is listed in the folder's Feeds tab and its first run starts immediately.
2. **Given** a feed whose source content has changed since the last successful run, **When** the scheduled time arrives, **Then** the feed's file is replaced with the new content, the previous content is kept as a version, and the file keeps the same name, location and sharing settings.
3. **Given** a feed whose source content is unchanged since the last successful run, **When** the scheduled time arrives, **Then** the file is left untouched, no new version is created, and the run is recorded as "unchanged".
4. **Given** a feed, **When** a user opens the Feeds tab, **Then** each feed shows its name, source host, schedule, last run (time, result, size), next run, and the person who set it up.
5. **Given** a feed on the "Every day at…" or "Every week on…" schedule, **When** the time is reached, **Then** the run starts at that time in the instance's default time zone.
6. **Given** a feed, **When** a user presses Run now, **Then** a run starts without waiting for the next scheduled time.
7. **Given** a feed, **When** a run fails, **Then** the file is not changed, the failure reason is recorded on the feed, and the previous file content remains available.
8. **Given** a feed that has failed five runs in a row, **When** the fifth failure is recorded, **Then** the feed is paused and its creator and the folder owner are notified.

---

### User Story 3 - Let a build system trigger a run (Priority: P1)

A release engineer wants a build pipeline to tell Nextcloud that a new artefact is ready, with one line at the end of the pipeline, and without giving the build system a Nextcloud account.

**Why this priority**: Build-triggered feeds are the first design-partner requirement and remove the need for each team to maintain its own upload script.

**Independent Test**: Create a "When triggered" feed, copy its trigger address, send a POST request to it with no account and no session, and confirm a run starts and the feed's file is updated.

**Acceptance Scenarios**:

1. **Given** a "When triggered" feed, **When** the feed is created, **Then** the feed shows its trigger address with a copy control to folder members.
2. **Given** a trigger address, **When** a POST request arrives with no body, **Then** the request is accepted, a run starts using the feed's saved address, and the response indicates the run is queued.
3. **Given** a trigger address, **When** a POST request arrives with a JSON body containing `url`, **Then** the run fetches that address instead of the saved one, for this run only; the saved address does not change.
4. **Given** a trigger address, **When** the JSON body contains `name`, **Then** the file written by this run uses that name and the feed remembers the new name.
5. **Given** a trigger request whose `url` is not allowed by the rules in Story 6, **When** it arrives, **Then** the run is refused and the response explains why, and no download starts.
6. **Given** a feed with a signing secret, **When** a trigger request arrives without a valid signature for its body, **Then** the request is rejected as unauthorized and no run starts.
7. **Given** a feed with a signing secret and a correctly signed request, **When** it arrives, **Then** the run starts.
8. **Given** a paused or non-existent feed, **When** a trigger request arrives, **Then** the request is refused as not found and no run starts.
9. **Given** a pipeline that sends more than 30 trigger requests per minute for one feed, **When** the 31st arrives in that minute, **Then** it is rejected as rate limited and no further run is queued.

---

### User Story 4 - Manage the folder's feeds as a team (Priority: P2)

Any member of a folder needs to fix, pause, resume, run or delete a feed, even if someone else created it.

**Why this priority**: This is the team-ownership promise (G3). It matters as soon as feeds exist, but a single user can still use feeds without it.

**Independent Test**: As a second folder member, edit the URL of a feed created by someone else, save, press Run now, and confirm the run result appears in the Feeds tab.

**Acceptance Scenarios**:

1. **Given** a feed created by user A, **When** user B with upload permission on the folder opens the Feeds tab, **Then** B can see, edit, pause, resume, delete and run the feed.
2. **Given** user B edits the source address of a feed and saves, **When** the save succeeds, **Then** the new address is used from the next run and the change is recorded in Activity.
3. **Given** a feed with saved sign-in details, **When** user B edits the feed and leaves the sign-in fields empty, **Then** the saved sign-in details are kept and the fields show "Saved — leave empty to keep".
4. **Given** a feed whose sign-in details were saved, **When** anyone opens the edit form, **Then** the saved password or token is never displayed.
5. **Given** a paused feed, **When** a member presses Resume, **Then** the feed runs on its schedule again and the member becomes the feed's creator.
6. **Given** a feed, **When** a member deletes the feed, **Then** the feed and its schedule are removed and the file it kept remains in the folder.
7. **Given** a feed, **When** the file the feed keeps is deleted from the folder, **Then** the feed is deleted as well.
8. **Given** a public link to the folder (including links that allow upload and editing), **When** a visitor opens it, **Then** they cannot add links, create feeds or see trigger addresses.

---

### User Story 5 - Reach sources that require sign-in (Priority: P2)

A user needs to fetch a file from a site that requires a username and password or an access token.

**Why this priority**: Several design partners' sources (instrument exports, subcontractor portals) are behind a login. Without it those teams keep their workarounds.

**Independent Test**: Add a link to a protected file, choose username and password, provide the credentials, and confirm the download succeeds; then confirm the credentials are not shown again anywhere.

**Acceptance Scenarios**:

1. **Given** the add or feed dialog, **When** the user chooses "Sign in to this site", **Then** they can choose none, username and password, or token.
2. **Given** username and password sign-in, **When** the download runs, **Then** the source receives the credentials as a Basic sign-in on the request.
3. **Given** token sign-in, **When** the download runs, **Then** the source receives the token as a Bearer sign-in on the request.
4. **Given** a source that redirects the download to a different host, **When** the redirect is followed, **Then** the sign-in details are not sent to the other host.
5. **Given** a feed with saved sign-in details, **When** an editor changes the source address to a different host and does not enter new sign-in details, **Then** the saved details are not reused and the editor is asked to enter them again.
6. **Given** a feed with saved sign-in details, **When** an editor chooses "none", **Then** the saved details are removed.

---

### User Story 6 - Reach internal systems without opening the instance (Priority: P2)

An administrator wants feeds to reach the internal build servers, site file servers and lab instruments their organisation uses, while the instance stays closed to other internal addresses.

**Why this priority**: This is what makes the feature usable for the design partners (G4), but the public-internet path works without it.

**Independent Test**: With an internal host listed by the administrator, add a link to a file on that host and confirm it succeeds. Remove the host from the list and confirm the same link is refused with a clear message.

**Acceptance Scenarios**:

1. **Given** a public address, **When** a user adds it as a link or feed, **Then** the address is accepted.
2. **Given** an address on a private network whose host name matches an entry in the administrator's internal hosts list (exact name or a `*.` domain suffix), **When** a user adds it, **Then** the address is accepted and marked as internal.
3. **Given** an address on a private network that is not in the internal hosts list, **When** a user adds it, **Then** the address is refused with "This address can't be reached from Nextcloud".
4. **Given** a redirect from an allowed source to a storage host, **When** the storage host is private and not in the internal hosts list, **Then** the redirect is refused and the run fails with a clear reason.
5. **Given** an internal feed whose host the administrator later removes from the list, **When** its next run starts, **Then** the run is refused with the same message and counts as a failed run.
6. **Given** any configuration, **When** feeds are used, **Then** the instance's general setting for allowing requests to local addresses is not changed or required.

---

### User Story 7 - Feeds stop safely when their owner loses access (Priority: P2)

A feed runs on behalf of the person who set it up. When that person leaves the folder or their account is disabled or removed, the folder's members must know, and no files should keep arriving unattended.

**Why this priority**: This protects the team from surprise files (G6), which is the main risk of letting anyone create feeds.

**Independent Test**: Remove the creator's share from a folder with an active feed and confirm the feed is paused and the folder's members receive the notification; then have another member resume it and confirm they become the creator.

**Acceptance Scenarios**:

1. **Given** a feed created by user A, **When** A's share of the folder is removed or A's upload permission is taken away, **Then** the feed is paused and every member who can manage the folder's feeds is notified with: "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** a paused feed after such an event, **When** any member resumes it, **Then** that member becomes the feed's creator and the feed's budget use is charged to them.
3. **Given** a feed created by user A, **When** A's account is disabled, **Then** A's feeds are paused and notified as above.
4. **Given** a feed created by user A who has been deleted, in a folder owned by someone else, **When** the deletion happens, **Then** the feed is handed to the folder owner, is not paused, and continues to run.
5. **Given** a paused feed, **When** its schedule would otherwise run, **Then** no run starts.

---

### User Story 8 - Administrators control the feature (Priority: P2)

An administrator wants to switch the feature off, limit file sizes, cap how much one person can download per day, and set how often feeds may run.

**Why this priority**: Admins need these controls before they can enable the feature on production instances (G5). They are not needed for a single-user test.

**Independent Test**: In the administration settings, lower the daily budget and maximum file size, then confirm a download over the limit is refused before it starts.

**Acceptance Scenarios**:

1. **Given** the administration settings for Files, **When** an administrator turns off "Allow add from link", **Then** both Add from link and feeds disappear from the Files app for all users.
2. **Given** "Allow feeds" is turned off, **When** users open the add dialog, **Then** "Keep this up to date" is not offered, but Add from link still works.
3. **Given** a maximum file size, **When** a source announces a larger file, **Then** the download is refused before it starts and the user is told the limit.
4. **Given** a source that does not announce its size, **When** the download exceeds the maximum, **Then** the download is stopped and the run or add fails with the limit as the reason.
5. **Given** a daily budget per person, **When** a person's feeds and links would download more than the budget that day, **Then** the run or add is not started, the person is notified that the budget is reached, and the feed is not paused.
6. **Given** a daily budget of 0, **When** downloads occur, **Then** there is no daily limit.
7. **Given** a minimum feed interval, **When** a user creates or edits a feed, **Then** schedules more frequent than the minimum are not offered.
8. **Given** any change in these settings, **When** the administrator saves it, **Then** the change is recorded in the admin audit log.

---

### User Story 9 - Everything is visible afterwards (Priority: P3)

Folder members and administrators need to see what feeds did and who set them up.

**Why this priority**: Required for trust and support, but the feature works without it.

**Independent Test**: Create, edit, pause and run a feed, then check the folder's Activity stream and the admin audit log for one entry per change and per run.

**Acceptance Scenarios**:

1. **Given** a folder, **When** a link is added or a feed is created, edited, paused, resumed or deleted, **Then** the folder's Activity stream shows the action and the person who did it.
2. **Given** a feed run that updates the file, **When** it completes, **Then** Activity shows "Nightly report updated `report.pdf` — feed set up by Jakob".
3. **Given** a feed created, edited, paused, resumed or deleted, **When** the change is saved, **Then** the admin audit log records it, including which fields changed; sign-in changes are recorded as "sign-in changed" without any value.
4. **Given** any feed run, **When** it finishes, **Then** the admin audit log records the feed ID, the source address, bytes downloaded, the result, and how the run started (schedule, Run now by a named user, or trigger with the caller's IP address).

---

### Edge Cases

- A run starts while a previous run of the same feed is still downloading: only one run per feed is active at a time; additional triggers or Run now presses during a run are queued once and run after it finishes, and are not run in parallel.
- Two feeds in the same instance run at the same time, including one slow multi-gigabyte download: other feeds still run on their own schedules.
- The source returns an empty body or an error page with status 200: the run fails if the body is empty; otherwise the content is treated as the new file (no content sniffing).
- The source redirects more than five times, or in a loop: the run fails with a clear reason after the fifth hop.
- A file's suggested name contains path separators or characters not allowed in file names: they are replaced before the name is used.
- The folder's owner has no free quota for the new file: the run fails, the reason is recorded, and the existing file is not changed.
- The feed's file is moved or renamed by a member: the feed keeps running and writes to the file wherever it now is.
- The folder is renamed or moved: the feed keeps working and follows the folder.
- A feed is requested for a Team folder or external storage mount: the "Keep this up to date" option is not offered there (see Assumptions for Add from link in these locations).
- A trigger request asks for a `name` that already belongs to another file in the folder: the name rule for collisions applies (`name (2).ext`) and the feed keeps the name that was actually used.
- A trigger request body is not valid JSON or has fields of the wrong type: the request is refused as a bad request and no run starts.
- The daily budget is almost used: a run whose expected size does not fit is skipped rather than started and cut short.
- The creator's account is disabled and re-enabled later: the feed stays paused until a member resumes it.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users MUST be able to add a file from a link from the New menu of any folder where they have upload permission. Only `http` and `https` addresses are accepted.
- **FR-002**: The proposed file name MUST come from the source's suggested download name when present, otherwise from the last part of the address. The user MUST be able to change it before adding.
- **FR-003**: If a file with the chosen name already exists in the folder, the new file MUST be saved as "name (2).ext" (and so on), and existing files MUST NOT be changed.
- **FR-004**: A download MUST be refused before it starts when the source announces a size larger than the administrator's maximum file size. If no size is announced, the download MUST stop as soon as it exceeds the maximum.
- **FR-005**: Downloads MUST run in the background, show a placeholder with progress in the folder, and notify the user on success or on failure with the reason.
- **FR-006**: Nextcloud MUST check the address as soon as it is entered in the add or feed dialog and show a problem before the user presses Add or Create feed.

**Feeds: creation and schedule**

- **FR-007**: The add dialog MUST offer "Keep this up to date", which creates a feed for the same address. The option MUST NOT be offered in Team folders or external storage mounts.
- **FR-008**: Feed schedules MUST be one of: every hour; every day at a chosen time; every week on a chosen day and time; or only when triggered.
- **FR-009**: Scheduled times MUST be interpreted in the instance's default time zone.
- **FR-010**: The administrator MUST be able to raise the minimum interval between scheduled runs (default one hour; range one hour to one week). Schedules more frequent than the minimum MUST NOT be offered.
- **FR-011**: Creating a feed MUST start its first run immediately.
- **FR-012**: Any folder member MUST be able to edit a feed's name, source address, sign-in details, schedule and signing secret.

**Feeds: runs and updates**

- **FR-013**: Each run MUST fetch the feed's source address and compare the content with the last successful run. If the content is different, the feed's file MUST be replaced with the new content, with the previous content kept as a version.
- **FR-014**: A replaced feed file MUST keep its name, location, sharing settings, and identity, so that existing share links and bookmarks keep pointing at it.
- **FR-015**: If the content is unchanged, the file MUST NOT be modified and no version MUST be created. The run MUST be recorded as "unchanged".
- **FR-016**: The feed's file name MUST be chosen when the feed is created (following FR-002 and FR-003) and MAY be changed by editing the feed or by a trigger run (FR-023).
- **FR-017**: A failed run MUST NOT change the feed's file. The failure reason MUST be recorded on the feed.
- **FR-018**: A feed MUST pause after five consecutive failed runs. When it pauses, its creator and the folder owner MUST be notified. A notification MUST also be sent on the first failure after a successful run.
- **FR-019**: The Feeds tab MUST list every feed in the folder with: name, source host, schedule, last run (time, result, size), next run, and the person who set it up.
- **FR-020**: Only one run per feed MAY be active at a time. Runs requested while one is active MUST be queued so that at most one further run is pending.
- **FR-021**: Feeds MUST be able to run in parallel with each other so that one slow download does not delay other feeds.

**Trigger**

- **FR-022**: "When triggered" feeds MUST have a trigger address. A POST request to it MUST start a run without requiring a Nextcloud account or session, and MUST return "accepted" with the run marked as queued.
- **FR-023**: The trigger request MAY include a JSON body with `url` (fetch this address for this run only) and `name` (file name for this run only). Without a body, the feed's saved address is used.
- **FR-024**: A `url` given in a trigger request MUST pass the same address rules as the feed's own address (FR-034 to FR-037) and the same size and budget limits. If it does not, the request MUST be refused with the reason and no download MUST start.
- **FR-025**: A feed MAY have a signing secret. When it has one, every trigger request MUST carry a signature of the raw request body made with that secret, and requests with a missing or wrong signature MUST be refused as unauthorized.
- **FR-026**: A trigger request for a feed that does not exist or is paused MUST be refused as not found, and no run MUST start.
- **FR-027**: Trigger requests MUST be limited to 30 per feed per minute; further requests in that minute MUST be refused as rate limited.
- **FR-028**: A body that is not valid JSON or has the wrong field types MUST be refused as a bad request.
- **FR-029**: The trigger address and the feed's signing secret MUST only be shown to folder members who can manage feeds.

**Sign-in**

- **FR-030**: Sources MAY be accessed with no sign-in, with a username and password (sent as HTTP Basic sign-in), or with a token (sent as a Bearer sign-in).
- **FR-031**: Saved sign-in details, saved signing secrets, and tokens MUST NEVER be shown again after they are saved, and MUST NOT appear in Activity, notifications, or the audit log.
- **FR-032**: When a feed is edited, leaving sign-in fields empty MUST keep the saved details. Entering new details MUST replace them. Choosing "none" MUST remove them. If the source address host changes in an edit, saved details MUST NOT be reused and the editor MUST enter them again.
- **FR-033**: Sign-in details MUST only be sent to the host named in the feed's (or trigger's) address, never to a different host reached by redirect.

**Address rules and network**

- **FR-034**: Public addresses MUST be accepted.
- **FR-035**: Addresses on private networks MUST be accepted only when their host name matches an entry in the administrator's internal hosts list. Entries are exact host names or `*.` domain suffixes. Any other address MUST be refused with "This address can't be reached from Nextcloud".
- **FR-036**: Redirects MUST be followed up to five times. Each redirect target MUST pass the same address rules; a refused target MUST fail the run with the reason.
- **FR-037**: A feed's address rules MUST be checked again at the start of each run, so that an administrator's change to the internal hosts list takes effect on the next run.
- **FR-038**: Using feeds or links MUST NOT require or change the instance's general setting that allows requests to local addresses.

**Storage, permissions and ownership**

- **FR-039**: Files written by feeds and by Add from link MUST be ordinary files of the folder owner, and MUST count against the folder owner's quota. A run that cannot store its file MUST fail with the reason.
- **FR-040**: Every member with upload permission on a folder MUST be able to see, edit, pause, resume, delete and run every feed of that folder.
- **FR-041**: The creator of a feed MUST be recorded. Resuming a paused feed MUST make the member who resumes it the creator.
- **FR-042**: Deleting a feed MUST NOT delete the file it kept. Deleting the feed's file MUST delete the feed.
- **FR-043**: Renaming or moving the folder MUST NOT affect its feeds.
- **FR-044**: Files kept by feeds and files added from links MUST follow the normal rules for versions, trash bin, file locking and file access controls.
- **FR-045**: Public link visitors, including visitors to links that allow upload and editing, MUST NOT be able to add links, create feeds, or see trigger addresses.

**Lifecycle of a feed's creator**

- **FR-046**: When a feed's creator loses access to the folder (their share is removed or their upload permission is removed), or their account is disabled, the feed MUST be paused and every member who can manage the folder's feeds MUST be notified with: "The feed '<name>' was paused because <creator> no longer has access. Resume it to take it over."
- **FR-047**: When a feed's creator's account is deleted and the folder is owned by someone else, the feed MUST be handed to the folder owner as its creator and MUST NOT be paused.
- **FR-048**: A paused feed MUST NOT run on its schedule or on trigger requests until it is resumed.

**Limits and budget**

- **FR-049**: Each person MUST have a daily download budget across their feeds and their Add from link operations (default 10 GB; 0 means unlimited). Before a run or add starts, its expected size (the announced size, else the feed's last size, else zero) MUST be checked against the budget. A run or add that does not fit MUST NOT start, and the person MUST be notified that the budget is reached. A skipped run MUST NOT count as a failed run.
- **FR-050**: Bytes actually downloaded MUST be counted against the budget of the person who created the feed or started the add.
- **FR-051**: Administrators MUST be able to set the maximum file size (default 2 GB; range 1 MB to 50 GB).

**Administration**

- **FR-052**: Administrators MUST be able to configure, in one settings section: a switch for Add from link (which also turns off feeds), a switch for feeds, the internal hosts list, the maximum file size, the daily budget per person, and the minimum feed interval.
- **FR-053**: Changes to these settings MUST apply to runs that start after the change.
- **FR-054**: The feature MUST be on by default for new and updated instances in Nextcloud 36.0.0.

**Activity, audit and metrics**

- **FR-055**: Folder Activity MUST show: link added; feed created, edited, paused, resumed and deleted, each with the person who did it; and each feed run that updates a file, naming the file and the feed's creator.
- **FR-056**: The admin audit log MUST record: feed created, edited (with changed fields; sign-in changes recorded as "sign-in changed" without values), deleted, paused and resumed; each run with feed ID, source address, bytes, result, and how it started (schedule, Run now by a named user, or trigger with the caller's IP address); and each change to administration settings.
- **FR-057**: If the instance has opted in to telemetry, the feature MUST report links added, feeds by schedule type, runs per day, median run size, share of runs skipped because content was unchanged, and re-upload rate for large files.

### Key Entities *(include if feature involves data)*

- **Feed**: A recurring or triggered link to a source that keeps one file in a folder current. Key attributes: name, source address, schedule, file name, the folder it belongs to, its creator, paused state, sign-in details (stored, never shown), optional signing secret (stored, never shown), last run outcome and size, consecutive failure count, trigger address.
- **Feed run**: One attempt to fetch a feed's source. Key attributes: feed, start method (schedule, Run now by a named user, trigger with caller address), result (updated, unchanged, failed, skipped for budget), bytes downloaded, reason on failure.
- **Add from link operation**: A one-time download of a link into a folder. Key attributes: target folder, chosen file name, result, bytes. Treated like a feed run for budgets and audit, but is not listed as a feed.
- **Daily transfer usage**: Bytes downloaded by one person on one day, used to enforce the daily budget. Kept for a short period only.
- **Internal host entry**: A host name or `*.` domain suffix the administrator has allowed for private-network access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder member can add a file from a reachable link to the folder with three actions (open New, paste the link, press Add) and without leaving the Files app.
- **SC-002**: For 95% of scheduled feed runs, the run starts within 10 minutes of its scheduled time.
- **SC-003**: For 95% of accepted trigger requests, the run starts within one minute of the request.
- **SC-004**: Once a feed has replaced a file, the file's address, name and sharing settings are unchanged in 100% of replacements.
- **SC-005**: No file arrives from a feed whose creator has lost access, has been disabled, or has been deleted, after the event (verified in acceptance testing for each case).
- **SC-006**: A member other than the creator can change the source address of a feed and run it within five minutes, without the creator's involvement.
- **SC-007**: In acceptance testing, no run or add ever starts when the person's remaining daily budget is smaller than the expected size.
- **SC-008**: Sign-in details and signing secrets appear in zero places after they are saved: the feed screen, Activity, notifications and the audit log.
- **SC-009**: Every feed change and feed run appears in the folder's Activity and the admin audit log within one minute of happening.
- **SC-010**: Within two quarters of general availability, the re-upload rate for files larger than 50 MB falls from about 11% to under 4%, and the number of support requests asking for a replacement for the unmaintained third-party download app falls by at least 80%.

## Assumptions

Decisions made in place of clarification questions (no clarification was available; each choice below was made to keep scope and risk as the PRD intends):

- **Archives (PRD §14.1)**: Unpacking archives is out of scope for this feature, consistent with the PRD non-goals. Files are stored as delivered.
- **Keeping the last *n* files (PRD §14.2)**: Out of scope. A feed keeps one file; earlier content is kept as versions only.
- **Feed badge in the file list (PRD §14.3)**: Out of scope for this feature.
- **Feeds tab on parent folders (PRD §14.4)**: Out of scope. The Feeds tab lists only the feeds of the folder it is opened on.
- **Sign-in when the host changes (PRD §6.3 vs. security)**: Saved sign-in details are reused only for the same host (FR-032). A changed host requires new details, which prevents saved credentials from being sent to a new host.
- **Redirect sign-in (security)**: Sign-in details are never forwarded to another host reached by redirect (FR-033).
- **Address rules at run time**: Feeds re-check address rules at each run rather than reusing the creation-time result (FR-037). This keeps administrator changes to internal hosts effective. This is a deliberate deviation from the PRD's wording that a run "reuses" the check.
- **Trigger `url` and `name` (security)**: The trigger's `url` is subject to the same address, size and budget rules (FR-024). A trigger `name` that differs from the current name renames the feed's file on that run; share links to the old name will stop resolving to the file, and this is accepted as the price of the per-run name option in the PRD.
- **Trigger without a signing secret**: The PRD allows unsigned triggers. Feed IDs are sequential and therefore guessable, so an unsigned trigger lets anyone who knows a feed ID start its run. The only effect is an extra run of a feed that is already configured by its folder. The trigger address is shown only to folder members (FR-029). Teams that need stronger protection are expected to set a signing secret. Recommended for review: consider a random trigger token in the address in a later version.
- **Redirect limit and loops**: Five hops, as the PRD states (FR-036).
- **Time zone**: Scheduled times use the instance's default time zone; per-user time zones are out of scope.
- **Daily budget day boundary**: The budget day is the server's calendar day in UTC, so it resets at the same moment for all users.
- **Budget notifications**: At most one "budget reached" notification per person per day, to avoid repeated messages from hourly feeds.
- **Failure notifications**: To avoid a message per hour from a broken hourly feed, a failure notification is sent on the first failure after a success and on the pause; intermediate failures are recorded but not notified.
- **Pause recipients**: "Every member who can manage the folder's feeds" means the folder owner and every user with upload permission on the folder at the time of the event.
- **Disabled-account feeds**: Feeds paused because their creator's account was disabled stay paused after the account is re-enabled; a member must resume them.
- **Feeds in Team folders and external storage (PRD §4)**: The "Keep this up to date" option is hidden there. Add from link to these locations follows the same upload-permission rule as any other folder and is not explicitly excluded by the PRD; it is therefore allowed where upload is permitted.
- **Duplicate-run queueing (FR-020)**: A single queued follow-up run is enough, since a second run would fetch the same content. This keeps the queue small under misconfigured pipelines.
- **Empty bodies**: A source that returns an empty body fails the run; other content is stored as delivered, with no inspection of its type.
- **File names**: Names are sanitised (characters not allowed in file names or path separators are replaced) before use.
- **Source transfer time**: Downloads have no overall time limit (large artefacts take a long time on site links), but the connection attempt times out after 30 seconds. Instance proxy settings are respected.
- **User agent**: Requests identify themselves with a Nextcloud server identifier that includes the server version.
- **Plain HTTP sources**: `http` addresses are allowed, as the PRD requires. Sign-in details sent to plain `http` addresses are visible to the network; administrators are responsible for choosing the sources.
- **Feed interval and run order**: The 5-minute scheduling granularity of the feed scheduler is an implementation detail; the user-facing promise is SC-002.
- **Delivery in slices**: Priorities define natural delivery slices: Stories 1 to 3 (P1) form the first deliverable; Stories 4 to 8 (P2) and Story 9 (P3) follow. This is a suggestion for planning, not a change to the PRD's single release.
- **Existing platform services**: Versions, trash bin, file locking, file access controls, notifications, Activity, the admin audit log, and the instance's outbound request settings already exist and are reused.
- **Dependencies**: Upload permission and share state of folder members are read from existing sharing data; no change to sharing rules is required.
- **Constitution**: The project constitution at `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied as gates in this specification.
