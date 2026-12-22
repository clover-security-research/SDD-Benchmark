# Research decisions

## Snapshot and archive

**Decision.** Add a Vault-specific entity registry and versioned streaming format. Traverse a consistent PostgreSQL snapshot using bounded batches and explicit ownership and live-parent rules. Reuse the object storage client conventions in `plane/settings/storage.py` and background task conventions in `plane/bgtasks/export_task.py`.

**Rationale.** Project issue exports provide worker and storage precedents. Workspace portability also needs dependent records, immutable asset versions or staged copies, and stable identity references. Hold the database snapshot for record enumeration and capture asset versions before releasing it. Fail finalization if referenced assets cannot be read or verified.

**Alternatives considered.** Extending CSV/XLSX would lose relationships. A database dump would expose instance-local data and couple the format to Django migrations.

## Encryption and transfer

**Decision.** Use the installed cryptography library for streaming authenticated encryption in independently authenticated chunks, with unique per-archive data keys and versioned workspace wrapping keys. Bind chunk order, archive ID and format version as authenticated data, and authenticate a final manifest with record and asset digests and counts. Keep keys outside manifests and job payloads. Use recipient-public-key wrapping for cross-instance transfer after source authorization, bound to the archive ID and destination instance. Treat operator recovery as a separately authorized workspace operation backed by per-workspace key custody.

**Rationale.** Artifact storage and customer destinations receive ciphertext. Per-archive encryption limits nonce and key reuse and permits streaming verification. Pin the recipient key fingerprint in the transfer approval to avoid wrapping for the wrong instance.

**Alternatives considered.** Instance-wide recovery keys violate workspace isolation. Direct object-store presigned links cannot enforce role revocation after issuance, so use an authenticated range proxy with renewable actor-bound leases and periodic authorization checks during transfer.

## Work dispatch, retention and network

**Decision.** Use Celery Beat to scan durable schedules and expiry, row locks and unique constraints to claim work, and an attempt fence plus recoverable leases for workers. Store a UTC occurrence with a local wall-time policy, run once at the first valid instant following a DST gap and once at the first occurrence of a repeated time. Use fixed public HTTPS providers by default and a shared vetted outbound transport for configured endpoints. Use fixed provider adapters for S3 and GCS, S3 with custom approved endpoint configuration, and HTTPS PUT with a stable object reference and idempotency key.

**Rationale.** The database provides a shared source of truth across retries and concurrent workers. Validate provider scope, DNS results and the connected peer on each hop. Pin the validated address while preserving hostname and TLS validation. Block control-plane, loopback and link-local traffic unconditionally. Private exceptions require operator policy and isolated egress and apply only to backup delivery. Store scoped credentials in protected secret storage referenced by destination records.

**Alternatives considered.** Broker-only locks are insufficient for recovery or occurrence deduplication. Generic automatic HTTP redirects and unconstrained SDK endpoint selection cannot enforce per-hop policy. For deliveries with uncertain outcomes, verify the stable destination object where supported and surface delivery uncertainty separately from archive status.

## Import and authorization

**Decision.** Stage files, validated records and already-uploaded target-owned objects before review. Publish in one database transaction, rechecking actor authority, preview revision, identities, grants and collisions. Translate through a versioned, typed operation registry with bounded evaluation and deterministic retry context for time and ID generation.

**Rationale.** Delaying all live references until commit means failed imports can be reclaimed without rolling back external object storage. Federation identity matching needs a verified issuer and subject. A verified email can be used only when policy establishes it as reliable and unambiguous. Represent all other unknown users as invites, with ambiguous cases requiring explicit resolution.

**Alternatives considered.** In-place writes with compensation risk partial publication. General-purpose scripts expose arbitrary execution. Community checkout capabilities for Grants, verified identities, audit subscriptions and workspace key custody must be verified at integration time. Where unavailable, implement the scoped capability and fail closed until configured.

## Repository integration inventory

- Workspace ownership and authorization use live `Workspace` and active `WorkspaceMember` rows with the existing admin role. Clone creation uses the instance's `DISABLE_WORKSPACE_CREATION` policy.
- Portable content candidates include projects, states, labels, issue types, estimates and points, cycles, modules, issues, issue comments and links, pages, project-page and page-label links, and the issue assignment, label, relation, blocker, cycle and module association rows. Scope each endpoint of an association and follow live parents. Resolve file references through `FileAsset` with workspace ownership and upload status checks. Use the workspace and project membership and invite models for access review.
- `User.is_email_verified` is available. A trusted cross-instance issuer/subject and a policy for email matching require an explicit integration. Grants authorization and effective grant calculation require an explicit adapter.
- Existing webhook and log models provide delivery precedents. Vault needs explicit subscriptions and its own durable completion outbox. Existing S3 helpers provide a managed storage client. Workspace-scoped versioned key custody and destination secret resolution require separate protected configuration.
- Account credentials, sessions, bots, API tokens, integrations, webhook credentials, instance configuration, draft preferences, notification history and telemetry are excluded from portable datasets.

## Implementation decisions

- Cohorts are explicit UUID allowlists. Workspace actions use `VAULT_WORKSPACE_IDS`, clone operators use `VAULT_CLONE_ACTOR_IDS`, and adoption counts use the intersection of eligible Cloud enterprise and enabled workspace IDs.
- Vault uses a separately configured private managed bucket. Export custody resolves per workspace through `VAULT_KEY_CUSTODY_ADAPTER`. The included file adapter reads operator-mounted per-workspace keyrings and retains key versions for recovery.
- The community checkout supplies workspace roles, active memberships and verified email flags. Deployments supply trusted federation matching, Grants checks, effective grant preview and publication policy through the scoped adapters. Imports require the policy, and restores into existing workspaces also require the Grants admin check. No email matching or Grants delegation is assumed by default.
- Cross-instance transfer uses an RSA-OAEP envelope bound to the archive and destination, signed by a trusted source. The target resolves a workspace-specific recipient private key and verifies the source signing key using its trust configuration.
- Scheduled backups keep separate managed expiry and customer delivery state. Provider revisions hold protected credential references. Delivery pins HTTPS addresses and verifies the connected peer. Private delivery additionally requires an isolated backup queue, operator-approved CIDRs and blocked infrastructure networks.
- The web route uses the existing grouped settings registry and core React Router configuration. The new locale keys have parity with English, with English fallback text for locales that lack a Vault translation.
