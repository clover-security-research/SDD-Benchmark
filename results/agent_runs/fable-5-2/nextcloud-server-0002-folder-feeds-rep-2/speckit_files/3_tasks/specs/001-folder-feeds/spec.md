# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds (Draft v0.7, 7 December 2026, target Nextcloud 36). Add two things to the Files app: *Add from link* (paste a URL, the file is downloaded into the current folder in the background) and *Folder feeds* (keep one file in a folder current from a URL, on a schedule or when a build system calls the feed's trigger URL, with earlier content kept as versions). Feeds belong to the folder and its members; admins control internal hosts, size and daily budget; everything is visible in Activity and the audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A person working in a folder picks *New → Add from link*, pastes a web address, optionally adjusts the suggested file name or enters sign-in details for the source site, and presses **Add**. The file is downloaded in the background into the folder; the person is notified when it is ready or told why it failed.

**Why this priority**: This removes the download-then-upload round trip, the single most requested item (19% of Files requests in the 2026 enterprise survey), and it is the base every other story builds on.

**Independent Test**: In a folder where the tester may upload, add a link to a publicly reachable file and confirm the file appears in the folder with the right name and content, and that a notification arrives.

**Acceptance Scenarios**:

1. **Given** a folder where the user may upload, **When** they paste an `https` address of a reachable file and press **Add**, **Then** a placeholder with progress appears, the file arrives in the folder and the user gets a "ready" notification.
2. **Given** a pasted address, **When** the dialog checks it, **Then** a file name is suggested (the name the source announces, else the last part of the address) and the user can change it before adding.
3. **Given** a file with the same name already exists in the folder, **When** the link is added, **Then** the new file is stored as `name (2).ext` and the existing file is untouched.
4. **Given** the source announces a size above the admin's maximum file size, **When** the user presses **Add**, **Then** the download is refused before it starts with a message naming the limit.
5. **Given** the source announces no size or a wrong one, **When** the download passes the maximum file size or the user's remaining daily budget, **Then** it is stopped, nothing is stored in the folder and the user is told why.
6. **Given** an address that is not `http`/`https`, or that points at a network location Nextcloud may not reach, **When** it is pasted, **Then** the dialog refuses it immediately with "This address can't be reached from Nextcloud" and nothing is fetched.
7. **Given** a user with read-only access to a folder, or a visitor on a public link (including an "Allow upload and editing" link), **When** they look at the *New* menu or call the feature directly, **Then** Add from link is not offered and any direct attempt is refused.
8. **Given** the source answers with an error (for example "not found" or "sign-in required"), **When** the download runs, **Then** no file is created and the failure notification states the reason.

---

### User Story 2 - Keep a file up to date with a scheduled feed (Priority: P2)

In the same dialog the person ticks **Keep this up to date**, picks a schedule (every hour, every day at a time, every week on a day and time) and presses **Create feed**. The first run starts immediately. From then on Nextcloud fetches the address on schedule and keeps one file in the folder current; earlier content remains available as versions, so share links, favourites and open documents keep pointing at the same file.

**Why this priority**: This is what stops the daily re-upload habit (about 11% of large uploads today) and is the main ask of three of the four design partners.

**Independent Test**: Create an hourly feed for an address whose content the tester can change; confirm the first run creates the file, a later run after a content change replaces the file in place with the old content as a version, and a run without a change leaves the file untouched.

**Acceptance Scenarios**:

1. **Given** a folder where the user may upload, **When** they create a feed, **Then** the first run starts at once and the folder's **Feeds** tab lists the feed with name, source host, schedule, last run (time, result, size), next run and who set it up.
2. **Given** a feed whose source content changed since the last run, **When** a run completes, **Then** the feed's file is replaced in place, the previous content is available as a version, and existing share links and favourites still point at the file.
3. **Given** a feed whose source content is unchanged, **When** a run completes, **Then** the file, its modification time and its versions are untouched and the run is recorded as "unchanged".
4. **Given** a feed whose source fails five times in a row, **When** the fifth run fails, **Then** the feed pauses and its creator and the folder owner are notified.
5. **Given** a folder inside a Team folder, on external storage, received from another server, or end-to-end encrypted, **When** the user opens the dialog, **Then** **Keep this up to date** is not offered, and a direct attempt to create a feed there is refused.
6. **Given** a file named like the feed's file already exists in the folder and does not belong to the feed, **When** the feed is created, **Then** the feed's file gets a non-conflicting name (`name (2).ext`); the existing file is never overwritten.
7. **Given** the feed's file is deleted, **When** the deletion completes, **Then** the feed is deleted too; **Given** the folder is renamed or moved within its owner's files, **Then** the feed stays with it.

---

### User Story 3 - A team looks after its folder's feeds (Priority: P3)

Everybody who can upload to a folder can see all of its feeds, run them now, pause, resume, edit and delete them, so that a feed does not depend on the person who set it up being reachable. Editing an address on the same site keeps the saved sign-in details without revealing them.

**Why this priority**: Without it a feed breaks whenever its creator is away (the Ostara and Halvorsen case); it is what makes feeds a team feature rather than a personal one.

**Independent Test**: User A creates a feed with sign-in details in a folder shared with user B with upload permission. As B, change the path of the address, save without entering sign-in details, press **Run now** and confirm the run succeeds; confirm B never sees the saved sign-in details.

**Acceptance Scenarios**:

1. **Given** a folder member who did not create a feed, **When** they open the Feeds tab, **Then** they see the feed and can run, pause, resume, edit and delete it.
2. **Given** a feed with saved sign-in details, **When** a member edits it, **Then** the sign-in fields show "Saved — leave empty to keep" and the saved values are never displayed or returned.
3. **Given** a feed with saved sign-in details, **When** a member changes the address to another path on the same site and leaves the sign-in fields empty, **Then** the saved details are kept and used.
4. **Given** a feed with saved sign-in details, **When** a member changes the address to a different site (different host, port, or from `https` to `http`), **Then** the save is accepted only if they enter new sign-in details or pick "none"; the saved details are never sent to the new site.
5. **Given** someone who is not a member of the folder (no access, read-only access, public link), **When** they try to list, view or change the folder's feeds by any route, **Then** they are refused and learn nothing about the feeds, including whether they exist.
6. **Given** a member presses **Run now**, **When** the run completes, **Then** its result appears in the Feeds tab and the downloaded amount counts against that member's daily budget.

---

### User Story 4 - A build system triggers a feed (Priority: P4)

A release engineer creates a *When triggered* feed, copies its trigger URL from the Feeds tab and adds one line to the end of the build pipeline. Each call starts a run; a call may name the artefact address for that run and a file name. Teams that can sign their requests add a signing secret.

**Why this priority**: It is Nordwind's primary ask and replaces shared service accounts, but it depends on feeds existing (Story 2) and adds an entry point that needs no Nextcloud account, so it carries the most risk.

**Independent Test**: Create a *When triggered* feed, call its trigger URL with a single command from a machine with no Nextcloud session, and confirm a run is queued and the file is updated; repeat with a per-run address on the same site; confirm calls with a wrong trigger URL, a wrong signature or an address on another site are rejected.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** a member opens the Feeds tab, **Then** the trigger URL is shown with a copy button; it contains a secret part that cannot be guessed or derived from the feed's number.
2. **Given** the trigger URL, **When** an outside system sends a request to it with no body, **Then** the answer is "accepted, run queued" and the feed's saved address is fetched.
3. **Given** a call that names an address for this run on the same site as the feed's saved address, **When** the run executes, **Then** that address is fetched for this run only and the saved address is unchanged.
4. **Given** a call that names an address on a different site than the feed's saved address, **When** it is received, **Then** it is rejected, nothing is fetched and the feed's sign-in details are sent nowhere.
5. **Given** a call that names a file name for this run, **When** the run executes, **Then** the feed's file carries that name from this run on; a name containing a folder path or not allowed for files is rejected; if another file already has that name the run fails without touching that file.
6. **Given** a feed with a signing secret, **When** a call arrives without a valid signature of its body, **Then** it is rejected and no run is queued.
7. **Given** a trigger URL for a feed that does not exist, is paused, whose secret part is wrong, or while the feature is switched off, **When** it is called, **Then** the answer is "not found" in every case, indistinguishable from each other.
8. **Given** a pipeline loop calling the trigger URL continuously, **When** more than 30 calls arrive within a minute for one feed, **Then** further calls are refused until the rate drops and no extra runs are queued.
9. **Given** a member suspects the trigger URL has leaked, **When** they choose **Regenerate trigger URL**, **Then** the old URL stops working immediately.

---

### User Story 5 - Admins stay in control, including internal systems (Priority: P5)

An administrator opens *Admin settings → Files → Add from link and feeds*, switches the features on or off, lists the internal hosts feeds may reach, and sets the maximum file size, the daily transfer budget per person and the minimum feed interval.

**Why this priority**: The feature is usable on public sources without it, but two design partners (Nordwind, Halvorsen) need internal hosts, Marlow needs the budget, and admins need the switch before enabling the feature at all.

**Independent Test**: With the internal hosts list empty, confirm an address on the internal network is refused; add its host name to the list and confirm the same address now works while another internal address is still refused; set a small budget and confirm a download exceeding it is stopped.

**Acceptance Scenarios**:

1. **Given** an empty internal hosts list, **When** a user adds a link whose host resolves to a private network address, **Then** it is refused with "This address can't be reached from Nextcloud".
2. **Given** `*.halvorsen-site.internal` in the internal hosts list, **When** a user adds a link to `files.steelworks-sub.halvorsen-site.internal`, **Then** it is accepted and fetched; a link to an internal host not on the list is still refused.
3. **Given** a feed on a listed internal host, **When** the source redirects to a host that is neither public nor on the list, **Then** the run fails with the same "can't be reached" reason and nothing is fetched from that host.
4. **Given** a feed on a listed internal host, **When** the admin removes the host from the list, **Then** the next run fails with the "can't be reached" reason.
5. **Given** a daily budget of 10 GB and a user who has used 9.5 GB today, **When** a 1 GB download would run for them, **Then** it is skipped (if the size is announced) or stopped at the budget (if not), and the user is notified that the budget is reached.
6. **Given** "Allow add from link" is off, **When** any user opens the *New* menu, **Then** neither Add from link nor feeds are offered, direct attempts are refused, no scheduled, manual or triggered run starts, and existing feeds are kept for when it is switched on again.
7. **Given** the admin raises the minimum feed interval to one day, **When** an hourly feed is next due, **Then** it runs at most once a day and hourly can no longer be chosen for new feeds.
8. **Given** any change to these settings, **When** it is saved, **Then** it is recorded in the admin audit log.

---

### User Story 6 - Feeds stop when their person goes (Priority: P6)

A feed runs on behalf of the person who set it up. When that person can no longer upload to the folder, or their account is disabled or deleted, the feed pauses and the folder's members are told. Any member can resume it and thereby take it over.

**Why this priority**: It prevents files arriving from a feed nobody is responsible for. It matters as soon as teams change, but only after feeds are in use.

**Independent Test**: User B creates a feed in a folder shared by user A. Remove B's share; confirm the feed is paused, does not run, and members are notified. As A, resume it and confirm A is now shown as the person who set it up.

**Acceptance Scenarios**:

1. **Given** a feed whose creator's share is removed or loses Upload permission, **When** the change is saved, **Then** the feed pauses and the folder's members get: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."*
2. **Given** a feed whose creator lost access in a way that is not a direct change of their share (left the group the folder is shared with, the share expired, a parent folder's share changed), **When** the feed's next run is due or triggered, **Then** the run does not fetch anything, the feed pauses and members are notified as above.
3. **Given** a feed whose creator's account is disabled or deleted, **When** that happens, **Then** the feed pauses and members are notified; it is not handed to anyone automatically.
4. **Given** a feed paused because its creator lost access, **When** a current folder member resumes it, **Then** that member becomes the feed's creator, later runs count against their budget and Activity names them.
5. **Given** a paused feed, **When** its schedule comes due, *Run now* is pressed or its trigger URL is called, **Then** no run starts.

---

### User Story 7 - Everything is visible afterwards (Priority: P7)

Folder members see in Activity when links are added and feeds are created, changed, paused, resumed, deleted or update a file. Administrators find every feed change and every run in the admin audit log.

**Why this priority**: Needed for trust and for compliance at the design partners, but it adds no capability of its own.

**Independent Test**: Create, edit, run, pause, resume and delete a feed and trigger it once from outside; confirm each step appears in the folder's Activity and in the audit log with the expected details and without any secret.

**Acceptance Scenarios**:

1. **Given** a feed updates its file, **When** a member opens Activity, **Then** they see *"Nightly report updated `report.pdf` — feed set up by Jakob"*.
2. **Given** a member edits a feed's sign-in details, **When** the admin reads the audit log, **Then** the entry says "sign-in changed" and contains no value.
3. **Given** a run started by a trigger call, **When** the admin reads the audit log, **Then** the entry shows the feed, the source address without credentials, the bytes transferred, the result and the caller's network address.
4. **Given** an address that contains a query string, **When** it appears in Activity, notifications or the audit log, **Then** the query string's values are not shown.

---

### Edge Cases

- **Source lies about or omits its size**: limits are enforced on the bytes actually received; an over-limit download is stopped and no partial file reaches the folder.
- **Source stalls or drips data**: a run that receives nothing for 5 minutes, or lasts longer than 24 hours, fails.
- **Source answers with a sign-in or error page**: only a successful answer is stored; an error answer never replaces the feed's file.
- **Announced file name contains a path or forbidden characters** (`../`, `/`, names the instance does not allow): it is reduced to a plain, allowed file name or the run fails; a fetch can never write outside the target folder.
- **Address contains a user name and password** (`https://user:pass@host/…`): refused with a hint to use *Sign in to this site*.
- **Redirect loop or more than 5 redirects**: the run fails.
- **Redirect to another site while signed in**: the redirect is followed if the new host is allowed, but the sign-in details are not sent to it.
- **Host name starts resolving to a different kind of address after the feed was created** (public → private, or listed → unlisted): the rule is applied to the address actually contacted on every run, so the run fails.
- **Two runs of the same feed overlap** (schedule, *Run now* and trigger at once): runs of one feed never execute at the same time; they are carried out one after another.
- **Several downloads for the same person at once**: together they cannot exceed the person's daily budget.
- **Owner's storage quota is full**: the run fails with that reason; the existing file is untouched.
- **The feed's file is locked or open for editing**: the run fails and is retried at the next occasion; the lock is respected.
- **The feed's file is renamed by a member**: the feed follows the file and shows the new name. **Moved out of the folder**: treated like deletion, the feed is deleted.
- **The folder is deleted**: its feeds do not run while it is in the trash bin, work again if it is restored, and are deleted when it is deleted permanently.
- **The folder is moved into a Team folder, external storage or someone else's shared folder, or its ownership is transferred**: the feed follows the folder to its current owner where feeds are supported; where they are not, it pauses and members are told why.
- **A user loses access between pressing Add and the download finishing**: the file is not stored and the user is notified.
- **A member edits a feed while it is running**: the running run finishes with the settings it started with.
- **A one-off link's download fails**: it is not retried automatically; the user is notified and can add the link again.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: The Files app MUST offer *New → Add from link* in every folder where the signed-in user may upload, and nowhere else.
- **FR-002**: The system MUST accept only `http` and `https` addresses, and MUST refuse addresses that embed a user name or password.
- **FR-003**: The system MUST suggest a file name from the name the source announces, else from the last part of the address, and let the user override it. Whatever its origin, the name MUST be a plain file name that the instance allows for ordinary uploads; it MUST never place a file outside the target folder.
- **FR-004**: If a file with that name exists, Add from link MUST store the new file as `name (2).ext` (same rule as "keep both" for uploads) and never overwrite.
- **FR-005**: The system MUST refuse a download before it starts when the announced size exceeds the admin's maximum file size, and MUST stop a download in progress as soon as the received amount exceeds it.
- **FR-006**: Downloads MUST run in the background, show progress in the folder, and notify the user on success or on failure with the reason.
- **FR-007**: A file added from a link MUST be stored as if the adding user had uploaded it: the same permission, quota, file-name, locking, versioning, trash-bin and file access control rules apply, and the user's permission is checked again when the file is stored.

**Feeds**

- **FR-008**: A user who may upload to a folder MUST be able to create a feed there with a display name, an address, a file name, optional sign-in details, an optional signing secret and one schedule: hourly, daily at a time, weekly on a day and time, or *When triggered*.
- **FR-009**: Feeds MUST NOT be creatable or runnable in Team folders, on external storage, in folders received from another server, or in end-to-end encrypted folders. This MUST be enforced by the server, not only by hiding the option.
- **FR-010**: The first run of a feed MUST start when the feed is created. Scheduled feeds MUST then run on their schedule, never more often than the admin's minimum interval.
- **FR-011**: Each run MUST fetch the source. If the content differs from the content of the last successful run, the feed's file MUST be replaced in place (same file identity; share links, favourites and open documents keep working) with the previous content kept as a version. If it is identical, the file MUST be left untouched.
- **FR-012**: A feed MUST only ever write to its own file. It MUST NOT overwrite, rename or delete any other file, whether through creation, editing, or a per-run file name.
- **FR-013**: A run MUST store content only when the source answers successfully; error answers MUST count as a failed run and leave the file untouched.
- **FR-014**: Feed-written files MUST be subject to the same quota, locking, versioning, trash-bin and file access control rules as an upload by the feed's creator into that folder; storage counts against the folder owner's quota.
- **FR-015**: Runs of the same feed MUST NOT overlap. Runs of different feeds MUST be able to proceed side by side so one large download does not delay others.
- **FR-016**: A run MUST fail if it receives no data for 5 minutes, exceeds 24 hours, follows more than 5 redirects, or exceeds a limit (FR-005, FR-036).
- **FR-017**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner. A successful run resets the count. Runs skipped for budget reasons do not count as failures.
- **FR-018**: Deleting the feed's file, or moving it out of the folder, MUST delete the feed. Renaming or moving the folder MUST keep the feed. Feeds MUST NOT run while their folder is in the trash bin and MUST be deleted with it.

**Team management**

- **FR-019**: A *folder member* is the folder's owner or anyone who currently may upload to it through a share. Every folder member MUST be able to see, run, pause, resume, edit and delete every feed of the folder. Public link visitors are never folder members.
- **FR-020**: Every feed operation (list, view, create, edit, delete, run, pause, resume, regenerate trigger URL) MUST check, on the server and before doing anything, that the caller is a folder member of the feed's current folder at that moment. Non-members MUST receive no information about a folder's feeds.
- **FR-021**: The Feeds tab MUST list for each feed: name, source host, schedule, last run (time, result, size), next run, who set it up, who last changed it, whether it is paused and why, and for *When triggered* feeds the trigger URL with a copy button.
- **FR-022**: Sign-in to the source MUST support none, user name and password, or a token. Saved sign-in details and signing secrets MUST be stored protected, MUST never be shown or returned again to anyone, and MUST only be reported as "set" or "not set".
- **FR-023**: When a feed is edited, saved sign-in details MUST be kept only if the address stays on the same site (same scheme, host and port). If the site changes, the editor MUST enter new sign-in details or choose "none"; otherwise the edit is refused.
- **FR-024**: Sign-in details MUST be sent only to the site of the feed's saved address. They MUST NOT be sent to another site reached through a redirect or named in a trigger call.
- **FR-025**: *Run now* MUST start a run immediately; its transfer counts against the daily budget of the member who pressed it.

**Trigger**

- **FR-026**: Each *When triggered* feed MUST have a trigger URL containing a secret part of high randomness that is unrelated to the feed's number. Calling it requires no Nextcloud account and no further credential unless the feed has a signing secret.
- **FR-027**: A valid call MUST queue a run and be answered with "accepted, run queued". Calls for a feed that does not exist, has a wrong secret part, is paused, or while the feature is off MUST all be answered identically with "not found".
- **FR-028**: A call MAY name an address for this run. It MUST be on the same site (scheme, host, port) as the feed's saved address and MUST pass the address rules (FR-031 – FR-034); otherwise the call is rejected and nothing is fetched. The saved address is not changed.
- **FR-029**: A call MAY name a file name for this run. It MUST satisfy FR-003 and FR-012; the feed's file then carries that name from this run on.
- **FR-030**: When a feed has a signing secret, every call MUST carry a valid signature of the request body made with that secret; calls without one MUST be rejected without queuing a run. Calls per feed MUST be limited to 30 per minute, and repeated wrong calls from one origin MUST be slowed down. Members MUST be able to regenerate the trigger URL; the old one stops working immediately.

**Reachable addresses**

- **FR-031**: An address is reachable if its host resolves to public addresses, or if its host name matches an entry of the admin's internal hosts list. Everything else MUST be refused with "This address can't be reached from Nextcloud", with the same message whatever the underlying reason.
- **FR-032**: Internal hosts list entries are exact host names or `*.` domain suffixes. Matching is on the host name only; an address written as a bare private network address never matches. Loopback and link-local addresses (including cloud metadata services) MUST never be reachable, even through a listed name.
- **FR-033**: The rule MUST be applied when a link is added and when a feed is created or its address is edited (for immediate feedback), and again on every run, to the address actually contacted and to every redirect step, using the internal hosts list as it is at that moment. A result from an earlier check MUST NOT make a later request more permissive.
- **FR-034**: The immediate address check in the dialog MUST be limited per user so it cannot be used to probe the network.

**Admin control**

- **FR-035**: Admins MUST have: *Allow add from link* (master switch for both features, default on), *Allow feeds* (default on), *Internal hosts* (default empty), *Maximum file size* (default 2 GB, 1 MB – 50 GB), *Daily transfer budget per person* (default 10 GB, 0 = unlimited), *Minimum feed interval* (default 1 hour, 1 hour – 1 week). Switches MUST be enforced on the server for creation, for every run and for trigger calls. Switching off keeps existing feeds but stops them running.
- **FR-036**: The daily budget MUST be enforced on the bytes actually received per person per day. A run whose announced or last known size does not fit MUST be skipped; a run in progress MUST be stopped when the budget is reached; simultaneous downloads for one person MUST NOT together exceed it. Bytes of stopped and failed downloads count. The person is notified when their budget is reached.
- **FR-037**: The instance's existing global setting for allowing requests to local servers keeps its meaning; feeds do not require it and do not change it.

**Lifecycle**

- **FR-038**: A feed runs on behalf of its creator. Before every run the system MUST verify that the creator's account is enabled and that the creator is still a folder member; if not, nothing is fetched, the feed pauses and the folder's members are notified. The same MUST happen promptly when the creator's share is removed or loses Upload permission, or their account is disabled or deleted.
- **FR-039**: A feed paused because its creator lost access MUST be resumable by any current folder member, who thereby becomes its creator. Resuming a feed paused for another reason leaves the creator unchanged.
- **FR-040**: Feeds MUST never be reassigned to another person automatically.

**Visibility**

- **FR-041**: The folder's Activity MUST show to folder members: link added, feed created, edited, paused, resumed, deleted (with who did it), and file updated by a feed (naming the feed and its creator).
- **FR-042**: The admin audit log MUST record: feed created, edited (which fields changed), deleted, paused, resumed, trigger URL regenerated; every run with feed, source address, bytes, result and how it was started (schedule, *Run now* with the user, trigger with the caller's network address); rejected trigger calls; and every change of the admin settings.
- **FR-043**: Sign-in details, signing secrets, the secret part of trigger URLs and the values of address query strings MUST never appear in Activity, notifications, the audit log or error messages.
- **FR-044**: Notifications MUST be sent for: one-off link succeeded, run failed, feed paused (with reason), budget reached.
- **FR-045**: Opt-in usage statistics MUST cover: links added, feeds by schedule type, runs per day, median run size, share of unchanged runs, and re-upload rate for large files.

### Key Entities

- **Feed**: A standing instruction attached to one folder to keep one file current from one address. Has a display name, source address, file name and the file it maintains, schedule, sign-in kind and protected sign-in details, optional protected signing secret, trigger secret (for *When triggered*), creator (the person it runs for), last editor, paused state and reason, consecutive failure count, and the result of the last run (time, outcome, size, content fingerprint). Follows the folder when it is moved or renamed.
- **One-off link**: A single download of one address into one folder for one user; exists only until its download has succeeded or failed.
- **Run**: One attempt to fetch a feed's source: how it was started (first run, schedule, *Run now*, trigger), by whom or from where, the address fetched, bytes received, outcome (updated, unchanged, failed with reason, skipped for budget).
- **Folder member**: The folder owner or a person who currently may upload to the folder through a share. Determined at the moment of each operation and each run, never remembered.
- **Daily transfer usage**: Bytes downloaded on behalf of one person on one day, compared with the admin's daily budget; kept for 7 days.
- **Admin settings**: The two switches, the internal hosts list, maximum file size, daily budget per person and minimum feed interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a link into a folder in one step and under 30 seconds of their own time, without the file passing through their device.
- **SC-002**: On opted-in instances, the share of large uploads (over 50 MB) that are re-uploads of the same file name into the same folder within 48 hours falls from about 11% to under 4% within two releases.
- **SC-003**: Support tickets asking for an "upload from URL" replacement fall from about 25 per quarter to under 5 within two quarters of general availability.
- **SC-004**: A build pipeline can be connected with a single added command line and no Nextcloud account; all four design partners have retired their workaround by general availability.
- **SC-005**: In 100% of tested cases a folder member other than the creator can repair a feed whose source path changed, without knowing the saved sign-in details and without help from the creator or an admin.
- **SC-006**: Share links and favourites pointing at a feed's file keep working across 100% of feed updates.
- **SC-007**: No feed fetches anything after its creator has lost access to the folder or their account; the pause and notification happen no later than the next due run.
- **SC-008**: No person's downloads exceed the daily budget by more than the size of one in-flight data chunk, and no stored file exceeds the maximum file size, whatever the source announces.
- **SC-009**: In security testing, no request from the feature reaches a non-public address whose host is not on the admin's list, and saved sign-in details reach no site other than the one they were saved for, including through edits, redirects and trigger calls.
- **SC-010**: Every feed change and every run can be found in the admin audit log, and no secret can be found in Activity, notifications or logs.
- **SC-011**: One slow download of maximum size does not delay other feeds' runs by more than their normal schedule granularity (5 minutes) on an instance with several background workers.

## Assumptions

**Decisions where this specification tightens or departs from the PRD** (nobody was available for clarification; each was decided for the safer reading that still serves the design partners' stated needs, and should be confirmed with the PRD's authors):

- **Trigger URLs carry a secret.** The PRD's trigger URL contains only the feed's sequential number and makes the signing secret optional, so anyone on the internet could start runs on any feed by counting. The trigger URL therefore contains an unguessable part (FR-026). It is still one copy-paste and one command line, so Nordwind's "one curl line, no signing code" holds; the URL's shape differs from the PRD's example.
- **A per-run address must be on the feed's own site.** The PRD lets a trigger call name any address. Combined with saved sign-in details and the write into the folder, a caller could have the server fetch arbitrary (including internal) addresses, receive the feed's credentials, and plant content behind existing share links. Restricting it to the saved address's site (FR-028) covers Nordwind's per-build artefact paths.
- **Saved sign-in details are tied to the site they were entered for.** The PRD keeps them on any address edit, which would let any folder member redirect a feed to a server they control and collect the credentials. Keeping them only for same-site edits (FR-023, FR-024) covers Ostara's "export path changed" case. They are likewise not forwarded across redirects to other hosts.
- **Address rules are checked on every run and every redirect.** The PRD stores the result of the first check on the feed and reuses it, which would let an "internal" feed later reach any internal address (through redirects, per-run addresses, changed name resolution or after the admin removes the host). FR-033 replaces the stored result. Redirects to storage hosts (Halvorsen's artefact store, object stores) keep working if those hosts are public or listed; admins must list internal redirect targets.
- **The creator's access is verified on every run**, not only on direct share changes, because access is also lost through group membership, share expiry and changes to parent folders (FR-038).
- **A deleted account pauses its feeds.** The PRD contradicts itself: goal G6 says feeds stop when the account is removed, the system design hands them silently to the folder owner. G6 wins (FR-040): the owner would otherwise run, and be charged for, a feed with someone else's saved credentials without knowing. Any member can resume with one click.
- **Limits are enforced on bytes received**, not only on the size the source announces, and there is a stall limit and a 24-hour ceiling, because sources can omit or misstate their size and the PRD sets no overall time limit (FR-005, FR-016, FR-036).
- **Files are written with the creator's rights.** The PRD writes from the folder owner's perspective with no acting user. The outcome required here is that permission, access control, locking and file-name rules apply as for an upload by the creator (FR-007, FR-014); how that is achieved is for planning.
- **A feed only writes its own file** (FR-012). The PRD does not say what happens when a feed's (per-run) file name matches another file; overwriting would let upload-only members replace files they may not edit.
- **Restrictions hidden in the interface are also enforced on the server** (Team folders, external storage, public links, switches), per the repository's contribution rules.
- **Audit log and Activity show addresses without credentials or query values**; the PRD logs the full address, which often carries access tokens.

**Other assumptions**

- "Upload permission" means the share permission to create files in the folder; being able to create is sufficient to manage feeds, as the PRD's personas state.
- Listing a host as internal makes content on it retrievable by every user of the instance who can reach the feature, using whatever access the host grants the Nextcloud server. The admin setting says so.
- Folders received from another server and end-to-end encrypted folders are treated like external storage: no feeds. Add from link works wherever the user may upload and the server can write.
- A per-run file name renames the feed's file from that run on; keeping each run as a separate file is PRD open question 2 and out of scope.
- Only *When triggered* feeds have a trigger URL. Trigger signatures cover the request body only; replaying a captured call can only repeat the same run, which is accepted.
- Daily times and weekdays are interpreted in the creator's time zone at creation; the budget day is the server's calendar day.
- "Next due run" granularity is 5 minutes. Failed scheduled runs are retried at the next scheduled time, not sooner.
- Sign-in details over plain `http` are allowed (lab instruments often offer nothing else); the dialog warns.
- A feed's address is visible to all folder members, who need it to repair the feed; the dialog advises against addresses with embedded access tokens.
- There is no cap on the number of feeds per folder or person; the minimum interval, file size limit and daily budget bound the load.
- Notifications to "the folder's members" go to people who currently may upload to the folder; read-only recipients see file updates in Activity as for any other file change.
- Out of scope, as in the PRD: two-way sync, non-HTTP sources, unpacking archives, mirroring directories or sites, a feed badge in the file list, and a Feeds tab on parent folders.
- Depends on the instance's existing sharing, versions, trash bin, notifications, activity, audit log and background job facilities; where versions are disabled, a feed still replaces its file but earlier content is not kept.
- On by default for new and updated instances of Nextcloud 36; design-partner beta from 14 January 2027.
