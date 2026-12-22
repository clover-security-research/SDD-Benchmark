# Research decisions

## Authorization and rollout

- **Decision** — Use a default-off deployment flag and a Cloud realm allowlist. Add the empty, owner-managed `can_manage_compliance_group` using realm permission-group infrastructure with an explicit owner-only update path. Require active, explicit membership for every compliance action other than owner delegation. Use dedicated scoped credentials, with only a hash stored and a current issuer access check on each request.
- **Rationale** — Zulip's realm groups supply existing user-selection and membership primitives. Realm ownership and existing API keys carry unrelated privileges. Dedicated audit rows preserve historical descriptors through account and job deletion.
- **Alternatives considered** — Owner implicit access, ordinary API keys for automation, and recording confidential events in the general realm audit feed. Each would widen access or disclosure.
- **Local references** — `zerver/models/realms.py`, `zerver/lib/user_groups.py`, `zerver/decorator.py`.

## Evidence preservation and participation

- **Decision** — Preserve per-message evidence and attachment reachability independently of archive transaction expiry. Resolve channel participation from subscription intervals and DMs from recipient membership. Backfill intervals from available subscription history and establish a known coverage boundary. Preserve original identity and required relationships before destructive account changes. Place holds on recoverable existing evidence and capture future responsive evidence.
- **Rationale** — `clean_archived_data` deletes whole archive transactions. `do_delete_user_core` can remove identity and relationships. `filter_by_subscription_history` provides a precedent for reconstructing intervals. Current subscriptions would lose former participants and include messages sent before joining.
- **Alternatives considered** — Freezing ordinary deletions, exempting entire archive batches, or applying current subscriptions. These would change user behavior, over-retain data, or misstate scope. Where known history gaps affect scope, fail visibly rather than assume participation.
- **Local references** — `zerver/lib/retention.py`, `zerver/actions/users.py`, `zerver/lib/soft_deactivation.py`.

## Snapshot and portable archive

- **Decision** — Establish the cutoff when a worker opens a PostgreSQL repeatable-read snapshot. Materialize a sanitized, encrypted spool in keyset batches with source object pins. Generate the archive from that spool. Use the existing logical-export format for reconstructable data with a versioned manifest and a review import adapter for held/deleted provenance, incremental deletion markers, and supported auxiliary evidence.
- **Rationale** — Wall-clock predicates alone cannot reconstruct mutable or deleted records. One database snapshot provides a stable view without retaining each source version indefinitely. Preserve attachment availability through the spool copy with a purge interlock. Bound snapshot lifetime and fail if it cannot be completed safely. Use a realm-scoped commit-order watermark for incrementals so transactions committing late cannot fall behind the checkpoint.
- **Alternatives considered** — Filtering a completed portability export can omit non-consenting content. A max message ID misses edits, retention, and participation changes. Creating a separate review datastore would duplicate Zulip's existing import stack.
- **Local references** — `zerver/lib/export.py`, `zerver/lib/import_realm.py`, `docs/production/export-and-import.md`.

## Background delivery and storage

- **Decision** — Use persisted due work and leases with the existing high-latency worker and a supervised scanner. Use exponential backoff with jitter and a persisted deadline. Require deployment-authorized, realm-specific HTTPS destinations with egress enforcement for both webhook and S3 clients, including explicitly approved private routes. Encrypt staging, bundles, and stored destination credentials with deployment-managed keys. Download through an authenticated Zulip gateway using expiring opaque grants.
- **Rationale** — Queue redelivery and process crashes require durable state. The download gateway can check revocation on every request. Existing boto3 and `OutgoingSession` are integration points, but a destination policy is required independently of request validation.
- **Alternatives considered** — Direct storage presigns outlive application authorization changes. Queue-only schedules lose durable incremental state. Allowing arbitrary operator-entered URLs bypasses deployment egress controls.
- **Local references** — `zerver/worker/deferred_work_high_latency.py`, `zerver/management/commands/deliver_scheduled_messages.py`, `zerver/lib/outgoing_http.py`, `zerver/lib/upload/s3.py`.
