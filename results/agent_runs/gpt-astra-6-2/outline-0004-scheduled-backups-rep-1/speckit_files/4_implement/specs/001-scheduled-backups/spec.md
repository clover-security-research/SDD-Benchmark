# Feature Specification: Scheduled Backups

**Feature Branch** — Existing detached checkout  
**Created** — 2026-12-24  
**Status** — Draft  
**Input** — Scheduled Backups PRD v0.5, 7 December 2026. Target release 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a nightly off-site copy (Priority: P1)

Lukas wants an auditor to be able to verify that yesterday’s departmental content reached the company bucket while everyone was asleep.

**Why this priority** — A recoverable copy in customer-controlled storage is the primary deliverable.  
**Independent Test** — Connect a test bucket, schedule two collections, add a nested page, and inspect the next archive and history entry.

**Acceptance Scenarios**

1. **Given** an authorized customer storage identity, **when** Lukas checks an unsaved destination, **then** he sees the result of writing, listing, reading and deleting a test file.
2. **Given** a daily 02:00 schedule retaining 30 copies, **when** its 31st backup succeeds, **then** the bucket contains the newest 30 copies of that schedule, including the new page in the latest copy. Other schedules’ archives survive.
3. **Given** a paused schedule, **when** its scheduled time passes, **then** history records a skip and no archive appears.

### User Story 2 - Recover Runbooks after bulk deletion (Priority: P1)

Jonas wants incident tickets to open the same Runbooks pages after recovery, including pages that colleagues renamed or deleted.

**Why this priority** — A recovery that breaks existing references leaves responders without their runbooks.  
**Independent Test** — Use a known archive of 300 deleted pages, an edited page and a later addition. Compare links, structure and revision history after recovery.

**Acceptance Scenarios**

1. **Given** Monday’s archive, **when** Jonas restores Runbooks in place, **then** all 300 original URLs resolve, the edited page has an undoable recovery revision, and the later addition remains accessible.
2. **Given** a signed archive with a changed attachment, **when** Jonas starts recovery, **then** he sees the integrity error and no collection, page or attachment changes.
3. **Given** an ordinary JSON export, **when** an authorized member uploads it and chooses a new collection, **then** the dialog identifies its provenance and the member receives a link to an independent copy.

### User Story 3 - Share responsibility for a practice group (Priority: P2)

Priya manages Litigation and Templates. Tom manages Templates and Precedents. They need a shared schedule that survives staff changes.

**Why this priority** — Practice heads can maintain existing coverage without waiting for IT.  
**Independent Test** — With delegation enabled, have Priya schedule both collections and Tom change the day and add Precedents. Remove Priya and inspect the next run.

**Acceptance Scenarios**

1. **Given** the practice destination and unchanged delivery location, **when** Tom updates the timing and adds Precedents, **then** the next run includes all three collections even after Priya leaves.
2. **Given** Tom lacks access to Litigation, **when** he tries to recover its contents or redirect its copies to his own bucket, **then** Outline denies the operation.
3. **Given** a guest can view Templates, **when** its backup succeeds, **then** its Overview shows the last successful backup time and the guest has no access to backup settings.

### Edge Cases

- Concurrent manual and scheduled starts yield one active run. A failed upload leaves previous recoverable copies available.
- Removing the final scoped collection cannot silently convert a manager’s schedule into a workspace export. A deleted collection never causes scope to expand.
- Two schedules targeting the same bucket cannot claim overlapping archive folders. A connection check must preserve any pre-existing customer object at its test path.
- An identifier collision with another workspace or an unauthorized collection stops recovery before content changes. A valid signature alone grants no access.
- A missing signature on a manifest-bearing archive, a signature without its manifest, missing payloads and unlisted payloads all fail integrity checks. Legacy imports remain explicitly unverified.

## Requirements *(mandatory)*

### Functional Requirements

The numbers through FR-025 correspond to the PRD.

| ID | Required behavior |
| --- | --- |
| FR-001 | Save a workspace destination with name, provider, endpoint, region, bucket, optional prefix, path style and optional credential pair. Store the secret encrypted. |
| FR-002 | Offer Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode, MinIO and Other S3-compatible. Presets fill editable endpoints and path style. Support account-specific hosts, provider regions and reachable customer private HTTP endpoints on cloud and self-hosted deployments. |
| FR-003 | Check saved or proposed settings by writing outline-check.txt under the prefix, listing the prefix, reading the file back and deleting it. Show each step’s success, failure or skipped status, with a 20-second timeout per attempted step. Display provider HTTP status and original error body as inert text for authorized diagnostics, subject to the disclosure boundary below. |
| FR-004 | Accept explicit keys together or both absent. With neither supplied, use the deployment’s default AWS credentials (environment, instance profile or workload role) only when they represent the customer's authorized storage identity. Never use Outline’s own cloud identity or bucket for backups. |
| FR-005 | Eligible admins and managers can list, inspect and select every destination in their workspace and supply a schedule-specific folder. Authenticated configuration management can read back configuration and detect changed credentials. |
| FR-006 | On edit, an empty secret retains the saved value. Mask keys in the UI except the final four characters. Destination edits that change who receives backups require authority over all affected scopes. |
| FR-007 | Only an admin or eligible destination creator may edit or delete it. Reject deletion while any schedule uses it, including paused schedules. |
| FR-008 | Save a name, scope, destination, optional extra prefix, hourly/daily/weekly cadence, local time for daily and weekly runs, weekday for weekly runs, retention from 1 through 365 inclusive, and an attachment switch initially on. Use workspace local time. |
| FR-009 | An explicitly chosen empty selection means all current workspace collections including private collections, excluding personal collections. Only admins may select this scope, including during edits. |
| FR-010 | Each run makes a full copy of its current scope, including newly added pages and descendants. Schedules continue when creators leave, are suspended or lose access. |
| FR-011 | Admins may manage every schedule. With delegation enabled, a manager of any selected collection may inspect the schedule, change timing, name or retention, pause, resume, run or delete it. Show visible collections in the picker. Managers may add only collections they manage. Changing delivery location requires management of the entire resulting and previously covered scope. |
| FR-012 | Run now starts immediately for an active schedule. While a run is active, ignore another start and explain the existing run in a toast. |
| FR-013 | After success, delete that schedule’s surplus archives oldest first. Restrict deletion to its own archives within its own folder. |
| FR-014 | Retain 90 days of history per schedule with start, duration, path, size and outcome as applicable. Distinguish Complete, Failed with provider diagnostic, and Skipped because paused. |
| FR-015 | On the third consecutive failure, notify the creator if still eligible and all current workspace admins by email and in-app notification. A success resets the streak. |
| FR-016 | Produce a version 2 JSON export zip with metadata.json and each selected collection’s JSON, hierarchy, pages, original page IDs and URL IDs, and attachment identities. Include attachment files when enabled. |
| FR-017 | Use the destination prefix, then schedule prefix or schedule slug, then a UTC timestamp ending in .zip, for example outline/nightly-departments/2027-02-02T02-00-04Z.zip. |
| FR-018 | Include manifest.json recording workspace ID, schedule ID, run time and each payload path and SHA-256 digest. Store its HMAC-SHA256 signature in manifest.sig, using a workspace-specific key derived from the workspace ID and server secret. |
| FR-019 | From the collection menu, browse authorized archives under the selected destination prefix, newest first, with schedule name, size and time. Alternatively accept an uploaded backup or Settings → Export → JSON zip. |
| FR-020 | Offer Restore as new collection using existing JSON import behavior and fresh page identities. Restore in place requires an existing target and defaults to the archived collection if available and authorized. For a multi-collection archive, let the user select the source collection before choosing its target. |
| FR-021 | In place, match by original page ID. Restore title, content and hierarchy of matching pages as a new revision. Revive trashed or retained deleted rows and recreate missing pages with original IDs and URL IDs. Preserve existing links, mentions, stars, bookmarks and pins. Merge archive positions while preserving later pages. Reflect the restored content in collaboration and search. |
| FR-022 | Reuse authorized existing attachments with matching IDs and restore their references. Import missing attachments from included files and reconnect references. |
| FR-023 | Before any content write verify workspace signature and every payload digest. On integrity failure stop with “This archive was changed after it was created”. Apply archive size, entry-count and expanded-data limits before or during reading. |
| FR-024 | Accept legacy and ordinary JSON exports without a manifest in either mode, label them “Created outside Scheduled Backups”, and apply the same identity and permission checks. |
| FR-025 | Run recovery in the background. Show counts of restored pages and attachments, completion summary and target collection link. |
| FR-026 | Require authentication for management and recovery through the UI and automation. Admins control workspace enablement and the default-on “Collection managers can set up backups” setting. With delegation off, setup and schedule management are admin-only. Viewers and guests cannot open settings. Authorized collection readers see the most recent successful backup on Overview after completion. |
| FR-027 | Admins and members allowed to create collections may restore as new. Admins and target managers may restore in place. Require source access for destination-based restores and authority over every existing page and attachment affected, including moved pages. An uploaded archive cannot confer access to existing records. |
| FR-028 | Gate cloud beta by workspace from 1 February 2027. Target GA on 20 April 2027 for Business and Enterprise, with hourly cloud schedules exclusive to Enterprise. Self-hosted backups work with existing workers and scheduling, enabled by default unless BACKUPS_ENABLED=false. Enforce the configurable BACKUP_MAX_ARCHIVE_SIZE (default 20 GB) with an explicit oversize failure. |
| FR-029 | Audit destination and schedule creation, update and deletion, run requests and restores with actor, IP and changed fields for user actions. Exclude secrets. Report run counts by outcome, duration, size, restore duration and connection-check failures by provider. |
| FR-030 | Disabling backups blocks new checks, runs and restores for that workspace. Support authenticated automation for destination list/read/create/update/delete/check, schedule list/read/create/update/delete/run/pause/resume, archive listing and restore with the same permissions as the UI. |

### Key Entities

- **Destination** — A workspace’s connection to customer storage. Records creator, settings, credential choice and most recent connection check.
- **Schedule** — A workspace-owned instruction to back up a collection set to one destination. Records frequency, folder, retention, attachment preference, creator, pause state and most recent run.
- **Run** — A backup or restore attempt, attributed to its workspace, schedule when applicable and initiating user for manual work. Records archive location, size, timing, outcome, diagnostic and verification status (verified, failed or unverified).
- **Archive** — A point-in-time copy containing recoverable collection structure, page identities, content and optional files. A scheduled archive also carries evidence of origin and integrity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 20% of Business and Enterprise workspaces have an active schedule 60 days after GA.
- **SC-002** — At least 95% of scheduled backup attempts succeed. Median duration is under three minutes for workspaces under 5 GB.
- **SC-003** — Across the two quarters following GA, zero support tickets tagged restore report broken links after recovery.
- **SC-004** — At least 30% of telemetry-reporting self-hosted instances have a schedule within 90 days of GA.
- **SC-005** — In the Runbooks acceptance exercise, all 300 restored URLs open their original pages and all sampled mentions, stars, pins and bookmarks resolve. The edited page can be reverted and the later addition retains its content and location.

## Assumptions

- Whole-workspace backups exclude personal collections without an opt-in. SFTP, Google Drive and Dropbox are deferred without setting their relative priority. Retention is count-only. Members, viewers and guests who may read a scheduled collection may see its last successful backup.
- This release covers full archives and collection recovery of pages, with bucket-managed encryption. Incremental copies, Outline client-side encryption and paragraph or revision selection are out of scope.
- Where shared management conflicts with collection access, authority to maintain timing does not grant authority to disclose content. Removing a collection requires managing it. A manager who manages only part of a schedule may maintain its timing but may not change its effective folder through a rename. Browsing reveals only archives whose contents the caller can access, with admins acting for their workspace.
- To reconcile Terraform drift detection with shared destination access, expose saved settings and a comparable credential version to automation and keep the secret write-only. This departs from the PRD’s literal full-key readback. Retain original provider diagnostics except sensitive data, with bounded response size. Only workspace-authorized storage endpoints and customer-scoped identities are eligible for connection checks and archive operations. Private storage requires network reachability from the deployment.
- One source collection restores to one target per operation. Existing pages moved elsewhere require management of both collections. Missing files intentionally omitted from a backup are reported in the summary when there is no authorized existing attachment to reuse.
- Paused schedules must be resumed before Run now. A skipped occurrence does not count as a failure. Notify once per failure streak. In a repeated local hour, a daily or weekly schedule runs once; in a missing local hour it runs at the next valid local time. Due schedules are picked up within five minutes when the service is available.
- The 40 GB recovery example assumes the operator raised the default 20 GB limit. Signed archive verification depends on continued access to the corresponding workspace signing key.
