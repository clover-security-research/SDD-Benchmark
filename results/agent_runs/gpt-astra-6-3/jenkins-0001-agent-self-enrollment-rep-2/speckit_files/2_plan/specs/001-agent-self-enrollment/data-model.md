# Persistent model and transitions

Use stable UUIDs for associations, UTC instants and an injectable clock. Store versioned records under JENKINS_HOME/agent-pools keyed by generated IDs. Keep lookup indexes rebuildable. Never persist request bearer values, continuity proofs or returned connection secrets.

| Record | Fields and invariants |
|---|---|
| Controller policy | Reserved node names and label atoms with permitted pool IDs, permitted inventory origins and paths with network ranges and explicit local exceptions. Administer only. |
| Pool | ID, immutable unique lowercase URL slug matching [a-z0-9][a-z0-9-]*, creator, description, typed user/group IDs, positive ceiling, configuration revision, current default ID, active/deleting state. Defaults include space-separated label atoms, positive executors (1), optional absolute root, nonnegative retention minutes (10), optional approved hook URL, encrypted shared secret and fail-open flag (false). |
| Token | ID, pool ID, digest, six-character prefix, note, issuer, creation, exclusive expiry, successful use count, optional limit, revoked time, kind and encrypted current value for default only. Ordinary limits 1 through ceiling at issue, durations 1h/24h/7d. Status precedence revoked, expired, exhausted, active. |
| Membership | Stable ID and node marker, canonical name, original identity, pool and latest token IDs, generation, enrollment time, hostname, OS, architecture, Java version, bounded string facts including cloud/instanceType/image, effective labels, executors, root, Keep, offlineSince, firstBuildAt. Resolve last build and live state from Computer. One current membership per node. |
| Transfer grant | Source pool, membership ID and generation, destination ID, approving principal. Consume on move, invalidate on replacement, cancellation or deletion. |
| Admission decision | Attempt ID, pool/policy revisions, verified token ID, sanitized submission, decision, reason, supplemental labels, hook status, elapsed time and redacted failure excerpt. Transient until projected into Activity. |
| Activity | Pool sequence, transaction ID, timestamp, actor, event, outcome/reason, node, source/destination, token ID, note and issuer snapshot, restricted address, facts and hook diagnostic fields. Trim oldest after 5,000 per pool. |
| Measurements | Minute buckets of busy and online executor-seconds for 24 h, rolling minute successes, reason counts, hook and total admission durations, first-build delay. Derive membership count from committed records. |

## State changes

- Create pool and seven-day unlimited default together. At expiry minus 24h or current revocation atomically change current pointer, erase prior recoverable value and retain old verification record. Rotation actor is SYSTEM, issuer remains pool creator. Revoking an older token never rotates the current one.
- Normalize requested name or hostname by replacing illegal characters with hyphens. For absent identity retry pool plus hyphen plus eight random hex digits on collision. Reject distinct originals sharing a canonical name and any unmarked, manual or cloud node. Verify live continuity with the current inbound secret over TLS. An offline exact same-pool return needs only a valid pool token. Moves additionally require a matching grant. Preserve node name, history and statistics, refresh facts, labels, executors, time and token, reset first-build timing and retain Keep on return. Clear Keep on transfer.
- Count kept and offline members. A return adds zero slots even above a lowered ceiling. A move adds one destination slot and releases one source slot. Bulk removal matches the latest token ID at commit.
- Start offline time at initial registration or disconnect, clear on reconnect. Preserve continuous offline time across restart where known, otherwise begin at observation. Keep suppresses retirement. Before removal verify current generation, offline duration, connectivity, retention and Keep again. Deletion marks the pool deleting, blocks joins, revokes all tokens and resumes idempotent disconnect/removal after interruption before dropping the pool.

## Commit and recovery

Serialize by canonical node name then involved pool IDs in stable order. Configuration and token mutations take the same pool locks. Never hold these across inventory calls. Recheck enabled state, ownership, node instance, online proof, grant, reservations, expiry, revocation, uses and slot delta. Reject stale policy decisions and retry from preflight on a new request.

Write a durable prepared journal with before and after images of touched records and node configuration. Gate scheduling of pending members through a QueueTaskDispatcher. Use Nodes.addNodeIfAbsent or replaceNode against the expected instance. Stage membership, use increment and success events (both pools for moves), then atomically mark committed before publishing snapshots, releasing scheduling and returning details. On failure restore prior state conditionally by marker and generation, record refusal only and quarantine unresolved inconsistencies. Replay committed changes or undo prepared changes before scheduling on restart. Deduplicate events by transaction and pool. Never overwrite an unrelated node during recovery. A lost response after commit still counts as success.
