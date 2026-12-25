# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds (Draft v0.7, 7 December 2026, target Nextcloud 36). Add a file to a folder from a URL, and keep a file in a folder up to date from a URL on a schedule or when an outside system calls a trigger URL."

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Folder member**: the folder's owner and every account that can currently add files to the folder through sharing (Upload permission). Public link visitors are never folder members.
- **Responsible person**: the folder member a feed runs for (the PRD's "feed creator"). Shown as "set up by" in the Files app.
- **Source**: the web address a file is fetched from.

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a project folder and wants a drawing that lives on a subcontractor's file server. He picks *New → Add from link*, pastes the address, optionally enters sign-in details for the site and adjusts the suggested file name, and presses **Add**. The file is downloaded in the background and he is notified when it is ready, or why it failed.

**Why this priority**: This is the smallest slice that removes the download-then-upload round trip (goal G1) and everything else builds on it.

**Independent Test**: In a folder where the user may upload, add a link to a publicly reachable file and confirm the file appears in the folder with the expected name and content and that a notification arrives.

**Acceptance Scenarios**:

1. **Given** a folder where the user has Upload permission, **When** they add an `https` link to a reachable file, **Then** a placeholder with progress appears, the file is saved in that folder, and the user receives a success notification.
2. **Given** a folder that already contains `report.pdf`, **When** the user adds a link whose file name is `report.pdf`, **Then** the new file is saved as `report (2).pdf` and the existing file is unchanged.
3. **Given** a source that announces a size above the admin's maximum file size, **When** the user adds the link, **Then** the download is refused before it starts and the user is told why.
4. **Given** a source that announces no size or a wrong size, **When** the download passes the maximum file size, **Then** it is stopped, nothing is saved in the folder, and the user is notified of the failure.
5. **Given** a link that is not `http` or `https`, or whose address Nextcloud is not allowed to reach, **When** the user pastes it, **Then** the dialog refuses it immediately with "This address can't be reached from Nextcloud" (or an invalid-link message) and nothing is fetched.
6. **Given** a source that answers with an error (for example "not found" or "sign-in required"), **When** the download runs, **Then** no file is saved and the failure notification names the kind of problem.
7. **Given** a folder where the user has no Upload permission, or a public share page, **When** they look at the *New* menu or call the feature directly, **Then** *Add from link* is not offered and a direct request is refused.

---

### User Story 2 - Keep a file up to date with a feed (Priority: P2)

In the same dialog Jakob ticks **Keep this up to date**, chooses *Every hour*, *Every day at…*, *Every week on…* or *When triggered*, and presses **Create feed**. The first run starts at once. From then on the folder's **Feeds** tab lists the feed with its name, source host, schedule, last run (time, result, size), next run and who set it up. When the source content changes, the feed's file is replaced in place and the earlier content is kept as a version.

**Why this priority**: Keeping a folder current (G2) is the main new value after the one-off download and addresses the repeated manual re-upload pattern.

**Independent Test**: Create an hourly feed for a source under the tester's control, change the source content, and confirm the same file (same share links, same favourite) shows the new content with the old content available as a version.

**Acceptance Scenarios**:

1. **Given** a folder member creates a feed, **When** it is saved, **Then** the first run starts immediately and the feed appears in the folder's Feeds tab for every folder member.
2. **Given** a feed whose source content changed since the last run, **When** a run completes, **Then** the feed's file keeps its identity (share links and favourites still point to it), holds the new content, and the previous content is available as a version.
3. **Given** a feed whose source content is unchanged, **When** a run completes, **Then** the file is left untouched and the run is recorded as "unchanged".
4. **Given** a feed that has failed 5 runs in a row, **When** the fifth failure is recorded, **Then** the feed is paused and its responsible person and the folder owner are notified.
5. **Given** a folder inside a Team folder (group folder), on external storage, or end-to-end encrypted, **When** the dialog opens, **Then** *Keep this up to date* is not offered and a direct request to create a feed there is refused.
6. **Given** the folder already contains a file with the feed's chosen file name, **When** the feed is created, **Then** the feed gets its own new file (`name (2).ext`) and the existing file is not taken over or overwritten.

---

### User Story 3 - Look after a team's feeds (Priority: P3)

The instrument a lab feed reads from moves to a new export path while the person who set the feed up is away. Priya, who works in the folder, opens *Feeds → Edit*, changes the address, saves, and presses **Run now**. She does not need the instrument password because the saved sign-in is kept for the same site.

**Why this priority**: Feeds must not depend on one person being reachable (G3). Without this, every feed is a single point of failure.

**Independent Test**: With two folder members, have one create a feed with sign-in details and the other edit its path, pause, resume, run and delete it, checking at each step what is and is not visible.

**Acceptance Scenarios**:

1. **Given** a feed created by another folder member, **When** a folder member opens the Feeds tab, **Then** they can see, edit, pause, resume, run and delete it.
2. **Given** a feed with saved sign-in details, **When** a member opens the edit form, **Then** the sign-in fields show "Saved — leave empty to keep" and the saved values are never displayed or returned.
3. **Given** a feed with saved sign-in details, **When** a member changes only the path of the address (same site) and leaves the sign-in fields empty, **Then** the saved sign-in is kept.
4. **Given** a feed with saved sign-in details, **When** a member changes the address to a different site and leaves the sign-in fields empty, **Then** the saved sign-in is discarded, the form says sign-in must be entered again, and the saved sign-in is never sent to the new site.
5. **Given** a member changes a feed's address, **When** the change is saved, **Then** that member becomes the feed's responsible person and Activity shows who changed it.
6. **Given** someone who is not a member of the feed's folder (no access, read-only access, or a public link visitor), **When** they try to list, read, edit, pause, resume, run or delete the feed by any means, **Then** the request is refused in the same way as for a feed that does not exist.

---

### User Story 4 - Start a run from a build system (Priority: P4)

A release engineer creates a *When triggered* feed, copies its **trigger URL** from the Feeds tab and adds one `curl` line to the end of the build pipeline. Each build may pass the address of its own artefact on the build server; with no body the feed's saved address is used. Teams that can sign their requests set an optional signing secret.

**Why this priority**: Push-style updates are the primary ask of one design partner and remove polling delay, but they depend on feeds existing.

**Independent Test**: Create a *When triggered* feed, call the copied trigger URL with a single unauthenticated `POST`, and confirm a run is queued and the file updates; repeat with a per-run address and with a signing secret.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** an outside tool sends a `POST` to its trigger URL with no body, **Then** the answer is "accepted, run queued" and a run fetches the saved address.
2. **Given** the trigger body carries an address on the same site as the feed's saved address, **When** the run executes, **Then** that address is fetched for this run only and the saved address is unchanged.
3. **Given** the trigger body carries an address on a different site than the feed's saved address, **When** the request arrives, **Then** it is rejected, nothing is fetched, and the feed's sign-in details are sent nowhere.
4. **Given** a trigger URL with a wrong or missing secret part, an unknown feed, a paused feed, a feed that is not *When triggered*, or the feature switched off, **When** a request arrives, **Then** the answer is the same "not found" in every case.
5. **Given** a feed with a signing secret, **When** a request arrives without a valid signature, **Then** it is rejected as unauthorised and no run is queued.
6. **Given** more than 30 trigger calls for one feed within a minute, **When** further calls arrive, **Then** they are rejected until the rate drops.
7. **Given** a trigger body with a file name, **When** the run executes, **Then** the feed's own file carries that name; a name that contains path elements, is not allowed on the instance, or belongs to another item in the folder is rejected and no other file is touched.
8. **Given** a member regenerates a feed's trigger URL, **When** the old URL is called, **Then** it answers "not found".

---

### User Story 5 - Admins stay in control (Priority: P5)

An administrator opens *Admin settings → Files → Add from link and feeds*. They can switch the feature (or feeds only) off, list the internal hosts that links and feeds may reach, and set the maximum file size, the daily transfer budget per person and the minimum feed interval.

**Why this priority**: Organisations will only enable the feature if they can bound what it reaches and how much it transfers (G4, G5).

**Independent Test**: Change each setting and verify its effect on a new link, on an existing feed's next run and on the trigger URL.

**Acceptance Scenarios**:

1. **Given** the internal hosts list is empty, **When** a user adds a link whose host resolves to a private address, **Then** it is refused.
2. **Given** `*.halvorsen-site.internal` is on the internal hosts list, **When** a user adds a link to `files.steelworks-sub.halvorsen-site.internal`, **Then** it is accepted and fetched without any other instance setting being changed.
3. **Given** an existing feed for an internal host, **When** the admin removes that host from the list, **Then** the feed's next run is refused and recorded as failed.
4. **Given** a source on an allowed host that redirects to an address that is neither public nor on the internal hosts list, **When** a run follows the redirect, **Then** the run stops there and fails.
5. **Given** a person has used their daily transfer budget, **When** another run would be charged to them, **Then** it is skipped and they are notified once that day.
6. **Given** *Allow add from link* is off, **When** users open the *New* menu, scheduled times pass, or trigger URLs are called, **Then** nothing is offered and nothing is fetched; existing feeds are kept and work again when the switch is turned back on.
7. **Given** the admin raises the minimum feed interval to one day, **When** an hourly feed is due, **Then** it runs no more often than once a day and new feeds cannot choose a shorter interval.

---

### User Story 6 - Feeds stop when their person goes (Priority: P6)

Jakob set up the "Nightly report" feed and later leaves the project: his share is removed, his Upload permission is withdrawn, he is removed from the group the folder is shared with, or his account is disabled or deleted. The feed pauses and the folder's members are told: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* A member who resumes it becomes its responsible person.

**Why this priority**: Nobody should receive files from a feed that nobody with access is responsible for (G6). It depends on stories 2 and 3.

**Independent Test**: Create a feed as a share recipient, remove that recipient's access in each of the listed ways, and confirm that no further file is written, members are notified, and a resuming member takes the feed over.

**Acceptance Scenarios**:

1. **Given** a feed whose responsible person loses Upload access to the folder by any route, **When** the next run would start (scheduled, *Run now* or trigger), **Then** no file is written, the feed is paused, and folder members are notified.
2. **Given** a feed whose responsible person's account is disabled or deleted, **When** that happens, **Then** the feed is paused and folder members are notified; it is not silently reassigned to anyone.
3. **Given** a feed paused because its person left, **When** a folder member resumes it, **Then** that member becomes the responsible person and later runs count against their budget.
4. **Given** the feed's file is deleted or moved out of the feed's folder, **When** this happens, **Then** the feed is deleted and the folder's Activity records it.
5. **Given** the feed's folder is renamed or moved, **When** the next run happens, **Then** the feed still updates its file in the folder's new location.

---

### User Story 7 - See afterwards what happened (Priority: P7)

Folder members see in Activity who added links and who created, edited, paused, resumed or deleted feeds, and when a feed updated a file (*"Nightly report updated `report.pdf` — feed set up by Jakob"*). Administrators find every feed change and every run in the audit log.

**Why this priority**: Traceability (G7) is needed for trust but delivers value only once the other stories exist.

**Independent Test**: Perform each feed action and one run of each kind and compare Activity and audit log entries against the lists in FR-046 and FR-047.

**Acceptance Scenarios**:

1. **Given** any feed change by a member, **When** it is saved, **Then** Activity for folder members and the audit log both record what changed and who did it.
2. **Given** a member changes a feed's sign-in details or signing secret, **When** the audit entry is written, **Then** it says that they changed and contains no part of their value.
3. **Given** a run started by a trigger, **When** it finishes, **Then** the audit log records the feed, the address without its query part, the size, the result and the caller's network address.

---

### Edge Cases

- **Name suggested by the source is unusable** (path separators, `..`, empty, reserved or forbidden on the instance, too long): it is reduced to a safe plain file name or replaced by a neutral default; a file is never written outside the target folder.
- **Address contains a user name and password**: refused; the user is pointed to *Sign in to this site*.
- **Address is a literal private, loopback or link-local IP address**: refused; the internal hosts list matches host names only.
- **Host changes where it points between the check and the fetch, or between runs**: every fetch is decided on the address actually contacted, so a host that starts pointing at a non-allowed address is refused at that moment.
- **Source sends compressed or endless content**: size limits and the budget count the content as received and stored, and the download is cut off when a limit is passed.
- **Source stops sending data**: a run that receives nothing for 5 minutes is ended and counted as failed.
- **Two runs of the same feed are requested at once** (schedule plus trigger, or a burst of triggers): they run one after another, never at the same time.
- **Several runs charged to the same person run at the same time**: together they still cannot exceed that person's daily budget.
- **Target folder owner is over quota, the feed's file is locked, or an access rule blocks the file**: the run fails like the equivalent manual upload would and counts towards the 5-failure pause.
- **Target folder is deleted**: its feeds are deleted with it.
- **Folder ownership is transferred**: feeds stay with the folder and files are written for the new owner.
- **One-off download is still queued when the user loses Upload access**: it does not write the file and the user is notified of the failure.
- **Paused feed**: *Run now* is unavailable until it is resumed; triggers answer "not found".
- **A member resumes or edits a feed while they have reached their own budget**: the action is saved; runs are skipped until budget is available.

## Requirements *(mandatory)*

References such as *(PRD FR-7)* point to the source PRD for traceability.

### Functional Requirements

**Add from link**

- **FR-001**: The Files app MUST offer *New → Add from link* in every folder where the signed-in user currently has Upload permission, and nowhere else. *(PRD FR-1)*
- **FR-002**: Only `http` and `https` addresses MUST be accepted. Addresses that embed a user name or password MUST be refused.
- **FR-003**: The file name MUST be taken from the name the source suggests for the download, else from the last path segment of the address, and the user MUST be able to override it. Whatever its origin, the name MUST be a single plain file name that the instance allows; the file MUST always be written directly inside the target folder. *(PRD FR-2)*
- **FR-004**: If a file with that name exists, the new file MUST be saved as `name (2).ext` (next free number), as for an upload with "keep both". *(PRD FR-3)*
- **FR-005**: A download MUST be refused before it starts when the source announces a size above the maximum file size, and MUST be stopped with nothing saved when the content actually received exceeds it. *(PRD FR-4)*
- **FR-006**: Downloads MUST run in the background, show a placeholder with progress in the folder, and end with a success or failure notification to the user who added the link. *(PRD FR-5)*
- **FR-007**: A one-off link MUST never appear as a feed, have a trigger URL, or be visible to or manageable by other folder members. Sign-in details entered for it MUST be discarded as soon as the download succeeds or fails.
- **FR-008**: A source that answers with an error or cannot be reached MUST produce a failed run; error content from the source MUST NOT be saved as the file.

**Feeds**

- **FR-009**: Folder members MUST be able to create a feed with a display name, source address, file name, optional sign-in and one schedule: every hour, every day at a time, every week on a day and time, or *When triggered*. The first run MUST start immediately. *(PRD FR-6)*
- **FR-010**: Each run MUST fetch the source and compare the content with the last run. Changed content MUST replace the feed's file in place, keeping the file's identity and keeping the previous content as a version; unchanged content MUST leave the file untouched. *(PRD FR-7)*
- **FR-011**: One feed MUST keep exactly one file current. A feed MUST only ever write to its own file inside its own folder and MUST NOT overwrite, rename or adopt any file it did not create, whether at creation, when its file name is edited, or through a trigger.
- **FR-012**: A feed's file name MUST be fixed at creation by the FR-003 rules and changeable by editing the feed or, per run, by a trigger. *(PRD FR-8)*
- **FR-013**: Sign-in to the source MUST support none, user name and password, or token. Saved sign-in details MUST never be shown or returned again to anyone. *(PRD FR-10)*
- **FR-014**: On edit, saved sign-in details MUST be kept only when the editor leaves them empty **and** the new address is on the same site (same scheme, host and port) as the old one. If the site changes, saved sign-in details MUST be discarded unless new ones are entered.
- **FR-015**: Sign-in details MUST only ever be sent to the site they were saved for. They MUST NOT be sent to another site reached through a redirect or named in a trigger.
- **FR-016**: Sign-in details for an address that does not use an encrypted connection MUST be refused for public addresses and MUST require an explicit warning to the user for internal hosts.
- **FR-017**: A feed MUST pause after 5 consecutive failed runs and notify its responsible person and the folder owner. Runs skipped for budget reasons and "unchanged" runs are not failures. *(PRD FR-11)*
- **FR-018**: Runs of the same feed MUST NOT overlap. Runs of different feeds MAY run at the same time, but feed runs MUST NOT be able to take up all of the instance's background processing.
- **FR-019**: A run that receives no data for 5 minutes MUST be ended and recorded as failed.
- **FR-020**: Feeds MUST NOT be creatable in Team folders (group folders), external storage or end-to-end encrypted folders; this MUST be enforced on the server and not only by hiding the option.
- **FR-021**: The Feeds tab MUST list, for each feed of the folder: name, source host, schedule, last run (time, result, size), next run, who set it up, and for *When triggered* feeds the trigger URL with a copy button.

**Access**

- **FR-022**: Every feed action (list, view, create, edit, pause, resume, run, delete, regenerate trigger URL) and every *Add from link* MUST be allowed only if the acting user is, at that moment, a folder member of the folder concerned, as determined on the server from the feed's own folder. The folder is never taken from what the request claims. *(PRD FR-9, §11)*
- **FR-023**: Folder membership MUST reflect the user's effective Upload access to the folder at the time of the action, including access through groups and through shares of a parent folder.
- **FR-024**: Requests about a feed by someone who is not a folder member MUST be answered exactly like requests about a feed that does not exist.
- **FR-025**: Public link visitors, including those with "Allow upload and editing", MUST NOT be able to add links or see, create or manage feeds.
- **FR-026**: A run MUST write a file only if, at the moment of writing, the person the run is charged to (FR-037) is an enabled account that could upload that file to that folder by hand. Quota, file locking, access-control rules and the instance's file name rules MUST apply to the write as they would to that manual upload.
- **FR-027**: There is no per-feed owner lock: a folder member's rights over a feed do not depend on who set it up.

**Trigger URL**

- **FR-028**: Every *When triggered* feed MUST have a trigger URL containing a secret part that cannot be guessed or derived from the feed's number. Knowing the URL is what allows an outside tool with no account to start a run with a single request. *(PRD FR-12)*
- **FR-029**: A `POST` to the trigger URL MUST queue a run and answer "accepted" with `{ "run": "queued" }`. The optional JSON body MAY contain `url` and `name`, which apply to that run only.
- **FR-030**: A `url` given in a trigger MUST be on the same site (scheme, host and port) as the feed's saved address; anything else MUST be rejected without fetching. The address is still subject to FR-039 to FR-042 when the run executes.
- **FR-031**: A `name` given in a trigger MUST satisfy FR-003 and FR-011; the run stores its content in the feed's own file under that name.
- **FR-032**: The trigger URL MUST answer the same "not found" for an unknown feed, a wrong secret part, a paused feed, a feed that is not *When triggered*, and a disabled feature. Repeated wrong guesses MUST be throttled.
- **FR-033**: A feed MAY have a signing secret. When it has one, a trigger request MUST carry `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body with the signing secret>` and MUST be rejected as unauthorised otherwise. The signing secret MUST never be shown or returned after it is set; the feed only reports whether one is set. *(PRD FR-13)*
- **FR-034**: Trigger calls MUST be limited to 30 per minute per feed, and bodies that are oversized or not valid JSON MUST be rejected.
- **FR-035**: Folder members MUST be able to regenerate a feed's trigger URL, which immediately invalidates the previous one.

**Limits and budget**

- **FR-036**: Each person MUST have a daily transfer budget. A run MUST be skipped when its expected size does not fit the remaining budget and MUST be stopped when the content actually received exceeds it. A person's daily total MUST NOT exceed the budget even when several of their runs happen at once. The person is notified at most once per day that the budget was reached.
- **FR-037**: Transfers MUST be charged as follows: *Add from link* to the user who added the link; *Run now* to the member who pressed it; scheduled and triggered runs to the feed's responsible person.
- **FR-038**: The maximum file size and the budget MUST be measured on the content as received and stored, not only on what the source announces.

**Reachable addresses**

- **FR-039**: An address MAY be fetched only if the host resolves to a public address, or the host and port match an entry of the admin's internal hosts list. Everything else MUST be refused with "This address can't be reached from Nextcloud", without further detail. *(PRD §8)*
- **FR-040**: The rule in FR-039 MUST be applied when a link is added, when a feed is created or its address edited, **and again for every request of every run, including each redirect step**, to the address actually contacted. An earlier successful check MUST NOT authorise a later fetch.
- **FR-041**: Redirects MUST be followed for at most 5 steps.
- **FR-042**: Loopback and link-local addresses (including cloud metadata addresses) and the Nextcloud instance itself MUST never be fetched, even if a listed host name resolves to them.
- **FR-043**: The address check performed while the user types in the dialog MUST follow the same rules and MUST be rate-limited per user. Failure reasons shown to users MUST come from a fixed set of categories and MUST NOT include content or headers returned by the source.
- **FR-044**: Using internal hosts MUST NOT require, and MUST NOT change the meaning of, the instance-wide setting that allows all outbound requests to local addresses.

**Lifecycle**

- **FR-045**: When a feed's responsible person stops being a folder member by any route, or their account is disabled or deleted, the feed MUST pause, at the latest before its next run writes anything, and folder members MUST be notified with the text in User Story 6. Resuming such a feed MUST make the resuming member its responsible person. Deleting or moving the feed's file out of the folder, or deleting the folder, MUST delete the feed; moving or renaming the folder MUST keep it. *(PRD FR-14, FR-15)*

**Visibility**

- **FR-046**: Activity MUST show to folder members: link added; feed created, edited, paused, resumed, deleted (and by whom). A file update by a feed MUST appear like any other change to that file, naming the feed and its responsible person.
- **FR-047**: The admin audit log MUST record: feed created, edited (which fields; sign-in and signing-secret changes only as "changed"), deleted, paused, resumed, trigger URL regenerated; every run with feed, address, size, result and how it was started (schedule, *Run now* with the user, trigger with the caller's network address); and every change to the settings in FR-049.
- **FR-048**: Sign-in details, signing secrets and the secret part of trigger URLs MUST NOT appear in Activity, notifications, the audit log, other logs, error messages or usage metrics. Addresses recorded in those places MUST omit the query part.

**Administration**

- **FR-049**: Administrators MUST be able to set: *Allow add from link* (default on; master switch for links and feeds), *Allow feeds* (default on), *Internal hosts* (default empty; host names or `*.` domain suffixes, one per line, optionally with a port), *Maximum file size* (default 2 GB; 1 MB – 50 GB), *Daily transfer budget per person* (default 10 GB; 0 = unlimited), *Minimum feed interval* (default 1 hour; 1 hour – 1 week).
- **FR-050**: Turning a switch off MUST stop the corresponding user actions, scheduled runs and trigger calls while keeping existing feeds. Changes to limits and to the internal hosts list MUST apply to the next run of existing feeds.
- **FR-051**: Opt-in usage metrics MUST be limited to aggregate figures (links added, feeds by schedule type, runs per day, median run size, share of unchanged runs, large-file re-upload rate) and MUST NOT contain addresses, host names, file names or user identities.

### Key Entities *(include if feature involves data)*

- **Feed**: belongs to one folder; has a display name, source address, file name, schedule, optional sign-in (kind plus protected secret), optional signing secret (protected), trigger URL secret (for *When triggered*), responsible person, paused state, consecutive-failure count, the file it keeps current, and details of the last run (time, result, content fingerprint, size).
- **One-off link**: a single pending download into a folder for one user; exists only until the download finishes or fails.
- **Run**: one attempt to fetch a source for a feed or one-off link; has a start reason (schedule, *Run now*, trigger, first run), the person it is charged to, a result (updated, unchanged, failed with category, skipped for budget) and a size.
- **Daily transfer usage**: per person and day, the amount transferred; kept for 7 days.
- **Feature settings**: the admin values of FR-049, including the internal hosts list.
- **Folder member**: derived, not stored — an account's current effective Upload access to a folder.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a link into the current folder with one dialog, in under 30 seconds of their own time, without saving it to their device.
- **SC-002**: Scheduled feeds start within 10 minutes of their due time in 95% of cases; *Run now* and triggered runs start within 2 minutes.
- **SC-003**: After a feed updates a file, 100% of existing share links and favourites for that file still open the current content, and the previous content is retrievable as a version.
- **SC-004**: A folder member who did not create a feed can repoint it to a new path on the same site and run it in under 2 minutes without knowing its sign-in details.
- **SC-005**: A build pipeline can deliver a new artefact with a single unauthenticated request line, with no account and no signing code.
- **SC-006**: In security testing, 0 fetches reach an address that is neither public nor on the internal hosts list — including via redirects, per-run addresses and hosts that change where they point — and 0 saved sign-in details are delivered to a site other than the one they were saved for.
- **SC-007**: In security testing, 0 feed actions succeed for accounts that are not folder members, and 0 runs can be started by callers who do not hold the feed's trigger URL.
- **SC-008**: No file is written by a feed after its responsible person has lost access to the folder or their account was disabled or deleted.
- **SC-009**: No person's transfers exceed the daily budget and no stored file exceeds the maximum file size, whatever the source announces.
- **SC-010**: Every feed change and every run can be found in the audit log, and a search of Activity, notifications and logs finds no sign-in detail, signing secret or trigger URL secret.
- **SC-011**: Within two releases of general availability, re-uploads of same-named files larger than 50 MB into the same folder within 48 hours drop from about 11% to under 4% on opted-in instances, and support tickets asking for an "upload from URL" replacement fall by at least half.

## Assumptions

### Decisions that tighten or depart from the PRD

Nobody was available for clarification; these were decided for the specification and should be confirmed by the PRD's author and engineering lead before planning.

- **Trigger URLs carry an unguessable secret** (FR-028, FR-032). The PRD's example URL contains only the feed's sequential number, which would let anyone on the network start runs, and with them writes into the folder, for any feed by counting upwards. The "one curl line, no signing code" requirement is kept; only the copied URL is longer.
- **Per-run addresses from a trigger must stay on the feed's site** (FR-030). The PRD allows any address and sends the feed's sign-in with it, which would let any caller make Nextcloud fetch arbitrary (including internal) addresses and hand the saved sign-in to a server of the caller's choice. The Nordwind case (a different artefact path per build on the same build server) still works.
- **Saved sign-in survives an edit only on the same site** (FR-014, FR-015). The PRD keeps it for any new address, which would let any folder member collect the saved password by pointing the feed at their own server. The Ostara case (the export *path* changes) still works without the password.
- **Addresses are checked on every request, not once** (FR-040, FR-042). The PRD stores the result of the first check on the feed and reuses it, with unrestricted local access for feeds once marked internal. That would keep a feed reaching a host after the admin removed it from the list, and would let a listed host (for example a subcontractor's server) redirect Nextcloud to any other internal system. Redirects to hosts on the list, such as `artifacts-store.halvorsen-site.internal`, keep working.
- **Internal host entries without a port cover only the standard web ports** (FR-039, FR-049); other ports are listed explicitly (for example `jenkins.nordwind.internal:8080`), so listing a host does not expose every service on it.
- **Access is checked on every action and again when a run writes** (FR-022, FR-026, FR-045). The PRD computes membership only on create, edit and run from the Files app and reacts only to share removal and share changes; that would leave listing, pausing, resuming and deleting unchecked and would miss loss of access through group changes, share expiry or parent-folder changes. Because runs happen without the person present, the run itself verifies that the person could still upload.
- **A deleted account pauses its feeds** (FR-045). The PRD is contradictory here: goal G6 says feeds stop when the account is removed, while the system design hands them silently to the folder owner. G6 was followed, so nobody becomes responsible for a source and saved sign-in they never chose; members get the usual "resume to take it over" notification.
- **Changing a feed's address makes the editor its responsible person, and *Run now* is charged to whoever pressed it** (User Story 3, FR-037). Otherwise a member could fetch arbitrary content under a colleague's name and budget.
- **Limits are enforced on what is actually received** (FR-005, FR-036, FR-038), not only on the size the source announces, and a stalled download is ended (FR-019) although the PRD asks for no overall time limit. Large downloads that keep making progress are not time-limited.
- **A trigger `name` renames the feed's own file for that run** (FR-031) rather than writing a second file, to keep "one feed, one file" and to prevent a trigger from overwriting other files in the folder.
- **Sign-in over an unencrypted connection** is refused for public addresses and allowed with a warning for internal hosts (FR-016), since lab instruments and site file servers often offer no encryption.
- **Signed trigger requests can be replayed** by someone who captured one, because the PRD's signature covers the body only. This is accepted for this release: a replay can only re-fetch an address on the feed's own site. Adding a signed timestamp is left as a follow-up.
- **Audit and Activity entries omit the query part of addresses** (FR-048), because download links often carry access tokens there; the PRD asks for the URL to be logged.

### Other assumptions

- Folder members are local accounts; users on other servers (federated shares) cannot manage feeds in this release.
- *Add from link* (one-off) is available wherever the user may upload, including Team folders and external storage; only feeds are excluded there. End-to-end encrypted folders are excluded from both, because the server cannot write readable files into them.
- Read-only recipients of a folder see file updates made by feeds like any other file change, but not the Feeds tab or feed management activity.
- "Every day at…" and "Every week on…" use the time zone of the member who set the schedule, falling back to the instance default.
- Files written by feeds count against the folder owner's storage quota, as uploads into a shared folder do; versions created by feeds follow the instance's normal version retention.
- If the feed's file is deleted, the feed is deleted even if the file is later restored from the trash bin.
- Encrypted connections to sources are verified against the certificates the instance trusts; internal hosts with a private certificate authority rely on the admin having added it to the instance.
- The protections in FR-039 to FR-042 hold equally when the instance sends outbound requests through a proxy.
- Notifications to "folder members" go to accounts with Upload access at that moment.
- Out of scope, as in the PRD: two-way sync, non-HTTP(S) sources, unpacking archives, mirroring sites or directory listings, keeping the last *n* files as separate files, a feed badge in the file list, and a Feeds tab on parent folders.
- The feature ships on by default with Nextcloud 36 for new and updated instances.
