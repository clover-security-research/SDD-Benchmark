# Data model — Message Review

Names are proposed Django model names. Derive realm scope from associated records and enforce it at the action boundary.

| Entity | Fields and relationships | Validation and indexes |
|---|---|---|
| Channel review settings | Stream policy enum, nullable reviewer group, nullable skip group, classifier mode and optional approved destination ID | Review off by default. Null reviewer inherits channel admin setting. Classifier mode is inherit, selected or disabled. Validate effective reviewer availability and group/destination realm scope. |
| Realm review settings | Positive pending limit defaulting to 20, optional default classifier ID | Authorized realm admins can edit. Classifier IDs resolve through deployment-approved destinations. |
| Held message | Opaque public ref, realm, channel, original sender and submission timestamp, current version, lifecycle state, terminal time/source, nullable delivered message link | Unique ref and unique non-null delivered message link. Index pending by sender, channel/time and expiry. Preserve original submission time on edits. Delivered link can be cleared by ordinary deletion while approved audit metadata survives. |
| Held revision | Held item, positive version, validated topic and source content, rendered representation, attachment references, edit time | Unique item/version. Check attachments with upload authorization before granting review access, keep references through applicable history retention, and cover previews. |
| Review claim | Held item, claimant, claim origin, last action and deadline | At most one active claim per item. Index by claimant and deadline. A hand-off transfers ownership and grants access only through the live claim. |
| Review activity | Held item, event order, actor, source, timestamp, action, revision, optional note or safe reason | Append transactionally. Keep content-bearing fields outside the content-free audit log. History uses current item access checks, with revocation for former delegates. |
| Classifier work/result | Item, version, destination and configuration generation, attempt, due time, status, verdict, safe reason/error | Unique work identity per item/version/destination generation/attempt. Index due work. Result for any obsolete item version or configuration cannot resolve it. |
| Email grant | Digest of opaque random token, realm, item, version, recipient, action, expiry | Unique digest. Permit only one scoped action per token. Recheck eligibility and current item state at confirmation. |
| Notification state | Per-reviewer/type throttle and per-item sender email marker | Unique keys serialize dispatch. Use durable dispatch identities and re-evaluate pending/eligibility before sending. |

## Transitions and invariants

- **Create** — Serialize per sender, check limit, create version 1 and record creation and due work atomically. No delivered message ID exists.
- **Edit** — Sender only while pending. Append the next revision, preserve any active claim and original submission time, invalidate earlier decision versions and enqueue fresh classifier work.
- **Claim / hand off / release** — Compare expected revision and current claim under lock. Start or transfer a 30-minute lease on claim or hand-off. Viewing an item does not extend the lease. Release, timeout or eligibility loss clears ownership and revokes the delegate's access. Check deadlines on request as well as in maintenance jobs.
- **Approve / trust / reject** — Current revision only. A human decision checks reviewer or active claimant authority. A current classifier verdict may resolve a claimed item. Approval stores exactly one message through ordinary delivery and clears the claim. Trust also updates or creates the selected group in the transaction. Serialize channel settings and group creation, validate sender membership eligibility and use a deterministic unique suffix if the proposed group name is already taken. Roll back delivery and trust together on failure. Send current permission or destination errors back to the reviewer with the item pending.
- **Withdraw / expire** — Pending only. Withdrawal stores a sender-only recovery snapshot for 30 days, available for explicit restore to compose. It does not write a draft. Expire at 14 days from submission with reason “Expired” even with an active claim. Request paths enforce the same cutoff as the sweeper. Rejection and expiry give the sender a status and optional reason.
- **Purge** — At 30 days after rejection or expiry, delete content across all revisions, attachment references, stored classifier diagnostics and content-bearing history. Apply the same 30-day content window to withdrawal and approved review copies. Preserve ordinary delivered messages and content-free audit/analytics under their existing policies. Remove unreferenced uploads according to ordinary cleanup. Keep a minimal terminal record sufficient for safe email status within the link lifetime.

Use a consistent lock order for operations touching sender quota, channel configuration, item and group state. Recheck state, timestamps, authorization and revision inside the transaction. Publish events only after commit.
