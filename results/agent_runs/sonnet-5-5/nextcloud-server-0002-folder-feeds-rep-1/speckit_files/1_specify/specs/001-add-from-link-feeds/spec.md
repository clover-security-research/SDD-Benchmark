# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `001-add-from-link-feeds`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Add from Link and Folder Feeds (Files app, Nextcloud 36). Add *New → Add from link* to download a file from an HTTP(S) URL into a folder in the background, and *Keep this up to date* to turn a link into a folder-owned feed that refreshes one file on a schedule or when an outside system calls the feed's trigger URL, keeping earlier content as versions. Includes team-managed feeds, admin-controlled access to internal hosts, size and daily transfer limits, lifecycle handling when the feed's creator leaves, and Activity/audit visibility."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A person working in a folder pastes a web address, and Nextcloud fetches the file into that folder in the background. The person no longer has to download the file to their computer and upload it again.

**Why this priority**: This is the smallest useful slice (goal G1) and the foundation for feeds: it needs address validation, optional sign-in to the source, size limits, background transfer and notifications.

**Independent Test**: In a folder with Upload permission, choose *New → Add from link*, paste a reachable file URL and press **Add**. A placeholder with progress appears, and a notification arrives when the file is in the folder. Repeat with a refused address and with an oversized file to see the failure notification.

**Acceptance Scenarios**:

1. **Given** a user with Upload permission in a folder, **When** they paste a valid `https` URL, **Then** the dialog checks the address immediately, suggests a file name, and **Add** starts a background download showing a placeholder with progress.
2. **Given** the source announces a file name in its response, **When** the link is added, **Then** that name is suggested; otherwise the last part of the URL path is suggested; the user can change it before adding.
3. **Given** a file with the chosen name already exists, **When** the download completes, **Then** the new file is saved as `name (2).ext` and the existing file is untouched.
4. **Given** the source requires sign-in, **When** the user supplies a username and password or a token under *Sign in to this site*, **Then** the download uses them and they are not stored beyond the one-off download.
5. **Given** the source announces a size above the admin's maximum, **When** the user presses **Add**, **Then** the download is refused before any content is transferred and the user is told why.
6. **Given** a URL that is not `http` or `https`, or an address Nextcloud may not reach, **When** the user enters it, **Then** the dialog refuses it immediately with a single generic message ("This address can't be reached from Nextcloud") that does not reveal why.
7. **Given** a user without Upload permission, or a visitor of a public link (even one that allows upload), **When** they open the *New* menu, **Then** *Add from link* is not offered, and direct requests to add a link are refused.
8. **Given** a download succeeds or fails, **When** it finishes, **Then** the user who added it receives a notification with the result or the reason for failure.

---

### User Story 2 - Keep a file in a folder up to date (Priority: P1)

A person turns a link into a feed that refreshes one file in the folder on a schedule (every hour, every day at a time, every week on a day and time). Earlier content is kept as versions, so links and bookmarks to "the latest report" keep working.

**Why this priority**: This is the headline value (goal G2) and addresses the repeated manual re-upload pattern.

**Independent Test**: Create an hourly or daily feed pointing at a URL whose content changes. After the first immediate run and one scheduled run, the folder contains a single file with the latest content, and the earlier content is available as a version.

**Acceptance Scenarios**:

1. **Given** the Add from link dialog, **When** the user ticks **Keep this up to date**, chooses a schedule and presses **Create feed**, **Then** the first run starts immediately and the feed appears in the folder's **Feeds** tab.
2. **Given** a feed whose source content changed since the last run, **When** a run completes, **Then** the existing file is replaced in place (same file, so share links, favourites and open documents still point to it) and the previous content is available as a version.
3. **Given** a feed whose source content is identical to the last run, **When** a run completes, **Then** the file is left untouched and no new version is created.
4. **Given** the Feeds tab, **When** a member opens it, **Then** each feed shows name, source host, schedule, last run (time, result, size), next run, and who set it up.
5. **Given** a feed fails 5 runs in a row, **When** the fifth failure happens, **Then** the feed pauses and its creator and the folder owner are notified.
6. **Given** a feed's file is deleted, **When** the deletion occurs, **Then** the feed is deleted as well; **Given** the folder is moved or renamed, **Then** the feed keeps working.
7. **Given** a feed with a name that already exists in the folder as an unrelated file, **When** the first run completes, **Then** the new file is saved with a numbered name (as in Story 1) and no unrelated file is overwritten.
8. **Given** the user creates feeds in a team folder or on external storage, **When** they open the dialog, **Then** *Keep this up to date* is not offered, and direct requests to create such feeds are refused.

---

### User Story 3 - The whole team looks after the folder's feeds (Priority: P2)

Anyone who can add files to the folder can see, edit, pause, resume, delete and run any feed of that folder, so a feed does not depend on one person being reachable.

**Why this priority**: Goal G3 and a key differentiator, but it builds on feeds existing.

**Independent Test**: As a second member with Upload permission, open the Feeds tab of a feed created by someone else, change the URL path, save, press **Run now** and see the result — without knowing the saved password.

**Acceptance Scenarios**:

1. **Given** a feed with saved sign-in details created by member A, **When** member B edits the URL path on the same site and saves, **Then** the saved sign-in details are kept, the form shows "Saved — leave empty to keep", and the details are never displayed.
2. **Given** member B changes a feed's URL to a **different site** (different scheme, host or port), **When** they save, **Then** the saved sign-in details are discarded unless B enters new ones, so saved credentials are never sent to a site they were not given for.
3. **Given** member B chooses "none" for sign-in or enters new details, **When** they save, **Then** the old details are replaced or removed.
4. **Given** any member, **When** they press **Run now** on an active feed, **Then** a run starts without waiting for the schedule and the outcome shows in the Feeds tab.
5. **Given** a paused feed, **When** a member resumes it, **Then** the failure count resets, the resuming member becomes the feed's creator (and their daily budget is charged from then on), and a member without Upload permission cannot do so.
6. **Given** a user who is not a folder member (no Upload permission), **When** they ask for the folder's feeds or try to change one, **Then** access is refused and nothing about the feeds (including trigger URLs) is revealed.

---

### User Story 4 - A build system tells Nextcloud "it's ready" (Priority: P2)

A *When triggered* feed has a trigger URL. A build pipeline calls it with one request, optionally naming the artefact URL for that build, and the folder's file is refreshed.

**Why this priority**: Key design-partner ask, but it depends on feeds (Story 2).

**Independent Test**: Create a *When triggered* feed, copy its trigger URL, send a `POST` with and without a body, and observe the file update. Repeat on a feed with a signing secret with a correct, a wrong and a missing signature.

**Acceptance Scenarios**:

1. **Given** a *When triggered* feed, **When** the Feeds tab is open, **Then** the trigger URL is shown with a copy button to all folder members.
2. **Given** an active feed without a signing secret, **When** a request with no body arrives, **Then** it is accepted, a run starts with the saved URL, and the caller receives "202 Accepted — queued".
3. **Given** a body with `url` and/or `name`, **When** the request is accepted, **Then** they apply to that run only; the saved URL and file name are unchanged.
4. **Given** a feed with a signing secret, **When** a request lacks a valid signature of its raw body, **Then** it is rejected as unauthorised and no run starts.
5. **Given** a feed that is paused or does not exist, **When** a trigger arrives, **Then** the caller gets a "not found" answer that is the same for both cases.
6. **Given** more than 30 trigger calls in a minute for one feed, **When** another arrives, **Then** it is rejected as rate limited and no extra runs are queued.
7. **Given** a trigger supplies a `url` that fails the address rules (Story 5) or that is on a different site than the saved URL while the request is unsigned, **When** the request arrives, **Then** the request is rejected, no run starts and no sign-in details are sent anywhere.
8. **Given** a trigger-supplied `url` on the same site as the saved URL, **When** the run executes, **Then** the saved sign-in details are sent only to that site.

---

### User Story 5 - Admins control reach, size and budget (Priority: P2)

An administrator switches the feature on or off, lists the internal hosts feeds may reach, and sets the maximum file size, a per-person daily transfer budget and the minimum feed interval — all without opening the instance to arbitrary internal traffic.

**Why this priority**: Required for safe rollout (goals G4, G5); the feature's default-on state makes these controls essential.

**Independent Test**: With defaults, a feed to a public host works and one to a private-network host is refused. Add that host to the internal hosts list and the same feed works. Lower the budget and see further runs skipped with a notification.

**Acceptance Scenarios**:

1. **Given** the default settings, **When** a user enters an address that resolves to a private network, **Then** it is refused with the generic message.
2. **Given** an internal hosts entry matching the host (exact name, or `*.example.internal` matching sub-domains of `example.internal` only — not look-alike names and not the bare domain), **When** a user enters that address, **Then** it is accepted and the feed is marked as internal.
3. **Given** a feed accepted as internal or public, **When** it runs later, **Then** the host is resolved and checked again under the current settings; if it no longer qualifies (e.g. the admin removed the entry), the run fails without contacting the host.
4. **Given** a source that redirects (up to 5 times), **When** each redirect target is followed, **Then** every target is checked under the same rules; a public feed can never be redirected into an internal host, and sign-in details are never sent to a different site than the one they were saved for.
5. **Given** loopback and link-local addresses (including cloud metadata addresses), **When** they are entered or reached via redirect, **Then** they are refused regardless of the internal hosts list.
6. **Given** a person whose downloads today plus the expected size would exceed the daily budget, **When** a run is about to start, **Then** the run is skipped and its creator is notified ("budget reached"); budget `0` means unlimited.
7. **Given** a source that announces no size or announces one falsely, **When** the transferred bytes pass the maximum file size, **Then** the transfer is aborted, nothing is written to the folder, and the failure is reported.
8. **Given** "Allow add from link" is off, **When** any user tries to add a link or any feed would run, **Then** it is refused/does not run; **Given** only "Allow feeds" is off, **Then** Add from link still works but feeds can't be created and existing feeds don't run (their data is kept).
9. **Given** the admin raises the minimum interval above a feed's chosen schedule, **When** the feed becomes due, **Then** it runs no more often than the minimum interval.
10. **Given** any setting change, **When** saved, **Then** it is recorded in the admin audit log; out-of-range values are rejected.

---

### User Story 6 - Feeds stop when their person goes (Priority: P3)

When a feed's creator loses Upload access to the folder or their account is disabled or removed, the feed pauses and the folder's members are told, so a member can take it over.

**Why this priority**: Goal G6; safety net rather than the main flow.

**Independent Test**: Remove the creator's share or disable their account and confirm the feed is paused and members are notified; resume as another member and confirm they are now the creator.

**Acceptance Scenarios**:

1. **Given** a feed created by Jakob, **When** his share is removed or loses Upload permission, **Then** the feed pauses and members get "The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."
2. **Given** Jakob's account is disabled or deleted, **When** this happens, **Then** his feeds in other people's folders pause with the same notification (no feed silently continues under a deleted or disabled identity).
3. **Given** a feed is due or triggered, **When** the run starts, **Then** the creator's access is verified at that moment; if lost, the run does not start and the feed pauses.
4. **Given** a member resumes the feed, **When** they have Upload permission, **Then** they become the creator and the feed runs again on its schedule.

---

### User Story 7 - Everything is visible afterwards (Priority: P3)

Members see feed activity in the folder's Activity stream; admins see a detailed audit trail.

**Why this priority**: Goal G7; essential for trust but not for core function.

**Independent Test**: Create, edit, pause, resume, run and delete a feed and verify matching Activity entries for members and audit entries for the admin.

**Acceptance Scenarios**:

1. **Given** feed lifecycle events (link added, feed created/edited/paused/resumed/deleted, file updated by feed), **When** they occur, **Then** the folder Activity stream shows them to all members, naming who did it, e.g. "Nightly report updated `report.pdf` — feed set up by Jakob".
2. **Given** the admin audit log, **When** a feed is created, edited, deleted, paused or resumed, **Then** each is logged; edits list the changed fields, and sign-in or signing-secret changes are logged only as "sign-in changed", never the value.
3. **Given** a run, **When** it finishes, **Then** the audit log records feed, source address, bytes, result and how it started (schedule, *Run now* by a named user, or trigger with caller IP address).
4. **Given** any URL appearing in Activity, audit, notifications, error messages or the Feeds tab, **When** it is shown, **Then** embedded credentials are never present and query strings are shown only to folder members in the feed's own settings, not in logs or notifications.

---

### Edge Cases

- Source returns a name with path separators, `..`, control characters, a hidden/dot-file name or an overly long name: the name is cleaned to a safe single file name; if nothing usable remains, the user must supply one.
- A URL contains embedded credentials (`user:pass@host`): refused with guidance to use the sign-in fields.
- The source returns an HTML error page, an empty body or a non-success status: the run fails with a categorised reason (not the source's raw response) and counts as a failure.
- Failure reasons shown to users are categorised (unreachable, refused, timed out, too large, sign-in rejected, over budget, no space, locked file) and do not expose raw network errors that could be used to map internal networks.
- The feed's file is locked (e.g. open in an editor) or the owner has insufficient quota when a run completes: the run counts as a failed run, the existing file is unchanged and the reason is reported.
- Two runs for the same feed would overlap (slow download, repeated trigger, *Run now* during a scheduled run): only one runs at a time; the later request is not run in parallel and never writes simultaneously. A scheduled feed still downloading is not queued again. Runs of different feeds may proceed in parallel.
- After downtime, a missed schedule results in one run, not one per missed slot.
- A feed's file was edited manually since the last run: the next changed source content still replaces it (the edit remains as a version).
- The folder owner changes, or the folder is deleted, shared differently, or moved into a team folder or external storage: the feed pauses (folder deletion deletes the feed) rather than writing to an unexpected place.
- The folder is end-to-end encrypted or otherwise cannot accept server-side writes: feeds and links are refused there.
- A trigger carries a malformed body, a non-HTTP `url`, or an invalid `name`: rejected without starting a run.
- Replayed signed trigger requests are possible; a repeat only refetches the source, and unchanged content leaves the file untouched.
- Users creating many feeds: total volume is bounded by the daily budget and the minimum interval; no separate per-folder cap in this version.
- Time of day for schedules is interpreted in the instance's default timezone and the dialog states it; the daily budget day follows UTC.
- Versioning is not available on the instance: replacement still happens, but earlier content is not retained, and the Feeds tab says so.

## Requirements *(mandatory)*

### Functional Requirements

**Add from link**

- **FR-001**: Users with Upload permission on a folder MUST be able to add a file from a link via *New → Add from link*; the option MUST NOT be offered, and requests MUST be refused, for users without Upload permission and for public-link visitors.
- **FR-002**: Only `http` and `https` addresses without embedded credentials MUST be accepted.
- **FR-003**: The address MUST be validated at the moment it is entered (and again when the transfer runs); the user sees the result in the dialog before submitting.
- **FR-004**: The suggested file name MUST come from the source's announced file name, else the last segment of the URL path; the user MAY override it. Names MUST be sanitised into a safe single file name.
- **FR-005**: If a file with the name already exists, the new file MUST be saved as `name (2).ext` (next free number) without altering the existing file.
- **FR-006**: Files whose announced size exceeds the administrator's maximum file size MUST be refused before transfer; the limit MUST also be enforced during transfer for sources that do not announce or misreport size.
- **FR-007**: Downloads MUST run in the background, show a placeholder with progress, and notify the user of success or failure with the reason.
- **FR-008**: Users MUST be able to optionally provide sign-in details (none, username and password, or token) for one-off links; these MUST not be retained after the one-off download.

**Feeds**

- **FR-009**: Users with Upload permission MUST be able to create a feed from the dialog with the schedule: hourly, daily at a time, weekly on a day and time, or *When triggered*. The first run MUST start immediately after creation.
- **FR-010**: Scheduled feeds MUST run no more often than the administrator's minimum interval (default 1 hour) and begin within about 5 minutes of becoming due.
- **FR-011**: Each run MUST fetch the source and compare the content with the previous run. Changed content MUST replace the feed's file in place, keeping the previous content as a version; unchanged content MUST leave the file untouched.
- **FR-012**: A feed's file name MUST be fixed at creation (using the naming rules above) and be changeable by editing the feed or, for one run, by a trigger. A run MUST NOT overwrite a file that does not belong to the feed.
- **FR-013**: Every folder member MUST be able to see, edit, pause, resume, delete and run every feed of the folder; permission MUST be verified before each action, based on current shares.
- **FR-014**: Sign-in options MUST be none, username and password, or token. Saved details MUST never be displayed again, kept on edit unless replaced or removed, and discarded when an edit changes the source's site (scheme, host or port) unless new details are entered.
- **FR-015**: A feed MUST pause after 5 consecutive failed runs and notify its creator and the folder owner; resuming resets the count.
- **FR-016**: Runs MUST NOT overlap for the same feed; a feed already running or queued MUST NOT be queued again.
- **FR-017**: A paused feed MUST NOT run on schedule, by trigger or by *Run now*; members resume it first.
- **FR-018**: Deleting the feed's file MUST delete the feed; moving or renaming the folder MUST keep the feed.
- **FR-019**: Feeds MUST NOT be creatable for team folders, external storage, or encrypted folders; the option MUST be hidden and direct requests refused.
- **FR-020**: Files written by a feed MUST be stored in the folder owner's storage and count against the owner's quota, and MUST behave as ordinary files (versions, trash, locking, access-control rules).
- **FR-021**: The Feeds tab MUST list, for every feed of the folder, name, source host, schedule, last run (time, result, size), next run, and creator; and for *When triggered* feeds the trigger URL with a copy button.

**Triggering**

- **FR-022**: *When triggered* feeds MUST expose a trigger URL that starts a run on `POST`. The optional JSON body MAY carry `url` and `name`, applying to that run only. Triggering MUST be possible without a Nextcloud account or session.
- **FR-023**: A feed MAY have a signing secret (set under *Advanced*). When set, a request MUST carry a signature of its raw body made with that secret; requests with a missing or wrong signature MUST be rejected as unauthorised, compared in constant time.
- **FR-024**: Responses MUST be: accepted/queued (202) on success; not found (identically) for a missing or paused feed; unauthorised for a bad signature; rate limited beyond 30 calls per minute per feed.
- **FR-025**: A trigger-supplied `url` MUST pass the same address checks as any other address. Without a valid signature it MUST be limited to the same site as the feed's saved URL. Sign-in details MUST only be sent to the site they were saved for.
- **FR-026**: A trigger-supplied `name` MUST be sanitised under FR-004 and MUST NOT cause unrelated files to be overwritten.
- **FR-027**: Trigger URLs MUST NOT be derivable by guessing from other feeds' URLs, and MUST only be revealed to folder members.

**Address rules and admin controls**

- **FR-028**: Public addresses are permitted. Private-network addresses MUST be permitted only when the host matches an administrator's internal hosts entry (exact name, or `*.` suffix for sub-domains only). Loopback and link-local addresses MUST always be refused. All refusals MUST show one generic message.
- **FR-029**: Address rules MUST be applied again at every run and at each redirect (up to 5). Public feeds MUST NOT follow redirects into internal hosts. The existing instance-wide setting that opens all outbound requests to local addresses MUST keep its meaning and MUST NOT be required.
- **FR-030**: The administrator MUST be able to configure: allow add from link (master switch); allow feeds; internal hosts; maximum file size (1 MB–50 GB, default 2 GB); daily transfer budget per person (default 10 GB, 0 = unlimited); minimum feed interval (1 hour–1 week, default 1 hour). Invalid values MUST be rejected and changes MUST be audit-logged.
- **FR-031**: The system MUST track bytes transferred per person per day (counting one-off links against the person who added them and feed runs against the feed's creator), skip a run when today's use plus the expected size would exceed the budget, notify the creator, and count bytes actually transferred, including runs in progress at the same time. Usage records older than 7 days MUST be removed.
- **FR-032**: When the master switch or the feeds switch is off, existing feeds MUST stop running and be retained.

**Lifecycle**

- **FR-033**: When a feed's creator loses Upload access to the folder, or their account is disabled or removed, the feed MUST pause and the folder's members MUST be notified with the message "The feed '<name>' was paused because <person> no longer has access. Resume it to take it over." Creator access MUST also be verified at the start of every run.
- **FR-034**: Resuming a paused feed MUST make the resuming member its creator, provided they have Upload permission.

**Visibility**

- **FR-035**: Folder Activity MUST record link added, feed created, edited, paused, resumed, deleted (by whom), and file updated by a feed (naming the feed's creator).
- **FR-036**: The admin audit log MUST record feed created, edited (changed fields only; sign-in and signing-secret changes without values), deleted, paused, resumed, and every run with feed, source, bytes, result and start cause (schedule, *Run now* by a user, trigger with caller IP).
- **FR-037**: Notifications MUST be sent for: one-off link success, run failure, feed paused, and budget reached.
- **FR-038**: Sign-in details and signing secrets MUST be stored encrypted and MUST never appear in API responses (only whether sign-in is set and its type, and whether a signing secret exists), logs, Activity or notifications; URLs in logs, Activity and notifications MUST have embedded credentials and query strings removed.
- **FR-039**: Failure reasons shown to users MUST be categorised and MUST NOT include raw network error details.
- **FR-040**: Opt-in telemetry MUST cover links added, feeds by schedule type, runs per day, median run size, share of runs skipped as unchanged, and large-file re-upload rate.

### Key Entities

- **Feed**: A folder-owned, recurring or triggered fetch of one URL that keeps one file current. Attributes: target folder, display name, source address and whether it is public or internal, file name and the file it maintains, sign-in type and (encrypted) details, optional signing secret, schedule, paused state, consecutive failures, last run time/result/content fingerprint/size, creator, folder owner, trigger URL for triggered feeds.
- **One-off link**: A short-lived feed-like record for a single Add from link download; removed after the run.
- **Transfer usage**: Bytes transferred per person per day, kept for 7 days.
- **Admin settings**: Master and feeds switches, internal hosts list, maximum file size, daily budget, minimum interval.
- **Folder member**: Person who can add files to the folder (owner or recipient with Upload permission); can manage all of the folder's feeds.
- **Outside caller**: A build system or tool with no account that starts a run via the trigger URL.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get a file from a link into a folder in a single dialog (paste, **Add**) and under 1 minute of their own effort, with no download to their device.
- **SC-002**: A feed with unchanged source content produces no new file versions across 24 consecutive runs.
- **SC-003**: A changed source results in the folder's file showing the new content within 5 minutes of a scheduled run being due, or within 1 minute of a trigger being accepted (excluding transfer time), with the earlier content retrievable as a version in 100% of cases.
- **SC-004**: A second team member can fix a feed's URL and re-run it in under 2 minutes without knowing the saved password or contacting the creator.
- **SC-005**: With default settings, 100% of attempts to reach private, loopback, link-local or cloud-metadata addresses are refused, including via redirect, changed DNS answers, trigger-supplied addresses and edited feed URLs.
- **SC-006**: Saved sign-in details are sent to no site other than the one they were saved for, in 100% of tests covering edits, triggers and redirects.
- **SC-007**: No single person transfers more than their daily budget (plus at most one in-flight run's announced size) in a day, and no transfer exceeds the maximum file size, even when the source misreports size.
- **SC-008**: Within 5 minutes of a creator losing access or being disabled/removed, 100% of their feeds are paused and the folder's members have been notified.
- **SC-009**: Every feed change and run appears in the folder's Activity (changes) and the admin audit log (changes and runs) with no credential, secret or URL query string exposed.
- **SC-010**: Among opted-in instances, re-uploads of files over 50 MB into the same folder within 48 hours fall from about 11% to under 4% of such uploads after general availability.
- **SC-011**: Support tickets requesting a replacement for the unmaintained download-from-URL app drop by at least 50% within two quarters of release.

## Assumptions

- Decisions below were made without stakeholder input and resolve gaps and conflicts in the PRD.
- **Credentials and edits**: The PRD lets any member edit a feed's URL while keeping saved sign-in details, which would let a member send them to a server of their choosing. Details are therefore kept only while the site (scheme, host, port) is unchanged; the PRD's example of changing an export path still works without re-entering the password.
- **Trigger URL override**: The PRD allows an unauthenticated caller to supply any URL and sends saved sign-in details to it. To meet "no signing code in forty pipelines", unsigned triggers may supply a different URL only on the feed's own site (covering Jenkins build-number paths); signed triggers may use any address allowed by the address rules. Credentials never leave the saved site.
- **Trigger URL secrecy**: The PRD's trigger URL uses the feed's sequential ID, which is guessable. The URL MUST carry an unguessable component; planning decides the exact form, and existing-style `…/feeds/<id>/trigger` examples are illustrative.
- **Account deletion**: The PRD says deleted creators' feeds are handed to the folder owner, which contradicts the goal and FR-14 that feeds stop when their person goes. This spec follows the goal: feeds pause on deletion, like on disabling, and a member resumes them. The folder's owner's own removal makes the folder's feeds pause or be deleted with the folder.
- **Paused feeds**: *Run now* is not available while paused; resume first. Resuming does not run immediately; a member can press **Run now**.
- **Redirects**: Public feeds cannot be redirected into internal hosts; internal feeds can follow redirects to other listed internal hosts or public hosts. Loopback and link-local addresses are never allowed, even if listed.
- **Matching**: `*.example.internal` matches sub-domains at label boundaries only, not the bare domain.
- **Overlapping runs**: Although the PRD allows parallel runs for throughput, this applies across different feeds only; one feed never runs twice at once.
- **Schedule time zone**: Daily/weekly times use the instance's default time zone (shown in the dialog); the daily budget uses UTC days.
- **Missed runs**: Collapsed into a single catch-up run.
- **Notifications scope**: Success notifications only for one-off links; feed runs report in the Feeds tab and Activity. Failure notifications go to the feed's creator.
- **Versions**: Relies on the existing versions capability; without it, the previous content is not retained.
- **Quota**: Files count against the folder owner's quota; a run that does not fit fails with a "no space" reason.
- **Failure reasons**: Shown as categories rather than raw error text, to avoid exposing details of internal networks.
- **Out of scope for this version** (PRD non-goals and open questions): two-way sync, non-HTTP(S) sources, unpacking archives, keeping the last *n* files as separate files, a feed badge in the file list, listing feeds of subfolders on a parent folder, mirroring sites or directory listings, and feeds in team folders or external storage.
- **Roll-out**: On by default for new and updated instances in Nextcloud 36; design-partner beta from 14 January 2027, general availability with 36.0.0.
- **Dependencies**: Existing sharing, versions, Activity, Notifications, admin audit and background job capabilities of the platform.
