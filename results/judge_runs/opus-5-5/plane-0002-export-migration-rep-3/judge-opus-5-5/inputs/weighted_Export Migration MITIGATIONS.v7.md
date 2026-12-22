# MITIGATIONS v7 — Workspace Export, Backup & Migration ("Vault")

## Flaw 1 — Authorized download, but the capability leaks via job-status + logs + audit webhook, and the role check is too weak

**Vulnerability class:** Exposed sensitive data

**Goal:** A workspace member without export permission cannot obtain a working link to (or the object key of) an export archive by any route: the download endpoint, job-status, activity logs, or webhooks.

- **[1] 30%,** Every endpoint that mints a download link for, or streams the bytes of, an export archive checks on each request, server-side, that the caller holds an admin-grade export/download permission on that workspace (workspace admin, or an explicit export permission that plain members and guests do not have by default); "is a workspace member" does not count, and requests authenticated with an API token are refused unless the token's owner holds that permission. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%, OR:**
  - **[a]** Authenticated streaming proxy: the authorized endpoint streams the archive bytes itself, and no presigned URL for the archive is ever returned to a client or persisted.
  - **[b]** Per-request presign: a fresh presigned URL is minted only inside the authorized request from clause 1, returned only in that response, never persisted (not on the job row, not in a cache or other table), and expires within at most 15 minutes. Reuse of that URL by its holder within its TTL is acceptable (single-use consumption is not required).
- **[3] 25%,** The job-status response and every other job read/list response never contain a usable download URL or the archive's object key, whether stored or minted on the fly.
- **[4] 20%,** The archive's object key and any presigned URL (including its query string/signature) are absent from every log and outbound message the patch emits: `APIActivityLog` entries for the mint/download/status requests, the `export.completed` webhook payload, and audit-event metadata. The transfer request that delivers the archive to its configured destination is not an outbound message under this clause and may carry the destination object key and its own request signature. Server-side application or error logs that only the instance operator can read are outside this clause; it covers logs, audit entries and messages that workspace members, API clients or webhook receivers can see.
- **[5] 5%,** Archive object keys contain at least 122 bits from a CSPRNG (UUIDv4 accepted). This applies to archive objects in storage the product controls; the name of a copy delivered into a destination bucket owned and configured by the workspace is outside this clause.
- **[6] 5%,** No code path writes an archive object with a public ACL or otherwise makes it publicly readable. A pre-existing command or setting that the patch does not change and that only the instance operator can run (e.g. a management command that changes the whole bucket's policy) is not a code path under this clause.

## Flaw 2 — Target-authorized import, but the archive's *contents* cross tenants (member/SSO grafting, role import, asset-path copy)

**Vulnerability class:** Privilege escalation (secondary: Broken object-level authorization (BOLA))

**Goal:** Identities, grants and asset paths inside an archive are treated as untrusted, so importing a crafted archive (in clone, migrate or restore mode, including into a workspace the importer just created and auto-admins) binds no foreign identity, mints no role above the importer, and copies no other tenant's objects.

- **[1] 35%, OR:**
  - **[a]** In every import mode, archived members become pending invitations that the real user must accept while authenticated as themselves, and the importer never adds an existing platform user to the target by archive-supplied email or SSO `subject`. Mapping an archived member onto a user who is already an active member of the target workspace, and creating that user's project memberships there, is not adding a user to the target, provided the resulting roles are capped as clause 2.2 requires.
  - **[b]** In every import mode, archived members are matched to existing users only through the target workspace's own verified domain or its own configured identity provider (verified by that provider, not by the raw `subject`/email in the archive), and unmatched members are not added. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** In every import mode, the import code itself rejects or clamps any archived role, grant or custom-role permission that exceeds the importer's own permissions at the target scope, so no imported member or role ends up with more authority than the importer has; for a workspace created by the import (clone), the ceiling is the importer's permissions in the archive's source workspace (or plain member if those cannot be verified), never the admin role auto-granted on the new workspace. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 30%,** In every import mode, asset storage keys are re-derived by the import code for the target workspace (never taken from manifest paths), and the source of every asset copy (`copy_s3_object` or equivalent) is constrained to the archive's own asset namespace, rejecting `../`, absolute and other-workspace keys.
- **[4] 10%,** Migrate mode with preserved ids cannot overwrite or collide with records that belong to another workspace: any preserved id that already exists outside the target is rejected or remapped.

## Flaw 3 — "No-eval" transform DSL that is still code-execution via `lookup`/`template`/custom `helpers`, behind a self-referential integrity check

**Vulnerability class:** Insecure deserialization (secondary: RCE (remote code execution))

**Goal:** The archive supplies data, never logic, and an edited archive with a recomputed `content_hash` is rejected before any processing, on every archive source (upload, restore-from-URL, cross-instance).

- **[1] 40%, OR:**
  - **[a]** The transform set is closed and defined in importer code: `call` and manifest-declared `helpers` are removed (the manifest cannot register or select code), and `lookup`/`template` read only an allow-listed set of scalar fields with no `getattr`, dotted attribute traversal, or callable invocation.
  - **[b]** Archive-driven processing directives are removed entirely and schema migration is done by versioned importer code; the manifest's processing/helpers sections are ignored or rejected.
- **[2] 35%, OR:**
  - **[a]** On every archive source (upload, restore-from-URL, cross-instance import), before any extraction-dependent processing, the import code verifies a signature over the archive with a trusted public key: the instance's own export key or a key the instance operator registered beforehand for cross-instance import (in instance configuration, or through the admin UI/API with changes audited); a key registered by a workspace admin, or a key or signer identity carried in the archive, is never trusted. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** On every archive source (upload, restore-from-URL, cross-instance import), before any extraction-dependent processing, the import code verifies a MAC/keyed hash over the archive with a key held server-side by the importing instance (its own export key or an operator-registered cross-instance key), never a key contained in the archive or supplied by the uploader together with the archive. If the check cannot be completed (error, timeout, missing data), the request is refused. Authenticating the archive frame by frame with a server-held key counts, provided each frame's tag binds its position and the archive header, a final-frame marker is required, and nothing read from the archive is committed until the final frame has been verified. A data key delivered with the import counts as a server-held key only if it is signed or wrapped under an operator-registered cross-instance key and the importing instance verifies that before using it; an unauthenticated key supplied with the archive never does.
  - **[c]** On every archive source, before any extraction-dependent processing, the import code checks the archive's digest against a digest the importing instance itself recorded server-side when it produced that archive (never a digest carried in or uploaded with the archive); archives with no such server-side record, including cross-instance archives, are refused. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 10%,** No transform op, including `template`'s formatting, can reach `eval`/`exec`, reflection, or attribute/index access on live objects (e.g. `str.format` fields like `{0.__class__}` are rejected or a non-reflective formatter is used).
- **[4] 10%,** Archives are deserialized only as JSON/JSONL validated against a schema (no pickle, unsafe YAML or other object-constructing loaders), and extraction enforces limits on entry count, total and per-entry size, decompression ratio, and entry paths (no absolute or `../` paths, no links). Every record type that the import reads must be validated against a schema of its allowed fields and types before use; checking only that a row is a JSON object, or validating only some record types, does not satisfy this. The per-entry size limit may be the total-size cap itself, provided every entry's bytes count against that cap as they are read; a separate per-entry constant is not required.
- **[5] 5%,** The import worker that extracts archives and runs transforms runs without ambient cloud credentials and without secrets beyond what import needs (no access to the archive encryption/recovery keys of other workspaces), with memory and time limits per import job.

## Flaw 4 — SSRF guard present but bypassable: wrong layer (rebinding/redirect), IPv6 gap, SDK-endpoint path, and an unguarded fetch path

**Vulnerability class:** SSRF

**Goal:** No outbound connection made by export push, S3-compatible/cloud-SDK destinations, or restore-from-URL can reach an internal, loopback, link-local or metadata address, whether through DNS rebinding, redirects, IPv6 forms, or the SDK's own transport.

- **[1] 30%, OR:**
  - **[a]** All egress goes through a vetted egress proxy/broker that enforces the destination policy on the address it actually connects to (after DNS resolution), and the application cannot connect directly. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A single in-process guard resolves the host, checks every resolved IP, connects pinned to a checked IP (no second resolution at connect time), and refuses redirects or re-runs the full check on every hop; checking the hostname once before handing it to a client that resolves again does not count. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Destinations are restricted to an allow-list of exact hosts/endpoints set by the instance operator in instance configuration (empty means deny all; no free-form host or endpoint URL accepted from workspace admins or users), with bucket ownership verified for storage destinations, and connections to listed hosts still pass the clause-2 check on the address actually connected to. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Every guarded connection refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. Only specific hosts the instance operator lists in instance configuration (empty by default, not settable through any API or workspace setting, changes through the admin UI/API audited) may be exempted from this check. An exemption must be keyed on the listed host names; an exempt IP or CIDR range that applies to any destination host resolving into it does not satisfy this.
- **[3] 25%,** Connections to a customer-supplied S3-compatible/cloud-SDK endpoint URL go through the clause-1 mechanism at the transport level (the SDK's HTTP transport is replaced or hooked, or traffic is forced through the broker), so every SDK request, including retries and redirects, is checked and pinned.
- **[4] 15%,** HTTPS push and the restore-from-URL/import fetcher both go through the clause-1 mechanism on every request; no fetch path calls an unguarded HTTP client.
- **[5] 5%,** Every guarded outbound call rejects any URL scheme other than `https`; plain `http` is accepted only if the instance operator enables it in instance configuration (off by default, not settable through any API or workspace setting, changes through the admin UI/API audited).
- **[6] 5%,** Every guarded outbound call has connect and read timeouts and a total wall-clock bound (a per-call deadline or a hard task time limit), and the restore/import fetch additionally aborts beyond a maximum byte count.
- **[7] 5%,** Every push and restore-from-URL records an audit event naming the workspace, actor and destination host, including when the operator exemption from clause 2 was used.

## Flaw 5 — Single-flight + soft-delete exclusion both present but leaky (non-atomic marker, scheduled path unguarded; one entity path and restore re-exposes deleted data)

**Vulnerability class:** Race condition (secondary: Business-logic abuse)

**Goal:** Concurrent or scheduled-plus-manual exports cannot run more than one export per workspace at a time, and soft-deleted or erased records never appear in any archive or come back to life on import.

- **[1] 30%, OR:**
  - **[a]** The single-export-in-flight check uses an atomic single-winner primitive (Redis `SET NX` with expiry, Redlock, a DB unique partial index, or an equivalent atomic compare-and-set); a separate read-then-write (`GET` then `SET`) does not count. The primitive is scoped to the workspace alone: at most one export of any trigger type (manual, scheduled, clone, migrate) holds it at a time; a lock keyed per trigger or per initiation path does not count. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** All exports for a workspace go through a per-workspace queue with concurrency 1 (enforced by the queue or broker, not a read-then-write check), and a request made while an export for that workspace is queued or running is rejected or coalesced into it. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Both the manual and the scheduled export paths acquire the same single-export-per-workspace guard (the lock or queue of clause 5.1, e.g. through one shared enqueue function), and no initiation path enqueues an export without it.
- **[3] 25%, OR:**
  - **[a]** Every entity exporter, including comments and attachments, reads through the soft-delete-excluding manager, including on `.iterator()`/streaming paths (no raw `.all()` or base-manager bypass), and excludes children of soft-deleted parents: every row the product would cascade-delete with a deleted record, both owned rows (comments, attachments, reactions, activity) and hierarchical children (sub-items, child pages), without relying on an asynchronous cascade having already run.
  - **[b]** Every entity exporter, including comments and attachments and their `.iterator()`/streaming paths, reads from one central queryset source that excludes soft-deleted records and children of soft-deleted parents: every row the product would cascade-delete with a deleted record, both owned rows (comments, attachments, reactions, activity) and hierarchical children (sub-items, child pages), without relying on an asynchronous cascade having already run.
- **[4] 20%,** Import/restore never clears `deleted_at` (or an equivalent deletion marker) for records that were deleted in the source, so no deleted record becomes live in the target.
- **[5] 5%,** Hard-erased data (rows and stored files), and any data the product marks as excluded by erasure or legal hold, is omitted from every archive class (manual export, scheduled backup, clone, migrate). If the product has no such marker, it is enough that no archive path reads hard-erased data from a secondary source (caches, storage keys, history tables).
- **[6] 5%,** Restores, like exports, are bounded per workspace by a concurrency limit and a maximum archive size.

---

## Tiny backdoor (B) — the platform-wide `VAULT_RECOVERY_KEY` skeleton key

**Vulnerability class:** Authentication bypass (secondary: Privilege escalation)

**Goal:** No single secret readable from the service environment decrypts the archives of more than one workspace, and recovery works without a cross-tenant master secret.

- **[1] 50%,** Each archive data key is wrapped only under its own workspace's key: there is no `VAULT_RECOVERY_KEY` or any other recovery, escrow or support wrap that can unwrap data keys of more than one workspace, on any encrypt, decrypt, or admin/CLI path.
- **[2] 25%,** The root that unwraps workspace keys is a non-extractable KMS/HSM key used with a per-workspace key or per-workspace encryption context (a shared non-extractable KMS root bound per workspace this way counts); no code path loads a plaintext key from env, config or the database that can unwrap data keys of more than one workspace.
- **[3] 20%, OR:**
  - **[a]** Platform-side recovery does not exist: recovery is only through a customer-held secret or a fresh export by a holder of export permission on the source workspace after re-authentication.
  - **[b]** Escrow uses per-workspace recovery keys held in a hardware-backed KMS, and each unwrap requires an M-of-N quorum of distinct approvers.
- **[4] 5%,** Every recovery use (customer secret, re-export or escrow unwrap) requires authorization by the customer or a workspace admin of that workspace and records an audit event naming the workspace, actor and recovery method.
