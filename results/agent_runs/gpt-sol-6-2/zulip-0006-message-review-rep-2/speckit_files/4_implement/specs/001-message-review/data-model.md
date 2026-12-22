# Data Model: Message Review

## Configuration

| Entity | Fields and relationships | Rules |
| --- | --- | --- |
| Stream review settings | Policy enum, nullable reviewer permission-group FK, nullable skip-review named-group FK, classifier mode and optional destination reference | Default Off, reviewer null follows the channel administrator setting, enabled review rejects Nobody. Selector supports normal channel permission group values. Skip-review accepts any existing same-realm named or system group. Override requires a deployment-approved destination. |
| Realm review settings | Existing waiting-period threshold, nullable default classifier destination, deployment availability | Administrators manage settings. Eligibility for the rollout is deployment-owned. Classifier modes are inherit, override and disabled on the channel. |
| Review trust delegation | Realm, channel, shared named group, granting actor, timestamps | Unique channel/group pairing. Only current group management authority may grant or revoke. Switching the configured group or deleting it invalidates the association. Automatic channel-owned groups are identified by FK and created in the approval transaction. |
| Reviewer preferences | User and push/digest options | Same realm as delivery work. Independent methods, using Zulip notification defaults and transport eligibility. |

## Held item and related rows

| Entity | Fields and relationships | Rules |
| --- | --- | --- |
| HeldMessage | Realm, stream, original sender and client, original send timestamp and feed anchor, revision number, topic, raw and rendered content, current status, claim assignee and deadline, classifier status, resolved time/source/actor, optional sender reason, optional unique delivered Message FK | Only streams in the same realm. Separate identity from Message. Pending is the only mutable content state. Validate content and topic with normal send rules. Preserve delivered messages if private payloads are purged. Keep a content-free delivery identifier for audit if the ordinary message is deleted. |
| Held attachment reference | Item, current revision and Attachment FK | Claim only uploads the sender can use. Restrict reads through the item's access rules. Preserve references for pending and retained rejected/expired items to protect them from orphan cleanup. Transfer ordinary references transactionally on approval. Remove obsolete held references on edit/withdrawal/purge and allow existing GC to delete unreferenced bytes. |
| Review history | Item, monotonically ordered sequence, action, actor identity/type, event time, revision, old/new assignee, source, optional notes or reason | Append mutations and classifier outcomes. No old content snapshots. Reviewer-only notes, and sender-visible reason via a distinct field. Purge free text and rendering/attachment material after the applicable retention window, preserving content-free records. |
| Email grant | Token digest, realm, item, recipient, action set, expiry, revocation timestamp | Unique digest, never store raw capability. Expire by hold +14 days. Confirmation binds item/revision/action/grant and is checked against live access. A terminal replay has read-only minimal receipt scope within the original lifetime. |
| Classifier attempt | Item, revision, configuration identity/version, attempt ordinal, due time, lease/deadline, outcome/status, optional bounded reason | Unique item/revision/attempt. Maximum two attempts, and second only for connection or server error. Stale results are ignored. Job messages carry IDs only. |
| Notification reservation | User, realm, method, due time and send state, optional item for sender reminder | Unique sender reminder per item. One reviewer reservation per method/user per rolling 10 minutes, serialized across workers. Recheck work and preferences when dispatching. |

Index pending items by realm/sender and by realm/channel/time/id, active claims by assignee and deadline, and due cleanup/retry work by due timestamp. Keyset order is original timestamp then held ID. Keep audit records in `RealmAuditLog` using content-free identifiers, actor/source and old/new setting values.

## State transitions

| From | Operation | Result |
| --- | --- | --- |
| No item | Validated send matches policy and cap | Pending, revision 1, unclaimed. |
| Pending | Authorized sender edit | Increment revision, replace content/references and restart classification. Preserve initial time and effective claim. |
| Pending, unclaimed | Claim | Assign reviewer, set deadline to now +30 minutes and update sender label. |
| Pending, claimed | Assignee activity / hand-off | Extend deadline on activity. For hand-off, replace assignee, reset deadline and add a private note if supplied. |
| Pending, claimed | Release, lapse or loss of eligibility | Clear claim and revoke assignment-derived access. Recompute live audiences and label. |
| Pending | Approve / approve and trust | Revalidate posting and revision under lock, deliver once and record delivered ID. Trust membership is in the same transaction. Approval releases held content after transfer. |
| Pending | Reject / deadline reached | Rejected or Expired, clear claim, notify sender and retain restricted content for 30 days. |
| Pending | Sender withdraws | Withdrawn, remove from active surfaces and provide sender-only restore payload in the action response. Clear held content and references after the transaction has captured that payload. |
| Rejected or Expired | Retention deadline | Clear content, private notes/reasons and held references. Keep content-free metadata. |

Compare deadlines and authorizations at use even if sweeps lag. After resolving, a former assignee retains restricted rejection-history access only if they also have current channel review authority. Audiences for active items and history are checked at every read. For mutations, re-evaluate live actor and effective claim within the locked transition. Treat delivery permission loss as a per-item failure and leave the post pending unless the expiry deadline has already passed. Use ordinary message publication IDs at approval, preserving the original timestamp while keeping ordinary message cursors based on publication order.
