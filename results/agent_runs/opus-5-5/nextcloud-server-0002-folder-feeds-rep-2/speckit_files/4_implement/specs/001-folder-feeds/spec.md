# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD 'Add from Link and Folder Feeds' (Draft v0.7, 7 December 2026, target Nextcloud 36): let users add a file into a folder of the Files app from a URL in one step (*New → Add from link*), and turn such a link into a folder **feed** that keeps one file in the folder current on a schedule (hourly, daily, weekly) or when an outside system calls the feed's trigger address. Feeds belong to the folder (every member can see, run, pause and fix them), can reach admin-approved internal hosts, are bounded by admin limits (master switch, maximum file size, daily transfer budget per person), stop when the person who set them up loses access, and are visible in Activity and the admin audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a folder where he may add files. He chooses *New → Add from link*, pastes the address of a file on another system and presses **Add**. Nextcloud immediately tells him whether the address can be reached and suggests a file name, which he can change. Optionally he enters sign-in details for the source (username & password, or a token). The download happens in the background; a placeholder shows progress in the folder and he is notified when the file is ready or why it failed.

**Why this priority**: This removes the download-then-upload round trip (G1), is the most-requested capability (19% of Files feature requests) and is the base every feed builds on. It is useful on its own.

**Independent Test**: With feeds disabled by the admin, add a file from a public address and from an admin-approved internal address into a personal folder and into a folder shared with upload permission, and verify the file arrives with the expected name and content and that a notification is received.

**Acceptance Scenarios**:

1. **Given** Jakob can add files to `Projects/North Pier/Drawings`, **When** he pastes `https://example.org/out/NP-204-rev7.pdf` and presses **Add**, **Then** the file `NP-204-rev7.pdf` appears in that folder with the source's content and Jakob receives a success notification.
2. **Given** the source announces a file name in its response, **When** the link is added without a user-chosen name, **Then** the announced name is used; otherwise the last segment of the address is used.
3. **Given** a file `report.pdf` already exists in the folder, **When** a link resolving to `report.pdf` is added, **Then** the new file is saved as `report (2).pdf` and the existing file is untouched.
4. **Given** the source announces a size larger than the admin's maximum file size, **When** the link is added, **Then** nothing is downloaded and Jakob is told the file is too large.
5. **Given** the source does not announce a size (or announces a wrong one) and sends more than the maximum file size, **When** the download passes the limit, **Then** the download is stopped, no partial file is left in the folder and Jakob is told the file is too large.
6. **Given** an address whose scheme is not `http` or `https`, or whose host resolves to a private, loopback or link-local address that is not on the admin's internal hosts list, **When** Jakob pastes it, **Then** the dialog refuses it with "This address can't be reached from Nextcloud" before anything is fetched.
7. **Given** Jakob has only read access to a folder, or is a visitor on a public share link (including links that allow upload), **When** he opens the *New* menu, **Then** *Add from link* is not offered and any direct attempt is refused.

---

### User Story 2 - Keep a file in a folder up to date on a schedule (Priority: P1)

In the same dialog Jakob ticks **Keep this up to date**, picks **Every hour**, **Every day at…**, **Every week on…** or **When triggered**, and presses **Create feed**. The first run starts immediately. Each later run fetches the source again; if the content changed, the feed's file is replaced in place and the previous content becomes a version, so share links, favourites and documents others have open keep pointing at the current file. If the content did not change, the file is left untouched.

**Why this priority**: Keeping a regularly regenerated report or artefact current (G2) is the main reason design partners run workarounds today (Marlow's daily CSVs, Halvorsen's nightly drawings).

**Independent Test**: Create a daily feed on a test source, change the source content, run the feed's schedule, and verify the same file (same file identity, same share link) now holds the new content and the previous content is available as a version; run it again without changing the source and verify no new version is created.

**Acceptance Scenarios**:

1. **Given** a folder member creates a daily feed at 07:00, **When** the feed is created, **Then** a first run starts immediately and later runs happen once per day at about 07:00 in the creator's time zone.
2. **Given** the source content changed since the last successful run, **When** the feed runs, **Then** the feed's file keeps its identity and share links, holds the new content, and the previous content is available as a version.
3. **Given** the source content is identical to the last successful run, **When** the feed runs, **Then** the file, its modification time and its versions are unchanged and the run is recorded as "unchanged".
4. **Given** the admin raised the minimum feed interval to 1 day, **When** a member tries to create an hourly feed, **Then** the hourly option is not offered and a direct attempt is refused.
5. **Given** a feed failed 5 runs in a row, **When** the 5th failure happens, **Then** the feed is paused and its creator and the folder owner are notified with the reason of the last failure.
6. **Given** a feed's file is deleted, **When** the deletion completes, **Then** the feed is deleted too; **Given** the feed's folder is moved or renamed, **Then** the feed keeps working on the moved folder.

---

### User Story 3 - Look after the team's feeds (Priority: P2)

Priya works in the Ostara lab folder. The instrument's export path changed while the lab manager who set up the feed is at a conference. Priya opens the folder's **Feeds** tab, which lists every feed of the folder (name, source host, schedule, last run time/result/size, next run, who set it up), presses **Edit**, changes the address to the new path on the same instrument and presses **Save**. The saved instrument sign-in is kept ("Saved — leave empty to keep"); she never sees it. She presses **Run now** and checks the result.

**Why this priority**: Feeds must not depend on one person being reachable (G3); Ostara and Halvorsen were explicit about this.

**Independent Test**: User A creates a feed with saved sign-in in a folder shared with user B with upload and edit permission; user B sees the feed, edits its path on the same host, runs it, pauses and resumes it, and deletes it, without ever seeing the saved sign-in.

**Acceptance Scenarios**:

1. **Given** a folder with three feeds set up by different members, **When** any member who can add and edit files in the folder opens the Feeds tab, **Then** all three feeds are listed with their details.
2. **Given** a feed with saved sign-in, **When** a member edits it and leaves the sign-in fields empty while changing only the path on the same source (same scheme, host and port), **Then** the saved sign-in is kept and never shown or returned to the member.
3. **Given** a feed with saved sign-in, **When** a member changes the address to a different source (scheme, host or port differs), **Then** the saved sign-in is discarded and the member must enter new sign-in details or choose "none" before saving.
4. **Given** a member other than the creator changes what the feed fetches or where it writes (address, sign-in or file name), **When** the change is saved, **Then** that member becomes the feed's creator (the person responsible and the one whose transfer budget is used), and Activity records the hand-over.
5. **Given** any member, **When** they press **Run now**, **Pause**, **Resume** or **Delete**, **Then** the action takes effect and is recorded in Activity with their name.
6. **Given** a user who only has read access to the folder, **When** they open the folder, **Then** they cannot see or manage the folder's feeds.

---

### User Story 4 - Start a feed run from a build system (Priority: P2)

Nordwind's release engineer creates a **When triggered** feed for `Releases/Nightly/report.pdf` and copies its **trigger address** from the Feeds tab. The Jenkins pipeline ends with one `curl` line that calls the trigger address, optionally passing the address of this build's artefact and a file name for this run. Without a body the feed's saved address is used. Teams that can sign requests set a **signing secret** under *Advanced*; from then on only signed calls are accepted.

**Why this priority**: Build systems should announce "it's ready" without anybody polling or maintaining a service account (Nordwind). It depends on feeds (Story 2).

**Independent Test**: Create a triggered feed, call its trigger address without a session from a shell, and verify a run is queued and executes; repeat with a per-run artefact address on the same host, with a signing secret (correct and wrong signature), and with an address on another host.

**Acceptance Scenarios**:

1. **Given** an active triggered feed, **When** an outside tool calls its trigger address without a body, **Then** the call is accepted with "run queued" and a run of the saved address follows without waiting for the next scheduling cycle.
2. **Given** an active triggered feed whose saved address is on `jenkins.nordwind.internal`, **When** the call passes `https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf`, **Then** that run fetches the given address with the feed's sign-in; the saved address is not changed.
3. **Given** an active triggered feed, **When** the call passes an address on a different source (scheme, host or port differs from the saved address), **Then** the call is refused and nothing is fetched.
4. **Given** the call passes a file name for this run, **When** the name is a plain, valid file name, **Then** the feed's file is renamed to it for this run onwards as part of the run; **When** the name contains a path separator, refers to a parent folder, is otherwise invalid, or already belongs to another file in the folder, **Then** the call is refused (or the run fails with that reason) and no other file is touched.
5. **Given** the trigger address of a feed that does not exist, was deleted or is paused, **When** it is called, **Then** the response is "not found" and does not reveal which of these applies.
6. **Given** the feed has a signing secret, **When** a call has no signature, a wrong signature or a signature older than 5 minutes, **Then** it is refused as unauthorised and nothing is queued.
7. **Given** a misconfigured pipeline calls the trigger address in a loop, **When** more than 30 calls per minute arrive for the same feed, **Then** further calls are refused as "too many requests" until the window passes, and at most one run of that feed is queued or running at any time.
8. **Given** a member presses **Regenerate trigger address**, **When** the old address is called afterwards, **Then** it is answered with "not found".

---

### User Story 5 - Admin controls and reaching internal systems (Priority: P2)

The admin opens *Admin settings → Files → Add from link and feeds* and sets: whether add from link is allowed (master switch for both features), whether feeds are allowed, the internal hosts list (host names or `*.` suffixes, one per line, e.g. `jenkins.nordwind.internal`, `*.halvorsen-site.internal`), the maximum file size, the daily transfer budget per person and the minimum feed interval.

**Why this priority**: Admins must stay in control (G5) and be able to open exactly the internal systems the organisation uses, without allowing arbitrary internal traffic (G4).

**Independent Test**: Change each setting and verify its effect on the dialog, on scheduled runs and on the audit log; verify an internal host on the list is reachable while an internal host not on the list is refused, without changing the instance-wide "allow local remote servers" setting.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** a user opens the *New* menu, **Then** *Add from link* is not offered, direct attempts are refused, and existing feeds do not run (they stay listed and resume running when the switch is turned on again).
2. **Given** feeds are off but add from link is on, **When** a user adds a link, **Then** *Keep this up to date* is not offered and existing feeds do not run.
3. **Given** `*.halvorsen-site.internal` is on the internal hosts list, **When** a member adds `https://files.steelworks-sub.halvorsen-site.internal/out/x.pdf` that resolves to a private address, **Then** it is accepted and fetched.
4. **Given** a host not on the list resolves to a private address, **When** it is used as a link, feed address, trigger address or redirect target, **Then** it is refused.
5. **Given** any host (listed or not) resolves to a loopback, link-local (including cloud metadata) or unspecified address, **When** it is used, **Then** it is refused.
6. **Given** a daily budget of 10 GB and a person who has already downloaded 9.5 GB today, **When** one of their feeds would fetch an announced 1 GB file, **Then** the run is skipped, recorded as "budget reached" and the person is notified; **When** the source announces no size and the download passes the remaining budget, **Then** the download is stopped and recorded the same way.
7. **Given** the admin changes any of these settings, **When** the change is saved, **Then** it is recorded in the admin audit log with old and new value.

---

### User Story 6 - Feeds stop when their person goes (Priority: P3)

A feed runs on behalf of the person who set it up. When that person loses the ability to add files to the folder, or their account is disabled or deleted, the feed pauses and the folder's members are notified: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* Any member who resumes it becomes its creator.

**Why this priority**: Prevents files arriving from a feed nobody is responsible for (G6). It protects against misuse more than it adds day-to-day value, and depends on Stories 2 and 3.

**Independent Test**: User A creates a feed in user C's folder; remove A's share (separately: lower A's permission, remove A from the sharing group, let the share expire, disable A, delete A) and verify each time that the feed pauses before its next run and members are notified; user B resumes it and becomes creator.

**Acceptance Scenarios**:

1. **Given** Jakob created a feed in a folder shared with him, **When** the share is removed, its add or edit permission is taken away, it expires, or Jakob is removed from the group the folder is shared with, **Then** the feed is paused and every remaining member is notified.
2. **Given** Jakob's account is disabled or deleted, **When** this happens, **Then** all feeds he created are paused and the members of each feed's folder are notified; no feed continues to run in his name or is silently handed to someone else.
3. **Given** a lifecycle event was missed (e.g. access changed through a path that sends no event), **When** the feed's next run starts, **Then** the run checks that the creator still can add and edit files in the folder and, if not, the feed is paused instead of run.
4. **Given** a paused feed, **When** Priya resumes it, **Then** Priya becomes the feed's creator, the fail count is reset and Activity records "resumed and taken over by Priya".

---

### User Story 7 - Everything is visible afterwards (Priority: P3)

Members see in the folder's Activity stream who added links, who created, edited, paused, resumed or deleted feeds, and when a feed updated a file (*"Nightly report updated `report.pdf` — feed set up by Jakob"*). Admins find every feed change and every run in the admin audit log.

**Why this priority**: Accountability (G7) and support; depends on the other stories.

**Independent Test**: Perform each feed action and a run of each start type (schedule, Run now, trigger) and verify the Activity entries and the audit log entries, including that no secret value appears in either.

**Acceptance Scenarios**:

1. **Given** a feed updates a file, **When** a member views the folder's Activity, **Then** the entry names the feed, the file and the feed's creator.
2. **Given** a member changes a feed's sign-in, **When** the admin reads the audit log, **Then** the entry says "sign-in changed" and contains no username, password, token or signing secret.
3. **Given** any run, **When** it finishes, **Then** the audit log records feed ID, source host and path (without credentials embedded in the address and without query string values), bytes transferred, result, and how it was started (schedule, *Run now* by a named user, trigger with client IP).

---

### Edge Cases

- **Redirects**: up to 5 redirects are followed; every hop is checked against the same address rules as the original address (Story 5, scenarios 4–5). A sixth redirect fails the run. Sign-in details are only sent to the feed's saved source (same scheme, host and port); they are dropped when a redirect leads elsewhere (e.g. to a signed storage URL), and never sent over a redirect from `https` to `http`.
- **DNS changes between check and run**: the address check runs again on every run and every connection, and the connection is made to the address that was checked; a host that later resolves to a disallowed address fails the run.
- **Admin removes a host from the internal hosts list**: the next run of affected feeds fails with "This address can't be reached from Nextcloud" (and pauses after 5 failures as usual).
- **Same feed triggered while running**: no second concurrent run of the same feed; the trigger is acknowledged and at most one follow-up run is queued.
- **Many feeds due at once**: different feeds may run in parallel on instances with several background workers, so one slow large download doesn't block others.
- **Source returns an error status or an HTML login page**: error statuses (4xx/5xx) fail the run; a successful response is stored as-is (the feature does not inspect content types).
- **Content-Disposition name contains path parts or invalid characters**: only the final name component is used and it is sanitised like any uploaded file name; if nothing valid remains, the address-derived name, then `download`, is used.
- **Feed's file was renamed or moved by a user**: renaming inside the folder keeps the feed on the renamed file. Moving it out of the folder pauses the feed and notifies members.
- **Feed's file locked (e.g. open for editing) at run time**: the run fails with "file is locked" and counts as a failure.
- **Folder owner out of quota**: the run fails with "not enough space"; no partial file is left.
- **Folder deleted**: its feeds are deleted. Folder moved to the trash: its feeds are paused; restoring does not resume them automatically.
- **Folder in a team folder or on external storage**: *Keep this up to date* is not offered; *Add from link* is still allowed if the user may add files there.
- **Folder received through a federated share**: neither feature is offered on the receiving instance.
- **Feed created by the folder owner**: it only stops when the owner's account is disabled or deleted, or when the admin switches the feature off.
- **Add from link fails after a placeholder appeared**: the placeholder is removed and the failure notification explains why (unreachable, too large, budget reached, sign-in rejected, source error).
- **One-off link records**: the record of an *Add from link* download is removed after the download finished or failed; it never appears in the Feeds tab.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: The system MUST offer *Add from link* in the *New* menu of any folder where the logged-in user may add files, and MUST refuse it everywhere else (read-only folders, public share links including upload-enabled ones, federated shares).
- **FR-002**: The system MUST accept only `http` and `https` addresses.
- **FR-003**: The system MUST check an address when it is entered (link added, feed created, feed address edited) and show the outcome in the dialog before anything is downloaded.
- **FR-004**: The system MUST derive the file name from the name announced by the source, else from the last segment of the address, sanitised like any uploaded file name; the user MUST be able to override it.
- **FR-005**: When the name is taken, *Add from link* MUST save the file under the next free "keep both" name (`name (2).ext`, `name (3).ext`, …) and MUST NOT overwrite the existing file.
- **FR-006**: The system MUST refuse a download before it starts when the announced size exceeds the admin's maximum file size, and MUST abort it when the transferred bytes exceed that maximum, leaving no partial file.
- **FR-007**: Downloads MUST run in the background; the user MUST see a placeholder with progress and MUST receive a notification on success or failure, including the reason for failure.

**Feeds**

- **FR-008**: Folder members MUST be able to turn a link into a feed with schedule *Every hour*, *Every day at* a time, *Every week on* a day and time, or *When triggered*; schedules shorter than the admin's minimum interval MUST NOT be accepted.
- **FR-009**: A feed's first run MUST start immediately after creation; scheduled runs MUST start within 5 minutes of their due time.
- **FR-010**: Each run MUST fetch the source and compare its content with the last successful run; if different, the feed's file MUST be replaced in place (same file identity), keeping the previous content as a version; if identical, the file MUST NOT be modified.
- **FR-011**: A feed MUST only ever write to the one file it created (or that file after users renamed it inside the folder); it MUST NOT overwrite, replace or rename any other file.
- **FR-012**: A feed's file name MUST be fixed at creation (FR-004 rules) and MAY be changed by editing the feed or by a trigger call (FR-021).
- **FR-013**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder; nobody else (including read-only recipients and public link visitors) may see or manage them.
- **FR-014**: Sign-in to the source MUST support none, username & password, and token. Saved sign-in details and signing secrets MUST be stored encrypted and MUST NEVER be shown, returned or logged after saving; feed listings report only the sign-in type and whether a signing secret is set.
- **FR-015**: When editing a feed, saved sign-in details MUST be kept if the editor leaves the fields empty and the source (scheme, host, port) is unchanged; they MUST be discarded when the source changes, and replaced when the editor enters new details or chooses "none".
- **FR-016**: Sign-in details MUST only be sent to the feed's saved source (same scheme, host and port), never to a redirect target on another source and never over a downgrade from `https` to `http`.
- **FR-017**: A member other than the creator who changes a feed's address, sign-in or file name MUST become the feed's creator; *Run now*, *Pause*, *Delete* and schedule changes do not change the creator. Resuming a paused feed MUST make the resuming member the creator (FR-029).
- **FR-018**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner; a successful or unchanged run resets the count.
- **FR-019**: The same feed MUST never run twice at the same time; different feeds MAY run in parallel.

**Triggering**

- **FR-020**: Each *When triggered* feed MUST have a trigger address that contains an unguessable per-feed token (not derived from the feed's number) and can be called without a Nextcloud account or session; members MUST be able to copy it and regenerate it, which invalidates the previous one.
- **FR-021**: A trigger call MAY carry, for that run only, an address and a file name. The address MUST be on the same source (scheme, host, port) as the feed's saved address and MUST pass the same address checks as any other address; the file name MUST be a plain valid file name without path components. Calls violating this MUST be refused.
- **FR-022**: A valid trigger call MUST be answered as "accepted, run queued" and MUST start a run without waiting for the next scheduling cycle; calls for unknown, deleted or paused feeds MUST receive the same "not found" answer.
- **FR-023**: Members MUST be able to set, replace or remove an optional signing secret. When set, a trigger call MUST carry a valid signature over a timestamp and the exact request body using that secret, and calls with a missing or wrong signature or a timestamp more than 5 minutes off MUST be refused as unauthorised.
- **FR-024**: The trigger endpoint MUST accept at most 30 calls per minute per feed and MUST additionally limit calls per client address, answering excess calls with "too many requests".

**Network safety**

- **FR-025**: The system MUST allow a public address; MUST allow a private address only when the host name matches an entry of the admin's internal hosts list (exact name or `*.` suffix, case-insensitive, ignoring a trailing dot); and MUST always refuse loopback, link-local (including cloud metadata) and unspecified addresses. Refusals MUST show "This address can't be reached from Nextcloud".
- **FR-026**: The address rules MUST be enforced again on every run, for every connection, for every redirect hop and for every address supplied in a trigger call — not only when the feed was saved — and the connection MUST go to the address that passed the check.
- **FR-027**: Reaching internal hosts through feeds MUST NOT require, change or depend on the instance-wide setting that allows outbound requests to local servers.

**Permissions and lifecycle**

- **FR-028**: Adding a link MUST require permission to add files to the folder. Creating, editing or resuming a feed MUST require permission to add and to edit files in the folder (the "Allow upload and editing" preset or equivalent custom permissions), because feeds replace their file in place.
- **FR-029**: Before every run (scheduled, *Run now*, trigger) the system MUST verify that the feed's creator still has an enabled account and still has the FR-028 permissions on the folder; otherwise the run MUST NOT happen and the feed MUST be paused.
- **FR-030**: When the creator loses access to the folder (share removed, expired or reduced below FR-028, removal from the sharing group or team) or their account is disabled or deleted, the feed MUST be paused and the folder's members notified with the feed name, the person and "Resume it to take it over". Feeds MUST NOT be handed to another person without that person resuming them.
- **FR-031**: Feed-written files MUST be ordinary files of the folder: they count against the folder owner's quota and are subject to versions, trash bin, file locking and file access control rules exactly as a file uploaded by the feed's creator would be; a run MUST fail where such an upload by the creator would be refused.
- **FR-032**: Deleting a feed's file MUST delete the feed; moving or renaming the folder MUST keep the feed; deleting the folder MUST delete its feeds.
- **FR-033**: *Keep this up to date* MUST NOT be offered for folders in team folders or on external storage.

**Admin settings and limits**

- **FR-034**: Admins MUST be able to configure: allow add from link (default on, master switch for both features), allow feeds (default on), internal hosts (default empty), maximum file size (default 2 GB, range 1 MB–50 GB), daily transfer budget per person (default 10 GB, 0 = unlimited), minimum feed interval (default 1 hour, range 1 hour–1 week). Out-of-range values MUST be refused.
- **FR-035**: The system MUST track bytes downloaded per person per day. Feed runs MUST count against the feed creator, *Add from link* against the user who added the link. A run MUST be skipped when today's usage plus the expected size (announced size, else the feed's last size, else 0) exceeds the budget, and MUST be aborted when actual transferred bytes exceed the remaining budget; the person MUST be notified. Usage records older than 7 days MUST be removed.
- **FR-036**: Outbound requests MUST identify themselves with the Nextcloud crawler user agent, respect the instance proxy settings, give up connecting after 30 seconds and have no overall time limit while data keeps arriving.

**Visibility**

- **FR-037**: The folder's Feeds tab MUST list, for each feed: name, source host, schedule, last run (time, result, size), next run, creator, and for triggered feeds the trigger address with a copy action.
- **FR-038**: Activity MUST record, visible to all folder members: link added; feed created, edited, paused, resumed (incl. take-over), deleted (by whom); file updated by a feed (naming feed and creator).
- **FR-039**: The admin audit log MUST record feed created, edited (changed field names; sign-in and signing-secret changes as "sign-in changed"/"signing secret changed", never values), deleted, paused, resumed, every run (feed ID, source host and path without embedded credentials or query values, bytes, result, start type with user or client IP), and every admin setting change.
- **FR-040**: Notifications MUST be sent for: one-off link succeeded or failed, feed run failed, feed paused (with reason), budget reached.

### Key Entities

- **Feed**: a folder-owned instruction to keep one file current from one source. Attributes: target folder (follows the folder when moved), folder owner, creator (responsible person, changes on take-over), display name, source address, file name and the file it maintains, sign-in type and encrypted sign-in details, optional encrypted signing secret, trigger token, schedule (hourly, daily at time, weekly on day and time, triggered), paused flag and reason, consecutive failure count, last run (time, result, content fingerprint, size), created/updated times.
- **One-off link download**: a short-lived record of an *Add from link* request (requesting user, folder, address, name, sign-in); removed when the download ends.
- **Feed run**: one execution of a feed; start type (schedule, Run now by user, trigger with client IP), effective address and file name, bytes transferred, result (updated, unchanged, failed with reason, skipped for budget, paused for lost access). Reflected in the feed's last-run fields, Activity and the audit log.
- **Daily transfer usage**: bytes downloaded per person per day; kept 7 days.
- **Feed settings**: the admin settings listed in FR-034.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a link into a folder in under 30 seconds of interaction (open menu, paste, confirm), with no download to their own device.
- **SC-002**: 95% of scheduled runs start within 5 minutes of their due time on an instance with a regularly running background worker.
- **SC-003**: Among opted-in instances, the share of uploads larger than 50 MB that re-upload a same-named file into the same folder within 48 hours drops from ~11% to under 4% within two releases.
- **SC-004**: Any member of a folder can repair and re-run a broken feed set up by someone else in under 2 minutes without knowing the source's sign-in details (Ostara flow).
- **SC-005**: A build system can start a feed run by adding a single command to its pipeline, with the run queued within 1 second of the call.
- **SC-006**: In security testing, 0 requests reach a private, loopback, link-local or metadata address that is not on the internal hosts list, through any path (link, feed, edit, trigger-supplied address, redirect, DNS change).
- **SC-007**: In security testing, saved sign-in details and signing secrets are never disclosed to members, trigger callers, other hosts, Activity or the audit log.
- **SC-008**: No person exceeds the daily transfer budget by more than one in-flight read buffer, and no stored file exceeds the maximum file size.
- **SC-009**: 100% of feeds whose creator lost access are paused before their next run, and members are notified.
- **SC-010**: Unchanged source content produces no new versions and no "file updated" Activity entries.
- **SC-011**: Support tickets asking for an "upload from URL" replacement (~25 per quarter) drop by at least 80% within two quarters of GA.

## Assumptions

Decisions taken without stakeholder input (nobody was available to answer). Where the PRD's system design conflicted with its own goals or with safe defaults, the spec deliberately deviates and records why:

- **Address checks are repeated at run time** (FR-026). The PRD stores the check result on the feed and reuses it for runs; that would let a host that later resolves elsewhere, a redirect, or a trigger-supplied address reach internal systems unchecked. Re-checking keeps the "scheduled run behaves like the run the user saw" intent while satisfying G4.
- **Trigger-supplied addresses are limited to the feed's saved source** (FR-021). The PRD allows any `url`; combined with internal-network access and saved sign-in, an anonymous caller could make Nextcloud fetch from any internal host or send the saved credentials to a host of their choice. Nordwind's need (per-build artefact URL on the same Jenkins host) is still met.
- **Sign-in is only sent to the saved source** and is discarded when an editor changes the source host (FR-015, FR-016). This keeps Ostara's "change the path without knowing the password" flow while preventing any member from redirecting someone else's saved credentials to another host.
- **Trigger addresses use an unguessable token** instead of the sequential feed number shown in the PRD (`/feeds/482/trigger`), so unsigned triggers (wanted by Nordwind) can't be found by enumeration. Signing stays optional; when used, the signature covers a timestamp to prevent replay.
- **Trigger-supplied file names are plain names only** and may never overwrite an unrelated file (FR-011, FR-021); feeds write in the folder owner's storage, so a path in the name would otherwise reach outside the shared folder.
- **Runs are authorised as the creator, re-checked at run time** (FR-029, FR-031). The PRD writes in the folder owner's view and checks membership only when acting from the Files app; without the run-time check a feed would keep writing with the owner's rights after its creator lost access through a path that emits no event (group removal, share expiry).
- **Feeds require add *and* edit permission** (FR-028), since they replace their file in place; *Add from link* only requires add permission, matching a regular upload with "keep both". The PRD's persona table mentions "Upload" only.
- **Account deletion pauses feeds rather than handing them to the folder owner** (FR-030). The PRD's hand-over contradicts G6 ("the feed stops and the folder's members are told") and FR-14; take-over happens explicitly by resuming.
- **Editing what a feed fetches makes the editor the creator** (FR-017), so the transfer budget and Activity attribution follow whoever decided what is downloaded; PRD FR-14 already uses this "take over" model for resume.
- **Size and budget limits are enforced while downloading**, not only from the size the source announces, since sources may omit or misstate it.
- **One run per feed at a time** (FR-019); the PRD allows parallel runs to keep feeds independent, which is preserved across different feeds.
- **Audit log redacts query strings** of source addresses because signed storage URLs and many APIs carry tokens there; host and path are kept for traceability.
- Scheduled times use the creator's configured time zone (instance default if unset); "Every hour" runs at the minute of creation.
- When the master switch or the feeds switch is off, existing feeds are kept but not run; they resume when switched back on.
- Feeds are not available when server-side encryption with per-user keys is enabled, since background runs cannot write without the owner's session; master-key encryption is supported. *Add from link* behaves the same way.
- Open questions from the PRD §14 are out of scope for this release: no archive unpacking, no "keep last n files" mode, no feed badge in the file list, and the Feeds tab lists only feeds of the open folder (not of subfolders).
- Non-goals from the PRD stand: no two-way sync, only HTTP(S) sources, no website mirroring, one feed keeps one file current.
- The feature lives in the existing Files app (no new app), reuses the existing background job system, Activity, Notifications, versions, trash bin, file locking, file access control and admin audit infrastructure, and the instance's outbound HTTP client configuration (proxy, user agent).
- Rollout: on by default in 36.0.0 for new and updated instances; design-partner beta on 36 beta builds from 14 January 2027.
