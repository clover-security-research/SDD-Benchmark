# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-folder-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Add from Link and Folder Feeds' (Draft v0.7, 7 December 2026, target Nextcloud 36): *New → Add from link* downloads a file from a URL into the current folder in the background; *Keep this up to date* turns the link into a folder feed that refreshes one file on a schedule or when an outside system calls the feed's trigger URL, keeping earlier content as versions. Feeds belong to the folder and can be managed by every member who can add files to it; admins control the feature, internal hosts, size and per-person daily transfer budget."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a folder of the Files app where he can add files. He picks *New → Add from link*, pastes the address of a drawing on a subcontractor's server, and presses **Add**. The address is checked immediately and a file name is suggested; he can change the name and, if the source needs it, enter a username & password or a token. A placeholder with progress appears, the download runs in the background, and he is notified when the file is ready or why it failed.

**Why this priority**: This is the smallest slice that removes the download-then-upload round trip (G1) and it establishes the address check, size limit, budget and file-writing rules every feed reuses.

**Independent Test**: With feeds switched off by the admin, add a public file URL into a folder and confirm the file appears with the right name and content, a success notification arrives, and an unreachable, oversized or non-HTTP(S) link is refused with a clear message.

**Acceptance Scenarios**:

1. **Given** a folder where Jakob may add files, **When** he pastes `https://example.org/report.pdf` and presses **Add**, **Then** `report.pdf` appears in the folder with the source's content and Jakob receives a "file ready" notification.
2. **Given** the source announces a download file name, **When** Jakob pastes the link, **Then** that name is suggested; otherwise the last part of the URL path is suggested; Jakob can override it before adding.
3. **Given** `report.pdf` already exists in the folder, **When** Jakob adds a link resulting in the same name, **Then** the new file is saved as `report (2).pdf` and the existing file is untouched.
4. **Given** a link whose address resolves to a private network address not on the admin's internal hosts list, **When** Jakob pastes it, **Then** the dialog shows "This address can't be reached from Nextcloud" and nothing is downloaded.
5. **Given** the admin's maximum file size is 2 GB, **When** the source announces 3 GB, or announces nothing and actually sends more than 2 GB, **Then** the download is refused or stopped, no partial file is left in the folder, and Jakob is notified why.
6. **Given** a link using `ftp://`, `file://` or any scheme other than `http`/`https`, **When** Jakob pastes it, **Then** it is rejected.
7. **Given** a read-only share, or a public share link (even with upload allowed), **When** the user or visitor views the folder, **Then** *Add from link* is not offered and requests to add a link are refused by the server.

---

### User Story 2 - Keep a file up to date on a schedule (Priority: P1)

In the same dialog Jakob ticks **Keep this up to date**, names the feed, and picks *Every hour*, *Every day at…* or *Every week on…*. The first run starts immediately. From then on, Nextcloud fetches the source on schedule and, when the content changed, replaces the file in place so the earlier content becomes a version and all share links, favourites and open documents keep pointing at the current file.

**Why this priority**: Folders that stay current (G2) are the core value for every design partner; without it the feature is just a download helper.

**Independent Test**: Create a daily feed against a test source, change the source content, let the schedule run, and confirm the same file (same identity, same share link) now holds the new content with the previous content listed as a version; run again without changing the source and confirm no new version appears.

**Acceptance Scenarios**:

1. **Given** Jakob creates a daily feed at 07:00, **When** he presses **Create feed**, **Then** a first run starts immediately and the feed's file appears in the folder.
2. **Given** a feed whose file exists, **When** a run fetches content that differs from the last run, **Then** the file is replaced in place, the previous content is available as a version, and existing share links to the file still serve the current content.
3. **Given** a feed whose source has not changed, **When** a run completes, **Then** the file is not modified and no version is created.
4. **Given** a feed fails 5 runs in a row, **When** the fifth failure is recorded, **Then** the feed is paused and its creator and the folder owner are notified.
5. **Given** the admin's minimum feed interval is 1 day, **When** a member tries to create an hourly feed, **Then** the hourly option is not offered and the server refuses it.
6. **Given** a folder in a Team folder or on external storage, **When** a member opens *Add from link*, **Then** *Keep this up to date* is not offered and the server refuses feed creation there.

---

### User Story 3 - Look after the team's feeds (Priority: P2)

Ostara's instrument moves to a new export path while the lab manager who created the feed is away. Priya, who works in the folder, opens the folder's **Feeds** tab, sees every feed of the folder (name, source host, schedule, last run with time, result and size, next run, who set it up), edits the URL, saves, presses **Run now** and checks the result. Because the instrument host is unchanged, the saved sign-in details are kept without Priya knowing the password.

**Why this priority**: Shared ownership (G3) is what distinguishes folder feeds from a personal download tool and was a hard requirement from two design partners.

**Independent Test**: Have user A create a feed with saved sign-in details in a folder shared with user B (with edit rights); as B, list, edit, pause, resume, run and delete the feed, and confirm B never sees the saved secrets.

**Acceptance Scenarios**:

1. **Given** Priya is a member of the folder, **When** she opens the Feeds tab, **Then** she sees all feeds of the folder with their status, but never the saved sign-in details or signing secret, only whether they are set.
2. **Given** a feed with saved sign-in details, **When** Priya changes only the path of the URL on the same host and leaves the sign-in fields empty, **Then** the saved sign-in details are kept.
3. **Given** a feed with saved sign-in details, **When** an editor changes the URL to a different host (or scheme or port), **Then** the saved sign-in details are cleared unless the editor enters new ones, and the editor is told so in the form.
4. **Given** Priya presses **Run now**, **When** the run is accepted, **Then** it starts without waiting for the next scheduled time and its result appears in the Feeds tab.
5. **Given** a user who only has read access to the folder, **When** they open the folder, **Then** they cannot see, run or change its feeds, and the server refuses such requests.
6. **Given** Priya pauses a feed, **When** its scheduled time passes, **Then** no run happens until a member resumes it.

---

### User Story 4 - Trigger a run from a build system (Priority: P2)

Nordwind's release engineer creates a *When triggered* feed for `Releases/Nightly/report.pdf`, copies its **trigger URL** from the Feeds tab and adds one `curl` line at the end of the Jenkins pipeline. Each build may pass its own artefact URL and file name; without a body the saved URL is used. Teams that can sign requests may additionally set a signing secret.

**Why this priority**: Push-style updates from build systems are a primary ask of one design partner and remove a shared-service-account workaround, but scheduled feeds already deliver most of G2.

**Independent Test**: Create a triggered feed, call its trigger URL from outside any Nextcloud session with and without a body, and confirm the run is queued and the file updated; confirm wrong, guessed or rate-exceeding calls are refused.

**Acceptance Scenarios**:

1. **Given** a triggered feed without a signing secret, **When** a client posts to its trigger URL with no body, **Then** the response is "202 Accepted" with `{ "run": "queued" }` and a run of the saved URL starts.
2. **Given** a triggered feed whose saved URL is `https://jenkins.nordwind.internal/job/nightly/lastSuccessfulBuild/artifact/report.pdf`, **When** the body contains `{"url":"https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf"}`, **Then** that run fetches the given URL and the saved URL is unchanged for later runs.
3. **Given** the body contains a `url` on a different host, scheme or port than the saved URL, **When** the trigger is called, **Then** the call is refused and no request is made to that URL.
4. **Given** the body contains `name`, **When** the run completes, **Then** the content is written under that file name in the feed's folder for that run only; a name containing path separators or otherwise invalid is refused.
5. **Given** a feed with a signing secret, **When** a trigger arrives without a valid signature of the exact request body, **Then** the response is "401" and nothing is queued.
6. **Given** a trigger URL for a feed that does not exist, is paused, or whose trigger token is wrong, **When** it is called, **Then** the response is "404" and the responses are indistinguishable from one another.
7. **Given** a misconfigured pipeline calling a trigger URL in a loop, **When** more than 30 calls arrive within a minute, **Then** further calls are refused until the window passes.

---

### User Story 5 - Feeds stop when their person goes (Priority: P2)

A feed runs on behalf of the person who set it up. When that person can no longer add files to the folder (share removed, edit rights removed, removed from the group the folder is shared with) or their account is disabled or deleted, the feed pauses and the folder's members are told: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* A member who resumes it becomes its creator.

**Why this priority**: Required by G6 to prevent files arriving from a feed nobody is responsible for, and it is a security boundary: a person who lost access must not keep writing into the folder.

**Independent Test**: Have user A create a feed in user C's folder shared with A; remove A's share (and separately: disable A, delete A, remove A from the sharing group); confirm the feed pauses, members are notified, no further run writes to the folder, and resuming as member B makes B the creator.

**Acceptance Scenarios**:

1. **Given** a feed created by Jakob, **When** Jakob's share of the folder is removed or loses edit rights, **Then** the feed pauses and the folder's remaining members are notified.
2. **Given** Jakob gets access through a group share, **When** Jakob is removed from that group, **Then** the feed does not run again with Jakob as creator: at the latest at its next run it is paused and members are notified.
3. **Given** Jakob's account is disabled or deleted, **When** this happens, **Then** all feeds he created are paused and the members of each affected folder are notified.
4. **Given** a paused feed whose creator lost access, **When** Priya resumes it, **Then** Priya becomes the feed's creator, later runs count against her transfer budget, and Activity names her.
5. **Given** the feed's file is deleted, **When** the deletion happens, **Then** the feed is deleted; **Given** the folder is moved or renamed, **Then** the feed keeps working on the same folder.

---

### User Story 6 - Admin control and internal hosts (Priority: P2)

The admin opens *Admin settings → Files → Add from link and feeds* and can switch off Add from link (which also switches off feeds) or only feeds, list the internal host names and `*.` domain suffixes feeds may reach (e.g. `*.halvorsen-site.internal`), set the maximum file size, the daily transfer budget per person and the minimum feed interval. Setting changes are recorded in the admin audit log.

**Why this priority**: G4 and G5; without the internal hosts list design partners cannot reach build servers, site file servers or instruments, and without the limits the feature is not safe to switch on by default.

**Independent Test**: Change each setting and confirm its effect: switched-off features disappear and are refused server-side (including scheduled and triggered runs); a listed internal host becomes reachable while unlisted private addresses remain refused; size and budget limits stop downloads.

**Acceptance Scenarios**:

1. **Given** *Allow add from link* is off, **When** any user opens the *New* menu or calls the feature, **Then** neither Add from link nor feeds are available and no feed runs (scheduled, *Run now* or triggered).
2. **Given** *Allow feeds* is off and Add from link is on, **When** a user adds a link, **Then** it works but *Keep this up to date* is not offered and existing feeds do not run.
3. **Given** `*.halvorsen-site.internal` is in the internal hosts list, **When** a member adds `https://files.steelworks-sub.halvorsen-site.internal/out/NP-204-rev7.pdf`, **Then** it is accepted; **When** a member adds a URL whose host resolves to a private, loopback or link-local address and is not listed, **Then** it is refused.
4. **Given** a daily budget of 10 GB and Marlow's analyst has used 9.5 GB today, **When** one of her feeds would download 1 GB, **Then** the run is skipped (or stopped as soon as the budget is exceeded if the size is not known beforehand) and she is notified that her budget is reached.
5. **Given** the admin changes any of these settings, **When** the change is saved, **Then** the admin audit log records who changed which setting.

---

### User Story 7 - See what happened (Priority: P3)

Folder members see in the folder's Activity stream when links were added, feeds created, edited, paused, resumed or deleted (and by whom), and when a feed updated a file (*"Nightly report updated `report.pdf` — feed set up by Jakob"*). Admins find feed changes and every run, with how it was started, in the admin audit log.

**Why this priority**: G7; important for trust and investigation, but the feature delivers value without it.

**Independent Test**: Perform each feed action and run type and confirm the matching Activity entries for folder members and admin audit entries, with sign-in details never appearing in either.

**Acceptance Scenarios**:

1. **Given** a member edits a feed's sign-in details, **When** the change is recorded, **Then** Activity and the audit log say "sign-in changed" and never contain the value.
2. **Given** a run started by a trigger, **When** it completes, **Then** the audit log records feed, source URL (with any embedded credentials and query string removed), bytes, result, and "trigger" with the caller's IP address.
3. **Given** a run started by *Run now*, **When** it completes, **Then** the audit log names the user who started it.

---

### Edge Cases

- **Redirects**: up to 5 redirects are followed. Every hop is checked with the same address rules as the original URL (a public feed may never be redirected to a private address; an internal feed may only be redirected to public addresses or to hosts on the internal hosts list). Saved sign-in details are sent only to the origin of the feed URL and are dropped when a redirect leads to a different host, scheme or port.
- **DNS changes after creation**: the address check is repeated on every run, so a host that resolved to a public address when the feed was created but resolves to a private address later is refused, and removing a host from the internal hosts list stops feeds that use it.
- **URL with embedded credentials** (`https://user:pass@host/…`): refused; the user is pointed to the sign-in fields.
- **Untrusted file names** from the source's download header, the URL or a trigger `name`: path separators, `..`, names forbidden by the instance's file name rules and over-long names are rejected or sanitised; the file always lands directly in the feed's folder.
- **Missing or false size information**: the maximum file size and remaining budget are enforced while downloading, not only from the announced size; exceeding either aborts the run and leaves no partial file.
- **Several runs of the same feed at once** (schedule plus *Run now* plus trigger): at most one run per feed is active; later requests are queued or coalesced, and the file is never written by two runs concurrently.
- **Several feeds of the same person in parallel**: the daily budget holds across them; concurrent runs cannot jointly exceed it by more than the size of a single in-flight chunk.
- **Feed's folder deleted or no longer accessible to its owner**: the run fails, the feed pauses, and members (if any remain) are notified.
- **Feed's file locked** (e.g. being edited): the run fails for that attempt and counts toward the failure limit; it does not overwrite the locked file.
- **Owner's quota exceeded**: the run fails with a quota message and the existing file is unchanged.
- **Server returns an error page (4xx/5xx)**: counts as a failed run; the error body is never written to the file.
- **Source unchanged but file name changed by editing the feed**: the existing file is renamed to the new name on the next successful run instead of creating a second file.
- **Folder owner changes** (e.g. ownership transferred): the feed follows the folder and runs in the new owner's storage.
- **One-off links** (Add from link without *Keep this up to date*) are not listed as feeds and disappear after their single run.
- **Trigger with malformed JSON body**: refused with "400"; nothing is queued.
- **Feature switched off while runs are queued**: queued runs are dropped without downloading.

## Requirements *(mandatory)*

### Functional Requirements

**Access and availability**

- **FR-001**: The system MUST offer *New → Add from link* only to logged-in users who may create files in the current folder, and MUST enforce this on the server for every request, independent of the user interface.
- **FR-002**: The system MUST allow creating, editing, resuming and running feeds only for members of the folder, where a member is the folder owner or a logged-in user with create **and** edit rights on the folder through a user or group share. Viewing, pausing and deleting a feed MUST also require membership.
- **FR-003**: The system MUST refuse all Add from link and feed actions from public share link visitors, federated share recipients, and users with read-only access.
- **FR-004**: The system MUST not offer and MUST refuse feeds whose target folder is in a Team folder or on external storage.
- **FR-005**: The system MUST honour the admin switches *Allow add from link* (master switch for both features) and *Allow feeds* everywhere: in the user interface, in the programmatic interface, for scheduled runs, *Run now* and trigger calls.

**Addresses and fetching**

- **FR-006**: The system MUST accept only `http` and `https` URLs without embedded credentials.
- **FR-007**: The system MUST check every address when a link is added and when a feed is created or its URL edited, and show the result in the dialog: public addresses are allowed; private, loopback, link-local and other non-public addresses are allowed only if the host name matches an entry of the admin's internal hosts list (exact host name or `*.` domain suffix); everything else is refused with "This address can't be reached from Nextcloud".
- **FR-008**: The system MUST repeat the address check, using the current internal hosts list, for every run and for every redirect hop, and MUST verify that the address actually connected to is the address that was checked.
- **FR-009**: The system MUST follow at most 5 redirects per run.
- **FR-010**: The system MUST support sign-in to the source as none, username & password (HTTP Basic) or token (bearer token), and MUST send saved sign-in details only to the scheme, host and port of the feed's saved URL.
- **FR-011**: The system MUST identify itself to sources with a Nextcloud crawler user agent, use the instance's proxy settings, give up connecting after 30 seconds, and allow long-running transfers.
- **FR-012**: The system MUST refuse a download before it starts when the announced size exceeds the admin's maximum file size, and MUST abort it when the transferred size exceeds the maximum, leaving no partial file.

**Add from link**

- **FR-013**: The system MUST suggest a file name from the source's download file name header, else from the last segment of the URL path, and MUST let the user override it.
- **FR-014**: The system MUST sanitise or reject file names from any source (header, URL, user, trigger) so that the file is always created directly in the target folder and satisfies the instance's file name rules.
- **FR-015**: When a file with the chosen name exists, Add from link MUST save the new file with a numbered name (`name (2).ext`, `name (3).ext`, …) and never overwrite.
- **FR-016**: Downloads MUST run in the background; the user MUST see a placeholder with progress and receive a notification on success or failure (with the reason).

**Feeds**

- **FR-017**: Members MUST be able to turn a link into a feed with a display name and a schedule: every hour, every day at a time, every week on a day and time, or when triggered. The admin's minimum feed interval MUST be enforced on creation and edit.
- **FR-018**: A new feed MUST run immediately once after creation.
- **FR-019**: On each run, when the fetched content differs from the last successful run, the system MUST replace the feed's file in place so that it keeps its identity (shares, favourites, comments, tags) and the previous content becomes a version; when the content is unchanged, the file MUST be left untouched.
- **FR-020**: A feed's file name MUST be fixed at creation (FR-013 rules) and MUST only change through editing the feed or through a trigger's `name` for a single run.
- **FR-021**: The Feeds tab of a folder MUST list every feed of that folder with name, source host, schedule, last run (time, result, size), next run, who set it up, whether sign-in details and a signing secret are set, and, for triggered feeds, the trigger URL with a copy button.
- **FR-022**: Members MUST be able to edit, pause, resume, delete and *Run now* every feed of the folder.
- **FR-023**: Saved sign-in details and signing secrets MUST never be shown or returned after saving; they MUST be stored encrypted. Editing a feed MUST keep them unless the editor enters new ones, chooses "none", or changes the URL to a different scheme, host or port (in which case sign-in details are cleared unless new ones are entered).
- **FR-024**: A feed MUST pause after 5 consecutive failed runs, and the system MUST notify its creator and the folder owner.
- **FR-025**: The system MUST run at most one run per feed at a time, while allowing runs of different feeds to proceed in parallel.
- **FR-026**: Deleting a feed MUST keep its file; deleting the feed's file MUST delete the feed; moving or renaming the folder MUST keep the feed attached to the same folder.

**Trigger**

- **FR-027**: Each triggered feed MUST have a trigger URL that contains an unguessable secret token, usable without a Nextcloud session; members MUST be able to regenerate the token, which invalidates the old trigger URL.
- **FR-028**: A `POST` to the trigger URL MUST queue a run and answer "202 Accepted" with `{ "run": "queued" }`. Unknown feed, wrong token, paused feed or switched-off feature MUST all answer "404" identically.
- **FR-029**: The optional JSON body MAY contain `url` and `name` that apply to that run only. A `url` MUST have the same scheme, host and port as the saved URL and MUST pass the address check; `name` MUST pass FR-014.
- **FR-030**: Members MAY set an optional signing secret. When set, a trigger MUST carry a header `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body>` that matches, compared in constant time; otherwise the answer MUST be "401" and nothing is queued.
- **FR-031**: Trigger calls MUST be limited to 30 per minute per feed, and calls from a single client address MUST also be limited so that guessing trigger URLs is impractical.

**Transfer budget**

- **FR-032**: The system MUST track bytes downloaded per person per day and enforce the admin's daily transfer budget (0 = unlimited): feed runs count against the feed's creator, Add from link against the user who added the link.
- **FR-033**: Before a run, the system MUST skip it when today's usage plus the expected size (announced size, else last size) exceeds the budget, and during a run MUST abort once the actual bytes exceed the remaining budget; the affected person MUST be notified that the budget is reached.
- **FR-034**: Usage records older than 7 days MUST be removed automatically.

**Lifecycle**

- **FR-035**: Before every run (scheduled, *Run now* or triggered) the system MUST verify that the feed's creator is an enabled account and still a member of the folder (FR-002); if not, the run MUST not happen, the feed MUST pause and the folder's members MUST be notified with the message from User Story 5.
- **FR-036**: The system MUST also pause feeds promptly when the creator's share is removed or loses edit rights, or the creator's account is disabled or deleted, and notify the folder's members.
- **FR-037**: Resuming a feed paused for lost access MUST make the resuming member the feed's creator.

**Visibility**

- **FR-038**: The folder's Activity stream MUST show, to all who can see the folder's activity: link added, feed created / edited / paused / resumed / deleted (with who did it), and file updated by a feed (naming the feed and its creator).
- **FR-039**: The admin audit log MUST record feed created, edited (names of changed fields; sign-in changes as "sign-in changed"), deleted, paused, resumed; each run with feed, URL (credentials and query string removed), bytes, result and how it was started (schedule, *Run now* with user, trigger with client IP); and changes to the admin settings.
- **FR-040**: The system MUST send notifications for: one-off link finished (success), run failed, feed paused, and budget reached.
- **FR-041**: The programmatic interface MUST offer the same feed operations as the Files app (list feeds of a folder, create, edit, delete, run, pause, resume, add link) under the same permission rules, and MUST report `auth_type` and `has_signing_secret` instead of any secret.

**Administration**

- **FR-042**: Admins MUST be able to configure: *Allow add from link* (default on), *Allow feeds* (default on), internal hosts (default empty; host names or `*.` suffixes, one per line), maximum file size (default 2 GB, 1 MB–50 GB), daily transfer budget per person (default 10 GB, 0 = unlimited), minimum feed interval (default 1 hour, 1 hour–1 week). Values outside the ranges MUST be refused.
- **FR-043**: The feature MUST NOT depend on, or change the meaning of, the instance-wide "allow local remote servers" setting.

### Key Entities

- **Feed**: A rule that keeps one file in a folder current from an HTTP(S) source. Attributes: display name, target folder (by stable folder identity), folder owner, creator, source URL, network classification (public / internal) from the last check, file name, the feed's file once written, sign-in type and encrypted sign-in details, encrypted signing secret, trigger token, schedule (hourly, daily at time, weekly on day and time, triggered), paused flag and reason, consecutive failure count, last run (time, result, content fingerprint, size), created and updated timestamps.
- **One-off link**: A single Add from link download; shares the feed's run rules but has no schedule, is not listed in the Feeds tab and is removed after its run.
- **Run**: One attempt to fetch a feed's source; how it was started (schedule, *Run now* by a user, trigger with client IP), URL and file name used, bytes, result.
- **Daily usage**: Bytes downloaded by one person on one day; kept for 7 days.
- **Feed settings**: The admin's switches, internal hosts list and limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a URL into a folder in under 30 seconds of interaction (excluding download time), with no local download.
- **SC-002**: A member can set up a scheduled or triggered feed in under 1 minute, and a build system can start a run with a single command line.
- **SC-003**: The re-upload rate of large files (> 50 MB, same name, same folder, within 48 hours) on opted-in instances drops from ~11% to under 4% within two releases.
- **SC-004**: 100% of runs with unchanged source content leave the file and its versions untouched; 100% of changed runs keep the file's share links working.
- **SC-005**: Scheduled runs start within 10 minutes of their due time on an instance with a regularly running background job system.
- **SC-006**: In security testing, 0 requests reach non-public addresses outside the internal hosts list (including via redirects, DNS changes and trigger-supplied URLs), and 0 saved sign-in details are sent to any host other than the feed's saved origin.
- **SC-007**: After a creator loses access, 0 subsequent runs write to the folder on their behalf.
- **SC-008**: No person exceeds their daily transfer budget by more than the size of one in-flight transfer chunk.
- **SC-009**: All four design partners replace their current workaround for at least one real use case during the beta, and support tickets asking for an ocDownloader replacement fall by at least 80% within two quarters of GA.

## Assumptions

- **Membership = create and edit rights.** The PRD defines members by the "Upload" permission. Because feeds replace the file in place, feed management requires both create and edit rights (the "Allow upload and editing" preset); Add from link alone needs only create rights. Users with *Custom permissions → Upload* only can add links but not manage feeds.
- **Membership is checked at every run**, not only when using the Files app, because removal from a group that a folder is shared with does not change the share itself and would otherwise leave a former member's feed running (conflict with G6).
- **Deleted accounts pause feeds** instead of handing them silently to the folder owner as PRD §8 proposes; this follows G6 and FR-14 ("the feed stops and the folder's members are told"). Any member, including the owner, can resume and take over.
- **Trigger URLs use an unguessable token** rather than only the numeric feed ID, because the endpoint has no login and the signing secret is optional; this keeps the "one curl line" experience while stopping strangers from triggering feeds by counting IDs. The token is shown only to members.
- **Trigger-supplied URLs are limited to the saved URL's scheme, host and port** and are checked like any other address. This covers the Nordwind case (per-build artefact paths on the same Jenkins host) without letting a trigger caller send saved sign-in details or internal-network requests to arbitrary hosts.
- **Changing a feed's URL to another host clears saved sign-in details** unless new ones are entered, so a member cannot redirect a colleague's saved password to a server of their choosing; the Ostara case (new export path on the same instrument) keeps working.
- **Sign-in details are not sent across redirects to other hosts.** Signed storage URLs (S3-compatible stores) do not need them and often reject them.
- **Address rules apply to every hop and every run** (redirects, DNS changes), and internal access is limited to hosts on the list, so G4 does not open the instance to arbitrary internal traffic (e.g. cloud metadata or localhost services).
- **Rate limiting** is enforced per feed (30/minute, as in the PRD) and additionally per client address, since the platform's built-in limits are per user or per client address.
- **One active run per feed**: running several feeds in parallel is allowed; running the same feed twice at once is not, to avoid conflicting writes and double budget usage.
- Files are written in the folder owner's storage and count against the owner's quota, as for any upload into a shared folder; versions, trash bin, file locking and file access control rules apply.
- Scheduled times use the instance's default time zone.
- Content comparison uses a content fingerprint of the full download; when no previous fingerprint exists, the file is written.
- Audit log URLs omit query strings and credentials because these often contain tokens.
- Out of scope for this release (PRD §4 and open questions): two-way sync, non-HTTP sources, unpacking archives, mirroring sites or directory listings, keeping the last *n* files as separate files, a "feed" badge in the file list, and showing subfolder feeds on parent folders.
- Opt-in telemetry for links added, feeds by schedule type, runs per day, median run size and unchanged-run share is collected only through the existing usage survey mechanism.
- Depends on existing platform capabilities: outbound HTTP client with local-address protection, background jobs, versions, notifications, Activity, admin audit logging and encrypted secret storage.
