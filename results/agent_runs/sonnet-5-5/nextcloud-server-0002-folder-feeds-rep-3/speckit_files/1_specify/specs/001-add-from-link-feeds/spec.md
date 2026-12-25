# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-from-link-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds. Let users add a file to a folder by pasting a URL (Add from link), and keep a file in a folder current from a URL on a schedule or when an outside system calls a trigger URL (folder feeds), with versions kept, team-wide management, admin controls, lifecycle handling when the creator leaves, and full visibility in Activity and the admin audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A person working in a folder picks *New → Add from link*, pastes an `http`/`https` address, optionally signs in to the source and edits the suggested file name, and presses **Add**. The file is downloaded in the background into that folder. A placeholder with progress is shown, and the person is notified when the file is ready or why it failed.

**Why this priority**: It removes the download-then-upload round trip (G1) and is the foundation the feeds build on. It is a viable MVP on its own.

**Independent Test**: In a folder with Upload permission, add a link to a public file; confirm the file appears with the expected name and the success notification arrives. Repeat with a name that already exists, an oversized file, and an unreachable address.

**Acceptance Scenarios**:

1. **Given** a user with Upload permission in a folder, **When** they add a valid `https` link, **Then** the address is checked immediately, a file name is suggested, the download runs in the background and a notification confirms the file is ready.
2. **Given** the source supplies a suggested file name in its response, **When** the user does not override the name, **Then** that name is used; if none is supplied, the last segment of the address is used; a name typed by the user always wins.
3. **Given** a file with the chosen name already exists, **When** the download completes, **Then** the new file is saved as `name (2).ext` and the existing file is untouched.
4. **Given** the source announces a size above the admin's maximum file size, **When** the user adds the link, **Then** the download is refused before it starts and the user is told why.
5. **Given** a non-`http(s)` address (for example `ftp://` or `file://`), **When** the user submits it, **Then** it is rejected with a clear message.
6. **Given** a user without Upload permission, a public-link visitor, or a folder on a team folder or external storage, **When** they look for or attempt Add from link, **Then** it is unavailable and any direct attempt is refused.
7. **Given** the download fails (source unreachable, sign-in rejected, size exceeded mid-download), **When** the run ends, **Then** no partial file is left in the folder and the user is notified with the reason.

---

### User Story 2 - Keep a file up to date on a schedule (Priority: P1)

In the same dialog the person ticks **Keep this up to date**, chooses hourly, daily at a time, or weekly on a day and time, and presses **Create feed**. The first run starts immediately. The folder's sidebar gets a **Feeds** tab listing every feed in the folder with name, source host, schedule, last run (time, result, size), next run and who set it up. When the source content changes, the feed's file is replaced in place and the previous content becomes a version.

**Why this priority**: This is the core value of the feature (G2): folders that stay current without anyone re-uploading.

**Independent Test**: Create an hourly feed against a source whose content can be changed; verify the file is created, then after a content change the same file shows new content with the old content in its version history, and share links to it still work.

**Acceptance Scenarios**:

1. **Given** a new feed, **When** it is created, **Then** the first run starts immediately and the Feeds tab shows its status.
2. **Given** a feed whose source content differs from the last run, **When** a run completes, **Then** the existing file is replaced in place, the previous content is available as a version, and existing share links and favourites still point at the file.
3. **Given** unchanged source content, **When** a run completes, **Then** the file and its version history are left untouched and the run is recorded as "unchanged".
4. **Given** the admin has raised the minimum interval, **When** a user picks a schedule shorter than that, **Then** it is not offered or is refused; existing feeds with a shorter schedule run no more often than the minimum.
5. **Given** 5 consecutive failed runs, **When** the fifth fails, **Then** the feed pauses and its creator and the folder owner are notified.
6. **Given** the feed's file is deleted by anyone, **Then** the feed is deleted; **Given** the folder is moved or renamed, **Then** the feed keeps working.
7. **Given** several feeds due at once, including one slow large download, **When** the schedule fires, **Then** the other feeds are not delayed by the slow one.

---

### User Story 3 - Whole team looks after the folder's feeds (Priority: P1)

Any member of the folder can see, edit, pause, resume, delete and run any feed of the folder, so a feed does not depend on one person being reachable. When someone edits a feed (for example the source path moved), saved sign-in details are kept without being shown and the editor does not need to know them.

**Why this priority**: It is the defining difference of folder feeds (G3) and the Ostara scenario.

**Independent Test**: As user A create a feed with a login; as user B (a member with Upload permission) change the URL path on the same host, save, and run it; confirm it succeeds without B ever seeing the credentials.

**Acceptance Scenarios**:

1. **Given** a feed created by A, **When** member B opens the Feeds tab, **Then** B sees it and can edit, pause, resume, delete and run it.
2. **Given** a feed with saved sign-in details, **When** a member edits it, **Then** the sign-in fields show "Saved — leave empty to keep", no secret is ever returned to the browser, and the details are kept unless the editor enters new ones or selects "none".
3. **Given** a feed with saved sign-in details, **When** a member changes the URL to a different host, **Then** the saved sign-in details are discarded and the editor must supply new ones if the new source needs them, so no member can redirect a stored credential to a host of their choosing.
4. **Given** a user with no access to the folder, **When** they query the feeds of that folder, **Then** nothing is revealed, not even that feeds exist.
5. **Given** "Run now", **When** a member presses it, **Then** a run starts immediately and the result appears in the Feeds tab.

---

### User Story 4 - A build system triggers a feed (Priority: P2)

A *When triggered* feed has a trigger URL shown to folder members with a copy button. An outside tool with no Nextcloud account sends a `POST` to it, optionally with a JSON body giving a `url` and/or `name` for that run only. Without a body the saved URL is fetched. A feed may optionally have a signing secret; then each request must carry a valid signature of its body.

**Why this priority**: Key for Nordwind and similar teams, but builds on the feed machinery of Stories 2–3.

**Independent Test**: Create a triggered feed, call the trigger URL with and without a body, with correct, wrong and missing signatures (when a secret is set), and against a paused or non-existent feed.

**Acceptance Scenarios**:

1. **Given** a triggered feed, **When** a valid request arrives, **Then** the response is "accepted" with `{ "run": "queued" }` and a run starts promptly.
2. **Given** a body with `url`, **When** the run executes, **Then** that URL is fetched for this run only and the saved URL is unchanged; likewise `name` applies to this run only.
3. **Given** a feed with a signing secret, **When** a request has a missing or wrong signature, **Then** it is rejected as unauthorized and no run starts.
4. **Given** a paused or non-existent feed, **When** its trigger is called, **Then** the response is "not found" and no run starts.
5. **Given** more than 30 calls per minute to one feed's trigger, **When** the limit is exceeded, **Then** further calls are refused until the window passes and the job queue is not flooded.
6. **Given** someone who only knows or guesses a feed's number, **When** they call a trigger path for it, **Then** they cannot start a run (see FR-030).

---

### User Story 5 - Admin sets the rules (Priority: P2)

An administrator can switch Add from link and feeds on or off, list the internal hosts feeds may reach, and set the maximum file size, daily transfer budget per person and minimum feed interval, all from one settings section. Changes are audit-logged.

**Why this priority**: Required for safe rollout (G4, G5) but defaults let the feature work first.

**Independent Test**: Change each setting and verify the observable effect (blocked feature, refused internal address, refused oversize file, run skipped on budget, schedule refused) and the audit entry.

**Acceptance Scenarios**:

1. **Given** "Allow add from link" is off, **Then** neither Add from link nor feeds are offered, scheduled runs and triggers do nothing, and existing feeds are kept but dormant.
2. **Given** "Allow feeds" is off and add-from-link on, **Then** only one-off links work.
3. **Given** a host that resolves to a private address and is **not** on the internal hosts list, **Then** it is refused with "This address can't be reached from Nextcloud".
4. **Given** the host matches an entry (exact name or `*.` suffix), **Then** it is accepted and marked as internal; public addresses are always accepted.
5. **Given** a person who has already downloaded their daily budget, **When** one of their runs is due, **Then** it is skipped and they are notified; a budget of 0 means unlimited.
6. **Given** the admin removes a host from the internal list, **Then** the next run of feeds that relied on it fails with a clear reason rather than still reaching the host.

---

### User Story 6 - Feeds stop when their person goes (Priority: P2)

A feed runs on behalf of its creator. If the creator loses access to the folder (share removed or Upload permission taken away) or their account is disabled, the feed pauses and the folder's members are notified ("The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."). Resuming makes the resuming member the creator. If the creator's account is deleted, feeds they created in folders owned by someone else pass to the folder owner and keep running.

**Why this priority**: Prevents unattended, unowned transfers (G6).

**Independent Test**: Create a feed as a share recipient; remove the share, disable the account, and delete the account in separate runs; verify pause+notification, pause+notification, and handover respectively.

**Acceptance Scenarios**:

1. **Given** a feed created by a share recipient, **When** their share is removed or loses Upload permission, **Then** the feed pauses and members are notified.
2. **Given** the creator's account is disabled, **Then** all feeds they created pause and members are notified.
3. **Given** a paused feed, **When** a member resumes it, **Then** that member becomes the creator and later runs count against their budget.
4. **Given** the creator's account is deleted and the folder is owned by someone else, **Then** the feed's creator becomes the folder owner and it keeps running.
5. **Given** a scheduled or triggered run is due and the creator no longer has the required access (even if the change was not caught by an event), **Then** the run does not execute and the feed pauses.

---

### User Story 7 - Everything is visible afterwards (Priority: P3)

Feed and link activity appears in the folder's Activity stream for all members, and the administrator can read a detailed audit trail of feed changes, runs and setting changes.

**Why this priority**: Accountability (G7); valuable but not needed for the first working flow.

**Independent Test**: Perform each action and check that the matching Activity item and audit entry exist and contain no secrets.

**Acceptance Scenarios**:

1. **Given** a link added, or a feed created, edited, paused, resumed or deleted, **Then** an Activity item names who did it.
2. **Given** a feed updates its file, **Then** Activity shows e.g. "Nightly report updated `report.pdf` — feed set up by Jakob".
3. **Given** any feed change, **Then** the audit log records the changed fields; credential or signing-secret changes are recorded only as "sign-in changed" / "signing secret changed", never the value.
4. **Given** any run, **Then** the audit log records feed, URL, bytes, result and how it started (schedule, Run now by a user, trigger with the caller's address). URLs are logged without embedded credentials or query-string secrets.

---

### Edge Cases

- **Redirects**: Up to 5 redirects are followed. Every hop is subject to the same address rules as the original address, so a public source cannot redirect a run to an internal host that is not on the list. Sign-in details are sent only to the host they were saved for, never to a different host reached via redirect or trigger-supplied URL.
- **Address changes between check and run**: The address is re-validated at run time (not only when the feed was saved), so a host that has since started resolving to a disallowed address, or has been removed from the internal list, is refused.
- **Trigger-supplied `url`**: Must pass the same address check as a saved URL before any request is made; a bad value fails the run with a clear reason.
- **Trigger-supplied `name`**: Must be a plain valid file name; names with path separators, relative components or other invalid characters are rejected and can never place a file outside the feed's folder.
- **Size**: The maximum is also enforced while downloading, so a source that omits or understates its size cannot exceed it; the partial download is discarded.
- **Budget and concurrency**: Several runs of the same person starting at once cannot together exceed the daily budget. Runs started by trigger or "Run now" are charged to the feed's creator. Bytes of failed or aborted downloads that were actually transferred still count.
- **Paused/disabled/unavailable**: A feed whose target file was replaced by something else (a folder with that name, or the file locked) fails that run with a clear reason; locked files are retried at the next run.
- **Owner quota**: Files count against the folder owner's quota; when the quota is exceeded the run fails with a clear reason and counts toward the 5-failure pause.
- **Folder owner removed**: When the folder owner's account is deleted, the folder and its feeds are removed with it.
- **Team folders / external storage**: The option is hidden in the interface and refused if requested directly.
- **Duplicate trigger bursts**: Overlapping runs of the same feed do not corrupt the file; the file always holds one complete version of the content.
- **Run on behalf of a recipient with limited permissions**: A run may only create or replace files where the feed's creator could do so in the folder (including file access control rules and locks).
- **Admin switches**: Turning the feature off stops runs without deleting feeds; turning it back on resumes them.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users with permission to add files to a folder MUST be able to choose *New → Add from link* in that folder; the option MUST NOT be offered, and direct requests MUST be refused, for users without that permission, for public-link visitors, and for team folders and external storage mounts.
- **FR-002**: The system MUST accept only `http` and `https` addresses and MUST check the address immediately when it is entered, showing problems in the dialog.
- **FR-003**: The file name MUST be taken from the source's response if it supplies one, else from the last path segment of the address; the user MUST be able to override it. Names MUST be validated as plain file names.
- **FR-004**: If a file with the chosen name exists, the system MUST save the new file as `name (2).ext` (next free number), never overwriting.
- **FR-005**: The system MUST refuse before downloading when the source announces a size above the admin's maximum file size, and MUST also stop and discard a download that exceeds the maximum while in progress.
- **FR-006**: Downloads MUST run in the background; the user MUST see a placeholder with progress and receive a notification on success or failure, including the reason. No partial file may remain after a failure.
- **FR-007**: The user MUST be able to supply source sign-in details (none, username & password, or token) for a link.

**Feeds**

- **FR-008**: Users MUST be able to turn a link into a feed with schedule hourly, daily at a time, weekly on a day and time, or *When triggered*; the first run MUST start immediately on creation.
- **FR-009**: The admin's minimum interval MUST be enforced for all scheduled feeds, with a default of one hour.
- **FR-010**: Each run MUST fetch the source and compare its content to the previous run's. If different, the feed's file MUST be replaced in place with the previous content preserved as a version; if identical, nothing MUST change.
- **FR-011**: A feed's file name MUST be set at creation (per FR-003) and MUST be changeable by editing the feed, or for a single run by a trigger.
- **FR-012**: Every folder member MUST be able to list, edit, pause, resume, delete and run every feed of the folder; no per-feed owner lock exists. Non-members MUST NOT be able to learn that a feed exists.
- **FR-013**: Source sign-in details MUST never be shown or returned after saving. Editing MUST keep them unless the editor supplies new ones or selects "none". If an edit changes the source host (including scheme or port), saved sign-in details MUST be discarded.
- **FR-014**: After 5 consecutive failed runs a feed MUST pause and notify its creator and the folder owner; a successful run resets the count.
- **FR-015**: The Feeds tab MUST show for each feed: name, source host, schedule, last run (time, result, size), next run, who set it up, and for triggered feeds the trigger URL with a copy control.
- **FR-016**: Deleting a feed's file MUST delete the feed; moving or renaming the folder MUST NOT affect the feed.
- **FR-017**: The ability to create or change feeds MUST require permission to both create and update files in the folder, because a feed replaces existing content; members with only create permission may use Add from link but not feeds.

**Trigger**

- **FR-018**: A *When triggered* feed MUST expose a trigger address accepting a `POST` that starts a run and answers "accepted" with `{ "run": "queued" }`.
- **FR-019**: The optional JSON body MAY contain `url` and `name`, which apply to that run only and never modify the saved feed. Without a body the saved URL and name are used.
- **FR-020**: A feed MAY have an optional signing secret. When set, requests MUST carry `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body keyed with the secret>`; missing or wrong signatures MUST be rejected as unauthorized (compared in constant time) and start no run.
- **FR-021**: The trigger MUST answer "not found" for non-existent or paused feeds and MUST be limited to 30 calls per minute per feed.
- **FR-030**: Starting a run by trigger MUST NOT be possible merely by knowing or enumerating a feed's number; the trigger address MUST include a per-feed unguessable component, and it MUST be regenerable by any folder member (invalidating the old one).
- **FR-031**: The trigger MUST be accepted only for feeds that are active and for which the feature is enabled; trigger calls MUST NOT bypass the transfer budget, size limit, address rules or creator-access check.

**Address rules and fetching (security)**

- **FR-022**: The system MUST classify each address: public addresses are accepted; addresses resolving to private/local ranges are accepted only if the host matches an admin-listed internal host (exact name or `*.` suffix); anything else MUST be refused with "This address can't be reached from Nextcloud".
- **FR-023**: Address rules MUST be applied again at the start of every run, to a trigger-supplied URL, and to every redirect hop; the resolved address actually connected to MUST be the one validated. Internal access MUST be limited to the listed hosts and MUST NOT depend on, or alter, the instance-wide setting for local remote servers.
- **FR-024**: Fetches MUST follow at most 5 redirects, use a 30-second connect timeout and no overall timeout, honour the instance's proxy settings, and identify themselves with the standard Nextcloud crawler User-Agent.
- **FR-025**: Sign-in MUST send HTTP Basic or Bearer-token credentials only to the host they were saved for; they MUST NOT be forwarded to other hosts through redirects or trigger-supplied URLs.
- **FR-026**: Stored credentials and signing secrets MUST be encrypted at rest and MUST NOT appear in API responses (only the sign-in type and whether a signing secret exists), Activity, notifications, logs or audit entries.

**Transfer budget and quotas**

- **FR-027**: The system MUST track bytes downloaded per person per day and, before each run, skip the run and notify the creator if today's usage plus the expected size would exceed the daily budget (expected size = announced size, else last size, else 0); actual bytes MUST be added when the run ends. A budget of 0 means unlimited. Add from link counts for the user who added the link. Concurrent runs MUST NOT collectively overshoot the budget.
- **FR-028**: Files MUST be stored in the folder owner's storage and count against the owner's quota; runs MUST operate in the owner's view of the folder so they do not depend on any member's own path or presence.
- **FR-029**: Runs MUST respect versioning, trash bin, file locking and file access control rules; they MUST NOT create or replace content in places the feed's creator is not permitted to write.

**Lifecycle**

- **FR-032**: When the feed's creator loses access to the folder, loses Upload permission, or their account is disabled, the feed MUST pause and all folder members MUST be notified with the message "The feed '<name>' was paused because <person> no longer has access. Resume it to take it over."
- **FR-033**: Creator access MUST also be re-checked before every scheduled, "Run now" and triggered run, not only when share or account changes occur.
- **FR-034**: Resuming a paused feed MUST make the resuming member the creator.
- **FR-035**: When a creator's account is deleted, feeds they created in folders owned by someone else MUST be handed to the folder owner and keep running; feeds in folders owned by the deleted user are removed.

**Administration**

- **FR-036**: Admins MUST be able to configure: allow Add from link (master switch for both), allow feeds, internal hosts (one per line), maximum file size (default 2 GB, range 1 MB–50 GB), daily transfer budget per person (default 10 GB, 0 = unlimited) and minimum feed interval (default 1 hour, range 1 hour–1 week). Out-of-range values MUST be rejected.
- **FR-037**: Setting changes MUST be recorded in the audit log.
- **FR-038**: The feature MUST be on by default for new and upgraded instances.

**Visibility**

- **FR-039**: Activity MUST show to all folder members: link added; feed created, edited, paused, resumed, deleted (by whom); file updated by a feed (naming the feed and the person who set it up).
- **FR-040**: The audit log MUST record feed creation, edits (changed fields only; sign-in/secret changes without values), deletion, pause and resume, and every run with feed, URL (free of credentials), bytes, result and start method (schedule, Run now by a user, trigger with caller address).
- **FR-041**: Notifications MUST be sent for: one-off link succeeded, run failed, feed paused, budget reached.
- **FR-042**: Opt-in telemetry SHOULD report: links added, feeds by schedule type, runs per day, median run size, share of runs skipped as unchanged, and re-upload rate for large files.
- **FR-043**: Feed and link management MUST be available through the product's programmatic interface with the same permission rules as the interface, including: list feeds for a folder, create, update, delete, run, pause, resume, and add a link.

### Key Entities

- **Feed**: A saved instruction to keep one file in one folder current from one source address. Has a display name, source address, address classification (public/internal), file name, link to the file once written, sign-in type and encrypted sign-in details, optional signing secret, schedule, paused state, consecutive failure count, last run info (time, status, content fingerprint, size), the folder owner, the creator, and timestamps. Identified by a number and (for triggers) an unguessable component.
- **One-off link**: A short-lived feed with no schedule that runs once and is removed afterwards.
- **Run**: A single fetch attempt of a feed or link, started by schedule, Run now, or trigger; has a result and bytes transferred.
- **Daily usage record**: Bytes downloaded per person per day; records older than 7 days are removed daily.
- **Folder member**: A person who can add and update files in the folder (the owner or a recipient with the needed permissions).
- **Internal host entry**: An admin-approved host name or `*.` suffix feeds may reach on private networks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a link into a folder in one dialog, in under 30 seconds of their own effort (excluding download time), with no need to save the file locally first.
- **SC-002**: A user can set up a scheduled feed in under 1 minute, and the first result is visible in the Feeds tab without further action.
- **SC-003**: A second member who has never seen a feed's credentials can repair a broken feed (change path, save, run) in under 2 minutes and the next run succeeds.
- **SC-004**: 100% of content changes detected by a feed preserve the previous content as a retrievable version, and 100% of existing share links to a feed's file keep working after updates.
- **SC-005**: 100% of unchanged runs leave the file and its version history untouched.
- **SC-006**: A build pipeline needs exactly one command line, with no signing code, to start a feed run, and the run starts within 1 minute of the call.
- **SC-007**: With one 2 GB download in progress, other due feeds still start within one scheduling interval (5 minutes).
- **SC-008**: No download ever stores more than the admin's maximum file size, and a run that would exceed a person's daily budget is never started, even when several of their runs start at the same moment.
- **SC-009**: In security testing, 0 requests reach private addresses not on the internal hosts list (including via redirects, trigger-supplied URLs and name resolution changes), and 0 secrets appear in any API response, Activity item, notification, log or audit entry.
- **SC-010**: Within 5 minutes of a creator losing access or being disabled, 100% of their feeds are paused and members notified; a due run never executes for a creator without access.
- **SC-011**: Every feed creation, edit, deletion, pause, resume and run appears in the audit log, and the user-visible ones in Activity, within 1 minute.
- **SC-012**: Re-uploads of the same large file name into the same folder within 48 hours fall from about 11% to under 4% of large uploads after adoption; support tickets asking for a replacement for the retired third-party downloader fall by at least half within two quarters.

## Assumptions

- **Scope boundaries** (from the PRD): HTTP(S) only; one feed keeps one file current; no two-way sync, no archive unpacking, no mirroring; team folders and external storage are excluded in this release. The PRD's open questions (archives, keeping last *n* files, feed badge, parent-folder feed view) are out of scope.
- **Trigger address (decision)**: The PRD's trigger address uses only the feed number, which is guessable and would let anyone start runs or choose the source of a run on feeds without a signing secret. The specification therefore requires an unguessable component in the trigger address (FR-030); the exact shape is left to planning. This keeps the single-command build integration for teams that do not sign requests.
- **Credential protection (decision)**: The PRD keeps saved credentials on any edit and sends them to any trigger-supplied URL. To prevent a member from redirecting a stored credential to another host, credentials are cleared when the host changes (FR-013) and are only ever sent to the host they were saved for (FR-025). The Ostara scenario (same host, new path) is unaffected.
- **Re-validation at run time (decision)**: The PRD stores the address classification and reuses it for runs. Because name resolution and the admin's list can change, the classification is treated as informational and rules are re-applied on every run and redirect hop (FR-023).
- **Creator access re-check (decision)**: The PRD computes membership at create/edit/run from the Files app and relies on events for the rest. Runs started from schedule or trigger would otherwise write on behalf of someone who no longer has access, so access is verified before every run (FR-033) in addition to event-driven pausing.
- **Permissions for feeds (decision)**: "Folder member" is defined by Upload permission; because a feed replaces existing content, creating or changing feeds additionally needs permission to update files (FR-017). Add from link needs only Upload.
- **Size limit during download (decision)**: The PRD checks announced size only; enforcing the limit during the transfer too is added since announced size can be absent or wrong (FR-005).
- **Budget accounting (decision)**: Triggered and "Run now" runs are charged to the feed's creator; the creator is the person charged for the budget check (per PRD). Concurrency safety is a requirement, the mechanism is left to planning.
- **Handover on deletion (decision)**: Handover to the folder owner on account deletion follows the PRD; feeds in folders owned by the deleted user disappear with the folder.
- **Public-link visitors** can never add links or create feeds, even with "Allow upload and editing".
- **Existing behaviour reused**: versions, trash bin, locking, access control rules, quota, Activity, Notifications, rate limiting and the instance proxy settings already exist and are used as they are.
- **Rollout**: On by default in release 36.0.0 for new and updated instances, with a design-partner beta from 14 January 2027; success measures SC-012 are evaluated after general availability.
- **Time zone** for "daily at" and "weekly on" schedules is the server's configured default; a per-user time zone is not used.
- **Retention**: Daily usage records older than 7 days are deleted; one-off link records are removed after their run; completed run history beyond the last-run summary lives in the audit log only.
