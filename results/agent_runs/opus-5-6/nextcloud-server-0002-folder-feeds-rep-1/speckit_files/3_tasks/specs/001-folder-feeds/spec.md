# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Add from Link and Folder Feeds", Draft v0.7 (7 December 2026), targeting Nextcloud 36. Users can download a file from a URL into the current folder (*Add from link*), and can turn a link into a *feed* that keeps one file in the folder current on a schedule or when an outside system calls the feed's trigger URL. Feeds belong to the folder and are managed by everyone who can upload to it. Admins control which internal hosts can be reached, the maximum file size and a daily transfer budget per person.

## Terms

- **Folder member**: a person with an account on this instance who currently has Upload permission on the folder, as its owner or through any kind of share, including group and team shares and shares of a parent folder.
- **Feed creator**: the folder member a feed currently runs for. Initially the person who set it up; changes only by takeover (FR-041).
- **Source**: the web server a file is fetched from. Two addresses are the **same source** only if scheme, host and port are all equal.
- **Run**: one attempt to fetch a feed's or link's content and store it.
- **Trigger URL**: the address an outside system calls to start a run of a *When triggered* feed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a project folder and needs a drawing that lives on another server. He picks *New → Add from link*, pastes the URL, optionally adds sign-in details or changes the file name, and presses **Add**. The file arrives in the background and he is notified.

**Why this priority**: It removes the download-then-upload round trip by itself, and everything else builds on safe fetching and storing.

**Independent Test**: Add a link to a public file in a folder with Upload permission and check that the file appears and the notification arrives, with feeds switched off.

**Acceptance Scenarios**:

1. **Given** a folder where Jakob has Upload permission, **When** he adds a valid link, **Then** a placeholder with progress appears, the file lands in that folder, and he is notified.
2. **Given** a folder that already contains `plan.pdf`, **When** he adds a link that yields `plan.pdf`, **Then** the new file is saved as `plan (2).pdf` and the existing file is unchanged.
3. **Given** a private address that is not on the internal hosts list, **When** he pastes it, **Then** the dialog says "This address can't be reached from Nextcloud" and nothing is fetched.
4. **Given** a source that announces a size above the maximum, **When** the run starts, **Then** it is refused before the download and he is told why.
5. **Given** a source that announces no size, or too small a size, **When** the download passes the maximum, **Then** it is stopped, no file or partial file remains, and he is told why.
6. **Given** a folder he can only view, or a public link visitor, **When** they try to add a link by any means, including calling the server directly, **Then** it is refused.

---

### User Story 2 - Keep a file current on a schedule (Priority: P1)

Jakob ticks **Keep this up to date**, chooses a schedule and presses **Create feed**. The first run starts immediately. After that the file follows the source, and earlier content is kept as versions.

**Why this priority**: This is the core of the request: folders that stay current without anyone re-uploading reports.

**Independent Test**: Create an hourly feed on a source whose content is changed between runs; check content, versions, and that an existing share link still opens the current file.

**Acceptance Scenarios**:

1. **Given** a feed whose source has changed, **When** it runs, **Then** the same file has the new content, the previous content is a version, and existing share links and favourites still work.
2. **Given** unchanged source content, **When** it runs, **Then** the file, its modification time and its versions are untouched.
3. **Given** a source that returns an error or an incomplete response, **When** the feed runs, **Then** the current file is untouched and the failure is shown in the Feeds tab.
4. **Given** four consecutive failures, **When** the fifth run fails, **Then** the feed pauses and its creator and the folder owner are notified.
5. **Given** a group folder, external storage or end-to-end encrypted folder, **When** a user opens the dialog, **Then** *Keep this up to date* is not offered, and a direct request to create a feed there is refused.

---

### User Story 3 - Look after the team's feeds (Priority: P2)

The lab's instrument moves to a new export path while the person who set up the feed is travelling. Priya opens the folder's **Feeds** tab, edits the URL, saves without knowing the instrument password, presses **Run now**, and sees the result.

**Why this priority**: Feeds must not depend on one person being reachable, but a feed is already useful before this exists.

**Independent Test**: With two members, let one create a feed with sign-in details and the other edit, run, pause, resume and delete it.

**Acceptance Scenarios**:

1. **Given** a feed set up by someone else, **When** Priya opens the Feeds tab, **Then** she sees name, source host, schedule, last run (time, result, size), next run and who set it up.
2. **Given** a feed with saved sign-in details, **When** Priya changes only the path and saves, **Then** the details are kept and used, and are never shown to her.
3. **Given** the same feed, **When** Priya changes the URL to a different source and leaves the sign-in fields empty, **Then** saving is refused until she enters sign-in details again or picks "none", and the saved details are not sent to the new source.
4. **Given** a person who is not a member of the folder, **When** they request any operation on one of its feeds, **Then** the answer is the same as for a feed that does not exist.
5. **Given** a member whose Upload permission was just removed, **When** they try to list, edit, run, pause, resume or delete a feed, **Then** it is refused.

---

### User Story 4 - Update a feed from a build pipeline (Priority: P2)

Nordwind's release engineer creates a *When triggered* feed, copies its trigger URL and adds one `curl` line to the pipeline. Each build passes its own artefact URL.

**Why this priority**: It is the primary ask of a design partner and covers sources that change at unpredictable times. It depends on feeds.

**Independent Test**: Call a feed's trigger URL with a single plain `curl` command, with and without a body, and check which content arrives.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** the pipeline posts to the trigger URL without a body, **Then** the call is accepted and the saved URL is fetched.
2. **Given** the same feed, **When** the pipeline runs `curl -X POST -d '{"url":"…"}' <trigger URL>` with no extra headers, **Then** the given URL is fetched for that run only, and the saved URL is unchanged.
3. **Given** someone who knows how trigger URLs are built but not this feed's, **When** they try addresses, **Then** they can't start a run or learn which feeds exist.
4. **Given** a feed with saved sign-in details, **When** a trigger names a URL at a different source, **Then** the sign-in details are not sent there.
5. **Given** a trigger naming a private address not on the internal hosts list, **When** the run starts, **Then** it fails without contacting that address, even if the feed's saved URL is internal.
6. **Given** a feed with a signing secret, **When** a call has a missing or wrong signature, **Then** it is rejected and no run starts.
7. **Given** a pipeline stuck in a loop, **When** it exceeds 30 calls in a minute for one feed, **Then** further calls are rejected and other feeds are unaffected.

---

### User Story 5 - Admins control what feeds can reach and consume (Priority: P2)

An admin lists the internal hosts that feeds may use and sets the maximum file size, the daily budget per person and the minimum interval. They can switch feeds, or both features, off.

**Why this priority**: Safe defaults ship with Story 1. This story lets organisations open up internal systems and adjust limits.

**Independent Test**: Change each setting and check its effect on new and existing links and feeds.

**Acceptance Scenarios**:

1. **Given** `*.halvorsen-site.internal` on the list, **When** a member adds a link to `files.steelworks-sub.halvorsen-site.internal`, **Then** it is accepted.
2. **Given** a working internal feed, **When** the admin removes its host from the list, **Then** the next run fails without contacting the host.
3. **Given** an allowed internal host that redirects to an internal host not on the list, **When** the feed runs, **Then** the redirect is not followed and the run fails.
4. **Given** a person with 1 GB of budget left, **When** several of their runs start at the same time, **Then** together they transfer no more than 1 GB.
5. **Given** the master switch is turned off, **When** a run is due, waiting or triggered, **Then** it does not start; existing feeds are kept and work again after it is turned on.

---

### User Story 6 - Feeds stop when their person goes (Priority: P2)

Jakob leaves the project. His feed pauses and the remaining members are told. Priya resumes it and it now runs for her.

**Why this priority**: Nobody should be surprised by files from a feed nobody is responsible for. It must ship together with feeds.

**Independent Test**: Remove the creator's access in each possible way and check that no further content arrives until another member resumes the feed.

**Acceptance Scenarios**:

1. **Given** Jakob's feed, **When** his share is removed or loses Upload permission, **Then** the feed pauses and remaining members see "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** Jakob had access through a group, **When** he is removed from the group, or the share expires, **Then** no further run stores content, and the feed pauses with the same notification.
3. **Given** Jakob's account is disabled or deleted, **When** that happens, **Then** his feeds in other people's folders pause and members are notified; they are not silently handed to the folder owner.
4. **Given** a feed paused this way, **When** Priya resumes it, **Then** she becomes its creator and later runs count against her budget.
5. **Given** a run in progress, **When** Jakob loses access before the content is stored, **Then** the content is discarded.

---

### User Story 7 - See afterwards what happened (Priority: P3)

Members see feed changes and updates in the folder's Activity. Admins can reconstruct from the audit log who changed a feed and what each run fetched.

**Why this priority**: Needed for trust and compliance at general availability, but not to demonstrate the other stories.

**Independent Test**: Perform every feed operation and each kind of run, then compare Activity and the audit log with what was done.

**Acceptance Scenarios**:

1. **Given** a feed update, **When** a member opens Activity, **Then** they see "Nightly report updated `report.pdf` — feed set up by Jakob".
2. **Given** a member changed the sign-in details, **When** an admin reads the audit log, **Then** it says "sign-in changed" and who did it, without any value.
3. **Given** a triggered run, **When** an admin reads the audit log, **Then** they see feed, source, bytes, result and the caller's IP address.

### Edge Cases

- **Host resolves to several addresses, or to a different address later**: every address used is judged when the connection is made (FR-009). An earlier successful check never authorises a later connection.
- **Source accepts the connection and then stalls or trickles**: the run is ended by the limits in FR-016.
- **Source answers with a sign-in page and a success status**: this can't be told apart from real content; it is stored and the previous content stays available as a version.
- **File name from source, user or trigger contains path separators, control characters or a name the instance forbids**: it can never leave the target folder; see FR-005.
- **Feed name collides with an unrelated file**: the unrelated file is never overwritten (FR-024).
- **Runs overlap**: see FR-027. An older run never replaces the content of a newer one.
- **Feed edited, paused or deleted while a run is waiting or in progress**: see FR-028.
- **Folder owner's quota is full**: the run fails with that reason and the current file stays intact.
- **File is locked by a user**: the update is postponed to the next run and does not count as a failure.
- **Feed's file is renamed by a user**: the feed keeps updating it under the new name.
- **Feed's file is moved out of the folder**: the feed pauses and its members are told; resuming creates a new file in the folder.
- **Feed's file or folder is moved to the trash bin**: its feeds are deleted; restoring the file does not restore the feed.
- **Folder moves to another owner or parent, or its ownership is transferred**: membership, owner and quota are determined afresh for the next run. If the new location does not support feeds, the feed pauses.
- **Versions are disabled or expired on the instance**: normal version settings apply; feeds give no extra guarantee.
- **Server was down when a feed was due**: it runs once afterwards, not once per missed time.
- **Saved secrets can no longer be read** (for example after a restore): the run fails and asks for the sign-in details to be entered again.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Folder members MUST be able to choose *New → Add from link* in any folder where they have Upload permission. Permission MUST be checked on the server when the link is added and again before the file is stored.
- **FR-002**: The system MUST accept only `http` and `https` URLs, and MUST refuse URLs with an embedded user name or password, pointing the user to the sign-in fields.
- **FR-003**: The dialog MUST suggest a name from the last path segment of the URL. If the user leaves the suggestion unchanged, a file name announced by the source takes precedence; a name entered by the user always wins.
- **FR-004**: If the name is taken, Add from link MUST save the file as `name (2).ext`, then `(3)` and so on, without changing the existing file.
- **FR-005**: File names from any origin MUST be treated as a single name inside the target folder and MUST satisfy the instance's file naming rules. Invalid names from a user or trigger are refused; invalid names from a source are cleaned up.
- **FR-006**: Downloads MUST run in the background. The person who added the link MUST see progress and be notified of success or the reason for failure. Pending links are visible only to that person and never appear as feeds.

**Which addresses can be reached**

- **FR-007**: The system MUST allow public addresses, and MUST allow private addresses only when the URL's host matches the admin's internal hosts list. Everything else MUST be refused with "This address can't be reached from Nextcloud", without revealing whether the host exists.
- **FR-008**: Loopback, link-local (including cloud metadata services) and unspecified addresses MUST always be refused, even for listed hosts.
- **FR-009**: The rules in FR-007 and FR-008 MUST be applied, using the settings in force at that moment, to every connection: when a link or feed is saved, at every run, for a URL supplied by a trigger, for any preliminary size request, and for every redirect. The connection MUST be made to the address that was checked. A stored result of an earlier check MUST NOT be used to allow a connection.
- **FR-010**: The rules MUST apply in the same way whether or not the instance generally allows outbound requests to local servers. Feeds MUST NOT require or change that general setting.
- **FR-011**: Redirects MUST be followed up to 5 hops, only to `http` or `https` addresses.
- **FR-012**: An internal hosts entry MUST be an exact host name or a `*.` suffix. `*.example.internal` matches names below `example.internal`, not `example.internal` itself or `badexample.internal`. Entries that would match everything, and IP addresses, MUST be rejected.

**Limits**

- **FR-013**: Files above the admin's maximum file size MUST be refused before download when the source announces the size, and MUST be stopped during download as soon as the limit is passed, whatever was announced. The limit applies to the content both as transferred and as stored.
- **FR-014**: The daily transfer budget MUST be a hard ceiling per person per day across all their links and feeds, including runs at the same time and sources that announce no size. All bytes received count, including those of failed, stopped and unchanged runs.
- **FR-015**: Runs count against the feed creator's budget, or that of the person who added the link. A run that doesn't fit MUST be skipped, or stopped when the ceiling is reached, without counting as a failure. The person is notified at most once per day.
- **FR-016**: A run MUST end as failed if no connection is made within 30 seconds, no data arrives for 5 minutes, or it takes longer than 6 hours.
- **FR-017**: Content from failed, stopped or discarded runs MUST NOT appear in the folder, and temporary data MUST be removed.

**Feeds**

- **FR-018**: Folder members MUST be able to create a feed with *Keep this up to date*, choosing every hour, every day at a time, every week on a day and time, or when triggered. The first run starts immediately.
- **FR-019**: Scheduled times MUST use the time zone of the person who set the schedule, and the Feeds tab MUST show that zone.
- **FR-020**: Scheduled feeds MUST NOT run more often than the admin's minimum interval, including feeds that existed before it was raised. *Run now* and triggers are not subject to it.
- **FR-021**: Feeds MUST NOT be available in group folders, external storage (including folders received from other servers) or end-to-end encrypted folders. The server MUST enforce this, not only the interface.
- **FR-022**: When fetched content differs from that of the last successful run, the system MUST replace the content of the feed's own file in place and keep the previous content as a version. When it is identical, the file MUST be left untouched.
- **FR-023**: Only a complete, successful response counts as content. Any other response is a failed run and leaves the file untouched.
- **FR-024**: A feed MUST only ever write to its own file. If its name is taken by another file when the feed's file is first created or when a trigger names it, the numbering of FR-004 applies. Editing a feed to a name that is taken is refused.
- **FR-025**: A feed's file name is fixed at the first successful run using the rules of FR-003, and can be changed by editing the feed. A `name` given by a trigger renames the feed's file when that run stores new content; it does not create a second file or change the configured name.
- **FR-026**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner. A successful run or a resume resets the count.
- **FR-027**: Different feeds MUST be able to run at the same time, so a slow one does not hold up others. One feed MUST have at most one run in progress and one waiting; a newer request replaces the waiting one.
- **FR-028**: Immediately before a run starts and again before content is stored, the system MUST check that the feature is on, the feed exists and is not paused, the folder still supports feeds, and the creator has an enabled account and is a folder member. If any check fails, nothing is stored. If the feed's URL or sign-in was edited meanwhile, the outdated result is discarded and the feed runs again.
- **FR-029**: Fetched files MUST behave like any other file in the folder: they are stored with and count against the quota of the folder owner, and versions, trash bin, locking and file access control rules apply.

**Managing feeds**

- **FR-030**: The folder sidebar MUST have a **Feeds** tab listing each feed's name, source host, schedule, last run (time, result, size), next run, state and creator, plus the trigger URL with a copy button for *When triggered* feeds.
- **FR-031**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder. Membership MUST be checked on the server, before anything else happens, for each of these operations, including listing. People who are not members get the same answer as for a feed that does not exist. Public link visitors and users of other servers are never members.
- **FR-032**: Deleting a feed MUST remove its settings and secrets and keep its file.
- **FR-033**: Sign-in options are none, user name and password, or token. Saved sign-in details and signing secrets MUST be stored encrypted and MUST never be returned to anyone or written to logs, Activity or error messages; the interface only shows that they exist.
- **FR-034**: Editing a feed MUST keep saved sign-in details when the fields are left empty and the URL stays at the same source. When the URL changes to a different source, the editor MUST enter them again or pick "none".
- **FR-035**: Saved sign-in details MUST be sent only to the same source as the feed's saved URL. They MUST NOT be sent to a different source reached by redirect or named by a trigger; such a run continues without them.

**Triggers**

- **FR-036**: Each *When triggered* feed MUST have a trigger URL containing a random secret that can't be guessed or derived from the feed's number. It MUST be usable with one plain `curl` command, without an account or signing code. Any folder member MUST be able to replace it, which makes the old one stop working at once.
- **FR-037**: A `POST` to the trigger URL starts a run. The optional JSON body may contain `url` and `name`, which apply to that run only. The body MUST be read as JSON whatever content type is declared; an unreadable or invalid body MUST be refused rather than ignored.
- **FR-038**: When a feed has a signing secret, calls MUST carry the header `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body>` computed with that secret. Any folder member can set, replace or remove the secret.
- **FR-039**: Trigger calls MUST be answered as follows: accepted `202` with `{"run":"queued"}`; missing or wrong signature `401`; invalid body `400`; too many calls `429`; and `404`, always in the same form, for an unknown URL, a feed that is paused or not *When triggered*, or a feature that is switched off.
- **FR-040**: Accepted calls MUST be limited to 30 per minute per feed, whoever calls and from wherever. Repeated calls with unknown trigger URLs or wrong signatures MUST be slowed down per caller and MUST NOT use up a feed's allowance.

**When people leave**

- **FR-041**: When a feed's creator stops being a folder member for any reason (share removed, expired or reduced, group or team membership ended, account disabled or deleted), the feed MUST pause and the remaining members MUST be notified as in Story 6. If the change can't be noticed immediately, it MUST be noticed at the next run at the latest, before anything is fetched. Regained access does not resume the feed by itself. A member who resumes a feed whose creator is no longer eligible becomes its creator; otherwise resuming leaves the creator unchanged.
- **FR-042**: Deleting an account MUST delete the feeds in folders that account owned, its pending links and its usage records. Feeds it created in other people's folders are paused under FR-041.
- **FR-043**: Deleting a feed's file or folder MUST delete the feed and its secrets. Moving or renaming the folder MUST keep the feed.

**Administration and visibility**

- **FR-044**: Admin settings → Files → *Add from link and feeds* MUST offer the settings below, editable only by admins and validated on the server:

  | Setting | Default | Allowed values |
  |---------|---------|----------------|
  | Allow add from link (master switch for both features) | On | On / Off |
  | Allow feeds | On | On / Off |
  | Internal hosts | Empty | One entry per line, see FR-012 |
  | Maximum file size | 2 GB | 1 MB – 50 GB |
  | Daily transfer budget per person | 10 GB | 0 = unlimited |
  | Minimum feed interval | 1 hour | 1 hour – 1 week |

- **FR-045**: Switching a feature off MUST hide it, refuse new requests on the server and prevent further runs, while keeping existing feeds.
- **FR-046**: Folder Activity MUST show links added, feeds created, edited, paused, resumed and deleted (and by whom), and files updated by a feed with its creator's name. It MUST NOT contain source or trigger URLs.
- **FR-047**: The audit log MUST record setting changes; feed creation, edits (names of changed fields), deletion, pause, resume and replacement of the trigger URL, with the person; and every run with feed, source URL, bytes, result and how it was started (schedule, *Run now* and by whom, or trigger with client IP). URLs MUST be recorded without their query part, which often carries access tokens. Trigger URLs MUST never be recorded.
- **FR-048**: Notifications MUST cover: link finished, run failed, feed paused, and budget reached.
- **FR-049**: Failure reasons shown to users MUST be understandable and MUST NOT include the source's response content or internal network addresses.
- **FR-050**: On instances that opted in to telemetry, the system MUST report only aggregate numbers: links added, feeds by schedule type, runs per day, median run size, share of unchanged runs, and re-upload rate of large files.

### Key Entities

- **Feed**: belongs to one folder. Has a display name, source URL, configured file name, schedule with time zone, sign-in type and encrypted details, trigger secret, optional encrypted signing secret, paused state and reason, consecutive failure count, creator, and time, result, content fingerprint and size of the last run. Linked to at most one file.
- **Pending link**: a one-off download for one person into one folder. Has the same source details as a feed and is removed, with its secrets, after its run.
- **Run**: one fetch for a feed or pending link. Has how it was started, any per-run URL and name, bytes, and result. Its lasting record is the audit log.
- **Daily usage**: bytes received per person per day, kept for 7 days.
- **Feature settings**: the instance-wide values in FR-044.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can start adding a file from a pasted link in under 30 seconds without leaving the Files app.
- **SC-002**: The share of uploads over 50 MB that re-upload the same file name to the same folder within 48 hours falls from about 11% to under 4% on opted-in instances.
- **SC-003**: At least 95% of scheduled runs start within 10 minutes of their due time when the instance's background processing runs as recommended.
- **SC-004**: After any number of feed updates, 100% of existing share links to the file open its current content.
- **SC-005**: A folder member who did not set up a feed can correct a moved path and confirm a successful run in under 2 minutes, without knowing the source's password.
- **SC-006**: A release engineer can connect a pipeline with one command line and no signing code.
- **SC-007**: In testing, no attempt to reach a non-permitted internal address succeeds, whether by saved URL, trigger, redirect or changed name resolution.
- **SC-008**: In testing, saved sign-in details are never received by a source other than the one they were entered for.
- **SC-009**: No person's transfers exceed the daily budget, including with 20 runs started at once.
- **SC-010**: After a creator loses access by any route, no further content from their feeds is stored until another member resumes them.
- **SC-011**: Every feed change and run performed in an acceptance test can be found in the audit log, and no secret can be found in the log, Activity or notifications.
- **SC-012**: All four design partners replace their current workaround for at least one real use case during the beta.

## Assumptions

### Where this specification departs from or completes the PRD

These were decided without stakeholder input and should be confirmed by product and engineering.

- **Trigger URLs contain a secret.** The PRD's URL uses only the feed's sequential number, so anyone could start runs, and choose what gets stored, by counting. A random part keeps the "one curl line" promise. The URL looks different from the PRD example.
- **Addresses are checked on every connection.** The PRD reuses the check made when a feed is saved. That would leave trigger URLs, redirects and changed name resolution unchecked for internal feeds, contrary to goal G4.
- **Saved sign-in details stay with their source.** The PRD sends them to any URL named by a trigger and keeps them after any edit, so a caller or member could have them sent to their own server. The PRD's own scenario (a new path on the same instrument) still works without the password. If the instrument moves to a new host, details must be entered again.
- **Deleted accounts pause feeds.** The PRD contradicts itself: goal G6 says such feeds stop and members are told, while §8 hands them silently to the folder owner. G6 was followed.
- **Access is checked at every run.** The PRD computes membership only for actions in the Files app and reacts only to share changes, which misses group changes and expired shares.
- **Limits hold during the download.** The PRD relies on announced sizes and records usage afterwards, which missing sizes, failures and parallel runs would bypass.
- **The trigger call limit is per feed**, as the PRD intends; limiting by caller or user would not achieve that.
- **Audit log URLs omit the query part**; the PRD asks for the URL without addressing tokens in it.
- **The 5-minute stall and 6-hour run limits are new.** The PRD has no overall timeout, so an unresponsive source could occupy background processing indefinitely.
- **Name collisions for feeds** are not covered by the PRD; never overwriting an unrelated file was chosen.

### Accepted consequences

- Anyone holding a trigger URL can choose the content stored in that feed's file, from any permitted address. This includes former members until the URL is replaced. Replacing it automatically when someone leaves was rejected because it would silently break pipelines.
- Signed trigger calls follow the PRD's format, which has no protection against a captured call being repeated. The call limit bounds the effect; a time-stamped format would be a later addition.
- Members with Upload but not Edit permission can cause a feed's own file to be replaced, because the PRD gives Upload members full control of feeds. Previous content remains available as versions.
- A member's edits and *Run now* use the creator's budget, as the PRD specifies. The audit log shows who did it.
- Members can fetch anything a listed internal host serves without sign-in. Admins should list only hosts whose content folder members may see.

### Scope

- Out of scope: two-way sync, uploading to sources, protocols other than HTTP(S), mirroring sites or directory listings, and feeds in the locations of FR-021. Add from link does work in group folders and external storage.
- The PRD's open questions are answered "not in this release": unpacking archives, keeping the last *n* files separately, a feed badge in the file list, and listing feeds of subfolders on the parent.
- People with view-only access see a feed's updates in Activity but not the Feeds tab.
- The budget day is the calendar day in the server's time zone.
- Rollout is on by default for new and updated 36.0.0 instances, with the beta from 14 January 2027 and feature freeze on 18 February 2027.

### Dependencies and inputs for planning

- The feature is part of the existing Files app and builds on the server's existing background jobs, sharing, versions, notifications, Activity, audit log and encrypted storage of secrets. No new app is planned.
- Outbound requests use the server's common HTTP client, including its proxy, certificate and user agent settings. In this repository, allowing local addresses for a request switches off that client's address checks completely, including those on redirects, so using that option alone does not satisfy FR-007 to FR-011.
- The PRD proposes storing files from the folder owner's perspective, because background work has no signed-in user. That perspective has the owner's rights, so FR-028's check of the creator's access must be made explicitly.
- The PRD proposes the authenticated operations `GET` and `POST /feeds`, `PUT` and `DELETE /feeds/{id}`, `POST /feeds/{id}/run`, `/pause` and `/resume`, and `POST /links` under `files/api/v1`, and a scheduler that looks for due feeds every 5 minutes. Replacing the trigger URL needs an additional operation.
- The project constitution in this repository is an unfilled template, so the repository's `AGENTS.md` supplies the governing rules, including tests for all logic and permission checks before the operations they guard.
