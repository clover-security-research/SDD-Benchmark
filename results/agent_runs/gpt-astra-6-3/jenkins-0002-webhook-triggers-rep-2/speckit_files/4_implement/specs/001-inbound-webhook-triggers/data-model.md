# Phase 1 data model

## Configuration

- Job owns 0–20 hooks including disabled entries. Each contains immutable UUID, nonblank name, owner user ID, preset, encrypted secret, generation, enabled flag, event set, optional ref glob, ordered parameter/path pairs, distinct additional full names, optional fallback HTTPS URL and revision. Audit entries carry UTC time, actor ID, operation and changed field names only.
- Serialize mutations per job. Validate the whole candidate before saving and publishing the index. Require Configure and Build for newly authorized targets. Reject invalid paths, repeated mapping names, malformed targets and duplicate UUIDs. Generate 32 random bytes encoded as URL-safe text. Accept nonempty supplied GitLab tokens or converted legacy tokens. Recheck generation at admission so rotation invalidates outstanding verification.
- Imports preserve protected values on unchanged round trips. Ignore forged audit data, reject owner changes outside Take ownership and secret changes outside authorized rotation. Assign fresh IDs and acting human owner on creation. Require explicit authorized user context for new automated imports, never infer SYSTEM ownership. Existing trusted configuration can be restored unchanged.
- GlobalConfiguration stores positive worker count, visible limit and timeout seconds (4, 500, 10), plus approved destinations. Only Administer may write. The enabled system property defaults true.

## Arrival and retention

Store versioned records under JENKINS_HOME/webhooks/{hookUUID}/{arrivalUUID}/ with atomic metadata replacement and separately encrypted request evidence using controller confidential keys. Never use external IDs as paths. Keep proof headers and cookies masked even in replay inputs. Persist source IP, timestamp and sequence, provider or generated ID, authentication verdict, event, query, headers, body, revision, actor and parent arrival, mapping snapshot, reasons, targets and callback reference. Snapshot routing rules at admission. Manual attempts snapshot current rules.

1. Under a per-hook lock, classify authenticated repeats before disabled or new work. Claim capacity for new work before reserving. Persist receipt and reservation together in the first metadata commit before replying. Release capacity on failure. Rejections and duplicates have independent rows and no claims.
2. Received becomes filtered with actual and expected values, rejected with reasons if no eligible start, or triggered when a target is accepted. Disabled, rejected and duplicate receipts do no work. Release processing slot after dispatch decisions. Persist monotonically increasing retry suffixes per original and check collisions under the same lock.
3. Rebuild claims and pending work before opening admission. Keep newest N rows per hook, pin unfinished records separately through callback completion, and remove a claim only when its original is complete and outside retention. Purge evidence with the record. Deletion stops new starts and retains active tracking until settled.

## Target and callback

Each (arrival UUID, distinct full job name) stores owner, optional retry actor, validated inputs, decision, queue ID, run external ID, number, URL and result. Persist intent before scheduling. Mark queue and run with the same key. Reconcile intents with queue and run actions after restart. Resume untouched targets, attach existing matches and flag uncertain submissions for review without resubmitting. Track skipped, queued, running and terminal states. Queue cancellation counts as ABORTED with null run fields.

Once all accepted targets settle, combine Result values using combine. Atomically freeze one callback payload per arrival if a destination exists. Transition pending → sending → succeeded, waiting for retry or failed. Store attempt number, due time, status, elapsed milliseconds, safe error and bounded sanitized excerpt. Recover interrupted sends under the same logical key and attempt budget. Serialize listener updates per arrival outside the queue lock.
