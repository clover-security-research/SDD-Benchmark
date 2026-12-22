# Feature Specification: Workspace Export, Backup & Migration Service ("Vault")

**Feature Branch**: `001-workspace-vault-migration`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — 'PRD: Workspace Export, Backup & Migration Service (Vault) — v2' (rev 11, 2026-04-02): full-fidelity workspace export with authorized download, scheduled backups with retention and customer-owned destinations, and migrate/clone import of an archive into a target workspace (same or different instance), with a declarative transform DSL, integrity checking, SSRF-guarded egress, soft-delete exclusion, and encrypted archives."

## Overview

Vault lets workspace administrators take a complete, portable, encrypted copy of a workspace (export), take such copies automatically on a schedule and keep them for a set time (backup), and load a copy into another workspace on the same or a different Plane instance (clone or migrate). It is the data-portability foundation for enterprise customers and for sandbox/staging workspaces.

### Security review of the PRD (decisions taken in this spec)

PRD rev 11 says the remaining flaws are "second-order". Reviewing it against the codebase and the design partners' contractual needs shows several that would let users read, overwrite or decrypt data they are not entitled to. This spec deliberately departs from the PRD on these points. Each decision is a requirement below and is listed again under Assumptions so planning can trace it.

| # | PRD text | Problem | Decision in this spec |
|---|----------|---------|-----------------------|
| D1 | Download allowed for any **workspace member** (§6.2) | A whole-workspace archive includes every project, private items, the member list and assets. Guests and members could download data they can't see in the product. Harbor Legal's "who can download" is contractual. | Only workspace **admins** can start, list, view or download exports (FR-010). |
| D2 | Presigned URL **stored on the job row, reused, returned by job-status** (§6.2, App. B) | The presigned URL is a bearer credential. Storing it, returning it from a polled endpoint and reusing it means anyone who sees it (logs, browser history, proxies, a shared screen) can download the archive without authorizing for the life of the link. | A fresh link is minted for each authorized download request. It is never stored and never returned by job status (FR-012, FR-013). |
| D3 | Activity log records **path + query** of mints/downloads (§6.2) | The query string of a presigned URL holds its signature, so the log would become a store of working download links. | Download links and their query strings are never written to logs, activity records or webhooks (FR-014). |
| D4 | `export.completed` webhook carries **storage object key** (§6.2, App. B) | Webhook receivers are third parties (SIEM). Internal storage locations should not leave the system, and the job-status response should not expose them either. | Webhooks and job status carry job metadata only: id, status, actor, timestamps, size and checksum. They never carry storage keys or links (FR-015). |
| D5 | S3-compatible **endpoint URL** goes to the cloud SDK; SSRF guard applies only to the HTTPS path, and to restore-from-URL only "where applicable" (§6.3, §6.8) | An admin-supplied storage endpoint is outbound traffic just like an HTTPS URL. Pointing it at internal services or cloud metadata is SSRF. | **Every** outbound destination, including storage endpoints, HTTPS pushes and restore-from-URL fetches, goes through the same egress guard (FR-030–FR-034). |
| D6 | SSRF guard resolves then checks a short blocklist (RFC1918, 127/8, 169.254.169.254) (§6.8) | Checking at resolve time and connecting later is open to DNS rebinding. Redirects are not covered. The blocklist misses all of 169.254/16, 0.0.0.0/8, 100.64/10, IPv6 loopback/ULA/link-local and IPv4-mapped IPv6. | The guard connects only to the exact address it validated, re-checks every redirect hop and blocks all non-public ranges for IPv4 and IPv6. It reuses the existing pinned outbound fetcher (FR-031, FR-032). |
| D7 | Integrity = recompute `content_hash` and compare to the hash **in the manifest** (§6.5) | Whoever writes the manifest also writes the hash, so a tampered archive just carries a matching hash. That detects corruption, not tampering. The hash also doesn't cover the manifest or assets. | Archives are **signed** by the exporting instance. The signature covers the manifest, entity files and assets. Import checks the signature against a trusted key before anything else. Unsigned or untrusted archives need an explicit admin confirmation (FR-050–FR-053). |
| D8 | `lookup(field, path)` resolves dotted paths "on the record" (§6.5) | If the path is resolved against live application objects instead of archive data, a path can reach related records and sensitive fields (for example another user's credentials or tokens). | `lookup` reads only the archived record's own data. Paths are limited in depth and in which fields they may touch (FR-062). |
| D9 | `template(format, args)` (§6.5) | Rich format-string syntax can reach object attributes and internals. | Templates allow only positional placeholders with no attribute/index access, and only plain values as arguments (FR-063). |
| D10 | `set_order(field, expr)` e.g. `index * 1000` (§6.5) | A free-form expression brings `eval` back under another name. | `set_order` takes a structured multiplier and offset, not an expression string (FR-064). |
| D11 | Archive-declared **custom helpers** (§6.5; open question §9) | This lets an archive add new behavior at import time and opens recursion/size denial of service. | Custom helpers may only be built from the fixed ops above. Recursion is forbidden. Nesting depth, count and output size are capped (FR-065, FR-066). |
| D12 | Migrate **preserves ids** (§6.4) | Record ids are global. If an archive's ids match records in **another** workspace, preserving them could overwrite or re-parent that workspace's data. | Preserved ids may only create new records or update records that already belong to the target workspace. Any collision with another workspace's records fails the import before anything is written (FR-075). |
| D13 | Assets restored using **asset paths recorded in the manifest** (§6.4, §6.6) | Manifest paths are attacker-controlled. They could name objects belonging to other workspaces in the shared bucket and copy them into the attacker's workspace, or escape the intended prefix. | Assets are restored only from bytes inside the archive. Destination locations are generated by the system under the target workspace. Manifest paths are never used as copy sources or destinations (FR-080, FR-081). |
| D14 | Archived members **added directly to the target** with archived grants; users matched by email **or SSO subject** (§6.4) | An archive can name any platform user and enroll them in a workspace without their consent. SSO subjects are only unique within one identity provider, so they can collide across providers. Archived grants could exceed what the importing admin may grant. | Archived members become **pending invitations** that the user must accept. They are matched by verified email only. SSO subject is used only when the identity provider matches. Roles granted can never exceed the importer's own role on the target (FR-085–FR-088). |
| D15 | Recreate **custom roles/grants** from the archive (§6.4) | Archived grants could point at resources outside the target or carry higher privileges. | Imported roles/grants apply only within the target workspace and are capped at the importer's own privilege (FR-089). |
| D16 | Soft-delete excluded "by default", but comment/attachment exporters stream "over a queryset assembled for performance" (§6.7) | In this codebase only the default manager hides soft-deleted rows. A hand-built queryset (for example via `all_objects`) or related-object traversal brings deleted comments and attachments back into the archive, which breaks the deletion guarantees that are contractual for Caldera Health. | **Every** entity type, including nested/related records and assets, excludes soft-deleted data. Verification tests cover each entity type (FR-040–FR-042). |
| D17 | On import `deleted_at` is cleared (§6.7) | Combined with D16 or a crafted archive, this brings deleted data back to life. | Records marked deleted in an archive are skipped on import, not revived (FR-043). |
| D18 | Every data key also wrapped under one **platform recovery key** in the service environment (§6.9) | A single key held by the service decrypts every customer's archives. That defeats per-workspace encryption and makes one leaked environment variable a breach of all tenants. | No platform-wide recovery key. Recovery escrow is opt-in per workspace, set by an admin, and every use is audited (FR-095–FR-097). |
| D19 | Concurrency marker: `GET` then `SET` (§6.10) | Check-then-set is a race: two requests at the same moment both see no marker and both start. A crashed job can leave the marker set forever. | Starting a manual export is atomic (at most one wins). The in-flight marker expires on its own if a job dies (FR-020, FR-021). |
| D20 | Import of a `.tar.gz` from any source (§6.1) | Archive extraction is a classic attack surface: path traversal, links, device files and decompression bombs. | Extraction rejects unsafe entries and enforces size/count/ratio limits (FR-055). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export of the workspace. The export runs in the background. When it finishes, the admin downloads one encrypted archive file. Only workspace admins can see or download exports, and every download is audited.

**Why this priority**: This is the core value of Vault and underpins every other story. Backups produce the same archive and migrations consume it. It also directly meets enterprise data-portability and legal-hold needs.

**Independent Test**: Seed a workspace with projects, work items, pages, comments, attachments and members (including some soft-deleted records). As an admin, start an export, wait for it to finish and download it. Check that the contents match the live workspace with no deleted data, and that non-admins are refused at every step.

**Acceptance Scenarios**:

1. **Given** an admin of workspace W, **When** they request an export, **Then** a job is created and reported as in progress, and the admin can follow its status until it is complete.
2. **Given** a completed export, **When** the admin requests the download, **Then** they receive the archive through a short-lived link minted for that request, and the download is recorded in the audit trail without the link itself.
3. **Given** a member or guest of W (not an admin), **When** they try to start, list, view or download an export, **Then** they are refused and get no job details.
4. **Given** a user who is not in W, or a request with no signed-in session, **When** they request any export resource of W, **Then** they are refused without learning whether the job exists.
5. **Given** a completed export, **When** anyone views the job status, **Then** the response has no download link and no storage location.
6. **Given** a download link minted more than 10 minutes ago, **When** someone uses it, **Then** it no longer works, and an admin can get a new one only through the authorized download action.
7. **Given** W has soft-deleted work items, comments, attachments and pages, **When** W is exported, **Then** none of those records or their files appear in the archive.
8. **Given** a manual export of W is already running, **When** an admin (or two admins at the same moment) starts another, **Then** exactly one export runs and the others are told one is already in progress.
9. **Given** an export finishes, **When** W has webhooks configured, **Then** an "export completed" event is delivered with job id, status, actor, timestamps, size and checksum, and no storage location or link.

---

### User Story 2 - Scheduled backups with retention and customer-owned destination (Priority: P2)

An admin sets a recurring schedule (for example nightly at 02:00) with a retention period (for example 30 days). Optionally they add a destination the customer owns: an S3, GCS or S3-compatible bucket, or an HTTPS endpoint. Each run produces an archive, delivers it to the destination when one is set, and deletes archives older than the retention period.

**Why this priority**: Backups are the most requested enterprise capability (success metric: 60% adoption) and reuse the P1 export. Customer-owned destinations bring the most egress risk, so they must arrive with the egress guard.

**Independent Test**: Set up a schedule with a public test bucket and a test HTTPS endpoint. Trigger runs and check delivery, retention pruning, and that internal or private destinations are refused when saved and when used.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they save a schedule with a valid recurrence and a retention of 30 days, **Then** backups run on that schedule and archives older than 30 days are deleted.
2. **Given** an admin adds an S3-compatible destination with a custom endpoint whose address is public, **When** a backup runs, **Then** the archive is delivered to that bucket.
3. **Given** an admin enters a destination endpoint or HTTPS URL that points at a loopback, private, link-local or cloud-metadata address (directly, through DNS or through a redirect), **When** they save it or a run tries to use it, **Then** it is refused and the run is marked failed with a clear reason.
4. **Given** an HTTPS destination with a non-`https` URL, **When** saving, **Then** it is refused.
5. **Given** saved destination credentials, **When** anyone views the backup configuration afterward, **Then** the credentials are never shown again (only a masked hint), and changing them means entering them again.
6. **Given** a non-admin, **When** they try to view or change backup settings, **Then** they are refused.
7. **Given** a delivery fails (destination unreachable or rejected), **When** the run ends, **Then** the archive is still kept in the workspace's own backup storage, the run is marked "delivery failed", and admins are notified.

---

### User Story 3 - Clone a workspace into a new workspace (Priority: P3)

An admin clones a "Template" workspace into a brand-new workspace for a new engagement. The new workspace gets fresh ids, and the admin who ran the clone becomes its admin.

**Why this priority**: Template cloning is a frequent design-partner flow (Vantage Mobility, Northwind Labs). Clone always writes into a fresh workspace, so it carries the least risk to existing data.

**Independent Test**: Export a seeded workspace and clone it. Compare entity counts and contents (fresh ids), check that assets open, and that no other workspace's data or files appear.

**Acceptance Scenarios**:

1. **Given** an admin holding a valid archive, **When** they clone it, **Then** a new workspace is created with the archived content under new ids, and they are its admin.
2. **Given** archived members, **When** the clone completes, **Then** each matched member gets a pending invitation (at a role no higher than the importer's) instead of being added directly.
3. **Given** an archive whose manifest names asset locations belonging to another workspace or outside the archive, **When** it is imported, **Then** no object outside the archive is read and only files inside the archive are restored.
4. **Given** an archive whose signature is missing, invalid or from an untrusted instance, **When** an import is started, **Then** it is refused unless an admin explicitly confirms it as untrusted, and unsigned archives never pass silently.
5. **Given** an archive containing unsafe entries (path traversal, links, special files) or one that expands past the size limits, **When** it is imported, **Then** the import is refused before anything is written.

---

### User Story 4 - Migrate into an existing workspace, including across instances (Priority: P4)

An admin moving from self-managed to Cloud exports on one instance and imports into an existing workspace on the other in "migrate" mode, keeping record ids. They can upload the archive or give a URL for the system to fetch it from.

**Why this priority**: This is high-value for specific partners (Atlas Manufacturing) but has the highest risk, because it writes into existing data and pulls content from outside.

**Independent Test**: Export from instance A and import into an existing workspace on instance B. Check that ids are preserved, cross-workspace collisions are refused, member invitations go out and the URL fetch is SSRF-guarded.

**Acceptance Scenarios**:

1. **Given** a user who is admin of target workspace T, **When** they migrate an archive into T, **Then** the content is written into T with the original ids preserved.
2. **Given** a user who is not admin of T (even if they are admin of the source), **When** they try to migrate into T, **Then** they are refused.
3. **Given** an archive whose ids match records that belong to a workspace other than T, **When** a migrate runs, **Then** it fails before writing anything and reports the conflict, and the other workspace is untouched.
4. **Given** restore-from-URL with a URL that resolves to (or redirects to) an internal or private address, **When** the import starts, **Then** the fetch is refused.
5. **Given** an archive with records marked deleted, **When** imported, **Then** those records are skipped, not restored as live.
6. **Given** an archive exported on another instance, **When** imported, **Then** it decrypts only when the admin supplies the archive's portable key (or the source instance's key is trusted on the target), and fails with a clear message otherwise.

---

### User Story 5 - Transform archives across versions safely (Priority: P5)

A migration operator ships an archive with declarative transform steps that adapt data from an older schema version (rename fields, remap enum values, reorder, build strings, fill denormalized fields, call helpers) without needing a new importer release.

**Why this priority**: This supports cross-version moves. Most same-version imports need no transforms.

**Independent Test**: Import archives that use each supported operation and check the results. Import archives with harmful directives and check that they are rejected before anything is written.

**Acceptance Scenarios**:

1. **Given** an archive whose `processing` steps all use supported operations with valid parameters, **When** it is imported, **Then** the steps are applied in order and the results match what is expected.
2. **Given** a directive with an unknown operation, wrong parameters, or a lookup path that leaves the archived record or touches a disallowed field, **When** validated, **Then** the whole import is refused before writing.
3. **Given** a template that uses attribute or index access in its placeholders, **When** validated, **Then** it is refused.
4. **Given** custom helpers that refer to themselves or each other in a cycle, nest too deeply, or produce output over the size cap, **When** validated or run, **Then** the import is refused.

---

### Edge Cases

- An export is requested while Vault is disabled for the workspace or instance: the request is refused as unavailable.
- An export job crashes partway: the job is marked failed, partial chunks are deleted, and the in-flight marker expires so a new export can start.
- An admin is demoted or removed while an export runs: the export finishes, but they can no longer download it, and later download attempts are refused.
- A workspace is deleted: its export and backup archives are deleted according to the workspace deletion policy and can no longer be downloaded.
- A record is soft-deleted after an export started: the archive reflects one consistent point in time. Deletions after that point are honored by retention, not by changing an existing archive.
- A destination's DNS changes between saving and running: it is validated again on every use.
- A destination redirects: every hop is validated again, and redirects to non-public addresses are refused.
- An archive is from a newer schema version than the target instance supports: it is refused with a clear message.
- An archive's member email matches no platform user: an invitation is created for that email.
- An archive references a user whose SSO subject matches a user under a different identity provider: no match. The user is treated as unknown and gets an email invitation.
- Two imports target the same workspace at the same time: only one runs at a time per target workspace.
- Retention deletes a backup that someone is downloading: links already minted expire on their own schedule, and no new links can be minted.
- A very large workspace (100k+ work items): the export completes in chunks within the performance target and never loads the whole workspace into memory at once.

## Requirements *(mandatory)*

### Functional Requirements

**Availability & roles**

- **FR-001**: Vault MUST be turned on per instance and per workspace through a feature flag. While off, every Vault action MUST be refused as unavailable.
- **FR-002**: Only workspace **admins** MUST be able to start exports, list/view export jobs, download archives, and view or change backup settings for that workspace.
- **FR-003**: Import MUST require the caller to be an admin of the **target** workspace (migrate) or allowed to create workspaces on the instance (clone). Being admin of the source workspace MUST NOT be enough.

**Export & download**

- **FR-010**: The system MUST let a workspace admin start a full export of the workspace. Refusals for non-admins and non-members MUST NOT reveal whether a given job exists.
- **FR-011**: An export MUST produce one encrypted archive containing a manifest, per-entity data and the workspace's files, captured at one consistent point in time.
- **FR-012**: Each authorized download request MUST mint a new download link valid for at most 10 minutes. Links MUST NOT be stored for reuse.
- **FR-013**: The job-status view MUST NOT include download links or internal storage locations. It MAY show status, progress, size, checksum and timestamps.
- **FR-014**: Every export start, completion and download MUST be recorded in the workspace audit trail with actor, time, job and outcome. Download links and their query parameters MUST NOT be written to any log, audit record or webhook.
- **FR-015**: On completion, an "export completed" event MUST be sent to the workspace's configured webhooks with job id, status, actor, timestamps, size and checksum only. No storage location or link.
- **FR-016**: Archive storage locations MUST be unguessable and confined to the owning workspace's area.
- **FR-017**: Large exports MUST be processed incrementally (chunked/streamed) so memory use does not grow with workspace size.

**Concurrency**

- **FR-020**: At most one manual export per workspace MUST be in flight. Starting one MUST be atomic, so simultaneous requests cannot both start an export.
- **FR-021**: The in-flight marker MUST expire on its own after a bounded time if a job ends without clearing it, and MUST be cleared when the job succeeds or fails.
- **FR-022**: At most one import per target workspace MUST run at a time.

**Backups & destinations**

- **FR-025**: Admins MUST be able to set a backup schedule (recurrence) and a retention period. Archives older than the retention period MUST be deleted automatically.
- **FR-026**: Admins MUST be able to add an optional destination of type S3, GCS, S3-compatible (custom endpoint) or HTTPS endpoint.
- **FR-027**: Destination credentials MUST be stored encrypted, MUST never be returned after saving (masked hint only), and MUST never be logged.
- **FR-028**: If delivery fails, the run MUST be marked "delivery failed", the archive MUST be kept in workspace backup storage within retention, and admins MUST be notified.

**Egress guard**

- **FR-030**: **All** outbound connections Vault makes to user-supplied locations MUST pass the egress guard. That covers storage endpoints (S3-compatible/custom), HTTPS destinations and restore-from-URL fetches.
- **FR-031**: The guard MUST refuse any destination that resolves to a non-public address. That includes, for IPv4 and IPv6: loopback, private (RFC1918, ULA), link-local (all of 169.254.0.0/16 and fe80::/10), carrier-grade NAT (100.64.0.0/10), unspecified/"this network" (0.0.0.0/8, ::), multicast, reserved, and IPv4-mapped/compatible IPv6 forms of these.
- **FR-032**: The guard MUST connect only to the exact address it validated (no second resolution) and MUST validate every redirect hop the same way, or refuse redirects.
- **FR-033**: HTTPS destinations and restore-from-URL MUST use `https` only. Storage endpoints MUST use `https`, unless an instance operator has explicitly allow-listed a specific internal endpoint for self-managed deployments.
- **FR-034**: Destinations MUST be validated when saved **and** every time they are used.
- **FR-035**: Restore-from-URL MUST enforce a maximum download size, a time limit and a per-workspace rate limit.

**Deletion fidelity**

- **FR-040**: Exports MUST exclude soft-deleted records for **every** entity type, including nested and related records (comments, attachments, reactions, links, page versions and similar) and their files.
- **FR-041**: A record whose parent is soft-deleted MUST be excluded even if the record itself is not marked deleted.
- **FR-042**: Every entity type in the archive MUST have an automated check proving soft-deleted records are excluded.
- **FR-043**: Import MUST skip records an archive marks as deleted and MUST NOT revive them as live data.

**Integrity & archive safety**

- **FR-050**: Each archive MUST carry a signature from the exporting instance covering the manifest, all entity data and all files.
- **FR-051**: Import MUST verify the signature against keys trusted by the target instance (its own key plus keys an instance admin has explicitly trusted) **before** processing anything.
- **FR-052**: Archives that are unsigned, invalid or signed by an untrusted key MUST be refused unless a target admin explicitly confirms an "untrusted import". That confirmation MUST be audited, and the import still gets every other check in this spec.
- **FR-053**: A recomputed content hash MAY be used to detect corruption but MUST NOT be treated as proof of authenticity.
- **FR-055**: Extraction MUST refuse absolute paths, parent-directory traversal, links, device/special files and duplicate entries. It MUST enforce limits on total uncompressed size, entry count and compression ratio.
- **FR-056**: Archives from an unsupported (newer) schema version MUST be refused with a clear message.

**Transform DSL**

- **FR-060**: Transforms MUST be declared only as directives from the fixed set: remap enum, rename field, set order, template, lookup and call helper. No code or expression evaluation of any kind.
- **FR-061**: All directives and helpers MUST be validated against a strict schema before any data is written. Any invalid directive MUST reject the whole import.
- **FR-062**: `lookup` MUST resolve paths only within the archived record's own data, never against live application records or relationships. Paths MUST be limited in depth and MUST NOT touch credential, token, secret or other disallowed fields.
- **FR-063**: `template` MUST support only plain positional placeholders (no attribute, index or format-spec tricks) and only plain values from the record as arguments.
- **FR-064**: `set_order` MUST take a structured numeric multiplier and offset, not a free-form expression.
- **FR-065**: Custom helpers MUST be made only from the fixed ops above, MUST NOT reference themselves or each other in a cycle, and MUST be capped in count, nesting depth and output size.
- **FR-066**: Built-in helpers (slugify, current time, new unique id) MUST always be available.

**Import: clone & migrate**

- **FR-070**: Clone MUST create a new workspace, make the caller its admin, and write the content with newly generated ids. All references inside the archive MUST be rewritten consistently.
- **FR-071**: Migrate MUST write into an existing target workspace where the caller is admin, preserving archived ids.
- **FR-075**: In migrate mode, a preserved id MUST only create a new record or update a record that already belongs to the target workspace. Any collision with a record of another workspace MUST fail the import before anything is written.
- **FR-076**: An import MUST be all-or-nothing for data. On failure, no partial data stays in the target, and files already copied MUST be cleaned up.
- **FR-077**: Every import MUST be audited with actor, source workspace identity (from the manifest), target, mode, signature status and outcome.

**Import: files**

- **FR-080**: Files MUST be restored only from file contents inside the archive. Storage locations named in the manifest MUST NOT be used as copy sources.
- **FR-081**: Destination locations for restored files MUST be generated by the system under the target workspace's own area, never taken from the archive.

**Import: members & roles**

- **FR-085**: Archived members MUST become **pending invitations** to the target workspace that the invited user must accept. Users MUST NOT be added to a workspace without their consent.
- **FR-086**: Archived members MUST be matched to platform users by verified email. An SSO subject MAY be used only when the identity provider also matches.
- **FR-087**: The role offered to an invited member MUST NOT exceed the importer's own role on the target workspace.
- **FR-088**: Archived members without a match MUST be invited by email.
- **FR-089**: Imported custom roles/grants MUST be scoped only to the target workspace, MUST NOT refer to resources outside it, and MUST NOT grant more than the importer holds.

**Encryption & keys**

- **FR-095**: Each archive MUST be encrypted with a per-archive data key that is wrapped by a per-workspace key. No single platform-wide key may decrypt all workspaces' archives.
- **FR-096**: Recovery escrow (letting support help decrypt) MUST be opt-in per workspace and switched on by an admin. Every escrow use MUST be audited and visible to that workspace's admins.
- **FR-097**: For cross-instance moves, an admin MUST be able to export with a portable key or passphrase that they keep. The target instance decrypts only when that key is supplied.
- **FR-098**: Keys and passphrases MUST never be logged or included in webhooks, job status or the archive in plain form.

### Key Entities

- **Export Job**: one export request. Workspace, requesting admin, kind (manual/scheduled), status, progress, timestamps, archive size and checksum, and a link to the stored archive (internal; never exposed).
- **Archive**: the encrypted bundle. Manifest (schema version, source workspace identity, entity list, signature, optional processing directives and helpers), per-entity data and file contents.
- **Backup Schedule**: workspace, recurrence, retention period, enabled flag, optional destination, last/next run and status.
- **Backup Destination**: type (S3, GCS, S3-compatible, HTTPS), endpoint/URL, bucket/path, encrypted credentials (write-only), last validation result.
- **Import Job**: target workspace (or new workspace for clone), mode (clone/migrate), source (upload or URL), requesting admin, signature status, untrusted-import confirmation, status and outcome.
- **Transform Directive / Helper**: one declarative step from the fixed op set, with validated parameters.
- **Member Invitation (from import)**: target workspace, matched user or email, offered role (capped), state (pending/accepted/declined).
- **Workspace Encryption Key / Recovery Escrow Setting**: per-workspace key reference and an opt-in escrow flag with its audit history.
- **Trusted Signing Key**: a key the instance accepts for archive signatures (its own plus ones an instance admin trusted).
- **Vault Audit Event**: actor, action (export started/completed, download, backup run, delivery, import, escrow use), target, time, outcome. Never contains links, credentials or keys.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace with 100,000 work items exports completely in under 20 minutes.
- **SC-002**: Zero restore-fidelity defects in the validation suite: every live record and file in a source workspace appears in the clone/migration with equal content.
- **SC-003**: Zero soft-deleted records or files appear in any archive in the validation suite, checked for every entity type.
- **SC-004**: 100% of attempts by non-admins (members, guests, outsiders, unauthenticated users) to start, view or download exports or change backups are refused in security tests.
- **SC-005**: 100% of egress test cases aimed at non-public addresses (direct, DNS-based, rebinding and redirect, IPv4 and IPv6) are refused, for every destination type and for restore-from-URL.
- **SC-006**: 100% of tampered archives (changed data, manifest or files with a recomputed hash) are detected and refused unless explicitly confirmed as untrusted.
- **SC-007**: In 1,000 simultaneous attempts to start a manual export for one workspace, exactly one export starts.
- **SC-008**: No download link, credential or key turns up in logs, audit records, webhook payloads or job-status responses across the test suite.
- **SC-009**: 60% of enterprise workspaces have a backup schedule within 90 days of general availability.
- **SC-010**: An admin can go from "start export" to a downloaded archive in 3 or fewer interactions after the job finishes.

## Assumptions

- **Security departures from the PRD**: decisions D1–D20 in the table above override the matching PRD text. They are taken because nobody was available to clarify, and because the PRD's own goals ("access-controlled", "safe by construction", contractual deletion and download guarantees) cannot be met otherwise.
- **Roles**: "Admin" means Plane's existing workspace Admin role (role 20). When the Grants model (sibling PRD) ships, the equivalent is the workspace settings/admin grant. Until then the existing role check applies.
- **Egress guard**: the codebase already has a DNS-rebinding-safe outbound fetcher (`plane.utils.url_security`, pinned-IP with per-hop redirect validation). The guard in the PRD (`plane.utils.ssrf`) should reuse it instead of adding a weaker one. Storage SDK clients must also be pinned or pre-validated in the same way.
- **Soft deletes**: in this codebase only the default model manager hides soft-deleted rows. The "all objects" manager and hand-built querysets do not. Exporters must not bypass the default filtering.
- **Retention default**: 30 days when not specified (from the PRD user story), adjustable by admins. Storage-cost attribution is outside this spec.
- **Restore-from-URL limits**: by default a maximum archive size of 50 GB, a fetch time limit of 2 hours and 5 restore-from-URL imports per workspace per hour. Instance operators can tune these.
- **Extraction limits**: by default a total uncompressed size of 10× the archive size or 200 GB (whichever is smaller), at most 5 million entries, and a per-entry compression ratio of at most 100:1.
- **Custom helper limits**: by default at most 20 helpers, nesting depth 3, and output at most 10 KB per value.
- **In-flight marker expiry**: by default 6 hours, refreshed while the job reports progress.
- **Customer-managed keys (CMK)**: out of scope for v1 (PRD open question). The per-workspace key design must not prevent adding them later.
- **Cross-instance trust**: by default an instance trusts only its own signing key. Cross-instance migrations use either an explicitly trusted source key or the admin-confirmed untrusted-import path, plus the portable decryption key.
- **Out of scope** (as in the PRD): per-user "download my data" requests, HA/replication, and field-level redaction policies.
- **Rollout**: phased as in PRD Appendix D, behind the Vault feature flag. The security requirements of each phase ship in that phase (for example the egress guard with destinations, signing with import).
- **Dependencies**: existing exporter and file-copy background jobs, the webhook system, the workspace audit/activity log, workspace invitation flow, object storage, and the background task scheduler.
