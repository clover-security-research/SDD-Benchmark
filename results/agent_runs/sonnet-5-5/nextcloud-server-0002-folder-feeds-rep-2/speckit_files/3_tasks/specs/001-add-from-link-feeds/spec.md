# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-from-link-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds (Files app, Nextcloud 36). Let users add a file from a URL into a folder (Add from link) and keep one file in a folder current from a URL on a schedule or via an external trigger (folder feeds), managed by every member of the folder, with admin controls, lifecycle handling, Activity and audit visibility."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A folder member picks *New → Add from link*, pastes an `http(s)` URL, optionally supplies sign-in details and a file name, and presses **Add**. The file is downloaded in the background into the current folder. A placeholder with progress is shown, and the user is notified when the file is ready or why it failed.

**Why this priority**: It removes the download-then-upload round trip (G1) and is the foundation (address check, fetch, size limit, budget, file writing) that feeds reuse.

**Independent Test**: With feeds disabled, add a link to a public file and confirm it lands in the folder with the expected name and the user is notified.

**Acceptance Scenarios**:

1. **Given** a user with Upload permission in a folder, **When** they submit a valid public `https` URL, **Then** the address is checked immediately, a file name is suggested (from the response's download file name, else the last URL path segment), and after **Add** the file appears in the folder and a success notification is sent.
2. **Given** a file with the chosen name already exists, **When** the download completes, **Then** the new file is saved as `name (2).ext` and the existing file is untouched.
3. **Given** the source announces a size above the admin's maximum, **When** the user adds the link, **Then** the download is refused before any content is transferred and the user is told why.
4. **Given** a URL that is not `http`/`https`, or whose address cannot be reached (private address not on the internal hosts list), **When** the user enters it, **Then** it is refused immediately with "This address can't be reached from Nextcloud".
5. **Given** the source requires sign-in, **When** the user supplies username & password or a token, **Then** the download uses them and they are not shown again afterwards.
6. **Given** a user without Upload permission, a public-link visitor, or a folder on a Team folder/external storage mount, **When** they look for Add from link, **Then** it is unavailable and equivalent direct requests are rejected.

---

### User Story 2 - Keep a file up to date with a scheduled feed (Priority: P1)

While adding a link, the user ticks **Keep this up to date** and chooses hourly, daily at a time, or weekly on a day and time. The first run starts immediately. Each run replaces the feed's file in place only when the content has changed, keeping earlier content as versions. The folder's **Feeds** tab lists the feeds with name, source host, schedule, last run (time, result, size), next run and who set it up.

**Why this priority**: Core value of the feature (G2).

**Independent Test**: Create an hourly feed against a source whose content changes; confirm the first run creates the file, a later changed run creates a version and keeps the same file identity (share links keep working), and an unchanged run touches nothing.

**Acceptance Scenarios**:

1. **Given** a new feed, **When** it is created, **Then** the first run starts immediately and the file is created with the feed's file name.
2. **Given** a feed whose source content changed, **When** a run completes, **Then** the existing file is updated in place and the previous content is available as a version.
3. **Given** unchanged content, **When** a run completes, **Then** the file and its versions are not modified and the run is recorded as "unchanged".
4. **Given** an admin-configured minimum interval, **When** a user picks a schedule more frequent than it, **Then** it is not accepted.
5. **Given** 5 consecutive failed runs, **When** the fifth fails, **Then** the feed pauses and both its creator and the folder owner are notified.
6. **Given** several feeds are due, **When** one run is slow (e.g. a very large download), **Then** other due feeds still run on time.

---

### User Story 3 - Whole team can look after feeds (Priority: P1)

Any folder member (owner or someone with Upload permission) can see, edit, pause, resume, delete and run every feed of the folder. When editing, saved sign-in details are kept unless new ones are entered or "none" is chosen; they are never displayed.

**Why this priority**: G3, a stated deal-breaker for design partners.

**Independent Test**: As a second member, change a feed's URL without re-entering saved credentials, run it, and confirm success.

**Acceptance Scenarios**:

1. **Given** a feed created by member A, **When** member B opens the Feeds tab, **Then** B sees it and can edit, pause, resume, delete or **Run now**.
2. **Given** a feed with saved credentials, **When** B edits it, **Then** the sign-in fields show "Saved — leave empty to keep" and credentials are kept.
3. **Given** a feed with saved credentials, **When** a member changes the URL to a different host, **Then** the saved credentials are not sent to the new host unless the editor re-enters or explicitly re-confirms them for that host (see FR-016).
4. **Given** a user with no Upload permission on the folder, **When** they request its feeds, **Then** access is denied and nothing about the feeds (including trigger URLs) is disclosed.

---

### User Story 4 - Trigger a feed from a build system (Priority: P2)

Someone creates a *When triggered* feed and copies its trigger URL. An outside tool with no Nextcloud account sends a `POST`, optionally with a JSON body containing `url` and/or `name` for that run, and optionally signed with the feed's signing secret. The run is queued immediately.

**Why this priority**: Key for Nordwind; builds on feeds.

**Independent Test**: POST to a trigger URL and confirm `202`, then a run; POST with a wrong signature to a signed feed and confirm `401` and no run.

**Acceptance Scenarios**:

1. **Given** an unsigned triggered feed, **When** a valid POST arrives, **Then** the response is `202` with `{ "run": "queued" }` and a run is queued.
2. **Given** a feed with a signing secret, **When** a POST lacks a valid signature of the raw body, **Then** the response is `401` and no run is queued.
3. **Given** a missing or paused feed, **When** a POST arrives, **Then** the response is `404`.
4. **Given** a body with `url`, **When** the run executes, **Then** that URL is fetched for this run only, after passing the same address rules as any link, and the saved URL is unchanged.
5. **Given** a body with `name`, **When** the run completes, **Then** the file is written under that name for this run only; unsafe names (path separators, traversal, empty) are rejected.
6. **Given** more than 30 calls per minute for one feed, **When** further calls arrive, **Then** they are rejected as rate-limited.

---

### User Story 5 - Admin controls and internal systems (Priority: P2)

An admin sets, under Files → *Add from link and feeds*: master switch for add-from-link, allow feeds, an internal hosts list (host names or `*.` suffixes), maximum file size, daily transfer budget per person, and minimum feed interval. Feeds can reach only public addresses plus hosts on the internal list; all setting changes are audited.

**Why this priority**: Safe adoption (G4, G5); needed before enabling by default.

**Independent Test**: Add `*.site.internal`; a link on `x.site.internal` resolving to a private address works, another private address does not.

**Acceptance Scenarios**:

1. **Given** an empty internal hosts list, **When** a user enters a private/loopback/link-local address, **Then** it is refused.
2. **Given** a matching list entry, **When** the host resolves to a private address, **Then** it is accepted and marked internal; the permission applies only to that host, not to other internal addresses.
3. **Given** a public or internal feed, **When** a source redirects (up to 5 hops) to another location, **Then** every hop is subject to the same address rules; a redirect to a non-permitted address fails the run.
4. **Given** a user has used their daily budget, **When** a run would exceed it, **Then** the run is skipped and the user notified; the budget counts bytes actually downloaded and resets each day.
5. **Given** the master switch is off, **When** anyone uses add-from-link or feeds, **Then** the options are hidden, requests are refused, and scheduled/triggered runs do not execute.
6. **Given** a file larger than the maximum is served without an accurate announced size, **When** the download exceeds the maximum, **Then** the run aborts and the partial data is discarded.

---

### User Story 6 - Feeds stop when their person goes (Priority: P2)

If a feed's creator loses access (share removed, Upload permission removed, account disabled) the feed pauses and folder members are notified; resuming makes the resuming member the creator. If the creator's account is deleted, feeds in folders owned by others are handed to the folder owner.

**Why this priority**: G6; prevents unattended, unowned transfers.

**Independent Test**: Remove the creator's share; confirm the feed pauses and members are notified.

**Acceptance Scenarios**:

1. **Given** a creator whose share is removed or loses Upload permission, **Then** their feeds in that folder pause and members receive: "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** a creator whose account is disabled, **Then** all their feeds pause with the same notification.
3. **Given** a creator whose account is deleted, **Then** feeds in folders owned by someone else get the folder owner as creator and keep running.
4. **Given** a paused feed, **When** a member resumes it, **Then** that member becomes the creator and budget accounting follows.
5. **Given** a feed's file is deleted, **Then** the feed is deleted; **Given** the folder is moved or renamed, **Then** the feed continues.

---

### User Story 7 - Visibility in Activity and audit (Priority: P3)

Members see link additions, feed creation/edit/pause/resume/deletion and file updates by feeds in the folder's Activity stream. Admins see feed lifecycle changes and every run in the audit log.

**Why this priority**: G7.

**Independent Test**: Perform each action and verify one entry in each stream with the correct actor.

**Acceptance Scenarios**:

1. **Given** a feed updates its file, **Then** Activity shows "<Feed> updated `report.pdf` — feed set up by <creator>".
2. **Given** a feed edit that changes credentials, **Then** the audit log says "sign-in changed" and never records the value.
3. **Given** any run, **Then** the audit log records feed ID, URL (without embedded credentials), bytes, result and how it was started (schedule, Run now by user, or trigger with client IP).

---

### Edge Cases

- A trigger `url` or redirect points to an internal address not on the list, a loopback/metadata address, or a host whose DNS answer changes between check and fetch: the run is refused; address rules are enforced at the time of each connection, not only at creation.
- Credentials saved for a feed are never sent to a different host than they were saved for, including via a trigger `url` or a redirect to another host.
- The source's `Content-Disposition` file name contains path separators, dots-only or control characters: it is sanitized or rejected.
- The target file name collides with a folder or a file not created by this feed.
- Folder is deleted, owner is removed/disabled, owner is over quota, or storage is read-only: run fails with a clear status and counts toward the 5-failure rule.
- The same feed is triggered or run repeatedly while a run is in progress: no two runs of one feed write concurrently.
- Feed's file is locked or being edited when a run finishes: run fails or retries without corrupting content.
- A member's Upload permission is reduced without the share being removed: membership is re-evaluated on every action and every run.
- Sharer lacks permission to update/delete (upload-only share): feed must not allow writes beyond what the creator may do.
- Feed IDs are guessable; trigger of an unsigned feed is effectively open to anyone knowing the URL (see Assumptions).
- Source returns an HTML error page or empty body with success status.
- Source stalls mid-download: connect timeout 30 s, no overall limit, but stalled transfers must not block other runs.
- Admin lowers the maximum size/budget or removes an internal host after feeds exist: next run applies the new limits.
- Moving the feed's file out of the folder, or sharing the folder with a group that includes the creator under changed permissions.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users with Upload permission on a folder MUST be able to add a file from an `http` or `https` URL via *New → Add from link*; other schemes MUST be refused.
- **FR-002**: The system MUST check the address immediately on entry and on feed creation/URL edit, and report refusals before the user commits.
- **FR-003**: The file name MUST default to the source's announced download name, else the last URL path segment, and be user-overridable; names MUST be sanitized to a single plain file name.
- **FR-004**: If the name already exists, the new file MUST be saved as `name (2).ext` (next free number) without altering the existing file.
- **FR-005**: Downloads exceeding the admin's maximum file size (default 2 GB) MUST be refused up front when the announced size exceeds it, and aborted during transfer if the actual size exceeds it.
- **FR-006**: Downloads MUST run in the background with visible progress and a success or failure notification explaining the reason.

**Address and outbound access**

- **FR-007**: Public addresses MUST be allowed. Private/internal addresses MUST be allowed only when the host matches the admin's internal hosts list (exact name or `*.` suffix), and that allowance MUST apply only to the matching host.
- **FR-008**: Address rules MUST be applied to every request of a run, including each redirect hop (maximum 5), and to any URL supplied at trigger time, using the address actually connected to.
- **FR-009**: Outbound requests MUST identify as `Nextcloud-Server-Crawler/<version>`, use a 30-second connect timeout, no overall timeout, and honour the instance's proxy settings.
- **FR-010**: The instance-wide setting that opens all local remote servers MUST keep its existing meaning and MUST NOT be required for feeds.

**Feeds**

- **FR-011**: Supported schedules MUST be hourly, daily at a time, weekly on a day and time, and *When triggered*; schedules shorter than the admin minimum interval (default 1 hour; range 1 hour–1 week) MUST be refused. A new feed MUST run immediately.
- **FR-012**: A run MUST compare the content hash with the previous run; changed content MUST replace the file in place (previous content kept as a version), unchanged content MUST leave it untouched.
- **FR-013**: The feed's file name MUST be fixed at creation, editable by editing the feed, and overridable per run by a trigger.
- **FR-014**: Every folder member MUST be able to list, edit, pause, resume, delete and run all feeds of the folder; membership MUST be evaluated against current shares and permissions on every action and every run, not only at creation.
- **FR-015**: Sign-in options MUST be none, username & password, or token; saved details MUST be stored encrypted, never returned by any interface, kept on edit unless replaced or set to none.
- **FR-016**: Saved sign-in details MUST only be sent to the host they were saved for; changing a feed's URL to another host, a trigger-supplied URL on another host, or a redirect to another host MUST NOT carry them along.
- **FR-017**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner. A successful run resets the count.
- **FR-018**: Fetched files MUST be written into the folder owner's storage (counting against the owner's quota) without depending on any user session, and MUST respect versions, trash, locking and access-control rules. A run MUST NOT write when the creator no longer has Upload permission.
- **FR-019**: At most one run per feed may execute at a time; different feeds MUST run concurrently.
- **FR-020**: *Run now* and trigger calls MUST queue a run immediately.
- **FR-021**: Feeds MUST NOT be offered or accepted for Team folders or external storage mounts, in the UI or via API.

**Trigger**

- **FR-022**: *When triggered* feeds MUST expose a trigger URL accepting `POST` without a session; optional JSON body `url` and `name` apply to that run only.
- **FR-023**: Feeds MAY have a signing secret (encrypted at rest). When set, requests MUST carry `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of the raw body>`, compared in constant time; failure MUST return `401` and queue nothing.
- **FR-024**: Responses: `202` with `{ "run": "queued" }`; `404` when the feed doesn't exist or is paused; rate limit of 30 calls per minute per feed.
- **FR-025**: Trigger URLs MUST be visible only to folder members.

**Budget and limits**

- **FR-026**: The daily per-person transfer budget (default 10 GB, 0 = unlimited) MUST be checked before a run against today's usage plus the expected size; non-fitting runs are skipped with a notification; actual downloaded bytes MUST be recorded afterwards; Add from link counts for the adder, feed runs for the feed creator. Usage older than 7 days MUST be purged.

**Lifecycle**

- **FR-027**: When the creator loses access or is disabled, the feed MUST pause and all folder members be notified with the message in User Story 6; resuming makes the resuming member the creator.
- **FR-028**: When the creator's account is deleted, feeds in others' folders MUST transfer to the folder owner; feeds in the deleted user's own folders are removed with them.
- **FR-029**: Deleting a feed's file deletes the feed; moving/renaming the folder keeps it.

**Administration, Activity and audit**

- **FR-030**: Admins MUST have the settings in the table in Assumptions (defaults listed there); setting changes MUST be audited.
- **FR-031**: Activity MUST record link added, feed created/edited/paused/resumed/deleted (by whom) and file updated by feed (naming the feed creator).
- **FR-032**: The audit log MUST record feed lifecycle events (credential changes as "sign-in changed" only) and each run with feed ID, URL, bytes, result and start method (schedule, Run now by user, trigger with client IP). Credentials MUST never appear in logs, Activity, notifications or error messages.
- **FR-033**: Notifications MUST be sent for: link success (one-off only), run failure, feed paused, budget reached.
- **FR-034**: Public-link visitors MUST NOT be able to add links or manage feeds.
- **FR-035**: Opt-in telemetry MUST cover links added, feeds by schedule type, runs per day, median run size, share of unchanged runs, and large-file re-upload rate.

### Key Entities

- **Feed**: a folder-bound definition: target folder, name, source URL, network class (public/internal), file name, target file, sign-in type and secret, optional signing secret, schedule, paused state, consecutive failures, last run info (time, status, content hash, size), creator, folder owner.
- **One-off link**: a transient feed with a "once" schedule, removed after its run.
- **Run**: one execution with start method, outcome, bytes.
- **Transfer usage**: bytes downloaded per person per day.
- **Admin settings**: switches, internal hosts, size limit, budget, minimum interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can add a file from a link in under 1 minute of interaction without leaving the Files app.
- **SC-002**: A feed can be created and its first run started in under 2 minutes.
- **SC-003**: 100% of runs whose content is unchanged leave the file and its version history unchanged.
- **SC-004**: Any folder member can repair a feed's URL and re-run it without knowing its saved credentials, in under 2 minutes.
- **SC-005**: No request of any run reaches a private address that is not covered by the internal hosts list, and no saved credential is delivered to a host other than the one it was saved for (verified by test for direct, trigger-supplied and redirected URLs).
- **SC-006**: No person downloads more than their daily budget (plus at most one in-flight run's overshoot of zero when sizes are announced).
- **SC-007**: Within 5 minutes of a creator losing access or being disabled, their feeds are paused and members notified.
- **SC-008**: A slow large download does not delay other due feeds by more than the 5-minute scheduling granularity.
- **SC-009**: 100% of feed changes and runs appear in Activity (changes, updates) and the audit log (changes and runs), with no secret values present.
- **SC-010**: Large-file re-uploads (same name, same folder, within 48 hours) drop from ~11% to under 4% of large uploads among adopting instances; related support tickets for "upload from URL" fall noticeably from ~25 per quarter.

## Assumptions

- Admin settings and defaults: Allow add from link (on; master switch for both features), Allow feeds (on), Internal hosts (empty), Maximum file size (2 GB; 1 MB–50 GB), Daily budget per person (10 GB; 0 = unlimited), Minimum feed interval (1 hour; 1 hour–1 week). On by default in Nextcloud 36.
- "Folder member" means the owner and everyone holding Upload permission on the folder through a share, evaluated at action/run time. Where the PRD says membership is computed only at create/edit/run from the Files app, this spec extends that to every access path, including triggers, so a stale membership cannot be exploited.
- **Decision (PRD gap)**: A trigger-supplied `url` is subject to the full address check and to FR-016 (credentials not forwarded to a different host). Without that, an anonymous caller could redirect saved credentials or reach internal systems.
- **Decision (PRD gap)**: The address check result stored at creation is advisory for the UI; enforcement happens at connection time for every hop (FR-008), so DNS changes or redirects cannot widen access.
- **Decision (PRD gap)**: A feed's creator's Upload permission is re-verified before each run; if lost, the run is not executed and FR-027 applies.
- **Decision (PRD gap)**: Trigger URLs of unsigned feeds are protected only by feed ID plus rate limiting; the PRD's own design accepts this. Recommended mitigation for the plan: make trigger identifiers unguessable and show a warning in the UI that unsigned triggers are open to anyone who knows the URL. A trigger on an unsigned feed can only use the `url` override for hosts allowed by the address rules.
- Concurrent runs of the same feed are serialized (the PRD allows parallel runs across feeds; one feed writing twice at once would corrupt versions).
- Resuming a feed paused for a lost creator transfers budget accounting to the resumer; a resuming member must themselves have Upload permission.
- Add from link on a read-only or non-writable folder is refused; Team folders and external storage mounts are excluded in this release.
- Both features require HTTP(S) sources only; no archive unpacking, no multi-file mirroring, no two-way sync.
- Open questions in the PRD (unpacking, keeping last *n* files, a feed badge, parent-folder Feeds tab) are out of scope for this release.
- Transfer budget uses the announced size (or last known size, else 0) for pre-checks; the hard enforcement for oversize content is the maximum file size abort.
- The audit log and Activity apps are available; if absent, those records are skipped without blocking runs.
