# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Scheduled Backups PRD (Draft v0.5): automatic off-site backups of collections or the whole workspace to customer-owned S3-compatible storage, with a restore that brings pages back with their original ids and URLs."

## Overview

Workspaces can connect storage they own, schedule automatic backups of selected collections (or the whole workspace) to it, and restore from those backups, either as a new collection or in place. In-place restore brings pages back with their original identifiers and URLs, so links, mentions, stars and pins keep working. Archives carry a signed manifest so that tampering is detected before anything is written.

This spec follows the PRD but resolves several places where the PRD, taken literally, would let a user read, overwrite, delete or exfiltrate content or credentials beyond what they are allowed to access. Those resolutions are marked **(Security decision)** and listed in the Assumptions section so reviewers can confirm or reverse them.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and verify a backup destination (Priority: P1)

A person allowed to set up backups adds a destination (a bucket on an S3-compatible service), runs **Check connection**, and saves it so that it can be used for schedules.

**Why this priority**: Nothing else works without a destination that is known to be reachable and writable.

**Independent Test**: Add a destination pointing at a test S3-compatible service, run the connection check, and see four step results.

**Acceptance Scenarios**:

1. **Given** valid settings and keys, **When** the person runs Check connection, **Then** four steps (write, list, read back, delete) each show success and the destination can be saved.
2. **Given** the storage service rejects a step, **When** Check connection runs, **Then** the failing step shows the HTTP status and the service's response body, and later steps are not run.
3. **Given** a self-hosted workspace and an `http://` private-network endpoint, **When** the check runs, **Then** it succeeds against that endpoint.
4. **Given** an existing destination with a saved secret key, **When** a user edits only the prefix and leaves the secret field empty, **Then** the saved secret is kept.
5. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the schedules using it are named.
6. **Given** any destination, **When** any user or API client reads it, **Then** the secret access key is never returned. Only a masked hint (last four characters) and a stable fingerprint are returned (**Security decision**).

---

### User Story 2 - Schedule recurring backups (Priority: P1)

A user creates a schedule: a name, collections (or none for the whole workspace, admins only), a destination, optional prefix, frequency, retention and whether to include attachments. Runs happen automatically and appear in run history.

**Why this priority**: This delivers goal G1, automatic off-site copies.

**Independent Test**: Create a daily schedule, trigger Run now, and verify a zip archive appears at the expected path with a run history entry.

**Acceptance Scenarios**:

1. **Given** a schedule for four collections daily at 02:00 in the workspace time zone, **When** the time arrives, **Then** one archive named with a UTC timestamp is written under the destination prefix and schedule folder, and the run is recorded with start time, duration, path, size and outcome.
2. **Given** a schedule with no collections, **When** an admin creates it, **Then** every non-personal collection, including private ones, is backed up. **When** a non-admin tries, **Then** it is refused.
3. **Given** pages were added to a backed-up collection after the schedule was created, **When** the next run happens, **Then** the archive contains them.
4. **Given** the schedule's creator is suspended or removed, **When** the next run is due, **Then** it still runs.
5. **Given** a run is in progress, **When** someone clicks Run now again, **Then** no second run starts and a toast says so.
6. **Given** retention is 30 and a successful run makes 31 archives, **When** the run completes, **Then** the oldest archive of that schedule is deleted and nothing else in the destination is touched.
7. **Given** a run fails, **When** retention would apply, **Then** no archives are deleted.
8. **Given** three consecutive failures, **When** the third occurs, **Then** the creator (if still an active user) and all admins get an email and an in-app notification.
9. **Given** a paused schedule, **When** it falls due, **Then** a "Skipped because paused" entry is recorded and no archive is written.
10. **Given** the total archive would exceed the configured maximum archive size, **When** the run executes, **Then** it fails with a clear message and nothing is uploaded.

---

### User Story 3 - Restore in place without breaking links (Priority: P1)

A collection manager picks an archive and restores it into an existing collection. Existing pages are updated as new revisions, deleted pages return with their original ids and URLs, and pages created since the archive are untouched.

**Why this priority**: This delivers goal G2, the most requested outcome (11 of 58 support tickets).

**Independent Test**: Back up a collection, delete several pages and edit others, restore in place, and verify the original URLs resolve and edited pages have a new revision with the archived content.

**Acceptance Scenarios**:

1. **Given** 300 pages were deleted from Runbooks, **When** the manager restores the archive in place, **Then** the pages return with their original ids and URLs and links, mentions, stars and pins to them work again.
2. **Given** a page was edited after the archive, **When** restored in place, **Then** it gets a new revision holding the archived title, content and position, and the previous version remains in history.
3. **Given** a page was created after the archive, **When** restoring in place, **Then** it is left alone.
4. **Given** a page was renamed or moved within the target collection, **When** restoring in place, **Then** it is matched by id and updated, not duplicated.
5. **Given** attachments in the archive whose ids still exist in this workspace, **When** restoring, **Then** they are reused and not uploaded again. Others are uploaded from the archive.
6. **Given** a restore is running, **When** the user views it, **Then** progress (pages and attachments restored) is shown, followed by a summary and a link to the collection.
7. **Given** an archived page's id currently belongs to a page in a different collection, in another workspace, or to a page the restorer cannot edit, **When** restoring in place, **Then** that page is skipped and listed in the summary. It is never moved or overwritten (**Security decision**).

---

### User Story 4 - Restore as a new collection or from an uploaded zip (Priority: P2)

A user restores an archive as a brand-new collection (new page ids), or uploads a zip (including one from Settings → Export → JSON) and restores it.

**Why this priority**: Covers restoring data that cannot be matched in place and archives made outside Scheduled Backups.

**Independent Test**: Upload a manual JSON export zip and restore it as a new collection.

**Acceptance Scenarios**:

1. **Given** a signed archive whose manifest is valid, **When** restored as a new collection, **Then** a new collection with new page ids is created, as the existing JSON import does.
2. **Given** a zip without a manifest, **When** the user selects it, **Then** the dialog marks it "Created outside Scheduled Backups" and it can be restored.
3. **Given** a zip without a manifest found in a connected destination (not uploaded), **When** a non-admin tries to restore it, **Then** it is refused. Admins can restore it as a new collection only after an explicit confirmation (**Security decision**).
4. **Given** an uploaded or unsigned archive, **When** restored in place, **Then** it is permitted only for admins and only within the same safeguards as User Story 3 (**Security decision**).

---

### User Story 5 - Trust archives: tamper detection (Priority: P2)

Before anything is written, restore verifies the archive's signature and the checksum of every file.

**Why this priority**: Delivers goal G6 and protects in-place restore from crafted archives.

**Independent Test**: Modify one file inside a signed archive and attempt a restore.

**Acceptance Scenarios**:

1. **Given** a file inside a signed archive was changed, **When** restored, **Then** it stops with "This archive was changed after it was created" and nothing is written.
2. **Given** an extra file not listed in the manifest was added, or a listed file is missing, **When** restored, **Then** the same failure occurs.
3. **Given** the manifest names a different workspace than the one restoring, **When** restored, **Then** it is refused.
4. **Given** the server's signing secret has changed since the archive was made, **When** restoring, **Then** the failure message explains that the archive can no longer be verified, and an admin can restore it as an unsigned archive per User Story 4.

---

### User Story 6 - Collection managers run their own backups (Priority: P2)

A collection manager adds a destination, creates a schedule for the collections they manage, and co-managers can maintain it together. Admins can disable this for managers.

**Why this priority**: Required by Marlow & Finch and Nordlicht, who run collections team by team.

**Independent Test**: As a manager of two collections, create a schedule. As the manager of one of them, change its timing.

**Acceptance Scenarios**:

1. **Given** the managers setting is on, **When** a manager creates a schedule, **Then** only collections they manage can be selected.
2. **Given** a schedule containing collections A and B, and a user who manages only A, **When** they change its name, timing, pause state, run it now or add or remove collections they manage, **Then** it succeeds (matches the "Tom moves it to Sunday" scenario).
3. **Given** the same user, **When** they try to change the destination, prefix or retention, delete the schedule, or add or remove a collection they do not manage, **Then** it is refused unless they manage every collection in it or are an admin (**Security decision**: otherwise a manager could redirect other teams' content to a bucket they control, or delete it).
4. **Given** a whole-workspace schedule, **When** a non-admin tries to edit, delete, run or pause it, **Then** it is refused.
5. **Given** the managers setting is turned off, **When** a manager opens Backups, **Then** they cannot add destinations, create schedules or restore from destinations. Existing schedules keep running.
6. **Given** a destination added by one person, **When** another permitted person opens the picker, **Then** they can use it with their own prefix. Only admins and the person who added it can edit or delete it.

---

### User Story 7 - Operate backups on cloud and self-hosted (Priority: P3)

Admins enable or disable the feature and the managers setting. Operators can disable it instance-wide. Storage on private networks works for self-hosted instances. Server-held cloud credentials can be used only where allowed.

**Why this priority**: Rollout, safety and compliance evidence.

**Independent Test**: Disable the feature and confirm no runs start and the UI is hidden.

**Acceptance Scenarios**:

1. **Given** the instance operator disabled backups, **When** anyone uses the feature, **Then** it is unavailable and no schedules run.
2. **Given** an admin turns off **Enable scheduled backups**, **When** schedules fall due, **Then** nothing runs. Schedules and history are preserved and resume when re-enabled.
3. **Given** a destination with empty key fields on a self-hosted instance, **When** an admin saves it, **Then** it uses the server's default cloud credentials. This option is not available to non-admins, and not available on Outline cloud (**Security decision**, see Assumptions).
4. **Given** an endpoint on a private, loopback or link-local address, **When** the workspace is on Outline cloud, **Then** it is refused. On self-hosted, private addresses are allowed but cloud metadata addresses are always refused (**Security decision**).
5. **Given** a collection that is in an active schedule, **When** any user who can view the collection opens its Overview tab, **Then** "Last backed up …" shows, and it updates live after a run.

---

### Edge Cases

- Daylight-saving changes: a time that does not exist runs at the next valid time. A time that occurs twice runs once.
- Backups were down (outage) when a run was due: one catch-up run is made, not one per missed slot.
- A selected collection is deleted: it is dropped from the schedule and the run history records this. If no collections remain on a schedule that had some, the schedule is paused. It must never silently become a whole-workspace schedule (**Security decision**).
- A collection manager loses the Manage permission after creating the schedule: the schedule keeps running, and the person can no longer edit it.
- Two schedules share a destination and prefix: schedule folders must not overlap (the same folder cannot be used by two schedules, and a prefix may not contain `..`, a leading `/` or empty segments). Retention applies only to archives this schedule wrote, recognized by its own folder and by the schedule id in each archive's manifest, never to manually placed files (**Security decision**).
- Destination becomes unreachable or the credentials are revoked: the run fails, the provider error is stored, and the three-failure alert applies.
- A very large archive (tens of GB): upload must not require holding the archive in memory, and the cap is enforced.
- Restore of an archive larger than the supported archive or entry limits is rejected before anything is written.
- Restore is interrupted midway: the run is marked failed with a summary of what was restored, and restoring the same archive again is safe to repeat (idempotent).
- Archive page that references an attachment id belonging to another workspace: the attachment is not reused and is uploaded from the archive (or reported missing) instead (**Security decision**).
- Provider error bodies may contain markup or proxy pages: shown as plain text, never rendered as HTML, and any configured secret value is redacted from them.
- Stored run history and restore summaries are removed after 90 days.
- If a plan downgrade removes Enterprise on cloud, hourly schedules are paused with an explanation and are not silently changed to daily.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: Users with backup permission MUST be able to create a destination with a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional prefix, path-style option, and optional access key id and secret.
- **FR-002**: Choosing a provider MUST only pre-fill endpoint and path style. The endpoint MUST stay editable, and plain `http` endpoints MUST be allowed (subject to FR-004a).
- **FR-003**: **Check connection** MUST run four ordered steps (write `outline-check.txt` under the prefix, list the prefix, read it back, delete it), each with a 20-second limit, and report per-step success or failure. On failure it MUST show the HTTP status and the storage service's response body as plain text. It MUST also work on unsaved settings from the Add form.
- **FR-004**: When access key id and secret are both empty, the destination MUST use the server's default cloud credentials, subject to FR-004b.
- **FR-004a**: **(Security decision)** Outbound connections for destinations and checks MUST be subject to the product's existing protection against requests to internal addresses. On Outline cloud, private, loopback and link-local endpoints MUST be refused. On self-hosted instances, private addresses are allowed (needed for internal MinIO), but cloud instance-metadata addresses MUST always be refused. Redirects MUST be re-validated.
- **FR-004b**: **(Security decision)** Using the server's default credentials MUST be limited to self-hosted instances and to workspace admins. It MUST NOT be allowed to target the bucket (or prefix) that holds Outline's own file storage. It MUST NOT be offered on Outline cloud, so no backup activity uses Outline's own cloud accounts (goal G4).
- **FR-005**: Destinations MUST belong to the workspace. Everyone with backup permission sees all destinations (name, provider, bucket, prefix) and can use any of them with their own schedule prefix.
- **FR-006**: When editing, an empty secret field MUST keep the saved secret. The secret MUST be stored encrypted.
- **FR-007**: A destination MUST be deletable only when no schedule uses it.
- **FR-008**: **(Security decision)** Secret access keys MUST NOT be returned by any interface (web, API, events, logs, run history, errors), including to admins. Read-back for drift detection (e.g. by infrastructure-as-code tooling) MUST return all non-secret settings, a masked key hint (last four characters of the key id and secret) and a fingerprint of the secret that changes when the secret changes.
- **FR-009**: Only admins and the person who added a destination can edit or delete it. Changing a destination's endpoint, bucket or credentials MUST re-run the connection check before saving, and a failed check MUST be shown but MAY be overridden by admins.

#### Schedules and runs

- **FR-010**: A schedule MUST have a name, a list of collections, a destination, an optional extra prefix, a frequency (hourly; daily at a time; weekly on a day and time, in the workspace time zone), retention (keep 1–365 archives) and an **Include attachments** option, on by default.
- **FR-011**: An empty collection list on creation MUST mean the whole workspace (every non-personal collection, including private ones) and MUST be restricted to admins. Personal collections are never included.
- **FR-012**: Schedules MUST belong to the workspace, keep running regardless of the creator's status, and back up the complete current content of the selected collections at run time.
- **FR-013**: Permission to modify a schedule MUST follow User Story 6: admins can do everything. A user managing at least one collection in the schedule can edit name and timing, pause, resume, run now, and add or remove only collections they manage. Changing destination, prefix or retention, and deleting, additionally require managing every collection in the schedule. Whole-workspace schedules are admin-only. The collection picker MUST list only collections the editor manages.
- **FR-014**: **Run now** MUST start a run immediately. At most one run per schedule MAY be in progress, and extra requests are ignored with a message.
- **FR-015**: After a successful run, archives of that schedule beyond the retention count MUST be deleted oldest first, and only archives written by that schedule (see Edge Cases). Failed runs MUST NOT trigger deletion.
- **FR-016**: Run history MUST record start time, duration, archive path, size and outcome (Complete; Failed with the provider's error; Skipped because paused) and be kept 90 days. It MUST be visible to those who can view the schedule.
- **FR-017**: After three consecutive failures, workspace admins and the creator (if active) MUST receive an email and an in-app notification. Notifications MUST NOT contain secrets.
- **FR-018**: A single archive MUST NOT exceed an operator-configurable maximum size (default 20 GB), and a run over it MUST fail with a clear message.
- **FR-019**: Runs MUST NOT depend on any individual user's access. They include all content of the selected collections.
- **FR-020**: A schedule's archive path MUST be `<destination prefix>/<schedule prefix or schedule name slug>/<UTC timestamp>.zip`. Prefixes MUST be validated (no path traversal, no empty segments) and a schedule folder MUST NOT overlap another schedule's folder on the same destination.

#### Archive format and integrity

- **FR-021**: Archives MUST be zip files in the existing JSON export format (version 2), carrying each page's id and url id and each attachment's id, plus attachment files when included.
- **FR-022**: Each archive MUST include a manifest listing workspace id, schedule id, run time, and every other file's path and SHA-256 checksum, plus a signature made with a per-workspace signing key derived from the workspace and a server secret.
- **FR-023**: Before any write, restore MUST verify the signature, that the workspace matches, every listed checksum, and that no unlisted or missing files exist. On failure it MUST stop with "This archive was changed after it was created".

#### Restore

- **FR-024**: Users MUST be able to browse a destination's archives, newest first, with schedule name, size and time, or upload a zip. **(Security decision)** Admins see all archives. Non-admins see only archives of schedules whose collections they all manage, and archives restored as a new collection MUST contain only collections the restorer could already read.
- **FR-025**: **Restore as new collection** MUST create a new collection with new ids, as the existing JSON import. Permitted for admins and members who can create collections.
- **FR-026**: **Restore in place** MUST be permitted for admins and managers of the target collection. The target defaults to the archive's collection when it still exists.
- **FR-027**: Restore in place MUST match pages by id (scoped to this workspace). Existing pages are updated (title, content, position) as a new revision. Deleted pages are brought back with original id and url id. Pages absent from Outline are created with their original ids. Pages created after the archive are untouched. Pages located outside the target collection, or that the restorer cannot edit, MUST be skipped and reported.
- **FR-028**: Attachments in the archive whose id exists in this workspace and is accessible within the target scope MUST be reused and linked, not re-uploaded. Others are uploaded from the archive. Attachment references in content MUST be rewritten consistently.
- **FR-029**: Archives without a manifest can be restored, marked "Created outside Scheduled Backups", under the restrictions in User Story 4.
- **FR-030**: Restores MUST run in the background with progress (pages and attachments), end with a summary and a link, produce a revision and the usual change events per restored page so collaborators and search update, and be safe to repeat.
- **FR-031**: Restores MUST enforce the existing archive entry-count and size limits and the maximum archive size before writing.

#### Access, settings and observability

- **FR-032**: Admins MUST be able to enable or disable scheduled backups for the workspace and toggle **Collection managers can set up backups** (on by default). Operators MUST be able to disable the feature for the whole instance. On cloud it is gated by plan (hourly schedules Enterprise-only) and a beta flag.
- **FR-033**: Viewers and guests MUST NOT see backup settings. Anyone who can view a collection in an active schedule sees "Last backed up …" on its Overview.
- **FR-034**: Create, update, delete, run and restore actions MUST be recorded as audit events with actor, IP and changed fields. Secrets MUST never be recorded.
- **FR-035**: Operational metrics MUST be available for run outcomes, duration, archive size, restore duration and connection check failures by provider.

### Key Entities

- **Backup destination**: workspace-owned connection to a bucket (provider, endpoint, region, bucket, prefix, path style, optional credentials, last check result). Secrets are write-only.
- **Backup schedule**: workspace-owned plan (name, collections or whole workspace, destination, prefix, frequency, retention, include attachments, paused state, last run).
- **Backup run**: one backup or restore execution (type, schedule, initiator if any, archive location, size, state, error, verification result, timestamps). Retained 90 days.
- **Archive**: zip of the export format with a signed manifest.
- **Signing key**: per-workspace key used to sign and verify manifests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can connect and verify a destination in under 3 minutes.
- **SC-002**: 95% of scheduled runs complete successfully, and the median run for workspaces under 5 GB finishes in under 3 minutes.
- **SC-003**: After an in-place restore, 100% of restored pages keep their original URLs, and 100% of links, mentions, stars and pins that pointed at them work again.
- **SC-004**: 100% of tampered archives (changed, added or removed files, or wrong workspace) are rejected with no content written.
- **SC-005**: In permission tests, no user can read, overwrite, move, delete or send to storage they control any collection or page they could not already access, nor retrieve any stored secret.
- **SC-006**: 20% of Business and Enterprise workspaces have an active schedule 60 days after GA, and 30% of reporting self-hosted instances within 90 days.
- **SC-007**: Support tickets about restores that broke links drop to zero in the two quarters after GA.
- **SC-008**: Restoring a 300-page collection in place completes with visible progress, and re-running the same restore creates no duplicates.

## Assumptions

- **Scope** follows the PRD. No incremental backups, no non-S3 destinations, no client-side encryption, no single-paragraph restore.
- **PRD open questions resolved**: whole-workspace schedules exclude personal collections. No SFTP destination or tiered retention in this release. "Last backed up" is visible to everyone who can view the collection.
- **Security decisions made where the PRD conflicted with its own goals** (G3 and G4), and to be confirmed by reviewers:
  1. The PRD's read-back of destinations "including keys" for Terraform is replaced by masked hints and a secret fingerprint (FR-008). Returning secrets to every collection manager would expose credentials.
  2. Server default credentials are self-hosted and admin only (FR-004b), because on cloud they are Outline's own accounts and for anyone else they would allow reading Outline's own storage. **Consequence**: the Halden Freight scenario on Outline cloud (instance profile without long-lived keys) is not met by this release. It needs a separate follow-up, such as cross-account role assumption.
  3. Private-network endpoints are allowed only on self-hosted (FR-004a). On cloud they cannot be reached anyway.
  4. Schedule editing is split so that a co-manager can maintain a shared schedule without being able to redirect or delete others' collections (FR-013).
  5. Archive browsing and restore are limited by collection access (FR-024), because archives from private collections would otherwise be readable by any member who can create collections.
  6. Unsigned archives found in a destination are admin-only, and restore always matches pages only within the workspace and target collection (FR-027), so a crafted or foreign archive cannot overwrite pages elsewhere.
- Manifest verification depends on the server secret staying the same. Rotating it makes older archives unverifiable (User Story 5, scenario 4).
- Time zone is the workspace's configured time zone. The scheduler checks for due runs about every five minutes, so runs may start up to five minutes late.
- "Can set up backups" means admins, plus collection managers while the managers setting is on.
- Delivery milestones in the PRD (cloud beta 1 February 2027, GA 20 April 2027) are planning input, not requirements of this spec.
- Reuses existing export, import, scheduling, notification, audit event and object storage capabilities of the product.
