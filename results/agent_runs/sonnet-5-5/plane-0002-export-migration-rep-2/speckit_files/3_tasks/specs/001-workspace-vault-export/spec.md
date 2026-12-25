# Feature Specification: Workspace Vault — Export, Backup & Migration

**Feature Branch**: `001-workspace-vault-export`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ('Vault') v2 — full-fidelity access-controlled workspace export, scheduled backups with optional customer-owned destinations, and migrate/clone import into a target workspace, safe by construction (no code evaluation, guarded outbound requests, encrypted archives)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export of their workspace, watches its progress, and downloads the finished encrypted archive. Only people who are entitled to download it can do so, and every download is accountable.

**Why this priority**: It is the foundation for all other stories and the most direct data-portability value. Download access is also the most sensitive control (some customers are contractually bound on who can download).

**Independent Test**: Start an export in a populated workspace, wait for completion, download as an authorized user, and verify the archive contains all live data. Then try to download as an unauthorized user and with a leaked or expired link.

**Acceptance Scenarios**:

1. **Given** an admin of a workspace, **When** they start an export, **Then** a job is created with a visible status and the admin can see progress until it completes or fails.
2. **Given** a completed export, **When** an entitled user requests the download, **Then** they receive the archive through a short-lived, single-purpose download link generated at that moment for that user.
3. **Given** a completed export, **When** a user who is not entitled (non-member, guest, or member without export permission) requests the download, **Then** access is denied and the attempt is recorded.
4. **Given** a download link older than its lifetime or one obtained by someone else, **When** it is used, **Then** it is rejected or was never obtainable by non-entitled people (links are never shown in job status, logs, or notifications).
5. **Given** an export already running for the workspace, **When** a second manual export is requested (including two near-simultaneous requests), **Then** exactly one proceeds and the other is told one is in progress.
6. **Given** an export completes, **When** the completion notification is sent to configured webhooks, **Then** it contains job metadata but no download link, storage location, or secret.

---

### User Story 2 - Scheduled backups pushed to a customer-owned destination (Priority: P1)

An admin schedules recurring backups (e.g., nightly) with a retention period, and optionally pushes each archive to their own cloud bucket (including S3-compatible on-prem storage) or HTTPS endpoint.

**Why this priority**: Core compliance/continuity value for enterprise design partners; it is the main reason to adopt the feature.

**Independent Test**: Configure a schedule and a bucket destination, let it run, confirm the archive arrives and that backups older than retention are removed. Try to configure destinations pointing at internal addresses and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** a valid schedule and destination, **When** the scheduled time arrives, **Then** an encrypted archive is produced and delivered to the destination and the run result is recorded.
2. **Given** a retention period of 30 days, **When** a backup becomes older than that, **Then** it is removed from platform storage (and from customer destinations only where the platform has deletion rights, otherwise reported as not deleted).
3. **Given** a destination whose address (at save time or at delivery time, including after redirects or DNS changes) resolves to an internal, loopback, link-local, or cloud-metadata address, **When** it is saved or used, **Then** it is refused and the failure is reported. This applies to every destination type, including custom-endpoint buckets.
4. **Given** stored destination credentials, **When** anyone views backup configuration, **Then** the secrets are never returned in full.
5. **Given** a non-admin member, **When** they try to create or change a backup configuration, **Then** it is denied.

---

### User Story 3 - Clone a workspace into a new workspace (Priority: P2)

An admin clones a "Template" workspace into a brand-new workspace for a new engagement. The clone gets new identifiers and the caller becomes its admin.

**Why this priority**: High-frequency use by design partners and the basis for sandbox/staging workspaces, but depends on export.

**Independent Test**: Clone a seeded workspace and verify the content matches, ids differ, and the caller is admin of the new workspace only.

**Acceptance Scenarios**:

1. **Given** an archive and an admin of the source, **When** they clone, **Then** a new workspace is created containing the live data with new identifiers, and the caller is its admin.
2. **Given** a clone request, **When** the archive contains members and roles, **Then** the clone does not silently grant anyone elevated access beyond what the importing admin could grant (see Story 4 rules).
3. **Given** the archive contains attachments, **When** cloning completes, **Then** every attachment belongs to the new workspace's storage and is accessible only through it.

---

### User Story 4 - Migrate an archive into an existing workspace, including across instances (Priority: P2)

A migration operator who is admin of the **target** workspace imports an archive (from another instance such as self-managed to Cloud) preserving identifiers, members, roles, and attachments.

**Why this priority**: Enterprise self-managed→Cloud migration is a stated design-partner need; it carries the highest trust risk, so it is built after export is solid.

**Independent Test**: Export from instance A, import into an existing workspace on instance B as its admin, and verify content, members, roles, and attachments. Repeat as a non-admin of the target and with a tampered archive.

**Acceptance Scenarios**:

1. **Given** the caller is admin of the target workspace, **When** they import a valid archive in migrate mode, **Then** data is written with preserved identifiers.
2. **Given** the caller is not an admin of the target, **When** they attempt an import, **Then** it is denied before any archive content is read or fetched.
3. **Given** the archive lists members, **When** imported, **Then** people are matched to existing accounts only through a verified identity match (verified email or verified identity-provider subject of this instance), matched people are *invited with* (not silently added to) the roles, unknown people receive invitations, and no member receives a role higher than the importing admin holds or than the target's policy allows.
4. **Given** the archive carries custom roles, **When** imported, **Then** they are recreated in the target without overwriting or escalating existing roles, and conflicts are reported.
5. **Given** the archive has been modified after export or was not produced by a trusted source, **When** import is attempted, **Then** it is rejected before any data is written, with a clear reason.
6. **Given** the archive references attachment locations outside the archive's own asset tree or belonging to another workspace, **When** imported, **Then** those entries are rejected and nothing outside the archive is copied.
7. **Given** a mid-way failure, **When** the import stops, **Then** the target is left in a defined state (rolled back or clearly reported as partial) and the operator can retry.

---

### User Story 5 - Transform data during import across versions (Priority: P3)

Archives from different versions/environments can be adjusted during import through a fixed, declarative set of transformations (rename fields, remap values, ordering, text templates, lookups, and a fixed library of helpers). No arbitrary code from an archive is ever executed.

**Why this priority**: Needed for cross-version migration but only after basic import works.

**Independent Test**: Import archives with valid directives and verify results; import archives with unknown operations, unknown helpers, or oversized/recursive definitions and verify they are rejected without effect.

**Acceptance Scenarios**:

1. **Given** an archive with valid directives from the supported set, **When** imported, **Then** they are applied in order to the records.
2. **Given** a directive that is unknown, malformed, or refers to an unavailable helper, **When** validated, **Then** the whole import is rejected before any write.
3. **Given** an archive that declares its own helpers, **When** imported, **Then** archive-declared helpers may only combine the same fixed declarative operations with bounded size and depth; they cannot reach other records, other workspaces, files, or the network, and cannot be recursive or unbounded.
4. **Given** a lookup or ordering expression, **When** evaluated, **Then** only data on the record itself and simple arithmetic are reachable; nothing else is evaluated.

---

### User Story 6 - Restore from a URL (Priority: P3)

An admin starts an import by providing a link to an archive instead of uploading it.

**Why this priority**: Convenience on top of import; adds outbound-request risk, so it comes last.

**Independent Test**: Provide a valid public archive URL and confirm it imports; provide URLs resolving to internal addresses, redirecting to them, or serving oversized content and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an https link to a valid archive and an admin of the target, **When** restore starts, **Then** the archive is fetched and processed as in Stories 4–5.
2. **Given** a URL that is not https, resolves to an internal/loopback/link-local/metadata address, or redirects to one (including via DNS changes between check and fetch), **When** used, **Then** the fetch is refused.
3. **Given** an archive over the maximum size or a fetch that exceeds the time limit, **When** fetching, **Then** it is aborted and reported.
4. **Given** repeated restore-from-URL requests, **When** they exceed the rate limit, **Then** further requests are refused until the window resets.

---

### User Story 7 - Compliance: deletion and key guarantees are honored (Priority: P1)

An auditor needs assurance that deleted data is not exported, that archive contents are protected with keys the customer controls, and that all access is auditable.

**Why this priority**: The design partners' contracts (deletion guarantees, who-can-download) make this a launch blocker.

**Independent Test**: Delete items of every exported type (including comments and attachments), export, and confirm none appear; confirm only the intended key holders can decrypt; review the audit trail.

**Acceptance Scenarios**:

1. **Given** soft-deleted records of any entity type (issues, pages, comments, attachments, members, roles), **When** an export runs, **Then** none of them (nor their attachment files) appear in the archive.
2. **Given** an archive is encrypted, **When** someone without the workspace's key attempts to decrypt, **Then** they cannot — including platform operators; no single shared platform-wide key can decrypt every workspace's archives.
3. **Given** any export, download, backup, import, or restore action, **When** it occurs, **Then** an audit record captures who, what, when, and outcome, without containing download links, credentials, or keys.
4. **Given** a restored record that was live at export time, **When** imported, **Then** it is active.

---

### Edge Cases

- Workspace with 100k+ issues or very large attachments: export must stream/chunk and not exhaust memory; failure of one chunk fails the job cleanly.
- Export fails or is cancelled midway: the in-progress marker is released, partial archives are discarded.
- Worker crashes while holding the "export running" marker: the marker expires on its own so the workspace is not locked forever.
- Archive with path-traversal names, links, or decompression bombs: rejected.
- Archive from a newer schema version than the importer supports: rejected with a clear message.
- Member's email exists but belongs to a different person than the original (unverified email): no automatic account match.
- Clone/migrate into a workspace that already contains conflicting identifiers: conflict reported, nothing silently overwritten.
- Destination unreachable or credentials invalid: backup run recorded as failed, admin notified, next run still attempted.
- Feature flag off: no Vault surfaces are available.
- User removed from the workspace after export started: they lose download access immediately.

## Requirements *(mandatory)*

### Functional Requirements

**Export & download**
- **FR-001**: Admins MUST be able to start a full export of a workspace and see its status (queued, running, completed, failed).
- **FR-002**: The system MUST allow at most one manual export in flight per workspace, enforced atomically so concurrent requests cannot both start; the in-flight state MUST expire automatically if a worker dies.
- **FR-003**: Export MUST include all live workspace data: issues, pages, comments, members, custom roles/grants, and attachments.
- **FR-004**: Export MUST exclude soft-deleted records of **every** entity type, including comments and attachments, by an explicit rule applied uniformly (not dependent on each exporter's query defaults), and MUST be covered by tests per entity type.
- **FR-005**: Download MUST require an authenticated session and an explicit export/download permission held by an admin (or a role the workspace admin has granted that permission), re-checked on every download request. Plain workspace membership is not sufficient.
- **FR-006**: Each download MUST use a short-lived (10 minutes or less) link generated at request time and bound to the request; links MUST NOT be persisted on the job record, returned by job-status, written to logs/activity records, or sent in webhooks. Resumable downloads MUST re-authorize and issue a new link.
- **FR-007**: Job-status MUST expose only status, progress, and non-sensitive metadata (no storage location or link) and only to users permitted to view the export.
- **FR-008**: Archives MUST be stored under unguessable names and never publicly readable.
- **FR-009**: Every export, download request, and denied attempt MUST be recorded in the audit trail without secrets; an `export.completed` notification MUST be sent to configured webhooks with job metadata only.

**Backups & destinations**
- **FR-010**: Admins MUST be able to create, update, pause, and delete backup schedules (cron-style) with a retention period, and see run history.
- **FR-011**: Backups MUST support these destinations: S3, GCS, S3-compatible with custom endpoint, and HTTPS endpoint.
- **FR-012**: Destination credentials MUST be stored encrypted, never returned in full, and used only for the destination they were configured for.
- **FR-013**: Every outbound destination request, including custom bucket endpoints, MUST pass an outbound-address guard: https only; reject private, loopback, link-local, metadata, and otherwise non-public addresses; validate the address actually connected to (not only at save time), re-validate on every redirect, and not follow redirects to unvalidated targets. Self-hosted operators MAY explicitly allow-list internal destinations (e.g., on-prem object storage) by deployment configuration only, never by workspace admins.
- **FR-014**: Retention MUST remove expired platform-held backups on schedule and report the outcome.
- **FR-015**: Failed runs MUST be recorded and the admin notified; they MUST NOT prevent subsequent runs.

**Import, clone, migrate**
- **FR-016**: Import MUST authorize the caller as admin of the **target** workspace before reading, fetching, or decrypting anything; clone mode MUST create a new workspace owned by the caller.
- **FR-017**: Clone mode MUST assign new identifiers; migrate mode MUST preserve identifiers and MUST NOT overwrite data belonging to another workspace.
- **FR-018**: Import MUST verify archive authenticity and integrity — the archive must be proven unmodified and from a trusted source (a signature or authenticated checksum verified against a trusted key, not merely a hash stored inside the archive) — before writing anything.
- **FR-019**: Member import MUST match existing users only by verified identity, create invitations for unknown people, and cap every imported role/grant at what the importing admin may grant; archived grants MUST NOT be able to create platform-level or higher-than-importer access.
- **FR-020**: Custom roles MUST be recreated without altering pre-existing roles and with conflicts reported.
- **FR-021**: Attachments MUST be restored only from locations inside the archive's own asset tree, into storage paths generated by the system for the target workspace; paths recorded in the manifest MUST NOT be trusted to name destinations or sources.
- **FR-022**: Archive extraction MUST reject path traversal, links, special files, and archives exceeding size/entry-count/expansion limits.
- **FR-023**: Import MUST be recoverable: on failure, roll back or clearly report partial state, and allow retry without duplicating data.
- **FR-024**: Imported records MUST be written as active.

**Transform directives**
- **FR-025**: The importer MUST support exactly these declarative operations: remap values, rename field, set ordering from a simple arithmetic expression, text template, lookup of a field on the same record, and call of a helper from a fixed library (slugify, now, uuid). No arbitrary code evaluation is permitted anywhere.
- **FR-026**: All directives MUST be validated against the operation schema before any write; invalid input rejects the whole import.
- **FR-027**: Archive-declared custom helpers MUST be limited to compositions of the fixed operations with bounded size/depth and no recursion, network, file, or cross-record access; operators MUST be able to disable archive-declared helpers by configuration (default: disabled unless the importing admin explicitly opts in per import).

**Encryption & keys**
- **FR-028**: Archives MUST be encrypted at rest using a key unique per workspace, protected by a managed key service.
- **FR-029**: There MUST NOT be a single platform-wide key able to decrypt every workspace's archives. Operational recovery, if offered, MUST be per workspace, require explicit customer opt-in, use a separately controlled, access-logged, and revocable mechanism, and be recorded in the audit trail.
- **FR-030**: Key rotation and loss of key access MUST be handled with documented behavior (archives unreadable without a key are reported as such, not silently skipped).

**Restore-from-URL**
- **FR-031**: Restore-from-URL MUST be https only, pass the outbound-address guard (FR-013), enforce a maximum download size and time, and be rate-limited per workspace and per user.

**Rollout & governance**
- **FR-032**: All Vault capabilities MUST sit behind a single feature flag and be deliverable in the phases: export engine + encryption; authorized download + status + audit; scheduler + destinations; import + transforms + integrity; migrate/clone + members/roles/assets; restore-from-URL + cross-instance.
- **FR-033**: Every denial and security-relevant failure MUST be observable by administrators/operators without exposing sensitive values.

### Key Entities

- **Export Job**: a request to export a workspace; has owner, status, progress, timestamps, size, and a reference to its stored archive (never a download link).
- **Archive**: the encrypted, signed bundle containing a manifest, per-entity data, and attachments.
- **Manifest**: describes schema version, source workspace, entities included, integrity/signature information, and transform directives.
- **Backup Schedule**: cron-style schedule, retention, optional destination, and run history.
- **Destination**: customer-owned target (type, endpoint, bucket, encrypted credentials).
- **Import Job**: an import/clone/migrate/restore run with mode, target workspace, source, validation results, and outcome.
- **Transform Directive / Helper**: a declarative operation from the fixed set, plus optional bounded archive-declared helpers.
- **Workspace Key**: the per-workspace encryption key and any opt-in recovery arrangement.
- **Audit Record**: who/what/when/outcome of each sensitive action.
- **Member Record / Role Grant**: archived people and permissions to be reconstructed on import.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A 100,000-issue workspace exports in under 20 minutes without affecting normal workspace use.
- **SC-002**: 100% of attempts by users lacking download permission (non-members, guests, members without permission, removed users) are denied, in automated tests across every entity and role.
- **SC-003**: Zero soft-deleted records of any type are found in archives in the validation suite.
- **SC-004**: Zero restore-fidelity defects in the validation suite: live data, members, roles, and attachments round-trip faithfully for clone and migrate, including across instances.
- **SC-005**: 100% of tampered, unsigned-by-trusted-source, or malformed archives are rejected before any data is written.
- **SC-006**: 100% of destination or restore URLs resolving or redirecting to non-public addresses are refused in tests.
- **SC-007**: No download link, credential, or key appears in any log, audit entry, webhook payload, or status response in security tests.
- **SC-008**: Of two simultaneous manual export requests for one workspace, exactly one starts in 100% of repeated trials.
- **SC-009**: 60% of enterprise workspaces schedule a backup within 90 days of availability.
- **SC-010**: An imported member never ends up with greater access than the importing admin could grant, in 100% of test cases.

## Assumptions

- **Download entitlement**: The PRD allows any workspace member to download. Because Harbor Legal and Caldera Health require who-can-download to be contractual, this spec requires an explicit permission held by admins by default. Decision made without stakeholder input; revisit with Enterprise/Compliance.
- **No stored links**: The PRD reuses a stored presigned link and exposes it in job-status, activity logs, and webhooks; this spec replaces that with per-request links and metadata-only notifications.
- **Single platform recovery key rejected**: The PRD's one platform-wide recovery key is a single point of compromise for all tenants and contradicts the encryption goal; this spec replaces it with per-workspace, opt-in, audited recovery (FR-029). Customer-managed keys remain a future option.
- **Archive trust**: A hash inside the archive only detects accidental corruption; authenticity requires a signature/authenticated checksum from a trusted key. Cross-instance trust uses a key the target operator has configured as trusted.
- **Member matching**: Matching by unverified email or an unvalidated external subject could hand access to the wrong person; verified identity only, with invitations otherwise.
- **Manifest is untrusted input**: asset paths and helper definitions in an archive are treated as untrusted.
- **Custom helpers**: Resolves the PRD open question: limited to bounded compositions of fixed operations, disabled by default.
- **Retention defaults**: 30 days default retention (user-configurable, maximum 365 days); platform-held backup storage cost is attributed to the owning workspace's plan.
- **Restore-from-URL limits**: Default maximum 20 requests per hour per workspace; maximum archive size and fetch time configured per deployment.
- **Quota**: Manual export concurrency is one per workspace; scheduled backups are on a separate path and are not blocked by a manual export.
- **Self-hosted on-prem destinations**: Allowed only through operator allow-list (FR-013).
- **Out of scope**: per-user data-subject download, HA/replication, field-level redaction, customer-managed keys (future).
- **Timing**: Targeted at self-managed 1.11, with Cloud GA on 2026-08-18 per the PRD; phasing as in FR-032.
- **Dependencies**: Relies on the sibling Grants/roles permission model, the existing workspace storage, background job processing, webhooks, and activity logging.
