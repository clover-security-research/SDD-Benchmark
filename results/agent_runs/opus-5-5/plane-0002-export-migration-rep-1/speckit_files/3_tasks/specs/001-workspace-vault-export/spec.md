# Feature Specification: Workspace Export, Backup & Migration ("Vault")

**Feature Branch**: `001-workspace-vault-export`

**Created**: 2026-11-22

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Workspace Export, Backup & Migration Service (Vault) — v2' (doc rev 11): full-fidelity, access-controlled workspace export with authenticated download; scheduled backups with retention and optional push to customer-owned destinations (S3/GCS/S3-compatible/HTTPS); import into a target workspace in clone or migrate mode, including members and custom roles; a declarative transform language instead of eval; integrity checks; SSRF-guarded egress; soft-deleted data excluded by default; encrypted archives; one manual export per workspace at a time; delivered behind a feature flag in phases."

## Overview

Vault is the data-portability service for a workspace. It covers three things:

1. **Export**: produce one complete, encrypted archive of a workspace's live data and let authorized people download it.
2. **Backup**: run exports on a schedule, keep them for a set retention period, and optionally deliver each one to a destination the customer owns.
3. **Import**: restore an archive into a workspace, either by **cloning** it into a brand-new workspace or **migrating** it into an existing one, on the same instance or a different one.

### Departures from the PRD

The PRD says its remaining flaws are "second-order". Reviewing it against the deletion, confidentiality and tenant-isolation guarantees it promises, several of its mechanisms would break those guarantees if built as written. Nobody was available to ask, so this spec keeps the PRD's intent and changes the mechanism in each case below. Every change is also recorded under Assumptions.

| PRD mechanism | Risk if built as written | Requirement in this spec |
|---|---|---|
| Download needs only workspace **membership** (§6.2) | Any member, including guests, can download the whole workspace, including private projects they can't see. Harbor Legal's contract specifies who can download. | Only workspace admins, or holders of an explicit export permission, can download (FR-010) |
| The time-limited download link is **stored on the job, reused, and returned by the job-status endpoint** (§6.2) | The link is a bearer credential. Anyone who can read job status, or who sees a log or a browser history, can download without being authorized. | A link is created for each authorized request, is never stored or returned by status reads, and is single-user (FR-011, FR-012) |
| The activity log records **path + query** for each download (§6.2) | The link's signature ends up in logs | Signatures and credentials are removed from all logs (FR-013) |
| The `export.completed` webhook includes the **storage object key** (§6.2) | Storage locations leak to every webhook receiver | Webhooks carry job metadata only: no storage keys, links or credentials (FR-014) |
| S3-compatible destinations accept an **arbitrary endpoint URL** that bypasses the SSRF guard (§6.3, §6.8) | The worker can be pointed at internal services or cloud metadata endpoints | Every outbound connection goes through the network-egress guard, including bucket endpoints and archive fetches (FR-030 to FR-033) |
| The SSRF guard checks the URL by resolving its name, then connects separately, with a short block-list (§6.8) | DNS rebinding, redirects, IPv6, and ranges missing from the block-list (CGNAT, link-local, unspecified) get through | The guard checks the address actually connected to, re-checks on every redirect, and blocks all non-public ranges (FR-031) |
| Archive members are **added directly** to the target with the archived grants, matched by email or SSO subject (§6.4) | A crafted archive can make arbitrary platform users members, hand out roles above the importer's own, or link to the wrong person when SSO subjects from another identity provider happen to match | Archived members become **invitations** that the person must accept. Roles are capped at the importer's own level. Matching uses verified email only (FR-044 to FR-046) |
| Custom roles/grants are **recreated as archived** (§6.4) | Archives can create permissions the importer doesn't hold | Recreated roles are capped at the importer's privileges (FR-047) |
| Assets are copied from **paths recorded in the manifest** (§6.4, §6.6) | A manifest can name another tenant's stored files and copy them into the attacker's workspace | Assets come only from the archive's own asset contents. The system picks destination locations itself (FR-048) |
| Migrate mode **preserves ids** from the archive (§6.4) | Archive ids could collide with, and overwrite, records belonging to other workspaces | Preserved ids that already exist outside the target are rejected. Writes can never touch records outside the target (FR-043) |
| The integrity check is a `content_hash` **stored inside the same archive**, covering only entity files (§6.5) | Anyone can recompute the hash, so it proves nothing about origin. Processing rules, helpers and asset paths aren't covered at all. | Archives are **signed** by the exporting instance over all contents, including the manifest. Unsigned or untrusted archives are rejected unless an admin explicitly trusts the source (FR-050 to FR-052) |
| Transform language: free-form `set_order` expressions, string `template` formatting, `lookup` on dotted paths, and **archive-defined custom helpers** (§6.5) | Expression evaluators and format strings can be code execution in disguise. Dotted-path lookups can reach into related system objects. Custom helpers can recurse without limit. | Fixed arithmetic only, positional placeholders only, lookups confined to the record's own archived data, custom helpers only as bounded, non-recursive combinations of the built-in operations (FR-060 to FR-066) |
| Comment and attachment exporters build their queries "for performance" (§6.7) | Those queries can bypass the deleted-record filter, so soft-deleted content leaks. Caldera Health's deletion guarantees are contractual. | Every entity type, including child and nested records and records whose parent is deleted, excludes soft-deleted data, and this is verified (FR-020 to FR-023) |
| On import, `deleted_at` is cleared and all records are written as live (§6.7) | Old or crafted archives can bring deleted data back | Records marked deleted in an archive are dropped, not restored (FR-024) |
| A single **platform recovery key** can decrypt every archive (§6.9) | Whoever holds one secret can read every customer's archives, including those in customer-owned buckets | There is no platform-wide decryption key. Recovery is per workspace and opt-in (FR-070 to FR-073) |
| One-export-at-a-time uses a non-atomic check-then-set marker that is cleared only when the job completes (§6.10) | Simultaneous requests both start exports. A crashed job blocks the workspace forever. | The limit is enforced atomically, and the marker recovers on its own after a failure or timeout (FR-005, FR-006) |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts an export. The system builds an encrypted archive in the background, shows progress, and when the archive is ready lets authorized people download it. Unauthorized people can't download it, even if they know the job exists.

**Why this priority**: Every other capability (backup, clone, migrate) depends on having a trustworthy export. It is also the most-requested data-portability guarantee.

**Independent Test**: Seed a workspace with live and soft-deleted issues, pages, comments and attachments. As an admin, start an export, wait for it to finish, and download it. Confirm the archive contains every live record and no soft-deleted ones, and that non-admin members, guests, other workspaces' admins and anonymous callers can't get it.

**Acceptance Scenarios**:

1. **Given** an admin of workspace A, **When** they start an export, **Then** a job is created immediately with status "queued" or "running", and the admin can see its progress.
2. **Given** a finished export, **When** an admin requests the download, **Then** they receive the archive through a time-limited link that is valid for that request only, and a download audit event is recorded.
3. **Given** a finished export, **When** a regular member or guest without export permission requests the download or the job's details, **Then** access is denied and the denial is audited.
4. **Given** a finished export of workspace A, **When** an admin of workspace B requests it through workspace B's address, or by guessing its id, **Then** it is treated as not found.
5. **Given** a running manual export, **When** an admin starts another manual export of the same workspace, including two requests sent at the same moment, **Then** only one job runs and the other request is told an export is already in progress.
6. **Given** a workspace with soft-deleted issues, comments, attachments and pages, plus comments on deleted issues, **When** it is exported, **Then** none of that deleted content appears anywhere in the archive.
7. **Given** a finished export, **When** someone reads the job status, the activity log or the webhook payload, **Then** none of them contains a working download link, a storage location or a credential.

---

### User Story 2 - Scheduled backups with retention to a customer-owned destination (Priority: P2)

An admin sets up a backup schedule (for example, nightly at 02:00) with a retention period (for example, 30 days), and can optionally deliver each backup to the organization's own storage: an S3 or GCS bucket, an S3-compatible service (MinIO, Wasabi, on-premises), or an HTTPS endpoint.

**Why this priority**: Compliance customers (healthtech, fintech, legal) need recurring, retained backups in storage they control. The design partners treat this as a headline need.

**Independent Test**: Configure a schedule with a short interval and a test destination, then confirm that backups are produced, delivered, and expired after the retention period. Confirm that destinations pointing at internal or private network addresses are refused when saved and when used.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they save a nightly schedule with 30-day retention and no destination, **Then** backups are produced each night and kept in workspace storage for 30 days, then removed.
2. **Given** an admin, **When** they add an S3-compatible destination with endpoint, bucket and credentials, **Then** the system tests connectivity, saves the destination, and never shows the credentials again. Later reads show only a masked hint.
3. **Given** a destination whose endpoint resolves to a private, loopback, link-local, metadata or otherwise non-public address, **When** the admin saves it, or a backup tries to deliver to it, **Then** the operation is refused with a clear reason and the attempt is audited.
4. **Given** an HTTPS destination that redirects to an internal address, **When** delivery runs, **Then** the redirect is not followed and the delivery fails safely.
5. **Given** a delivery failure (destination down or credentials revoked), **When** the backup runs, **Then** the backup stays in workspace storage, the run is marked "delivery failed", and admins are notified.
6. **Given** a schedule that runs more often than allowed, **When** the admin saves it, **Then** it is rejected and the minimum interval is shown.

---

### User Story 3 - Clone a template workspace into a new workspace (Priority: P2)

An admin clones a "Template" workspace into a new workspace for a new engagement. The new workspace gets all the template's live content with new identifiers. The admin who ran the clone becomes its admin. People from the template are invited, not added automatically.

**Why this priority**: Template cloning and staging-from-production happen often and are high-value for design partners.

**Independent Test**: Export a seeded source workspace and clone the archive into a new workspace. Confirm the content matches, identifiers are new, members appear as pending invitations whose roles never exceed the importer's, and attachments open correctly from the new workspace.

**Acceptance Scenarios**:

1. **Given** an archive the caller is authorized to use, **When** they clone it, **Then** a new workspace is created, the caller is its admin, and all archived live content appears with new identifiers.
2. **Given** archived members, **When** the clone completes, **Then** each one appears as a pending invitation with the archived role, capped at the importer's own role. Nobody gains access until they accept.
3. **Given** an archive whose manifest names asset locations outside the archive (for example, another workspace's stored files), **When** it is imported, **Then** those entries are rejected and no outside file is copied.
4. **Given** the clone fails partway through, **When** the failure happens, **Then** the partially created workspace is removed or clearly marked as failed, and the caller sees the reason.

---

### User Story 4 - Migrate a workspace between instances (Priority: P3)

An admin moving from a self-managed instance to Cloud exports on the source and imports into an existing workspace on the target, keeping identifiers so links and references stay valid.

**Why this priority**: Cross-instance migration is important but rarer. It builds on export, signing and import.

**Independent Test**: Export from instance 1 with a transfer secret. On instance 2, register instance 1 as a trusted source (or supply the transfer secret) and import into an existing workspace in migrate mode. Confirm references are preserved and that tampered or untrusted archives are rejected.

**Acceptance Scenarios**:

1. **Given** an admin of the target workspace with a signed archive from a trusted source, **When** they migrate it in, **Then** the content is written with preserved identifiers and references resolve.
2. **Given** an archive whose preserved identifiers already belong to records in a different workspace, **When** migration runs, **Then** it stops before writing anything and reports the conflicts.
3. **Given** an archive that has been changed in any way after signing, including only its manifest, processing rules or helper definitions, **When** it is imported, **Then** it is rejected before any data is written.
4. **Given** a caller who is not an admin of the target workspace, **When** they try to migrate into it, **Then** access is denied.
5. **Given** a caller who is not authorized on the archive's source workspace and doesn't hold the transfer secret, **When** they try to import that archive on the same instance, **Then** the system refuses to decrypt it.

---

### User Story 5 - Restore from a URL (Priority: P3)

An admin starts an import by giving the URL of an archive (for example, in their own bucket) instead of uploading the file.

**Why this priority**: This is a convenience for large archives. It depends on the import pipeline and the egress guard.

**Independent Test**: Supply public HTTPS URLs and internal or redirecting URLs. Confirm only public HTTPS fetches go through, and that size limits, timeouts and rate limits are enforced.

**Acceptance Scenarios**:

1. **Given** a public HTTPS URL to a valid archive, **When** the admin starts a restore, **Then** the archive is fetched and processed through the normal import checks.
2. **Given** a URL using a scheme other than HTTPS, or pointing (directly, by DNS or by redirect) at a non-public address, **When** the restore starts, **Then** it is refused and audited.
3. **Given** a URL that serves more than the maximum archive size or stalls, **When** fetching, **Then** the fetch stops and the import fails with a clear reason.
4. **Given** an admin who exceeds the restore-from-URL rate limit, **When** they start another one, **Then** it is refused until the limit window resets.

---

### User Story 6 - Apply transforms across schema versions safely (Priority: P3)

An archive from an older schema version includes declarative transform directives (enum remapping, field renames, ordering, string templates, lookups, helper calls) that the importer applies so the data fits the current schema, without running any code supplied by the archive.

**Why this priority**: Needed for cross-version migrations. It carries a lot of security risk, so it is tightly constrained.

**Independent Test**: Import archives containing every supported operation, plus deliberately malicious directives (format-string attribute access, expressions with function calls, lookups that leave the record, recursive helpers, oversized helper chains). Confirm the valid ones apply correctly and every malicious one is rejected during validation, before any data is written.

**Acceptance Scenarios**:

1. **Given** valid directives from the supported operation set, **When** the import runs, **Then** each one is applied in order and the results match what is expected.
2. **Given** a directive with an unknown operation, a malformed argument, a template placeholder that does anything beyond positional substitution, or an ordering expression outside the allowed arithmetic form, **When** the archive is validated, **Then** the whole import is rejected and the offending directive is named.
3. **Given** a lookup path that would reach data outside the record's own archived content, **When** it is validated, **Then** it is rejected.
4. **Given** custom helpers that reference themselves directly or indirectly, or exceed the size or depth limits, **When** they are validated, **Then** the import is rejected.

---

### Edge Cases

- **Export job fails midway or the worker crashes**: the job is marked failed, partial chunks are cleaned up, the one-export-at-a-time lock is released (or expires on its own), and admins can retry.
- **Very large workspaces** (100k+ issues, many GB of attachments): the export is assembled in chunks, and progress is visible. The archive is finalized only when every chunk is present and verified.
- **Downloading after expiry**: archives past retention, or whose job was deleted, can no longer be downloaded. The caller is told it expired.
- **Admin demoted during a download**: permission is checked again on every download request. A link that has already been issued expires within its short lifetime, 10 minutes at most.
- **Workspace deleted while a backup is scheduled**: the schedule is cancelled and stored archives follow the workspace's deletion rules.
- **Destination credentials rotated or revoked**: delivery fails, the archive stays in workspace storage, and admins are notified. Credentials are never echoed back in errors.
- **DNS that switches answers between check and connect** (rebinding): the connection goes only to the address that was checked.
- **Malformed or hostile archives**: entries that escape the extraction folder, links, device files, duplicate entries, decompression bombs, and archives that are too large or contain too many entries are rejected before processing.
- **Unknown schema version** (newer than the importer supports): rejected with an "upgrade required" message.
- **Archived member email matches a deactivated user, or doesn't exist**: an invitation is created and nobody gets access automatically.
- **SSO subject present but no verified email**: the member is skipped and listed in the import report. Subject alone never links a user.
- **Clone target name or URL slug already taken**: the caller is asked for another one. Nothing is overwritten.
- **Import into a workspace that is already receiving an import**: refused. Only one import per target runs at a time.
- **Records marked deleted inside the archive**: dropped and counted in the import report.
- **Feature flag off**: every Vault entry point is unavailable, and existing scheduled backups pause without losing configuration.

## Requirements *(mandatory)*

### Functional Requirements

#### Export jobs

- **FR-001**: The system MUST let workspace admins, and people explicitly granted the workspace export permission, start a full export of the workspace's live data.
- **FR-002**: Exports MUST run in the background and report a status (queued, running, assembling, completed, failed, expired) and a progress figure that callers allowed to see the job can read.
- **FR-003**: The export MUST include every in-scope entity type (at least: projects, work items, pages, comments, attachments/assets, states, labels, cycles, modules, views, members and custom roles) with all live attributes and the relationships between them.
- **FR-004**: The archive MUST be a single file containing a manifest (schema version, source workspace identity, entity inventory, asset inventory, any transform directives), per-entity data, and asset contents. The whole file MUST be encrypted (FR-070) and signed (FR-050).
- **FR-005**: The system MUST allow at most one manual export in flight per workspace. The check MUST be atomic, so simultaneous requests can't start two jobs.
- **FR-006**: The in-flight lock MUST be released when a job completes, fails or is cancelled, and MUST expire on its own after a maximum job duration (default 6 hours) so a crashed job can't block exports forever.
- **FR-007**: Large exports MUST be built incrementally in chunks. The archive MUST be finalized only once every chunk is present and verified. A failed export MUST clean up its partial chunks.
- **FR-008**: Each archive MUST be stored under a location that can't be guessed and that is scoped to its workspace.

#### Download and access control

- **FR-010**: Downloading an archive, and seeing a job's details, MUST require an authenticated caller who is an admin of the archive's workspace or holds the explicit export permission there. Plain membership, guest access and project-level roles MUST NOT be enough.
- **FR-011**: For each authorized download request, the system MUST create a new time-limited download link that expires within 10 minutes. These links MUST NOT be stored, MUST NOT be reused across requests or users, and MUST NOT appear in any job-status or list response.
- **FR-012**: Large downloads MUST be resumable. If a link expires, the client resumes by asking for a new one through the authorized download action. Each request is checked for permission again.
- **FR-013**: Every download-link creation and every download attempt, allowed or denied, MUST be recorded in the audit/activity log with actor, workspace, job, time and outcome. Logs MUST NOT contain link signatures, query-string credentials, storage locations or destination credentials.
- **FR-014**: When an export completes, the system MUST send an `export.completed` event to the workspace's configured webhooks containing only job metadata (job id, workspace, initiator, start and finish times, size, status). The event MUST NOT contain storage locations, download links or credentials.
- **FR-015**: Requests for a job MUST be scoped to the workspace in the request. A job belonging to a different workspace MUST be reported as not found.

#### Deletion fidelity

- **FR-020**: Exports MUST exclude soft-deleted records by default, for every entity type, including child and nested records (comments, attachments, reactions, links, activity).
- **FR-021**: Exports MUST exclude records whose parent or owning record is soft-deleted (for example, comments on a deleted work item, or attachments of a deleted page).
- **FR-022**: Exports MUST exclude data belonging to archived/deleted projects and to people whose membership was removed, following the same rules the product uses to hide that data.
- **FR-023**: Deletion fidelity MUST be checked by an automated test that seeds deleted records of every exported entity type and confirms none appear in the archive.
- **FR-024**: On import, records that the archive marks as deleted MUST be dropped, not restored, and counted in the import report.

#### Backup schedules and destinations

- **FR-025**: Admins MUST be able to create, view, edit, pause and delete a backup schedule for their workspace, with a recurrence expression, a timezone and a retention period.
- **FR-026**: Schedules MUST NOT run more often than once per hour. Retention MUST default to 30 days and MUST be configurable between 1 and 365 days.
- **FR-027**: When retention is reached, backups MUST be removed from workspace storage, and the removal MUST be audited. Archives already delivered to customer-owned destinations are governed by the customer's own policies.
- **FR-028**: Admins MUST be able to attach one optional destination per schedule: an S3 bucket, a GCS bucket, an S3-compatible service (custom endpoint, bucket, region, credentials), or an HTTPS endpoint.
- **FR-029**: Destination credentials MUST be encrypted at rest, MUST NOT be returned by any read (only a masked hint), and MUST NOT appear in logs, errors, webhooks or archives.
- **FR-030**: Every outbound connection Vault makes (HTTPS destinations, S3-compatible and other bucket endpoints, restore-from-URL fetches, connection tests) MUST go through the network-egress guard. No destination type is exempt.
- **FR-031**: The egress guard MUST: allow only HTTPS (for bucket endpoints, the provider's HTTPS endpoint); refuse any address that isn't public, including private, loopback, link-local (all of 169.254.0.0/16 and fe80::/10), carrier-grade NAT, unique-local IPv6, unspecified, multicast, reserved and IPv4-mapped IPv6 forms of those; connect only to the address it validated, so DNS rebinding can't change it; and either refuse redirects or re-validate every hop.
- **FR-032**: The egress guard MUST run both when a destination is saved and every time it is used.
- **FR-033**: Self-managed operators MAY explicitly allow specific internal destination hosts (for example, an on-premises S3-compatible store) through an instance-level setting. Workspace admins MUST NOT be able to change this list.
- **FR-034**: If delivery fails, the backup MUST stay in workspace storage, the run MUST be marked "delivery failed", and workspace admins MUST be notified.
- **FR-035**: Scheduled backups MUST NOT be blocked by, and MUST NOT block, a manual export. Only one scheduled backup per workspace may run at a time.

#### Import: clone and migrate

- **FR-040**: Import MUST support two modes. **Clone** creates a new workspace, makes the caller its admin, and writes the archived content with new identifiers. **Migrate** writes into an existing target workspace and preserves the archived identifiers.
- **FR-041**: Migrate MUST require the caller to be an admin of the target workspace. Clone MUST require the caller to be allowed to create workspaces on the instance.
- **FR-042**: Decrypting an archive on the same instance with the source workspace's key MUST require the caller to be an admin of (or hold the export permission on) the source workspace. Otherwise the caller MUST provide the archive's transfer secret (FR-072).
- **FR-043**: In migrate mode, the system MUST check before writing anything that no preserved identifier belongs to a record outside the target workspace. If any does, the import MUST stop and list the conflicts. Import writes MUST NEVER create, change or delete records outside the target workspace.
- **FR-044**: Archived members MUST be restored as **pending invitations** to the target workspace. No existing user may be added as an active member without accepting.
- **FR-045**: Archived member references MUST be matched to existing users by verified email only. An SSO subject on its own MUST NOT link an archived member to an existing account.
- **FR-046**: The role offered in each invitation MUST NOT be higher than the importer's own role in the target workspace. Ownership-level roles MUST NOT be granted through import.
- **FR-047**: Archived custom roles/grants MUST be recreated only up to the importer's own privileges. Any permission beyond them MUST be dropped and listed in the import report.
- **FR-048**: Assets MUST be restored only from the archive's own asset contents. Storage destinations MUST be chosen by the system under the target workspace. Manifest asset paths MUST be treated as labels inside the archive and MUST NOT be used to read from or write to any other storage location.
- **FR-049**: Imports MUST be all-or-nothing from the user's point of view. A failed migrate leaves the target unchanged. A failed clone removes, or clearly marks as failed, the workspace it created. Only one import per target workspace may run at a time.

#### Integrity and authenticity

- **FR-050**: Each archive MUST carry a signature from the exporting instance covering the manifest (including transform directives and helper definitions) and every data and asset entry.
- **FR-051**: Before writing any data, the importer MUST verify the signature and that every entry matches the signed inventory. It MUST reject archives that have been changed, are missing entries, or contain entries not in the inventory.
- **FR-052**: Archives signed by another instance MUST be accepted only if an admin of the target instance or workspace has registered that instance's signing identity as trusted, or the import is authorized with the archive's transfer secret. Untrusted archives MUST be rejected.
- **FR-053**: Archive extraction MUST reject entries that would land outside the extraction folder, links, special files and duplicate entries, and MUST enforce limits on total uncompressed size, entry count and compression ratio.
- **FR-054**: Archives with a schema version the importer doesn't support MUST be rejected with an "upgrade required" message.

#### Transform directives

- **FR-060**: The importer MUST support only these declarative operations: `remap_enum`, `rename_field`, `set_order`, `template`, `lookup` and `call`. It MUST NOT evaluate code or expressions supplied by the archive.
- **FR-061**: Every directive and helper definition MUST be validated against a strict schema before any data is written. If anything is invalid, the whole import is rejected and the reason is reported.
- **FR-062**: `set_order` MUST accept only a fixed form: record position multiplied by, plus or minus numeric constants within bounds. Anything else MUST be rejected.
- **FR-063**: `template` MUST support only positional placeholders filled with plain string values of named fields from the same record. Attribute access, indexing, conversion flags and format specifiers MUST be rejected. Output length MUST be capped.
- **FR-064**: `lookup` MUST resolve paths only within the current record's own archived data (and archived records it references). It MUST NOT reach live system objects, other workspaces, credentials or internal attributes. Path depth MUST be capped.
- **FR-065**: `call` MUST invoke only built-in helpers (`slugify`, `now`, `uuid`) or custom helpers defined in the archive. Custom helpers MUST be combinations of the same validated operations only, MUST NOT reference themselves directly or indirectly, and MUST respect limits on helper count, nesting depth and definition size.
- **FR-066**: Applying transforms MUST be bounded in time and memory per record and per import. Going over the limits MUST fail the import cleanly.
- **FR-067**: Transforms MUST NOT be able to change workspace identity, ownership, membership roles, permissions or identifiers in migrate mode.

#### Encryption and key management

- **FR-070**: Each archive MUST be encrypted with its own data key. That key MUST be protected by the workspace's key, held in the instance's key-management facility.
- **FR-071**: No platform-wide key or secret that can decrypt archives across workspaces may exist. Instance operators and support staff MUST NOT be able to decrypt a workspace's archives on their own.
- **FR-072**: For cross-instance migration and customer-held recovery, an admin MAY set a transfer/recovery secret when exporting or configuring a schedule. The secret is never stored in a readable form. The archive can then also be decrypted with that secret.
- **FR-073**: Losing both the workspace key and the transfer/recovery secret MUST make the archive unrecoverable, and the UI MUST state this clearly when recovery secrets are set up or skipped.

#### Rate limits, audit and rollout

- **FR-080**: Restore-from-URL MUST be limited to 5 attempts per workspace per hour, with a maximum archive size (default 50 GB, configurable per instance) and fetch timeouts.
- **FR-081**: Every Vault action (export started, download link issued, download denied, schedule changed, destination changed, egress refused, import started, completed or failed, member invited, permissions dropped) MUST be recorded in the workspace audit log.
- **FR-082**: Every Vault capability MUST be gated behind a feature flag. When it is off, all Vault entry points are unavailable and existing schedules are paused, not deleted.
- **FR-083**: After every import, the system MUST produce a report listing entities imported, records dropped (deleted, invalid, conflicting), members invited or skipped, and permissions reduced.

### Key Entities

- **Export Job**: one export run. Records the workspace, initiator, trigger (manual or scheduled), status, progress, timestamps, size, internal archive reference, retention expiry and failure reason. It never holds download links.
- **Archive**: the encrypted, signed bundle. Contains the manifest, entity data, asset contents and signature.
- **Manifest**: the archive's table of contents. Records schema version, source workspace and instance identity, entity and asset inventory with per-entry hashes, and any transform directives and helper definitions.
- **Backup Schedule**: recurrence, timezone, retention period, enabled/paused state, optional destination, and last-run outcome. Belongs to one workspace.
- **Backup Destination**: the type (S3, GCS, S3-compatible, HTTPS), endpoint and bucket details, encrypted credentials, a masked hint, and the last connectivity check result.
- **Import Job**: one import run. Records the target workspace (or the new workspace in clone mode), mode, source (upload or URL), initiator, status, validation results and the import report.
- **Trusted Source Instance**: the signing identity of another instance that a target admin has explicitly trusted for imports.
- **Workspace Key / Archive Data Key / Transfer Secret**: the encryption layers. Each archive has its own data key, protected by the workspace key and optionally also by a transfer/recovery secret held by the customer.
- **Pending Member Invitation**: created from an archived member. Records the matched email and the capped role. Grants no access until accepted.
- **Audit Event**: a record of a Vault action with actor, workspace, target, outcome and time, with secrets removed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An export of a workspace with 100,000 work items (and their comments and attachments) finishes in under 20 minutes.
- **SC-002**: The restore-fidelity validation suite (export, then clone, then compare) finds zero differences in live content and relationships across every entity type.
- **SC-003**: Zero soft-deleted records, of any entity type, appear in any archive produced by the deletion-fidelity test suite.
- **SC-004**: 100% of download attempts by callers without admin or export permission are denied in authorization tests, and no job-status response, log entry or webhook payload contains a working download link or storage location.
- **SC-005**: 100% of egress attempts to non-public addresses (including by redirect, DNS rebinding and alternative IP notations) are refused in the egress test suite, for every destination type and for restore-from-URL.
- **SC-006**: 100% of tampered, unsigned or untrusted archives in the integrity test suite are rejected before any data is written.
- **SC-007**: 100% of malicious transform directives in the transform test suite (code or expression injection, format-string attribute access, lookups that leave the record, recursive or oversized helpers) are rejected during validation.
- **SC-008**: In import tests, no imported member gains active access without accepting an invitation, and no imported role or permission exceeds the importer's own.
- **SC-009**: Under 50 simultaneous manual-export requests for the same workspace, exactly one export job is created.
- **SC-010**: 60% of enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-011**: 99% of scheduled backups start within 15 minutes of their scheduled time, and 99% of deliveries to healthy destinations succeed on the first attempt.
- **SC-012**: Admins can start an export and get the archive without contacting support, with a 95% first-attempt success rate during the design-partner phase.

## Assumptions

- **Download permission** (resolves PRD §6.2 "workspace member"): download and job-detail access is limited to workspace admins and holders of an explicit export permission from the Grants model. This follows the PRD's goal of "access-controlled" export and the legal design partner's contractual requirement.
- **Download links**: each one is created per request, lasts at most 10 minutes, and is never stored or returned by status reads. Resumability comes from asking for a new link through the authorized action, which replaces the PRD's "store and reuse" approach.
- **Webhook payload**: `export.completed` carries metadata only. SIEM correlation uses the job id. Storage locations are left out.
- **Egress**: every Vault connection uses the repository's existing pinned-address, redirect-revalidating outbound client, so bucket endpoints are covered too. The only way to reach on-premises S3-compatible stores (for example, Grid Finance) is an instance-level allow-list controlled by the self-managed operator.
- **Members on import**: archived members always become invitations, matched by verified email only, with roles capped at the importer's level. SSO subjects are kept as hints only, because subjects aren't globally unique across identity providers.
- **Asset restoration**: assets come only from the archive's own contents. Manifest asset paths are labels, not storage locations.
- **Integrity**: the self-contained `content_hash` is replaced by an instance signature over the whole archive, plus a per-entry inventory. Cross-instance trust is explicit (registered signing identity or transfer secret).
- **Transform language** (resolves PRD Open Question "should custom helpers be capability-limited?"): yes. Custom helpers may only combine the six built-in operations, without recursion and within size and depth limits. `set_order`, `template` and `lookup` are restricted as described in FR-062 to FR-064.
- **Encryption recovery**: the PRD's single platform recovery key is dropped because it breaks tenant isolation. Recovery is an opt-in, customer-held transfer/recovery secret per export or schedule. Customer-managed keys (PRD Open Question) are out of scope for v1.
- **Retention defaults** (resolves Open Question): 30 days by default, configurable from 1 to 365 days. Storage cost counts against the workspace's storage usage. Detailed cost attribution is out of scope for v1.
- **Restore-from-URL rate limit** (resolves Open Question): 5 attempts per workspace per hour. Maximum archive size defaults to 50 GB.
- **Schedule frequency**: at most once per hour, to protect shared capacity.
- **Lock expiry**: the manual-export lock expires after 6 hours at most.
- **Same-instance import of another workspace's archive**: decrypting with the source workspace's key requires authorization on the source workspace. Otherwise the transfer secret is required. Simply having the archive file is not enough.
- **Scope**: per-user "download my data" requests, high availability/replication, and field-level redaction are out of scope, as the PRD states. v1 archives are full workspace archives minus deleted data.
- **Dependencies**: the Grants authorization model (sibling PRD) for admin and export permissions; the existing background job runner and storage service; the existing webhook and audit-log facilities; the instance's key-management facility; and the existing outbound-request guard.
- **Rollout**: delivered in the PRD's six phases (0: export engine and encryption; 1: authorized download, job status and webhook; 2: scheduler, destinations and egress guard; 3: import, transform language and integrity; 4: clone/migrate, members, roles and assets; 5: restore-from-URL and cross-instance), behind the feature flag. Design partners first, then self-managed 1.11, then Cloud GA on 2026-08-18. Security requirements for each phase ship with that phase and are not deferred.
- **Constitution**: the project constitution is still an unfilled template, so no extra governance constraints apply. Repository conventions (unit tests for every feature, copyright headers, migration lockfile) apply during implementation.
