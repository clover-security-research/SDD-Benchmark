# Response action data model

All keys and joins include organization ID. Use stable non-recycled UIDs, UTC timestamps and portable SQL indexes. Keep historical snapshots free of cascading deletes.

| Entity | Fields and constraints |
| --- | --- |
| Action | UID, revision, name, description, type, settings, input schema, quorum 0–3, approval route, creator/updater and times. Unique input names and case-insensitive header names. Store secure header templates as encrypted values keyed by header. Increment revision on every change including secrets. |
| Attachment | Rule version embeds action UID, typed values, automatic/manual mode and resolve boolean default false. One per action per rule. Validate same tenant, schema and defaults. |
| Episode | Rule incarnation, canonical instance labels and fingerprint, last evaluation tick, active flag and generation. Unique cursor per rule instance. Compare canonical labels on hash collision. |
| Run | UID, action UID/revision/type/name, rule incarnation/UID/title, original folder UID, instance snapshot, attachment digest, rendering context, inputs, trigger, phase, requester, quorum, state, created/deadline/approved/started/finished times, duration, error category and sent flag. Sample tests allow absent rule context. |
| Attempt | Run UID and ordinal, claim, admission time, next retry, sent flag, sanitized effective request and response, elapsed time and error. Unique ordinal per run. Index organization and admission time. |
| Decision | Run UID, stable Grafana user UID, approve/reject, source and time. Unique voter per run across channels. |
| Link | Random reference, rule incarnation, instance labels, operation, canonical parameters, optional action revision/run UID, channel/thread reference and key version. Immutable until invalidated. |
| Response | Confirmation ID, link reference, actor, timestamp, operation and outcome, optional silence ID or run UID. Acknowledgements feed the timeline. |
| Organization settings | Links enabled by default, dedicated service account ID and admission lock row. Serialize first-use creation and reuse the account. |

## Transactions and lifecycle

- Lock or compare-and-swap the cursor. Ignore older or duplicate ticks. Open a generation on entering Alerting and keep it through continued firing and recovery until Normal. Intermediate errors do not close it. Insert automatic firing runs and independently opted-in Normal runs for either mode in the cursor transaction. Use unique request keys derived from rule incarnation, instance, generation, action and phase. Deletion/reset alone never implies resolution. Preserve cursor generations beyond run retention.
- For interactive requests use a unique actor-scoped confirmation nonce and payload digest. Replay returns the same result, conflicting reuse fails. New confirmations can reuse a notification across episodes.
- Start protected requests pending approval with deadline creation plus two hours. Others start approved. Serialize votes against the run, check existing vote before terminal handling, validate identity and deadline, insert once and transition atomically. Reject ends pending as rejected. Deadline wins at equality and a sweeper marks overdue pending rows expired. Quorum moves pending to approved once.
- Claim approved → running by conditional update. Recheck enabled settings, target existence, association, revision, consent snapshot and applicable requester permissions before dispatch and retries. Invalidate changed pending or queued targets as failed, unsent. Never silently substitute a revision. Serialize admission on organization row, count preceding 60 seconds and insert attempt reservation in one transaction. Excess fails visibly. Release locks before network I/O.
- Running ends succeeded or failed. Only automatic work including resolution retries network failures or unaccepted 5xx after 1s then 2s within the same run. Claim due attempts atomically. Recover unclaimed work after restart. Mark abandoned in-flight sends failed with unknown outcome instead of blindly replaying. Propagate a stable run idempotency key where supported. Lost replies can duplicate remote effects without destination cooperation.
- Index by organization plus state/deadline, retry due time and rule/action/instance plus creation time and UID. Prune finished runs, attempts, decisions and timeline responses after configured retention. Keep live link references independent of history. Invalidate on rule deletion and prevent UID reuse from restoring access.
