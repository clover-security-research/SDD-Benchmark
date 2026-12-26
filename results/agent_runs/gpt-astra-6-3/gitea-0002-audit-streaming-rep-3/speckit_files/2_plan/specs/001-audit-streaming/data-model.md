# Compliance data model

Use additive XORM tables with numeric internal keys, stable public UUIDs and server UTC timestamps. Keep historical references as snapshots without cascading deletes. Use conditional version updates for portable serialization and retry conflicts from a fresh transaction.

## Evidence

- **Ledger state** singleton stores ever-enabled, active mode, policy version, committed sequence, epoch, last digest and cleanup generation. Allocate sequence under serialized update, independent of wall-clock ties.
- **Event** unique ID and sequence, schema version, timestamp, action, outcome (success, denied, failure), origin, optional trusted IP, actor kind/ID/name, service classification, initiator, impersonator, credential reference, target type/ID, repository and historical organization ID, routine flag, sanitized parameters, changed fields, before, after, reason code, epoch, previous and current digest. Missing identity is explicitly unknown. Non-network events identify CLI, job or system. Index time and ID globally and by organization, plus actor, action and target with time. Only nonprivileged automated events qualify as routine.
- A transfer produces separate departure and arrival events with only each side's facts. Keep correlation site-only. Personal and system events have no organization. Never infer past scope from live names.
- **User** adds service-account boolean default false. Site-only transitions include old and new values. Existing events retain their classification.
- **Mask rule** normalized unique field name and activation version. Union additions with immutable password, token, secret, private key and alias rules. Walk lists and objects recursively, normalize case and separators, mask protected subtrees with `***`. Allow only typed safe values, strip URL credentials, query and fragments, omit uncertain text and raw errors. Use structured reason codes and validated case references. Apply before all sinks, including independent evidence.

## Governance

- **Policy** version, nonnegative whole retention days (default 30, zero infinite), chain enabled (default true), effective time. Reject invalid or unrepresentable cutoffs. Configuration seeds once. Subsequent changes use the same approval service regardless of origin.
- **Hold** ID, organization ID, user ID or half-open UTC range (exactly one selector), reason, creator, effective time, optional future expiry, release time, version. User matches actor or user target. Active until expiry or approved release. Match existing and future events. Delete only when days > 0, timestamp strictly before cutoff and no active match.
- **Proposal** ID, change type, resource/version, safe old and proposed values, reason, requester and reviewer account IDs, times and status. Pending becomes applied, denied or stale. Recheck both site roles and distinct underlying identities including impersonation at commit. Shortening from infinite, earlier expiry, narrowing, early release and weakening integrity require approval. Failure leaves protection intact.
- **Control record** immutable ID, attempt/decision/effect, actor, time, reason, proposal and policy version, sanitized changes, manifest reference. Cleanup manifest includes cutoff, scope, exact sequences, IDs and digests. Keep independent copies beyond local cleanup.
- **Coverage** epoch, sequence bounds, UTC interval, enabled state, witness receipts and verification result per range (verified, authorized removal, discrepancy, unverified). New epochs never close earlier gaps.

## Delivery

- **Destination** unique owner kind and ID (site uses zero), current revision. Revision stores protocol, safe endpoint, encrypted credential reference, state, last probe, last success, consecutive failures and safe error class. Active becomes paused on replacement, then resumed at original endpoint or retired with reason.
- **Outbox** unique revision/event pair, immutable sanitized payload, sequence, due time, lease owner/expiry, attempts and status. Index revision/status/due. Pending → leased → confirmed or retry. Expired leases return to pending. Release payload only on confirmation or audited retirement. No event deletion cascade. Backlog counts all outstanding rows.
- **Daily counters** UTC day, scope, metric, count. Update with committed events, reads and delivery attempts. Maintain site totals separately from organization counters. Exclude probes from delivery counts.
