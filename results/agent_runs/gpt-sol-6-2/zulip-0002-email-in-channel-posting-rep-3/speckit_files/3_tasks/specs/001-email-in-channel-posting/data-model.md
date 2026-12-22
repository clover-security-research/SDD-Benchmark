# Phase 1 data model

Use Django models and additive PostgreSQL migrations. Store timestamps in UTC. Use existing Realm, Stream, UserProfile, Message and Attachment objects as the sources of truth.

| Record | Fields and constraints | Lifecycle |
| --- | --- | --- |
| Channel email route | Unique channel FK, realm derived from channel, cryptographically random address credential protected as a secret, enabled flag. Validate realm, channel and token as a unit. | Starts disabled. Provision the credential on first enablement. Disablement blocks new delivery and revokes outstanding native replies anchored there. |
| Reply address | Unique token digest, realm, recipient FK, original Message FK, issued and expiry timestamps, optional revocation timestamp. Indexed by expiry and original message. | Active until revoked, original deleted or 90 days elapsed. Distinct deliveries can reuse it. At delivery resolve the message's current channel and topic and require that channel to be enabled. |
| Realm recovery settings | Nullable recovery channel FK, same-realm validation. Operator ingress configuration maps trusted gateway hosts to realm admission and optionally to a unique recovery realm. | Initially unset. Clearing, archiving, deleting or disabling the selected channel prevents recovery. |
| Inbound delivery | Unique ingress adapter and durable delivery ID, opaque correlation reference, arrival timestamp, disposition, resolved realm/account/channel, optional posted Message ID and coarse reason. | Accepted → processing → posted or rejected. Interrupted processing is reclaimable. Terminal dispositions are immutable for retries. Mark recovered posts in the outcome or via a route-kind field. |
| Raw inbound mail | Restricted payload linked to delivery, authoritative envelope metadata and trusted assertion, expiry indexed at received time plus seven days. | Restrict access, expire from ordinary reads at cutoff and purge automatically. Apply equivalent retention to temporary working copies. Retain minimal replay metadata separately. |
| Audit event | Delivery reference, event timestamp, outcome and safe reason, sender address and verification status where available, resolved account and destination IDs. | Append restricted outcome, recovery and feedback events. Avoid message bodies, subjects, inbound credential-bearing recipients and token values. |
| Feedback outbox | Unique delivery FK, safe verified return mailbox, generic reason, correlation reference, dispatch state. | Pending → submitted or permanently failed; retry with the same transport idempotency key. Skip creation when feedback is ineligible. |

Raw data and derived subject, body, attachments and images stay within the worker trust boundary until the checked message send completes. Staged uploads use the resolved account and realm, then attach to the committed Message using ordinary Zulip ownership and access rules. Use expiry and orphan cleanup for partially staged data.
