# Feature Specification: Add from Link and Folder Feeds

**Feature Branch**: Detached checkout
**Created**: 2026-12-08
**Status**: Draft
**Input**: Add from Link and Folder Feeds PRD v0.7, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import a linked file (Priority: P1)

A folder member brings a remote file into the current folder in one step.

**Why this priority** — It eliminates the download and upload round trip.

**Independent Test** — Add a link to a downloadable report in a writable folder and verify its content and completion notification.

**Acceptance Scenarios**

1. **Given** an authenticated member with Upload permission and an eligible link, **when** they select New → Add from link, **then** Files checks the address, suggests a filename, and lets them override it and supply source sign-in details.
2. **Given** a confirmed import and an existing file with the chosen name, **when** the background download completes, **then** the progress placeholder resolves to a separately named copy and the requester is notified.
3. **Given** a source error, denied address, or exceeded limit, **when** the link is validated or the import runs, **then** the member sees the reason and no partial file is published.

### User Story 2 - Keep a shared report current (Priority: P1)

A folder member creates a feed so the team can keep using the same file as its source changes.

**Why this priority** — Scheduled refresh eliminates repeated manual uploads and preserves existing links.

**Independent Test** — Create a scheduled feed and run it against unchanged and changed source content.

**Acceptance Scenarios**

1. **Given** an eligible folder and source, **when** a member creates an hourly, daily, or weekly feed, **then** the first run is queued immediately and the Feeds tab displays its schedule and subsequent run information.
2. **Given** an existing feed file with a share link, **when** content changes, **then** the same file is updated and its prior content is available in versions. A later run with identical content adds no version.
3. **Given** a folder rename or move, **when** the feed next runs, **then** it updates the file in that same folder. Deleting the managed file removes its feed.

### User Story 3 - Maintain a teammate’s feed (Priority: P2)

A folder member can fix a source path, run a feed, and take over when the creator leaves.

**Why this priority** — Teams can maintain feeds during absences and staff changes.

**Independent Test** — Share a folder with Upload permission, edit its feed as the recipient, remove the creator’s eligibility, and resume as an eligible member.

**Acceptance Scenarios**

1. **Given** a feed with saved sign-in details, **when** another member edits its path on the same origin and leaves the credential fields empty, **then** the next run uses the saved details and the editor can see only that details are saved.
2. **Given** the creator loses Upload access or their account is disabled or deleted, **when** the feed becomes ineligible, **then** it pauses, eligible members are notified, and a member can resume it and take responsibility for it.
3. **Given** five consecutive failed runs, **when** the fifth fails, **then** the feed pauses and the creator and folder owner are notified.

### User Story 4 - Refresh after an external build (Priority: P2)

A build operator uses a trigger URL to tell Nextcloud an artifact is ready, without a Nextcloud account for the build system.

**Why this priority** — Release teams can publish updates when builds finish.

**Independent Test** — Trigger a feed with and without run overrides, then repeat with signing enabled.

**Acceptance Scenarios**

1. **Given** an active triggered feed and its trigger URL, **when** the build submits an eligible request, **then** a run is queued and any allowed source or filename override applies only to that run.
2. **Given** signing is enabled, **when** the signature is missing or invalid, **then** no run is queued. A correctly signed request can queue a run.
3. **Given** a paused feed or an exhausted trigger rate limit, **when** the build calls the trigger URL, **then** no run is queued.

### User Story 5 - Control and review transfers (Priority: P2)

An administrator controls eligible source hosts and transfer limits and can review how each feed ran.

**Why this priority** — Teams can use approved internal sources within instance policy.

**Independent Test** — Configure a host allowance and small limits, then observe allowed and denied transfers and review the corresponding records.

**Acceptance Scenarios**

1. **Given** an internal source, **when** its host is approved and all destinations satisfy current policy, **then** it can be fetched. Removing approval blocks subsequent requests.
2. **Given** an enabled audit log, **when** members change and run feeds and an admin updates feature settings, **then** the audit log records the events and transfer outcomes without exposing secrets.
3. **Given** several runs sharing a nearly exhausted daily budget, **when** they run concurrently, **then** their combined transfers stay within the configured allowance.

### Edge Cases

- Missing or misleading source size information, truncated transfers, and exhausted storage quota can fail a run. An existing feed file and its history remain intact when publication fails.
- Concurrent requests for the same feed cannot produce conflicting writes or duplicate versions. Independent feeds can run concurrently.
- If a requested feed name conflicts with another file, the feed reports the conflict and preserves both existing files. One-off imports use the ordinary keep-both suffix, starting at ` (2)`.
- A last path segment with no usable filename falls back to a user-editable suggestion. Invalid or path-containing overrides are rejected using Files filename rules.
- Pausing, deleting, disabling the feature, or losing write eligibility applies to queued runs and prevents in-flight runs from publishing after the change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Files MUST offer New → Add from link to authenticated users with Upload permission in the current folder. Public link visitors and users without Upload permission MUST be denied the feature and all related management actions. Folder permissions MUST be checked before each action they govern.
- **FR-002** — The dialog MUST accept only HTTP and HTTPS sources, check the address before submission, and suggest the filename supplied by the source response, falling back to the URL's final path segment. Members MUST be able to override it. One-off imports MUST run in the background, display a progress placeholder, and notify the requester of success or failure.
- **FR-003** — Every fetch, including metadata checks, run-specific sources, retries and each redirect destination, MUST satisfy current address policy. Public sources are allowed, and internal sources require explicit hostname or domain-suffix approval. A request MUST connect only to a destination verified for that request. The feature MUST follow up to five eligible redirects, respect instance proxy settings and operate independently of the instance-wide permission for outbound local requests.
- **FR-004** — A source MUST support no sign-in, username and password using HTTP Basic, or bearer token. Saved details MUST be protected at rest and never returned or shown. An edit with blank fields retains saved details, a replacement updates them, and selecting no sign-in clears them. Saved credentials MUST only be sent to the source origin for which they were configured.
- **FR-005** — A known file size above the configured ceiling MUST be refused before downloading the file body. The same ceiling MUST be enforced when the size is absent or inaccurate. Daily transfer budgets MUST apply to the importing user or current feed creator regardless of who starts the run. Estimated size uses the announced size, then the last known size, then zero. Transfers MUST stop when the remaining allowance is exhausted, account for bytes received even on failed or unchanged runs, and notify the charged user when the budget prevents completion.
- **FR-006** — Members MUST be able to choose hourly, daily at a chosen time, weekly on a chosen day and time, or triggered only. Feed creation MUST queue the first run immediately. Periodic schedules MUST respect the admin minimum. The feed feature MUST be unavailable for Team folders and external storage mounts. Eligible one-off imports remain available there.
- **FR-007** — Each feed MUST maintain one managed file under the folder owner's quota. Its default filename is fixed at creation and editable by members. A changed download updates the same file identity and retains previous content in versions under standard Files policies. Identical downloaded content MUST NOT rewrite the file or create a new version. Ordinary locking, sharing, access controls and trash behavior MUST apply.
- **FR-008** — All authenticated folder members with Upload permission MUST be able to see, edit, run, pause, resume and delete any feed in that folder. The folder's Feeds tab MUST show its feeds' display names, source hosts, schedules, last run time, result and size, next run where applicable, and creator. Members MUST be able to copy the trigger URL for triggered feeds and see whether sign-in or signing is configured without viewing secrets. Run now MUST queue directly.
- **FR-009** — For a triggered feed, possession of its unguessable trigger URL MUST permit external systems to submit a POST without a Nextcloud session. An empty body uses the saved source and configured name. An optional JSON body may override the source and filename for one run, subject to the same policy and filename rules. If signing is configured, a valid HMAC-SHA256 signature of the raw body MUST also be required. The trigger MUST acknowledge accepted requests as queued, return unavailable for missing or paused feeds, reject invalid signatures, and limit requests to 30 per minute per feed.
- **FR-010** — Creator loss of Upload access, account disablement, or account deletion MUST pause the feed and notify eligible folder members. An eligible member resuming such a feed MUST become its creator and assume its transfer budget. Five consecutive failed runs MUST pause the feed and notify the creator and folder owner. Intentional skips do not increase the failure count. A successful run or manual resume resets it.
- **FR-011** — Feeds MUST follow the folder through moves and renames. Deleting the managed file or its destination folder MUST remove the feed. Deleting a feed through its controls MUST leave the last published file available.
- **FR-012** — Files admin settings MUST provide a master switch and a separate feed switch, both on by default on new and upgraded Nextcloud 36 instances. They MUST provide an initially empty list of exact internal hostnames or wildcard domain suffixes, a 2 GB maximum file size by default configurable from 1 MB to 50 GB, a 10 GB daily budget per person with zero meaning unlimited, and a one-hour minimum interval configurable up to one week.
- **FR-013** — Folder Activity MUST record link additions, feed creation, edits, pauses, resumes, deletions and run outcomes, with file updates attributed to the feed and creator. With admin auditing enabled, audit records MUST include settings and feed changes, actor and changed fields where applicable, and each run's feed identifier, source, bytes, result and initiator, including manual actor or trigger client IP where applicable. Records MUST omit credentials, signing material, trigger tokens and sensitive URL components. Failed runs MUST notify the requester for imports or the creator for feeds. Successful-run notifications apply to one-off imports only.
- **FR-014** — Opt-in telemetry MUST report links added, feeds by schedule type, runs per day, median run size, proportion of unchanged runs and the repeat-upload rate for large files. Individual source URLs, filenames, credentials and trigger URLs MUST be excluded.

### Key Entities *(include if feature involves data)*

- **Link import** — A one-time request with a destination folder, requesting user, source, chosen name and outcome.
- **Folder feed** — A folder-scoped source and schedule with a display name, creator, destination file, optional source and trigger authentication, pause state and last-run summary.
- **Feed run** — A scheduled, manual, initial or external attempt with an outcome, transferred byte count and optional one-run overrides.
- **Managed file** — The ordinary Files item a feed updates, with a stable identity and existing version history.
- **Daily transfer allowance** — Bytes charged to a person for all link and feed downloads during one day.
- **Instance policy** — Feature switches, approved hosts, file size and daily transfer limits, and minimum schedule interval.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner participants can submit a first one-off import into the intended folder within two minutes, measured from opening the dialog to submission. Participants rate the task at least 4 out of 5 for ease on median.
- **SC-002** — Across at least 20 scheduled, manual and triggered acceptance runs, every successful changed refresh preserves the file's existing share link and makes the previous content available under standard version retention. Every successful unchanged refresh leaves the version count unchanged.
- **SC-003** — In acceptance checks, every ineligible creator causes publication to cease and eligible members are notified. An eligible member can complete takeover and request the next run in under two minutes.
- **SC-004** — All acceptance transfers above configured file size or daily budget ceilings are refused or stopped within the ceiling, including transfers with unknown size and simultaneous runs. No denied transfer publishes a partial file.
- **SC-005** — On opted-in instances, reduce the share of uploads larger than 50 MB that repeat the same folder and filename within 48 hours from approximately 11% to below 4%, using comparable reporting windows before and after rollout.

## Assumptions

- Nextcloud 36 scope covers one-way HTTP(S) downloads and one current file per feed. Archive unpacking, separate dated copies, file-list badges, and a parent-folder rollup are deferred. The design-partner beta is targeted for January 14, 2027, with general availability in 36.0.0.
- Account deletion uses the same pause and explicit takeover rule as access loss and disablement. This resolves the conflict between the lifecycle goal and the PRD's automatic reassignment design.
- The trigger URL carries an unguessable credential even when signing is off. Signing is optional additional verification. Current destination checks apply throughout the run, and origin changes require new credentials before saved sign-in can be used there.
- A trigger filename override renames the managed file for that run while preserving its identity. The next successful run without an override reapplies the configured name, including when the content is unchanged.
- Daily and weekly schedules use the instance time zone. A repeated local time runs once, and a nonexistent local time uses the next valid local time. Budgets reset at midnight in that time zone and daily usage records are removed after seven days. The minimum interval governs recurring schedules. Manual runs and triggers remain subject to their own eligibility and limits.
- Version history, storage quotas, file permissions and notifications depend on the corresponding Nextcloud capabilities and instance policies. The usability thresholds and acceptance sample size are provisional targets where the PRD supplies none.
