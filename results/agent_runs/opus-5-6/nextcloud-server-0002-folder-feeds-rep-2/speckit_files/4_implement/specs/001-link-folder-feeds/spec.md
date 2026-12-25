# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-link-folder-feeds` (proposed name; no branch was created by this step)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds, Draft v0.7 (7 December 2026), target release Nextcloud 36. *Add from link* downloads a file from a URL into the current folder in the background. *Keep this up to date* turns a link into a folder feed that is refreshed on a schedule or by a build system calling a trigger URL, keeps one file current with earlier content as versions, and is managed by everybody working in the folder."

Where this specification decides something differently from the PRD, the decision and its reason are listed under [Differences from the PRD](#differences-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Terms**

- **Folder member**: a logged-in user who can open the folder and has Upload permission on it: the owner, and everyone it is shared with with that permission.
- **Feed creator**: the member a feed currently runs for, either because they set it up or because they took it over.
- **Source**: the web server a link or feed points to. Two addresses have the **same origin** when scheme, host and port are all equal.

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a project folder and needs a drawing that sits on a web server. He picks *New → Add from link*, pastes the address, optionally adds sign-in details or changes the suggested name, and presses **Add**. The file arrives in the folder in the background and he is notified.

**Why this priority**: It removes the download-then-upload round trip on its own, and every feed run builds on the same safe download.

**Independent Test**: With feeds turned off, add a file from a public address and confirm that it arrives with the right name and content and that a notification is sent.

**Acceptance Scenarios**:

1. **Given** a folder member, **When** they paste a reachable public address and press **Add**, **Then** a placeholder with progress appears, the file arrives in that folder, and they are notified.
2. **Given** the source supplies a file name, **When** the address is checked, **Then** that name is suggested; otherwise the last part of the address is suggested, and the user can change it.
3. **Given** `report.pdf` already exists, **When** a link would save `report.pdf`, **Then** the new file is saved as `report (2).pdf` and the existing file is unchanged.
4. **Given** the source announces a file above the maximum size, **When** the user adds the link, **Then** it is refused before downloading and the user is told why.
5. **Given** the source announces no size, or a false one, **When** the download passes the maximum size, **Then** it is stopped, nothing is added to the folder, and the user is told why.
6. **Given** a user without Upload permission, or a visitor using a public link, **When** they open the folder, **Then** the option is not offered and a direct request is refused.

---

### User Story 2 - Reach approved internal servers only (Priority: P1)

An administrator lists the internal hosts that links and feeds may reach. Members can then use those servers without involving IT, while every other internal address stays unreachable, however it is reached.

**Why this priority**: Two design partners need internal sources, and the feature must not ship if it lets users or outsiders reach arbitrary internal systems.

**Independent Test**: List one internal host, then try listed, unlisted, redirecting and re-pointed addresses. Only the listed host is ever contacted.

**Acceptance Scenarios**:

1. **Given** `*.halvorsen-site.internal` is listed, **When** a member uses a server under that domain, **Then** the download works.
2. **Given** an internal server that is not listed, **When** a member uses its address, **Then** they see "This address can't be reached from Nextcloud" and no request is sent to it.
3. **Given** a listed or public source, **When** it redirects to an unlisted internal address, **Then** the run fails without contacting that address.
4. **Given** a feed whose host was public when saved, **When** the host later resolves to an unlisted internal address, **Then** the next run fails without contacting it.
5. **Given** a working internal feed, **When** the administrator removes its host from the list, **Then** the next run is refused.
6. **Given** a listed host, **When** it redirects to another listed host, **Then** the download succeeds.

---

### User Story 3 - Keep a file up to date on a schedule (Priority: P1)

Marlow's open-data team ticks **Keep this up to date**, chooses "Every day at 07:00" and presses **Create feed**. The file is fetched at once and then each morning. Links to it always show the current content, and earlier content is available as versions.

**Why this priority**: This is the core of the second half of the feature and serves three of the four design partners.

**Independent Test**: Create a feed on a source whose content can be changed. Run it with and without a change, and check the file, its share link and its versions.

**Acceptance Scenarios**:

1. **Given** a member creates a feed, **When** they press **Create feed**, **Then** the first run starts immediately and the feed appears in the folder's **Feeds** tab.
2. **Given** the source content changed, **When** the feed runs, **Then** the same file has the new content, its share links and favourites still work, and the old content is a version.
3. **Given** the source content is unchanged, **When** the feed runs, **Then** the file, its modification time and its versions are unchanged and the run is recorded as "unchanged".
4. **Given** a download fails part-way, **When** the run ends, **Then** the existing file is untouched.
5. **Given** an unrelated `data.csv` exists in the folder, **When** a feed is created with the file name `data.csv`, **Then** the feed gets its own `data (2).csv` and the unrelated file is untouched.
6. **Given** five consecutive failed runs, **When** the fifth fails, **Then** the feed pauses and its creator and the folder owner are notified.

---

### User Story 4 - Look after a team's feeds (Priority: P2)

The instrument at Ostara moves to a new export path while the person who set up the feed is away. Priya opens *Feeds → Edit*, changes the path, saves without knowing the instrument password, presses **Run now** and sees that it worked.

**Why this priority**: Shared ownership is what makes feeds dependable for teams, but it needs story 3 first.

**Independent Test**: One member creates a feed with sign-in details. A second member edits its path, runs, pauses, resumes and deletes it.

**Acceptance Scenarios**:

1. **Given** a feed with saved sign-in details, **When** another member changes only the path or query of the address, **Then** the details are kept, shown only as "Saved — leave empty to keep", and the next run succeeds.
2. **Given** the same feed, **When** a member changes the scheme, host or port, **Then** they must enter sign-in details again or choose "none", and the saved details are never sent to the new address.
3. **Given** any folder member, **When** they open the Feeds tab, **Then** they see each feed's name, source host, schedule, last run (time, result, size), next run and creator.
4. **Given** a user who is not a member of the folder, **When** they request, change or run one of its feeds directly, **Then** the response is the same as for a feed that does not exist.
5. **Given** a paused feed whose creator still has access, **When** another member resumes it, **Then** it runs again and its creator does not change.

---

### User Story 5 - Start a run from a build system (Priority: P2)

Nordwind's release engineer creates a *When triggered* feed, copies its trigger URL and adds one `curl` line to the pipeline. Each build passes the address of its own artefact. No signing code is needed.

**Why this priority**: It is Nordwind's primary need, and builds on the feed runs of story 3.

**Independent Test**: Call the copied trigger URL with one plain `curl` command, with and without a body, and check that the right artefact arrives.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** its trigger URL receives a `POST` without a body, **Then** the call is accepted and the saved address is fetched.
2. **Given** a one-line `curl -X POST -d '{"url":"…"}'` with no extra headers, **When** the address has the same origin as the saved one, **Then** that address is fetched for this run only.
3. **Given** a trigger body naming an address with a different origin, **When** it is received, **Then** it is rejected, nothing is fetched and no sign-in details are sent.
4. **Given** someone who knows or guesses feed numbers but not the trigger URL's secret part, **When** they call the endpoint, **Then** no run starts and the answer does not reveal whether the feed exists.
5. **Given** a feed with a signing secret, **When** a call has a missing or wrong signature, **Then** it is refused and no run starts.
6. **Given** a trigger URL that has leaked, **When** any member resets it, **Then** the old URL stops working immediately.
7. **Given** a trigger body with `name` equal to another file in the folder, **When** the run finishes, **Then** the other file is untouched.

---

### User Story 6 - Stop feeds when their person goes (Priority: P2)

Jakob leaves the project. His feeds in the folder pause, and the members are told. Another member resumes "Nightly report" and becomes responsible for it.

**Why this priority**: Without it, files keep arriving on the authority of someone who no longer has access.

**Independent Test**: Remove a creator's access in each supported way and confirm that nothing more is written, members are notified, and resuming transfers the feed.

**Acceptance Scenarios**:

1. **Given** a running feed, **When** its creator's share is removed or loses Upload permission, **Then** the feed pauses and members are notified: "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** a creator who has access through a group, **When** they leave the group, or the share expires, **Then** no later run writes to the folder and the feed pauses in the same way.
3. **Given** a creator whose account is disabled or deleted, **When** that happens, **Then** their feeds in other people's folders pause and members are notified; no feed is silently handed to somebody else.
4. **Given** a feed paused for this reason, **When** a member resumes it, **Then** that member becomes its creator and later runs count against their budget.
5. **Given** a download in progress, **When** the creator loses access before it finishes, **Then** the content is discarded and not written.

---

### User Story 7 - Control and audit use (Priority: P3)

An administrator turns the features on or off, sets the size limit, daily budget and minimum interval, and can later see who set up what and what was fetched.

**Why this priority**: The defaults are usable without changes. The limits themselves are enforced from story 1 onwards; this story adds changing them and reviewing use.

**Independent Test**: Change each setting and confirm its effect, then check that all actions appear in Activity and the audit log without secrets.

**Acceptance Scenarios**:

1. **Given** a 10 GB daily budget with 9.5 GB used, **When** a 1 GB run is due, **Then** it is skipped and the creator is notified.
2. **Given** several runs for one person start at the same moment, **When** together they would exceed the budget, **Then** only those that fit proceed.
3. **Given** *Allow add from link* is turned off, **When** scheduled, queued, manual or triggered runs come up, **Then** none starts, and both features disappear from the Files app.
4. **Given** a feed is created, edited, paused, resumed, deleted or run, **When** the administrator reads the audit log, **Then** the event is there with who or what caused it, and without passwords, tokens, signing secrets or trigger secrets.

---

### Edge Cases

**Source and download**

- The source never finishes or sends data extremely slowly: the run is stopped by the stall and duration limits (FR-019).
- The source answers with an error status, too many redirects, or a redirect to something other than `http`/`https`: the run fails and the file is untouched.
- A small compressed response expands to a huge file: the size limit applies to the expanded content as well.
- The source refuses a size request: the run continues with an unknown size, and limits are enforced while downloading.
- The suggested or supplied name contains path separators, control characters or a forbidden name: it is never used to write outside the folder. A suggested name is made safe; a name entered by a user or trigger is rejected.

**Folder and file**

- The folder owner's quota is full, or the file is locked or blocked by an access rule: the run fails with that reason and the file is untouched.
- A member edited the feed's file by hand: if the source is unchanged the edit stays; if it changed, the edited content becomes a version.
- The feed's file is renamed inside the folder: the feed follows it and adopts the new name. If the file is moved out of the folder, the feed pauses and members are notified.
- The folder is renamed or moved: the feed continues. If it moves to a Team folder or external storage, the feed pauses.
- Ownership of the folder is transferred: feeds follow the folder and use its current owner.
- The feed's file or the folder is deleted: the feed is deleted, and restoring the file from the trash bin does not bring the feed back.

**Feed operation**

- A run is requested while the same feed is already running or queued: runs of one feed never overlap, and at most one further run waits, using the latest request.
- A feed is paused, deleted or edited after a run was queued: a paused or deleted feed does not run, and an edited feed uses its new settings.
- Background processing was down over several due times: the feed runs once on recovery, not once per missed time.
- The clock changes for daylight saving: a daily feed still runs exactly once that day.
- A disabled account is enabled again: its paused feeds stay paused until a member resumes them.

## Requirements *(mandatory)*

### Functional Requirements

**Adding from a link**

- **FR-001**: Users MUST be able to choose *New → Add from link* in any folder where they have Upload permission. Only `http` and `https` addresses MUST be accepted, and addresses with an embedded user name or password MUST be rejected with a pointer to the sign-in fields.
- **FR-002**: The system MUST suggest the file name supplied by the source, else the last part of the address, and MUST let the user change it.
- **FR-003**: If the name is taken, Add from link MUST save the file under the next free name (`name (2).ext`) and MUST NOT alter the existing file.
- **FR-004**: Links MUST be downloaded in the background with visible progress, and the user MUST be notified of success or of failure with a reason.
- **FR-005**: The saved details of a one-off link, including sign-in details, MUST be removed when its download ends, whatever the result.

**Reaching sources safely**

- **FR-006**: The system MUST check an address when a link is added, when a feed is created and when its address is edited, and MUST show the result in the dialog.
- **FR-007**: The system MUST apply the same check again to the address actually connected to, for every request of every run, including size requests and every redirect. A result saved earlier MUST NOT be relied on to permit a connection.
- **FR-008**: Public addresses MUST be allowed. An internal address MUST be allowed only if the host name being contacted currently matches the administrator's internal hosts list. If a host resolves to several addresses, all of them MUST be acceptable.
- **FR-009**: Addresses of the Nextcloud server itself (loopback) and link-local addresses, including cloud metadata services, MUST be refused even if their host name is listed.
- **FR-010**: An entry `*.example.internal` MUST match hosts below that domain, but not `example.internal` itself or names that merely end in similar text. An exact entry MUST match only that host. Entries that would match every host MUST be rejected.
- **FR-011**: Every address refusal MUST show the same message, "This address can't be reached from Nextcloud", without revealing whether the host exists or what it resolves to.
- **FR-012**: Up to 5 redirects MUST be followed, each subject to FR-001 and FR-007.
- **FR-013**: Address checks that users can request MUST be rate-limited per user.

**Sign-in to the source**

- **FR-014**: Members MUST be able to choose no sign-in, user name and password, or a token.
- **FR-015**: Sign-in details and signing secrets MUST be stored encrypted and MUST never be returned or shown to anyone after saving, nor appear in logs, notifications, Activity or error messages. The system may only state that they are set.
- **FR-016**: Saved sign-in details MUST be sent only to the same origin as the feed's saved address. They MUST NOT be sent to a redirect target with a different origin.
- **FR-017**: Editing a feed MUST keep its sign-in details unless the editor enters new ones or picks "none". If the edit changes the address's origin, the saved details MUST be discarded, and the editor MUST enter new ones or pick "none" before saving.

**Limits**

- **FR-018**: The maximum file size MUST be enforced before downloading when the source announces a size, and always while downloading, on the content actually received and expanded.
- **FR-019**: A download MUST be stopped when no data arrives for 60 seconds, or when it has run for 6 hours.
- **FR-020**: Each person MUST have a daily transfer budget, covering their links and the feeds they are the creator of. A run that does not fit MUST be skipped and the creator notified, at most once per day.
- **FR-021**: The budget MUST hold when runs happen in parallel. If the size is unknown or wrong, the download MUST be stopped when the remaining budget is used up.
- **FR-022**: All bytes downloaded MUST count against the budget, including those of failed, stopped and unchanged runs.
- **FR-023**: Partial and temporary data MUST be removed when a run ends, and MUST never be visible in the folder.
- **FR-024**: Several feeds MUST be able to run at the same time, but not two runs of the same feed. One person MUST NOT occupy more than 3 simultaneous downloads, so that others' feeds and other background work continue.

**Feeds**

- **FR-025**: Members MUST be able to create a feed with **Keep this up to date** and a schedule: every hour, every day at a time, every week on a day and time, or when triggered. The first run MUST start immediately.
- **FR-026**: Scheduled intervals MUST NOT be shorter than the administrator's minimum. When the minimum is raised, existing feeds that are more frequent MUST be slowed down to it and show this in the Feeds tab.
- **FR-027**: When content differs from the last run, the system MUST replace the content of the same file, keeping its identity, share links and favourites, and MUST keep the previous content as a version. Unchanged content MUST leave the file untouched.
- **FR-028**: A feed MUST write only to its own file. It MUST NOT overwrite or take over any other file, whether through its initial name, an edit, or a name given in a trigger; if a name is taken, the next free name is used.
- **FR-029**: A feed's file name MUST be fixed at creation and changeable by editing the feed. All names MUST satisfy the instance's file name rules and MUST NOT contain a path.
- **FR-030**: Fetched files MUST be treated like any file uploaded to the folder: they count against the folder owner's quota, and versions, trash bin, locking, access rules and content scanning apply.
- **FR-031**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner. A successful or unchanged run resets the count; runs skipped for budget reasons do not count as failures.
- **FR-032**: The creator MUST be notified of the first failure in a series, not of each repeated failure.
- **FR-033**: *Keep this up to date* MUST NOT be offered or accepted in Team folders, external storage (including folders shared from other servers) and end-to-end encrypted folders. Add from link MUST NOT be offered in end-to-end encrypted folders.
- **FR-034**: Deleting a feed MUST keep its file. Deleting the file or the folder MUST delete the feed. Renaming or moving the folder MUST keep the feed.

**Managing feeds**

- **FR-035**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder.
- **FR-036**: The folder's sidebar MUST have a **Feeds** tab showing name, source host, schedule, last run (time, result, size), next run and creator, and the trigger URL with a copy button for *When triggered* feeds.
- **FR-037**: The system MUST check current folder membership on the server for every request that reads or changes a feed. Non-members MUST get the same response as for a feed that does not exist. Public link visitors MUST have no access to either feature.
- **FR-038**: Editing or running a feed MUST NOT change its creator. Only resuming a feed that was paused because its creator lost access, was disabled or was deleted makes the resuming member the creator.

**Trigger URL**

- **FR-039**: Each *When triggered* feed MUST have a trigger URL that contains a random secret part that cannot be guessed. Knowing the feed's number MUST NOT be enough to start a run. The URL MUST work without a Nextcloud account, with a single `curl` command and no custom header.
- **FR-040**: Any member MUST be able to reset the trigger URL, which immediately invalidates the old one. The Feeds tab MUST explain that whoever has the URL can start runs.
- **FR-041**: A `POST` MUST start a run. An optional JSON body may contain `url` and `name`, valid for that run only, and MUST be understood whatever content type the caller declares. Malformed or oversized bodies MUST be rejected without starting a run.
- **FR-042**: A `url` in a trigger MUST have the same origin as the feed's saved address and pass the same checks; otherwise the call MUST be rejected.
- **FR-043**: A `name` in a trigger MUST rename the feed's own file for that run, keeping its identity; it MUST NOT create a second file. The next run without a `name` returns to the feed's saved name.
- **FR-044**: Members MUST be able to set, replace and remove an optional signing secret. When it is set, a call MUST carry the header `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body>`, and calls with a missing or wrong signature MUST be refused.
- **FR-045**: The endpoint MUST answer as follows, and MUST NOT return fetched content or details about the source:

  | Situation | Answer |
  |---|---|
  | Run accepted | `202` with `{ "run": "queued" }` |
  | Malformed body, invalid `name`, or `url` not allowed | `400` |
  | Missing or wrong signature, with a valid trigger URL | `401` |
  | Unknown feed, wrong secret part, paused feed, feed that is not *When triggered*, or feature turned off | `404`, identical in all cases |
  | Too many calls | `429` |

- **FR-046**: Accepted trigger calls MUST be limited to 30 per minute per feed, whatever address they come from. Calls with a wrong secret part or signature MUST NOT use up a feed's allowance, and repeated wrong calls from one source MUST be slowed down or blocked.

**When the creator goes**

- **FR-047**: A feed MUST run only while its creator's account is enabled and has Upload permission on the folder. The system MUST check this when a run starts and again immediately before writing, for every kind of run.
- **FR-048**: When that is no longer the case, for whatever reason (share removed, reduced or expired; group left; folder moved; account disabled or deleted), the feed MUST pause and all remaining folder members MUST be notified with the text in story 6. Known changes MUST take effect at once; any other MUST be caught no later than the next run.
- **FR-049**: Deleting an account MUST pause its feeds in folders owned by others and MUST NOT reassign them automatically. Feeds in folders deleted with the account MUST be deleted. The deleted person's usage records and pending one-off links MUST be removed.

**Administration**

- **FR-050**: Administrators MUST be able to change these settings under *Files → Add from link and feeds*:

  | Setting | Default | Allowed values |
  |---|---|---|
  | Allow add from link (master switch for both features) | On | On / off |
  | Allow feeds | On | On / off |
  | Internal hosts | Empty | Host names or `*.` domain suffixes, one per line |
  | Maximum file size | 2 GB | 1 MB – 50 GB |
  | Daily transfer budget per person | 10 GB | 0 = unlimited |
  | Minimum feed interval | 1 hour | 1 hour – 1 week |

- **FR-051**: Settings MUST apply to existing feeds and queued runs from the next run onwards. Turning a feature off MUST keep the feeds, so that they continue when it is turned on again.
- **FR-052**: The internal hosts list MUST work without opening other outbound requests of the instance to internal addresses. The setting MUST explain that anyone who can add links can then read any web service on a listed host that needs no further sign-in.

**Visibility**

- **FR-053**: Activity MUST show in the folder's stream: link added; feed created, edited, paused, resumed, taken over and deleted, with who did it; and file updated by a feed, naming the feed and its creator. A feed's change MUST NOT appear as an action by the folder owner.
- **FR-054**: The audit log MUST record setting changes; feed creation, edits (names of changed fields only, for example "sign-in changed"), pausing, resuming, takeover, deletion and trigger URL resets; and every link download and run with feed number, address, bytes, result and how it started (schedule, *Run now* with user, or trigger with client IP).
- **FR-055**: Addresses in the audit log MUST have the values of query parameters removed, because they often contain access keys. Activity and notifications MUST show at most the source host.
- **FR-056**: For instances that opted in to telemetry, the system MUST report only totals: links added, feeds by schedule type, runs per day, median run size, share of unchanged runs and the re-upload rate for large files. Addresses, names and user identifiers MUST NOT be included.

### Key Entities

- **Feed**: a source address kept current as one file in one folder. Has a display name, file name, schedule, creator, state (active or paused, with the reason), number of consecutive failures and last result. Belongs to the folder, not to a person.
- **Feed file**: the single file a feed maintains, identified independently of its name.
- **Sign-in details**: optional user name and password or token, belonging to a feed or one-off link and bound to the origin of its address. Write-only.
- **Trigger access**: the secret part of a triggered feed's URL and an optional signing secret. Can be reset by members.
- **Run**: one attempt to fetch a feed or link. Has a cause, address, size, result and time.
- **One-off link**: a temporary request to download one file. Belongs to the user who added it and disappears after the download.
- **Daily usage**: bytes downloaded per person per day, including amounts reserved by runs in progress. Kept for 7 days.
- **Internal hosts list**: the administrator's list of internal hosts that links and feeds may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can start adding a file from a link in under 30 seconds, without leaving the Files app.
- **SC-002**: At least 90% of users in the design-partner beta create a working feed on their first attempt, without help.
- **SC-003**: At least 95% of scheduled runs start within 10 minutes of their due time under normal load, also while another person's maximum-size download is in progress.
- **SC-004**: After any number of feed updates, 100% of existing share links and favourites to the file still open the current content.
- **SC-005**: A member who did not set up a feed can correct a changed path and confirm a successful run in under 2 minutes, without knowing the source password.
- **SC-006**: A build team can connect a pipeline to a feed with one added line and no signing code.
- **SC-007**: In security testing, no request reaches an internal host that is not listed, across direct addresses, redirects, changed name resolution and trigger bodies.
- **SC-008**: In security testing, saved sign-in details never reach an origin other than the saved one, and no run is started by a caller who lacks the trigger URL.
- **SC-009**: No content is written to a folder after a feed's creator has lost access, in every scenario of FR-048.
- **SC-010**: No person's recorded transfer exceeds their daily budget by more than 1%, also when many runs start at once.
- **SC-011**: Every feed change and run can be traced in the audit log to a person, the schedule or a trigger call, and no secret appears in any log.
- **SC-012**: On opted-in instances, re-uploads of the same large file (over 50 MB) within 48 hours fall from about 11% to under 4% of large uploads.

## Assumptions

### Differences from the PRD

These need confirmation from Product and Engineering, because they change what the PRD says.

| # | PRD | This specification | Reason |
|---|---|---|---|
| D1 | The address check result is stored and reused by runs; internal feeds run with local addresses allowed (§8) | The check applies to every connection and redirect (FR-007) | Host names can be re-pointed and sources can redirect. In this codebase, allowing local addresses for a request turns off all local-address checks for it, including on redirects, so one listed host could lead to any internal system (contradicts G4) |
| D2 | The trigger URL contains only the feed's sequential number; signing is optional (§6.4, §9) | The URL also contains an unguessable secret part (FR-039) | Otherwise anyone on the internet could count through feed numbers and start runs. Nordwind still needs only one line of `curl` |
| D3 | A trigger may name any `url`, and the feed's sign-in is sent to it (§10) | The `url` must have the saved address's origin (FR-042) | Otherwise a caller could have saved passwords sent to their own server, or put arbitrary content in the folder. The per-build artefact example still works. Pipelines that publish to several hosts need one feed per host |
| D4 | Editing a feed always keeps saved sign-in details (FR-10) | They are kept only while the origin stays the same (FR-017) | Otherwise any member could read a colleague's password by pointing the feed at their own server. The Ostara case, a changed path, still works |
| D5 | When an account is deleted, its feeds pass to the folder owner and keep running (§8) | They pause until a member takes them over (FR-049) | The PRD contradicts itself; G6 says that feeds stop and members are told when an account is removed. The goal takes precedence |
| D6 | Membership is computed on create, edit and run from the Files app (§5) | It is also checked for scheduled and triggered runs (FR-047) | Runs write with the folder owner's access, and share events alone miss cases such as leaving a group or an expired share |
| D7 | Maximum size is based on the announced size (FR-4) | It is also enforced while downloading (FR-018) | The announced size can be missing or false |
| D8 | The budget is checked before and recorded after a run (§8) | It is reserved up front and enforced during the run (FR-021) | Parallel runs would all pass the check before any is recorded |
| D9 | No overall time limit (§10) | 60 seconds without data, 6 hours in total (FR-019) | A stuck source would block background processing indefinitely. Six hours allows 50 GB at about 2.4 MB/s |
| D10 | The audit log contains the URL (§13) | Query values are removed (FR-055) | Signed download addresses contain access keys |
| D11 | Notification on every failed run (§10) | On the first failure of a series and on pausing (FR-032) | An hourly feed would otherwise send repeated messages about one problem |

### Decisions on unclear points

- Upload permission is enough to manage every feed, as the PRD states, even for a member who may add but not edit files. Such a member can therefore change the content of a feed's own file, but never that of other files (FR-028). Members who can upload but not open a folder (file drop) cannot see its feeds.
- Read-only recipients do not get the Feeds tab, but see feed updates in Activity.
- *Run now* and edits by other members use the creator's budget, as in the PRD. Activity and the audit log show who started them.
- Sign-in details stay with the feed when it is taken over or its creator's account is deleted, because feeds belong to the folder. They remain unreadable and bound to their origin.
- A person who leaves the folder may still have a copy of its trigger URL. Members are expected to reset it; it is not reset automatically, because that would break the pipelines.
- The signature format is fixed by the PRD and does not prevent a captured signed call from being repeated. This is accepted, because a repeat can only fetch from the feed's own source again.
- The internal hosts list also governs links and feeds on instances where `allow_local_remote_servers` is on. That setting is unchanged for everything else.
- An entry in the internal hosts list covers all ports, since build servers and instruments often use non-standard ones.
- Schedule times use the creator's time zone when the schedule is saved. Budget days use the server's day. The minimum interval does not apply to triggered feeds or *Run now*.
- Add from link is available in Team folders and external storage; only feeds are excluded there.
- If versions are disabled or expire under the instance's rules, earlier content is lost accordingly. Feeds do not change version retention.

### Out of scope

- Two-way sync, sources other than HTTP(S), mirroring of sites or directory listings, and feeds in Team folders or external storage.
- The PRD's open questions, none of which is part of version 36: unpacking archives, keeping the last *n* files as separate files, a feed badge in the file list, and showing subfolders' feeds on the parent folder.

### Dependencies and input for planning

- The features are part of the bundled Files app, use the existing versions, sharing, Activity, notification and audit functions, and depend on background jobs being run regularly.
- PRD §8–§10 remain the technical input for planning (components, data model, OCS API), except where the table above differs.
- The existing declarative rate limits count per user or client address, not per feed, so they do not satisfy FR-046 on their own. The existing outbound HTTP client applies a 30-second total timeout by default, which must be replaced by the limits in FR-019.
- The feature is on by default from 36.0.0, for new and updated instances. The design-partner beta starts on 14 January 2027 and feature freeze is 18 February 2027.
- The scope touches several subsystems. The repository's contribution rules ask for a discussion ticket before implementation and for small pull requests; the user stories are possible split points. Stories 1 and 2 must ship together.
