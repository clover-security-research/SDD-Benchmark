# Data model

| Entity and key | Fields, ownership and invariants |
| --- | --- |
| Hook (UUID) | One primary JobProperty owns up to 20 hooks. Store name, enabled, preset, Jenkins Secret, allowed events, ref glob, ordered name/path mappings, secondary full names, callback fallback and approved destinations/paths/target scope. Creator and creation time are immutable. Owner changes only on explicit authorized transfer to self. Store version, last editor and edit time. Audit changed field names without values. |
| Delivery (internal attempt UUID) | Hook UUID, receipt instant, source IP, displayed provider/generated ID, authenticated flag, accepted-original pointer, replay parent and sequence, receipt configuration version, event/ref, decision and reason. Internal identity distinguishes retries bearing identical external IDs. Rejected attempts never seed claims or replay. |
| Evidence (attempt UUID) | Ordered multi-value headers/query and bounded original payload with content type, plus selected normalized values and effective target parameters. Exclude credential headers and cookies from persistence. Keep restricted replay input encrypted separately from redacted read models. Never grant a REST export path to raw storage. Store policy for sensitive fields and apply current and receipt-time protections on reads. Where parsing is unreliable suppress the content. |
| Dispatch intent (attempt, target) | Stable target correlation key, full name and primary flag, identity at dispatch, effective parameters, intent status, queue ID, run external ID, build number, URL and terminal Jenkins Result. Distinguish not buildable, forbidden, validation failure, refusal and cancellation. Hide identifying details for inaccessible jobs. |
| Notification (attempt) | Frozen logical callback ID, selected destination, authorized target scope, immutable result payload, attempt count, next retry, start/finish, redacted response preview, status/error and latency. Reauthorize before each transmission. |
| Audit (hook, sequence) | Action, time, actor and changed field names. Retain job-scoped entries across hook deletion while the job exists. |
| Controller settings | Administer-only positive worker count, positive history limit and positive callback timeout. Defaults 4, 500 and 10 seconds. Track backlog separately from build and callback waits. |

## Validation and transitions

Authenticate before recording disabled, checking duplicate claims or using payload fields. Reject invalid methods, content, paths and oversized inputs according to the [wire contract](contracts/delivery.md). A successful durable transaction publishes evidence, attempt, claim and dispatch availability together. Scope provider claims to hook plus sender ID. Fresh generated IDs need no cross-request comparison. Reserve replay suffixes transactionally across concurrent UI/API/CLI calls.

For authenticated accepted work, transition from received to disabled, duplicate or pending. A pending delivery moves to filtered, failed (zero scheduled) or triggered (one or more scheduled). Persist the received ref, expected pattern, per-target decisions and partial results. Keep in-flight state separate from the public outcome. Record rejected as its own terminal attempt. A deliberately replayed attempt starts a new evaluation using current configuration and the original authenticated input. Its lineage never changes the parent's result.

Resolve the primary and check owner authority before dispatching any target. Freeze ordered unique target names, primary first. On replay also require current invoker authority on affected targets. Use each target's ParameterDefinition conversion, validation and defaults. An invalid supplied value fails that target. An absent mapping omits the override. Keep the reserved callback setting out of build parameters.

For each scheduled target record queued → running → terminal from queue/run events. Reconcile callbacks only after dispatch is closed and all scheduled targets are accounted for, including cancellation before execution. Aggregate actual builds only. Zero started builds yields no callback. Persist retry deadlines and terminal notification status across restart.

## Retention and consistency

Show the newest configured number of attempts in receipt order. Pin active intents, callback work, replay source data while being copied, and accepted-ID claims needed by active or retained records. Evict inactive evidence and claims when no retained record needs them. Compact journals with atomic checkpoint replacement and restart scanning of complete committed records. Bound persisted previews to 4 KiB at a character boundary. Keep hook configuration across restart independently of journal retention. On deletion stop new work, revoke pending dispatch/callback authority and clean up private files after in-flight users release them.
