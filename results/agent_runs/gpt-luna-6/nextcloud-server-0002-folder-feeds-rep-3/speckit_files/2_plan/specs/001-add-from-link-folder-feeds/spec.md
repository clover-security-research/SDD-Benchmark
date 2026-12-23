# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: `not created by this step (detached worktree)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User-provided product requirements document: “Add from Link and Folder Feeds” (Draft v0.7, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a file from a link (Priority: P1)

A person with permission to add files opens a folder, provides an HTTP or HTTPS link, confirms the proposed file name, and starts an import. The file arrives in that folder in the background, and the person is told whether it succeeded. The person does not need to download the file to a personal device first.

**Why this priority**: This removes the immediate download-then-upload round trip and works as a complete, useful feature without setting up a recurring feed.

**Independent Test**: From a folder where the person can add files, import a reachable supported URL and confirm the resulting file appears in that folder with the selected name and a completion notification.

**Acceptance Scenarios**:

1. **Given** a person can add files to a folder and provides a reachable HTTP or HTTPS URL, **When** they confirm the import, **Then** a pending item with progress appears, the file is downloaded in the background into that folder, and they are notified when it completes.
2. **Given** the source provides a file name, **When** the import form is shown, **Then** that name is suggested and the person can change it before starting.
3. **Given** the source does not provide a usable file name, **When** the import form is shown, **Then** a name is suggested from the URL path and the person can change it.
4. **Given** a file with the selected name already exists in the folder, **When** the import completes, **Then** the imported file is saved with a numbered “keep both” name and the existing file remains unchanged.
5. **Given** the URL uses an unsupported scheme, the destination is not allowed by administrator policy, the source is unreachable, or the transfer exceeds a configured limit, **When** the person tries to import it, **Then** no file is added and the person receives an actionable failure notification.
6. **Given** the source requires supported sign-in details, **When** the person supplies valid credentials, **Then** the import uses them without displaying saved credentials again later.

---

### User Story 2 - Keep a folder file up to date (Priority: P1)

A person with permission to add files creates a feed for a source and chooses an hourly, daily, weekly, or externally triggered update. The first run starts immediately. Later runs keep the same file current, so people can continue using its existing links and bookmarks while earlier content remains available through file version history.

**Why this priority**: Recurring updates address the repeated manual work and broken-file-reference risk described in the PRD.

**Independent Test**: Create a scheduled feed for a reachable source, change the source content, run the feed, and confirm the same file entry contains the new content while the previous content is available as a version. Repeat with unchanged content and confirm the file is left untouched.

**Acceptance Scenarios**:

1. **Given** a person can add files to an eligible folder, **When** they create a feed and choose a supported schedule, **Then** its first run starts immediately and later runs follow the selected schedule subject to the administrator’s minimum interval.
2. **Given** a feed’s source content has changed, **When** the feed runs successfully, **Then** the existing file is updated in place, its prior content is retained as a version, and existing references continue to point to the current file.
3. **Given** a feed’s source content is unchanged, **When** the feed runs, **Then** the current file is left untouched and no new version is created.
4. **Given** an administrator has set a maximum file size or daily transfer budget, **When** a run would exceed an applicable limit, **Then** the run is refused or skipped, the file is not partially replaced, and the responsible person is notified.
5. **Given** five consecutive feed runs fail, **When** the fifth failure is recorded, **Then** the feed pauses and its creator and the folder owner are notified.
6. **Given** a feed is configured for external triggering, **When** a folder member views its details, **Then** they can copy its trigger URL and see that it runs only when triggered.

---

### User Story 3 - Manage feeds as a folder team (Priority: P2)

Any person who can add files to an eligible folder can see and manage every feed belonging to that folder. They can edit its source and schedule, run it immediately, pause or resume it, or delete it. Saved source credentials remain private and are retained during edits unless the editor replaces them or selects no sign-in.

**Why this priority**: Team-wide management means feeds remain maintainable when their original creator is unavailable, which is essential to the feature’s shared-folder value.

**Independent Test**: Have one eligible folder member create a feed and another eligible member edit, run, pause, resume, and delete it. Verify that a person without upload permission cannot manage it and that an edit does not reveal saved credentials.

**Acceptance Scenarios**:

1. **Given** a person has permission to add files to a folder, **When** they open that folder’s feed list, **Then** they can see and manage every feed in that folder regardless of who created it.
2. **Given** a person has lost upload permission or only has access through a public link, **When** they try to add a link or manage a feed, **Then** the action is denied.
3. **Given** a feed has saved sign-in details, **When** a folder member edits it and leaves the sign-in fields empty, **Then** the saved details remain in effect and are not shown to the editor.
4. **Given** a feed’s file is deleted, **When** the deletion is completed, **Then** the associated feed is deleted. **Given** its folder is moved or renamed, **When** a later run occurs, **Then** the feed still targets that folder.
5. **Given** the creator loses upload access or their account is disabled, **When** the lifecycle change is applied, **Then** the feed pauses and folder members are notified with the reason and an option to take it over.
6. **Given** the creator’s account is deleted while the folder owner remains active, **When** the deletion is processed, **Then** responsibility for the feed transfers to the folder owner so the team’s feed can continue.
7. **Given** a folder member opens a feed’s details, **When** they review the feed, **Then** they can see its name, source host, schedule, most recent result and size, next scheduled run when applicable, and responsible person.

---

### User Story 4 - Trigger a feed and control the feature (Priority: P2)

A build system or other outside tool starts a trigger-based feed without needing a Nextcloud user account. An administrator controls whether link imports and feeds are available, which internal hosts are allowed, and the size, daily transfer, and schedule limits. Relevant feed actions and configuration changes remain visible in activity and the administrator audit log.

**Why this priority**: External triggers support automated publishing, while administrator controls and records make the capability suitable for managed instances.

**Independent Test**: Configure an allowed internal source and a triggered feed, invoke it with and without the required signature, and verify the resulting run and audit records. Change an administrator limit and verify that a request beyond that limit is not fetched.

**Acceptance Scenarios**:

1. **Given** a trigger-based feed is active, **When** an outside tool calls its trigger URL, **Then** a run is queued and may use a supplied URL or file name for that run only; without a supplied URL it uses the saved source.
2. **Given** a feed has a signing secret, **When** a trigger request has a missing or invalid signature, **Then** the request is rejected and no run starts.
3. **Given** an administrator has configured an internal host as allowed, **When** a member checks or runs a feed for that host, **Then** it is accepted subject to the configured host policy. **Given** an internal destination is not allowed, **Then** it is refused, including when reached through a redirect or a per-run URL.
4. **Given** an administrator disables link imports or feeds, **When** a person tries to use the disabled capability, **Then** the action is unavailable and cannot be started.
5. **Given** a feed is created, edited, run, paused, resumed, or deleted, **When** the action is completed, **Then** the appropriate folder activity and administrator audit record identify the action and actor without recording secret values.
6. **Given** an import or feed run succeeds, fails, is paused, or is blocked by the transfer budget, **When** the outcome is recorded, **Then** the relevant person or people receive the corresponding notification.
7. **Given** more than 30 trigger calls are made for one feed within a minute, **When** the limit is reached, **Then** additional calls are rejected and do not start runs.
8. **Given** an administrator changes a size, budget, host, or schedule limit, **When** the setting is saved, **Then** the new value is enforced and the change appears in the administrator audit log.
9. **Given** the administrator turns off the master switch, **When** a person tries either capability, **Then** both imports and feeds are unavailable. **Given** only the feed switch is off, **Then** imports remain available while feed actions are unavailable.

---

### Edge Cases

- The source omits or understates its announced size, or redirects to another host. The actual transferred content must still remain within the administrator’s maximum size, and each destination must comply with the internal-host policy.
- A URL is syntactically valid but its host cannot be resolved, the source times out, requires unsupported sign-in, or responds with an error. The action fails without creating or partially replacing a file and gives the user a useful reason where available.
- A source’s announced size would exceed the remaining daily budget, or a feed’s expected size is unknown. The feature applies the configured budget before transfer where the size is known and accounts for bytes actually transferred.
- Several trigger requests arrive close together for one feed. The feature limits trigger frequency and avoids leaving a partially written file if runs overlap.
- A feed is paused, deleted, or its folder access changes while a run is queued. The run must not update a file after the feed is no longer eligible to run.
- The person who created a feed is removed from the folder, loses upload permission, or is disabled. The feed pauses and members are told who needs to take it over. If that account is deleted, responsibility transfers to the active folder owner.
- The feed’s file is deleted independently, or the folder is renamed or moved. Deleting the file removes its feed; moving or renaming the folder does not detach the feed.
- A member supplies a per-run name or URL that is invalid, disallowed, or exceeds name constraints. The run is rejected without changing the saved feed configuration or current file.
- A folder is a group folder or an external storage mount. Feed creation is not offered there in this release.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A person with upload permission MUST be able to start a background file import from an HTTP or HTTPS URL into the current folder, subject to that folder’s normal file-writing rules.
- **FR-002**: The import form MUST suggest a file name from the source response when available, otherwise from the URL path, and MUST allow the person to override it.
- **FR-003**: When the requested name already exists, the imported file MUST be saved under a numbered alternate name while leaving the existing file unchanged.
- **FR-004**: An import or feed run MUST refuse sources that exceed the administrator’s maximum file size before transfer when the source announces an excessive size, and MUST enforce the limit against bytes actually received.
- **FR-005**: Imports MUST run in the background and notify the person of success or failure.
- **FR-006**: The feature MUST support no source sign-in, HTTP Basic username and password, and bearer-token sign-in. Saved credentials MUST not be displayed again and MUST remain in use during edits unless replaced or removed.
- **FR-007**: A person with upload permission MUST be able to create a feed with an hourly, daily-at-a-time, weekly-on-a-day-and-time, or trigger-only schedule. The administrator MUST be able to set a minimum interval for scheduled feeds.
- **FR-008**: Creating a feed MUST start its first run immediately. Each later scheduled run MUST fetch its source according to the feed schedule and administrator minimum interval.
- **FR-009**: A successful feed run MUST update the existing file in place when the source content has changed and retain the prior content using the instance’s normal file-version behavior. If content has not changed, the run MUST leave the file untouched.
- **FR-010**: A feed’s saved file name MUST remain fixed across runs unless a folder member edits it or an individual trigger request supplies a valid per-run name.
- **FR-011**: Every person with upload permission on the folder MUST be able to view, edit, pause, resume, delete, and manually run every feed belonging to that folder.
- **FR-012**: Feed details MUST show the feed name, source host, schedule, latest run time and result, transferred size, next run when scheduled, and creator. Trigger-based feeds MUST show a copyable trigger URL.
- **FR-013**: A feed MUST pause after five consecutive failed runs and notify its creator and the folder owner.
- **FR-014**: A trigger request MUST start an active trigger-based feed and MAY specify a source URL or file name for that run only. If it supplies neither, the saved value MUST be used.
- **FR-015**: When a signing secret is configured for a feed, trigger requests MUST include a valid signature. Trigger attempts MUST be rate limited to protect the service from request floods.
- **FR-016**: All source URLs, per-run URL overrides, and redirect destinations MUST use HTTP or HTTPS and comply with the administrator’s internal-host policy. Private or local destinations MUST be refused unless allowed by that policy.
- **FR-017**: The administrator MUST be able to enable or disable both capabilities with a master switch, separately disable feeds, manage allowed internal host names and domain patterns, set a maximum file size, set a daily transfer budget per person, and set the minimum scheduled-feed interval. The master switch and feed switch MUST default to on.
- **FR-018**: The default maximum file size MUST be 2 GB, with an allowed setting range of 1 MB to 50 GB. The default daily transfer budget MUST be 10 GB per person, with zero meaning unlimited transfer. The default minimum interval MUST be one hour and its allowed range MUST be one hour to one week. The internal-host allowlist MUST default to empty.
- **FR-019**: Imports MUST count toward the daily budget of the person who started them. Feed runs MUST count toward the daily budget of the feed’s current responsible person. If a run cannot fit within the remaining budget, it MUST be skipped or refused and that person MUST be notified.
- **FR-020**: The feature MUST notify the relevant people when a one-off import succeeds or fails, a feed run fails, a feed pauses, or a budget prevents a run.
- **FR-021**: If a feed’s creator loses upload permission on the folder or their account is disabled, the feed MUST pause and folder members MUST be notified with the reason and a way to take over.
- **FR-022**: Resuming a feed after a creator access or account lifecycle pause MUST make the resuming folder member responsible for it.
- **FR-023**: If the creator’s account is deleted while the folder owner remains active, responsibility for feeds in that folder MUST transfer to the folder owner. If the feed’s file is deleted, the feed MUST be deleted. Moving or renaming the folder MUST preserve the feed association.
- **FR-024**: Feed and import actions MUST be available only to authenticated people with upload permission on the target folder. Public-link visitors MUST NOT be able to add links or create or manage feeds.
- **FR-025**: The “Keep this up to date” option MUST be unavailable for group folders and external storage mounts in this release. Add from link remains available wherever the person has upload permission and the folder’s normal file-writing rules permit it.
- **FR-026**: Feed creation, edits, runs, pauses, resumes, and deletions MUST appear in folder activity and the administrator audit log. Administrator setting changes MUST appear in the administrator audit log. Secret values MUST never appear in those records.
- **FR-027**: Audit records for runs MUST identify the feed, source URL, bytes transferred, result, and whether the run came from a schedule, a folder member, or an external trigger; trigger records MUST include the caller’s network address.
- **FR-028**: The feature MUST enforce a maximum of 30 trigger calls per minute for each feed.
- **FR-029**: When a feed file is updated, folder activity MUST identify the file, feed, and person currently responsible for the feed.
- **FR-030**: The feature MUST collect opt-in usage measures for link imports, feed schedule types, daily run counts, median run size, unchanged-content runs, and repeat large-file uploads as described in the product requirements.
- **FR-031**: A person creating a feed MUST provide its display name; if they do not provide one, the selected file name MUST be suggested. Folder members MUST be able to change the display name while editing the feed.

### Key Entities *(include if feature involves data)*

- **Link import**: A one-time request to place a file from a supported URL into a folder, including its chosen file name, requester, outcome, and transfer size.
- **Folder feed**: A folder-owned source connection that identifies one current file, its source and sign-in method, schedule, responsible person, status, latest outcome, and optional trigger protection.
- **Feed run**: One scheduled, manual, initial, or externally triggered attempt to update a feed’s file, with its outcome, time, size, and whether content changed.
- **Folder access**: The current permission that determines which people may add files and manage feeds in a folder.
- **Transfer budget**: The amount of data attributed to a person during a day and the administrator’s per-person limit.
- **Administrator policy**: Instance-wide availability, allowed internal hosts, transfer size and budget limits, and minimum feed interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person with upload permission can place a supported remote file in the current folder from one Files workflow without first saving it to a personal device.
- **SC-002**: In all acceptance cases where changed feed content is successfully fetched, the same file entry is updated and its previous content remains available as a version; unchanged content creates no additional version.
- **SC-003**: Every folder member with upload permission can manage every feed in that folder, while a person without that permission cannot add a link or manage a feed.
- **SC-004**: Among opted-in instances, repeat uploads of files larger than 50 MB with the same name into the same folder within 48 hours decrease from the PRD baseline of approximately 11% to below 4% after adoption.
- **SC-005**: All feed lifecycle actions and administrator setting changes are represented in their required activity or audit records, with zero credential or signing-secret values recorded.
- **SC-006**: All acceptance cases for size limits, daily budgets, internal-host restrictions, and creator lifecycle changes produce the specified refusal, pause, notification, or handoff outcome.

## Assumptions

- Add from link is available in any folder where the person has upload permission and normal file-writing rules allow it. Feeds are limited to ordinary folders in the Files app; group folders, external storage mounts, non-HTTP(S) sources, archive extraction, two-way synchronization, and website mirroring are outside this release.
- The instance’s local time zone is used when interpreting daily and weekly schedule times. The administrator’s minimum interval cannot make a feed run more frequently than hourly by default.
- The rollout target is Nextcloud 36, with both capabilities enabled by default on new and updated instances.
- Both capabilities default to on. The default maximum file size is 2 GB, the default daily per-person transfer budget is 10 GB, the default minimum scheduled-feed interval is one hour, and the internal-host allowlist is empty. Administrators may set the daily budget to zero for unlimited transfers.
- When a source omits or understates its announced size, the maximum file size is enforced against the actual bytes received; a file that crosses the limit is not published as a completed import or feed update.
- Internal-host rules apply to the initial URL, per-run overrides, and every redirect destination. A wildcard host entry matches subdomains only at a domain boundary. This closes the address-policy gap for redirected and externally supplied URLs.
- Possession of a feed’s trigger URL permits a caller to request a run; a configured signing secret additionally requires a valid request signature. The trigger URL is shown only to authenticated folder members.
- Saved credentials are sent only when fetching a source that passes the administrator’s address policy. Credentials and signing secrets are never exposed in feed listings, activity, notifications, or audit records.
- A feed run that reaches the daily transfer budget is skipped rather than partially published. Actual transferred bytes count toward the budget, including bytes from a failed transfer.
- A feed has a human-readable display name separate from its target file name. The target file name is suggested as the initial display name when no separate name is supplied.
- Existing instance version-retention settings determine how long prior file content remains available.
- If a creator’s account is deleted, the active folder owner becomes responsible for the feed. If there is no active folder owner available, the feed remains paused until an eligible member takes responsibility.
- The initial run, scheduled runs, manual runs, and trigger runs all follow the same URL, size, daily budget, sign-in, and notification rules.
