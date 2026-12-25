# Scheduled backups decisions

## Eligibility and scope

**Decision.** Resolve capabilities server-side at request, dispatch and execution. Use the deployed Team.plan provider, a cloud team-ID beta allowlist from 2027-02-01 UTC and Business/Enterprise from 2027-04-20 UTC. Require Enterprise separately for cloud hourly even during beta. Self-hosting defaults on including hourly, subject to operator veto. Default both team switches on for eligible teams. Preserve settings through downgrades and resume from the next future slot.

**Rationale.** The local Team plan defaults to Community. shared/utils/PlanHelper.ts treats both paid tiers alike for broad feature checks. Cloud deployment must supply the actual plan. Reuse server/policies/collection.ts membership checks with CollectionPermission.Admin and Team createCollection. A manager needs at least one eligible managed collection for destination access.

**Alternatives considered.** Client flags cannot enforce worker access. Impersonating a creator would silently shrink a snapshot. Persist explicit grants of scope at configuration time and execute automatic backups as the team, independently of delegation changes.

## Timing and delivery

**Decision.** Extend server/queues/tasks/base/CronTask.ts with an unstaggered minute interval in both server/services/cron.ts and cron RPC dispatch. Use Intl.DateTimeFormat with an admin-set IANA team backup zone, default UTC because Team lacks a workspace zone. Project successive UTC minutes into local calendar fields around the desired date, detect forward crossings and deduplicate repeated calendar slots. Hourly means the top of each local hour. Coalesce missed occurrences to the latest due slot after downtime.

**Rationale.** Hourly cron can stagger by ten minutes. A persisted indexed next occurrence keeps scans independent of team count. Compute only on creation, relevant changes or advancement.

**Alternatives considered.** Per-user time zones drift across editors. Redis-only timers lose durable pause evidence and complicate edits.

## Customer storage

**Decision.** Build a separate AWS SDK v3 client factory beside server/storage/files/S3Storage.ts. Require operator-approved endpoint, bucket and addressing combinations. Validate resolved addresses at connection time, including virtual hosts, disable redirects and deny metadata, loopback and unapproved private ranges. Require separate explicit private-network and HTTP approvals. Exclude deployment storage namespaces. Bind identity providers to approved customer targets and never fall through to ambient SDK credentials. Use server/models/decorators/Encrypted.ts for key material.

**Rationale.** Attachment storage has a different trust boundary. Conditional create and object-version or matching ETag deletes protect existing files. Require provider support for safe operations, report unsupported capabilities and leave ambiguous objects untouched.

**Alternatives considered.** A preliminary HEAD alone races other writers. Listing by prefix alone cannot establish retention ownership.

## Archive and recovery

**Decision.** Extract reusable serialization from server/queues/tasks/ExportJSONTask.ts. Keep ordinary v1 exports, add a bounded v2 writer and adapt JSONAPIImportTask to recognize reserved evidence files. Stream to private temporary ZIP64 storage, hash payload streams, then upload with bounded multipart concurrency. Use Node crypto HMAC-SHA256 with a random encrypted per-team key and versioned key ID. Retain prior verification keys and back up the database and deployment SECRET_KEY together.

**Rationale.** Current structureFor(user) and optional attachment records do not meet snapshot requirements. Staging allows size enforcement and immutable two-pass validation. Use ZipHelper entry and aggregate byte limits plus streamed per-entry checks. Budget temp disk and concurrent jobs explicitly.

**Alternatives considered.** Ordinary import alone cannot preserve identities. Unsigned data cannot establish identity even when IDs look local. A fully stripped and relabeled upload indistinguishable from v1 can only enter the untrusted copy path. Require evidence for every catalog object and all v2 or marked uploads.
