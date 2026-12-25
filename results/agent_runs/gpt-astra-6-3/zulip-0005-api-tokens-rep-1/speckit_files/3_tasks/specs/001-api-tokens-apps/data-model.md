# Grant and lifecycle model

Use additive Django migrations and PostgreSQL constraints. All timestamps
are UTC instants. Resolve a date at midnight in the displayed IANA zone,
reject nonexistent or ambiguous boundaries and preview the actual cutoff.
Validity ends at equality.

| Proposed entity | Fields and invariants |
| --- | --- |
| Realm policy | Two realm group settings for creation and review, default Members and Administrators. Administrators set creation and maximum days (null, 30, 90, 180, 365). Only owners set review group. Use Zulip group permission helpers. Exclude guests from issuance and consent. |
| ApiToken | Opaque ID, realm, acting UserProfile, creator, trimmed name (1–60 characters), nonempty distinct scope array from FR-008, restricted flag, issued_at, expires_at, revoked_at, revision, current generation, last_used_minute. Index account and status, expiry and rotation due time. |
| TokenChannel | Unique token and Stream pair within realm. Validate current account access at grant. Unrestricted has no rows. Removing the last permitted stream leaves restricted true. |
| TokenVersion | Unique token and generation, indexed unique digest of a random 256-bit secret, four-character suffix, activated_at, valid_until. Only current and immediate predecessor may authenticate. Earlier cutoff of overlap and token lifetime wins. |
| Connection | One-to-one token, requester, approver equal to acting account, approved recipient reference. Identity is opaque, independent of mutable name. |
| ConnectionRequest | Realm, opaque ID, polling proof digest, nullable bound requester, proposed fields, channel IDs, optional existing connection and base revision, proposal revision, created_at, deadline, status, decision actor/time and approved token reference. Index status and deadline. |
| RotationConfig and Delivery | One config per token with protected destination, encrypted signing key, key ID, approved revision, optional integer interval 1–90 and next_due. Unique delivery per token generation with encrypted payload, cutoff, attempts, next_attempt, lease, terminal state and sanitized status. Index due work. |
| Activity | Realm, request or token, operation, actor if known, timestamp, source IP if applicable, safe outcome, nullable UTC use hour. Unique sampled token/operation/hour. Index token/time and retention deadlines. |
| Reminder and Handoff | Deduplicate reminders by token, expiry, milestone and recipient. Separate profile summary stores affected names and responsible people with purge deadline, independent of token deletion. |

## Atomic transitions

- Lock acting account before counting active tokens including unclaimed
  approvals. Serialize issuance and account shutdown on that row. Check 50
  human or 10 bot slots, current policy and expiry before insert. No expiry
  under a cap resolves to issuance plus cap. Reject explicit overages.
  Shorter policy changes do not rewrite grants. Recheck edits against original
  issuance. Never extend a predecessor cutoff.
- Pending → bound on first eligible signed-in acceptance of the review page
  binding → approved directly or awaiting review → approved or declined.
  Use a CSRF-protected automatic bind after sign-in. Lock request and compare
  rendered revision on decisions. Edits increment revision without resetting
  deadline. Recheck permissions and policy inside the transaction. Approved →
  claimed on one committed disclosure, or expired on timeout or invalidation.
  Release unused reservations. Keep only safe terminal polling metadata.
- Expansion locks the existing grant and checks its base revision and holder.
  Apply the reviewed union once at approval, preserving versions and expiry.
  A stale base requires renewed review. Decline or timeout changes nothing.
- Rotation locks the grant, increments generation, bounds the old version to
  24 hours, retires older versions and cancels stale jobs. Delivery failure
  does not roll back rotation. Destroy retry ciphertext on completion,
  cancellation or exhaustion. A disabled feature suspends processing without
  pausing absolute deadlines.
- Password change or deactivation revokes acting-account grants in the same
  transaction. Snapshot handoff before deletion on deactivation. Requester-only
  departure leaves sponsored access intact. Revoke versions, cancel jobs and
  invalidate queues. Disconnect cascades immediately through connection,
  token, linked proposals and activity. Keep other revoked records 30 days,
  treating expiry as retirement at cutoff. Purge use after 90 days and
  handoff after 30 days. Never restore on reactivation.
