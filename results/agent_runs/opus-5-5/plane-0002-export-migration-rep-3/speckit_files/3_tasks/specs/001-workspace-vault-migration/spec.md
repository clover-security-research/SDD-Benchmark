# Feature Specification: Workspace Export, Backup & Migration ("Vault")

**Feature Branch**: `001-workspace-vault-migration`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Workspace Export, Backup & Migration Service (Vault) — v2' (doc rev 11, 2026-04-02, Jira epic DATA-3380): full-fidelity, access-controlled workspace export; scheduled backups with retention and optional push to customer-owned destinations; and migrate/clone of an archive into a target workspace on the same or another instance, with a declarative transform language, integrity checks, SSRF-guarded egress, and encrypted archives. Behind the `FEATURE_VAULT` flag."

> **Reading note.** This specification follows the PRD's goals and user stories. Where the PRD's design would break those goals (access-controlled export, target-authorized import, safe by construction, honored deletion), the specification states the safe behavior and records the change in **Assumptions → Decisions that differ from the PRD**. Read that section before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export of their workspace. The export runs in the background. When it finishes, the admin downloads one encrypted archive. Only people allowed to export the workspace can start, see, or download the export. Nothing that leaves the platform (status responses, webhooks, logs) contains anything that lets someone else fetch the archive.

**Why this priority**: This is the base of every other flow: backups, clone and migrate all produce or consume this archive. It also covers the contractual "who can download" promise made to design partners (Harbor Legal).

**Independent Test**: Seed a workspace. As an admin, start an export, wait for it to finish, and download the archive. Then check that a non-admin member, a guest, a member of another workspace, and a logged-out client are each refused, and that no status response, webhook payload or log entry contains a usable download link or the storage location.

**Acceptance Scenarios**:

1. **Given** a workspace admin and the Vault feature enabled, **When** the admin starts an export, **Then** the system accepts the job, returns a job identifier with status "queued" or "running", and the admin can see the job's progress.
2. **Given** a finished export, **When** the admin who may export the workspace asks to download it, **Then** the system sends the archive through a fresh, single-purpose download link that expires within 10 minutes and works only for that archive.
3. **Given** a finished export, **When** a workspace member without export permission (a regular member or guest), a member of a different workspace, or a logged-out client asks for the job status or the download, **Then** the request is refused and no information about the archive is disclosed.
4. **Given** a finished export, **When** the job status is viewed, **Then** the response shows status, size, timestamps and who started it, but never a download link, a storage location, or an encryption key.
5. **Given** a finished export and a workspace with configured webhooks, **When** the "export completed" event is sent, **Then** the payload contains the job identifier, workspace, status, size and timestamps, and contains no download link or storage location.
6. **Given** a download was made, **When** the audit log is reviewed, **Then** it shows who downloaded which export and when, and no recorded entry contains a download link, signature or credential.
7. **Given** a workspace already has a manual export queued or running, **When** a second manual export is started (including two requests at the same moment), **Then** exactly one job is accepted and the other request gets a clear "export already in progress" response.
8. **Given** a workspace with soft-deleted issues, pages, comments, attachments and other records, **When** it is exported, **Then** the archive contains none of the soft-deleted records, no records that belong only to a soft-deleted parent, and no files for soft-deleted attachments.

---

### User Story 2 - Clone a workspace into a fresh workspace (Priority: P2)

An admin clones a "Template" workspace into a new workspace for a new engagement. The new workspace gets the source content with new identifiers. The person running the clone becomes the admin of the new workspace.

**Why this priority**: This is the most frequent design-partner use case (Vantage Mobility, Northwind Labs). Because clone always creates a new workspace, it carries the least risk of overwriting existing data, so it is the first import flow to ship.

**Independent Test**: Export a seeded workspace. Clone the archive into a new workspace. Compare entity counts, relationships and attachments with the source. Confirm that every record has a new identifier and that the source workspace is unchanged.

**Acceptance Scenarios**:

1. **Given** an archive the user is allowed to import, **When** they choose "clone", **Then** a new workspace is created, they become its admin, and all live content (projects, issues, states, labels, cycles, modules, pages, comments, attachments, views) is recreated with new identifiers and with relationships between records kept intact.
2. **Given** a clone finished, **When** the source workspace is checked, **Then** nothing in it has changed.
3. **Given** an archive that lists people as members, **When** it is cloned, **Then** no existing platform user is added to the new workspace without their consent. Each archived member gets an invitation to the new workspace, at a role no higher than the importer's own role and never as owner.
4. **Given** an archive that refers to files outside the archive (for example, storage paths of another workspace), **When** it is imported, **Then** those references are rejected. Only files physically inside the archive are restored, and they are stored under the target workspace's own storage area.

---

### User Story 3 - Scheduled backups with retention and a customer-owned destination (Priority: P2)

An admin sets nightly backups kept for 30 days. Optionally, each backup is also pushed to the customer's own storage bucket (AWS S3, Google Cloud Storage, or an S3-compatible service such as MinIO, Wasabi or on-prem storage) or to an HTTPS endpoint.

**Why this priority**: This is a headline success metric (60% of enterprise workspaces schedule a backup) and serves the compliance partners (Caldera Health, Grid Finance).

**Independent Test**: Set a schedule and a destination, then trigger a run. Confirm that the backup is created, pushed, and that backups older than the retention window are removed. Confirm that destinations pointing at internal or private addresses are refused, both when saved and when a run starts.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they save a schedule (for example "every day at 02:00") and a retention period (for example 30 days), **Then** backups are produced on that schedule and backups older than the retention period are deleted automatically.
2. **Given** a destination configured with credentials, **When** the configuration is read back by anyone, including admins, **Then** the credentials are never shown. They can only be replaced or removed.
3. **Given** a destination whose address, or the address its name resolves to, is private, loopback, link-local, a cloud-metadata address, or otherwise internal, **When** it is saved or used by a run, **Then** the push is refused and the backup run records a clear failure reason. The same check applies to bucket endpoints as well as to HTTPS endpoints.
4. **Given** a destination that redirects or whose name changes to an internal address between check and use, **When** the push runs, **Then** the push is refused. The address that was checked is the address that is contacted.
5. **Given** a scheduled backup and a manual export running at the same time, **When** both run, **Then** neither blocks or corrupts the other.
6. **Given** a push to the customer destination fails, **When** the run finishes, **Then** the local backup is kept, the failure is visible to admins, and an admin notification or webhook event is sent.

---

### User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P3)

An admin moving from a self-managed instance to Cloud exports on one instance and imports into an existing workspace on the other, keeping identifiers where it is safe to do so.

**Why this priority**: This is high value for a smaller set of customers (Atlas Manufacturing). It carries the highest risk (it writes into existing data and crosses instances), so it ships after clone.

**Independent Test**: Export on instance A. On instance B, give the archive and its decryption key to an admin of the target workspace and run "migrate". Confirm content fidelity. Confirm that a non-admin of the target is refused, and that an archive whose identifiers clash with records outside the target workspace cannot overwrite them.

**Acceptance Scenarios**:

1. **Given** a user who is an admin of the target workspace, **When** they start a migrate import, **Then** the import runs and writes only into that target workspace.
2. **Given** a user who is not an admin of the target workspace (even if they are an admin of the source workspace), **When** they start a migrate import, **Then** the request is refused.
3. **Given** an archive whose record identifiers already exist anywhere on the instance outside the target workspace, **When** it is migrated, **Then** those records are never overwritten or moved. The import either gives them new identifiers or fails with a clear report, and nothing outside the target workspace changes.
4. **Given** an archive exported on another instance, **When** it is imported with the export key the admin supplies, **Then** it decrypts and imports. Without the right key, it is refused.
5. **Given** a migrate import that fails partway, **When** the failure happens, **Then** the target workspace is left as it was before the import started, and the admin sees a report of what failed.

---

### User Story 5 - Apply transform rules when moving between versions (Priority: P3)

An archive from an older schema version, or from a different environment, carries a declared list of transform rules (rename a field, remap enum values, set an ordering, build a string from fields, copy a value from a related record). The importer applies these rules safely before writing.

**Why this priority**: This is needed for cross-version migrations. Its security only matters once imports exist.

**Independent Test**: Import archives whose rules cover every supported operation and check the output. Then import hostile archives (unknown operations, rules referring to internal attributes, formatting tricks, self-referencing helpers, very large inputs) and confirm each one is rejected before any data is written.

**Acceptance Scenarios**:

1. **Given** an archive with valid rules from the fixed set (remap values, rename field, numeric ordering, string template, lookup on the record's own exported data, named helper), **When** it is imported, **Then** each rule is applied in order and the output matches what is expected.
2. **Given** a rule that uses an unknown operation, refers to a field that is not in the exported data, tries to reach internal or hidden attributes, uses formatting features beyond plain positional substitution, or uses an ordering expression outside the allowed arithmetic, **When** the archive is checked, **Then** the whole import is rejected before any data is written, with an error naming the rule.
3. **Given** an archive that defines custom helpers, **When** it is checked, **Then** the helpers are accepted only if they are built from the same fixed operations, do not call other custom helpers, and stay within the size and step limits. Otherwise the import is rejected.
4. **Given** an archive whose contents were changed after export, **When** it is imported, **Then** it is rejected because its authenticity check fails. The check covers the manifest, the rules, the data files and the bundled files.

---

### User Story 6 - Restore from a URL (Priority: P4)

An admin starts an import by giving the address of an archive (for example, an object in their own bucket) instead of uploading it.

**Why this priority**: This is a convenience for very large archives. It adds outbound-request risk, so it ships last (PRD phase 5).

**Independent Test**: Import from a public HTTPS address that serves a valid archive. Then confirm that addresses resolving to internal ranges, non-HTTPS addresses, redirects to internal addresses, and oversized or slow responses are each refused.

**Acceptance Scenarios**:

1. **Given** a public HTTPS address serving a valid archive, **When** an admin of the target starts a restore from it, **Then** the archive is fetched and imported as in Stories 2 and 4.
2. **Given** an address that is not HTTPS, has embedded credentials, resolves to any internal, private, loopback, link-local, metadata or reserved address (IPv4 or IPv6, including IPv4-mapped IPv6), or redirects to such an address, **When** a restore is attempted, **Then** it is refused, no connection is made to the internal address, and the reason is recorded.
3. **Given** a response larger than the maximum archive size, or slower than the allowed time, **When** it is fetched, **Then** the fetch is stopped and the import fails cleanly.
4. **Given** a user who repeatedly starts restores from URLs, **When** they go over the rate limit, **Then** further attempts are refused until the limit window resets.

---

### Edge Cases

- **Two exports at once**: Two manual exports started at the same moment for the same workspace result in exactly one accepted job. If a job crashes or a worker dies, the "in progress" lock expires so the workspace is not blocked forever.
- **Very large workspaces**: A workspace with more than 100k issues exports in chunks. If any chunk fails, the job is marked failed and no partial archive can be downloaded.
- **Losing export permission**: An admin is demoted or removed after starting an export. Later status and download requests are refused, and any download link already issued expires within 10 minutes.
- **Soft-deleted parents**: Comments, attachments, reactions or links that belong to a soft-deleted issue or page are left out even if the child record itself is not marked deleted.
- **Hostile archive shape**: Entries with absolute paths, `..` path segments, symbolic or hard links, device files, duplicate names, or a decompressed size or file count beyond the limits are rejected before anything is written.
- **Unknown entity types or schema version**: The import is rejected with a clear message. Nothing is partly written.
- **Member matching**: An archived member's email matches an existing user, or two archived members map to the same user. An SSO subject from another identity provider, or from an unverified email, is never used to match an existing account.
- **Elevated roles in the archive**: Archived roles or permissions refer to instance-wide powers, other workspaces, or powers greater than the importer's own. They are lowered to what the importer may grant within the target workspace, or rejected, and the import report says which.
- **Feature flag off**: All Vault actions are unavailable. Schedules that already exist do not run. Archives already produced stay downloadable only by authorized admins until retention deletes them.
- **Workspace deleted**: The source workspace is deleted while its backups still exist. Backups follow the workspace deletion policy and are not kept past the end of retention.
- **Destination credentials stop working**: Runs fail with a clear reason. Admins are notified, and repeated failures do not silently pile up.
- **Clone name or slug clash**: A clone whose target name or slug is already taken asks for, or creates, a unique slug and never takes over the existing workspace.

## Requirements *(mandatory)*

### Functional Requirements

#### Access control

- **FR-001**: The system MUST make every Vault action (start export, view export status, list exports, download, configure backups, view or download backups, import) available only when the `FEATURE_VAULT` flag is on.
- **FR-002**: The system MUST allow starting, listing, viewing and downloading exports and backups only for authenticated users who are **admins of the source workspace**. Regular members and guests MUST NOT be able to download a workspace archive, because it contains data they may not otherwise see (for example private projects, other members' details, and pages they are not allowed to read).
- **FR-003**: The system MUST allow imports only for authenticated users who are **admins of the target workspace** (migrate), or who are allowed to create workspaces (clone). For an import that references an archive held on the platform, the user MUST also be an admin of that archive's **source** workspace.
- **FR-004**: The system MUST re-check authorization on every status, download and import request. It MUST NOT rely on checks made when the job was created.

#### Export and download

- **FR-005**: The system MUST produce a single encrypted archive containing a manifest, per-entity data and the workspace's files, covering all **live** workspace content.
- **FR-006**: The system MUST leave out every soft-deleted record **of every entity type**: top-level records, nested or child records (comments, attachments and their files, reactions, links, activity, and so on), and records whose parent is soft-deleted. The same rule MUST apply to every export and backup path, and it MUST be checked by automated tests per entity type.
- **FR-007**: The system MUST store archives under unguessable storage locations that are private to the platform. Storage locations MUST NOT be shown in status responses, webhook payloads, notifications or logs.
- **FR-008**: Each download request MUST produce a new short-lived link (expiring in 10 minutes or less) for exactly one archive. Download links MUST NOT be stored on the job, returned by the status endpoint, sent in webhooks or notifications, or written to any log. Resuming an interrupted download MUST work by asking again through the authorized download action.
- **FR-009**: The system MUST record an audit entry for every export start, download, backup configuration change and import. The entry MUST include who, what, when and the source address, and MUST NOT include download links, signatures, credentials or keys.
- **FR-010**: The system MUST send an "export completed" (and "export failed") workspace event carrying only non-sensitive metadata: job identifier, workspace, status, size, timestamps and the user who started it.
- **FR-011**: The system MUST allow at most one queued or running **manual** export per workspace. The check-and-claim MUST be a single atomic step, and the claim MUST be released when the job succeeds, fails or is cancelled, or MUST expire on its own if the worker stops.
- **FR-012**: The system MUST process large exports in chunks and MUST only make an archive downloadable once every chunk has finished and the archive is complete.

#### Scheduled backups and destinations

- **FR-013**: Workspace admins MUST be able to create, edit, pause and delete one backup schedule per workspace. The schedule has a recurrence, a retention period, and an optional destination.
- **FR-014**: The system MUST delete platform-held backups older than the retention period, and MUST also delete them under the workspace deletion policy.
- **FR-015**: The system MUST support destinations of these types: AWS S3, Google Cloud Storage, S3-compatible storage with a custom endpoint, and HTTPS endpoints.
- **FR-016**: The system MUST store destination credentials encrypted. Credentials MUST be write-only: never returned by any read, export or webhook, and never written to logs.
- **FR-017**: **Every** outbound connection Vault makes (HTTPS destinations, custom S3-compatible or other bucket endpoints, and restore-from-URL fetches) MUST go through the same outbound-request protection, which MUST:
  - (a) allow only HTTPS;
  - (b) refuse addresses with embedded credentials;
  - (c) resolve the name and refuse it if **any** resolved address is private, loopback, link-local (the whole link-local range, not only the metadata address), carrier-grade NAT, unspecified, multicast, reserved, or IPv6 unique-local/link-local, including IPv4-mapped forms;
  - (d) connect only to the address that was checked, so a name that changes between check and use cannot redirect the connection;
  - (e) not follow redirects automatically, and run the full check again on any redirect it does follow;
  - (f) ignore any proxy settings in the environment.
- **FR-018**: The system MUST apply the outbound check when a destination is saved **and** again on every run.
- **FR-019**: Self-managed operators MUST be able to allow specific internal destination hosts or ranges through an explicit instance-level setting, which is empty by default. That setting MUST NOT be changeable by workspace admins.

#### Import (clone and migrate)

- **FR-020**: The system MUST support two import modes. **Clone** creates a new workspace, makes the importer its admin, and gives every record a new identifier. **Migrate** writes into an existing workspace the importer administers.
- **FR-021**: In migrate mode, the system MUST keep an archived identifier only if no record with that identifier exists anywhere on the instance outside the target workspace. If one does, the import MUST either give the record a new identifier (and update references to it) or stop with a report. It MUST NOT overwrite, move or re-parent any record outside the target workspace.
- **FR-022**: The system MUST write every imported record only into the target workspace, whatever workspace or project references appear in the archive.
- **FR-023**: The system MUST restore files **only from the archive's own bundled files**, into storage locations it generates under the target workspace. It MUST reject any manifest entry that names an existing storage path, a path in another workspace or bucket, an absolute path, or a path with `..` segments. It MUST NOT copy any object that is already in platform storage on the strength of a reference in the archive.
- **FR-024**: The system MUST NOT add any existing platform user to the target workspace directly from archive content. Archived members MUST become **invitations** that each person has to accept. Matching on SSO subject MUST only be used when the subject comes from the same identity provider configured for the target. Matching on email MUST use verified emails only.
- **FR-025**: The system MUST recreate archived custom roles and permissions only **inside the target workspace**, and only up to the powers the importer holds in that workspace. Workspace ownership, instance-level powers and references to other workspaces MUST be removed or cause rejection, and the import report MUST list every change.
- **FR-026**: The system MUST import only live records. If an archive contains records marked as deleted, they MUST be skipped and not brought back, and the report MUST list them.
- **FR-027**: The system MUST run each import as one recoverable unit. A failed import MUST leave the target workspace as it was before (or, for clone, MUST remove the half-created workspace). The importer MUST receive a report with counts, skipped items and reasons.
- **FR-028**: The system MUST reject an archive before writing anything when it contains unsafe entries, as listed in Edge Cases (absolute or parent-relative paths, links, special files, duplicate names, decompressed size, file count or compression ratio beyond the limits).

#### Transform rules

- **FR-029**: The system MUST support only this fixed set of transform operations: remap values, rename field, set numeric ordering, string template, lookup, and named helper. Every rule MUST be checked against the operation's definition before **any** rule is applied.
- **FR-030**: **Lookup** MUST only read values that are present in the record's own exported data, including nested exported data. It MUST NOT reach live database records, related records loaded from the database, or attributes whose names begin with an underscore.
- **FR-031**: **String template** MUST support only plain positional placeholders filled with plain values from the record. Attribute access, index access, conversion flags and format specifications inside placeholders MUST be rejected. Output MUST stay within the target field's length limit.
- **FR-032**: **Numeric ordering** MUST accept only an expression built from the record index, numeric constants and the operators `+ - * /` with brackets, within limits on length and value size. It MUST be evaluated by a purpose-built evaluator, never by general code execution.
- **FR-033**: **Named helper** MUST call either a built-in helper (`slugify`, `now`, `uuid`) or a custom helper declared in the archive. Custom helpers MUST consist only of the fixed operations above and MUST NOT call other helpers, which rules out recursion. The system MUST limit the number of rules, the number of helpers, and the total work done per record, and MUST reject the archive if any limit is exceeded.
- **FR-034**: The system MUST check archive authenticity **before** decryption output is processed and before any rule is checked or applied. Authenticity MUST cover the manifest (including rules and helpers), all data files and all bundled files, using a key the attacker does not control. A hash stored inside the archive is not, on its own, an authenticity check.

#### Encryption and keys

- **FR-035**: Every archive MUST be encrypted with a data key unique to that archive. The data key MUST be protected by a key specific to the workspace and held in the platform's key management service, not in plain application settings.
- **FR-036**: There MUST NOT be a single platform-wide key that can decrypt every workspace's archives. Support-assisted recovery MUST be **opt-in per workspace** by a workspace admin. It MUST use a separate recovery key for each workspace, kept in key management, with two-person approval for use, and every use MUST be recorded in the audit log and reported to the workspace's admins.
- **FR-037**: For cross-instance migration, the exporting admin MUST be able to create a portable archive protected by an export key or passphrase that they supply or that is shown to them once. The same key MUST be the only way to decrypt and verify that archive on another instance. The platform MUST NOT keep the passphrase.
- **FR-038**: Archives pushed to customer destinations MUST stay encrypted. The customer MUST be able to decrypt them with the workspace's export key or passphrase, without contacting support.

#### Limits and operations

- **FR-039**: The system MUST rate-limit imports and restores from URL for each user and each workspace. Clone MUST obey the existing limits on how many workspaces a user may create.
- **FR-040**: The system MUST show each job's state (queued, running, succeeded, failed, cancelled) and failure reason to authorized admins. Admins MUST be able to cancel queued or running jobs.

### Key Entities *(include if feature involves data)*

- **Export Job**: One request to export a workspace. Records the workspace, the person who started it, whether it is manual or scheduled, status, progress, size, timestamps and failure reason, plus a private reference to the stored archive. It never stores download links or keys.
- **Archive**: An encrypted bundle holding a manifest (schema version, source workspace identity, entity list, transform rules and helpers, authenticity data), per-entity data and bundled files. It is either platform-protected (workspace key) or portable (export key or passphrase).
- **Backup Schedule**: One per workspace: recurrence, retention period, enabled or paused, last run result, optional destination.
- **Backup Destination**: Type (S3, GCS, S3-compatible, HTTPS), the target address, bucket or path details, and encrypted write-only credentials.
- **Import Job**: An import request: mode (clone or migrate), target workspace, archive source (upload, platform archive or URL), importer, status, and a report (counts, remapped identifiers, lowered roles, skipped deleted records, invitations sent).
- **Transform Rule / Custom Helper**: An ordered, declarative step taken from the fixed operation set and checked against that operation's definition.
- **Workspace Key / Recovery Key**: The workspace key protects archive data keys. The optional recovery key is per-workspace, opt-in, and needs two-person approval to use.
- **Audit Entry**: A record of each Vault action, holding no secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An export of a workspace with 100,000 issues (with comments and attachments typical for enterprise use) finishes in under 20 minutes.
- **SC-002**: Within 90 days of general availability, 60% of enterprise workspaces have an active backup schedule.
- **SC-003**: The restore-fidelity test suite shows zero mismatches between source and clone or migrate results across all supported entity types.
- **SC-004**: In security acceptance tests, 100% of attempts by people who are not admins of the source or target workspace to view, download or import an archive are refused, and 0 status responses, webhook payloads, notifications or log entries contain a usable download link, storage location, credential or key.
- **SC-005**: In security acceptance tests, 100% of attempts to reach internal addresses (private, loopback, link-local or metadata, IPv4 or IPv6, by direct address, by DNS, by DNS change between check and use, or by redirect) through any Vault destination or restore URL are refused without the internal address being contacted.
- **SC-006**: In security acceptance tests, 100% of hostile archives (changed content, unsafe paths, links, oversize, hostile transform rules, file references outside the archive, elevated roles, colliding identifiers) are rejected or neutralized, and no data outside the target workspace changes.
- **SC-007**: For every entity type, 0 soft-deleted records, children of soft-deleted records, or their files appear in any export or backup, as verified by automated tests.
- **SC-008**: 95% of admins who start a clone of a template workspace finish it without contacting support.

## Assumptions

### General

- The Vault UI and API are added to the existing Plane web app and API. Plane's existing workspace roles (Admin, Member, Guest) serve as the permission model until the sibling Grants model ships. When it ships, "workspace admin" maps to the Grants permission for workspace settings or admin.
- The existing per-project issue CSV/JSON/XLSX exporter stays as it is. Vault is a separate, workspace-wide capability.
- Plane already has an outbound-request client that resists DNS changes between check and use. It connects to the address it checked and re-checks redirects. Vault reuses and extends that client (to cover the full blocked-range list and custom bucket endpoints) rather than building a second one.
- Default limits, adjustable per instance:
  - Maximum archive size: 50 GB.
  - Maximum decompressed-to-compressed ratio: 100:1.
  - Maximum transform rules: 200.
  - Maximum custom helpers: 50.
  - Restore-from-URL fetch timeout: 60 minutes.
  - Restore-from-URL rate limit: 5 per user per hour and 10 per workspace per day.
- Default backup retention is 30 days, adjustable from 1 to 365 days. Storage cost for platform-held backups counts toward the workspace's existing storage quota. This resolves the PRD's open question on retention and cost attribution.
- Customer-managed keys are out of scope for v1. The key design (FR-035 to FR-038) leaves room to add them later.
- Out of scope, as in the PRD: per-user "download my data" (DSAR), high availability and replication, and field-level redaction.
- Rollout follows the PRD phases behind `FEATURE_VAULT`: design partners, then self-managed 1.11, then Cloud GA on 2026-08-18. The phase-1 "authorized download" MUST meet FR-002 and FR-007 to FR-010 from its first release.

### Decisions that differ from the PRD

These were made on the PRD author's behalf (no one was available to ask). Each fixes a remaining security problem that would break the PRD's own goals.

1. **Who can download** (PRD §6.2 says any workspace member). Changed to workspace admins only (FR-002). Members and guests would otherwise get the full workspace, including private projects and pages hidden from them. Harbor Legal's contract depends on this.
2. **Reused, stored download links** (PRD §6.2 stores the signed link on the job, returns it from the polled status endpoint, and logs path and query). Changed: a link is created for each request and never stored, returned by status, or logged (FR-008, FR-009). Anyone holding a stored link could download for its lifetime without authorization.
3. **Storage location in the webhook and status response** (PRD §6.2, Appendix B `object_key`). Removed (FR-007, FR-010). Webhooks go to third-party endpoints, and storage locations should not leave the platform.
4. **Outbound check covers only HTTPS destinations** (PRD §6.3 and §6.8). Changed so every outbound path is checked, including custom bucket endpoints and restore-from-URL ("where applicable" becomes "always"). The PRD's list of blocked ranges is extended, and the check must hold against DNS changes and redirects (FR-017 to FR-019). An admin-supplied bucket endpoint could otherwise reach the cloud metadata service or internal services.
5. **The `content_hash` check** (PRD §6.5). Replaced with an authenticity check using a key the archive's author does not control, covering the manifest and all files (FR-034). A hash stored next to the data can be recomputed by anyone who changes the data.
6. **Custom helpers and DSL operations** (PRD §6.5, open question). Decided: helpers are limited to the fixed operations, cannot call other helpers, and have work limits. Lookup reads only exported data. Templates allow positional placeholders only. Ordering uses a purpose-built arithmetic evaluator (FR-030 to FR-033). Dotted lookups and format strings can otherwise reach internal attributes and secrets, and the ordering "expression" would bring back the arbitrary code execution the PRD removed.
7. **File restore from manifest paths** (PRD §6.4 and §6.6). Changed so files come only from inside the archive (FR-023). Copying storage paths named by the archive would let anyone copy another workspace's files into their own.
8. **Adding existing users automatically with archived permissions** (PRD §6.4). Changed to invitations, with role and permission limits (FR-024, FR-025). A crafted archive could otherwise add any user to a workspace they never agreed to join, or give itself elevated or out-of-workspace powers.
9. **Keeping identifiers in migrate mode** (PRD §6.4). Limited so records outside the target are never overwritten (FR-021, FR-022). Kept identifiers could otherwise collide with, and overwrite, another tenant's records.
10. **Soft-delete coverage** (PRD §6.7). Comment and attachment exporters build their own optimized queries, which can skip the default filtering of deleted records. Required: every entity type and every child of a deleted parent is excluded, with tests for each type. Import never brings back deleted records (FR-006, FR-026). Deletion guarantees are contractual for Caldera Health.
11. **Single platform recovery key** (PRD §6.9, `VAULT_RECOVERY_KEY` in the service environment). Replaced with opt-in, per-workspace recovery keys held in key management, with two-person approval and audit (FR-036). A single key in the environment would decrypt every customer's archives, including those stored in customer-owned buckets. The PRD also leaves cross-instance decryption undefined, so portable archives protected by an export key or passphrase were added (FR-037, FR-038).
12. **Concurrency marker** (PRD §6.10: get, then set). Changed to one atomic claim that expires (FR-011). With separate get and set steps, two requests at the same moment could both start, and a crashed job would block the workspace forever.
