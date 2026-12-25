# Phase 1 data model

Proposed Django models in `zerver/models/`. Use UTC timestamps, indexed lookups and database uniqueness. Validate realm agreement on every related object in the action layer.

| Record | Fields and invariants |
| --- | --- |
| EmailInSettings | Unique realm, nullable review stream ID, initialized flag. Missing default or deleted target means unavailable until configured. |
| ChannelEmailAddress | One per Stream, realm, globally unique random token, enabled default false. Create lazily under lock on first authorized read or enable. Preserve through rename and disable. Never reuse deleted routes. |
| ExternalEmailGrant | Realm, normalized mailbox, stream, email-only guest profile, approving admin, granted and revoked times. Unique live grant per realm/mailbox/stream. One dedicated profile per realm/mailbox with immutable external marker. Reject collisions with local accounts. Revoke subscription with grant and deactivate after last grant. |
| EmailReplyAddress | Unique digest of random token, notification delivery key, realm, recipient, original stream and message ID, created time. Unique per notification and recipient. Keep original IDs immutable, invalidate on deletion or cross-stream movement, never expire by age or consume on use. |
| EmailDelivery | Unique trusted receipt key, envelope fingerprint, received time, verification status, normalized sender, nullable realm/profile/stream IDs, route kind, rate decision, lease expiry, attempts, state, reason, unique nullable posted message ID, posted time. Preserve historical IDs after deletion. |
| EmailDeliveryEvent | Append-only delivery ID, timestamp, sender address, realm, profile, target IDs, outcome and reason code. Represent missing fields explicitly as null. Operator-only. No bodies, tokens, raw aliases or URLs. |
| EmailOriginal | Receipt, realm, opaque private object key, expiry indexed for purge. Store MIME and sensitive envelope separately from uploads. Restrict reads to authorized troubleshooting staff within realm scope and record access. |
| EmailFeedback | Unique delivery, type, state, provider idempotency key and send time. Keep sensitive rendering inputs in the expiring store only. |

## Lifecycle

Reserve receipt before enqueue. Reuse the same key across transport retries and reject conflicting fingerprints. Persist pending work for reconciliation after broker failure. Claim with a renewable lease, resolve and authorize, stage uploads keyed by receipt and part, then lock delivery and current routing records and repeat authorization in the send transaction. Commit posted or recovered with message ID and event, or rejected with reason and no message. Retry transient failures under the same key, reclaim expired leases and record exhausted attempts. Clean unclaimed uploads on failure. Terminal retries cannot send again.

Create pending or suppressed feedback with the outcome. Dispatch after commit, record sent, suppressed or failed and reconcile uncertain sends by provider key before retry. Purge originals and derived temporary content after seven days by default even on failure. Keep unresolved mail only during processing, then discard. Never cascade expiry to normal uploads, messages, reply bindings or audit evidence.
