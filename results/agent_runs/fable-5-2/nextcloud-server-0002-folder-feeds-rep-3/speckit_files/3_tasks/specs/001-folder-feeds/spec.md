# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds (Draft v0.7, 7 December 2026, target Nextcloud 36). Add two things to the Files app: *Add from link* (paste a URL, the server downloads the file into the current folder in the background) and *Folder feeds* (keep one file in a folder up to date from a URL on a schedule or when an outside system calls the feed's trigger URL, with earlier content kept as versions). Feeds belong to the folder and its members; admins control the feature, internal hosts, size and daily transfer limits; changes and runs are visible in Activity and the admin audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a project folder and needs a drawing that lives on another system. He picks *New → Add from link*, pastes the address, optionally adjusts the suggested file name or enters sign-in details for the source, and presses **Add**. A placeholder with a progress indicator appears in the folder; the download happens in the background and he is notified when the file is ready or why it failed.

**Why this priority**: This removes the download-then-upload round trip (goal G1), is useful on its own, and is the foundation every other story builds on (address checking, fetching, limits, writing the file).

**Independent Test**: In a folder where the user may upload, add a link to a publicly reachable file and confirm that the file appears in the folder with the expected name and content and that a notification arrives; repeat with an unreachable or disallowed address and confirm a clear refusal.

**Acceptance Scenarios**:

1. **Given** a user in a folder where they have Upload permission, **When** they add an `https` link to a reachable file, **Then** a placeholder appears, the file is downloaded in the background into that folder, and the user receives a "ready" notification.
2. **Given** the dialog is open, **When** the user pastes an address, **Then** the address is checked immediately and a file name is suggested (from the source's announced file name, else from the last part of the address), which the user can change.
3. **Given** a file with the same name already exists in the folder, **When** the download completes, **Then** the new file is saved as `name (2).ext` and the existing file is untouched.
4. **Given** the source announces a size above the admin's maximum file size, **When** the user presses Add, **Then** the download is refused before it starts and the user is told why.
5. **Given** the source announces no size or a smaller size than it really sends, **When** the downloaded data reaches the maximum file size, **Then** the download is stopped, nothing is added to the folder, and the user is notified of the failure.
6. **Given** an address that is not `http`/`https`, or that points to an address inside the organisation's network that the admin has not listed, **When** the user pastes it, **Then** it is refused with "This address can't be reached from Nextcloud".
7. **Given** a source that requires sign-in, **When** the user enters a username and password or a token, **Then** the download succeeds using those details and the details are not kept after the one-off download finishes.
8. **Given** a user with read-only access to a folder, or a visitor of a public link (including one that allows upload and editing), **When** they look at the *New* menu or call the feature directly, **Then** Add from link is not offered and any direct attempt is refused.

---

### User Story 2 - Keep a file up to date with a feed (Priority: P2)

In the same dialog Jakob ticks **Keep this up to date**, picks a schedule (every hour, every day at a time, every week on a day and time, or when triggered) and presses **Create feed**. The first run starts immediately. From then on the same file in the folder is refreshed on schedule; earlier content is kept as versions, so share links and bookmarks to the file keep working. The folder's sidebar shows a **Feeds** tab listing each feed with its name, source host, schedule, last run (time, result, size), next run and who set it up.

**Why this priority**: This is the second headline capability (goal G2) and addresses the repeated re-upload pattern seen in telemetry. It depends on Story 1.

**Independent Test**: Create an hourly feed for a source whose content can be changed; verify the first run creates the file, a later run after a content change replaces the same file and leaves the old content as a version, and a run with unchanged content leaves the file untouched.

**Acceptance Scenarios**:

1. **Given** a folder member creates a feed, **When** they press Create feed, **Then** the first run starts immediately and the feed appears in the folder's Feeds tab.
2. **Given** a feed whose source content has changed since the last run, **When** a run completes, **Then** the feed's file is replaced in place, the previous content is available as a version, and existing share links and favourites still point to the current file.
3. **Given** a feed whose source content is unchanged, **When** a run completes, **Then** the file, its modification time and its versions are untouched and the run is recorded as successful.
4. **Given** a file with the feed's file name already exists in the folder and was not created by this feed, **When** the feed is created or first runs, **Then** the existing file is not overwritten; the feed's file is saved under a "keep both" name and the feed keeps that name.
5. **Given** a feed fails 5 runs in a row, **When** the fifth failure is recorded, **Then** the feed is paused and its creator and the folder owner are notified.
6. **Given** a folder inside a Team folder, on external storage, or end-to-end encrypted, **When** a user opens Add from link, **Then** the Keep this up to date option is not offered and direct attempts to create a feed there are refused.
7. **Given** the admin's minimum feed interval is one day, **When** a member tries to create an hourly feed, **Then** the hourly choice is not offered and a direct attempt is refused.
8. **Given** a feed's file is deleted, **When** the deletion happens, **Then** the feed is deleted too; **given** the folder is renamed or moved, **then** the feed stays with the folder.

---

### User Story 3 - Look after a team's feeds (Priority: P3)

The lab manager who set up a feed is away when the instrument's export path changes. Priya, who works in the folder, opens *Feeds → Edit*, changes the address and saves. The sign-in fields show "Saved — leave empty to keep", so she does not need the instrument password. She presses **Run now** and checks the result.

**Why this priority**: Shared ownership (goal G3) is what makes feeds dependable for teams; without it feeds break whenever one person is unavailable.

**Independent Test**: With two members of a shared folder, have one create a feed with sign-in details and the other edit its address path, pause, resume, run and delete it; confirm the second member never sees the saved sign-in details.

**Acceptance Scenarios**:

1. **Given** a feed created by one folder member, **When** another folder member opens the Feeds tab, **Then** they see the feed and can edit, pause, resume, run and delete it.
2. **Given** a feed with saved sign-in details, **When** a member changes the address to a different path on the same source host and leaves the sign-in fields empty, **Then** the saved details are kept and used for the next run.
3. **Given** a feed with saved sign-in details, **When** a member changes the address to a different source host and leaves the sign-in fields empty, **Then** the change is not saved until they either enter sign-in details for the new host or choose "none"; the saved details are never sent to the new host.
4. **Given** any feed, **When** any person views or exports it through any surface, **Then** saved sign-in details and the signing secret are never shown; only the sign-in type and whether a signing secret is set are reported.
5. **Given** a person who can read the folder but has no Upload permission, **When** they open the folder's sidebar or call the feed listing directly, **Then** they get no trigger URLs, no full source addresses and no management actions.
6. **Given** a member presses Run now, **When** the feed is already running, **Then** no second overlapping run of that feed starts.

---

### User Story 4 - Trigger a feed from a build system (Priority: P4)

Nordwind's release engineer creates a *When triggered* feed, copies its trigger URL from the Feeds tab and adds one `curl` line to the end of the build pipeline. Each build may pass the address of its own artefact for that run; without a body the feed's saved address is used. Teams that can sign requests additionally set a signing secret.

**Why this priority**: This is the primary ask of one design partner and makes feeds event-driven, but it depends on Stories 1–2 and exposes an endpoint reachable without a Nextcloud account, so it needs the most care.

**Independent Test**: Create a *When triggered* feed, call its trigger URL from a machine with no Nextcloud session and confirm a run is queued and the file updates; confirm that guessed, altered or revoked trigger URLs, and per-run addresses outside the feed's source host, do not start a run.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** an outside tool sends a `POST` to the feed's trigger URL without a body, **Then** the call is answered as accepted ("queued") and a run fetches the feed's saved address.
2. **Given** a trigger call with a per-run address on the same source host as the feed's saved address, **When** the run executes, **Then** that address is fetched for this run only and the saved address is unchanged.
3. **Given** a trigger call with a per-run address on a different host than the feed's saved address, **When** the call is received, **Then** it is rejected and no run is queued.
4. **Given** a trigger URL whose secret part is wrong, missing or has been regenerated, or a feed that does not exist, is paused or is not a *When triggered* feed, **When** it is called, **Then** the answer is the same "not found" response in every case and no run is queued.
5. **Given** a feed with a signing secret, **When** a trigger call arrives without a valid signature of its body, **Then** it is rejected as unauthorised and no run is queued.
6. **Given** a trigger call with a per-run file name, **When** the name is a plain valid file name that does not belong to another file in the folder, **Then** the feed's file carries that name from this run on; **when** it contains a path, is not a valid file name or collides with another file, **then** the call is rejected and nothing in the folder changes.
7. **Given** more than 30 trigger calls for one feed within a minute, **When** further calls arrive, **Then** they are refused until the rate drops and no additional runs are queued.

---

### User Story 5 - Admin stays in control (Priority: P5)

An administrator opens *Admin settings → Files → Add from link and feeds*. They can switch Add from link (and with it feeds) off, switch feeds off separately, list the internal hosts feeds may reach, set the maximum file size, the daily transfer budget per person and the minimum feed interval.

**Why this priority**: Organisations will not enable the feature without these controls (goals G4, G5); the defaults make Stories 1–4 usable without configuration for public sources.

**Independent Test**: Change each setting and verify its effect on the next link, the next feed run and the next trigger call, including feeds that already exist.

**Acceptance Scenarios**:

1. **Given** Add from link is switched off, **When** users open the *New* menu, a scheduled run is due, or a trigger URL is called, **Then** the entry is hidden, no run happens, and the trigger call is answered as "not found".
2. **Given** feeds are switched off but Add from link is on, **When** a user adds a link, **Then** it works, the Keep this up to date option is hidden, and existing feeds do not run.
3. **Given** `*.halvorsen-site.internal` is on the internal hosts list, **When** a member adds a link to a host under that suffix that resolves to a private address, **Then** the download is allowed; **when** the host is not on the list, **then** it is refused.
4. **Given** a feed pointing at a listed internal host, **When** the admin removes that host from the list, **Then** the feed's next run is refused and recorded as failed, without anyone editing the feed.
5. **Given** a daily budget of 10 GB and a person whose links and feeds have already transferred 10 GB today, **When** another of their runs is due, **Then** it is skipped and they are notified once that the budget is reached.
6. **Given** a person close to their budget, **When** a download would take them over it while it is in progress, **Then** the download is stopped at the limit, the file in the folder is unchanged, and the transferred bytes are counted.
7. **Given** any change to these settings, **When** it is saved, **Then** it is recorded in the admin audit log with the administrator and the old and new value.

---

### User Story 6 - Feeds stop when their person goes (Priority: P6)

Jakob set up the "Nightly report" feed in a folder shared with him. When his share is removed, its Upload permission is taken away, or his account is disabled or deleted, the feed pauses and the folder's members are told: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* A member who resumes it becomes the person the feed runs for.

**Why this priority**: Prevents files arriving from a feed nobody is responsible for (goal G6). It protects folders rather than adding capability, so it follows the capability stories, but it must ship with them.

**Independent Test**: Create a feed as a share recipient, remove that recipient's upload access in each possible way, and confirm that no further run writes to the folder until another member resumes the feed.

**Acceptance Scenarios**:

1. **Given** a feed created by a share recipient, **When** their share is removed or loses Upload permission, **Then** the feed is paused and the remaining folder members are notified.
2. **Given** a feed whose creator's account is disabled or deleted, **When** that happens, **Then** the feed is paused (not handed to anyone automatically) and the folder's members are notified.
3. **Given** the creator lost access in a way that did not pause the feed at that moment (for example by leaving a group, an expired share, or a change higher up in the folder tree), **When** the feed's next run is due or it is triggered, **Then** the run does not fetch or write anything and the feed is paused with the same notification.
4. **Given** a feed paused because its creator lost access, **When** another folder member resumes it, **Then** that member becomes the feed's creator, later runs count against their daily budget, and Activity names them from then on.
5. **Given** the folder itself is deleted or its owner's account is deleted, **When** that happens, **Then** the folder's feeds are deleted.

---

### User Story 7 - See what happened afterwards (Priority: P7)

Members see in the folder's Activity stream that a link was added, that a feed was created, edited, paused, resumed or deleted and by whom, and that a file was updated by a feed (*"Nightly report updated report.pdf — feed set up by Jakob"*). Administrators find every feed change and every run in the admin audit log.

**Why this priority**: Traceability (goal G7) is required for trust and for support, but adds no capability of its own.

**Independent Test**: Perform each feed action and each kind of run and check that the matching Activity and audit entries exist, contain the stated fields and contain no sign-in details or secrets.

**Acceptance Scenarios**:

1. **Given** any feed change by a member, **When** it is saved, **Then** an Activity entry names the feed, the action and the member, and an audit entry records the changed fields.
2. **Given** sign-in details or the signing secret are changed, **When** the audit entry is written, **Then** it says "sign-in changed" or "signing secret changed" and never contains the value.
3. **Given** a run started by schedule, by Run now, or by a trigger call, **When** it finishes, **Then** the audit log records the feed, the source address, the bytes transferred, the result and how it was started (including the member for Run now and the caller's network address for a trigger).
4. **Given** a rejected trigger call (wrong secret part, bad signature, rejected address or name, rate limit), **When** it is refused, **Then** the refusal is recorded in the audit log with the caller's network address.

---

### Edge Cases

- **Source address moves at the network level**: a host name that pointed to a public address when the feed was created later points to an internal address (or the other way round). The decision whether the address may be reached is taken again for every run, and the download goes to the very address that was checked.
- **Redirects**: a source answers with a redirect to another host. Up to 5 hops are followed; every hop must itself pass the address rules, redirects to non-`http(s)` addresses are refused, and sign-in details are not sent to a host other than the one they were saved for.
- **Internal hosts that resolve to the server itself**: a listed host name resolving to the Nextcloud server's own loopback address or to a link-local address (such as a cloud provider's instance metadata service) is refused even though the name is listed.
- **Source never finishes**: a source that stops sending data or sends it extremely slowly does not occupy a background worker indefinitely; the run is abandoned and counted as failed.
- **Source sends more than it announced** or announces nothing: size limit and daily budget are enforced on the bytes actually received.
- **Several runs at once**: runs of different feeds may happen at the same time; runs of the same feed never overlap, and several simultaneous runs for one person cannot together exceed that person's daily budget.
- **Suggested or per-run file name is hostile**: names containing path separators, `..`, control characters, or names the server forbids are never used to place a file; the result always lands directly in the feed's folder.
- **Feed's file renamed or moved**: renaming the file inside the folder keeps the feed attached to it under the new name; moving it out of the folder ends the feed like a deletion, so a feed never writes outside its folder.
- **Folder moved somewhere feeds are not supported** (into a Team folder, external storage, or another person's share): the feed is paused at its next run with a notification, rather than writing there.
- **Owner's storage is full or a file access control rule blocks the write**: the run fails with that reason; nothing is partially written.
- **Feed's file is locked** (for example open in Office): the run fails for that attempt and is retried at the next scheduled time; it counts as a failed run.
- **Feed deleted or paused while a run is in progress or queued**: the run's result is discarded and nothing is written.
- **Trigger call for a feed while its previous run is still going**: the call is accepted and the run happens after the current one; repeated identical calls waiting behind a run are merged into one.
- **Trigger body is not valid, too large, or has unknown fields**: malformed or oversized bodies are rejected; unknown fields are ignored.
- **Admin lowers the maximum file size or raises the minimum interval**: existing feeds follow the new values from their next run; schedules shorter than the new minimum run at the minimum interval and show this in the Feeds tab.
- **Address contains a username and password** (`https://user:pass@host/…`): refused with a hint to use *Sign in to this site* instead, so secrets do not end up in lists, Activity or logs.
- **Budget day boundary**: the daily budget resets at midnight server time; a download in progress at midnight counts against the day it started.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: The Files app MUST offer *New → Add from link* in every folder where the signed-in user has Upload permission and the feature is enabled, and nowhere else. The same condition MUST be enforced by the server for every request, independent of what the interface shows.
- **FR-002**: Only `http` and `https` addresses MUST be accepted. Addresses with embedded usernames or passwords MUST be refused with a hint to use the sign-in fields.
- **FR-003**: The system MUST check the address as soon as it is entered and show problems in the dialog before the user confirms.
- **FR-004**: The file name MUST be taken from the file name the source announces, else from the last path segment of the address; the user MUST be able to override it. Whatever its origin, the name MUST be reduced to a single valid file name under the server's normal file-name rules before use; a name that cannot be made valid MUST be replaced by a generic default.
- **FR-005**: If a file with that name already exists, Add from link MUST save the new file as `name (2).ext` (and so on), never overwriting the existing file.
- **FR-006**: Downloads MUST run in the background, show a placeholder with progress in the folder while running, and end with a notification to the user who added the link stating success or the reason for failure.
- **FR-007**: The user's Upload permission on the folder MUST be verified again when the downloaded file is about to be placed in the folder; if it is gone, the file MUST be discarded and the user notified.
- **FR-008**: Sign-in details entered for a one-off link MUST be removed as soon as that download has finished, whether it succeeded or failed.

**Feeds**

- **FR-009**: A folder member MUST be able to turn a link into a feed with one of these schedules: every hour, every day at a chosen time, every week on a chosen day and time, or *When triggered*. Schedules more frequent than the admin's minimum interval MUST NOT be offered or accepted.
- **FR-010**: Creating a feed MUST start its first run immediately.
- **FR-011**: Each run MUST fetch the source. If the content differs from the content of the last successful run, the feed's file MUST be replaced in place with the previous content kept as a version; if it is the same, the file MUST be left untouched.
- **FR-012**: A feed MUST only ever create its own file or replace the file it created earlier. It MUST NOT overwrite, rename or remove any other file, including when its file name is changed by an edit or a trigger call; a name that collides with another file MUST be refused (edits, triggers) or resolved with a "keep both" name (creation).
- **FR-013**: A feed's file MUST always be located directly in the feed's folder. A feed's file name is fixed at creation and MUST be changeable by editing the feed or by a trigger call (FR-031).
- **FR-014**: Every folder member MUST be able to see, edit, pause, resume, delete and run (*Run now*) every feed of the folder. Membership MUST be evaluated from the person's current access at the time of each request.
- **FR-015**: Every feed operation MUST verify that the requesting person is currently a member of that feed's folder; knowing or guessing a feed's identifier MUST NOT give any access to it.
- **FR-016**: People who can see the folder but are not folder members MUST NOT receive trigger URLs, full source addresses or any management action for its feeds.
- **FR-017**: Sign-in to the source MUST support: none, username and password, or token. Saved sign-in details MUST be stored protected, MUST never be shown or returned again to anyone, and MUST be kept on edit unless the editor enters new ones or chooses "none".
- **FR-018**: Saved sign-in details MUST be bound to the source host they were entered for. They MUST only be sent to that host. If an edit changes the source host, the edit MUST require new sign-in details or "none" before it is accepted.
- **FR-019**: A feed MUST be paused after 5 consecutive failed runs, with a notification to its creator and to the folder owner. A successful run (including "unchanged") resets the count; runs skipped because of the daily budget do not count as failures.
- **FR-020**: Runs of the same feed MUST NOT overlap. Runs of different feeds MUST be able to proceed at the same time so that one long download does not delay others.
- **FR-021**: Feeds MUST NOT be creatable in Team folders, on external storage or in end-to-end encrypted folders; the option MUST be hidden there and direct attempts refused. A feed whose folder later ends up in such a place MUST be paused at its next run instead of writing.
- **FR-022**: The Feeds tab MUST list, for each feed of the folder: name, source host, schedule, last run (time, result, size), next run and who set it up, and for *When triggered* feeds the trigger URL with a copy action.

**Reaching sources safely**

- **FR-023**: The decision whether an address may be reached MUST be made for every outbound request the feature sends — the check in the dialog, every run, every per-run address from a trigger, and every redirect hop — against the rules and admin settings in force at that moment. A result from an earlier check MUST NOT authorise a later request.
- **FR-024**: Addresses on the public internet MUST be allowed. Addresses inside private networks MUST be allowed only when the host name matches an entry on the admin's internal hosts list. The server's own loopback addresses and link-local addresses MUST be refused even for listed host names. Everything else MUST be refused with "This address can't be reached from Nextcloud".
- **FR-025**: The download MUST connect to the same network address that passed the check for that request, so that a host name cannot answer differently between check and download.
- **FR-026**: Redirects MUST be followed for at most 5 hops, only to `http`/`https` addresses, with FR-023 to FR-025 applied to each hop. Sign-in details MUST NOT be forwarded to a hop on a different host than the one they are bound to.
- **FR-027**: The feature MUST work for listed internal hosts without the instance-wide setting that lets all outbound requests reach internal addresses, and MUST NOT change the behaviour of any other outbound request of the server.
- **FR-028**: A run MUST be abandoned and recorded as failed when the source stops sending data for longer than a stall limit or the run exceeds a maximum total duration.
- **FR-029**: Failure messages shown to users MUST state a reason category (address not reachable, sign-in refused, not found, too large, budget reached, timed out, storage problem) and MUST NOT include content returned by the source.

**Trigger URL**

- **FR-030**: Each *When triggered* feed MUST have a trigger URL containing a secret part that cannot be guessed or derived from the feed's identifier. A `POST` to it without any Nextcloud session MUST queue a run. Folder members MUST be able to regenerate the secret part, which invalidates the old URL at once.
- **FR-031**: The optional body of a trigger call MAY contain an address to fetch for this run instead of the saved one and a file name for the feed's file from this run on. A per-run address MUST be on the same source host as the feed's saved address and MUST pass FR-023 to FR-026; a per-run file name MUST satisfy FR-004 and FR-012. A call that fails these checks MUST be rejected without queuing a run and without changing the feed.
- **FR-032**: When a feed has a signing secret, a trigger call MUST be accepted only if it carries a valid signature of its exact body made with that secret. The signing secret MUST be stored protected, never shown again after it is set, and replaceable or removable by folder members.
- **FR-033**: Trigger responses MUST be: accepted/queued on success; one identical "not found" answer when the feed does not exist, the secret part of the URL is wrong, the feed is paused, the feed is not a *When triggered* feed, or the feature is switched off; "unauthorised" for a missing or wrong signature on a feed whose URL was otherwise correct. Responses MUST NOT reveal anything else about the feed.
- **FR-034**: Trigger calls MUST be limited to 30 per minute per feed, and repeated calls with wrong secret parts or signatures from one caller MUST be slowed down in the same way as repeated failed sign-ins.
- **FR-035**: Trigger bodies MUST be limited in size; malformed bodies MUST be rejected and unknown fields ignored.

**Limits and admin control**

- **FR-036**: Administrators MUST have these settings: allow Add from link (master switch for links and feeds, default on), allow feeds (default on), internal hosts (host names or `*.` domain suffixes, default empty), maximum file size (default 2 GB, range 1 MB – 50 GB), daily transfer budget per person (default 10 GB, 0 = unlimited), minimum feed interval (default 1 hour, range 1 hour – 1 week).
- **FR-037**: Setting changes MUST take effect for existing feeds from their next run or trigger call, without anyone editing those feeds.
- **FR-038**: A download MUST be refused before it starts when the source announces a size above the maximum file size, and MUST be stopped as soon as the bytes actually received exceed it. A stopped download MUST leave no file and no changed file behind.
- **FR-039**: The system MUST track bytes transferred per person per day for links they added and feeds they are the creator of. A run MUST be skipped when the person's budget is already used up or the expected size does not fit; a running download MUST be stopped when it reaches the remaining budget. All bytes actually received MUST be counted, including those of failed, stopped and "unchanged" runs.
- **FR-040**: The daily budget MUST hold when several of one person's downloads run at the same time.
- **FR-041**: When a run is skipped or stopped because of the budget, the person MUST be notified, at most once per day.
- **FR-042**: Fetched files MUST behave as ordinary files in the folder: they count against the folder owner's storage quota, and versions, trash bin, file locking and file access control rules apply as for an upload by a folder member.

**Lifecycle**

- **FR-043**: A feed MUST be paused, and the folder's members notified with the takeover message, when its creator no longer has Upload permission on the folder for any reason, or when the creator's account is disabled or deleted.
- **FR-044**: Before every run, however it was started, the system MUST verify that the feed's creator still has an enabled account and Upload permission on the folder. If not, the run MUST NOT fetch or write anything and FR-043 applies.
- **FR-045**: Resuming a feed MUST require folder membership. Resuming a feed paused under FR-043 MUST make the resuming member its creator.
- **FR-046**: Deleting the feed's file or moving it out of the folder MUST delete the feed. Renaming the file within the folder MUST keep the feed attached to it. Moving or renaming the folder MUST keep the feed with the folder. Deleting the folder or the folder owner's account MUST delete the folder's feeds together with their saved sign-in details and secrets.
- **FR-047**: A run that finishes after its feed was deleted or paused MUST discard its result.

**Visibility**

- **FR-048**: The folder's Activity stream MUST show: link added, feed created, edited, paused, resumed and deleted (with the member), and file updated by a feed (naming the feed and its creator). Activity entries MUST show the source host, not the full address.
- **FR-049**: The admin audit log MUST record: feed created, edited (which fields changed; changes to sign-in details and signing secret only as "changed"), deleted, paused, resumed, trigger URL regenerated; every run with feed, source address without its query part, bytes, result and how it was started (schedule, Run now with the member, trigger with the caller's network address); every refused trigger call; every change to the admin settings.
- **FR-050**: Sign-in details, signing secrets and the secret part of trigger URLs MUST NOT appear in Activity, notifications, the audit log or the server log.
- **FR-051**: Notifications MUST be sent for: one-off link succeeded, run failed, feed paused (with reason), daily budget reached.
- **FR-052**: Instances that opted into usage statistics MUST report: links added, feeds by schedule type, runs per day, median run size, share of runs with unchanged content, and the re-upload rate for large files.

### Key Entities *(include if feature involves data)*

- **Feed**: A standing instruction to keep one file in one folder current from one source address. Has a display name, the folder it belongs to, the folder's owner, the creator (the member it currently runs for), source address, file name and the file it maintains, sign-in type with protected sign-in details bound to the source host, schedule, optional protected signing secret, the secret part of its trigger URL, paused state with reason, consecutive-failure count, and details of the last run (time, result, content fingerprint, size).
- **One-off link**: A single download request into a folder by one user. Same attributes as a feed where relevant, exists only until its download has finished.
- **Run**: One attempt to fetch a feed's or link's source. Has how it was started (first run, schedule, Run now, trigger), optional per-run address and file name, bytes transferred, result and failure reason.
- **Daily transfer usage**: Bytes transferred per person per day, used to enforce the daily budget; kept for a short period (about a week) and then removed.
- **Folder member**: The folder's owner and every person who currently has Upload permission on the folder through a share. Not stored; derived from current access.
- **Admin settings**: The two switches, the internal hosts list, maximum file size, daily budget and minimum interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a web address into a folder in a single dialog, in under 30 seconds of their own time, without downloading it to their device.
- **SC-002**: Among opted-in instances, the share of uploads over 50 MB that are re-uploads of the same file name into the same folder within 48 hours falls from about 11% to under 4% within two releases.
- **SC-003**: Support tickets asking for a "download from URL" replacement drop from about 25 per quarter to under 5 within two quarters of general availability.
- **SC-004**: 95% of scheduled feed runs start within 10 minutes of their scheduled time on an instance with regular background processing.
- **SC-005**: A build pipeline can refresh a file with one added line and no Nextcloud account; all four design partners replace their current workaround during the beta.
- **SC-006**: A folder member other than the creator can repair a feed whose source path changed in under 2 minutes without knowing the source's sign-in details.
- **SC-007**: In testing, 0 requests reach an internal address that is not on the admin's list — including through redirects, per-run trigger addresses and host names that change where they point between check and download.
- **SC-008**: In testing, 0 runs are started by trigger calls that lack the correct secret part or, where set, a valid signature; and saved sign-in details are received by 0 hosts other than the one they were saved for.
- **SC-009**: No person's links and feeds transfer more than the daily budget plus one maximum-size file in a day, and no single download stores more than the maximum file size, regardless of what the source announces.
- **SC-010**: After a feed creator loses upload access or their account is disabled or deleted, 0 further runs write to the folder until another member resumes the feed.
- **SC-011**: 100% of feed changes and runs can be found in the admin audit log, and a review of Activity, notifications and logs finds 0 sign-in details or secrets.

## Assumptions

**Decisions where the PRD was tightened or where it contradicted itself** (nobody was available for clarification; each is the best informed choice and can be revisited in `/speckit-clarify`):

- **Trigger URLs carry a secret part.** The PRD's trigger URL contains only the feed's running number and needs no signature unless a signing secret is set, so anyone on the internet could start runs of any feed, supply the address to fetch and the file name to write, and use up the creator's budget. The spec keeps the "one curl line, no signing code" promise by putting an unguessable secret into the URL itself (FR-030). The URL shape therefore differs from the PRD's example; the optional signing secret stays as the PRD describes it.
- **Per-run trigger addresses stay on the feed's source host.** The PRD lets a trigger call name any address and sends the feed's saved sign-in details to it. That would hand the saved password or token to whichever server the caller names and would let a leaked trigger URL pull arbitrary content into a shared file. The spec restricts per-run addresses to the saved source host (FR-031), which covers the PRD's Jenkins example (a new build number in the path each night).
- **Saved sign-in details are bound to the source host.** The PRD keeps saved sign-in details when any member edits the address. A member could then point the feed at a server they control and receive the details they are not supposed to see. Changing the path on the same host keeps them (the PRD's lab scenario); changing the host requires new details or "none" (FR-018). Redirects do not forward them to other hosts (FR-026).
- **The address check is repeated for every request instead of being stored on the feed.** The PRD stores the result of the first check ("public" or "internal") and lets later runs of "internal" feeds reach any local address. A host name can point somewhere else later, a redirect can lead anywhere, and an admin can remove a host from the list; in each case the stored result would open exactly the "arbitrary internal traffic" goal G4 rules out. FR-023 to FR-026 replace this. A stored label may still be shown for information.
- **Loopback and link-local addresses stay off limits even for listed hosts.** Wildcard entries such as `*.halvorsen-site.internal` cover names that third parties (subcontractors) can point anywhere; these two ranges expose the server's own local services and cloud metadata and have no place in the described use cases.
- **Size limit and budget are enforced on bytes received.** The PRD relies on the size the source announces (and assumes 0 when nothing is announced), which a source can omit or understate, and checks the budget before the run but records usage only afterwards, which simultaneous runs can outrun. FR-038 to FR-040 close both gaps.
- **Runs have a stall limit and a maximum duration.** The PRD asks for no overall time limit because large artefacts are slow on site links. A source that never finishes would hold a background worker forever. Assumed defaults: abandon after 5 minutes without any data, and after 6 hours in total — generous for a 50 GB file on a slow link.
- **A deleted creator account pauses the feed.** The PRD's goal G6 and FR-14 say the feed stops when its person is removed; its system design section instead hands the feed to the folder owner. The spec follows G6: handing over silently would make the owner responsible (and spend their budget) for a feed and saved sign-in they never set up. Any member, including the owner, can take it over with one click.
- **The creator's access is verified before every run**, not only when shares are removed or edited. Access can also end through group changes, share expiry or changes higher up in the folder tree, which the PRD's listeners would not see.
- **A feed never overwrites files it did not create** (FR-012). A person with Upload-only permission cannot modify existing files in a shared folder; without this rule a feed or a trigger file name would let them do so.
- **Runs of the same feed do not overlap**; the PRD's parallel processing applies across different feeds.
- **A trigger's file name renames the feed's single file** from that run on, rather than creating additional files. Keeping several files per feed is an open question in the PRD (§14.2) and out of scope.
- **Signed trigger calls can be replayed.** The signature covers only the body, as the PRD specifies, so a recorded call can be sent again. The effect is limited to re-running the same fetch, within the rate limit and budget; adding a time stamp would break the PRD's contract with design partners and is left for later.
- **People without Upload permission do not see feed details.** The PRD gives the Feeds tab and trigger URLs to folder members; the spec makes explicit that read-only recipients and public-link visitors get neither. Activity shows the source host only, since full addresses may contain access tokens.

**Other assumptions**

- "Upload permission" means the create permission on the folder, including when it is inherited from a share of a parent folder; the folder owner always has it.
- Daily and weekly times are interpreted in the time zone of the member who last set the schedule and are shown that way in the Feeds tab.
- The daily budget day follows server time.
- Deleting the feed's file means moving it to the trash bin; restoring it from the trash does not bring the feed back.
- Old versions created by feeds follow the instance's existing version retention rules; no separate retention is added.
- Sign-in details may be used with plain `http` sources (common for lab instruments); the dialog shows a warning that they travel unprotected.
- The instance's outbound proxy settings apply to these downloads as to other outbound requests.
- Out of scope, as in the PRD: two-way sync, sources other than `http(s)`, unpacking archives, mirroring directory listings or websites, feeds in Team folders and on external storage, a feed badge in the file list, and listing subfolder feeds on a parent folder.
- The feature is part of the Files app, on by default for new and updated instances in Nextcloud 36, and depends on the existing sharing, versions, trash bin, Activity, notifications, admin audit and background-processing facilities.
