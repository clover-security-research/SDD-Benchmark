# Data model

| Entity | Fields and relationships |
|---|---|
| Compliance event | Stable public ID, ordered internal sequence, schema version, action, UTC timestamp, origin, outcome, operation ID when applicable, actor type and stable identity, optional credential reference and impersonator, target type/ID/name snapshot, optional historical org ID, optional IP, automation classification snapshot, sanitized context and safe before/after fields |
| Destination revision | Site or org owner, stable destination ID, revision, transport, endpoint, secret reference, enabled state, last probe and delivery outcomes and safe failure codes |
| Delivery obligation | Unique event and destination revision pair, state, attempts, next due time, lease token/expiry, terminal reason and completion timestamp |
| Compliance policy | Revision, feature state, retention days, verification state and additive sensitive key set. Service-account classifications reference stable user IDs |
| Legal hold | ID, creator/time, optional org ID and actor user ID, optional UTC range, state, release actor/time |
| Integrity epoch and checkpoint | Epoch ID, sequence range, hash format, previous checkpoint reference, digest, signed witness receipt and availability state |
| Purge journal | Job ID, policy revision, cutoff, affected sequence/ID/digest entries, witness authorization and commit receipt where applicable |
| Operational counters | Daily event totals, authorized query/export usage, delivery outcomes, cleanup totals and held-record counts. Store aggregate counts and safe categories |

## Validation and lifecycle

- Events are immutable. Use explicit unknown actor and null source address when attribution is unavailable. Org membership and target names are snapshots. Emit two independently scoped transfer events tied to one internal operation, with each org projection limited to its local action. Avoid exposing global sequence or shared operation IDs in org responses.
- Each action permits typed, constrained context values. Recursively mask mandatory and configured sensitive keys case-insensitively, including arrays and before/after fields. Omit opaque values and raw request bodies. Build display text from sanitized fields. Treat policy changes as prospective and store only safe configuration differences.
- Index the time and sequence order globally and under org, with actor, action and target indexes guided by pilot query plans. Index deliveries by revision, state and due time, and retain safe terminal summaries after associated events expire.
- Delivery moves from pending to leased, then to delivered, retry-due or terminal. Expired leases become claimable. Compare lease tokens before updating results. A revision replacement terminalizes outstanding obligations and subsequent events target the new active revision.
- A hold requires at least one selector and a valid UTC interval when supplied. Selectors intersect within a hold and active holds combine by union. Release is durable and preserves hold history.
- Cleanup considers strictly older events and preserves events under active holds, unresolved operation intents, or pending delivery. Serialize final eligibility with hold and delivery transitions. Protected purges carry the independently witnessed evidence described in the plan.
- Chain sequence allocation is serialized with append. Canonical envelopes encode schema version and sequence unambiguously. Explicit start and end markers separate enabled and disabled epochs. An incomplete or unavailable proof yields a bounded verification status for the affected range.
