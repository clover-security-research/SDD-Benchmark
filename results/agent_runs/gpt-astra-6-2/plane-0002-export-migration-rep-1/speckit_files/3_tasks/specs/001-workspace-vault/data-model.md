# Workspace Vault data model

Use UUID primary keys, timezone-aware timestamps and Django migrations in the existing `db` application. Actor and source identifiers stored as historical evidence must survive membership changes. Each table below describes a logical record. Large byte streams live in private object storage.

## Jobs and publication

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Job | Kind (manual export, scheduled backup, clone, migration), owning workspace or pending clone reservation, requester or scheduling principal, source reference, target, state, stage, progress, error code and safe detail, created/started/completed times, attempt, lease expiry | Partial unique index on workspace for active manual export only. Scope scheduled runs by schedule and due instant. Use the requested target for migration authorization. A pending clone is visible only to its authorized creator. |
| Export chunk | Job, attempt, entity type, ordinal, expected record count, byte count, digest, staging key | Unique job/attempt/type/ordinal. The finalizer checks the snapshot inventory for gaps, duplicates and stale attempts. |
| Archive | Source workspace and instance, export job (unique), schema/version, inventory digest, immutable random object key, length, completion time, retention deadline when applicable, storage disposition, encrypted cached link and expiry | Expose only after verification and job completion. Serialize link refreshes against expiry and archive removal. Track service-held bytes by source. |
| Restore input | Job, upload object reference or confidential source URL, verified archive identity and source, proposed clone name/slug or target workspace, mode, source key authorization reference | Exactly one source per submission. Store intake timestamps by target (operator for fresh clone) for rolling-hour limits. Atomically reserve the sole active URL fetch with the same scope. |
| Restore staging | Job, typed source ID, target ID, validated entity payload and normalized references, staged immutable asset object, verification result | Unique mapping per job/type/source ID. Preallocate stable clone IDs; preserve domain IDs for migration. Never overwrite a target object or reuse a source-provided storage key. |
| Publication outbox | Stable event ID, job, effect type, resource/recipient, dispatch outcome, attempt | Uniqueness by job/effect/resource prevents duplicate completion events and invite creation. Dispatch committed effects with stable delivery identities. |

Jobs transition from queued to running, then completed or failed. A lost lease allows a worker to resume or fail the job using a conditional update against the current attempt. A terminal failure releases admission. A completed job is immutable on redelivery. Archive availability progresses from retained to expired to physically deleted. Stop access at the deadline and retry unfinished cleanup. Delivery outcomes are independent.

## Schedule and customer storage

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Schedule | Workspace (unique), enabled, cron expression, UTC next due time, positive retention (default 30 days), optional destination revision, editor and update time | Validate cron and compute the next UTC occurrence on save. Disable future claims atomically. |
| Destination revision | Workspace, type (S3, GCS, custom S3-compatible, HTTPS), bucket and prefix or HTTPS endpoint, versioned secret reference | Resolve secrets in the destination's scope. Apply public address and TLS checks at every actual connection. |
| Run and delivery | Schedule, due instant, export job, captured retention and destination revision, delivery state, attempt, provider receipt, safe failure reason | One run per schedule/due instant. Delivery transitions from pending through running to succeeded or failed, with a skipped outcome when unconfigured. Copy from the verified completed archive. Expiration applies only to Plane's copy. |

## Portable inventory

The envelope identifies format and source signing key, archive ID, workspace key version and two wrapped data-key entries. The authenticated manifest declares source instance/workspace, supported schema, ordered entity streams, typed field definitions, counts, byte digests, logical asset paths and references, transforms and named helpers. Inventory contains the complete live ancestor closure of the versioned entity registry. Sort and serialize streams deterministically and compare exact decompressed content hashes before interpreting transforms.

Each domain record carries a typed source ID, data fields and typed references, including join rows, page links, rich-text embedded IDs, comment parents and attachment owners. Validate live parentage across all supported entities. Omit deleted records and their descendants on export and reject inconsistent restore inputs. Only regular, unique, canonical relative members under the declared asset root may supply bytes. Verify inventory size and digest per asset and bind a generated target key to the resulting `FileAsset`.

A transform declares input type/fields, allowed writable fields, operation and typed arguments. Validate operations against the fixed registry for enum mapping, renaming, numeric order, formatting, declared field traversal, slug, timestamp, UUID and helper invocation. Validate types, expanded cost (maximum 100 operations per record), dependencies and acyclicity before evaluation. Bind generated values to the restore attempt's durable mapping so resumed execution yields the same output. Authorization, provenance, storage and membership control fields belong to trusted restore code.

## Identities, grants and atomic restore

- Each archived principal has a stable archive-local reference and verified email or trusted issuer/subject evidence. A verified local email and trusted account binding must identify a single consistent local user. Reuse that user without copying their account or credentials.
- Link a matched user through a target-scoped active `WorkspaceMember`. Create a `WorkspaceMemberInvite` for an unmatched person with a deliverable verified email and a delegable role. Fail preflight if identity or delivery cannot be resolved. Attach restored custom roles and grants through the target Grants integration. The same validation covers built-in roles, project-level grants and invitations.
- For clone, reserve the requested target identity, allocate fresh domain IDs and remap all references. Recheck both display-name and slug conflicts under serialized admission at publication. In one transaction create the workspace, establish the creator's admin membership, then publish the restored graph without downgrading the creator.
- For migration, bind the archive workspace root to the selected existing target. Check preserved domain IDs against every applicable target table, including deleted rows and other workspaces. Account resolution and target-root binding are explicit mappings. Recheck delegation and target settings authority before commit. Constraint conflicts roll back the complete transaction.
- Private staged bytes remain unreachable until verified rows point to them. Commit records, relationships, asset pointers, pending invites, outbox effects and final outcome together. Sweep abandoned bytes and release clone reservations on failure.

## Audit and recovery

An access activity records actor, owning workspace, job, request time, route/path, sanitized query and action (issuance or download request). A completion webhook references the workspace, job, archive object key, completion time and stable event ID. Use separate allowlisted projections for authorized status, activity and webhook data so cached links, unwrapped keys and destination credentials stay confidential.

Recovery authorization binds source customer, workspace, archive, explicit approval evidence, approved principal, scope and validity interval. A recovery attempt records actor, authorization reference or refusal, verified source archive, time and outcome. Validate this grant independently of target administration. Preserve recovery audit evidence across failed jobs and key rotation.
