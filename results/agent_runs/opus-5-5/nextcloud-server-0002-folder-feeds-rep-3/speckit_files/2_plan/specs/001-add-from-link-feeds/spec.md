# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-from-link-feeds`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Add from Link and Folder Feeds' (Draft v0.7, target Nextcloud 36): *New → Add from link* downloads a file from a URL into the current folder in the background; *Keep this up to date* turns a link into a folder feed that re-fetches the URL on a schedule or when an outside system calls the feed's trigger URL, keeps one file current with earlier content as versions, is shared by all folder members, reaches admin-approved internal hosts, respects admin size and daily transfer limits, stops when its creator loses access, and is recorded in Activity and the admin audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

Jakob is in a folder he can upload to. He picks *New → Add from link*, pastes the address of a file on another system, optionally enters sign-in details for that site and changes the suggested file name, and presses **Add**. Nextcloud tells him straight away if the address can't be used, otherwise downloads the file in the background into the folder and notifies him when it is ready or why it failed.

**Why this priority**: This is the smallest slice that removes the download-then-upload round trip (G1) and is the foundation every feed reuses (address check, fetching, size limits, naming, notifications).

**Independent Test**: With feeds switched off by the admin, add a public file URL into a folder and verify the file appears with the expected name and content and that a success notification arrives; add an unreachable or disallowed address and verify it is refused in the dialog.

**Acceptance Scenarios**:

1. **Given** a user with upload permission in `Projects/North Pier/Drawings`, **When** they paste a public `https` URL whose response names the file `NP-204-rev7.pdf`, **Then** the dialog suggests `NP-204-rev7.pdf`, and after **Add** a placeholder appears, the file is saved in the folder and the user gets a "file ready" notification.
2. **Given** the folder already contains `NP-204-rev7.pdf`, **When** the user adds a link that resolves to the same name, **Then** the new file is saved as `NP-204-rev7 (2).pdf` and the existing file is untouched.
3. **Given** the source announces a size larger than the admin's maximum file size, **When** the download is about to start, **Then** nothing is downloaded and the user is notified that the file is too large.
4. **Given** a source that announces no size (or a wrong size) and keeps sending data, **When** the received data exceeds the maximum file size, **Then** the download is stopped, nothing is saved in the folder and the user is notified.
5. **Given** a URL whose host resolves to a private address that is not on the admin's internal hosts list, **When** the user pastes it, **Then** the dialog shows "This address can't be reached from Nextcloud" and the link cannot be added.
6. **Given** a URL using a scheme other than `http` or `https` (e.g. `ftp:`, `file:`), **When** the user pastes it, **Then** it is refused.
7. **Given** a user who can only view (not upload to) a folder, or a visitor on a public share link (including an upload-enabled link), **When** they open the *New* menu, **Then** *Add from link* is not offered, and a direct request to add a link into that folder is refused.
8. **Given** the source requires sign-in, **When** the user supplies a username and password or a token, **Then** the download succeeds and the sign-in details are not kept after the one-off download completes.

---

### User Story 2 - Keep a file up to date on a schedule (Priority: P1)

In the same dialog Jakob ticks **Keep this up to date** and picks **Every hour**, **Every day at…** or **Every week on…**. The first run starts immediately. From then on Nextcloud re-fetches the source on schedule; when the content changes, the folder's file is replaced in place and the previous content becomes a version. The folder sidebar's **Feeds** tab lists every feed of the folder with its source host, schedule, last run (time, result, size), next run and who set it up.

**Why this priority**: Keeping folders current (G2) is the core new value and the main design-partner ask (Halvorsen, Marlow, Ostara).

**Independent Test**: Create an hourly feed against a test source, change the source content, advance or wait for the next run, and verify the same file (same file identity, share links still valid) now holds the new content and the old content is available as a version; leave the source unchanged and verify the next run doesn't touch the file.

**Acceptance Scenarios**:

1. **Given** a user creates a daily feed at 07:00 for `opendata.csv`, **When** they press **Create feed**, **Then** a first run starts immediately and the Feeds tab shows the feed with its next run at the next 07:00 (instance time zone unless the user's time zone is set; see Assumptions).
2. **Given** a feed whose file is shared by public link and marked as favourite by another member, **When** a run fetches changed content, **Then** the same file is updated in place, the share link and favourite still point at it, and the previous content is listed as a version.
3. **Given** a run fetches content identical to the last successful run, **Then** the file is not modified, no new version is created and the run is recorded as "unchanged".
4. **Given** the admin's minimum feed interval is 1 day, **When** a user tries to create an hourly feed, **Then** the hourly option is not offered and a direct request for it is refused.
5. **Given** a feed's source fails 5 runs in a row, **Then** the feed is paused and its creator and the folder owner are notified; a successful run before the fifth failure resets the count.
6. **Given** a user deletes the feed's file, **Then** the feed is deleted. **Given** the folder is moved or renamed, **Then** the feed keeps working and writes into the folder at its new location.
7. **Given** a folder on a Team folder (group folder) or an external storage mount, **Then** *Keep this up to date* is not offered and a direct request to create a feed there is refused.

---

### User Story 3 - Look after the team's feeds (Priority: P2)

Ostara's instrument moves to a new export path while the lab manager who set up the feed is away. Priya, who can upload to the folder, opens *Feeds → Edit*, changes the path and saves. Because the new address is on the same site, the saved instrument sign-in is kept without Priya ever seeing it. She presses **Run now** and checks the result. Any folder member can also pause, resume or delete a feed.

**Why this priority**: Shared ownership (G3) is what distinguishes feeds from a personal download tool, but it builds on stories 1 and 2.

**Independent Test**: As a second folder member, list, edit, pause, resume, run and delete a feed created by another member and verify each action takes effect and is attributed to the acting member in Activity.

**Acceptance Scenarios**:

1. **Given** a feed with saved sign-in details, **When** any folder member opens the edit form, **Then** the sign-in fields show "Saved — leave empty to keep" and the saved values are never shown or returned in any response.
2. **Given** Priya changes only the path of the URL (same scheme, host and port) and leaves sign-in empty, **When** she saves, **Then** the saved sign-in details are kept.
3. **Given** a member changes the URL to a different site (different scheme, host or port) and leaves sign-in empty, **When** they save, **Then** the saved sign-in details are discarded (the form tells them sign-in must be entered again for the new site), so saved credentials are never sent to a site other than the one they were entered for.
4. **Given** a member picks "none" for sign-in, **When** they save, **Then** saved sign-in details are deleted.
5. **Given** a member presses **Run now**, **Then** a run starts without waiting for the schedule and its result appears in the Feeds tab.
6. **Given** a user who can only view the folder, **Then** they see no feed details or trigger URLs and cannot perform any feed action on that folder.

---

### User Story 4 - Start a run from a build system (Priority: P2)

Nordwind's release engineer creates a **When triggered** feed for `Releases/Nightly/report.pdf`, copies the trigger URL from the Feeds tab and adds one `curl` line to the end of the Jenkins pipeline. Each build may pass its own artefact URL on the same build server and optionally a file name for that run; without a body the feed's saved URL is used. Teams that can sign requests set a signing secret under *Advanced*.

**Why this priority**: Required by the Nordwind design partner and covers CI/CD use, but feeds deliver value on schedules alone.

**Independent Test**: Create a triggered feed, call its trigger URL with no body, with a per-run URL on the same site, and with a per-run URL on a different site; verify the first two queue runs that update the file and the third is refused. Repeat with a signing secret and a correct, missing and wrong signature.

**Acceptance Scenarios**:

1. **Given** a triggered feed without a signing secret, **When** an outside tool sends a `POST` with no body to its trigger URL, **Then** the response is "202 Accepted, run queued" and a run of the saved URL starts promptly.
2. **Given** the same feed, **When** the request body contains a `url` on the same scheme, host and port as the saved URL, **Then** that URL is fetched for this run only, with the feed's saved sign-in details; the saved URL is unchanged.
3. **Given** a feed without a signing secret, **When** the body contains a `url` on a different site than the saved URL, **Then** the request is refused and nothing is fetched.
4. **Given** a feed with a signing secret, **When** the body contains a `url` on a different site and the signature is valid, **Then** the URL passes the same address check as an interactively entered URL before anything is fetched, and the feed's saved sign-in details are **not** sent to it.
5. **Given** the body contains `name`, **Then** this run writes to the feed's own file under that name (renaming it), the name must be a plain file name (no path separators, no `..`, not a hidden/blacklisted name), and it may not overwrite a different existing file in the folder; invalid names are refused.
6. **Given** a feed with a signing secret, **When** the request has no signature or a wrong one, **Then** the response is 401 and nothing is queued.
7. **Given** a trigger URL for a feed that doesn't exist, is paused, or isn't a triggered feed, **Then** the response is 404 and does not reveal which case applies.
8. **Given** a pipeline loop calls the trigger more than 30 times a minute for one feed, **Then** further calls are rejected until the limit window passes.
9. **Given** someone knows the trigger URL of feed A, **Then** they cannot derive the trigger URL of any other feed (trigger URLs contain an unguessable per-feed token, not just a sequential number), and any folder member can regenerate the token, which invalidates the old URL.

---

### User Story 5 - Reach approved internal systems safely (Priority: P2)

Halvorsen's admin adds `*.halvorsen-site.internal` to the internal hosts list. Site managers can now add links and feeds that pull drawings from subcontractor file servers on the site network, while any other internal address stays unreachable, including through redirects.

**Why this priority**: Required for three of four design partners (G4) and the area with the highest security risk.

**Independent Test**: With one internal host pattern configured, verify a matching host is reachable, a non-matching private host is refused, a public URL that redirects to a private address is refused, and an allowed internal host that redirects to a non-allowed internal host is refused.

**Acceptance Scenarios**:

1. **Given** internal hosts contains `*.halvorsen-site.internal`, **When** a user adds `https://files.steelworks-sub.halvorsen-site.internal/out/NP-204-rev7.pdf` which resolves to a private address, **Then** it is accepted.
2. **Given** the same list, **When** a user adds `https://evilhalvorsen-site.internal/x` or `https://halvorsen-site.internal.attacker.example/x`, **Then** it is refused unless the name resolves only to public addresses.
3. **Given** any URL (public or internal), **When** the source redirects, **Then** each redirect target is checked with the same rules as the original address, at most 5 redirects are followed, and sign-in details are only sent to the original site, never to a redirect target on a different site (the signed storage URL carries its own authorisation).
4. **Given** a feed whose host was allowed when it was created, **When** the admin later removes that host from the list, or the host now resolves to a private address while it is not on the list, **Then** the next run is refused with an address error (the address check is repeated at every run and every connection, not only when the feed is saved).
5. **Given** any configuration of the internal hosts list, **Then** loopback, link-local (including cloud metadata addresses) and unspecified addresses are never reachable.
6. **Given** the instance-wide "allow local remote servers" setting is off, **Then** feeds still reach listed internal hosts, and nothing else in Nextcloud gains access to internal addresses.

---

### User Story 6 - Feeds stop when their person goes (Priority: P2)

A feed runs on behalf of the member who set it up and counts against their transfer budget. When that person loses upload access to the folder, or their account is disabled or deleted, the feed pauses and the folder's members are told: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* Whoever resumes it becomes its creator.

**Why this priority**: G6; prevents files arriving from a feed nobody is responsible for and prevents former members from continuing to write into a folder.

**Independent Test**: Remove the creator's share, revoke its upload permission, remove the creator from the group the folder is shared with, disable the account, and delete the account; after each, verify the feed is paused, no further runs (scheduled, run-now or trigger) write to the folder, and members are notified; then resume as another member and verify they become the creator.

**Acceptance Scenarios**:

1. **Given** the creator's share is removed or its upload permission revoked, **Then** the feed is paused and folder members are notified.
2. **Given** the creator loses access in a way no event signals directly (removed from a group the folder is shared with, share expired, parent folder share changed), **When** the next run is due or triggered, **Then** the run re-checks the creator's current upload access, finds it missing, does not fetch or write anything, and pauses the feed with the same notification.
3. **Given** the creator's account is disabled, **Then** all feeds they created are paused and the respective folder members are notified.
4. **Given** the creator's account is deleted, **Then** feeds they created in folders owned by others are paused (not silently reassigned), their saved sign-in details are kept only for the same site, and folder members are notified so one of them can resume and take over.
5. **Given** a member resumes a paused feed, **Then** they become its creator, the feed counts against their budget, and Activity records the takeover.
6. **Given** the folder owner's account is deleted, **Then** the folder and its feeds are removed with it.

---

### User Story 7 - Admin control and audit (Priority: P3)

The admin finds *Add from link and feeds* under Admin settings → Files and can switch the feature (or only feeds) off, maintain the internal hosts list, set the maximum file size, the daily transfer budget per person and the minimum feed interval. Every feed change and every run appears in Activity for folder members and in the admin audit log.

**Why this priority**: G5 and G7; needed for GA, but defaults make stories 1–6 usable without it.

**Independent Test**: Change each setting and verify it takes effect on the next add/run and is logged; perform each feed action and verify Activity and audit entries.

**Acceptance Scenarios**:

1. **Given** the admin switches *Allow add from link* off, **Then** the *New* menu entry and all feed UI disappear, all requests (including triggers) are refused and no feed runs, while existing feeds are kept paused-in-place and resume running when switched back on.
2. **Given** *Allow feeds* is off but add from link is on, **Then** one-off links still work and feeds neither run nor can be created.
3. **Given** a daily budget of 10 GB and a user who has downloaded 9.5 GB today, **When** a run expects 1 GB, **Then** the run is skipped and the creator is notified; **When** a run's announced size is unknown, **Then** the download is stopped as soon as the budget is exceeded, the partial download is discarded, and the bytes received count against the budget.
4. **Given** two runs for the same creator in parallel, **Then** the combined bytes cannot exceed the daily budget by more than one in-flight run's size limit (budget is reserved before and reconciled after each run).
5. **Given** a feed is created, edited, paused, resumed or deleted, **Then** Activity in the folder shows who did it, and the audit log records the change with changed field names; sign-in and signing secret changes are recorded only as "sign-in changed" / "signing secret changed".
6. **Given** any run, **Then** the audit log records feed ID, URL (with any embedded credentials and query string values redacted), bytes, result and how it was started (schedule, *Run now* by a named user, or trigger with client IP).
7. **Given** the admin changes any of these settings, **Then** the change is recorded in the admin audit log.

---

### Edge Cases

- **Source lies about size**: maximum file size and transfer budget are enforced on bytes actually received, not only on the announced size.
- **Owner over quota**: the run fails with a quota error; no partial file is left in the folder; the feed's file keeps its previous content.
- **Run overlaps itself**: a feed never has two runs in progress at once; a trigger or *Run now* while a run is in progress is accepted but coalesced into at most one follow-up run.
- **Different feeds run in parallel**: allowed; a slow download for one feed doesn't delay others.
- **Feed's file locked** (e.g. open for editing): the run waits briefly, then fails with a "file in use" result that counts as a failure but is retried at the next scheduled time.
- **Feed's file renamed or moved by a user**: the feed follows the file by identity while it stays in the feed's folder; if it is moved out of the folder, the feed writes a new file with its configured name at the next run.
- **Another file with the feed's name already exists** at the first run: the feed saves its file as `name (2).ext` and keeps writing to that file.
- **File access control rules** (e.g. blocking certain file types) reject the write: the run fails with that reason.
- **Response is an HTML error or login page with 200 status**: stored as content (Nextcloud cannot tell); 4xx/5xx responses are failures and never replace the file.
- **Content-Disposition names with path parts, control characters or reserved names**: reduced to a safe plain file name; if nothing usable remains, `download` is used.
- **URL with credentials embedded** (`https://user:pass@host/`): refused; sign-in must be entered in the sign-in fields so it is stored protected and never displayed.
- **Very long or malformed URLs, IDN hosts, IPv6 literals**: validated and normalised before the address check; IP literals are checked like resolved addresses.
- **DNS answer changes between check and connection** (rebinding): the address check is applied to the address actually connected to.
- **Feed creator's account deleted while a run is in progress**: the run finishes or fails; the feed is paused afterwards.
- **Folder no longer exists**: the feed is deleted.
- **Budget day boundary**: budget days follow the instance's time zone; usage older than 7 days is deleted.
- **Notification error details**: failure notifications give a short reason (status code, "too large", "address not allowed", "timed out") and never include response bodies from the source.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users MUST be able to add a file from an `http` or `https` URL into any folder in which they have upload (create) permission; other schemes MUST be refused.
- **FR-002**: The system MUST check the address when the link is entered and show the result in the dialog before the user confirms (see FR-030).
- **FR-003**: The system MUST suggest the file name from the source's declared file name, else the last path segment of the URL, and let the user override it; every name MUST be reduced to a valid plain file name in the folder (no path separators, no traversal, no forbidden names).
- **FR-004**: If a file with the chosen name exists, add from link MUST save the new file as `name (2).ext` (next free number), never overwrite.
- **FR-005**: The system MUST refuse a download whose announced size exceeds the admin's maximum file size before it starts, and MUST abort any download whose received size exceeds that limit.
- **FR-006**: Downloads MUST run in the background; the user MUST see a placeholder with progress and receive a notification on success or failure.
- **FR-007**: Sign-in details entered for a one-off link MUST be deleted when the download finishes or fails.

**Feeds**

- **FR-010**: Folder members MUST be able to create a feed with a display name, URL, file name, optional sign-in, and a schedule: every hour, every day at a time, every week on a day and time, or when triggered. The first run MUST start immediately on creation.
- **FR-011**: The admin MUST be able to raise the minimum interval between scheduled runs (1 hour to 1 week, default 1 hour); schedules shorter than the minimum MUST NOT be offered or accepted.
- **FR-012**: Each run MUST compare the fetched content with the last successful run; if different, the feed's file MUST be replaced in place (same file identity) and the previous content kept as a version; if identical, the file MUST NOT be modified.
- **FR-013**: A failed run MUST NOT change the feed's file. Partially downloaded data MUST be discarded.
- **FR-014**: A feed's file name MUST be fixed at creation and changeable by editing the feed or, for a single run, via the trigger (FR-024); a rename MUST only rename the feed's own file and MUST NOT overwrite another file.
- **FR-015**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder; users without upload permission on the folder MUST NOT be able to see feed details or perform any feed action. Permission MUST be checked on the server for every action, before the action is performed.
- **FR-016**: Sign-in options MUST be none, username & password, or token. Saved sign-in details and signing secrets MUST be stored protected, MUST never be shown or returned after saving, and MUST only be sent to the scheme, host and port they were saved for.
- **FR-017**: When editing, empty sign-in fields MUST keep saved details only if the URL stays on the same scheme, host and port; changing the site MUST discard saved sign-in details unless new ones are entered; choosing "none" MUST delete them.
- **FR-018**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner.
- **FR-019**: Deleting the feed's file MUST delete the feed; moving or renaming the folder MUST keep the feed.
- **FR-020**: Feeds MUST NOT be creatable in Team folders (group folders), external storage mounts, federated shares, or via public share links; this MUST be enforced on the server, not only by hiding the option.
- **FR-021**: A feed MUST never have more than one run in progress; runs of different feeds MAY run in parallel.

**Trigger**

- **FR-022**: Each *when triggered* feed MUST have a trigger URL containing an unguessable per-feed token; folder members MUST be able to copy it and regenerate it (invalidating the old one).
- **FR-023**: A `POST` to a trigger URL MUST queue a run and answer "202 Accepted" without requiring a Nextcloud session; unknown, paused or non-triggered feeds, and wrong tokens, MUST answer 404 identically.
- **FR-024**: The request body MAY contain `url` and `name` for this run only. Without a signing secret, `url` MUST be on the same scheme, host and port as the saved URL. With a valid signature, `url` MAY point elsewhere but MUST pass the address check and MUST NOT receive saved sign-in details unless it is on the saved site. `name` MUST satisfy FR-003 and FR-014.
- **FR-025**: Folder members MUST be able to set, replace or remove an optional signing secret. When set, trigger requests MUST carry a valid HMAC-SHA256 signature of the raw body in the `X-Nextcloud-Signature: sha256=<hex>` header, compared in constant time; otherwise the response MUST be 401 and nothing queued.
- **FR-026**: Trigger calls MUST be limited to 30 per minute per feed.

**Address safety**

- **FR-030**: An address MUST be allowed only if (a) every address its host resolves to is public, or (b) its host matches an entry on the admin's internal hosts list (exact name, or `*.domain` matching subdomains of `domain` only, case-insensitive). Loopback, link-local and unspecified addresses MUST always be refused. Otherwise the user MUST see "This address can't be reached from Nextcloud".
- **FR-031**: The address check MUST be applied when a link or feed URL is entered or changed, again at every run, and to every redirect hop and every actual connection (so DNS changes and redirects cannot reach addresses the check would refuse).
- **FR-032**: At most 5 redirects MUST be followed; sign-in headers MUST NOT be forwarded to a redirect target on a different site.
- **FR-033**: Allowing feeds to reach listed internal hosts MUST NOT change what other outbound requests of the instance may reach.

**Lifecycle**

- **FR-040**: A feed runs on behalf of its creator. Before every run (scheduled, *Run now* or trigger) the system MUST verify that the creator's account is enabled and the creator currently has upload permission on the feed's folder; otherwise the run MUST NOT fetch or write and the feed MUST pause.
- **FR-041**: When the creator's share is removed or loses upload permission, or the creator's account is disabled or deleted, the creator's feeds in affected folders MUST pause promptly and the folder's members MUST be notified: *"The feed '<name>' was paused because <creator> no longer has access. Resume it to take it over."*
- **FR-042**: Resuming a paused feed MUST make the resuming member its creator.
- **FR-043**: Writes MUST NOT exceed the creator's permissions: replacing the feed's existing file requires the creator to have update permission on it; a creator with create-only permission MAY create the feed's file but subsequent runs that would replace it MUST fail with a permission error.

**Limits, admin, audit**

- **FR-050**: Admin settings MUST provide: allow add from link (master switch, default on), allow feeds (default on), internal hosts (default empty), maximum file size (1 MB – 50 GB, default 2 GB), daily transfer budget per person (default 10 GB, 0 = unlimited), minimum feed interval (1 hour – 1 week, default 1 hour). Setting changes MUST be audit-logged.
- **FR-051**: Bytes downloaded MUST count per person per day against the daily budget: feed runs against the feed's creator, one-off links against the user who added them. A run that cannot fit the expected size MUST be skipped with a notification; a run that exceeds the budget while downloading MUST be aborted.
- **FR-052**: Fetched files MUST count against the folder owner's quota and be subject to versions, trash bin, file locking and file access control rules like any other file in the folder.
- **FR-053**: Activity MUST show to all folder members: link added, feed created / edited / paused / resumed / deleted / taken over (by whom), and file updated by a feed (e.g. *"Nightly report updated report.pdf — feed set up by Jakob"*).
- **FR-054**: The admin audit log MUST record feed created, edited (changed field names; secrets only as "changed"), deleted, paused, resumed, and every run with feed ID, redacted URL, bytes, result and origin (schedule, user for *Run now*, client IP for trigger).
- **FR-055**: Notifications MUST be sent for: one-off link succeeded, run failed, feed paused, budget reached.
- **FR-056**: Feed listings and details returned to members MUST include the feed's settings and last-run information but MUST report sign-in only as its type and the signing secret only as present/absent.
- **FR-057**: Opt-in usage statistics MUST include links added, feeds per schedule type, runs per day, median run size and share of unchanged runs; they MUST NOT include URLs, host names or file names.

### Key Entities

- **Feed**: a folder's instruction to keep one file current from a URL. Attributes: display name, target folder (by identity), folder owner, creator, URL, network classification (public / internal) of the last check, file name, the feed's file (once written), sign-in type and protected sign-in details with the site they belong to, protected signing secret, trigger token, schedule, paused state and reason, consecutive failure count, last run (time, status, content fingerprint, size), created/updated timestamps.
- **One-off link**: a single Add-from-link download; same attributes as a feed without schedule, trigger or secret; removed with its sign-in details after the run.
- **Run**: one fetch attempt of a feed or link; origin (schedule / user / trigger with IP), effective URL and name, bytes received, result (updated, unchanged, failed with reason, skipped).
- **Daily transfer usage**: bytes downloaded per person per day; kept for 7 days.
- **Internal hosts list**: admin-maintained host names and `*.` domain suffixes that may resolve to private addresses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a URL into a folder in under 30 seconds of interaction (paste, optional rename, Add), without leaving the Files app.
- **SC-002**: 95% of scheduled runs start within 10 minutes of their scheduled time on an instance whose background jobs run at least every 5 minutes.
- **SC-003**: A trigger call results in a started run within 1 minute on such an instance for 95% of calls.
- **SC-004**: Among large uploads (over 50 MB), the share of same-name re-uploads into the same folder within 48 hours drops from ~11% to under 4% within two releases on opted-in instances.
- **SC-005**: Each design partner (Nordwind, Halvorsen, Marlow, Ostara) replaces their current workaround with links or feeds during the beta and reports the primary ask in Appendix A as met.
- **SC-006**: 100% of security test cases pass: no address outside the public internet or the internal hosts list is reachable by any path (direct, redirect, DNS change, trigger URL override); saved sign-in details are never returned or sent to another site; no run writes after its creator lost access.
- **SC-007**: In usability testing, a folder member who did not create a feed can fix its URL and run it successfully in under 2 minutes without knowing the saved sign-in details.
- **SC-008**: No day's downloads by one person exceed the daily budget by more than the maximum file size.
- **SC-009**: Support tickets asking for an ocDownloader replacement fall from ~25 per quarter to under 5 within two quarters of GA.

## Assumptions

Decisions taken where the PRD was silent, ambiguous, or conflicted with its own goals or Nextcloud's security model (no stakeholder was available to confirm):

- **Trigger URL override restricted (deviation from PRD §6.4/§8)**: The PRD lets an unsigned trigger supply any `url` and sends the feed's sign-in to it. Combined with the feed's stored "internal" classification and an unauthenticated endpoint, anyone with a trigger URL could make the server fetch arbitrary internal addresses and could receive the feed's saved credentials. Decision: unsigned triggers may only override the URL within the saved site (scheme, host, port), which still covers Nordwind's per-build Jenkins artefact URLs; cross-site overrides need a valid signature, are re-checked, and never get saved credentials.
- **Unguessable trigger token (deviation)**: The PRD's trigger URL contains only the sequential feed ID, making every triggered feed without a secret callable by anyone. Decision: trigger URLs carry a random per-feed token; the feed ID alone is not enough. The PRD's example URL format changes accordingly.
- **Address check repeated at run time (deviation from PRD §8)**: The PRD stores the creation-time check and reuses it, and lets "internal" feeds disable local-address protection for the whole request. Decision: the check is repeated at every run, every redirect hop and every connection, and only hosts on the internal list may reach private addresses. Loopback, link-local and unspecified addresses are never reachable, even if listed.
- **Credentials bound to their site (deviation from PRD FR-10/§6.3)**: Keeping saved credentials when any member changes the URL to any site would let a member send someone else's credentials to a site they control. Decision: credentials are kept only while the URL stays on the same scheme, host and port. This still covers the Ostara flow (new export path on the same instrument).
- **Account deletion pauses instead of handing over (deviation from PRD §8)**: The PRD reassigns a deleted creator's feeds to the folder owner, which contradicts G6 and silently makes the owner responsible for, and budget-charged by, feeds they never set up. Decision: such feeds pause with the standard notification; any member can resume and take over.
- **Access re-checked at every run (deviation from PRD §5)**: The PRD computes membership only at create/edit/run-now, relying on events to pause feeds. Several access losses have no dedicated event (group membership changes, share expiry, parent share changes), so every run re-checks the creator's current access.
- **Writes respect the creator's permissions**: Runs write in the folder owner's storage (so recipient renames don't matter and quota counts against the owner, as for any upload into a shared folder), but are limited to what the creator may do in the folder; a per-run `name` cannot escape the folder or overwrite other files.
- **Size and budget enforced on actual bytes**: The PRD bases both on the announced size; sources can omit or misreport it, so limits are also enforced while downloading. Parallel runs reserve budget up front.
- **Single run per feed**: Parallel runs are allowed across feeds but not within one feed, to avoid conflicting writes to the same file.
- **"Upload permission"** means the Nextcloud *create* permission on the folder for adding links and creating feeds; replacing an existing feed file additionally needs *update* permission.
- **Federated (remote) shares** are excluded as targets alongside Team folders and external storage, because the folder isn't stored on this instance.
- **Time zones**: daily and weekly schedules use the time zone of the feed's creator if set in their personal settings, else the instance default; budget days use the instance default time zone.
- **Content comparison** uses a cryptographic content fingerprint (SHA-256 as in the PRD).
- **Outbound requests** identify as a Nextcloud crawler, use a 30-second connection timeout with no overall time limit, and respect instance proxy settings, as in the PRD.
- **Disabling the feature** keeps existing feeds stored but inactive; re-enabling resumes them.
- **Open questions from PRD §14** (unpacking archives, keeping the last *n* files, a feed badge in the file list, showing subfolder feeds on the parent) are out of scope for this release.
- **Out of scope** (PRD non-goals): two-way sync, non-HTTP(S) sources, mirroring websites or directory listings, archive unpacking.
- **Dependencies**: existing Files app *New* menu and sidebar, sharing permissions, versions, trash bin, file locking, file access control, Activity, Notifications, admin audit log, background jobs, the instance's outbound HTTP client and brute-force/rate limiting.
