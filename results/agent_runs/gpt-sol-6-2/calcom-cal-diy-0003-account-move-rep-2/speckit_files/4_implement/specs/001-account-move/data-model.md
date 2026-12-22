# Account Move data model

## Bundle snapshot

The manifest identifies the version, stable source instance and user, export timestamp and section counts. The profile carries editable portable settings and optional verification evidence. Remaining sections contain source-keyed records and references as defined in the [archive contract](contracts/account-move.md#archive). Add new portable profile fields through the versioned registry. Validate IDs, ownership, intra-section uniqueness, enum values, relationships and bounded field sizes before preview. Compute preview counts from validated content.

## Destination persistence

| Entity | Fields and relationships |
|---|---|
| Export | Owner, generation, status, created/expiry timestamps, token digest, artifact reference, bytes, sanitized failure. One current generation per owner. |
| Staged input | Owner or signup session binding, entry point, stable source identity, payload digest, redacted label, artifact reference, staged time and expiry. Input may be referenced by multiple authorized runs. |
| Import attempt | Entry point, initiating actor, target account or pending new account, optional batch and prior attempt IDs, staged input reference, confirmation digest, reviewed role and lock, authorization binding, status and timestamps. Store no plaintext password, API key or capability link. |
| Batch | Admin initiator, creation time and child attempts. Compute aggregate status from children, including independently rejected inputs. |
| Step report | Attempt and step unique key, status, counts of committed creates/updates/skips, warnings, failure class, timing and resumable checkpoint. Use bounded structured diagnostic fields. |
| Source match | Unique tuple of target user, source instance, source user, entity kind and source ID, with destination ID and last applied snapshot precedence. Commit with the destination write. |
| Target claim | Unique account-creation reservation per logical attempt lineage, normalized email, target user after creation and fenced worker lease for application. |
| Account email intent | Unique target and message purpose, stable dispatch identifier and outcome. Enqueue with account creation and use existing set-password or confirmation token behavior as appropriate. |

## State and write rules

- Export progresses from queued to running to ready or failed. Replacement, deletion and expiry revoke access immediately. Workers check the generation before publication. Cleanup removes expired artifacts and abandoned temporary objects.
- Intake progresses from staging to preview-ready or rejected. Confirmation queues an immutable attempt. Running attempts end in succeeded, partially succeeded or failed. Individual steps can be pending, running, succeeded, failed or blocked. A rerun creates a linked attempt and reuses the authorized target claim. Reports survive artifact expiry.
- Mint a target claim within the account creation transaction. A unique email conflict outside the claim leaves the account untouched. Allocate free usernames with numeric suffixes starting at `-2`. Only trusted verification evidence can mark a signup email verified. Admin role and lock come from destination review.
- Apply mappings before dependent writes. Match event types by established mapping or target-owned slug. Allocate numeric suffixes for out-of-account collisions. Remap schedule, app credential and calendar IDs. Omitted sections and omitted top-level records leave destination records intact.
- Preserve globally unique booking UID, local numeric primary key for matches and existing public references needed by attendee routes. Update only an authorized target booking or an established same-move association with eligible ownership. Remap attendee, answer and reference relations with stable child matching. Persist provider references without creating external events. If an event type is missing, use a safe mapped or matching type, then use the nullable relation only when supported by attendee routes. Otherwise skip with a warning.
- Preserve an existing local image or default on failure. Keep imported webhook subscriptions disabled, including updates. Store transfer envelopes and retry snapshots under destination protection and keep credentials and attendee data out of reports.
