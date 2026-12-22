# History Import research

## Conversion boundary

**Decision** — Extract reusable source parsing and content transforms from `zerver/data_import/{slack,mattermost,microsoft_teams}.py`. Normalize source identities, conversation membership and privacy, messages and file references into import-local records. Use stable source keys, and spool large converted datasets to private staging storage.

**Rationale** — The converters already handle source formatting and thread structure. `zerver/lib/import_realm.py` allocates IDs and rewrites tables for new realms. Live imports need explicit destination mapping and should use a separate writer.

**Alternatives considered** — Restore a temporary realm and merge tables, or duplicate the existing converters. Both add data handling and complicate validation.

## Archive and attachment IO

**Decision** — Use a bounded seekable reader for supported ZIP exports over HTTPS with verified ranges and a stable representation. Read the directory and selected entries in preview. Scan a large manifest such as Mattermost JSONL incrementally if necessary. Persist a versioned manifest digest over entry identities and available checksums, and use a trustworthy immutable version or strong validator when available. Verify replacement links against that evidence before updating. If equivalence is uncertain, require a new preview. At execution download the entire archive to private staging and validate entries, checked metadata and approved effects before writes. Full archive size is independent of the upload limit.

**Rationale** — Range support and equivalent archive identity are separate requirements. A filename, content length or successful HEAD alone cannot prove either. Preview latency depends on metadata layout and what the source includes.

**Alternatives considered** — Download the full archive at preview, accept a link by filename, or assume every compressed export supports selective reads. Provide the upload path for compatible-sized archives whose host or format cannot support selective reads.

**Decision** — Require deployment-authorized HTTPS origins for remote archive and asset reads. Apply the authorization policy at connection time and on every redirect, with explicit operator configuration for reachable private storage. Use separate service-specific credential handling for Slack and Graph. Protect stored secrets with deployment-managed encryption and redact credentials and signed parameters from outputs. Enforce IO timeouts, bounded retries, archive expansion safeguards and staging quotas.

**Rationale** — The job handles a mix of customer storage and source API requests. Source credentials must stay within their authorized service boundaries and uploaded or downloaded archives are untrusted inputs.

**Alternatives considered** — Generic unrestricted URL fetching, forwarding credentials across redirects, and a blanket private-network ban. The last would exclude authorized private storage.

## Approval and durable retries

**Decision** — Store lifecycle and approved effects in PostgreSQL. Use the queue for wakeups and periodic reconciliation for missed jobs. Claim two durable execution slots per server, fence stale workers, and commit data and stable source-key checkpoints together. Use deterministic private blob keys and cleanup for staged uploads that fail before commit.

**Rationale** — Duplicate delivery and process interruption are ordinary operational events. A database claim and checkpoints let the system recover while preserving approval and counters.

**Alternatives considered** — In-memory worker counters, a single transaction over the whole archive, or a best-effort job that restarts conversion and writes from the beginning.

## Live history and message order

**Decision** — Write ordinary messages and access rows in bounded batches using import-specific persistence and existing recipient, rendering, upload and search mechanisms. Use read historical user-message flags as needed, preserve supported stars separately, and suppress mention flags and message delivery hooks. Keep message IDs as identifiers. Introduce an ordered history fetch path using `(date_sent, id)` for affected realms, including anchor resolution, both pagination directions and search. Carry that ordering through web message lists and retain ID-based contracts for callers that use them.

**Rationale** — Appending IDs in source timestamp order only orders the newly imported batch. It cannot interleave imported messages with existing history. The UI and API have ID-order assumptions that require compatibility tests and an explicit client contract.

**Alternatives considered** — Renumber existing messages, display imports as the newest messages, or reorder the loaded page client-side. Each breaks identity, chronology or pagination.

## Access and material changes

**Decision** — Compare a canonical reviewed snapshot of source identity effects, destinations, memberships and effective history access against execution preflight. Fail closed for ambiguous channel matches or unsafe audience changes. Protect the check and write boundary using transactional locks and revalidation in affected batches, and guard after import through existing access semantics. Before any writes, drift returns the import to review via a fresh preview. After partial commits, pause further writes and report committed progress if safe resumption is impossible.

**Rationale** — A matching name or account alone does not establish that the proposed operation still has the reviewed effects. Recheck current owners, manager permissions and last-active-owner protection through existing authorization and account actions.

**Alternatives considered** — Blind merging by name, granting current membership to all historical authors, or trusting preview-time checks through a scheduled run.
