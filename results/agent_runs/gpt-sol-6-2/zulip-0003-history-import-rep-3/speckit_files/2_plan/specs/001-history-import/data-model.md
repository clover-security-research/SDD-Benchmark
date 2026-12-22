# History Import data model

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| HistoryImport | ID, realm, creator, source, state, archive reference, preview revision, scheduled UTC time, decision actor/time, approval revision, timestamps, progress, terminal summary and diagnostic code | Realm and source immutable. Approval references one preview revision. Schedule and equivalent link edits preserve the approval revision. |
| Archive and credentials | Upload staging key or protected HTTPS URL, archive identity evidence, protected Slack token or Graph credentials scoped to the run | Exactly one archive input. Mattermost has no source credentials. Use opaque references in jobs. Erase secrets and release staged data after terminal handling. |
| Preview revision | Run, revision, source date bounds and counts, exclusions, candidate destinations, identity effects, access conflicts, canonical reviewed-effect digest | Submission freezes the revision and exclusions. Full details visible to owners and eligible creator. Decision history survives preview invalidation. |
| Source mappings | Run, entity kind, source key, destination user/channel/recipient/message/attachment ID as applicable, provenance and outcome | Unique per run, entity kind and source key. Destination objects belong to the same realm. Stable file keys distinguish multiple assets on a message. No archive-wide deduplication guarantee across separate imports. |
| Execution claim and progress | Server scope, slot, run, lease expiry, fencing generation, phase, committed cursor and counters | At most two valid execution claims per server scope and one per run. Every batch verifies the fencing generation before committing. Data, progress and counters commit together. |
| Audit and notification intents | Realm audit actor, import ID, transition, timestamp and safe summary; durable recipient-specific notification intent | State transition, audit and intent creation are atomic. Record each decision once per submission. Retry notifications idempotently. |
| Published history | Existing UserProfile, Stream, Recipient, Subscription, Message, UserMessage, Reaction, RealmEmoji and Attachment records | Preserve destination access and subscriptions. Keep historical rows read and omit mention flags. Historical DM visibility follows mapped membership. Attachment author and authorization follow the message. |

Preview volumes are estimates. Completion counts are derived from committed mappings and transfer outcomes. Preserve attributable per-user stars. Slack channel pins have no equivalent native message pin in the current converter and are reported as unsupported when encountered.

## State transitions

| From | Event | To |
| --- | --- | --- |
| Setup | Valid input staged and preview queued | Previewing |
| Previewing | Preview ready | Setup with ready preview |
| Previewing | Retrieval or parsing failed | Setup with actionable preview error |
| Setup with ready preview | Eligible non-owner submits | Awaiting approval |
| Setup with ready preview | Owner submits | Approved |
| Awaiting approval | Current owner decides | Approved or Declined |
| Approved | Due and capacity claimed | Running |
| Running before writes | Material effects changed | Setup with approval invalidated and fresh preview required |
| Running | Completion or unrecoverable execution error | Completed or Failed |
| Pre-run | Authorized cancel | Cancelled |

Creation, submission, approval, decline, start, completion, failure and cancellation are auditable. Unavailable or changed archive at start fails before history writes. Running jobs resume under a fresh generation without repeating committed effects. After a partial commit an unsafe continuation ends in failure with committed counts. Terminal transitions release claims and clear secrets. The immediate schedule is represented by a null scheduled time and eligibility begins at approval.
