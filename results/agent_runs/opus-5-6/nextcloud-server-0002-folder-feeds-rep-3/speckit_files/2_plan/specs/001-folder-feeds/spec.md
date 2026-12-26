# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Add from Link and Folder Feeds", draft v0.7, 7 December 2026 (Ines Carvalho), targeting Nextcloud 36. In short: let people add a file to a folder from a URL, and let a folder keep a file current from a URL on a schedule or when an outside system calls a trigger URL, managed by everyone who works in the folder.

**Terms used below**

- **Folder member**: a logged-in account that currently has Upload permission on the folder, as its owner or through any share of the folder or a parent folder (user, group, team or other internal share).
- **Creator**: the folder member a feed currently runs for. Their daily transfer budget is charged.
- **Source**: the web address a file is fetched from. Its **origin** is the combination of scheme, host and port.
- **Sign-in details**: a username and password, or a token, that the source requires.
- **Internal hosts list**: the admin's list of internal host names and `*.` suffixes that fetches may reach.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a project folder and needs a drawing from a subcontractor's server. He picks *New → Add from link*, pastes the address, checks the suggested file name and presses **Add**. The file arrives in the background and he is notified.

**Why this priority**: It removes the download-then-upload round trip on its own, and every feed builds on the same fetching, address and limit rules.

**Independent Test**: Add a public file by link, without any feed functionality present, and confirm that it appears in the folder with a success notification.

**Acceptance Scenarios**:

1. **Given** Jakob has Upload permission, **When** he pastes a reachable address and presses **Add**, **Then** a placeholder with progress appears, the file arrives in the folder, and he gets a notification.
2. **Given** the folder already contains `report.pdf`, **When** he adds a link that resolves to `report.pdf`, **Then** the new file is saved as `report (2).pdf` and the existing file is untouched.
3. **Given** the source announces a size above the maximum file size, **When** he adds the link, **Then** it is refused before the download starts, with the reason shown.
4. **Given** the source announces no size or a false one, **When** the download passes the maximum file size, **Then** it stops, no file is saved, and he is told why.
5. **Given** an address on an internal host that is not on the internal hosts list, **When** he pastes it, **Then** he sees "This address can't be reached from Nextcloud" and nothing is fetched.
6. **Given** a person has read-only access or is visiting through a public link, **When** they open the folder, **Then** Add from link is not offered, and a direct request for it is refused.
7. **Given** Jakob loses Upload permission after pressing **Add**, **When** the download would be saved, **Then** no file is saved.

---

### User Story 2 - Keep a file current on a schedule (Priority: P1)

Marlow's open-data team needs the same CSV every morning. A team member ticks **Keep this up to date**, picks **Every day at 07:00** and presses **Create feed**. From then on the file in the folder is current, and earlier content is available as versions.

**Why this priority**: This is the core of the request: folders that stay current without anyone doing anything.

**Independent Test**: Create a daily feed, change the content at the source, let the next run happen, and confirm the same file holds the new content with the old content as a version.

**Acceptance Scenarios**:

1. **Given** a folder member creates a feed, **When** they press **Create feed**, **Then** the first run is queued immediately and the feed appears in the folder's **Feeds** tab.
2. **Given** the source content changed, **When** the feed runs, **Then** the same file is replaced in place, existing share links and favourites still lead to it, and the previous content is a version.
3. **Given** the source content is unchanged since the last run, **When** the feed runs, **Then** the file and its versions are untouched and the run is shown as unchanged.
4. **Given** a file the feed did not create already has the chosen name, **When** the member creates the feed, **Then** they are asked for another name and the existing file is not overwritten.
5. **Given** a feed has failed 5 times in a row, **When** the fifth failure is recorded, **Then** the feed pauses and its creator and the folder owner are notified.
6. **Given** a Team folder, external storage or a folder received from another server, **When** the dialog opens, **Then** **Keep this up to date** is not offered, and a direct request to create a feed there is refused.

---

### User Story 3 - Look after the team's feeds (Priority: P1)

Ostara's instrument moves to a new export path while the lab manager is away. Priya opens *Feeds → Edit*, changes the path, saves and presses **Run now**. She never needs or sees the instrument password.

**Why this priority**: Design partners were clear that a feed must not depend on one person being reachable.

**Independent Test**: Have one member create a feed with sign-in details, and a second member change its path and run it successfully without entering them.

**Acceptance Scenarios**:

1. **Given** a feed set up by someone else, **When** any folder member opens the Feeds tab, **Then** they see its name, source host, schedule, last run (time, result, size), next run and creator, and can edit, pause, resume, run and delete it.
2. **Given** saved sign-in details, **When** Priya changes only the path or query of the address, **Then** the details are kept and the next run uses them.
3. **Given** saved sign-in details, **When** a member changes the scheme, host or port of the address, **Then** the form explains that the saved details can't be used there, and saving requires new details or "none". The old details are discarded on save.
4. **Given** saved sign-in details or a signing secret, **When** any member views or edits the feed, **Then** the values are never shown; only their presence is.
5. **Given** a person who is not a folder member, **When** they request, change or run a feed of that folder by any route, **Then** the request is refused in a way that does not reveal whether the feed exists.

---

### User Story 4 - Trigger a feed from a build (Priority: P2)

Nordwind's release engineer creates a **When triggered** feed, copies its trigger URL and adds one curl line to the pipeline. Each build passes its own artefact address.

**Why this priority**: It is the lead design partner's main ask, but it depends on feeds already working.

**Independent Test**: Create a triggered feed, call its trigger URL with one curl line from a machine without an account, and confirm the feed's file is updated.

**Acceptance Scenarios**:

1. **Given** a triggered feed, **When** a build posts to its trigger URL without a body, **Then** the call is accepted and the saved address is fetched.
2. **Given** a call with a JSON body containing `url`, sent with curl's default content type, **When** it is accepted, **Then** that address is used for this run only and the saved address is unchanged.
3. **Given** saved sign-in details, **When** a trigger names an address on a different origin, **Then** the fetch is made without the sign-in details.
4. **Given** a trigger names an internal host that is not on the internal hosts list, **When** the run happens, **Then** it fails without contacting that host.
5. **Given** someone knows a feed's number but not its trigger URL, **When** they call guessed addresses, **Then** they get the same "not found" answer whether or not the feed exists, and nothing runs.
6. **Given** a feed with a signing secret, **When** a call has a missing, wrong, expired or reused signature, **Then** it is rejected and nothing runs.
7. **Given** a trigger URL has leaked, **When** a folder member replaces it, **Then** the old URL stops working immediately.

---

### User Story 5 - Feeds stop when their person goes (Priority: P2)

Jakob leaves the project and his share is removed. His feed pauses and the remaining members are told. Priya presses **Resume** and becomes its creator.

**Why this priority**: Without it, files keep arriving on behalf of somebody who no longer has access.

**Independent Test**: Remove a creator's access in each supported way and confirm that no further file is written, that members are notified, and that a member can take the feed over.

**Acceptance Scenarios**:

1. **Given** Jakob's feed, **When** his share is removed or expires, its Upload permission is taken away, or he leaves the group the folder is shared with, **Then** the feed pauses and folder members are told "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** Jakob's account is disabled or deleted, **When** that happens, **Then** his feeds in other people's folders pause with the same notification. They are not handed to anyone automatically.
3. **Given** a run is under way when Jakob loses access, **When** the download finishes, **Then** nothing is written to the folder.
4. **Given** a feed paused because its creator lost access, **When** Priya resumes it, **Then** she becomes the creator and later runs count against her budget.
5. **Given** Jakob regains access, **When** nobody has resumed the feed, **Then** it stays paused.

---

### User Story 6 - Admins control reach and volume (Priority: P2)

Halvorsen's IT lead lists `*.halvorsen-site.internal` once, and project teams can then set up their own subcontractor feeds. Marlow's admin caps what one person can pull in a day.

**Why this priority**: Internal sources and spending limits decide whether organisations can leave the feature on.

**Independent Test**: Change each admin setting and confirm that the next add, feed or run follows it.

**Acceptance Scenarios**:

1. **Given** a matching entry on the internal hosts list, **When** a member adds a link to that host, **Then** it is fetched, while other internal addresses remain unreachable.
2. **Given** a working internal feed, **When** the admin removes the host from the list, **Then** the feed's next run fails without contacting the host.
3. **Given** a source redirects, **When** a redirect leads to an address the rules don't allow, **Then** the run fails without contacting that address.
4. **Given** a listed host name resolves to the Nextcloud server itself or a link-local address, **When** a fetch is attempted, **Then** it is refused.
5. **Given** a 10 GB daily budget and several runs for one person at the same time, **When** together they would exceed it, **Then** the total transferred stays within 10 GB, the remaining runs are skipped, and the person is notified.
6. **Given** the admin turns the feature off, **When** a schedule comes due, a trigger is called or a queued run is picked up, **Then** nothing is fetched. Feeds are kept and work again when it is turned back on.

---

### User Story 7 - See afterwards what happened (Priority: P3)

Folder members can see in Activity who changed a feed and which feed updated a file. Admins can trace each run in the audit log.

**Why this priority**: It is needed for trust and compliance, but it reports on the other stories.

**Independent Test**: Create, edit, run, trigger, pause and delete a feed, then check Activity and the audit log for each step.

**Acceptance Scenarios**:

1. **Given** a feed updates a file, **When** a member opens the folder's Activity, **Then** the entry names the feed and its creator, not the folder owner, as the origin of the change.
2. **Given** a member replaces sign-in details, **When** the admin reads the audit log, **Then** it says "sign-in changed" with the member's name and no value.
3. **Given** a triggered run, **When** the admin reads the audit log, **Then** it shows the feed, source address, bytes, result and calling IP address, without secrets.

### Edge Cases

**Source**

- The download is cut short, or the source answers with an error: the run fails and the current file is kept.
- The source trickles data or stalls: the run fails under FR-013 rather than occupying a worker indefinitely.
- The content is compressed in transit: the size limit applies to the unpacked content as well.
- The host name resolves to several addresses, or to a different one than at setup: every address used must be allowed at the time of the fetch.
- The address contains `user:password@`: it is refused with a hint to use *Sign in to this site*.
- No usable file name can be found: `download` is suggested.

**Folder and file**

- The feed's file is renamed by a member: the feed follows the rename.
- The feed's file is moved out of the folder: the feed pauses and members are notified. It never writes outside its folder. Resuming creates a new file.
- The feed's file is locked: the write is retried for up to 15 minutes, then the run fails.
- A member edited the feed's file by hand: the next changed content replaces it and the edit is kept as a version.
- The owner's quota is full: the run fails with that reason and the current file is kept.
- The folder moves to another owner, or to a Team folder or external storage: see FR-041.
- The folder or a parent is deleted: its feeds are deleted and are not restored with the folder.

**Timing**

- A feed is triggered while already running: runs of one feed happen one at a time, in the order requested.
- Runs were missed because background processing or the feature was off: one catch-up run happens, not one per missed slot.
- Daylight saving changes: daily and weekly feeds keep their local clock time.
- A feed is paused or deleted during a run: the result is discarded.

## Requirements *(mandatory)*

### Functional Requirements

**Access**

- **FR-001**: The system MUST offer Add from link in every folder where the logged-in user has Upload permission, except end-to-end encrypted folders.
- **FR-002**: Every folder member MUST be able to see, create, edit, pause, resume, run and delete every feed of the folder.
- **FR-003**: The system MUST check current folder membership on the server before every feed or link action, including listing. The check MUST use the folder the feed belongs to, not one named by the caller.
- **FR-004**: Public link visitors MUST NOT be able to add links or see, create or manage feeds, whatever the link's permissions.
- **FR-005**: The system MUST refuse feeds in Team folders, on external storage and in folders received from other servers, and hide the option there.

**Fetching**

- **FR-006**: The system MUST accept only `http` and `https` addresses, and MUST refuse addresses with embedded credentials.
- **FR-007**: Before contacting any address, the system MUST confirm that it is allowed: either it is public, or its host name is on the current internal hosts list. All others MUST be refused with "This address can't be reached from Nextcloud".
- **FR-008**: The check in FR-007 MUST apply to file name lookups, one-off links, scheduled, manual and triggered runs, addresses supplied by a trigger, and every redirect. It MUST be made against the network address actually contacted at that moment. A result from an earlier check MUST NOT be relied on.
- **FR-009**: Loopback, link-local (including cloud metadata) and unspecified addresses MUST be refused even when the host name is on the list.
- **FR-010**: The system MUST follow up to 5 redirects. A fetch that starts at a public address MUST NOT be redirected to an internal one. A fetch that starts at a listed internal host may be redirected to another listed host or a public address.
- **FR-011**: The system MUST refuse a file before download when its announced size exceeds the maximum file size, and MUST stop any download as soon as the received or unpacked content exceeds it.
- **FR-012**: Downloads MUST run in the background. A file MUST appear or change only after a complete, successful download, and temporary data MUST be removed whatever the outcome.
- **FR-013**: A fetch MUST fail if no connection is made within 30 seconds or if less than 1 MB arrives in any 10-minute period before completion. There is no limit on total duration.
- **FR-014**: The system MUST verify the certificates of `https` sources and respect the instance's proxy settings.
- **FR-015**: Failure messages MUST be useful (for example "sign-in refused", "not found", "too large") but MUST NOT include response content or internal network details.

**Sign-in details**

- **FR-016**: The system MUST support no sign-in, username and password, and token.
- **FR-017**: Sign-in details and signing secrets MUST be stored encrypted. They MUST NOT be returned by any interface, or appear in logs, Activity, notifications or error messages.
- **FR-018**: Sign-in details MUST be sent only to the origin they were saved for. They MUST NOT be sent to another origin through a redirect, a trigger-supplied address or an edited feed.
- **FR-019**: Editing a feed MUST keep its sign-in details when the origin is unchanged and no new details are entered. When the origin changes, the system MUST require new details or "none", and discard the old ones.
- **FR-020**: The dialog MUST warn when sign-in details would be sent over unencrypted `http`.
- **FR-021**: One-off link sign-in details MUST be deleted when the download ends, whether or not it succeeded. A feed's MUST be deleted with the feed.

**File names and writing**

- **FR-022**: The file name MUST come from the name the source gives, else the last part of the address path, and the user can override it.
- **FR-023**: Names from any origin (source, user or trigger) MUST meet the instance's file name rules and MUST NOT be able to place a file outside the folder.
- **FR-024**: Add from link MUST keep both files on a name conflict, saving the new one as `name (2).ext`.
- **FR-025**: A feed MUST write only to the file it created, inside its own folder. It MUST NOT overwrite any other file. A conflict at creation or editing asks for another name; a conflict during a run fails that run.
- **FR-026**: When content differs from the last successful run, the system MUST replace the feed's file in place, keeping its identity, and keep the previous content as a version. Unchanged content MUST leave the file's content untouched.
- **FR-027**: Files MUST land in the folder owner's storage and count against the owner's quota. File locking, access control rules, versions and trash bin MUST apply as for any other file.

**Schedules and runs**

- **FR-028**: Schedules MUST be hourly, daily at a time, weekly on a day and time, or when triggered. Times use the time zone of the person who sets the schedule.
- **FR-029**: When the admin raises the minimum interval, existing scheduled feeds MUST run no more often than it allows. It does not apply to manual and triggered runs.
- **FR-030**: Creating a feed and pressing **Run now** MUST queue a run immediately. Paused feeds MUST NOT run.
- **FR-031**: Different feeds MUST be able to run at the same time, but one feed MUST NOT run twice at once. One person's feeds and links MUST NOT use more than 3 simultaneous downloads.
- **FR-032**: A feed MUST pause after 5 consecutive failed runs. A successful or unchanged run, or resuming, resets the count. Runs skipped for budget reasons do not count.

**Triggers**

- **FR-033**: Each triggered feed MUST have a trigger URL containing a secret that cannot be guessed or derived from the feed's number. Possession of the URL is sufficient to start a run unless a signing secret is set.
- **FR-034**: Folder members MUST be able to see, copy and replace the trigger URL. Replacing it, or changing to another schedule, MUST invalidate the old URL immediately. The secret MUST NOT appear in Activity, the audit log or application logs.
- **FR-035**: A trigger MUST be a `POST`. Its optional JSON body may contain `url` and `name`, which apply to that run only, and it MUST be read as JSON whatever content type is declared.
- **FR-036**: A trigger-supplied `name` MUST rename the feed's file with that run, keeping the same file. The next run without a `name` restores the feed's own file name.
- **FR-037**: When a signing secret is set, a trigger MUST carry an `X-Nextcloud-Signature` (HMAC-SHA256) covering the raw body and the time of the request. Requests more than 5 minutes old and repeated requests MUST be rejected.
- **FR-038**: Triggers MUST be answered as follows: accepted (202, `{"run":"queued"}`); malformed body (400); bad signature (401); unknown URL, paused feed, non-triggered feed or feature turned off (404, indistinguishable from each other); too many calls (429).
- **FR-039**: Triggers MUST be limited to 30 per minute per feed, regardless of how many addresses they come from, and to 10 waiting runs per feed. Repeated calls to unknown trigger URLs from one address MUST be slowed down.

**Lifecycle**

- **FR-040**: A feed MUST run only while its creator is an enabled account with Upload permission on the folder. This MUST be checked when any run starts, however it was started, and again immediately before writing. One-off links follow the same rule for the person who added them.
- **FR-041**: Feeds MUST follow their folder when it is moved, renamed or transferred, using its current owner. If it moves somewhere feeds are not supported, the feed MUST pause.
- **FR-042**: When a creator loses access for any reason, including share removal, expiry or permission change, group changes, or the account being disabled or deleted, the feed MUST pause and all remaining folder members MUST be notified.
- **FR-043**: Resuming a feed whose creator no longer has access MUST make the resuming member its creator, and MUST offer to replace the trigger URL. Saved sign-in details stay usable for their origin. Resuming any other feed leaves its creator unchanged.
- **FR-044**: Deleting the feed's file, or the folder containing it, MUST delete the feed. Deleting a feed MUST leave its file in place.
- **FR-045**: Deleting an account MUST delete the feeds in folders it owned, its pending links and its transfer records.

**Admin controls**

- **FR-046**: Administrators, and nobody else, MUST be able to set: Allow add from link (default on; master switch for both features), Allow feeds (on), Internal hosts (empty), Maximum file size (2 GB; 1 MB–50 GB), Daily transfer budget per person (10 GB; 0 = unlimited) and Minimum feed interval (1 hour; 1 hour–1 week).
- **FR-047**: Changed settings MUST apply to the next action or run, including runs already queued.
- **FR-048**: An internal hosts entry MUST match either exactly one host name or, as `*.suffix`, names below that suffix only. Entries that would match every host MUST be rejected.
- **FR-049**: The internal hosts list alone MUST decide which internal addresses this feature can reach. It MUST NOT affect other outbound requests.
- **FR-050**: The bytes transferred for a person in a day MUST NOT exceed the daily budget, including with simultaneous runs and unannounced sizes. Bytes from failed, stopped and unchanged downloads MUST count.
- **FR-051**: A run that does not fit in the remaining budget MUST be skipped, or stopped if this only becomes clear during download. Feed runs count against the creator, whoever started them; one-off links against the person who added them.

**Visibility**

- **FR-052**: The folder's **Feeds** tab MUST list each feed's name, source host, schedule, last run (time, result, size), next run, creator, paused state and reason, and for triggered feeds the trigger URL with a copy button.
- **FR-053**: The system MUST notify: the person who added a link, on success or failure; the creator, on the first failure in a row and once a day when the budget is reached; the creator and folder owner, when repeated failures pause a feed; and all remaining members, when a feed pauses under FR-042 or because its file or folder moved.
- **FR-054**: Activity MUST show folder members when a link is added, when a feed is created, edited, paused, resumed or deleted and by whom, and when a feed updates its file, naming the feed and its creator.
- **FR-055**: The audit log MUST record every feed change (with changed field names), trigger URL replacements, setting changes, and every run with feed, source address, bytes, result and how it was started (schedule, user, or trigger with client IP).
- **FR-056**: Source addresses in the audit log MUST have their query values removed, because they often carry access keys. Activity and notifications MUST show only the source host.
- **FR-057**: On instances that opted in to telemetry, the system MUST report links added, feeds by schedule type, runs per day, median run size, share of unchanged runs and the re-upload rate for large files, without addresses, file names or user names.

### Key Entities

- **Feed**: keeps one file in one folder current. Has a display name, folder, creator, source address, file name, the file it created, schedule and time zone, paused state and reason, consecutive failures, and last run details. May have sign-in details bound to one origin, a trigger URL and a signing secret.
- **One-off link**: a single pending download into a folder for the person who added it. Removed when the download ends and never listed as a feed.
- **Run**: one attempt to fetch a source for a feed or link. Has a start reason, an optional address and name for this run only, a result (updated, unchanged, failed, skipped) and bytes transferred.
- **Daily transfer record**: bytes transferred per person per day, including amounts reserved by runs in progress. Kept for 7 days.
- **Internal hosts list**: the admin's entries for internal hosts that fetches may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can add a file from a pasted link in under 30 seconds of their own time, without saving it to their device.
- **SC-002**: A folder member who did not set up a feed can correct its path and start a successful run in under 2 minutes, without contacting its creator.
- **SC-003**: A build pipeline can be connected with a single command line and no additional software.
- **SC-004**: At least 95% of scheduled runs start within 10 minutes of their due time on an instance whose background processing has free capacity, including while another person's 2 GB download is in progress.
- **SC-005**: Links and bookmarks to a feed's file keep working across 100% of updates, and each update leaves the previous content retrievable, subject to the instance's version retention rules.
- **SC-006**: On opted-in instances, re-uploads of large files with the same name and folder within 48 hours fall from about 11% to under 4%.
- **SC-007**: Support requests for a "download from URL" replacement fall from about 25 per quarter to under 10 within two quarters of release.
- **SC-008**: In testing across every way a creator can lose access, no file is written after access is lost, and remaining members are notified within 15 minutes.
- **SC-009**: In security testing, no saved sign-in detail reaches an origin other than its own, no disallowed internal address is contacted, and no feed runs for a caller holding only its number.
- **SC-010**: In testing with simultaneous runs and unannounced sizes, no person's daily total exceeds the budget.
- **SC-011**: Every feed change and run in an acceptance test can be traced in the audit log to a person, schedule or calling address, with no secrets visible.

## Assumptions

### Decisions that change or settle the PRD

Nobody was available to answer questions, so these were decided here and should be confirmed by the PRD's owners. Where they conflict with PRD §8–§10, this specification takes precedence during planning.

1. **The trigger URL carries a secret** (PRD §6.4, §9, §10). The PRD's URL contains only a sequential feed number, so anyone could guess it and put chosen content into a folder. A secret in the URL keeps the single curl line Nordwind asked for. The copied URL therefore looks different from the PRD example.
2. **Saved sign-in details stay with their origin** (PRD §6.3, FR-10, §10). As written, any member could point a feed, or any caller a trigger, at their own server and receive the password. Priya's case, a new path on the same instrument, still works without the password. A move to a new host needs the details entered again.
3. **Addresses are checked at every fetch and redirect** (PRD §8). The PRD stores the setup result and reuses it. Host names can later resolve elsewhere, admins can change the list, and triggers can supply unchecked addresses. Storage hosts that internal sources redirect to must therefore be on the list too; `*.halvorsen-site.internal` already covers the PRD's example.
4. **Deleted accounts pause their feeds** (PRD §8 conflicts with G6). The PRD's design hands them to the folder owner, while goal G6 says the feed stops and members are told. G6 was followed, so nobody becomes responsible for a feed without choosing to.
5. **Access is checked at every run** (PRD §5, FR-14). The PRD checks only actions from the Files app and changes to shares. That misses group changes, expiry and parent folders, and files are written with the owner's access, so nothing else would stop them.
6. **Size and budget limits hold during the download** (PRD FR-4, §8). Announced sizes can be missing or wrong, and simultaneous runs could each pass a check made only beforehand.
7. **Feeds never take over existing files** (PRD FR-7, FR-8, FR-12). Upload permission does not include changing other people's files. To replace an existing file with a feed, a member renames or removes it first.
8. **A trigger's `name` renames the feed's one file** rather than creating another, in line with the non-goal "one feed keeps one file current". Dated separate files remain an open question.
9. **Signatures include the time of the request** (PRD §10). A signature over the body alone could be replayed to restore an old artefact. The exact format is settled in planning and must be documented for integrators.
10. **Stalled downloads end** (PRD §10 sets no overall timeout). Slow but progressing downloads can still take as long as they need.

### Other assumptions

- The limits in FR-013, FR-031, FR-039 and FR-037 (stall threshold, 3 simultaneous downloads, 10 waiting runs, 5 minutes) and the target in SC-007 are reasonable starting values, not figures from the PRD.
- A trigger may name any allowed address, not only one on the saved origin, because artefacts can live on a different host from the build server.
- Upload permission alone makes someone a folder member, as the PRD states, even where they cannot edit other files. Members therefore see source addresses, including any keys in them.
- Someone who has left the folder may still know its trigger URL. Members are expected to replace it when that matters; it is not replaced automatically, as that would break working pipelines.
- Private IP addresses entered directly are refused, because the internal hosts list contains names only. An entry covers all ports of a host.
- Budget days follow the server's time zone.
- One-off links also work in Team folders and on external storage, since the PRD excludes only feeds there.
- Turning the feature off never deletes feeds.
- Out of scope: the PRD's non-goals (§4), unpacking archives, keeping the last *n* files separately, a feed badge in the file list, and showing subfolder feeds on parent folders (§14).

### Dependencies

- Working background processing. Delays there delay every run.
- The versions feature. If it is disabled, updates still happen but earlier content is not kept.
- The existing sharing, Activity, notifications, audit log and file access control features.
- Existing safeguards for outbound requests. In this codebase, permitting local addresses for a request currently also switches off its redirect and name-resolution checks, and the standard rate limit counts per caller rather than per feed. Planning must cover both gaps to meet FR-008 to FR-010 and FR-039.
