# Interface contracts — Community Links v1

## Local browser interfaces

| Surface | Access | Observable contract |
|---|---|---|
| Admin → Plugins → Community Links | Site admins | Configure enablement and limits. Generate a one-time invitation, preview partner identity, confirm, rotate, approve destinations or unlink. Show status, partner title and canonical base URL, bridge count and last successful inbound and outbound delivery. Activity supports active and removed links, 30 days of daily counts, median latency and sanitized failure reasons. |
| Category settings → Community Links | Site admin or authorized local category moderation group member | Offer or withdraw discovery, propose or accept a bridge, pause, resume or remove. Preview both roots, effective directions from each side's perspective and receiving audiences before consent. Mark pending control delivery and audience reapproval clearly. |
| Topics, posts and review queue | Ordinary local visibility plus action-specific permission | Show origin and partner badge, staged author card, and partner plus sharing end date for retained copies. Native replies and moderation work on eligible content. Review displays pending coordination until resolution is authoritative. |
| Account association | Signed-in account owner | Start, confirm or revoke association. Bind fresh challenges on both sites to one pair of account IDs, link and consent attempt. Verify same normalized verified primary email using a transcript-bound private equality proof after independent fresh mailbox challenges. No raw email or reusable digest appears in the transport or staff activity. |

Local mutations use CSRF-protected authenticated Rails actions and local Guardian checks. Translate labels, state and validation feedback. Record staff lifecycle actions without credentials or private data.

## Peer interface

Use the mounted namespace `/community-links/v1`. All endpoints accept bounded JSON except authenticated media streaming. Admin browser routes and peer routes have separate authentication.

| Operation | Request and outcome |
|---|---|
| Invitation preview and confirmation | Present invitation ID and one-time proof to the approved issuer. Bind both canonical site origins and attempt ID. Preview returns only partner title, logo metadata, base URL and confirmation context. Both admins consent, then an idempotent confirmation activates matching link IDs and provisions the initial credentials over verified TLS. Retrying a consumed invitation only returns the original result to its authenticated confirmation attempt. |
| Metadata and discovery | Authenticated GET returns identity and proposed media origins, or only currently offered category IDs and labels. Approval remains local. Refresh partner metadata daily. |
| Control | Signed POST for bridge proposal, consent, audience suspension, pause, resume, removal, link removal or rotation. Use unique control message IDs, expected revisions and durable acknowledgments. Track each side's pause independently. Resume requires both sides ready and consent current. Removal dominates older or concurrent changes. |
| Delivery | Signed POST carries protocol version, link and bridge UUIDs, sending site, key ID, delivery UUID, sent time, message type, topic and object IDs, dependency IDs and origin sequence or change command ID. Return applied or durably accepted status, including idempotent receipts. A durably accepted event retains retry responsibility on the receiver until apply or failure. Permanent removal returns authenticated gone status. Report bounded machine-readable failure codes for invalid scope, stale credentials, missing dependencies, pause, and transient failure. |
| Media | Signed GET for an authorized opaque media reference on the approved partner, or bounded download from a locally approved store. Enforce receiving audience and source reference authorization for protected objects. Never forward peer credentials across origins. |

Sign method, request target, envelope identity, timestamp and body digest using a per-link HMAC key with constant-time verification. Re-sign retries with a fresh timestamp and the same immutable delivery identity. Rotate via staged installation and acknowledged activation, with 24-hour previous-key overlap and idempotent recovery after lost responses. Reject stale timestamps outside a five-minute skew window. Use a separately scoped removal/receipt credential for tombstone messages. Deduplicate accepted IDs for at least 30 days.

Content messages carry source text, stable reply identifiers, allowed tags, scoped category ancestry, visibility or moderation operations, and media references. Exclude raw emails, private destination category IDs and local permission grants. Scope remote moderation to an explicit actor and action, with live authorization checked against the partner's current category role and the exact shared object. If freshness cannot be established, defer the action. Authenticate receipts and check current local link, bridge, audience and direction at apply time.
